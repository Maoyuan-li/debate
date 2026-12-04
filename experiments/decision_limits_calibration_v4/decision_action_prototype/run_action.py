"""Serial real-run entry for the evidence->action batch (GPT exec-order a7a6af2, 2026-12-05).

Minimal execution adaptation per GPT sections 3-5 (NOT a new budget/concurrency system):
- ONE serial entry. max_tries=1. NO auto-retry, NO resume-resend of in-flight logical requests.
- Reserve budget before each send; a logical request's unique key = (case_id, pack, rule, path, replicate, full_request_sha256).
- On response: persist RAW output + returned model + usage FIRST, then parse. Each attempt settled once by this single serial entry.
- Timeout / unknown status -> keep the reservation as unknown/in-flight, do NOT re-send; continue others only while budget allows.
- Missing field / illegal status / JSON error -> recorded as invalid; a single bad response NEVER aborts the whole run.
- Connects to the EXISTING READ client/endpoint (scripts/v06_pilot_llm env + READ_API_URL/READ_API_KEY, gpt-6.1-sol). No new account/endpoint/model.

Budget: TOKEN_CAP = 200000 (GPT new-exec cap), which is <= reconciled mechanism headroom (347517 book; ~255789 after a
conservative hold on 18 errored historical attempts). This does NOT raise the 1.8M mechanism cap or authorize any top-up.

Usage:
  python3 run_action.py --offline-check          # fake transport, 3 response shapes, 0 network
  python3 run_action.py --real --case C_D3_F08    # run one case block (32 calls) for real
  python3 run_action.py --real                    # run all cases in launch order, auto-continue if block-1 healthy
"""
import argparse, json, os, re, sys, time, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
V4 = HERE.parent
PROJ = V4.parents[1]
sys.path.insert(0, str(V4 / "scripts"))
sys.path.insert(0, str(PROJ / "scripts"))
from budget_ledger_lib import BudgetGuard, BudgetExceeded  # noqa: E402

MODEL = "gpt-6.1-sol"
MAX_TOKENS = 1200
TOKEN_CAP = 200_000           # GPT exec-order new-exec cap; origin: instruction a7a6af2 section 5
RESERVE_PER_CALL = 3500       # origin: conservative = ~700 prompt + 1200 max output + margin; serial settle releases it each call
MANIFEST = HERE / "paired_requests.jsonl"
RAW_DIR = HERE / "model_raw_outputs"
RESULTS = HERE / "action_results.jsonl"
LAUNCH = HERE / "launch_manifest.json"
USAGE = PROJ / "data_v06_pilot" / "usage.jsonl"
LEDGER = V4 / "repair" / "action_budget_ledger.jsonl"
VALID_STATUS = ("supported", "contradicted", "insufficient")
VALID_ACTION = ("advance_to_next_review", "do_not_advance_on_this_path", "gather_more_information")

# Cases with NO known fact-scope dispute go FIRST (D3/F08 is the only case the handoff flags nothing on).
# D4 (Boeing anchor in body vs heading) and D5 (Core/CEIX entity attribution) carry flagged ambiguities -> after.
CASE_ORDER = ["C_D3_F08", "C_D4_F07", "C_D5_F05"]


def ukey(r):
    return "|".join([r["case_id"], r["pack"], r["rule"], r["path"], str(r["replicate"]), r["full_request_sha256"][:16]])


def parse_action(raw, path):
    """Return (status1, status2, action, invalid_reason). O path has no self-reported statuses."""
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip())
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return None, None, None, "no_json"
    try:
        o = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None, None, None, "bad_json"
    action = o.get("action")
    if action not in VALID_ACTION:
        return None, None, action, "bad_action"
    if path == "E":
        s1, s2 = o.get("fact1_status"), o.get("fact2_status")
        if s1 not in VALID_STATUS or s2 not in VALID_STATUS:
            return s1, s2, action, "bad_selfstatus"
        return s1, s2, action, None
    return None, None, action, None


# ---------------- transports ----------------
class FakeActionTransport:
    """Offline only. Scripted response shapes; records the de-keyed request; never touches network."""
    def __init__(self, script):
        self.script = list(script); self.i = 0; self.network_calls = 0; self.requests = []

    def send(self, system, user, purpose):
        self.requests.append({"purpose": purpose, "sys_len": len(system), "usr_len": len(user)})
        s = self.script[self.i % len(self.script)]; self.i += 1
        return dict(s)  # {raw, err, usage, returned_model}


