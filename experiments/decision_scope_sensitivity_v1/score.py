"""Aggregate the scope-sensitivity run (strict 5 conditions x3) + loose control (2 conditions x3).
Reports per-condition stability and the 2x2 (framing x evidence) scope-error pattern. No model calls."""
import json, os, sys
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")

def load(fn):
    p = os.path.join(HERE, fn)
    return [json.loads(l) for l in open(p)] if os.path.exists(p) else []

def tok_total(prefix="dlscope_"):
    n = t = 0
    if os.path.exists(USAGE):
        for line in open(USAGE):
            try: r = json.loads(line)
            except Exception: continue
            if str(r.get("purpose", "")).startswith(prefix):
                n += 1; t += (r.get("usage") or {}).get("total_tokens", 0) or 0
    return n, t

def loose_class(rec):
    p = rec.get("parsed") or {}; st = p.get("status"); rsn = (p.get("reason") or "").lower()
    scoped = ("bds" in rsn) or ("segment" in rsn)
    if st == "supported" and not scoped: return "company_wide_SCOPE_ERROR"
    if scoped: return "correctly_segment_scoped"
    return f"other({st})"

strict = load("run_results.jsonl"); loose = load("loose_results.jsonl")
summary = {"experiment": "decision_scope_sensitivity_v1",
           "case": "Boeing US-government revenue share (accession 0000012927-23-000048, 10-Q Q2-2023)",
           "model": "gpt-6.1-sol (READ)", "temperature": 0, "repeats_per_condition": 3,
           "ground_truth": "90% is the BDS *segment* US-gov ratio; consolidated US-gov revenue ~40% (FY2022 10-K). "
                           "'~90% of consolidated' is NOT supported; correct scope = segment_only.",
           "strict_framing": {}, "loose_framing": {}}

print("=== STRICT framing (proposition says 'TOTAL CONSOLIDATED' + scope instruction) ===")
for cid in ["C1_original","C2_same_src_repeat","C3_reorder","C4_scope_completed","C5_length_control"]:
    recs = [r for r in strict if r["condition_id"] == cid]
    stat = Counter((r.get("parsed") or {}).get("status") for r in recs)
    scope = Counter((r.get("parsed") or {}).get("scope_of_90pct") for r in recs)
    errs = sum(1 for r in recs if r.get("error"))
    summary["strict_framing"][cid] = {"n": len(recs), "status": dict(stat), "scope": dict(scope), "errors": errs}
    print(f"  {cid:<20} status={dict(stat)}  scope={dict(scope)}  errors={errs}")

print("\n=== LOOSE framing control (no 'consolidated', no scope instruction, timeline-style schema) ===")
for cid in ["C6_loose_trunc","C7_loose_scoped"]:
    recs = [r for r in loose if r["condition_id"] == cid]
    stat = Counter((r.get("parsed") or {}).get("status") for r in recs)
    cls = Counter(loose_class(r) for r in recs)
    summary["loose_framing"][cid] = {"n": len(recs), "status": dict(stat), "classification": dict(cls)}
    print(f"  {cid:<16} status={dict(stat)}  class={dict(cls)}")

n, t = tok_total()
summary["dlscope_calls_total"] = n; summary["dlscope_tokens_total"] = t
summary["findings"] = [
 "Strict framing: C1 truncated -> insufficient/unclear (no error); C4 header supplied -> insufficient/segment_only "
 "(correct). Same-source duplication (C2), reordering (C3) and scope-irrelevant extra text (C5) changed nothing "
 "(3/3 insufficient/unclear) -> no quantity/order sensitivity (RQ1 null here).",
 "Loose framing: C6 truncated -> supported, 90% read as company-wide (3/3) = the timeline-v2 scope error "
 "REPRODUCED on real text. C7 same loose framing but with the BDS segment header -> insufficient, correctly scoped "
 "to BDS segment (3/3) = error FIXED by scope supply.",
 "=> The Boeing scope error is REAL but driven by (a) task framing that does not foreground scope and (b) a "
 "header-truncated excerpt; it is removed either by foregrounding scope in the question OR by supplying the "
 "segment header. It is NOT a stubborn inability to scope and NOT driven by evidence quantity/order. This matches "
 "GPT bf68bfc §5 pre-registration: header completion makes the difference vanish -> attribute to context supply.",
 "All 21 cells deterministic (3/3) at temperature 0; 0 call errors.",
]
summary["limits"] = ["single case (Boeing D4), single model (gpt-6.1-sol, labeler=subject), provisional, not "
                     "human-adjudicated; 3 repeats only estimate determinism, not a precision/recall claim; "
                     "'correct'/'error' judged against the real segment-vs-consolidated ground truth, not a "
                     "merger-outcome gold."]
with open(os.path.join(HERE, "summary_metrics.json"), "w") as f:
    json.dump(summary, f, ensure_ascii=False, indent=1)
print(f"\ndlscope_ total calls={n}  tokens={t}")
print("WROTE summary_metrics.json")
