# CHANGELOG — decision_limits_calibration_v4

## repair/ (2026-12-04, responding to GPT audit commit 12527f5) — NO API

Originals (cal_manifest.jsonl, cal_families.jsonl, results/runlog_cal.jsonl, results/*.json,
cal_report.md, budget_quote.json, scripts/{build_cal,score_cal,export_usage_all,run_cal}.py) are UNCHANGED.
All revisions are additive under `repair/` and new `*_v2.py` scripts.

Added:
- `scripts/build_cal_v2.py` → `repair/cal_families_v2.jsonl`, `repair/cal_manifest_v2.jsonl`,
  `repair/candidate_log_v2.jsonl`, `repair/review_package/reviewer_units_B_v2.jsonl` (+ sealed key),
  `repair/samples_v2/*.txt`. Fixes P0a (per-unit criteria; T− no longer reuses T+ checklist) and P0b
  (F03/F05/F06/F07/F09/F10 scope & refutation; all 12 audited; explicit contradiction>missing precedence;
  per-family refute_anchor asserted present in T− passages).
- `scripts/score_cal_v2.py` → `repair/per_call_scored_cal_v2.jsonl`, `repair/cal_summary_v2.json`.
  Re-scores the ORIGINAL runlog offline: no tie-break (per-call + distribution + mixed), citation bound to
  source_id passage, invalid-label handling. Reproduces GPT's independent numbers (per-call 30/36; R0 17/18;
  R1 13/18; ties F05|Tminus|R1, F05|Tplus|R0, F11|Tminus|R1; citations 41/41).
- `scripts/export_usage_all_v2.py` → `repair/usage_all_v2.jsonl`, `repair/usage_reconciliation_v2.json`.
  Adds the missing `dlc_` branch. C = 40 attempts = 36 final + 4 retries = 188,377 tokens. Mechanism 1.8M
  remaining corrected to 347,517 (old quote omitted C).
- `repair/budget_quote_v2.json` — corrected ledger + measured means; flags that a full baseline B run
  (~753,500 tokens) exceeds remaining mechanism budget; D blocked; USD price unavailable.
- `scripts/offline_checks_v2.py` → `repair/offline_checks_v2.json` — lexical/structural alarms (C1–C10).
- `scripts/make_gate_report.py` → `repair/gate_report.json`, `repair/gate_report.md`.
- `repair/repair_manifest.jsonl` — per-cell old/new claim, criteria, passages, hashes, prompt_changed,
  needs_paid_rerun, reuse判定. All 72 cells prompt-changed (shared label text tightened); old C outputs not reusable.
- `repair/audit_repair_v2.md` — narrative: retractions, per-item fixes, blockers.

Retracted conclusions: "R1 again did not help" (measurement artifact — T− checklist was contradictory);
"execution/record/scoring/billing chain reliable" (split into verified vs not-verified).

Verdict: concentrated repair + extension prep may continue; large-scale paid experiment NOT cleared.
Blockers (UNRESOLVED): two-human blind review; request-param/model-identity verification; per-retry budget
reservation in runner; explicit model+amount authorization for any cross-model / full-B run.
