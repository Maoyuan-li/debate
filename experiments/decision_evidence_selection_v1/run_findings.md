# D3 active-evidence-selection — real smoke run findings (gpt-6.1-sol, 2026-12-05)

Real run by [`run_episode.py`](run_episode.py) on the already-authorized gpt-6.1-sol (READ endpoint), within the
existing shared decision envelope. **2 replicates, 4 model calls, 4,670 tokens metered** (`dlsel_*` in
`data_v06_pilot/usage.jsonl`); envelope left after: **7,862**. Raw outputs in `model_raw_outputs/dlsel_*.json`,
per-replicate scores in `run_results.jsonl`, totals in `run_summary.json`. This is **one case on a fixed menu** — not
an independent-case count, and conclusions below are about this single episode only.

## What the model did (both replicates, identical — temperature 0)
1. **Evidence acquisition: selected both gold fragments** (`cof-20230630@52800`, `dfs-20221231@9600`), acquisition
   rate **1.0**, zero budget wasted. **But this only ties the trivial keyword/section baseline** (which also reaches
   1.0 because the catalog descriptions separate bodies from cover pages) and is above random only in the weak sense
   (random P(full)=1/6). **So acquisition here does NOT demonstrate evidence-selection capability beyond an obvious
   catalog rule** (exactly GPT's §2 caution).
2. **Post-reveal judgment: diverged from our provisional label on proposition 2.** It marked proposition 1 (Capital
   One credit-card business) **supported** — agreeing with the label — and proposition 2 (Discover consumer
   credit-card business) **insufficient**, with the reason that *Discover's February-filed 10-K does not establish the
   status as of the July 31 decision date*. Under AND it therefore answered `gather_more_information`.

## How to read this honestly (NOT a confirmed defect)
The offline scorer mechanically returns `post_sufficient_misjudgment`, because it compares to our **provisional** label
which treats the Discover 10-K (filed 2023-02-23, FY2022) as establishing ongoing status at 2023-07-31. **The model's
divergence is a defensible point-in-time objection, not an obvious error:** whether a February 10-K establishes a
business line "as of" a July decision date is exactly the point-in-time question the benchmark itself cares about
(available_at vs decision date), and D3 already carries a flagged label caveat. So this run surfaces a **label-vs-model
disagreement on point-in-time sufficiency**, which we report as such — we do **not** claim a located model defect, and
we do not reward any answer as "correct" against a contestable label. Resolving it needs a human point-in-time
adjudication of the provisional label, not more model calls.

## Net for this case
- Acquisition: perfect but **baseline-level** (does not beat the obvious section rule).
- Judgment-on-revealed: correct on fact 1; on fact 2 the model was **stricter than our provisional label** on
  point-in-time grounds. The honest status is *unresolved label dispute*, pending human adjudication.
- Determinism: both replicates byte-identical in decision and reasoning.
- This is a process demonstration on one real deal; generalizing requires more independent real decision cases, not
  menu reshuffling.
