"""Fixed budget ledger (GPT audit 4721bf5 task A1). NO API.

Fixes the three bugs GPT reproduced offline in budget_guard.py:
  BUG1 a FAILED attempt with KNOWN usage only released the reservation and never booked the usage.
       -> charge_failed_known() books it WITHOUT marking the logical request completed.
  BUG2 _load() ignored 'reserve' events, so after a restart an in-flight reservation vanished and usable sprang
       back up. -> _load() replays reserves; an attempt with no later settle/charge/hold/release stays RESERVED
       (in-flight/unknown); it is NOT auto-resent.
  BUG3 settle_success double-charged when called twice. -> settle/hold/reconcile are idempotent on their keys
       (settle keyed by (request_hash, replicate); hold/reconcile keyed by attempt_id).

Also: initialises from existing cumulative usage (not 0); a single-process lock (distinct from cross-process
dedup, which is the idempotent ledger); tail-truncation-safe load (a broken trailing line is skipped and counted,
never silently zeroed, and no cap is relaxed). Single process by design; exactly-once network delivery is NOT
promised unless the endpoint offers verifiable idempotency -> unknown results are kept in-flight for reconcile.
"""
import json, os, threading
from pathlib import Path

class BudgetExceeded(Exception): pass
class LedgerLocked(Exception): pass

