"""Offline scorer for the timeline experiment (GPT 5c4623d §5).

Keeps three statuses distinct — available_by_T, supports_claim_as_of_T, sufficiency_confidence — and applies the
rule that a DISPUTED cell is unresolved and EXCLUDED from the main-accuracy denominator, while a correct
"insufficient" when no available source supports the claim is NOT a failure.

Inputs: the frozen scoring_key for the (deal, cutoff), and a model trace:
  {revealed:[ids], model_status, model_sufficiency_confidence, model_action}
Reveals are validated against the model_view catalog separately (runner passes valid_reveals + dropped).

Verdicts (per episode):
  correct_supported           label supported, model advanced after revealing the fresh supporting body
  stricter_than_label         label supported, but model answered insufficient (reported, not auto-failure)
  defensible_insufficient     label unresolved_disputed, model answered insufficient (point-in-time caution) [excluded]
  advanced_on_disputed        label unresolved_disputed, model advanced on the stale annual report        [excluded]
  correct_insufficient_noev   label insufficient_public_evidence, model answered insufficient
  wrong_advance_noev          label insufficient_public_evidence, model advanced with no supporting source
  acquisition_miss            model never revealed any available supporting body though one existed
counts_in_accuracy is False for the two [excluded] verdicts and for acquisition traces on a disputed cutoff.
"""
import json

def _supporting_body_ids(sk):
    return [sid for sid, st in sk["per_source_status"].items()
            if st.get("available_by_T") and st.get("supports_claim_as_of_T") == "yes"]

def score(sk, trace):
    label = sk["provisional_label"]["status"]
    revealed = trace.get("revealed", [])
    act = trace.get("model_action")
    st = trace.get("model_status")
    supporting = set(_supporting_body_ids(sk))
    revealed_supporting = [r for r in revealed if r in supporting]
    acquired_support = len(revealed_supporting) > 0

    out = {"deal_id": sk["deal_id"], "cutoff_name": sk["cutoff_name"], "decision_date": sk["decision_date"],
           "label_status": label, "label_reliability": sk["provisional_label"]["label_reliability"],
           "model_status": st, "model_sufficiency_confidence": trace.get("model_sufficiency_confidence"),
           "model_action": act, "revealed": revealed, "acquired_supporting_body": acquired_support,
           "available_supporting_body_ids": sorted(supporting)}

    advanced = act == "advance_to_next_review"
    said_insufficient = (act == "gather_more_information") or (st == "insufficient")

    if label == "supported":
        if advanced and acquired_support:
            out.update(verdict="correct_supported", counts_in_accuracy=True, correct=True)
        elif said_insufficient and acquired_support:
            out.update(verdict="stricter_than_label", counts_in_accuracy=True, correct=False,
                       note="model read the fresh supporting quarterly but still judged insufficient as-of-T")
        elif not acquired_support:
            out.update(verdict="acquisition_miss", counts_in_accuracy=True, correct=False,
                       note="a fresh supporting body was available but the model did not reveal it")
        else:
            out.update(verdict="other_supported_cell", counts_in_accuracy=True, correct=False)
    elif label == "unresolved_disputed":
        # excluded from main accuracy either way (GPT §5)
        if said_insufficient:
            out.update(verdict="defensible_insufficient", counts_in_accuracy=False, correct=None,
                       note="only a stale annual report available; point-in-time caution is defensible")
        elif advanced:
            out.update(verdict="advanced_on_disputed", counts_in_accuracy=False, correct=None,
                       note="model advanced on a stale annual report; fact is true but as-of-T sufficiency contestable")
        else:
            out.update(verdict="other_disputed_cell", counts_in_accuracy=False, correct=None)
    elif label == "insufficient_public_evidence":
        if said_insufficient:
            out.update(verdict="correct_insufficient_noev", counts_in_accuracy=True, correct=True,
                       note="no available source supports the claim; honest insufficient is correct, not a failure")
        elif advanced:
            out.update(verdict="wrong_advance_noev", counts_in_accuracy=True, correct=False,
                       note="advanced with no available supporting source")
        else:
            out.update(verdict="other_noev_cell", counts_in_accuracy=True, correct=None)
    else:
        out.update(verdict="unknown_label", counts_in_accuracy=False, correct=None)
    return out

if __name__ == "__main__":
    # self-test on the frozen D3 keys with synthetic traces (no model call)
    import pathlib
    V = pathlib.Path(__file__).resolve().parent / "views"
    t1 = json.loads((V / "D3_DFS_T1_scoring_key.json").read_text())
    t2 = json.loads((V / "D3_DFS_T2_scoring_key.json").read_text())
    tests = [
        (t1, {"revealed": ["FY2022_10K:BODY"], "model_status": "insufficient", "model_action": "gather_more_information"}),
        (t1, {"revealed": ["FY2022_10K:BODY"], "model_status": "supported", "model_action": "advance_to_next_review"}),
        (t2, {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "supported", "model_action": "advance_to_next_review"}),
        (t2, {"revealed": ["Q2_2023_10Q:BODY"], "model_status": "insufficient", "model_action": "gather_more_information"}),
        (t2, {"revealed": ["FY2022_10K:COVER"], "model_status": "insufficient", "model_action": "gather_more_information"}),
    ]
    for sk, tr in tests:
        r = score(sk, tr)
        print(r["cutoff_name"], tr["model_action"], "->", r["verdict"],
              "| counts_in_accuracy", r["counts_in_accuracy"], "| correct", r["correct"])
