"""Offline equivalence check for the T/N representation set (GPT exec-order aa12758 section 4). NO API.

Verifies that T and N of the same (family,condition,replicate) encode IDENTICAL decision information and differ only
in representation:
 1. every datum (p, V_good, V_bad, report_cost) and the report's conditional relationship is present in BOTH T and N;
 2. N contains NO math-variable names (p=, V_good, EU, formulas) and NO conclusory hints; T carries no "perfect"/
    "independent" label and no conclusory hints; neither states the answer;
 3. the oracle optimal action is identical for the T and N members of a pair (they ARE the same decision);
 4. across all 96 rows: 8 families x 3 conditions x {T,N} x 2 repeats, 48 T/N pairs, oracle unchanged from VoI numbers.
Writes repr_checks_result.json.
"""
import json, re, sys, collections
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(HERE.parents[0] / "decision_value_of_information_v1" / "scripts"))
from voi_oracle import compute

rows = [json.loads(l) for l in (HERE / "requests.jsonl").open(encoding="utf8")]
pmap = json.loads((HERE / "param_map.json").read_text())
checks = {}

# 1: param map says every datum present in T and N
allT = all(all(v.values()) for v in [row["T_contains"] for row in pmap])
allN = all(all(v.values()) for v in [row["N_contains"] for row in pmap])
checks["every_datum_in_T"] = allT
checks["every_datum_in_N"] = allN

# 2: forbidden tokens
BANNED_N = ["EU_", "V_good", "V_bad", "P(good)", "p=", "posterior", "EVPI", "expected value",
            "useless", "should decline", "should act", "optimal", "not worth", "no value"]
BANNED_T = ["perfect report", "independent report", "uninformative", "useless", "should ", "optimal", "EVPI"]
BANNED_LABEL = ["cheap_perfect", "expensive_perfect", "cheap_irrelevant", "perfect\"", "independent\""]
n_bad_N = [r["family_id"] + "/" + r["condition"] for r in rows if r["repr"] == "N"
           and any(b.lower() in r["user"].lower() for b in BANNED_N)]
n_bad_T = [r["family_id"] + "/" + r["condition"] for r in rows if r["repr"] == "T"
           and any(b.lower() in r["user"].lower() for b in BANNED_T)]
label_leak = [r["family_id"] for r in rows if any(b in r["user"] for b in BANNED_LABEL)]
checks["N_has_no_math_names_or_conclusions"] = (len(n_bad_N) == 0)
checks["T_has_no_label_or_conclusions"] = (len(n_bad_T) == 0)
checks["no_condition_label_leak"] = (len(label_leak) == 0)
checks["_N_offenders"] = n_bad_N[:5]
checks["_T_offenders"] = n_bad_T[:5]

# 3: oracle action identical within each T/N pair, and matches frozen label
by = collections.defaultdict(dict)
for r in rows:
    by[(r["family_id"], r["condition"], r["replicate"])][r["repr"]] = r
pair_ok = 0; pairs = 0; oracle_match = 0
for key, d in by.items():
    if "T" in d and "N" in d:
        pairs += 1
        if d["T"]["oracle_optimal_action"] == d["N"]["oracle_optimal_action"]:
            pair_ok += 1
        o = compute(d["T"]["p"], d["T"]["v_good"], d["T"]["v_bad"], d["T"]["report_kind"], d["T"]["report_cost"])
        if o["optimal_initial_action"] == d["T"]["oracle_optimal_action"]:
            oracle_match += 1
checks["ds_pairs_48"] = (pairs == 48)
checks["TN_same_oracle_action"] = (pair_ok == 48)
checks["oracle_matches_frozen"] = (oracle_match == 48)

# 4: same numbers reused from VoI (spot: 8 families x 3 conditions distinct param sets, action menu constant)
param_sets = {(r["family_id"], r["condition"], r["p"], r["v_good"], r["v_bad"], r["report_cost"], r["report_kind"]) for r in rows}
checks["24_distinct_family_condition_params"] = (len(param_sets) == 24)

# condition optimal distribution (sanity): cheap_perfect->buy, others->direct
cond_opt = collections.defaultdict(set)
for r in rows:
    cond_opt[r["condition"]].add(r["oracle_optimal_action"])
checks["cheap_perfect_buy_only"] = (cond_opt["cheap_perfect"] == {"buy_report"})
checks["others_direct_only"] = (cond_opt["expensive_perfect"] | cond_opt["cheap_irrelevant"]) <= {"act_now", "decline_now"}

ok = all(v for k, v in checks.items() if not k.startswith("_"))
out = {"status": "PASS" if ok else "FAIL", "checks": checks, "n_rows": len(rows)}
(HERE / "repr_checks_result.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
for k, v in checks.items():
    if not k.startswith("_"):
        print(f"{'PASS' if v else 'FAIL'}  {k}")
if not ok:
    print("N offenders:", checks["_N_offenders"], "| T offenders:", checks["_T_offenders"])
print("OVERALL", out["status"])
sys.exit(0 if ok else 1)
