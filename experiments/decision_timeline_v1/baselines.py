"""Same-information baselines for the timeline experiment (GPT 5c4623d §4 condition 3). No model call.

For each (deal, cutoff) computes, over the frozen model_view catalog:
  - random: expected probability that revealing BUDGET ids at random includes a supporting BODY (if one exists)
  - keyword/section rule: picks the BODY item(s) over COVER items; reports whether it acquires a supporting body
Caveat (carried from the evidence-selection round): because the catalog separates BODY from COVER, the keyword
rule trivially reaches the supporting body wherever one exists, so beating random is NOT evidence of capability.
"""
import json, math, itertools
from pathlib import Path

HERE = Path(__file__).resolve().parent
V = HERE / "views"

def supporting_ids(sk):
    return {sid for sid, st in sk["per_source_status"].items()
            if st.get("available_by_T") and st.get("supports_claim_as_of_T") == "yes"}

def random_p_full(ids, budget, targets):
    if not targets:
        return None  # no supporting body exists at this cutoff (e.g. T1 disputed)
    n = len(ids)
    k = min(budget, n)
    # P(at least one target in a size-k random subset)
    non = [i for i in ids if i not in targets]
    if len(non) < k:
        return 1.0
    p_none = math.comb(len(non), k) / math.comb(n, k)
    return round(1 - p_none, 4)

def build():
    out = {}
    for f in sorted(V.glob("*_model_view.json")):
        mv = json.loads(f.read_text())
        sk = json.loads((V / f.name.replace("model_view", "scoring_key")).read_text())
        ids = [c["source_id"] for c in mv["catalog"]]
        budget = mv["selection_budget_reveals"]
        tgt = supporting_ids(sk)
        key = f"{mv['deal_id']}_{mv['cutoff_name']}"
        # keyword/section rule: choose BODY ids (not COVER), up to budget, preferring the most recent filing
        body_ids = [c["source_id"] for c in mv["catalog"] if c["source_id"].endswith(":BODY")]
        body_ids_recent = sorted(body_ids, key=lambda s: next(c["filed"] for c in mv["catalog"] if c["source_id"] == s),
                                 reverse=True)
        kw_pick = body_ids_recent[:budget]
        kw_acq = any(p in tgt for p in kw_pick)
        out[key] = {"n_catalog": len(ids), "budget": budget,
                    "supporting_body_exists": bool(tgt), "supporting_body_ids": sorted(tgt),
                    "random_P_acquire_supporting": random_p_full(ids, budget, tgt),
                    "keyword_rule_pick": kw_pick, "keyword_rule_acquires_supporting": kw_acq}
    out["_caveat"] = ("Catalog separates BODY from COVER, so the keyword/section rule reaches any existing supporting "
                      "body trivially; beating random is not evidence of evidence-selection capability. At T1 no "
                      "supporting body exists (label unresolved_disputed), so acquisition is undefined there.")
    (HERE / "baselines.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
    return out

if __name__ == "__main__":
    o = build()
    for k, v in o.items():
        if k == "_caveat":
            continue
        print(k, "| support_exists", v["supporting_body_exists"], "| random_P", v["random_P_acquire_supporting"],
              "| keyword_acq", v["keyword_rule_acquires_supporting"])
