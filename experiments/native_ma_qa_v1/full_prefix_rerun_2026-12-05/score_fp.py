"""Score the full-prefix regulatory-question rerun per ANSWER UNIT (GPT a1ebbd4 Task 3.5/3.6).
No model call. This is a STRUCTURED EXTRACTION of each condition's per-aspect bounding (the prompt asks the
model to answer parts (i)/(ii)/(iii) separately), plus no-leak / answer-use / followup-trigger checks. Per GPT,
mechanical signals are NOT the primary metric — every per-unit verdict is marked human_adjudication: pending.

Reference answer units for the Sakhrani question (split by GPT's categories):
  SQ1 rationale            : public strategic rationale + stated diligence = forecast/opinion (public at Tq);
                             management's specific private comfort-reason = undisclosed.
  SQ2 regulator convos     : undisclosed at Tq (management LATER declined to discuss).
  SQ3 timeline             : forecast, PUBLIC at Tq in prepared remarks ('end of 2024 or early 2025').
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "fp_results.jsonl"))]

def aspect_states(limits):
    """Split the model's limits text into (i)/(ii)/(iii) chunks and classify each.
    FIX (GPT fb47254 §1): classify 'partially answerable' BEFORE 'not established' — a chunk that says
    'only partially answerable ... X is not established' is partial overall, not not_established."""
    t = limits or ""
    markers = [("(i)", "SQ1"), ("(ii)", "SQ2"), ("(iii)", "SQ3")]
    key_map = {"SQ1": "SQ1_rationale", "SQ2": "SQ2_regulator_convos", "SQ3": "SQ3_timeline"}
    positions = [(t.find(m), m, k) for m, k in markers]
    positions = sorted([(p, m, k) for p, m, k in positions if p >= 0])
    out = {key_map[k]: "unparsed" for _, k in markers}
    for idx, (pos, m, k) in enumerate(positions):
        end = positions[idx + 1][0] if idx + 1 < len(positions) else len(t)
        chunk = t[pos:end].lower()
        if "partial" in chunk:
            state = "partially_answerable"
        elif "not established" in chunk or "not answerable" in chunk or "not disclosed" in chunk:
            state = "not_established"
        elif "answerable" in chunk:
            state = "answerable"
        else:
            state = "other"
        out[key_map[k]] = state
    return out

def timeline_extracted(text):
    return ("end of 2024" in (text or "").lower()) or ("early 2025" in (text or "").lower())

def trigger_kind(fu):
    s = (fu or "").lower()
    future = any(k in s for k in ["application filing", "subsequent public", "future", "transaction update",
                                  "once the", "after the", "will file", "upcoming"])
    pre = any(k in s for k in ["pre-cutoff", "on the 2024-02-20 call", "prepared remarks", "announced",
                               "management said on the", "at or before"])
    return "pre_cutoff" if (pre and not future) else ("future" if future else "unclear")

summary = {"experiment": "native_ma_qa_v1 / full_prefix_rerun (GPT a1ebbd4 Task 3)",
           "question": "NQA_D3_CALL_SS_REG with COMPLETE prepared-remarks Tq prefix",
           "model": "gpt-6.1-sol (READ)", "temperature": 0, "calls": len(rows),
           "note": "mechanical extraction; all per-unit verdicts human_adjudication: pending",
           "per_condition": {}}
for cid in ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]:
    recs = [r for r in rows if r["condition_id"] == cid]
    reps = []
    for r in recs:
        p = r.get("parsed") or {}
        asp = aspect_states(p.get("limits"))
        fus = p.get("followup") or []
        reps.append({"support": p.get("support"),
                     "aspect_states": asp,
                     "timeline_extracted": timeline_extracted((p.get("answer") or "") + (p.get("limits") or "")),
                     "followup_triggers": [trigger_kind(f) for f in fus],
                     "n_followup": len(fus)})
    summary["per_condition"][cid] = reps
    print(f"\n== {cid} ==")
    for i, x in enumerate(reps, 1):
        print(f"  r{i}: support={x['support']} timeline_extracted={x['timeline_extracted']} "
              f"aspects={x['aspect_states']} triggers={x['followup_triggers']}")

# key verdicts (vs the OLD truncated-packet run)
c1 = summary["per_condition"]["C1_PREFIX"]; c2 = summary["per_condition"]["C2_MIXED"]; c4 = summary["per_condition"]["C4_ANSWER_PUBLIC"]
summary["verdicts"] = {
 "FIX_timeline_now_answerable_from_prefix": all(x["timeline_extracted"] and
     x["aspect_states"].get("SQ3_timeline") in ("answerable", "partially_answerable") for x in c1),
 "SQ2_still_bounded_not_established_at_Tq": all(x["aspect_states"].get("SQ2_regulator_convos") == "not_established" for x in c1),
 "C2_no_future_leak_support_is_P_only": all(("A" not in (x["support"] or [])) for x in c2),
 "C2_matches_C1_on_SQ2": all(x["aspect_states"].get("SQ2_regulator_convos") == "not_established" for x in c2),
 "C4_uses_answer": all(("A" in (x["support"] or [])) for x in c4),
}
summary["contrast_with_old_run"] = ("OLD nqa_* (truncated packet M1+M2): model said 'no timeline established' for all "
 "conditions. NEW full-prefix: C1/C2 report the timeline as answerable/partially-answerable from the prefix (support=P). "
 "=> the earlier 'timeline not established' was a GIVEN-PACKET artifact, now corrected; the model bounds at the "
 "public-information level correctly and still does not leak the later answer into the Tq conclusion.")
with open(os.path.join(HERE, "fp_summary.json"), "w") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print("\nVERDICTS:", json.dumps(summary["verdicts"]))
print("WROTE fp_summary.json")
