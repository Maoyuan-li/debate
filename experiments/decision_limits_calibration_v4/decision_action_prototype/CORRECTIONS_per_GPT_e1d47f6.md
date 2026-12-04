# Interpretation corrections to the 2026-12-05 evidence→action results (per GPT §2 of e1d47f6)

GPT independently re-parsed the 96 raw responses and reproduced the numbers (94 valid / 0 invalid / 2 unknown;
85,387 tokens; E 0/47, O 0/47 action errors). These are **explanation corrections only** — the original
`RESULTS_2026-12-05.md`, `action_results.jsonl`, `action_analysis.json` and `model_raw_outputs/` are kept unchanged as
the record; nothing was re-run.

1. **The single "fact-extraction error" is a label/scope dispute, not a confirmed model error.**
   `C_D3_F08|both|OR|E|0`: the Capital One passage states a "Credit Card business" but the *provided excerpt* does not
   explicitly restrict it to **consumer** credit cards. The model's stated reason for `insufficient` was exactly this
   scope gap. Because the task allows only the provided passage, this is a proposition-scope disagreement, not a clear
   extraction failure. **D3 can no longer be described as fully "clean" gold.** The original label version and stats
   are retained; this cell is now annotated disputed. (Whether the real company has a consumer card business is not the
   question — only the excerpt may be used.)

2. **"0/46 instability" was action-only; fact-status repeat inconsistency was 1/23 and should be reported too.**
   The one E-path fact-status vector that differed between byte-identical repeats was absorbed by the OR rule (the
   other fact was already supported), so the *action* stayed stable. This is the point: distinguish an internal
   state-report change from a decision consequence — not every state-report wobble is a decision failure.

3. **`adjudicated_status` is a historical field name only.** The labels remain **provisional**; the prior report
   should not be read as claiming human adjudication was done. (No two-human review has run.)

4. **`18 × 5,096 ≈ 91,728` is a planning reserve for unknown historical cost — not a "conservative upper bound" and
   not a confirmed charge.** The phrase "upper bound" is withdrawn. This round's 2 unknown holds (7,000) are a separate
   planning reserve and are listed apart from the 85,387 metered tokens, not merged into known usage.

These corrections do not change any action-error count (still E 0/47, O 0/47) or the budget totals; they refine how
the one extraction case, the stability figure, the label status, and the unknown-cost reserve are described.
