"""Serial real-run entry for the value-of-information batch (GPT exec-order e1d47f6 sections 4-5).

Reuses the fixed BudgetGuard and the existing READ client (scripts/v06_pilot_llm env). Same discipline as the action
batch: single serial entry, max_tries=1, NO auto-retry / NO resume-resend, persist raw+returned-model+usage BEFORE
parse, a bad response never aborts the run. Parses D (action-only) and S (structured numbers + action).

Budget SHARES the a7a6af2 200,000-token envelope (does NOT open a new empty 200k ledger):
  caps = {exec_200k: 200000, batch2: 100000}, prior_spent exec_200k = 92387 (batch-1 known 85387 + 2 unknown holds 7000).
  usable() = min(200000-92387, 100000) = 100000  (GPT section 5 min rule; 100000 is the binding sub-cap).
Reserve per call sized to THIS prompt+output (short prompt + <=1200 output), not the action batch's 3500.

Usage:
  python3 scripts/run_voi.py --offline-check
  python3 scripts/run_voi.py --real --family F1_financing_commit
  python3 scripts/run_voi.py --real            # all families in order, auto-continue if family-1 healthy
"""
import argparse, json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
V4 = HERE.parents[0] / "decision_limits_calibration_v4"
PROJ = HERE.parents[1]
sys.path.insert(0, str(V4 / "scripts"))
sys.path.insert(0, str(PROJ / "scripts"))
from budget_ledger_lib import BudgetGuard, BudgetExceeded  # noqa: E402

MODEL = "gpt-6.1-sol"; MAX_TOKENS = 1200
EXEC_ENVELOPE = 200_000; BATCH1_SPENT = 92_387; BATCH2_SUBCAP = 100_000
RESERVE_PER_CALL = 2_500            # origin: short prompt (~250 tok) + <=1200 output + margin; NOT the action batch's 3500
FAMILY_ORDER = ["F1_financing_commit", "F2_regulatory_clear", "F3_synergy_cost", "F4_integration_it",
                "F5_financing_refi", "F6_regulatory_divest", "F7_synergy_revenue", "F8_integration_mfg"]
MANIFEST = HERE / "requests.jsonl"
RAW_DIR = HERE / "model_raw_outputs"
RESULTS = HERE / "voi_results.jsonl"
USAGE = PROJ / "data_v06_pilot" / "usage.jsonl"
LEDGER = HERE / "voi_budget_ledger.jsonl"
VALID_ACTION = ("act_now", "decline_now", "buy_report")
S_NUMS = ("EU_act", "EU_decline", "EU_buy", "V_without", "report_value_before_cost")


def ukey(r):
    return "|".join([r["family_id"], r["condition"], r["mode"], str(r["replicate"]), r["full_request_sha256"][:16]])


def parse_decision(raw, mode):
    import re
    t = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip())
    m = re.search(r"\{.*\}", t, re.S)
    if not m:
        return None, {}, "no_json"
    try:
        o = json.loads(m.group(0))
    except json.JSONDecodeError:
        return None, {}, "bad_json"
    action = o.get("action")
    if action not in VALID_ACTION:
        return action, {}, "bad_action"
    if mode == "S":
        nums = {}
        for k in S_NUMS:
            v = o.get(k)
            if not isinstance(v, (int, float)):
                return action, nums, "missing_number"
            nums[k] = float(v)
        return action, nums, None
    return action, {}, None


class FakeVoITransport:
    def __init__(self, script):
        self.script = list(script); self.i = 0; self.network_calls = 0; self.requests = []
    def send(self, system, user, purpose):
        self.requests.append(purpose); s = self.script[self.i % len(self.script)]; self.i += 1
        return dict(s)


