# DEAL_03 runtime v31.7

This package contains the two requested runtime fixes and the preserved v31.6 R01–R03 trajectory.

## Historical results

- The complete v31.6 R01, R02, and R03 stage folders are preserved in `baseline_R01_R03_v31_6_full_stage_records.zip`.
- The three historical `final.json` files and the R01–R03 execution summary are separately available in the matching GitHub results path.
- R02 requested S0073 blocks 4–6 but received blocks 4–146: 143 blocks returned, 140 beyond the request. The original R02 remains a historical trajectory with this material-presentation deviation; its output is not to be mixed with the v31.7 rerun.
- R02 had one rejected `keep` parameter call and R03 had three. Both stages still reached complete final outputs after Qwen corrected the calls. Keep those failures in the logs; a corrected and accepted parameter call is not a batch-stop condition.

## v31.7 changes

1. `keep` now resolves a uniquely matching `candidate_id` to its `work_id`, records that program-filled mapping, and rejects an ambiguous candidate or a conflicting supplied `work_id`.
2. `read_document` computes unseen ranges only inside the requested interval. Returned ranges and block IDs are checked against the request; an overrun is logged and pauses the stage.

The 11 offline acceptance checks passed with zero failures and zero model calls. The task, model role, source corpus, feedback, scoring, model, and no-progress thresholds are unchanged; there is no experimental token cap.

## Next execution

Carry forward the v31.6 R01 final exactly (SHA-256 `668b401ba21ac54666f230bb3b03c29b8943c17d64b9d25090ae85b974bfb5cc`), rerun R02 and R03 under v31.7, then continue R04–R11 if both reruns pass. Keep the v31.6 files unchanged.

