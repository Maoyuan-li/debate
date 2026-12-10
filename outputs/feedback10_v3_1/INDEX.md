# feedback10 v3.1 — case progress

Only frozen cases and actual model trajectories are counted. The ten-deal task list is not ten completed experiments.

## DEAL_02: IXYS / Littelfuse

- Frozen package: sha256:1b5bb86f810675e3f6ce46105182eacf378b2da21dfb919f08503cf5f24998c2
- Shared protocol hash: sha256:6c2250c09bd5b23e47974939dca9f6889f410d673dd855f9eaeefacbb2427668
- Generation bundle: sha256:606a86d7374f4216a60060f60facd4579a1091bc90ab4ae859b682d3e27adb76
- Sources: 45 public documents; 8 dated stages; 34 historical-work replay records.
- Qwen on H100: R01–R08 complete. 96/96 request-response pairs ended normally; maximum reported context was 124,738 / 262,144; no output cap. Technical audit PASS. This is a technical audit, not a content score.
- GPT-6.1-Sol: Claude handoff updated; generation has not been reported as started.
- Scoring: not started; scoring-only references remain withheld until generation is complete.

Public artifacts: [generation-only archive](generation/ixys_deal02_generation_only_v31.tar.xz), [Qwen public audit bundle](results/qwen/SEC-0001193125-17-269262/ixys_qwen_public_audit_v31.tar.xz), [technical audit JSON](audit/technical_audit_DEAL_02_QWEN.json), [status](status/DEAL_02_IXYS.json), [Claude handoff](claude_handoff/DEAL_02_IXYS_HANDOFF.md).

The public Qwen bundle includes exact dated inputs, final plans, receipts, per-call statistics, hashes, and redacted tool events. Full raw archive SHA-256: sha256:80f369c4f4a9bfb91814f5e2914194cb48c0ee3a20ebff9f282c252fb099be1d. Full raw tool responses contain third-party news text and are not republished in this public repository.

## DEAL_04: Bristol-Myers Squibb / Celgene

- Frozen package: `sha256:b1b8774c3da1159ccab9b55634720a3ce5b2bf2a65855d76feb5260ed1c9a462`.
- Shared protocol hash: `sha256:d1728ec39b9c0be21b28a6550607d86b9f7b78cbfe0debca63695b218b6f6b99`.
- Generation archive: [119-part xz package](generation/bms_deal04_generation_only_v31.parts/README.md); reconstruct and verify the archive SHA-256 from that README before use.
- Qwen on H100: last monitor snapshot at 2026-12-10 02:55 UTC showed R07 underway and R01–R06 committed. SSH authentication then failed; current remote state and final bundle cannot be verified.
- GPT-6.1-Sol: handoff published; generation not yet started.
- Scoring: not started; scoring-only references remain withheld.
- Source limitation: three third-party news items are source-linked factual summaries, not full article text; two original pages blocked automated retrieval. BMS Q2 2018 10-Q is documented as not collected.

## DEAL_05: TransAtlantic Petroleum / TAT Holdco

- Frozen generation package: sha256:31fcdae6d59acdd90be2e84b6581a713053444fa4caf977f69704a88d993b8e7.
- Shared protocol hash: sha256:8ea3dd58330eba2e28a96f2a79dfd09908e078889c69041bff3164f13730d8fa.
- Generation archive: [72-part xz package](generation/tat_deal05_generation_only_v31.parts/README.md); archive SHA-256 4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d.
- Contents: 83 SEC filings, 3 source-linked news summaries, 15 dated checkpoints, and 20 delayed historical-work feedback records.
- Qwen on H100: not started for this deal; SSH authentication must be restored before preflight. No Qwen outputs are claimed.
- GPT-6.1-Sol: Claude handoff published; generation has not been reported as started.
- Scoring: not started; scoring-only references remain withheld.
- Source limits: news items are paraphrase summaries rather than full articles; the later merger proxy is held out; the targeted news search is not exhaustive.

Artifacts: [status](status/DEAL_05_TAT.json), [Claude handoff](claude_handoff/DEAL_05_TAT_Holdco_GPT6_1_Sol.md), [pre-generation audit](audit/DEAL_05_TAT_pre_generation_validation.json), [runner and fault-injection receipt](runner/DEAL_05/).

## DEAL_01: Cepheid / Danaher

- Frozen data package: sha256:5b3b5620d6f30eb98148c3716c532bfc4639258bd34f43b4c5b89cc6379de62d.
- Shared model-neutral protocol hash: sha256:51ff8a80dc9174942497859d159602795a029cf6f658ade26f4d67fbc0c4c693.
- Generation archive: [2-part xz package](generation/cepheid_deal01_generation_only_v31.parts/README.md); SHA-256 e6f3fc5b1b8bb78b31b0cc0c44c1bbd2ec3191c4d33f1a77ca30ff7ee0471f95.
- Sources and replay: 71 public documents, 26 source-dated checkpoints, 67 historical-work feedback records; ten candidate records were excluded by the frozen source audit.
- Qwen under the current hash: not started; H100 SSH authentication is required for preflight. A prior 26-stage Qwen run is preserved but excluded because it used a model-specific protocol hash, not the shared hash above.
- GPT-6.1-Sol: Claude handoff published; generation not reported as started.
- Scoring: not started; scoring-only references remain withheld.
- Limits: the targeted third-party news search is not exhaustive, some news is paraphrased, and independent domain-expert review remains pending.

Artifacts: [status](status/DEAL_01_CEPHEID.json), [Claude handoff](claude_handoff/DEAL_01_CEPHEID_GPT6_1_Sol.md), [pre-generation validation](audit/DEAL_01_CEPHEID_pre_generation_validation.json), [runner and recovery acceptance](runner/DEAL_01/).
