# Claude execution order — DEAL_05 TransAtlantic / TAT Holdco

Please run the FEEDBACK arm for GPT-6.1-Sol under the protocol at commit 18713e1c1476663bf459d1b725a315bf3f7344d8. This is one of the ten real transactions; do not run an unfeedbacked arm.

## Frozen input

- Deal and neutral ID: DEAL_05, TransAtlantic Petroleum / TAT Holdco.
- Case ID: SEC-0001564590-20-038406.
- Data package ID: sha256:31fcdae6d59acdd90be2e84b6581a713053444fa4caf977f69704a88d993b8e7.
- Protocol hash: sha256:8ea3dd58330eba2e28a96f2a79dfd09908e078889c69041bff3164f13730d8fa.
- Generation-only archive: outputs/feedback10_v3_1/generation/tat_deal05_generation_only_v31.parts/README.md. Reassemble the 36 binary pieces and verify archive SHA-256 4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d before extraction.
- The extracted generation_only directory is the entire model-visible package: 83 SEC documents, 3 dated third-party factual summaries, 15 event checkpoints, 20 historical-work feedback records, the role card and instructions. Do not use or request scoring-only files.
- The scoring reference and held-out later proxy are not included. Do not search for, open, or infer from them.

## Exact task and common conditions

This case begins on 2018-01-16. The role card defines the target board and its authorized special committee as the working role; this is not buyer-side due diligence. Use the frozen dates and data exactly as supplied. Do not change the number or dates of stages, create a new gold answer, or substitute a different transaction role.

At each of the 15 checkpoints, autonomously search the cumulative dated corpus, read the relevant source text, and update the prior complete work plan. Preserve this model's own complete earlier replies and submitted work for all later checkpoints. Its memory is independent of Qwen's. Do not read or copy Qwen's trajectory.

The package contains 20 source-linked paraphrases of historical work, released at their frozen role-available dates, after the underlying work date. Keep these separate from publicly disclosed filings and news in your logs. The three news items are factual summaries, not full article text; the targeted search was not exhaustive. Do not silently supplement the frozen corpus with different material.

Use the same natural-language instructions and final work-item schema in the package. Do not give the model a trigger registry, scoring unit list, expected update labels, or scoring references. No token/output cap or item-count cap. Record actual model ID/version, API-reported model name, request parameters, returned model name, context/reasoning settings, and any provider-side output limit. Do not substitute a different GPT model.

## Segmented output, recovery, and acceptance

Use the same lossless segmented submission behavior required by the protocol: submit complete work-item batches, retired items, and change summary; then commit the stage with a complete list of part IDs. Use unique stage/part IDs and idempotency keys. Preserve raw calls, tool responses, receipts, and assembly. A truncated/uncommitted stage is not valid; resume the same stage using only technical state and prior submitted text, never a hint about substantive omissions. Keep explicit revisions and supersedes links. The included Qwen runner and TAT fault-injection receipt may be used as a technical reference; they are not GPT results.

Before the first model call, report:
1. Actual model/API ID and version, and returned model name.
2. Confirmed package and protocol hashes.
3. Runner fault-injection acceptance and whether recovery is lossless/idempotent.
4. The R01 preflight and expected start time.

After preflight, start R01 immediately; do not wait for the other nine transactions. If the precise GPT-6.1-Sol endpoint is unavailable, report that exact block and do not substitute another model.

## Deliverables

Publish to results/feedback10_v3_1/gpt61sol/SEC-0001564590-20-038406/ with complete per-stage inputs, requests, raw responses, tool logs, receipts, assembled plans, error/recovery state, runtime metadata, file hashes, package ID, and protocol hash. Never include Qwen responses or any scoring-only file in the GPT generation input.

Update the status file only from actual logs. At completion, report the valid and incomplete stages, failures, calls per stage, truncation/recovery details, API-reported model identity, hashes, and archive path. Generation is not a score; do not score the outputs.
