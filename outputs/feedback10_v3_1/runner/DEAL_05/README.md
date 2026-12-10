# DEAL_05 TAT Qwen runner

The runner is a copy of the v3.1 Qwen runner with only the case ID and neutral deal ID changed for this frozen TAT package. It preserves prior stages per model, exposes cumulative dated source search, has no output-token cap (num_predict=-1), and uses lossless segmented submissions with idempotent stage commits.

Files:
- run_feedback_v31_tat.py
- runner_v31_tat_lib.py
- fault_injection_acceptance_tat.py
- fault_injection_receipt_tat.json

The TAT fault-injection acceptance was run on this runner library on 2026-12-10. It simulated a disconnect after durable acceptance; replay was idempotent, a payload collision was rejected, text chunks reassembled exactly, and stage commit passed. No model call was made by this check.

After H100 SSH authentication is restored, copy and extract the generation-only archive, run the runner's --preflight first, verify the exact model tag and digest, then run all frozen stages with the same package and protocol hashes. A failed model digest check must stop the run; do not substitute another model.

Example command on H100, after actual endpoint and exact model have been verified:

    python run_feedback_v31_tat.py --package-root /home/maoyuanli/feedback10_v3_1_run_20261210/generation_only --output-root /home/maoyuanli/results/feedback10_v3_1/qwen/SEC-0001564590-20-038406 --api-base http://127.0.0.1:11434 --preflight

Remove --preflight only after its report passes. No scoring-only files may be mounted.
