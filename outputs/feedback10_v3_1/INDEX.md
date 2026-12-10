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
