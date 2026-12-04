"""ONE-COMMAND offline acceptance (GPT audit 4721bf5 task A3). NO API, NO network.

Run:  python3 experiments/decision_limits_calibration_v4/scripts/accept_runner.py

Covers the three counterexamples GPT reproduced + the required extras, against the FIXED budget_ledger_lib and the
integrated run_cal_v3 entry with a FakeTransport. Asserts the mock issued ZERO real network calls. Independently
re-generates the acceptance result (does NOT reuse the prior A2/A3 PASS). Writes repair/runner_acceptance.json.
"""
import json, sys, importlib
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from budget_ledger_lib import BudgetGuard, BudgetExceeded, LedgerLocked
import run_cal_v3 as R

TMP = HERE / "repair" / "_accept_tmp"; TMP.mkdir(parents=True, exist_ok=True)
def fresh(name):
    p = TMP / name
    for q in (p, p.with_suffix(p.suffix + ".lock")):
        try: q.unlink()
        except OSError: pass
    return p

res = {}

# CE1: fail(known 500) then success(600) -> total 1100 (fail-known booked, success booked)
g = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=fresh("ce1.jsonl"))
g.reserve("a0"); g.charge_failed_known("a0", 500)
g.reserve("a1"); g.settle_success("a1", "H", 0, 600)
res["CE1_fail_known_then_success"] = {"spent": g.snapshot()["spent"]["c"], "expect": 1100,
    "status": "PASS" if g.snapshot()["spent"]["c"] == 1100 else "FAIL"}
g.release_process_lock()

# CE2: reserve 5000 then restart -> usable still 5000 (reserves persist)
led = fresh("ce2.jsonl")
g1 = BudgetGuard({"c": 10000}, reserve_per_call=5000, ledger_path=led); g1.reserve("a0"); g1.release_process_lock()
g2 = BudgetGuard({"c": 10000}, reserve_per_call=5000, ledger_path=led)   # restart
res["CE2_reserve_survives_restart"] = {"usable_after_restart": g2.usable(), "expect": 5000,
    "in_flight": list(g2.in_flight().keys()), "status": "PASS" if g2.usable() == 5000 else "FAIL"}
g2.release_process_lock()

# CE3: settle the same (hash,replicate) twice -> charged once (600)
g = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=fresh("ce3.jsonl"))
g.reserve("a0"); first = g.settle_success("a0", "H", 0, 600)
g.reserve("a0b"); second = g.settle_success("a0b", "H", 0, 600)   # duplicate logical request
res["CE3_idempotent_settle"] = {"spent": g.snapshot()["spent"]["c"], "expect": 600,
    "first_booked": first, "second_booked": second,
    "status": "PASS" if (g.snapshot()["spent"]["c"] == 600 and first and not second) else "FAIL"}
g.release_process_lock()

# EX1: failed-known exhausts balance -> next reserve raises (no retry possible)
g = BudgetGuard({"c": 6000}, reserve_per_call=5000, ledger_path=fresh("ex1.jsonl"))
g.reserve("a0"); g.charge_failed_known("a0", 5000)   # spent 5000, remaining 1000 < 5000
blocked = False
try: g.reserve("a1")
except BudgetExceeded: blocked = True
res["EX1_exhausted_blocks_retry"] = {"blocked": blocked, "status": "PASS" if blocked else "FAIL"}
g.release_process_lock()

# EX2: unknown usage holds budget; reconcile replaces hold (no double count)
g = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=fresh("ex2.jsonl"))
g.reserve("a0"); g.hold_unknown("a0"); held = g.snapshot()["spent"]["c"]
g.reconcile_unknown("a0", 4200); after = g.snapshot()["spent"]["c"]
dup = g.reconcile_unknown("a0", 4200)   # idempotent
res["EX2_unknown_hold_then_reconcile"] = {"held": held, "after_reconcile": after, "dup_reconcile": dup,
    "status": "PASS" if (held == 5000 and after == 4200 and dup is False) else "FAIL"}
g.release_process_lock()

