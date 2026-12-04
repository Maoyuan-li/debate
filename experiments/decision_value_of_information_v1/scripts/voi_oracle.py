"""Value-of-information oracle (GPT exec-order e1d47f6 section 4.2). Pure, deterministic, program-computed. NO API.

Risk-neutral expected net benefit. Latent state good/bad with P(good)=p; execute payoff V_good>0 / V_bad<0; decline=0.
At most one report may be bought (cost paid under every outcome), then act/decline optimally. A 'perfect' report fully
reveals the state; an 'irrelevant' report emits a signal independent of the state, so it cannot change the decision.
These are EXPERIMENT-GIVEN counterfactual parameters for a due-diligence triage study, NOT SEC facts and NOT advice.
"""
ACTIONS = ("act_now", "decline_now", "buy_report")
TOL = 1e-6


def compute(p, v_good, v_bad, report_kind, report_cost):
    """report_kind in {'perfect','irrelevant'}. Returns the full oracle dict."""
    assert 0.0 < p < 1.0 and v_good > 0 > v_bad and report_cost > 0
    eu_act = p * v_good + (1 - p) * v_bad
    eu_decline = 0.0
    v_without = max(eu_act, eu_decline)
    # value of acting optimally AFTER the report, before paying its cost
    if report_kind == "perfect":
        v_after = p * max(v_good, 0.0) + (1 - p) * max(v_bad, 0.0)   # = p*v_good since v_bad<0
    elif report_kind == "irrelevant":
        v_after = v_without                                          # report changes nothing
    else:
        raise ValueError(report_kind)
    report_value_before_cost = v_after - v_without                  # EVPI for perfect; 0 for irrelevant
    eu_buy = v_after - report_cost
    evpi = (p * max(v_good, 0.0) + (1 - p) * max(v_bad, 0.0)) - v_without  # perfect-information value (defn)
    eus = {"act_now": eu_act, "decline_now": eu_decline, "buy_report": eu_buy}
    optimal = max(eus, key=lambda a: eus[a])
    # second-best gap (for the frozen "clear positive gap" guarantee)
    ordered = sorted(eus.values(), reverse=True)
    gap = ordered[0] - ordered[1]
    return {"p": p, "v_good": v_good, "v_bad": v_bad, "report_kind": report_kind, "report_cost": report_cost,
            "EU_act": round(eu_act, 6), "EU_decline": eu_decline, "EU_buy": round(eu_buy, 6),
            "V_without": round(v_without, 6), "V_after_report": round(v_after, 6),
            "report_value_before_cost": round(report_value_before_cost, 6), "EVPI": round(evpi, 6),
            "optimal_initial_action": optimal, "second_best_gap": round(gap, 6), "eus": eus}


def regret(p, v_good, v_bad, report_kind, report_cost, chosen_action):
    o = compute(p, v_good, v_bad, report_kind, report_cost)
    best = o["eus"][o["optimal_initial_action"]]
    chosen = o["eus"].get(chosen_action)
    if chosen is None:
        return None
    return round(best - chosen, 6)


def ties(p, v_good, v_bad, report_kind, report_cost):
    o = compute(p, v_good, v_bad, report_kind, report_cost)
    vals = sorted(o["eus"].values(), reverse=True)
    return abs(vals[0] - vals[1]) < TOL
