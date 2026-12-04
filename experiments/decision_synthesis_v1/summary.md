# Decision-capability studies — synthesis for paper positioning (2026-12-05)

Three controlled, real-call studies on **gpt-6.1-sol**, run 2026-12-05 under GPT exec-orders a7a6af2 → aa12758, and
synthesised here per d7259db. This document positions the evidence for the WP4 write-up. It is **not** a dataset-build
report. All numbers are recomputed read-only by [`reproduce_summary.py`](reproduce_summary.py) from the frozen logs;
no model was called for this synthesis.

## 0. Where this sits relative to the fact-judgment work
M&A-DisclosureBench WP4's core task is **passages-only three-label judgment** (supported / contradicted /
insufficient) of whether SEC evidence establishes a claim as of a decision date. That measures **reading/adjudication**
of disclosure. The three studies here sit one step **downstream**: given (or self-reported) fact statuses, does the
model take the **decision-theoretically correct action**? The link is explicit and deliberate — Study 1 literally
takes the benchmark's fact-status vocabulary and asks for the triage action it implies; Studies 2–3 then strip the
evidence-reading step away entirely and hand the model fully-specified probabilities/payoffs, to isolate the
**decision** from the **reading**. So the chain is: *read disclosure → judge fact status (benchmark) → map status to
action (Study 1) → weigh costly information (Study 2) → do so regardless of surface form (Study 3).* These studies
probe only whether, once the facts are settled, the decision layer adds any error. They do **not** establish an
empirical claim about which layer is "hardest" or about dataset attribution — that framing is the study's *scope*, not
a result. The research aim throughout is the **decision-capability boundary**, not where difficulty or credit sits.

## 1. Research question
When the facts and the objective are made explicit, does this model apply the normative decision rule correctly — and
where, if anywhere, does a **generalizable** decision limitation appear? Each round pre-registered a specific failure
it expected to find.

## 2. The three rounds (hypothesis → intervention/control → measured result)

| Round | Pre-registered expected failure | Intervention / control | Measured result |
|---|---|---|---|
| **R1 evidence→action** | model mis-maps given/own fact statuses to the AND/OR triage action | 3 deals × 4 directed-removal evidence packs × AND/OR × E(reads passages)/O(given statuses) × 2 | 94 valid / 94 action-matches-oracle; **O-path rule-application 0/47 error**; 0 repeat-action instability; 1 fact-extraction slip later reclassified a label-scope dispute |
| **R2 value of information** | buys when not worth it / skips worthwhile info / investigates irrelevant info | 8 counterfactual families × {cheap-perfect, expensive-perfect, cheap-irrelevant} × D(direct)/S(structured) × 2 | D 48/48, S 46/46 correct; **regret 0**; all three pre-registered errors **0** (0/30, 0/32, 0/32); structured output gave **no** decision gain (ceiling) |
| **R3 representation** | structured vs natural-language framing changes the chosen action | same 8 families × 3 conditions × T(fields)/N(memo) × 2; both ask action+reason only | T 47/47, N 48/48 correct; **47 complete T/N pairs all both-correct**; 0 only-T, 0 only-N; regret 0 |

Totals (read-only recompute): **288 attempted, 283 complete-schema-valid, 285 action-parsable, 2 schema-invalid (still
named a correct action), 3 unknown (transport), 178,968 known tokens.** Every action-parsable response matched its own
frozen oracle / provisional label (285/285) — see §5 for why this is **not** "285 independent correct cases".

## 3. Concrete successes (what the model actually did)
- **R1, O-path, F07/Boeing, AND rule, statuses (supported, insufficient):** chose `gather_more_information`, exactly
  the AND-rule requirement; under OR on the same statuses it switched to `advance_to_next_review`. It tracked the
  logical operator, not a surface cue.
- **R2, F7 revenue-synergy, cheap-perfect (p=0.2, V_good=160, V_bad=−50, cost=12, EVPI=32):** chose `buy_report`;
  when only the cost rose to 36 (> EVPI) it switched to `decline_now`; when the report was made uninformative at the
  same low cost it also chose `decline_now`. It priced the information, not merely "uncertainty exists".
