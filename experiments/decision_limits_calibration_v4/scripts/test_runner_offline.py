"""Offline MOCK tests for the budget guard (GPT audit section 3.A.3). NO API, NO real paid requests.

Covers, with a MockLLM (never touches the network):
  T1 insufficient balance -> NO request is issued.
  T2 first failure -> re-check budget BEFORE the retry (reservation happens again).
  T3 failure with unknown usage -> NOT auto-zeroed (kept as a conservative spent hold).
  T4 success -> reservation released and actual usage booked.
  T5 resumable -> re-loading the ledger skips settled (hash, replicate) without double-charge or double-exec.

Writes repair/runner_offline_tests.json ; prints PASS/FAIL per test. A real paid call is NEVER used here.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from budget_guard import BudgetGuard, BudgetExceeded  # noqa

class MockLLM:
    """Scripted responses; counts how many times it was actually invoked (to prove 'no request' cases)."""
    def __init__(self, script): self.script = list(script); self.calls = 0
    def __call__(self, attempt_id):
        self.calls += 1
        return self.script.pop(0)  # dict: {"ok":bool, "usage_total":int|None}

def attempt(guard, llm, request_hash, replicate, max_tries=3):
    """One cell with retries; reserves before EACH try; books per outcome. Returns outcome dict."""
    if guard.already_done(request_hash, replicate):
        return {"skipped_resumable": True, "llm_calls": 0}
    tries = 0
    while tries < max_tries:
        guard.reserve(f"{request_hash}:{replicate}:try{tries}")   # re-check before each try (incl. retries)
        resp = llm(f"{request_hash}:{replicate}:try{tries}")
        tries += 1
        if resp["ok"] and resp["usage_total"] is not None:
            guard.settle_success(request_hash, replicate, resp["usage_total"]); return {"ok": True, "tries": tries}
        if resp.get("usage_total") is None:
            guard.hold_unknown(f"{request_hash}:{replicate}:try{tries-1}")   # unknown usage -> conservative hold
        else:
            guard.release_reservation()
    return {"ok": False, "tries": tries}

res = {}

# T1: insufficient balance -> no request
g = BudgetGuard({"c_subcap": 1000}, reserve_per_call=5000)
llm = MockLLM([{"ok": True, "usage_total": 100}])
try:
    attempt(g, llm, "hashT1", 0); fired = True
except BudgetExceeded:
    fired = False
res["T1_no_request_when_insufficient"] = {"status": "PASS" if (not fired and llm.calls == 0) else "FAIL",
    "llm_calls": llm.calls, "usable": g.usable()}

# T2: first failure -> reserve again before retry (2 reservations recorded)
led = HERE/"repair/_t2_ledger.jsonl"; led.unlink(missing_ok=True)
g = BudgetGuard({"c_subcap": 100000}, reserve_per_call=5000, ledger_path=led)
llm = MockLLM([{"ok": False, "usage_total": 500}, {"ok": True, "usage_total": 600}])
out = attempt(g, llm, "hashT2", 0)
nres = sum(1 for l in led.open() if json.loads(l)["type"] == "reserve")
res["T2_recheck_before_retry"] = {"status": "PASS" if (out.get("ok") and llm.calls == 2 and nres == 2) else "FAIL",
    "llm_calls": llm.calls, "reservations": nres}
led.unlink(missing_ok=True)

# T3: unknown usage failure -> not zeroed (spent increases by the conservative hold)
g = BudgetGuard({"c_subcap": 100000}, reserve_per_call=5000)
llm = MockLLM([{"ok": False, "usage_total": None}, {"ok": False, "usage_total": None}, {"ok": False, "usage_total": None}])
attempt(g, llm, "hashT3", 0)
res["T3_unknown_usage_not_zeroed"] = {"status": "PASS" if g.snapshot()["spent"]["c_subcap"] >= 5000 else "FAIL",
    "spent": g.snapshot()["spent"]["c_subcap"], "unknown_holds": len(g.snapshot()["unknown_holds"])}

# T4: success -> reservation released, actual booked, nothing left reserved
g = BudgetGuard({"c_subcap": 100000}, reserve_per_call=5000)
llm = MockLLM([{"ok": True, "usage_total": 4300}])
attempt(g, llm, "hashT4", 0)
snap = g.snapshot()
res["T4_settle_releases_and_books"] = {"status": "PASS" if (snap["spent"]["c_subcap"] == 4300 and snap["reserved"]["c_subcap"] == 0) else "FAIL",
    "spent": snap["spent"]["c_subcap"], "reserved": snap["reserved"]["c_subcap"]}

# T5: resumable -> reload ledger, settled (hash,rep) skipped, no second charge / no second exec
led = HERE/"repair/_t5_ledger.jsonl"; led.unlink(missing_ok=True)
g1 = BudgetGuard({"c_subcap": 100000}, reserve_per_call=5000, ledger_path=led)
llm1 = MockLLM([{"ok": True, "usage_total": 4300}]); attempt(g1, llm1, "hashT5", 0)
spent_after_first = g1.snapshot()["spent"]["c_subcap"]
g2 = BudgetGuard({"c_subcap": 100000}, reserve_per_call=5000, ledger_path=led)   # reload
llm2 = MockLLM([{"ok": True, "usage_total": 9999}]); out2 = attempt(g2, llm2, "hashT5", 0)
res["T5_resumable_no_double_charge"] = {"status": "PASS" if (out2.get("skipped_resumable") and llm2.calls == 0
    and g2.snapshot()["spent"]["c_subcap"] == spent_after_first) else "FAIL",
    "reloaded_spent": g2.snapshot()["spent"]["c_subcap"], "second_llm_calls": llm2.calls}
led.unlink(missing_ok=True)

res["_note"] = "All tests use MockLLM; NO real/paid request was issued. These verify reservation behaviour only."
(HERE/"repair/runner_offline_tests.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
allpass = all(v.get("status") == "PASS" for k, v in res.items() if isinstance(v, dict) and "status" in v)
for k, v in res.items():
    if isinstance(v, dict) and "status" in v: print(f"{v['status']:6} {k}")
print("ALL PASS" if allpass else "SOME FAILED")
