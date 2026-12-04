"""Score the T/N representation run and answer GPT exec-order aa12758 section 5. NO API.

Reports: planned/attempted/schema-valid(action_parsable)/invalid/unknown/unexecuted (complete-format AND action-only
dual denominators); T and N action accuracy + regret + regret/(V_good-V_bad); the 48 T/N pairs classified
both-correct / only-T / only-N / both-wrong / unassessable; shown by the 8 families (96 calls are NOT 96 independent
environments). For any only-T-correct or only-N-correct pair, flags it for an equivalence/‑reason follow-up and marks
the cause 'unresolved' rather than inferring a mechanism. Delivers even with zero effect.
"""
import json, collections, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
sys.path.insert(0, str(HERE.parents[0] / "decision_value_of_information_v1" / "scripts"))
from voi_oracle import regret

rows = [json.loads(l) for l in (HERE / "repr_results.jsonl").open(encoding="utf8")]
parsable = [r for r in rows if r["outcome"] == "action_parsable"]

acct = {"planned": 96, "attempted": sum(1 for r in rows),
        "action_parsable": len(parsable),
        "with_reason_sentence": sum(1 for r in parsable if r.get("has_reason")),
        "invalid": sum(1 for r in rows if r["outcome"] == "invalid"),
        "unknown": sum(1 for r in rows if r["outcome"] == "unknown"),
        "unexecuted": 96 - len(rows)}

def acc(mode):
    sub = [r for r in parsable if r["repr"] == mode]
    ok = sum(1 for r in sub if r["chosen_action"] == r["oracle_optimal_action"])
    return {"denominator_action_parsable": len(sub), "correct": ok, "wrong": len(sub) - ok,
            "accuracy": round(ok / len(sub), 4) if sub else None}

report = {"accounting": acct, "model": "gpt-6.1-sol",
          "dual_denominator_note": "action-only accuracy uses action_parsable cells; a missing reason sentence never "
                                    "drops a recognizable action. No complete-format/action-only divergence here because "
                                    "both T and N asked only for action+reason.",
          "scope": "8 counterfactual families, risk-neutral, one-shot report; 96 calls are not 96 independent environments.",
          "T_structured": acc("T"), "N_natural_language": acc("N")}

# regret
regs = [regret(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"], r["chosen_action"]) for r in parsable]
regs = [x for x in regs if x is not None]
report["regret"] = {"mean": round(sum(regs) / len(regs), 6) if regs else None, "max": max(regs, default=None),
                    "normalized_mean": round(sum(
                        regret(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"], r["chosen_action"]) /
                        (r["v_good"] - r["v_bad"]) for r in parsable) / len(parsable), 6) if parsable else None}

# 48 T/N pairs
by = collections.defaultdict(dict)
for r in parsable:
    by[(r["family_id"], r["condition"], r["replicate"])][r["repr"]] = r
cls = collections.Counter(); only_detail = []; unassessable = 0
for key, d in by.items():
    if "T" in d and "N" in d:
        t_ok = d["T"]["chosen_action"] == d["T"]["oracle_optimal_action"]
        n_ok = d["N"]["chosen_action"] == d["N"]["oracle_optimal_action"]
        label = ("both_correct" if t_ok and n_ok else "only_T_correct" if t_ok else
                 "only_N_correct" if n_ok else "both_wrong")
        cls[label] += 1
        if label in ("only_T_correct", "only_N_correct"):
            only_detail.append({"cell": key, "T": d["T"]["chosen_action"], "N": d["N"]["chosen_action"],
                                "oracle": d["T"]["oracle_optimal_action"], "cause": "unresolved",
                                "note": "numbers verified equivalent by repr_checks; reason text needs manual read before any mechanism claim"})
    else:
        unassessable += 1   # a T or N member missing (e.g. unknown)
report["TN_pairs"] = {"complete_pairs": sum(cls.values()), "classification": dict(cls),
                      "unassessable_pairs_missing_member": unassessable, "only_one_side_detail": only_detail}

# by-family view
fam = collections.defaultdict(lambda: {"T_ok": 0, "T_n": 0, "N_ok": 0, "N_n": 0})
for r in parsable:
    k = "T_" if r["repr"] == "T" else "N_"
    fam[r["family_id"]][k + "n"] += 1
    if r["chosen_action"] == r["oracle_optimal_action"]:
        fam[r["family_id"]][k + "ok"] += 1
report["by_family"] = {f: v for f, v in sorted(fam.items())}

# repeat stability (action) by (family,condition,repr)
reps = collections.defaultdict(list)
for r in parsable:
    reps[(r["family_id"], r["condition"], r["repr"])].append(r["chosen_action"])
elig = {k: v for k, v in reps.items() if len(v) >= 2}
mixed = {"|".join(k): v for k, v in elig.items() if len(set(v)) > 1}
report["repeat_instability_action"] = {"eligible_groups": len(elig), "mixed_groups": len(mixed),
    "groups_missing_a_repeat": sum(1 for v in reps.values() if len(v) < 2), "mixed_detail": mixed}

report["unknown_cells"] = [r["ukey"] for r in rows if r["outcome"] == "unknown"]
report["metered_tokens_this_batch"] = sum(r["usage_total"] or 0 for r in rows if r["usage_total"])

(HERE / "repr_analysis.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
print("accounting:", acct)
print("T:", report["T_structured"]); print("N:", report["N_natural_language"])
print("regret mean/max:", report["regret"]["mean"], report["regret"]["max"])
print("TN pairs:", report["TN_pairs"]["classification"], "unassessable", report["TN_pairs"]["unassessable_pairs_missing_member"])
print("repeat instability:", {k: report["repeat_instability_action"][k] for k in ("eligible_groups","mixed_groups","groups_missing_a_repeat")})
print("metered tokens:", report["metered_tokens_this_batch"])
