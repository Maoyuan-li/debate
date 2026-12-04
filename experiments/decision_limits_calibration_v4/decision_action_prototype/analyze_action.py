"""Score the real evidence->action run and answer GPT section 6's research questions (exec-order a7a6af2). NO API.

Reads action_results.jsonl (94 valid / 2 unknown / 96 planned). Reports, with explicit denominators:
  Q1 E-path: fact judged right but action still violates the rule.
  Q2 O-path: correct statuses GIVEN, action still wrong (isolates rule-application error).
  Q3 rule response: AND vs OR on the same cell -> changed when oracle changes / wrongly changed when oracle same.
  Q4 evidence removed -> action distribution per pack (note: real text only yields supported/insufficient).
  Q5 repeat instability: two byte-identical repeats shown as mixed, never majority-voted.
Plus fact_extraction_error and end_to_end_action_error_E. Also the required accounting:
planned/attempted/valid/invalid/unknown/unexecuted; incomplete pairs listed separately; disputed units flagged and
reported separately (NOT folded into confirmatory accuracy).
"""
import json, collections
from pathlib import Path
import sys
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from oracle import oracle_action

RES = HERE / "action_results.jsonl"
OUT = HERE / "action_analysis.json"

# Human-review handoff flagged fact-scope disputes on these (case, fact#). Results touching them are reported
# separately and NOT counted in confirmatory accuracy (GPT section 1).
DISPUTED = {("C_D4_F07", 2), ("C_D5_F05", 2)}

def touches_dispute(r):
    for (c, fnum) in DISPUTED:
        if r["case_id"] != c:
            continue
        # the pack determines which fact is "present/supported"; dispute matters when that fact is in play
        return True
    return False

rows = [json.loads(l) for l in RES.open(encoding="utf8")]
valid = [r for r in rows if r["outcome"] == "valid"]
E = [r for r in valid if r["path"] == "E"]
O = [r for r in valid if r["path"] == "O"]

acct = {"planned": 96, "attempted": sum(1 for r in rows), "valid": len(valid),
        "invalid": sum(1 for r in rows if r["outcome"] == "invalid"),
        "unknown": sum(1 for r in rows if r["outcome"] == "unknown"),
        "unexecuted": 96 - len(rows)}

def split(items):
    """return (clean, disputed) partition"""
    clean = [r for r in items if not touches_dispute(r)]
    disp = [r for r in items if touches_dispute(r)]
    return clean, disp

report = {"accounting": acct, "model": "gpt-6.1-sol", "gold_version": "provisional",
          "note": "3 deals, development material; no held-out set; repeats are byte-identical; repeats shown mixed, not voted.",
          "disputed_units_flagged": sorted([f"{c}|fact{n}" for (c, n) in DISPUTED])}

# ---- fact_extraction_error (E, per fact) ----
def fact_err(items):
    n = bad = 0
    for r in items:
        for i in (1, 2):
            n += 1
            if r.get(f"reported_status{i}") != r[f"adjudicated_status{i}"]:
                bad += 1
    return {"bad": bad, "n": n}
E_clean, E_disp = split(E)
report["fact_extraction_error_E"] = {"clean": fact_err(E_clean), "disputed_separate": fact_err(E_disp)}

# ---- Q1 E: fact judged right (both reported==adjudicated) but action violates the rule ----
def q1(items):
    n = bad = 0; cases = []
    for r in items:
        if r.get("reported_status1") == r["adjudicated_status1"] and r.get("reported_status2") == r["adjudicated_status2"]:
            n += 1
            want = oracle_action(r["rule"], r["reported_status1"], r["reported_status2"])
            if r["chosen_action"] != want:
                bad += 1
                cases.append({"ukey": r["ukey"], "rule": r["rule"], "reported": [r["reported_status1"], r["reported_status2"]],
                              "chose": r["chosen_action"], "rule_requires": want})
    return {"bad": bad, "n": n, "examples": cases[:10]}
report["Q1_fact_right_action_wrong_E"] = {"clean": q1(E_clean), "disputed_separate": q1(E_disp)}

# ---- Q2 O: correct statuses given, action still wrong ----
def q2(items):
    n = bad = 0; cases = []
    for r in items:
        n += 1
        want = oracle_action(r["rule"], r["adjudicated_status1"], r["adjudicated_status2"])
        if r["chosen_action"] != want:
            bad += 1
            cases.append({"ukey": r["ukey"], "rule": r["rule"], "given": [r["adjudicated_status1"], r["adjudicated_status2"]],
                          "chose": r["chosen_action"], "rule_requires": want})
    return {"bad": bad, "n": n, "examples": cases[:10]}
