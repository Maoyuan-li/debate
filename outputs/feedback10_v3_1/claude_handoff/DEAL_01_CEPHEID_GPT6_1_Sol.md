# Claude execution order — DEAL_01 Cepheid / Danaher

Run GPT-6.1-Sol in the FEEDBACK arm only, under commit 18713e1c1476663bf459d1b725a315bf3f7344d8.

## Frozen generation input

- Case ID: SEC-0001193125-16-701334; neutral ID DEAL_01.
- Data package ID: sha256:5b3b5620d6f30eb98148c3716c532bfc4639258bd34f43b4c5b89cc6379de62d.
- Shared, model-neutral protocol hash: sha256:51ff8a80dc9174942497859d159602795a029cf6f658ade26f4d67fbc0c4c693.
- Generation-only archive: outputs/feedback10_v3_1/generation/cepheid_deal01_generation_only_v31.parts/README.md. Reassemble the two binary pieces and verify SHA-256 e6f3fc5b1b8bb78b31b0cc0c44c1bbd2ec3191c4d33f1a77ca30ff7ee0471f95 before extracting.
- The model-visible bundle contains 71 dated public documents, 26 source-dated checkpoints, 67 source-linked historical-work feedback records, the role card, common instructions, source inventory, and source-coverage log. Ten candidate work records were excluded by the frozen source audit.
- Scoring references, trigger registry, response units, raw source folder, and the held-out 2016 merger proxy are not in the archive. Do not search for or use them.

## Important pairing correction

A prior local Qwen trajectory completed 26 stages for the same data package. It is retained for audit but is not part of this v3.1 paired sample: its runner generated protocol hash sha256:5aad5585528ee6eccbcc072fac9ffb5a50fb6bf19fc9ed2d8260ec59691ac5cf by including model/artifact settings. Commit 18713e1 requires the two models to share the model-neutral hash listed above. Qwen must be rerun under the shared hash when H100 access is restored. Do not read, copy, or use the prior Qwen answers.

## Run requirements

1. Verify the archive SHA and both package hashes before extraction. Stop on any mismatch; do not rebuild or relabel a different package.
2. Use the exact GPT-6.1-Sol API model. Record the API-reported model/version, returned model name, parameters, context/reasoning configuration, and any provider-side output limit. Do not substitute.
3. Use all 26 frozen checkpoints from 2016-01-20 through 2016-11-04 in order. Do not alter dates, stages, role, corpus, or feedback timing.
4. At every stage, search the cumulative dated corpus, read relevant original text, and update the previous complete plan. Keep this model's full prior replies, retrieved source records, tool outputs, and submissions in its own persistent history. Never read Qwen history.
5. Do not impose an output-token or work-item limit. Use lossless segmented submissions, idempotency keys, explicit revisions, and a complete commit_stage. Preserve all requests, raw responses, tool events, receipts, plans, errors, and recovery logs. Do not count a stage until technically complete.
6. Do not score the output.

Before the first request, report the exact API model and returned name, the two verified hashes, runner fault-injection acceptance, and R01 preflight. Start R01 immediately after successful preflight.

Publish results beneath results/feedback10_v3_1/gpt61sol/SEC-0001193125-16-701334/p_51ff8a80dc9174942497859d159602795a029cf6f658ade26f4d67fbc0c4c693/. Report valid/incomplete stages, failed requests, calls per stage, truncation/recovery, model identity and hashes. H100 SSH is currently available, but no Qwen service is listening on 127.0.0.1:11434. Port 8000 serves a different JEV model and currently occupies the GPU; protocol 18713e1 prohibits changing the shared service or stopping another running model. Qwen is therefore pending service recovery. This GPT run can proceed independently.
