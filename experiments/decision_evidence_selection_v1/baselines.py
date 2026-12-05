"""Same-information baselines for the evidence-selection demo (GPT 7428700295 §2). ZERO API.

Two policies that see ONLY the catalog (episode_model_view.json), never the bodies/gold:
  - random: pick BUDGET of the N candidates uniformly.
  - fixed keyword/section rule: score each candidate's catalog_description by substantive-section keywords and pick the
    top BUDGET (ties broken by catalog order).
Writes baselines.json with each policy's acquisition rate and P(acquire the full minimal set).

GPT's caution, stated here explicitly: on THIS catalog the section descriptions ('management's discussion / segment
results', 'business overview / products') separate the two bodies from the two cover pages, so the keyword rule
trivially picks both gold fragments. **Beating the random 1/6 is therefore NOT evidence of complex investigation
capability** — it is what any section heuristic achieves. This single episode is a PROCESS demo; reshuffling the menu
would only test a position effect, and does NOT create additional independent cases.
"""
import json, itertools
from pathlib import Path
HERE = Path(__file__).resolve().parent
MV = json.loads((HERE / "episode_model_view.json").read_text())
SK = json.loads((HERE / "episode_scoring_key.json").read_text())

CANDS = [c["source_id"] for c in MV["catalog"]]
DESC  = {c["source_id"]: c["catalog_description"].lower() for c in MV["catalog"]}
BUDGET = MV["selection_budget_reveals"]
GOLD = set(SK["gold_fragments"])
N = len(CANDS)

# substantive-section keywords (seen in the catalog descriptions only; NOT answer words like 'key'/'relevant')
KW = ["management's discussion", "segment", "business overview", "products", "results"]
def kw_score(src): return sum(1 for k in KW if k in DESC[src])

# fixed keyword/section policy: top-BUDGET by keyword score, ties by catalog order
ranked = sorted(CANDS, key=lambda s: (-kw_score(s), CANDS.index(s)))
kw_pick = set(ranked[:BUDGET])
kw_rate = len(kw_pick & GOLD) / len(GOLD)
kw_full = kw_pick >= GOLD

# random policy over all budget-sized subsets (uniform)
subsets = list(itertools.combinations(CANDS, BUDGET))
rand_rate = sum(len(set(s) & GOLD) for s in subsets) / (len(subsets) * len(GOLD))
rand_full = sum(1 for s in subsets if set(s) >= GOLD) / len(subsets)

out = {
  "n_candidates": N, "budget": BUDGET, "minimal_set_size": len(GOLD),
  "random_baseline": {"expected_acquisition_rate": round(rand_rate, 4),
      "P_acquire_full_minimal_set": round(rand_full, 4),
      "basis": f"theory: uniform over C({N},{BUDGET})={len(subsets)} subsets; P(full)=1/{len(subsets)}"},
  "keyword_section_baseline": {"picked": sorted(kw_pick), "acquisition_rate": round(kw_rate, 4),
      "acquires_full_minimal_set": kw_full,
      "keywords_used": KW, "scores": {s: kw_score(s) for s in CANDS}},
  "caveat": "On this catalog the section descriptions separate bodies from cover pages, so the keyword rule reaches "
            "the full minimal set with NO model reasoning. Beating random (P_full=1/6) is therefore trivial here and "
            "does NOT demonstrate complex evidence-selection capability; a model must be compared against THIS keyword "
            "baseline, not only against random. Single episode = process demo; menu reshuffle = position effect only.",
}
(HERE / "baselines.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
print("random: acq", out["random_baseline"]["expected_acquisition_rate"], "P_full", out["random_baseline"]["P_acquire_full_minimal_set"])
print("keyword: acq", out["keyword_section_baseline"]["acquisition_rate"], "full", kw_full, "picked", sorted(kw_pick))