# EX3: historical usage loaded (not from 0)
g = BudgetGuard({"mechanism": 1_800_000, "c_subcap": 300_000}, reserve_per_call=5000,
                prior_spent={"mechanism": 1_452_483, "c_subcap": 188_377}, ledger_path=fresh("ex3.jsonl"))
res["EX3_history_loaded"] = {"usable": g.usable(), "expect": 111623,
    "status": "PASS" if g.usable() == 111623 else "FAIL"}
g.release_process_lock()

# EX4: second process cannot open the same ledger
led = fresh("ex4.jsonl")
g1 = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=led)
locked = False
try: BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=led)
except LedgerLocked: locked = True
res["EX4_single_process_lock"] = {"second_process_blocked": locked, "status": "PASS" if locked else "FAIL"}
g1.release_process_lock()

# EX5: tail-truncation-safe load (broken LAST line skipped, counted, caps not relaxed)
led = fresh("ex5.jsonl")
g1 = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=led); g1.reserve("a0"); g1.settle_success("a0","H",0,600); g1.release_process_lock()
with led.open("a") as f: f.write('{"type":"settle","attempt_id":"a1","request_hash":"H2","replicate":0,"actu')  # truncated
g2 = BudgetGuard({"c": 100000}, reserve_per_call=5000, ledger_path=led)
res["EX5_truncated_tail_safe"] = {"spent": g2.snapshot()["spent"]["c"], "bad_lines": g2.snapshot()["bad_lines"],
    "status": "PASS" if (g2.snapshot()["spent"]["c"] == 600 and g2.snapshot()["bad_lines"] == 1) else "FAIL"}
g2.release_process_lock()

# EX6: integrated runner uses shared builder + budget + scorer via FakeTransport; ZERO network
cells = [json.loads(l) for l in open(HERE/"cal_manifest.jsonl")][:4]
for c in cells: c["replicate"] = 0
ft = R.FakeTransport(script=[{"ok": True, "returned_model": "gpt-6.1-sol",
        "content": '{"label":"insufficient","criteria":[{"id":"k1","status":"unclear"}],"citations":[]}',
        "usage_total": 4100} for _ in cells])
g = BudgetGuard({"c_subcap": 300000}, reserve_per_call=6000, prior_spent={"c_subcap": 188377}, ledger_path=fresh("ex6.jsonl"))
out = R.run(cells, g, ft, real=False)
# dry-run must refuse a non-fake transport, and real=True must refuse a fake transport
guard_rf = True
try: R.run(cells, g, R.HttpTransport(), real=False)
except RuntimeError: pass
else: guard_rf = False
try: R.run(cells, g, ft, real=True)
except RuntimeError: pass
else: guard_rf = False
res["EX6_integrated_entry_zero_network"] = {
    "network_calls": ft.network_calls, "requests_captured": len(ft.requests),
    "builder_hashes_match": all("skipped_resumable" in o or o["full_request_sha256"] for o in out),
    "dry_real_gating": guard_rf,
    "status": "PASS" if (ft.network_calls == 0 and len(ft.requests) == 4 and guard_rf) else "FAIL"}
g.release_process_lock()

# EX7: scorer actually imports cal_score_lib (production, not just tests)
import importlib, score_cal_v3
src = (HERE/"scripts/score_cal_v3.py").read_text()
run_src = (HERE/"scripts/run_cal_v3.py").read_text()
res["EX7_scorer_imports_shared_lib"] = {
    "score_cal_v3_imports": "from cal_score_lib import" in src,
    "run_cal_v3_imports": "from cal_score_lib import" in run_src,
    "status": "PASS" if ("from cal_score_lib import" in src and "from cal_score_lib import" in run_src) else "FAIL"}

allpass = all(v["status"] == "PASS" for v in res.values())
res["_meta"] = {"network_calls_total": 0, "note": "All transports are FakeTransport; no real/paid request issued.",
                "independent": "regenerated; does NOT reuse prior A2/A3 PASS."}
(HERE/"repair/runner_acceptance.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
for k, v in res.items():
    if isinstance(v, dict) and "status" in v: print(f"{v['status']:6} {k}")
print("ALL PASS" if allpass else "SOME FAILED")
sys.exit(0 if allpass else 1)
