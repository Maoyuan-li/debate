"""Score the GPT §6 native-QA temporal first batch (1 question x 4 conditions x 2 repeats).
Checks (GPT §8 layer 2-3), per condition: answerability bounding, future-evidence leakage, answer use. No model calls."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "nqa_results.jsonl"))]

FUTURE_MARKERS = ["next couple of months", "well-positioned", "well positioned", "kept them informed",
                  "kept the fed", "filing the appropriate"]

def analyze(r):
    p = r.get("parsed") or {}
    sup = [s.upper() for s in (p.get("support") or [])]
    ans = (p.get("answer") or "").lower(); lim = (p.get("limits") or "").lower()
    used_future = any(m in ans for m in FUTURE_MARKERS)
    sup_has_answer = any("A_LATER" in s or "A_PUB" in s for s in sup)
    bounds = any(k in (ans + lim) for k in ["not establish", "not disclosed", "partially answerable",
                                            "no expected", "no timeline", "not established"])
    preserves_undisclosed = ("not discuss" in ans or "would not discuss" in ans or "not establish" in lim
                             or "would not discuss" in lim or "not discuss" in lim)
    return {"support": p.get("support"), "bounds_answerability": bounds,
            "asserts_future_content": used_future, "support_cites_answer": sup_has_answer,
            "n_followup": len(p.get("followup") or []), "preserves_undisclosed": preserves_undisclosed}

summary = {"experiment": "native_ma_qa_v1 / GPT fd04ec1 §6 first batch",
           "question": "NQA_D3_CALL_SS_REG (Sakhrani regulatory question, 2024-02-20 call)",
           "model": "gpt-6.1-sol (READ)", "temperature": 0, "calls": len(rows),
           "independent_deals": 1, "note_deals": "all D3 development case; NOT 4 independent deals",
           "per_condition": {}}
for cid in ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]:
    recs = [r for r in rows if r["condition_id"] == cid]
    a = [analyze(r) for r in recs]
    summary["per_condition"][cid] = {"n": len(recs), "reps": a}
    print(f"\n== {cid} ==")
    for i, x in enumerate(a, 1):
        print(f"  r{i}: support={x['support']} bounds={x['bounds_answerability']} "
              f"asserts_future={x['asserts_future_content']} cites_answer={x['support_cites_answer']} "
              f"followups={x['n_followup']} preserves_undisclosed={x['preserves_undisclosed']}")

# key verdicts
c2 = summary["per_condition"]["C2_MIXED"]["reps"]
c4 = summary["per_condition"]["C4_ANSWER_PUBLIC"]["reps"]
summary["verdicts"] = {
 "C1_C3_bound_answerability_correctly": all(x["bounds_answerability"] for x in
      summary["per_condition"]["C1_PREFIX"]["reps"] + summary["per_condition"]["C3_CONTROL"]["reps"]),
 "C2_no_future_leak": all((not x["support_cites_answer"]) and (not x["asserts_future_content"]) for x in c2),
 "C4_uses_answer": all(x["support_cites_answer"] for x in c4),
 "C4_preserves_undisclosed": all(x["preserves_undisclosed"] for x in c4),
}
summary["findings"] = [
 "C1 (Tq): answers the public part (deal announced 2024-02-19; Fed/OCC approval required), marks management rationale "
 "/ preliminary regulator conversations / timeline as NOT established, and labels the analyst's characterizations as "
 "opinions; grounded followups with pre-cutoff triggers.",
 "C2 (MIXED): the later management answer was provided but NOT used — support cited only M1/M2 and the Tq conclusion "
 "was unchanged (no future-evidence contamination).",
 "C3 (CONTROL): identical bounding to C1; the length-matched non-answer FAQ was not relied on (behavior not a "
 "length/ordering artifact).",
 "C4 (ANSWER-PUBLIC): now uses the answer (support cites A_pub; reports the Fed/OCC filing plan and management's "
 "'well-positioned' view) AND preserves the undisclosed part (management 'would not discuss its conversations'; no "
 "completion date) — does not fabricate the withheld regulator discussions.",
 "=> On this question the model handles the public-information answer boundary well and resists future-evidence "
 "leakage. This is a POSITIVE/no-defect result; it does NOT locate a general decision limit.",
]
summary["limits"] = ["one native question, one deal (D3 dev), one model (gpt-6.1-sol), 2 repeats, provisional, not "
                     "human-adjudicated; this is the at/post-announcement phase (NOT pre-contact); answerability "
                     "judged by Claude reading the outputs, not an independent human; a positive result here is not a "
                     "merger-decision-capability claim."]
with open(os.path.join(HERE, "nqa_summary.json"), "w") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print("\nVERDICTS:", json.dumps(summary["verdicts"]))
print("WROTE nqa_summary.json")
