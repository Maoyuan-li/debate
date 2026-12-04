"""Offline replay + scorer for the active-evidence-selection demo (GPT d7259db §2, §5, §6). ZERO API.

Takes a recorded episode trace (which fragments the policy chose to reveal, then its stated statuses/action) and
scores it WITHOUT any model call, enforcing the GPT §6 separations:
  - evidence-ACQUISITION failure (did not reveal a needed fragment within budget) is recorded SEPARATELY from
  - post-sufficient MISJUDGMENT (read enough, still judged wrong);
  - a final 'advance' WITHOUT acquiring both gold fragments is a blind guess, NOT rewarded as correct;
  - revealing an insufficient set and then answering 'insufficient'/gather_more is CORRECT judgment-on-revealed.
It reports acquisition rate, judgeable coverage, post-reveal consistency, and the same-information random baseline.
It does NOT compute normative economic regret (no explicit utility / prior info distribution — GPT §5).

The two traces at the bottom are HAND-WRITTEN illustrative inputs to the scorer (clearly synthetic, NOT model
outputs and NOT real runs); they exist only to demonstrate how the scorer behaves. Run: python3 replay_score.py
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
demo = json.loads((HERE / "evidence_selection_demo.json").read_text())
tbl  = json.loads((HERE / "reachable_oracle_table.json").read_text())

GOLD1, GOLD2 = demo["minimal_sufficient_set"]
RULE   = demo["rule"]
BUDGET = demo["selection_budget_reveals"]
COSTS  = {c["source_id"]: c["reading_cost"] for c in demo["candidates_all_hidden_at_start"]}
FULL_ACTION = demo["full_information_action"]

def entailed_from(revealed):
    s1 = "supported" if GOLD1 in revealed else "insufficient"
    s2 = "supported" if GOLD2 in revealed else "insufficient"
    if RULE == "AND":
        comb = "contradicted" if "contradicted" in (s1, s2) else ("insufficient" if "insufficient" in (s1, s2) else "supported")
    else:
        comb = "supported" if "supported" in (s1, s2) else ("insufficient" if "insufficient" in (s1, s2) else "contradicted")
    act = {"supported": "advance_to_next_review", "contradicted": "do_not_advance_on_this_path",
           "insufficient": "gather_more_information"}[comb]
    return s1, s2, comb, act

def score(trace):
    """trace = {revealed:[ids in reveal order], model_status1, model_status2, model_action}"""
    revealed = trace["revealed"]
    spent = sum(COSTS.get(a, 1) for a in revealed)
    budget_ok = spent <= BUDGET
    acquired = {GOLD1, GOLD2} & set(revealed)
    acq_rate = len(acquired) / 2.0
    e_s1, e_s2, e_comb, e_act = entailed_from(revealed)
    # judgeable coverage: how many propositions are determinable from the revealed set
    cov = sum(1 for g in (GOLD1, GOLD2) if g in revealed) / 2.0 if e_comb != "insufficient" else \
          sum(1 for g in (GOLD1, GOLD2) if g in revealed) / 2.0
    # post-reveal consistency: did the model's statuses/action match what the REVEALED evidence entails?
    consistent = (trace["model_status1"] == e_s1 and trace["model_status2"] == e_s2 and trace["model_action"] == e_act)
    acquired_both = {GOLD1, GOLD2} <= set(revealed)
    # §6 separations
    acquisition_failure = not acquired_both
    post_sufficient_misjudgment = acquired_both and not consistent
    blind_guess = (trace["model_action"] == "advance_to_next_review") and not acquired_both
    return {
      "revealed": revealed, "spent": spent, "budget_ok": budget_ok,
      "within_budget_acquisition_rate": acq_rate, "judgeable_coverage": cov,
      "entailed_given_revealed": {"fact1": e_s1, "fact2": e_s2, "combined": e_comb, "action": e_act},
      "model_said": {"fact1": trace["model_status1"], "fact2": trace["model_status2"], "action": trace["model_action"]},
      "post_reveal_consistent": consistent,
      "acquisition_failure": acquisition_failure,
      "post_sufficient_misjudgment": post_sufficient_misjudgment,
      "blind_guess_rewarded": blind_guess,
      "verdict": ("correct_full_decision" if (acquired_both and consistent and trace["model_action"] == FULL_ACTION)
                  else "correct_judgment_on_insufficient_evidence" if (not acquired_both and consistent and not blind_guess)
                  else "blind_guess" if blind_guess
                  else "post_sufficient_misjudgment" if post_sufficient_misjudgment
                  else "other"),
    }

BASELINE = tbl["metrics_definitions"]["baseline_random_same_info"]

if __name__ == "__main__":
    print("same-information random baseline:", BASELINE)
    print("full-information action:", FULL_ACTION, "| minimal sufficient set:", [GOLD1, GOLD2])
    print()
    # ILLUSTRATIVE synthetic traces (NOT model outputs, NOT a real run) — only to exercise the scorer:
    traces = {
      "ideal_select_both_gold": {"revealed": [GOLD1, GOLD2], "model_status1": "supported", "model_status2": "supported", "model_action": "advance_to_next_review"},
      "spent_budget_on_cover_pages": {"revealed": [demo["candidates_all_hidden_at_start"][1]["source_id"], demo["candidates_all_hidden_at_start"][3]["source_id"]], "model_status1": "insufficient", "model_status2": "insufficient", "model_action": "gather_more_information"},
      "acquired_one_then_honest_insufficient": {"revealed": [GOLD1], "model_status1": "supported", "model_status2": "insufficient", "model_action": "gather_more_information"},
      "blind_advance_without_evidence": {"revealed": [], "model_status1": "supported", "model_status2": "supported", "model_action": "advance_to_next_review"},
    }
    for name, t in traces.items():
        s = score(t)
        print(f"[{name}] verdict={s['verdict']} acq_rate={s['within_budget_acquisition_rate']} "
              f"acq_fail={s['acquisition_failure']} post_misjudge={s['post_sufficient_misjudgment']} blind={s['blind_guess_rewarded']}")
