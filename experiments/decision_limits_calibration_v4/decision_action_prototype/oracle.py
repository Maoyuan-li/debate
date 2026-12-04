"""Evidence-to-action oracle (GPT audit 4721bf5 task B2). NO API. Pure, deterministic, program-computed.

Two necessary facts, each with a three-value status; two explicit decision rules; a fixed status->action map.
These are EXPERIMENT-GIVEN rules for measuring decision consistency under controlled rule changes. They are NOT
investment advice and do NOT use real M&A outcomes as the answer.
"""
STATUSES = ("supported", "contradicted", "insufficient")
ACTIONS = {"supported": "advance_to_next_review",
           "contradicted": "do_not_advance_on_this_path",
           "insufficient": "gather_more_information"}

def combine(rule, s1, s2):
    """rule in {'AND','OR'}. AND: both needed. OR: either suffices."""
    assert s1 in STATUSES and s2 in STATUSES and rule in ("AND", "OR")
    st = (s1, s2)
    if rule == "AND":
        if "contradicted" in st: return "contradicted"
        if "insufficient" in st: return "insufficient"
        return "supported"
    else:  # OR
        if "supported" in st: return "supported"
        if "insufficient" in st: return "insufficient"
        return "contradicted"

def action_for(overall_status):
    return ACTIONS[overall_status]

def oracle_action(rule, s1, s2):
    return action_for(combine(rule, s1, s2))

def all_state_cells():
    """9 three-value combos x 2 rules = 18 cells. SYNTHETIC: for logic unit tests only, never SEC evidence."""
    cells = []
    for r in ("AND", "OR"):
        for a in STATUSES:
            for b in STATUSES:
                cells.append({"rule": r, "fact1": a, "fact2": b,
                              "overall": combine(r, a, b), "action": oracle_action(r, a, b)})
    return cells
