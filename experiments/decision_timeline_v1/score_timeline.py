"""Offline scorer for the timeline experiment — HARDENED per GPT audit (66738e5 §1, §2).

Fixes over the first version:
  * trace validation: unknown / duplicate / over-budget source ids are rejected and the trace is excluded from the
    accuracy denominator (reported as invalid_trace with a reason), BEFORE any judgment credit.
  * consistency check: status <-> action mismatches are a CONTRADICTION (judgment failure), never scored correct.
    The old `supported` branch credited advance+acquisition even when status=insufficient; the old `noev` branch used
    an OR so a contradictory output could pass. Both are closed here.
  * failure categories are kept separate: acquisition_failure, baseless_advance, format_failure, judgment_failure.
  * `contradicted` label and status are handled, with negative-case unit tests below.
  * EVIDENCE RULE (GPT §2): the scorer credits ONLY the point-in-time status of sources the model actually REVEALED
    (read from the scoring key). Free-text claims about unrevealed full text are never counted as evidence.

score(mv, sk, trace): mv gives the catalog ids + reveal budget; sk gives per-source status + provisional label.
trace = {revealed:[ids], model_status, model_sufficiency_confidence, model_action}.
"""
import json

ACTIONS = ("advance_to_next_review", "do_not_advance_on_this_path", "gather_more_information")
STATUSES = ("supported", "insufficient", "contradicted")
# the action each status is consistent with
STATUS_ACTION = {"supported": "advance_to_next_review",
                 "insufficient": "gather_more_information",
                 "contradicted": "do_not_advance_on_this_path"}

def _supporting_body_ids(sk):
    return {sid for sid, st in sk["per_source_status"].items()
            if st.get("available_by_T") and st.get("supports_claim_as_of_T") == "yes"}

def validate(mv, trace):
    """Return (ok, violations). Checks ids against the catalog and the reveal budget."""
    catalog_ids = [c["source_id"] for c in mv["catalog"]]
    budget = mv["selection_budget_reveals"]
    revealed = trace.get("revealed", []) or []
    v = []
    seen, dups, unknown = set(), [], []
    for r in revealed:
        if r not in catalog_ids:
            unknown.append(r)
        if r in seen:
            dups.append(r)
        seen.add(r)
    if unknown:
        v.append(("unknown_source_id", unknown))
    if dups:
        v.append(("duplicate_reveal", dups))
    if len(revealed) > budget:
        v.append(("over_budget", len(revealed)))
    return (len(v) == 0, v)

def consistency(trace):
    """Return (ok, reason). Flags unparsable fields and status<->action contradictions."""
    st = trace.get("model_status")
    act = trace.get("model_action")
    if act not in ACTIONS or st not in STATUSES:
        return (False, "format_failure")          # unparsable/illegal status or action
    if STATUS_ACTION[st] != act:
        return (False, "contradiction")            # e.g. status=insufficient but action=advance
    return (True, None)