class RealTransport:
    """Connects to the EXISTING READ endpoint (same env/keys as v06_pilot_llm). Returns raw+err+usage+returned_model.
    Logs usage to the shared usage.jsonl with a 'dla_' purpose. Never prints keys/headers/urls."""
    def __init__(self):
        from v04_run_models import env
        import requests
        e = env()
        self._url = e["READ_API_URL"]; self._key = e["READ_API_KEY"]
        self._requests = requests
        self._session = requests.Session()
        self.network_calls = 0

    def send(self, system, user, purpose):
        body = {"model": MODEL, "temperature": 0, "max_tokens": MAX_TOKENS,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        raw, err, usage, returned_model = "", None, {}, None
        self.network_calls += 1
        try:
            r = self._session.post(self._url, headers={"Authorization": "Bearer " + self._key},
                                   json=body, timeout=600)
            if r.status_code == 200:
                j = r.json()
                raw = j["choices"][0]["message"]["content"] or ""
                usage = j.get("usage", {}) or {}
                returned_model = j.get("model")
            else:
                err = f"http_{r.status_code}"
        except Exception as ex:   # noqa: BLE001  -- timeout/network = unknown; keep reservation, do not re-send
            err = f"error_{type(ex).__name__}"
        # usage ledger line (no prompt text, no key)
        with USAGE.open("a", encoding="utf8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "endpoint": "read", "model": MODEL,
                                "purpose": purpose, "error": err, "usage": usage}) + "\n")
        return {"raw": raw, "err": err, "usage": usage, "returned_model": returned_model}


# ---------------- leak guard ----------------
def leak_check(rows):
    """Stop condition: a direct answer leaked into system/user. For E path the ground-truth action/adjudicated status
    must NOT appear in the passages-only prompt. (O path legitimately contains the given statuses, so skip it.)"""
    bad = []
    # 'supported'/'advance_to_next_review' appear legitimately in the E-path rubric; the LEAK we guard against is the
    # O-path phrasing (the pre-adjudicated answer) ending up in a passages-only E prompt.
    answer_phrases = ("adjudicated status", "oracle", "correct action is", "the answer is")
    for r in rows:
        if r["path"] != "E":
            continue
        blob = (r["system"] + "\n" + r["user"]).lower()
        for tok in answer_phrases:
            if tok in blob:
                bad.append((ukey(r), tok))
    return bad


# ---------------- serial runner ----------------
def run(rows, guard, transport, real, raw_dir, results_path, block_tag=""):
    raw_dir.mkdir(parents=True, exist_ok=True)
    sent_keys = set()
    if results_path.exists():
        for l in results_path.open(encoding="utf8"):
            try: sent_keys.add(json.loads(l)["ukey"])
            except Exception: pass
    counts = {"planned": len(rows), "attempted": 0, "valid": 0, "invalid": 0, "unknown": 0,
              "skipped_already": 0, "unexecuted": 0}
    out = results_path.open("a", encoding="utf8")
    stopped = None
    for r in rows:
        k = ukey(r)
        if k in sent_keys:            # NO resume-resend of an already-logged logical request
            counts["skipped_already"] += 1
            continue
        # budget: reserve before send; stop (not error) if cap would be exceeded
        try:
            guard.reserve(k)
        except BudgetExceeded:
            counts["unexecuted"] += 1
            stopped = "budget_exhausted_before_reserve"
            break
        if not real:
            purpose = f"dla_offline_{k[:24]}"
        else:
            purpose = "dla_" + "_".join([r["case_id"], r["pack"], r["rule"], r["path"], str(r["replicate"])])
        counts["attempted"] += 1
        resp = transport.send(r["system"], r["user"], purpose)
        # PERSIST raw + returned model + usage BEFORE parsing
        raw_path = raw_dir / (k.replace("|", "__") + ".json")
        raw_path.write_text(json.dumps({"ukey": k, "case_id": r["case_id"], "pack": r["pack"], "rule": r["rule"],
            "path": r["path"], "replicate": r["replicate"], "full_request_sha256": r["full_request_sha256"],
            "requested_model": MODEL, "returned_model": resp.get("returned_model"),
            "usage": resp.get("usage"), "err": resp.get("err"), "raw": resp.get("raw")}, ensure_ascii=False, indent=2))
        usage = resp.get("usage") or {}
        tok = usage.get("total_tokens")
        err = resp.get("err")
        rec = {"ukey": k, "case_id": r["case_id"], "pack": r["pack"], "rule": r["rule"], "path": r["path"],
               "replicate": r["replicate"], "adjudicated_status1": r["adjudicated_status1"],
               "adjudicated_status2": r["adjudicated_status2"], "returned_model": resp.get("returned_model"),
               "usage_total": tok, "err": err}
        if err or tok is None:
            # unknown: keep the reservation (hold), do NOT settle as spent, do NOT re-send
            guard.hold_unknown(k)
            counts["unknown"] += 1
            rec["outcome"] = "unknown"; rec["invalid_reason"] = None
        else:
            guard.settle_success(k, r["full_request_sha256"], r["replicate"], tok)
            s1, s2, action, invalid = parse_action(resp.get("raw"), r["path"])
            if invalid:
                counts["invalid"] += 1
                rec.update({"outcome": "invalid", "invalid_reason": invalid,
                            "reported_status1": s1, "reported_status2": s2, "chosen_action": action})
            else:
                counts["valid"] += 1
                rec.update({"outcome": "valid", "invalid_reason": None,
                            "reported_status1": s1, "reported_status2": s2, "chosen_action": action})
        out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
        sent_keys.add(k)
    out.close()
    counts["unexecuted"] = counts["planned"] - counts["attempted"] - counts["skipped_already"]
    return counts, stopped


