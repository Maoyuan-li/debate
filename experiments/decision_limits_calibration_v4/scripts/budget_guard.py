"""Budget reservation guard (GPT audit section 3.A.2). NO API.

Fixes the gaps in run_cal.py:
  - run_cal checked the group cap ONCE before a cell, not before each RETRY (its `while tries<3` loop re-called
    call() with no re-check).
  - its tokens_used() summed only rows WITH usage, so a failed attempt with empty usage counted as 0 tokens
    (unknown usage auto-zeroed).
This guard reserves BEFORE each call AND BEFORE each retry; on a failure whose usage is unknown it keeps a
CONSERVATIVE reservation until reconciled; reservations are atomic (lock); settle releases the hold and books the
actual usage; it is resumable from a persisted ledger without double-charging or double-executing.

usable budget = min over all applicable caps' remaining. reserve_per_call is a CONSERVATIVE planning number
(>= observed mean); it is NOT a guarantee that a call stays under it.
"""
import json, threading
from pathlib import Path

class BudgetExceeded(Exception): pass

class BudgetGuard:
    def __init__(self, caps, reserve_per_call, ledger_path=None):
        # caps: {name: total}; spent/reserved tracked per cap. applicable = all caps a call draws on.
        self.caps = dict(caps)
        self.reserve_per_call = int(reserve_per_call)
        self.lock = threading.Lock()
        self.ledger_path = Path(ledger_path) if ledger_path else None
        self.spent = {k: 0 for k in caps}
        self.reserved = {k: 0 for k in caps}
        self.done_keys = set()          # (request_hash, replicate) already settled -> resumable, no re-exec
        self.unknown_holds = {}         # attempt_id -> reserved amount kept until reconciled
        if self.ledger_path and self.ledger_path.exists():
            self._load()

    def _remaining(self, k): return self.caps[k] - self.spent[k] - self.reserved[k]
    def usable(self): return min(self._remaining(k) for k in self.caps)

    def _load(self):
        for l in self.ledger_path.open(encoding="utf8"):
            r = json.loads(l)
            if r["type"] == "settle":
                for k, v in r["actual"].items(): self.spent[k] = self.spent.get(k, 0) + v
                self.done_keys.add((r["request_hash"], r["replicate"]))
            elif r["type"] == "hold_unknown":
                self.unknown_holds[r["attempt_id"]] = r["amount"]
                for k in self.caps: self.spent[k] += r["amount"]   # conservative: treat unknown as spent

    def _append(self, rec):
        if self.ledger_path:
            with self.ledger_path.open("a", encoding="utf8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    def already_done(self, request_hash, replicate):
        return (request_hash, replicate) in self.done_keys

    def reserve(self, attempt_id):
        """Call before EACH attempt (first call AND each retry). Atomic. Raises if it would exceed any cap."""
        with self.lock:
            if self.usable() < self.reserve_per_call:
                raise BudgetExceeded(f"usable {self.usable()} < reserve {self.reserve_per_call} for {attempt_id}")
            for k in self.caps: self.reserved[k] += self.reserve_per_call
            self._append({"type": "reserve", "attempt_id": attempt_id, "amount": self.reserve_per_call})
            return True

    def release_reservation(self):
        with self.lock:
            for k in self.caps: self.reserved[k] = max(0, self.reserved[k] - self.reserve_per_call)

    def settle_success(self, request_hash, replicate, actual_total):
        """After a successful attempt with KNOWN usage: drop the reservation, book the real tokens."""
        with self.lock:
            for k in self.caps:
                self.reserved[k] = max(0, self.reserved[k] - self.reserve_per_call)
                self.spent[k] += int(actual_total)
            self.done_keys.add((request_hash, replicate))
            self._append({"type": "settle", "request_hash": request_hash, "replicate": replicate,
                          "actual": {k: int(actual_total) for k in self.caps}})

    def hold_unknown(self, attempt_id):
        """Failed attempt with UNKNOWN usage: convert the reservation into a conservative SPENT hold (not zero),
        kept until a later reconciliation can replace it with the metered value."""
        with self.lock:
            for k in self.caps:
                self.reserved[k] = max(0, self.reserved[k] - self.reserve_per_call)
                self.spent[k] += self.reserve_per_call
            self.unknown_holds[attempt_id] = self.reserve_per_call
            self._append({"type": "hold_unknown", "attempt_id": attempt_id, "amount": self.reserve_per_call})

    def snapshot(self):
        return {"caps": self.caps, "spent": dict(self.spent), "reserved": dict(self.reserved),
                "usable": self.usable(), "unknown_holds": dict(self.unknown_holds),
                "n_settled": len(self.done_keys)}
