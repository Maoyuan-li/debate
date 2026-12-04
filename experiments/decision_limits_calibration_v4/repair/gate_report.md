# Gate report (repair round, GPT audit 2026-12-04 / commit 12527f5)

**Verdict:** CONCENTRATED REPAIR + EXTENSION PREP MAY CONTINUE; LARGE-SCALE PAID EXPERIMENT NOT CLEARED.

- No API calls this round. Prompt-changed cells: 72/72 (shared label text + several claims/criteria repaired).
- Executed C cells needing a paid rerun under v2: 18 (×2 repeats = 36 calls).
- Critical budget finding: A full repaired-B run on the baseline alone (~753,500 tokens) exceeds the remaining mechanism budget (347,517); cross-model (D) cannot proceed without explicit new budget. The 36-call C-subset re-validation (~188k) fits, but stays gated on human review.

| Gate | Status | Evidence |
|---|---|---|
| **P0a** T- units no longer reuse the T+ R1 checklist | `PASS` | build_cal_v2 criteria_by_unit; offline C1 PASS; 0/12 T-\|R1 systems equal T+\|R1 (was 12/12). |
| **P0b** Claim scope & refutation logic repaired (F03,F05,F06,F07,F09,F10) + all 12 audited | `PASS_PROVISIONAL` | F03 T- -> direct negation; F05 narrowed to Leer-franchise/Core objects + genuine conjunction; F06/F07 keep two-party, flip one requirement; F09 bounded to Defense & Space segment; F10 grounded to gold wording. refute anchors present (C3 PASS). STILL provisional: AI-authored, not human gold. |
| **P1-tie** Scorer tie handling (no majority-vote tie-break) | `PASS` | score_cal_v2 reports per-call + full distribution + mixed flag. per-call 30/36 (R0 17/18, R1 13/18); 3 tie cells surfaced: F05\|Tminus\|R1, F05\|Tplus\|R0, F11\|Tminus\|R1. |
| **P1-cite** Citation bound to cited passage (not whole prompt) | `PASS` | score_cal_v2 binds quote to source_id passage body; invalid-pid/claim-only/wrong-passage fail. Old run re-bound: 41/41 (now bound to the cited passage body, not the whole prompt). |
| **P1-usage** C usage reconciled; mechanism budget corrected | `PASS_TOKENS_USD_UNKNOWN` | export_usage_all_v2 adds dlc_ branch. C: 40 attempts = 36 final + 4 retries (match=True), 188,377 tokens. mechanism used v2+S+C=1,452,483; remaining=347,517 (old quote wrongly said 535,894). USD unit price UNAVAILABLE. |
| **P1-invalidlabel** Invalid-label handling | `PASS` | score_cal_v2 flags any label outside the 3-set; invalid labels in old run = 0. |
| **retry-budget** Per-call AND per-retry budget reservation in runner | `UNRESOLVED` | run_cal.py checks a group cap once but does not reserve budget before each retry; must be added before any rerun. |
| **GATE1** Claim/criteria/evidence/label consistent; human divergence adjudicated; traceable gold | `UNRESOLVED` | Internal consistency + AI refutation anchors PASS (C1-C3,C6,C9). BUT two-human blind review of the 36 v2 reviewer units (repair/review_package/reviewer_units_B_v2.jsonl) is NOT done -> gold not human-verified. |
| **GATE2** Scoring checks (ties, citations, parse, three-value conjunction) pass; failures kept in denominator/log | `PASS` | offline_checks C1-C9; ties surfaced not voted; citations bound; conjunction precedence in every system; empty-usage/errored attempts retained in ledger. |
| **GATE3** Request params verifiable; service alias vs provable underlying model identity | `UNRESOLVED` | No de-keyed wrapper / out-bound param log uploaded; v06_pilot_llm.call impl not in package; gpt-6.1-sol vs 6.2-sol are proxy 'sol' aliases, distinct-family NOT verified. |
| **GATE4** All attempts' cost/usage reconcilable; revised quote covers C + retries + repair calls | `PASS_TOKENS_USD_UNKNOWN` | usage_all_v2 + usage_reconciliation_v2 cover all families incl. C; budget_quote_v2 corrects remaining and uses measured means. USD price still unknown -> token-only. |
| **GATE5** After freeze, all systems run the SAME unit set; no per-model题 selection; dev set separate from eval set | `UNRESOLVED` | v2 set frozen (72 cells, distinct hashes, C5 PASS). Dev set = 3 C families; eval = remaining 9 + full 12. Separation declared in protocol, but repaired rerun not yet executed. |

## Legend
- `PASS` offline-verified fix. `PASS_PROVISIONAL` fixed but AI-authored, needs human gold.
- `PASS_TOKENS_USD_UNKNOWN` reconciled in tokens; USD unit price unavailable.
- `UNRESOLVED` needs human review, param evidence, or a gated rerun — not done this round.

Human review, parameter/model-identity verification, and the paid repaired rerun remain the blockers before any cross-model or large-scale run. This file does not raise any token/USD budget.