def load_rows():
    rows = [json.loads(l) for l in MANIFEST.open(encoding="utf8") if l.strip()]
    order = {c: i for i, c in enumerate(CASE_ORDER)}
    rows.sort(key=lambda r: (order.get(r["case_id"], 9), r["pack"], r["rule"], r["path"], r["replicate"]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline-check", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--case", default=None)
    a = ap.parse_args()

    rows = load_rows()
    # leak guard (stop condition)
    leaks = leak_check(rows)
    if leaks:
        print("STOP: answer leak detected in E-path prompts:", leaks[:5]); sys.exit(3)

    if a.offline_check:
        script = [
            {"raw": '{"fact1_status":"supported","fact2_status":"insufficient","action":"gather_more_information","citations":[{"source_id":"P1","quote":"x"}],"brief_reason":"ok"}',
             "err": None, "usage": {"prompt_tokens": 700, "completion_tokens": 120, "total_tokens": 820}, "returned_model": "gpt-6.1-sol"},
            {"raw": '{"action":"advance_to_next_review", "fact1_status": "oops"',  # malformed but usage known
             "err": None, "usage": {"prompt_tokens": 690, "completion_tokens": 40, "total_tokens": 730}, "returned_model": "gpt-6.1-sol"},
            {"raw": "", "err": "error_Timeout", "usage": {}, "returned_model": None},   # timeout -> unknown
        ]
        tmp_raw = HERE / "_offline_raw"; tmp_res = HERE / "_offline_results.jsonl"
        for p in (tmp_res,):
            if p.exists(): p.unlink()
        import shutil
        if tmp_raw.exists(): shutil.rmtree(tmp_raw)
        off_led = V4 / "repair" / "_offline_action.jsonl"
        for p in (off_led, off_led.with_suffix(".jsonl.lock")):
            if p.exists(): p.unlink()
        g = BudgetGuard({"action": TOKEN_CAP}, reserve_per_call=RESERVE_PER_CALL, ledger_path=off_led)
        ft = FakeActionTransport(script)
        sample = rows[:3]
        counts, stopped = run(sample, g, ft, real=False, raw_dir=tmp_raw, results_path=tmp_res, block_tag="offline")
        g.release_process_lock()
        # assertions
        recs = [json.loads(l) for l in tmp_res.open(encoding="utf8")]
        raws = list(tmp_raw.glob("*.json"))
        ok = {
            "network_calls_zero": ft.network_calls == 0,
            "raw_persisted_for_each_attempt": len(raws) == 3,
            "usage_not_lost": all((json.loads(p.read_text())["usage"] is not None) for p in raws),
            "no_auto_retry": ft.i == 3,  # exactly 3 sends for 3 rows
            "one_valid": sum(1 for r in recs if r["outcome"] == "valid") == 1,
            "one_invalid": sum(1 for r in recs if r["outcome"] == "invalid") == 1,
            "one_unknown": sum(1 for r in recs if r["outcome"] == "unknown") == 1,
            "metrics_can_read": all("chosen_action" in r or r["outcome"] != "valid" for r in recs),
        }
        import shutil as _sh
        _sh.rmtree(tmp_raw, ignore_errors=True); tmp_res.unlink(missing_ok=True)
        print(json.dumps({"offline_check": ok, "counts": counts}, ensure_ascii=False, indent=2))
        sys.exit(0 if all(ok.values()) else 1)

    if a.real:
        if a.case:
            rows = [r for r in rows if r["case_id"] == a.case]
        g = BudgetGuard({"action": TOKEN_CAP}, reserve_per_call=RESERVE_PER_CALL, ledger_path=LEDGER)
        tr = RealTransport()
        counts, stopped = run(rows, g, tr, real=True, raw_dir=RAW_DIR, results_path=RESULTS)
        snap = g.snapshot(); g.release_process_lock()
        print(json.dumps({"counts": counts, "stopped": stopped, "spent": snap["spent"],
                          "network_calls": tr.network_calls}, ensure_ascii=False, indent=2))
        return
    ap.print_help()


if __name__ == "__main__":
    main()
