# Response to GPT audit 66738e5 — offline fixes only (NO paid model calls)

GPT's audit paused paid calls pending the user's separate explicit approval. This round makes only the verifiable
offline corrections it asked for. No gpt-6.1-sol call was made; `run_timeline.py` now refuses to spend without
`RUN_PAID=1`. v1 files and the v1 run record are preserved unchanged; corrections land in new files (`frozen_v2/`,
`*_v2.*`, hardened `score_timeline.py`, `budget_ledger.*`).

## §1 Scorer hardening (`score_timeline.py`, verifiable via its self-tests)
- **Validity gate:** unknown / duplicate / over-budget source ids → `invalid_trace`, excluded from the accuracy
  denominator, before any judgment credit.
- **Consistency gate:** status↔action mismatch → `contradictory_output` (judgment_failure); illegal/unparsable
  status or action → `format_failure`. The old `supported` branch credited advance+acquisition even when
  status=insufficient — now a contradiction, never correct. The old `noev` branch used an OR so a contradictory
  output could pass — now requires status=insufficient **and** action=gather.
- **Separated failure classes:** `acquisition_failure` (incl. `baseless_advance`), `judgment_failure`,
  `format_failure`, `validity_failure`.
- **`contradicted`** label and status handled; **10 self-tests incl. negatives all PASS** (`python3 score_timeline.py`).
- **Evidence rule:** only REVEALED sources' statuses are credited; unrevealed full text is never counted.

## §2 T2 reveal consistency + blind review
- **Fixed anchor:** D3 T2 supporting body re-anchored from the interest-income table (v1 offset 66726, numbers only)
  to the present-tense going-concern sentence actually cited in the adjudication (frozen_v2 offset 75104:
  *"The Company offers its customers credit card loans, ... and deposit products"*). The revealed text now matches the
  claimed evidence, with full header/time preserved.
- **Blind review:** `blind_review_T1_T2.md` states what counts as going-concern support, counterexamples, and the
  unrevealed-text rule. It also engages GPT's point that the FY2022 10-K was filed only ~6 days before T1, so T1's
  "insufficient" could be either defensible caution OR over-strict rejection — the cell stays `unresolved_disputed`
  and excluded, pending a second independent reviewer.

## §3 Budget ledger + corrected accounting + no auto-resume (`budget_ledger.py`, `budget_ledger.jsonl`)
- **Persistent append-only ledger** with a unique `request_id` per call, reserve estimate, actual tokens, and running
  balances under BOTH views. Seeded with the real v1 calls (436 / 2787 / 2193).
- **Corrected shortfall accounting (GPT's correction adopted):** both figures are PROJECTIONS from the T1-answer
  analog (2787), not exact budgets — **balance view (7,862): remaining 2,446, shortfall ≈341**; **self-cap view
  (7,000): remaining 1,584, shortfall ≈1,203**.
- **Reserve basis fixed:** chars/4 was ~4× low; the runner now uses ~1.05 token/char (observed ≈0.97) and labels the
  reserve an estimate, not a bound. `MAX_OUT_ANSWER=500` is documented as NOT hard-enforced (v1 completion=908).
- **No auto-resume:** `has_open_run()` + an `ALLOW_RESUME=1` gate; and `RUN_PAID=1` is required to spend at all.

## §4 Re-freeze without future-context leak (`build_timeline_v2.py` → `frozen_v2/`, `timeline_manifest_v2.jsonl`)
- **Leak removed:** the model view no longer names any merger/counterparty; `review_context` names only the issuer.
  (v1 had "credit-card merger / Capital One / Discover" in the model input — those mergers were announced in 2024,
  after the 2023 cutoffs: a future-context leak. v1 is retained only as a retrospective simulation record.)
- **Evidence-given control (condition 2):** `*_oracle_view.json` reveals all available BODY sources (no selection,
  no cover) per (deal, cutoff), so autonomous selection can be compared against an evidence-given judgment.
- **Equal-cost baseline recomputed:** `baselines_v2.json` (budget 2, unit cost). The new relevant-but-insufficient
  distractor lowers D3-T2 random acquisition from 0.5 to 0.4; keyword rule still trivially acquires (caveat kept).
- **Distractors:** a REAL relevant-but-insufficient passage added for D3; cover pages remain identification-only.
- **Honest gaps (not faked):** a REAL fact-flip case (business line discontinued between cutoffs) and a REAL
  mutually-conflicting pair are NOT grounded in this cache. The scorer/manifest already support `contradicted` and a
  `supports_claim_as_of_T` flip, so such cases can be added once a real divestiture/forward-exit filing is located.
  No values invented. Original data and labels were not overwritten.

## Capability-abstraction boundary (unchanged, stated)
We still claim only: one model, in one retrospective simulation, raised a point-in-time objection to stale evidence at
T1 and selected the fresher body at T2. This does NOT establish successful decision updating, a located point-in-time
defect, a retrieval advantage, or general over-abstention. The original D3 label/anchor dispute is an evidence-coverage
+ label-reliability question, not a located reasoning failure. Paid runs remain paused until the user explicitly
authorizes a specific model + budget.
