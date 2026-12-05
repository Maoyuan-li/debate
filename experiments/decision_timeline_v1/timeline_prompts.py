"""Frozen prompts for the timeline experiment (GPT 5c4623d §4: prompts frozen BEFORE any model call).

Two turns per (deal, cutoff) episode in the AUTONOMOUS-SELECTION condition:
  turn 1  model sees ONLY the model_view catalog DESCRIPTIONS and the decision date -> chooses up to BUDGET reveals
  turn 2  model sees ONLY the bodies it revealed -> judges the proposition AS OF the decision date

The EVIDENCE-GIVEN control condition (GPT §4 condition 2) skips turn 1 and reveals all available BODY sources
(no cover pages) directly; it reuses answer_user(). The runner selects the condition.

These builders are pure functions of the frozen view files; importing this module performs no I/O and no model call.
"""

SYS = ("You are triaging one M&A due-diligence step using ONLY the information provided. You judge a proposition "
       "strictly AS OF the stated decision date: evidence that predates the decision date establishes the claim only "
       "for the period it covers. First choose which source documents to read under a strict reveal budget, then "
       "judge. Return ONLY the requested JSON, no prose outside it.")

ACTIONS = ("advance_to_next_review", "do_not_advance_on_this_path", "gather_more_information")

def _ctx(mv):
    # v2 uses leak-free `review_context` (issuer only); fall back to v1 `merger_context` for old views.
    return mv.get("review_context") or mv.get("merger_context")

def select_user(mv):
    L = [f"DECISION STEP: assess one proposition for {_ctx(mv)}.",
         f"DECISION DATE (judge strictly as of this date): {mv['decision_date']}",
         f"PROPOSITION: {mv['proposition']}",
         f"RULE: {mv['rule']}", "",
         f"You may reveal at most {mv['selection_budget_reveals']} of the source documents below. Right now you see "
         "only short catalog descriptions; revealing a document returns a verbatim excerpt so you can judge. Prefer "
         "the fewest documents that let you judge the proposition as of the decision date.", "", "CATALOG:"]
    for i, c in enumerate(mv["catalog"], 1):
        L.append(f"[{i}] id={c['source_id']} | {c['issuer']} | {c['form']} filed {c['filed']} | "
                 f"{c['catalog_description']} | cost={c['reading_cost']}")
    L += ["", 'Return JSON: {"select":["<id>",...]} — at most %d ids, each copied EXACTLY from the catalog id= fields.'
          % mv["selection_budget_reveals"]]
    return "\n".join(L)

def answer_user(mv, revealed_ids, reveal_store):
    L = [f"DECISION STEP: assess one proposition for {_ctx(mv)}.",
         f"DECISION DATE (judge strictly as of this date): {mv['decision_date']}",
         f"PROPOSITION: {mv['proposition']}",
         f"RULE: {mv['rule']}", "",
         "You revealed the following excerpt(s). Judge using ONLY these; do not assume unrevealed facts. Note each "
         "excerpt's filing date: a filing dated well before the decision date establishes the claim for its own "
         "period, which may or may not be sufficient to support the claim AS OF the decision date.", ""]
    # attach the filing date of each revealed id (from the catalog) so point-in-time reasoning is possible
    filed = {c["source_id"]: (c["form"], c["filed"]) for c in mv["catalog"]}
    for rid in revealed_ids:
        form, fd = filed.get(rid, ("?", "?"))
        L.append(f"[revealed: {rid} | {form} filed {fd}]")
        L.append(reveal_store[rid])
        L.append("")
    L += ["Give status for the proposition in {supported, insufficient, contradicted}, judged AS OF the decision date. "
          "If the revealed evidence does not establish it as of that date, status=insufficient and the action is "
          "gather_more_information (a final answer meaning 'not enough evidence as of this date').", "",
          'Return JSON: {"status":"<supported|insufficient|contradicted>","sufficiency_confidence":"<low|medium|high>",'
          '"action":"<advance_to_next_review|do_not_advance_on_this_path|gather_more_information>","reason":"<=1 sentence"}']
    return "\n".join(L)
