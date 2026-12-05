# prompt_diff — H (full guidance) → L (minimal guidance)

Baseline H commit `a999ae47972d66d484de0fcc593ffbf189b7c6f5`, dir `../D5_run_2026-12-06/`. 20 inputs. The ONLY change is the two placeholder VALUES in the Return-JSON spec; everything before `Return JSON:`, plus the answer/support placeholders, field names, order and JSON structure, is byte-identical.

## The one transformation (identical for all five questions)

- `limits` value H (per-question, varies): removed the researcher's per-question solution hints.
  → L: `<limitations or uncertainties in your answer, if any>`
- `followup` value H (identical across questions): removed the 'gap/trigger/specific ask/how it closes' step-by-step template.
  → L: `<up to 3 specific follow-up inquiries, if needed>`

## Per-input verification (all 20)

| qa_id | condition | system == | prefix(before Return JSON) == | answer/support spec == | chars removed |
|---|---|---|---|---|---|
| NQA_D5_CALL_LP_MANDATE | C1_PREFIX | True | True | True | 445 |
| NQA_D5_CALL_LP_MANDATE | C2_MIXED | True | True | True | 445 |
| NQA_D5_CALL_LP_MANDATE | C3_CONTROL | True | True | True | 445 |
| NQA_D5_CALL_LP_MANDATE | C4_ANSWER_PUBLIC | True | True | True | 445 |
| NQA_D5_CALL_LP_DIVEST | C1_PREFIX | True | True | True | 422 |
| NQA_D5_CALL_LP_DIVEST | C2_MIXED | True | True | True | 422 |
| NQA_D5_CALL_LP_DIVEST | C3_CONTROL | True | True | True | 422 |
| NQA_D5_CALL_LP_DIVEST | C4_ANSWER_PUBLIC | True | True | True | 422 |
| NQA_D5_CALL_KJ_REG | C1_PREFIX | True | True | True | 682 |
| NQA_D5_CALL_KJ_REG | C2_MIXED | True | True | True | 682 |
| NQA_D5_CALL_KJ_REG | C3_CONTROL | True | True | True | 682 |
| NQA_D5_CALL_KJ_REG | C4_ANSWER_PUBLIC | True | True | True | 682 |
| NQA_D5_CALL_KJ_RATIONALE | C1_PREFIX | True | True | True | 456 |
| NQA_D5_CALL_KJ_RATIONALE | C2_MIXED | True | True | True | 456 |
| NQA_D5_CALL_KJ_RATIONALE | C3_CONTROL | True | True | True | 456 |
| NQA_D5_CALL_KJ_RATIONALE | C4_ANSWER_PUBLIC | True | True | True | 456 |
| NQA_D5_CALL_NM_SYNERGY | C1_PREFIX | True | True | True | 496 |
| NQA_D5_CALL_NM_SYNERGY | C2_MIXED | True | True | True | 496 |
| NQA_D5_CALL_NM_SYNERGY | C3_CONTROL | True | True | True | 496 |
| NQA_D5_CALL_NM_SYNERGY | C4_ANSWER_PUBLIC | True | True | True | 496 |
