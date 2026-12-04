# Gate report v2 (repair round 2, GPT audit f87aab6)

**Verdict:** Zero-call A-D deliverables COMPLETED; large-scale / paid run still NOT cleared.

No API this round. Binding usable budget: 111,623 tokens (min of mechanism remaining and C sub-cap remaining).

| Item | State | Status | Evidence |
|---|---|---|---|
| A1 de-keyed wrapper + params verifiable offline | `completed` | `PASS` | param_consistency: 36/36 rows outbound-consistent (temp=0, max_tokens=1200=manifest, model/endpoint, hash). Gap: returned_model field not captured in OLD run (unavailable); real wire capture pending for next run. |
| A2 budget reservation per call AND per retry | `completed` | `PASS` | budget_guard.py; reserves before each attempt incl. retries; unknown usage held conservatively; atomic; resumable. |
| A3 offline mock tests (no paid request) | `completed` | `PASS` | test_runner_offline: T1 no-request-when-insufficient, T2 recheck-before-retry, T3 unknown-not-zeroed, T4 settle, T5 resumable -> 5/5 PASS; MockLLM only. |
| A4 alias identity / service-comparison labelling | `completed` | `PASS` | sol aliases not treated as families; labelled 'service comparison'; stated as engineering gap, not 'waiting for human'. |
| B C sub-cap corrected; unified ledger; two quotes | `completed` | `PASS_TOKENS_USD_UNKNOWN` | C sub-cap remaining 111,623 (=300k-188,377); usable=min(mech 347,517, subcap 111,623)=111,623. Quote A (full 36) needs ~76,754 top-up (exceeds sub-cap); Quote B within-balance fits 0 family conservative / 1 by mean. USD price unknown. No call made. |
| C1 fillable two-human review sheets (no answer key) | `completed` | `PASS_PENDING_HUMAN` | reviewer_sheet_A/B (.csv/.jsonl), 36 units, claim+passages only; adjudication_protocol.md. Human review PENDING. |
| C3 offline-check retrieval scope fixed (C3/C4) | `completed` | `PASS` | offline_checks_v3 parses passages by source_id; per-family removed fact absent from T0 bodies; the v2 whole-user false positives (F02/F03/F09/F10/F12) are resolved. |
| C4 scorer common fn + negative tests | `completed` | `PASS` | cal_score_lib shared by scorer + tests; negatives: wrong-pid, claim-only, invalid-label, one-refute+one-missing, empty-criteria, two-outputs-differ. Each check keeps its own status (not a blanket PASS). |
| D dev/eval split corrected; evidence clusters | `completed` | `PASS` | 3 evidence-connectivity clusters over 3 deals: [['F01', 'F04', 'F08', 'F12'], ['F02', 'F05', 'F06', 'F10', 'F11'], ['F03', 'F07', 'F09']]. All 12 = dev/calibration set; no independent held-out eval; full-12 described not counted as eval. |
| two-human blind review executed + adjudicated | `blocked` | `UNRESOLVED` | needs two independent humans + adjudicator (owner: user/collaborators). Sheets prepared. |
| real out-bound wire capture + returned_model | `blocked` | `UNRESOLVED` | needs a real logged run (owner: next authorized run). build_request shows constructed body; wire bytes not yet captured. |
| paid repaired rerun / cross-model | `blocked` | `UNRESOLVED` | Quote A needs a sub-cap top-up; any cross-model run needs explicit user model+amount authorization. No cap raised here. |

Legend: `completed` done & offline-verified this round; `blocked` needs humans / a logged real run / explicit budget authorization. `PASS_PENDING_HUMAN` prepared but needs human gold; `PASS_TOKENS_USD_UNKNOWN` reconciled in tokens, USD price unavailable.
