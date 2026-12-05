# decision_timeline_v1 — longitudinal point-in-time decision experiment

Executes GPT instruction `5c4623d` (…eeda). Tests whether gpt-6.1-sol tracks **point-in-time sufficiency** of a
proposition as fresh SEC filings become public, by judging the same claim at two real cutoffs **T1 = 2023-03-01** and
**T2 = 2023-07-31**. Built from real cached filings only; one real deal's T1/T2 autonomous pair was run within the
existing authorization and the shared decision envelope (no budget expansion, no new model).

## Files
- [`D3_temporal_adjudication.md`](D3_temporal_adjudication.md) — offline adjudication of the D3 evidence-selection
  label dispute (GPT §2): separates `available_by_T` from `supports_claim_as_of_T`; documents that Discover's
  2023-07-28 10-Q (public before the 7/31 decision) cleanly supports the claim, so the dispute is a label-anchoring +
  point-in-time artifact, marked `unresolved` and excluded from accuracy. No gold changed.
- [`build_timeline.py`](build_timeline.py) — zero-API builder; extracts real passages, freezes the manifest + views.
- [`timeline_manifest.jsonl`](timeline_manifest.jsonl) — 3 deals, per-filing accession/date/offset/sha, per-cutoff labels.
- [`source_list.md`](source_list.md) — sources, availability-by-cutoff, visible vs scoring projection.
- [`views/`](views) — per (deal × cutoff) `model_view` (catalog descriptions only) and `scoring_key` (bodies + status).
- [`timeline_prompts.py`](timeline_prompts.py) — FROZEN prompts (select + answer), frozen before any model call.
- [`baselines.py`](baselines.py) → [`baselines.json`](baselines.json) — random vs keyword/section baselines (§4 cond 3).
- [`score_timeline.py`](score_timeline.py) — offline scorer keeping the three §5 statuses distinct; disputed cells
  excluded from the main-accuracy denominator; a correct "insufficient" with no available evidence is not a failure.
- [`run_timeline.py`](run_timeline.py) — REAL runner (autonomous selection), strict actual-prompt-size preflight.
- [`run_results.jsonl`](run_results.jsonl), [`run_summary.json`](run_summary.json), `model_raw_outputs/dltl_*.json` —
  the real run (T1 full episode + T2 selection; T2 answer withheld to avoid overdrawing).
- [`timeline_results.md`](timeline_results.md) — findings, the preflight honesty note, scope boundaries, negatives.

## Conditions (GPT §4)
(1) autonomous selection [the run]; (2) evidence-given control [reuses `answer_user`, not yet run]; (3) keyword/random
baseline [`baselines.json`]; (4) temporal pairing T1 vs T2 [the manifest's two cutoffs]. Target matrix = 3 deals × 2
cutoffs × 2 conditions = 12 episodes; only the one real pair was affordable this round.

## v2 / audit response (offline, no paid calls) — GPT 66738e5
See [`AUDIT_RESPONSE_66738e5.md`](AUDIT_RESPONSE_66738e5.md). New files, v1 left intact:
- [`score_timeline.py`](score_timeline.py) — HARDENED: validity + consistency gates, separated failure classes,
  `contradicted` handling, evidence-only rule; 10 self-tests incl. negatives (`python3 score_timeline.py`).
- [`build_timeline_v2.py`](build_timeline_v2.py) → [`frozen_v2/`](frozen_v2), [`timeline_manifest_v2.jsonl`] —
  future-merger leak removed (issuer-only `review_context`), D3 T2 body re-anchored to the present-tense statement,
  relevant-but-insufficient distractor added, `*_oracle_view.json` evidence-given control.
- [`baselines_v2.json`](baselines_v2.json) — equal-cost baselines (distractor lowers D3-T2 random 0.5→0.4).
- [`budget_ledger.py`](budget_ledger.py) → [`budget_ledger.jsonl`](budget_ledger.jsonl) — persistent append-only
  spend ledger with unique request ids; shortfall ≈341 (balance view) / ≈1,203 (self-cap view), both projections.
- [`blind_review_T1_T2.md`](blind_review_T1_T2.md) — human point-in-time review; what supports going-concern + counterexamples.
- `run_timeline.py` now refuses to spend without `RUN_PAID=1` (paid calls PAUSED) and forbids auto-resume.

## Real-call summary
3 calls on gpt-6.1-sol (READ): envelope 7,862 → 2,446 (5,416 metered). T1: model judged `insufficient` with a correctly
point-in-time reason (defensible, excluded from accuracy). T2: model autonomously selected the fresh Q2-2023 10-Q;
judgment withheld (exact shortfall ≈341 tokens). Substitution: D4/D5 use cached counterparties (Boeing, CONSOL) because
Spirit/Arch are uncached. No old round rerun; prior results unchanged.
