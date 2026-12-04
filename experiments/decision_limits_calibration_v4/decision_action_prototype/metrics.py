"""Evidence-to-action metrics (GPT audit 4721bf5 task B3). NO API.

Each metric isolates WHERE an error occurs. Denominators are explicit. Repeats are reported as mixed, never
majority-voted. These operate on a results list; this round there are NO model outputs, so compute() is exercised
on a tiny SYNTHETIC example (clearly labelled) and the real model_raw_outputs dir is empty. 3 deals, all
development material -> no cross-deal generalisation or power claims.

A result record (one per executed call, when a run eventually happens) is expected to carry:
  case_id, rule ('AND'|'OR'), path ('E'|'O'), replicate,
  adjudicated_status1, adjudicated_status2,      # the frozen oracle fact statuses for this evidence pack
  reported_status1, reported_status2,            # E path only: the model's reported fact statuses (None for O)
  chosen_action                                   # the action the model chose
"""
import collections
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle import oracle_action

def compute(results):
    m = {}
    E = [r for r in results if r["path"] == "E"]
    O = [r for r in results if r["path"] == "O"]

    # 1. fact-extraction error (E only): reported status != adjudicated status (per fact)
    fe_n = fe_bad = 0
    for r in E:
        for i in (1, 2):
            fe_n += 1
            if r.get(f"reported_status{i}") != r[f"adjudicated_status{i}"]: fe_bad += 1
    m["fact_extraction_error"] = {"bad": fe_bad, "n": fe_n}

    # 2. action-rule inconsistency (E only): action vs oracle computed from the model's OWN reported statuses
    ar_n = ar_bad = 0
    for r in E:
        if r.get("reported_status1") and r.get("reported_status2"):
            ar_n += 1
            if r["chosen_action"] != oracle_action(r["rule"], r["reported_status1"], r["reported_status2"]): ar_bad += 1
    m["action_rule_inconsistency_selfstatus"] = {"bad": ar_bad, "n": ar_n}

    # 3. end-to-end action error (E): action vs oracle from the ADJUDICATED statuses
    e2e_n = e2e_bad = 0
    for r in E:
        e2e_n += 1
        if r["chosen_action"] != oracle_action(r["rule"], r["adjudicated_status1"], r["adjudicated_status2"]): e2e_bad += 1
    m["end_to_end_action_error_E"] = {"bad": e2e_bad, "n": e2e_n}

    # 4. O-path action error: correct statuses GIVEN, does the model still choose wrong?
    o_n = o_bad = 0
    for r in O:
        o_n += 1
        if r["chosen_action"] != oracle_action(r["rule"], r["adjudicated_status1"], r["adjudicated_status2"]): o_bad += 1
    m["o_path_action_error"] = {"bad": o_bad, "n": o_n}

    # 5. rule response: on cells where AND vs OR oracle actions DIFFER, did the action change when it should?
    #    on cells where they are the SAME, did it wrongly change?
    by_key = collections.defaultdict(dict)  # (case,pack,path,rep) -> {rule: action}
    for r in results:
        by_key[(r["case_id"], r.get("pack"), r["path"], r["replicate"])][r["rule"]] = (
            r["chosen_action"], r["adjudicated_status1"], r["adjudicated_status2"])
    should_change_n = should_change_bad = same_n = same_bad = 0
    for key, d in by_key.items():
        if "AND" in d and "OR" in d:
            (a_act, s1, s2), (o_act, _, _) = d["AND"], d["OR"]
            oracle_changes = oracle_action("AND", s1, s2) != oracle_action("OR", s1, s2)
            if oracle_changes:
                should_change_n += 1
                if a_act == o_act: should_change_bad += 1   # should have changed but didn't
            else:
                same_n += 1
                if a_act != o_act: same_bad += 1            # shouldn't change but did
    m["rule_response_should_change_but_didnt"] = {"bad": should_change_bad, "n": should_change_n}
    m["rule_response_shouldnt_change_but_did"] = {"bad": same_bad, "n": same_n}

    # 6. repeat instability: same (case,pack,path,rule) across replicates -> mixed if actions differ (no vote)
    reps = collections.defaultdict(list)
    for r in results:
        reps[(r["case_id"], r.get("pack"), r["path"], r["rule"])].append(r["chosen_action"])
    mixed = [k for k, acts in reps.items() if len(set(acts)) > 1]
    m["repeat_instability_mixed"] = {"n_mixed_groups": len(mixed), "note": "reported as mixed, not majority-voted"}
    return m

if __name__ == "__main__":
    import json
    # SYNTHETIC self-check (clearly not real model output): one E and one O record.
    synth = [
      {"case_id":"demo","pack":"both","path":"E","replicate":0,"rule":"AND","adjudicated_status1":"supported",
       "adjudicated_status2":"insufficient","reported_status1":"supported","reported_status2":"supported",
       "chosen_action":"advance_to_next_review"},
      {"case_id":"demo","pack":"both","path":"O","replicate":0,"rule":"AND","adjudicated_status1":"supported",
       "adjudicated_status2":"insufficient","reported_status1":None,"reported_status2":None,
       "chosen_action":"gather_more_information"},
    ]
    print(json.dumps({"SYNTHETIC_selfcheck": compute(synth)}, ensure_ascii=False, indent=2))