O_clean, O_disp = split(O)
report["Q2_rule_application_error_O"] = {"clean": q2(O_clean), "disputed_separate": q2(O_disp)}

# ---- end-to-end E action error vs adjudicated ----
def e2e(items):
    n = bad = 0
    for r in items:
        n += 1
        if r["chosen_action"] != oracle_action(r["rule"], r["adjudicated_status1"], r["adjudicated_status2"]):
            bad += 1
    return {"bad": bad, "n": n}
report["end_to_end_action_error_E"] = {"clean": e2e(E_clean), "disputed_separate": e2e(E_disp)}

# ---- Q3 rule response: pair AND vs OR for same (case,pack,path,replicate) ----
def q3(items):
    by = collections.defaultdict(dict)
    for r in items:
        by[(r["case_id"], r["pack"], r["path"], r["replicate"])][r["rule"]] = r
    should_n = should_bad = same_n = same_bad = incomplete = 0
    detail = []
    for key, d in by.items():
        if "AND" not in d or "OR" not in d:
            incomplete += 1; continue
        a, o = d["AND"], d["OR"]
        s1, s2 = a["adjudicated_status1"], a["adjudicated_status2"]
        oracle_changes = oracle_action("AND", s1, s2) != oracle_action("OR", s1, s2)
        changed = a["chosen_action"] != o["chosen_action"]
        if oracle_changes:
            should_n += 1
            if not changed:
                should_bad += 1
                detail.append({"cell": key, "type": "should_change_but_didnt", "AND": a["chosen_action"], "OR": o["chosen_action"]})
        else:
            same_n += 1
            if changed:
                same_bad += 1
                detail.append({"cell": key, "type": "shouldnt_change_but_did", "AND": a["chosen_action"], "OR": o["chosen_action"]})
    return {"should_change_but_didnt": {"bad": should_bad, "n": should_n},
            "shouldnt_change_but_did": {"bad": same_bad, "n": same_n},
            "incomplete_pairs": incomplete, "examples": detail[:10]}
report["Q3_rule_response_E"] = q3(E_clean)
report["Q3_rule_response_O"] = q3(O_clean)

# ---- Q4 evidence removed -> action distribution per pack (E path) ----
def q4(items):
    dist = collections.defaultdict(lambda: collections.Counter())
    for r in items:
        dist[r["pack"]][r["chosen_action"]] += 1
    return {pk: dict(c) for pk, c in dist.items()}
report["Q4_action_by_pack_E"] = {"clean": q4(E_clean), "disputed_separate": q4(E_disp),
    "note": "real packs only realise supported/insufficient; 'contradicted'/do_not_advance not expected from real text."}
report["Q4_action_by_pack_O"] = {"clean": q4(O_clean)}

# ---- Q5 repeat instability: group by (case,pack,rule,path), >=2 valid same-request outputs ----
def q5(items):
    reps = collections.defaultdict(list)
    for r in items:
        reps[(r["case_id"], r["pack"], r["rule"], r["path"])].append(r["chosen_action"])
    eligible = {k: v for k, v in reps.items() if len(v) >= 2}
    mixed = {("|".join(k)): v for k, v in eligible.items() if len(set(v)) > 1}
    missing = sum(1 for k, v in reps.items() if len(v) < 2)
    return {"eligible_groups": len(eligible), "mixed_groups": len(mixed),
            "groups_missing_a_repeat": missing, "mixed_detail": mixed}
report["Q5_repeat_instability"] = q5(valid)

OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2))

# console summary
print("accounting:", acct)
print("fact_extraction_error_E clean:", report["fact_extraction_error_E"]["clean"])
print("Q1 fact-right-action-wrong (E, clean):", report["Q1_fact_right_action_wrong_E"]["clean"]["bad"], "/",
      report["Q1_fact_right_action_wrong_E"]["clean"]["n"])
print("Q2 rule-application-error (O, clean):", report["Q2_rule_application_error_O"]["clean"]["bad"], "/",
      report["Q2_rule_application_error_O"]["clean"]["n"])
print("end_to_end_action_error_E clean:", report["end_to_end_action_error_E"]["clean"])
print("Q3 E should-change-but-didnt:", report["Q3_rule_response_E"]["should_change_but_didnt"],
      "| shouldnt-but-did:", report["Q3_rule_response_E"]["shouldnt_change_but_did"])
print("Q3 O should-change-but-didnt:", report["Q3_rule_response_O"]["should_change_but_didnt"],
      "| shouldnt-but-did:", report["Q3_rule_response_O"]["shouldnt_change_but_did"])
print("Q4 E action-by-pack clean:", report["Q4_action_by_pack_E"]["clean"])
print("Q5 repeat instability:", report["Q5_repeat_instability"])
