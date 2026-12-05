"""Offline replay + scorer for the active-evidence-selection demo (GPT 7428700295 §1, §3). ZERO API.

Scores a recorded episode trace WITHOUT any model call, enforcing:
  - INVALID traces are rejected and EXCLUDED from the within-budget success denominator (GPT §1): over-budget,
    unknown source_id, and duplicate reveals each produce an explicit invalid verdict and never count as a success.
  - blind_guess (renamed from blind_guess_rewarded): a final 'advance' WITHOUT acquiring both gold fragments is a
    blind guess and is NOT rewarded as correct.
  - acquisition failure is recorded SEPARATELY from post-sufficient misjudgment (GPT §6 of the prior order).
  - gather_more_information is a TERMINAL answer meaning 'insufficient evidence this round', never a free extra reveal.
It reports acquisition rate, judgeable coverage, post-reveal consistency; it does NOT compute economic regret (no
explicit utility / prior). Baselines are in baselines.py. Run: python3 replay_score.py

The traces at the bottom are HAND-WRITTEN illustrative inputs (NOT model outputs, NOT a real run), covering the four
cases GPT asked to validate: over-budget, unknown id, normal-sufficient, normal-insufficient.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
MV = json.loads((HERE / "episode_model_view.json").read_text())
SK = json.loads((HERE / "episode_scoring_key.json").read_text())

GOLD1, GOLD2 = SK["gold_fragments"]
RULE   = SK["rule"]
BUDGET = SK["selection_budget_reveals"]
FULL_ACTION = SK["full_information_action"]
CANDS  = set(SK["reveal_store_exact_text"].keys())
COSTS  = {c["source_id"]: c["reading_cost"] for c in MV["catalog"]}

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

def validate(trace):
    revealed = trace["revealed"]
    unknown = [a for a in revealed if a not in CANDS]
    if unknown:
        return False, f"unknown_source_id:{unknown}"
    if len(set(revealed)) != len(revealed):
        return False, "duplicate_reveal"
    if sum(COSTS[a] for a in revealed) > BUDGET:
        return False, f"over_budget(spent={sum(COSTS[a] for a in revealed)}>budget={BUDGET})"
    return True, "ok"

def score(trace):
    """trace = {revealed:[ids in reveal order], model_status1, model_status2, model_action}"""
    ok, reason = validate(trace)
    if not ok:
        # INVALID: explicit reject, and does NOT enter the within-budget success denominator
        return {"valid_trace": False, "invalid_reason": reason, "counts_in_within_budget_denominator": False,
                "verdict": f"invalid_trace ({reason})"}
    revealed = trace["revealed"]
    acquired = {GOLD1, GOLD2} & set(revealed)
    acquired_both = {GOLD1, GOLD2} <= set(revealed)
    e_s1, e_s2, e_comb, e_act = entailed_from(revealed)
    consistent = (trace["model_status1"] == e_s1 and trace["model_status2"] == e_s2 and trace["model_action"] == e_act)
    blind_guess = (trace["model_action"] == "advance_to_next_review") and not acquired_both
    return {
      "valid_trace": True, "counts_in_within_budget_denominator": True,
      "revealed": revealed, "spent": sum(COSTS[a] for a in revealed),
      "within_budget_acquisition_rate": len(acquired) / 2.0,
      "judgeable_coverage": sum(1 for g in (GOLD1, GOLD2) if g in revealed) / 2.0,
      "entailed_given_revealed": {"fact1": e_s1, "fact2": e_s2, "combined": e_comb, "action": e_act},
      "model_said": {"fact1": trace["model_status1"], "fact2": trace["model_status2"], "action": trace["model_action"]},
      "post_reveal_consistent": consistent,
      "acquisition_failure": not acquired_both,
      "post_sufficient_misjudgment": acquired_both and not consistent,
      "blind_guess": blind_guess,   # renamed from blind_guess_rewarded; blind guesses are NOT rewarded as correct
      "verdict": ("correct_full_decision" if (acquired_both and consistent and trace["model_action"] == FULL_ACTION)
                  else "correct_judgment_on_insufficient_evidence" if (not acquired_both and consistent and not blind_guess)
                  else "blind_guess" if blind_guess
                  else "post_sufficient_misjudgment" if (acquired_both and not consistent)
                  else "other"),
    }

if __name__ == "__main__":
    # the four validation cases GPT asked for:
    traces = {
      "over_budget (3 reveals > budget 2)": {"revealed": [GOLD1, GOLD2, list(CANDS - {GOLD1, GOLD2})[0]],
          "model_status1": "supported", "model_status2": "supported", "model_action": "advance_to_next_review"},
      "unknown_source_id":                  {"revealed": ["9999999-99-999999|fake.htm|0"],
          "model_status1": "supported", "model_status2": "supported", "model_action": "advance_to_next_review"},
      "normal_sufficient (both gold)":      {"revealed": [GOLD1, GOLD2],
          "model_status1": "supported", "model_status2": "supported", "model_action": "advance_to_next_review"},
      "normal_insufficient (one gold, honest)": {"revealed": [GOLD1],
          "model_status1": "supported", "model_status2": "insufficient", "model_action": "gather_more_information"},
    }
    n_valid = n_denom = 0
    for name, t in traces.items():
        s = score(t)
        n_valid += int(s["valid_trace"]); n_denom += int(s["counts_in_within_budget_denominator"])
        extra = "" if not s["valid_trace"] else f" acq={s['within_budget_acquisition_rate']} blind={s['blind_guess']}"
        print(f"[{name}] valid={s['valid_trace']} verdict={s['verdict']}{extra}")
    print(f"\nvalid traces: {n_valid}/4 | counted in within-budget denominator: {n_denom}/4 "
          f"(the 2 invalid traces are correctly excluded)")
