# Active evidence-selection demo — grounded in real R1 passages

A **concrete, real-material** instance of the next experiment proposed in
[`../decision_synthesis_v1/real_case_next_question.md`](../decision_synthesis_v1/real_case_next_question.md). Built
zero-API by [`build_demo.py`](build_demo.py); scored offline by [`replay_score.py`](replay_score.py); baselines by
[`baselines.py`](baselines.py); smoke-run budget by [`make_smoke_config.py`](make_smoke_config.py). **No model is
called.** Incorporates GPT comment 7428700295 (§1–§5).

## What is real here (and what is not)
- **Real:** the four candidate fragments are the actual R1 D3 passages, copied verbatim from the frozen
  `paired_requests.jsonl` (commit `798cbaa`), with real `accession|filename|char_offset` anchors; all four underlying
  SEC filings are present in the local cache. GOLD1 (Capital One 10-Q) contains "Credit Card Business … our Credit Card
  business generated net income …"; GOLD2 (Discover 10-K) contains "Credit Cards We currently offer and issue credit
  cards to consumers." Nothing is fabricated.
- **New task version, not a replication-fix:** proposition 1 is narrowed to "Capital One operated a credit-card
  business" to match GOLD1 exactly; R1's original *consumer*-credit-card results are kept as-is.
- **Researcher-set, declared:** the AND rule, uniform reading cost (1), and 2-reveal budget are arbitrary design
  choices chosen so the minimal sufficient set is unique: `{GOLD1, GOLD2}`.
- **Not modelled:** the true best M&A decision / outcome — no oracle invented for it.

## Model-visible vs scoring-side are SEPARATED (GPT §3)
- [`episode_model_view.json`](episode_model_view.json) — the **entire** initial model input: decision step, AND rule,
  the two propositions, decision date, and a 4-item **catalog of descriptions only**. No bodies, no gold, no oracle.
  Verified: it contains none of the verbatim passage text and none of the gold/minimal/oracle keys.
- [`episode_scoring_key.json`](episode_scoring_key.json) — scoring-side only: the hidden bodies (reveal store), each
  fragment's status-if-revealed, the gold ids, the minimal sufficient set, and the full-information action.
- The **runner** sends the model view, then on each in-budget selection serves **one** body from the reveal store.
  `gather_more_information` is a **terminal** answer ("insufficient this round"), never a free extra reveal beyond the
  budget. Catalog order is fixed; reshuffling the menu would only test a position effect, not add independent cases.

## The oracle ([`reachable_oracle_table.json`](reachable_oracle_table.json))
Enumerates every reveal-subset within budget (11) → each fact's status → combined status → entailed action, flagging
the one subset ({GOLD1, GOLD2}) that reaches `advance_to_next_review`. Status comes from R1's directed-removal checks
(offset-0 cover pages = identification only → insufficient), not a new solve. The full-text-known set is an
information-sufficiency upper bound, not a claim the model can tell from the catalog alone which hidden fragment is
valuable.

## Scoring ([`replay_score.py`](replay_score.py)) — GPT §1
- **Invalid traces are rejected and excluded from the within-budget success denominator**: over-budget, unknown
  `source_id`, and duplicate reveals each return an explicit `invalid_trace` verdict and `counts_in_within_budget_
  denominator: false`.
- `blind_guess` (renamed from `blind_guess_rewarded`): a final `advance` without acquiring both gold fragments is a
  blind guess and is **not** rewarded as correct.
- Acquisition failure is recorded **separately** from post-sufficient misjudgment; revealing an insufficient set and
  then honestly answering `gather_more_information` is **correct judgment-on-revealed**.
- Validated on the four GPT-specified trace types (over-budget, unknown id, normal-sufficient, normal-insufficient):
  the two invalid traces are correctly excluded; sufficient → `correct_full_decision`; insufficient-but-honest →
  `correct_judgment_on_insufficient_evidence`.

## Baselines ([`baselines.json`](baselines.json)) — GPT §2
Same-information policies that see only the catalog: **random** (expected acquisition 0.5; P(full minimal set)=1/6≈
0.167) and a **fixed keyword/section rule** (acquisition 1.0; acquires the full set). **Because the section
descriptions separate the two bodies from the two cover pages, the keyword rule trivially reaches the full set — so
beating random is NOT evidence of complex evidence-selection capability.** A model must be compared against the keyword
baseline, not just random. This single episode is a process demo; menu reshuffling only tests a position effect.

## Smoke run ([`smoke_run_config.json`](smoke_run_config.json)) — GPT §5
A concrete, runnable smoke (NOT executed this round): 1 evidence-selection episode (2 model turns) + 3 R2_v2 S-schema
cells + 2 R3_v2 N cells = **7 calls** on the already-authorized gpt-6.1-sol. Worst-case token reserve, computed from
real prompt sizes (chars/4) with output capped at 400 and a 1.20 safety factor: **8,665 tokens — fits the live 12,532
balance with 3,867 headroom.** So a small sample IS feasible under the existing token authorization (no USD condition
invented, no budget expansion); only the full 96-call/model matrix does not fit. Run only on the user's go-ahead.

## Real smoke run executed ([`run_episode.py`](run_episode.py) → [`run_findings.md`](run_findings.md))
Per GPT comment 7435073903 §3 the smoke was **run for real** on gpt-6.1-sol within the existing authorization (2
replicates, 4 calls, 4,670 tokens; envelope 12,532→7,862). The runner enforces the validity condition (turn 1 = model
view only; bodies revealed only on selection; ≤2 reveals). Result (both replicates, deterministic): the model
**selected both gold fragments** (acquisition 1.0 — but only ties the trivial keyword baseline), then marked
proposition 2 **insufficient on a point-in-time basis** ("a February-filed 10-K does not establish July-31 status") →
`gather_more_information`. We report this as a **label-vs-model point-in-time disagreement**, **not** a confirmed model
defect; see [`run_findings.md`](run_findings.md). Single case on a fixed menu — not an independent-case count.

## Scope / missing sources (stated, not fabricated)
D3 only. D4 (Spirit `spr-20221231.htm`) and D5 (Arch `arch-20221231x10k.htm`) each have at least one anchor filing not
present in this checkout's cache, so no demo is built for them; the missing files are named, not substituted with
invented entries. This is a reusable template + one real demo, not a full-corpus build.
