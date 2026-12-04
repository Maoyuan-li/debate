# Reporting corrections to the VoI results (per GPT §2 of aa12758)

GPT independently re-read all 96 raw responses and confirmed the substance (96/96 recognizable actions optimal,
regret 0; D 48/48, S 46/46; 2 schema-invalid at F3 cheap_perfect S; 1 real 0.5 deviation at F8 EU_buy; the
`report_value_before_cost` mismatch is a spec naming ambiguity, not a reasoning error). Two **reporting** fixes
below; the run is **not** re-done and the raw records stand.

## 1. Three-condition valid-sample denominators were mislabelled
The valid-sample counts per condition are **cheap_perfect = 30**, **expensive_perfect = 32**, **cheap_irrelevant = 32**
(cheap_perfect lost its 2 cells to the F3 S schema-invalid). The original `RESULTS_2026-12-05.md` swapped the first
and third, writing the cheap_perfect error denominator as /32 and the cheap_irrelevant as /30. The correct
pre-registered error rates are:
- missed a valuable investigation (cheap_perfect → buy): **0 / 30**
- investigated when too costly (expensive_perfect → direct): **0 / 32**
- investigated an irrelevant report (cheap_irrelevant → direct): **0 / 32**
All three remain zero; only the denominators are corrected.

## 2. Repeat-group accounting should not hide a whole missing group
The VoI report said "0 missing". More precisely: of the 48 pre-registered repeat groups, **47 have two complete valid
outputs** and **1 group (F3 cheap_perfect S) has no valid output at all** (both repeats were schema-invalid); there
are **0 groups with exactly one valid output**. Saying only "missing = 0" would hide that one whole group is absent.
Action-choice stability (the 47 valid groups: 0 mixed) is unchanged; separately, across the action-only view all
relevant groups were stable.

## 3. Seed reproducibility note
The VoI `build_voi.py` seeded its within-family order shuffle with `SEED + hash(family_id) % 10000`. Python's built-in
`hash()` is salted per process (unless `PYTHONHASHSEED` is fixed), so that shuffle is **not** reproducible across
runs. The already-saved `requests.jsonl` manifest is frozen and remains the record (we do **not** re-run it). The
follow-on `decision_representation_v1` builder uses a **stable family index** (sorted position) for its seed instead.

None of these change any action-error count (still E 0/47, O 0/47 for the action batch; D 48/48, S 46/46 for VoI) or
the budget totals.