class BudgetGuard:
    def __init__(self, caps, reserve_per_call, ledger_path=None, prior_spent=None, single_process_lock=True):
        self.caps = dict(caps)
        self.reserve_per_call = int(reserve_per_call)
        self.lock = threading.Lock()
        self.ledger_path = Path(ledger_path) if ledger_path else None
        # BUG-fix (A1.4): start from existing cumulative usage, not 0.
        self.spent = {k: int((prior_spent or {}).get(k, 0)) for k in caps}
        self.reserved = {k: 0 for k in caps}
        self.open_reservations = {}     # attempt_id -> amount still reserved (in-flight)
        self.done_keys = set()          # (request_hash, replicate) settled -> idempotent, resumable
        self.unknown_holds = {}         # attempt_id -> conservative amount held (pending reconcile)
        self.reconciled = set()         # attempt_ids already reconciled (idempotent)
        self.bad_lines = 0
        self._proc_lock_path = (self.ledger_path.with_suffix(self.ledger_path.suffix + ".lock")
                                if (self.ledger_path and single_process_lock) else None)
        if self._proc_lock_path: self._acquire_process_lock()
        if self.ledger_path and self.ledger_path.exists(): self._load()

    # ---- single-process lock (A1.5): stops a SECOND runner using the same ledger. Not cross-process dedup. ----
    def _acquire_process_lock(self):
        try:
            fd = os.open(self._proc_lock_path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, str(os.getpid()).encode()); os.close(fd)
        except FileExistsError:
            raise LedgerLocked(f"ledger already locked by another process: {self._proc_lock_path}")
    def release_process_lock(self):
        if self._proc_lock_path and self._proc_lock_path.exists():
            try: self._proc_lock_path.unlink()
            except OSError: pass

    def _remaining(self, k): return self.caps[k] - self.spent[k] - self.reserved[k]
    def usable(self): return min(self._remaining(k) for k in self.caps)

    def _append(self, rec):
        if self.ledger_path:
            with self.ledger_path.open("a", encoding="utf8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n"); f.flush(); os.fsync(f.fileno())

    def _load(self):
        # replay events in order; tail-truncation-safe (A1.6): skip a broken trailing line, count it, never zero.
        lines = self.ledger_path.read_text(encoding="utf8").splitlines()
        for i, l in enumerate(lines):
            if not l.strip(): continue
            try: r = json.loads(l)
            except json.JSONDecodeError:
                self.bad_lines += 1
                if i == len(lines) - 1: continue      # tolerate a truncated LAST line only
                raise                                  # a broken interior line is corruption -> do not relax caps
            t = r["type"]
            if t == "reserve":
                self.open_reservations[r["attempt_id"]] = r["amount"]
                for k in self.caps: self.reserved[k] += r["amount"]      # BUG2 fix: reserves persist across restart
            elif t == "settle":
                key = (r["request_hash"], r["replicate"])
                self._drop_reservation(r.get("attempt_id"))
                if key not in self.done_keys:
                    for k in self.caps: self.spent[k] += int(r["actual"])
                    self.done_keys.add(key)
            elif t == "charge_failed_known":
                self._drop_reservation(r.get("attempt_id"))
                for k in self.caps: self.spent[k] += int(r["actual"])    # BUG1: failed-known still booked
            elif t == "hold_unknown":
                self._drop_reservation(r.get("attempt_id"))
                if r["attempt_id"] not in self.unknown_holds and r["attempt_id"] not in self.reconciled:
                    self.unknown_holds[r["attempt_id"]] = r["amount"]
                    for k in self.caps: self.spent[k] += r["amount"]
            elif t == "reconcile":
                aid = r["attempt_id"]
                if aid in self.unknown_holds and aid not in self.reconciled:
                    held = self.unknown_holds.pop(aid)
                    for k in self.caps: self.spent[k] += int(r["actual"]) - held
                    self.reconciled.add(aid)
            elif t == "release":
                self._drop_reservation(r.get("attempt_id"))

    def _drop_reservation(self, attempt_id):
        amt = self.open_reservations.pop(attempt_id, None)
        if amt is not None:
            for k in self.caps: self.reserved[k] = max(0, self.reserved[k] - amt)

    # ---- API ----
    def already_done(self, request_hash, replicate):
        return (request_hash, replicate) in self.done_keys

    def reserve(self, attempt_id):
        with self.lock:
            if attempt_id in self.open_reservations: return True         # idempotent reserve
            if self.usable() < self.reserve_per_call:
                raise BudgetExceeded(f"usable {self.usable()} < reserve {self.reserve_per_call} for {attempt_id}")
            self.open_reservations[attempt_id] = self.reserve_per_call
            for k in self.caps: self.reserved[k] += self.reserve_per_call
            self._append({"type": "reserve", "attempt_id": attempt_id, "amount": self.reserve_per_call})
            return True

    def settle_success(self, attempt_id, request_hash, replicate, actual_total):
        with self.lock:
            key = (request_hash, replicate)
            self._drop_reservation(attempt_id)
            if key in self.done_keys: return False                        # BUG3: idempotent, no double charge
            for k in self.caps: self.spent[k] += int(actual_total)
            self.done_keys.add(key)
            self._append({"type": "settle", "attempt_id": attempt_id, "request_hash": request_hash,
                          "replicate": replicate, "actual": int(actual_total)})
            return True

    def charge_failed_known(self, attempt_id, actual_total):
        """BUG1: a FAILED attempt with known usage is still billed, but the logical request is NOT completed."""
        with self.lock:
            self._drop_reservation(attempt_id)
            for k in self.caps: self.spent[k] += int(actual_total)
            self._append({"type": "charge_failed_known", "attempt_id": attempt_id, "actual": int(actual_total)})

    def hold_unknown(self, attempt_id):
        with self.lock:
            if attempt_id in self.unknown_holds or attempt_id in self.reconciled: return
            self._drop_reservation(attempt_id)
            self.unknown_holds[attempt_id] = self.reserve_per_call
            for k in self.caps: self.spent[k] += self.reserve_per_call
            self._append({"type": "hold_unknown", "attempt_id": attempt_id, "amount": self.reserve_per_call})

    def reconcile_unknown(self, attempt_id, actual_total):
        """Replace a prior conservative hold with the metered value. Idempotent (A1.3)."""
        with self.lock:
            if attempt_id in self.reconciled or attempt_id not in self.unknown_holds: return False
            held = self.unknown_holds.pop(attempt_id)
            for k in self.caps: self.spent[k] += int(actual_total) - held
            self.reconciled.add(attempt_id)
            self._append({"type": "reconcile", "attempt_id": attempt_id, "actual": int(actual_total)})
            return True

    def release_unused(self, attempt_id):
        """Only when NO request was issued (known zero usage), e.g. a pre-send budget abort."""
        with self.lock:
            self._drop_reservation(attempt_id)
            self._append({"type": "release", "attempt_id": attempt_id})

    def in_flight(self):
        """Reservations with no resolution -> unknown/in-flight; caller must reconcile, NOT blindly resend."""
        return dict(self.open_reservations)

    def snapshot(self):
        return {"caps": self.caps, "spent": dict(self.spent), "reserved": dict(self.reserved),
                "usable": self.usable(), "unknown_holds": dict(self.unknown_holds),
                "in_flight": self.in_flight(), "n_settled": len(self.done_keys), "bad_lines": self.bad_lines}
