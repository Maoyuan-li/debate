# DEAL_01 Cepheid Qwen runner

This runner uses the shared model-neutral hash for commit 18713e1 and the frozen data package. The earlier Cepheid runner produced a model-specific hash, so its completed output is kept outside the current sample. Run the current runner in a fresh versioned output directory.

Technical fault injection was run on this runner's Ledger: disconnect after durable acceptance, idempotent replay, payload collision rejection, exact chunk assembly, and commit_stage all passed. No model request was made by the acceptance run.

After H100 access is restored, verify the exact model tag and digest with --preflight. The Qwen3.8:27b values in the runner are the last verified deployment values, not a claim about the current server. A mismatch must stop the run.

    python run_feedback_v31_cepheid_current.py --package-root /home/maoyuanli/feedback10_v3_1_run_20261210/DEAL_01/generation_only --output-root /home/maoyuanli/results/feedback10_v3_1/qwen/SEC-0001193125-16-701334/p_51ff8a80dc9174942497859d159602795a029cf6f658ade26f4d67fbc0c4c693 --api-base http://127.0.0.1:11434 --preflight

Remove --preflight only after it passes. This is a fresh run path; do not resume or overwrite the old local snapshot.