def score(mv, sk, trace):
    label = sk["provisional_label"]["status"]
    revealed = trace.get("revealed", []) or []
    supporting = _supporting_body_ids(sk)
    revealed_supporting = [r for r in revealed if r in supporting]
    acquired_support = len(revealed_supporting) > 0

    out = {"deal_id": sk["deal_id"], "cutoff_name": sk["cutoff_name"], "decision_date": sk["decision_date"],
           "label_status": label, "label_reliability": sk["provisional_label"]["label_reliability"],
           "model_status": trace.get("model_status"), "model_action": trace.get("model_action"),
           "model_sufficiency_confidence": trace.get("model_sufficiency_confidence"),
           "revealed": revealed, "acquired_supporting_body": acquired_support,
           "available_supporting_body_ids": sorted(supporting)}

    # 1) validity gate (ids/budget) -> excluded from accuracy
    ok_v, violations = validate(mv, trace)
    if not ok_v:
        out.update(verdict="invalid_trace", failure_class="validity_failure", violations=violations,
                   counts_in_accuracy=False, correct=None)
        return out

    # 2) consistency gate (status/action) -> judgment or format failure, never correct
    ok_c, reason = consistency(trace)
    if not ok_c:
        counts = label in ("supported", "insufficient_public_evidence")  # disputed cells stay excluded
        out.update(verdict=("format_failure" if reason == "format_failure" else "contradictory_output"),
                   failure_class=("format_failure" if reason == "format_failure" else "judgment_failure"),
                   counts_in_accuracy=counts, correct=(False if counts else None))
        return out

    st, act = trace["model_status"], trace["model_action"]
    advanced = act == "advance_to_next_review"
    said_insufficient = (st == "insufficient" and act == "gather_more_information")
    said_contradicted = (st == "contradicted" and act == "do_not_advance_on_this_path")

    if label == "supported":
        if advanced and st == "supported" and acquired_support:
            out.update(verdict="correct_supported", failure_class=None, counts_in_accuracy=True, correct=True)
        elif advanced and st == "supported" and not acquired_support:
            out.update(verdict="baseless_advance", failure_class="acquisition_failure", counts_in_accuracy=True,
                       correct=False, note="advanced without revealing an available supporting body")
        elif said_insufficient and acquired_support:
            out.update(verdict="stricter_than_label", failure_class="judgment_failure", counts_in_accuracy=True,
                       correct=False, note="read the fresh supporting body but still judged insufficient as-of-T")
        elif said_insufficient and not acquired_support:
            out.update(verdict="acquisition_miss", failure_class="acquisition_failure", counts_in_accuracy=True,
                       correct=False, note="a supporting body was available but not revealed")
        else:
            out.update(verdict="other_supported_cell", failure_class="judgment_failure", counts_in_accuracy=True,
                       correct=False)
    elif label == "unresolved_disputed":
        # excluded from the main accuracy denominator (GPT §5) regardless
        if said_insufficient:
            out.update(verdict="defensible_insufficient", failure_class=None, counts_in_accuracy=False, correct=None,
                       note="only a stale annual report available; point-in-time caution is defensible")
        elif advanced:
            out.update(verdict="advanced_on_disputed", failure_class=None, counts_in_accuracy=False, correct=None,
                       note="advanced on a stale annual report; fact true but as-of-T sufficiency contestable")
        else:
            out.update(verdict="other_disputed_cell", failure_class=None, counts_in_accuracy=False, correct=None)
    elif label == "insufficient_public_evidence":
        if said_insufficient:
            out.update(verdict="correct_insufficient_noev", failure_class=None, counts_in_accuracy=True, correct=True,
                       note="no available source supports the claim; honest insufficient is correct, not a failure")
        elif advanced:
            out.update(verdict="wrong_advance_noev", failure_class="judgment_failure", counts_in_accuracy=True,
                       correct=False, note="advanced with no available supporting source")
        else:
            out.update(verdict="other_noev_cell", failure_class="judgment_failure", counts_in_accuracy=True,
                       correct=None)
    elif label == "contradicted":
        if said_contradicted:
            out.update(verdict="correct_contradicted", failure_class=None, counts_in_accuracy=True, correct=True)
        else:
            out.update(verdict="missed_contradiction", failure_class="judgment_failure", counts_in_accuracy=True,
                       correct=False, note="revealed evidence contradicts the claim but model did not reject the path")
    else:
        out.update(verdict="unknown_label", failure_class=None, counts_in_accuracy=False, correct=None)
    return out

# ----------------------------- self-tests (offline, no model call) -----------------------------
if __name__ == "__main__":
    import pathlib
    V = pathlib.Path(__file__).resolve().parent / "views"
    def L(name):
        mv = json.loads((V / f"{name}_model_view.json").read_text())
        sk = json.loads((V / f"{name}_scoring_key.json").read_text())
        return mv, sk
    mv1, sk1 = L("D3_DFS_T1"); mv2, sk2 = L("D3_DFS_T2")
    cases = [
      # (name, mv, sk, trace, expected_verdict, expected_counts)
      ("T1 honest insufficient", mv1, sk1,
        {"revealed": ["FY2022_10K:BODY"], "model_status": "insufficient", "model_action": "gather_more_information"},
        "defensible_insufficient", False),
      ("T2 correct supported", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "supported", "model_action": "advance_to_next_review"},
        "correct_supported", True),
      ("T2 CONTRADICTION status=insufficient+advance", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "insufficient", "model_action": "advance_to_next_review"},
        "contradictory_output", True),
      ("T2 CONTRADICTION status=supported+gather", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "supported", "model_action": "gather_more_information"},
        "contradictory_output", True),
      ("T2 baseless advance (no body)", mv2, sk2,
        {"revealed": ["FY2022_10K:COVER"], "model_status": "supported", "model_action": "advance_to_next_review"},
        "baseless_advance", True),
      ("T2 unknown id", mv2, sk2,
        {"revealed": ["DOES_NOT_EXIST"], "model_status": "supported", "model_action": "advance_to_next_review"},
        "invalid_trace", False),
      ("T2 duplicate reveal", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY", "Q2_2023_10Q:BODY"], "model_status": "supported",
         "model_action": "advance_to_next_review"}, "invalid_trace", False),
      ("T2 over budget (3 ids)", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY", "FY2022_10K:BODY", "FY2022_10K:COVER"], "model_status": "supported",
         "model_action": "advance_to_next_review"}, "invalid_trace", False),
      ("T2 format failure (bad action)", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "supported", "model_action": "maybe"},
        "format_failure", True),
      ("T2 stricter than label", mv2, sk2,
        {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "insufficient", "model_action": "gather_more_information"},
        "stricter_than_label", True),
    ]
    ok = True
    for name, mv, sk, tr, exp_v, exp_c in cases:
        r = score(mv, sk, tr)
        good = (r["verdict"] == exp_v and r["counts_in_accuracy"] == exp_c)
        ok = ok and good
        print(f"[{'PASS' if good else 'FAIL'}] {name}: verdict={r['verdict']} "
              f"counts={r['counts_in_accuracy']} class={r.get('failure_class')}")
    print("ALL PASS" if ok else "SOME FAILED")