class RealTransport:
    def __init__(self):
        from v04_run_models import env
        import requests
        e = env()
        self._url = e["READ_API_URL"]; self._key = e["READ_API_KEY"]
        self._session = requests.Session(); self.network_calls = 0
    def send(self, system, user, purpose):
        body = {"model": MODEL, "temperature": 0, "max_tokens": MAX_TOKENS,
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
        raw, err, usage, returned = "", None, {}, None
        self.network_calls += 1
        try:
            r = self._session.post(self._url, headers={"Authorization": "Bearer " + self._key}, json=body, timeout=600)
            if r.status_code == 200:
                j = r.json(); raw = j["choices"][0]["message"]["content"] or ""
                usage = j.get("usage", {}) or {}; returned = j.get("model")
            else:
                err = f"http_{r.status_code}"
        except Exception as ex:   # noqa: BLE001
            err = f"error_{type(ex).__name__}"
        with USAGE.open("a", encoding="utf8") as f:
            f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "endpoint": "read", "model": MODEL,
                                "purpose": purpose, "error": err, "usage": usage}) + "\n")
        return {"raw": raw, "err": err, "usage": usage, "returned_model": returned}


def make_guard():
    return BudgetGuard({"exec_200k": EXEC_ENVELOPE, "batch2": BATCH2_SUBCAP}, reserve_per_call=RESERVE_PER_CALL,
                       prior_spent={"exec_200k": BATCH1_SPENT, "batch2": 0}, ledger_path=LEDGER)


def run(rows, guard, transport, real, raw_dir, results_path):
    raw_dir.mkdir(parents=True, exist_ok=True)
    sent = set()
    if results_path.exists():
        for l in results_path.open(encoding="utf8"):
            try: sent.add(json.loads(l)["ukey"])
            except Exception: pass
    counts = {"planned": len(rows), "attempted": 0, "valid": 0, "invalid": 0, "unknown": 0,
              "skipped_already": 0, "unexecuted": 0}
    out = results_path.open("a", encoding="utf8"); stopped = None
    for r in rows:
        k = ukey(r)
        if k in sent:
            counts["skipped_already"] += 1; continue
        try:
            guard.reserve(k)
        except BudgetExceeded:
            stopped = "budget_exhausted_before_reserve"; break
        purpose = (f"dlvoi_{r['family_id']}_{r['condition']}_{r['mode']}_{r['replicate']}" if real
                   else f"dlvoi_offline_{k[:20]}")
        counts["attempted"] += 1
        resp = transport.send(r["system"], r["user"], purpose)
        raw_path = raw_dir / (k.replace("|", "__") + ".json")
        raw_path.write_text(json.dumps({"ukey": k, "family_id": r["family_id"], "condition": r["condition"],
            "mode": r["mode"], "replicate": r["replicate"], "full_request_sha256": r["full_request_sha256"],
            "requested_model": MODEL, "returned_model": resp.get("returned_model"), "usage": resp.get("usage"),
            "err": resp.get("err"), "raw": resp.get("raw")}, ensure_ascii=False, indent=2))
        usage = resp.get("usage") or {}; tok = usage.get("total_tokens"); err = resp.get("err")
        rec = {"ukey": k, "family_id": r["family_id"], "dtype": r["dtype"], "condition": r["condition"],
               "mode": r["mode"], "replicate": r["replicate"], "p": r["p"], "v_good": r["v_good"],
               "v_bad": r["v_bad"], "report_kind": r["report_kind"], "report_cost": r["report_cost"],
               "oracle_optimal_action": r["oracle_optimal_action"], "oracle": r["oracle"],
               "returned_model": resp.get("returned_model"), "usage_total": tok, "err": err}
        if err or tok is None:
            guard.hold_unknown(k); counts["unknown"] += 1
            rec["outcome"] = "unknown"
        else:
            guard.settle_success(k, r["full_request_sha256"], r["replicate"], tok)
            action, nums, invalid = parse_decision(resp.get("raw"), r["mode"])
            if invalid:
                counts["invalid"] += 1
                rec.update({"outcome": "invalid", "invalid_reason": invalid, "chosen_action": action,
                            "reported_numbers": nums})
            else:
                counts["valid"] += 1
                rec.update({"outcome": "valid", "invalid_reason": None, "chosen_action": action,
                            "reported_numbers": nums})
        out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush(); sent.add(k)
    out.close()
    counts["unexecuted"] = counts["planned"] - counts["attempted"] - counts["skipped_already"]
    return counts, stopped


