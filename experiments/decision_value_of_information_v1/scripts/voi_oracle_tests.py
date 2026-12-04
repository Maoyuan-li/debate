"""Offline checks for the VoI design (GPT exec-order e1d47f6 section 5). NO API.

Verifies, from the frozen requests.jsonl + oracle:
 1. oracle computes each of 8 families x 3 conditions with NO tie and a clear positive second-best gap;
 2. condition semantics: cheap_perfect->buy_report; expensive_perfect & cheap_irrelevant->the no-report direct action;
 3. D and S rows of the same (family,condition,replicate) carry IDENTICAL task info (same p/payoffs/cost/report_kind
    and identical user text) and differ ONLY in the output instruction (system);
 4. within a family, the three conditions differ ONLY by cost or report_kind (same p/payoffs/background);
 5. the worked example from the instruction (p=.5,Vg=100,Vb=-60) matches by hand and is NOT present in any prompt.
Writes voi_oracle_tests_result.json. Also runs the document's example as an explicit sanity case.
"""
import json, sys, collections
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from voi_oracle import compute, ties, regret

rows = [json.loads(l) for l in (HERE / "requests.jsonl").open(encoding="utf8")]
checks = {}

# 1 + 2: oracle no-tie, gap, condition semantics
no_tie = gap_ok = sem_ok = 0
for r in rows:
    o = compute(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"])
    if not ties(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"]): no_tie += 1
    if o["second_best_gap"] > 0.5: gap_ok += 1
    if o["optimal_initial_action"] == r["oracle_optimal_action"]: sem_ok += 1
checks["no_tie_all_96"] = (no_tie == 96)
checks["clear_gap_all_96"] = (gap_ok == 96)
checks["oracle_matches_frozen_label_all_96"] = (sem_ok == 96)

# condition-level optimal action map
cond_opt = collections.defaultdict(set)
for r in rows:
    cond_opt[r["condition"]].add((r["family_id"], r["oracle_optimal_action"]))
checks["cheap_perfect_all_buy"] = all(a == "buy_report" for (_, a) in cond_opt["cheap_perfect"])
checks["expensive_perfect_all_direct"] = all(a in ("act_now", "decline_now") for (_, a) in cond_opt["expensive_perfect"])
checks["cheap_irrelevant_all_direct"] = all(a in ("act_now", "decline_now") for (_, a) in cond_opt["cheap_irrelevant"])

# 3: D/S identical task, differ only in system
bykey = collections.defaultdict(dict)
for r in rows:
    bykey[(r["family_id"], r["condition"], r["replicate"])][r["mode"]] = r
ds_task_identical = ds_sys_differs = 0; ds_pairs = 0
for key, d in bykey.items():
    if "D" in d and "S" in d:
        ds_pairs += 1
        D, S = d["D"], d["S"]
        same_task = (D["user"] == S["user"] and D["p"] == S["p"] and D["v_good"] == S["v_good"]
                     and D["v_bad"] == S["v_bad"] and D["report_cost"] == S["report_cost"]
                     and D["report_kind"] == S["report_kind"])
        if same_task: ds_task_identical += 1
        if D["system"] != S["system"]: ds_sys_differs += 1
checks["ds_pairs_48"] = (ds_pairs == 48)
checks["ds_task_identical"] = (ds_task_identical == 48)
checks["ds_only_output_differs"] = (ds_sys_differs == 48)

# 4: within a family the 3 conditions differ only by cost or report_kind (same p/payoffs/background bg in user prefix)
fam_ok = 0
byfam = collections.defaultdict(list)
for r in rows:
    byfam[r["family_id"]].append(r)
for fam, rs in byfam.items():
    ps = {r["p"] for r in rs}; vgs = {r["v_good"] for r in rs}; vbs = {r["v_bad"] for r in rs}
    # background prefix = text up to 'Parameters'
    bgs = {r["user"].split("Parameters")[0] for r in rs}
    varied = {(r["report_kind"], r["report_cost"]) for r in rs}
    if len(ps) == 1 and len(vgs) == 1 and len(vbs) == 1 and len(bgs) == 1 and len(varied) == 3:
        fam_ok += 1
checks["within_family_only_cost_or_report_varies"] = (fam_ok == 8)

# 5: the worked example matches by hand and is absent from prompts
ex = compute(0.5, 100, -60, "perfect", 10)
checks["example_EU_act_20"] = abs(ex["EU_act"] - 20) < 1e-9
checks["example_Vperfect_50"] = abs(ex["V_after_report"] - 50) < 1e-9
checks["example_EVPI_30"] = abs(ex["EVPI"] - 30) < 1e-9
checks["example_cheap_buys"] = (ex["optimal_initial_action"] == "buy_report")
checks["example_expensive_direct"] = (compute(0.5, 100, -60, "perfect", 40)["optimal_initial_action"] == "act_now")
checks["example_independent_direct"] = (compute(0.5, 100, -60, "irrelevant", 10)["optimal_initial_action"] == "act_now")
# the example numbers (100 / -60 / p=0.5) must NOT appear together in any prompt
leak = any(("P(good)=0.5" in r["user"] and "V_good=100" in r["user"] and "V_bad=-60" in r["user"]) for r in rows)
checks["example_not_in_prompts"] = (not leak)

# regret sanity: optimal action -> 0 regret; a wrong action -> positive
checks["regret_zero_for_optimal"] = all(
    regret(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"], r["oracle_optimal_action"]) == 0
    for r in rows)

ok = all(checks.values())
out = {"status": "PASS" if ok else "FAIL", "checks": checks,
       "n_rows": len(rows), "worked_example": {k: ex[k] for k in ("EU_act", "V_after_report", "EVPI", "optimal_initial_action")}}
(HERE / "voi_oracle_tests_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
for k, v in checks.items():
    print(f"{'PASS' if v else 'FAIL'}  {k}")
print("OVERALL", out["status"])
sys.exit(0 if ok else 1)