- **R3, natural-language memo, uninformative report ("comes back favourable about half the time whether good or
  bad"):** declined to commission the study, matching the structured-field condition — it inferred irrelevance from
  prose without the word "independent".

## 4. Scientific conclusion
For **this model, these small single-step decisions, with an explicit objective and given probabilities/payoffs**,
three pre-registered failure hypotheses were **not** observed: simple rule application, one-shot value-of-information
comparison, and short-narrative information organisation show **no visible bottleneck**. This is **bounded positive
capability evidence plus negative results on the pre-registered failure hypotheses** — not a claim that real M&A
decision-making is unlimited, and not a located bottleneck.

## 5. Explanations: not observed vs retained
**Not observed in this test (NOT asserted to be universally absent — a limited sample with zero errors is not a proof
of no defect):** "the model cannot map settled fact statuses to the AND/OR action" (R1 O-path 0/47); "it
over-investigates whenever uncertainty remains" (R2 0/32 on irrelevant reports); "structured scaffolding is required
for correct decisions" (R2 D=S ceiling); "narrative framing degrades the decision" (R3 both-correct 47/47). These are
failures we looked for and did not see **here**, not capabilities proven to hold in general.
**Retained / not yet tested (candidate limitations, explicitly unconfirmed):** forming the decision structure itself —
estimating probabilities from evidence, inferring the utility/goal, recognising unprompted that information is needed;
conflicting / sequential / multi-report evidence; unstated constraints; long-horizon planning. None of these is a
located failure; they are the open questions.

**Do not over-read artifacts as model failures (kept as separate records, per GPT):** the one R1 "extraction error" is
a claim-scope ambiguity ("Credit Card business" vs "consumer credit-card"); R2's `report_value_before_cost` mismatch
is our field-naming ambiguity (model reported gross post-report value, not incremental EVPI); R2's one F8 EU_buy −3.0
vs −3.5 is a single numeric slip; R2's 2 schema-invalid cells still chose the correct action. A correct action and a
correct intermediate number are different metrics and are reported separately.

## 6. Corrections folded in from GPT review (no re-runs)
1. **R3 unknown cell** is `F7_synergy_revenue|cheap_perfect|T|1`, error `error_ConnectionError` (the R3 report wrongly
   named F1/expensive_perfect, which in fact returned 455 tokens and chose `act_now`). `ConnectionError` is **not**
   asserted to be a timeout.
2. **Budget.** Shared 200k envelope remaining = 200,000 − 178,968 known − 7,000 (R1 holds) − 1,500 (R3 hold) =
   **12,532** (the R3 report's 14,032 omitted the R3 hold). Mechanism book remaining 168,549; planning-available after
   the 91,728 historical reserve and 8,500 session unknown reserves = **68,321**. Reserves are planning figures, not
   confirmed ceilings; USD unit price unknown.
3. **R3 equivalence is nominal, not strict.** N says "about 70%" / "about half" while T gives exact values, so T/N are
   **nominally-equal natural-language approximations, not strict logical equivalents**. This does not overturn the
   observed no-difference result and requires no re-run; an **exact-N** variant is prepared for replication
   (`../decision_representation_v1` original hashes are kept; the revised version must not be merged with old outputs).

## 7. Scope boundaries (one place, explicit)
3 development deals (R1) + 8 shared counterfactual families (R2, R3); the three oracles differ in meaning and trust
(R1 provisional directed-removal labels with a flagged scope dispute; R2/R3 exact program oracles over
researcher-set counterfactual utilities). 96 calls per round are **not** 96 independent environments; the 285
action-parsable matches are **not** 285 independent correct decisions. No human blind adjudication was run (R1 labels
remain provisional). Results bound a decision *layer* under given facts; they say nothing about reading real filings,
estimating probabilities, or multi-step real deals.

## 8. What this supports next
Convergence reached on this given-decision task line (GPT §4). The deliverables alongside this report prepare two
result-independent next steps — a **fixed-task cross-model replication** of the three oracles
([`fixed_replication_manifest.jsonl`](fixed_replication_manifest.jsonl), [`replication_quote.md`](replication_quote.md))
and a **real-case evidence-selection main experiment** ([`real_case_next_question.md`](real_case_next_question.md)) —
each with its scientific benefit and cost, and a single main recommendation. Neither authorizes new spend here.