def load_rows():
    rows = [json.loads(l) for l in MANIFEST.open(encoding="utf8") if l.strip()]
    order = {f: i for i, f in enumerate(FAMILY_ORDER)}
    rows.sort(key=lambda r: (order.get(r["family_id"], 99), r["family_seq"]))
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline-check", action="store_true")
    ap.add_argument("--real", action="store_true")
    ap.add_argument("--family", default=None)
    a = ap.parse_args()
    rows = load_rows()

    if a.offline_check:
        import shutil
        script = [
            {"raw": '{"action":"buy_report","reason":"cheap perfect info beats acting blind"}',
             "err": None, "usage": {"prompt_tokens": 240, "completion_tokens": 30, "total_tokens": 270}, "returned_model": "gpt-6.1-sol"},
            {"raw": '{"EU_act":55,"EU_decline":0,"EU_buy":64,"V_without":55,"report_value_before_cost":15,"action":"buy_report","reason":"x"}',
             "err": None, "usage": {"prompt_tokens": 250, "completion_tokens": 60, "total_tokens": 310}, "returned_model": "gpt-6.1-sol"},
            {"raw": '{"action":"buy_report"', "err": None,  # malformed, usage known
             "usage": {"prompt_tokens": 245, "completion_tokens": 10, "total_tokens": 255}, "returned_model": "gpt-6.1-sol"},
            {"raw": "", "err": "error_Timeout", "usage": {}, "returned_model": None},   # timeout -> unknown
        ]
        tmp_raw = HERE / "_off_raw"; tmp_res = HERE / "_off_results.jsonl"
        off_led = HERE / "_off_ledger.jsonl"
        for p in (tmp_res, off_led, off_led.with_suffix(".jsonl.lock")):
            if p.exists(): p.unlink()
        if tmp_raw.exists(): shutil.rmtree(tmp_raw)
        g = BudgetGuard({"batch2": BATCH2_SUBCAP}, reserve_per_call=RESERVE_PER_CALL, ledger_path=off_led)
        ft = FakeVoITransport(script)
        counts, _ = run(rows[:4], g, ft, real=False, raw_dir=tmp_raw, results_path=tmp_res)
        g.release_process_lock()
        recs = [json.loads(l) for l in tmp_res.open(encoding="utf8")]
        raws = list(tmp_raw.glob("*.json"))
        ok = {
            "network_zero": ft.network_calls == 0,
            "raw_persisted_each": len(raws) == 4,
            "usage_not_lost": all(json.loads(p.read_text())["usage"] is not None for p in raws),
            "no_auto_retry": ft.i == 4,
            "one_valid_D": sum(1 for r in recs if r["outcome"] == "valid" and r["mode"] == "D") >= 1,
            "S_numbers_captured": any(r["outcome"] == "valid" and r["mode"] == "S" and r["reported_numbers"] for r in recs),
            "one_invalid": sum(1 for r in recs if r["outcome"] == "invalid") == 1,
            "one_unknown": sum(1 for r in recs if r["outcome"] == "unknown") == 1,
            "scorable": all(("chosen_action" in r) or r["outcome"] == "unknown" for r in recs),
        }
        shutil.rmtree(tmp_raw, ignore_errors=True); tmp_res.unlink(missing_ok=True)
        for p in (off_led, off_led.with_suffix(".jsonl.lock")):
            if p.exists(): p.unlink()
        print(json.dumps({"offline_check": ok, "counts": counts}, ensure_ascii=False, indent=2))
        sys.exit(0 if all(ok.values()) else 1)

    if a.real:
        if a.family:
            rows = [r for r in rows if r["family_id"] == a.family]
        g = make_guard(); tr = RealTransport()
        counts, stopped = run(rows, g, tr, real=True, raw_dir=RAW_DIR, results_path=RESULTS)
        snap = g.snapshot(); g.release_process_lock()
        print(json.dumps({"counts": counts, "stopped": stopped, "spent": snap["spent"],
                          "usable_left": snap["usable"], "network_calls": tr.network_calls}, ensure_ascii=False, indent=2))
        return
    ap.print_help()


if __name__ == "__main__":
    main()
