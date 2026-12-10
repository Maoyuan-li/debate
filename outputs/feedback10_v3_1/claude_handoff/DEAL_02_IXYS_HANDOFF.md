# IXYS (DEAL_02) — Claude generation handoff

Follow protocol commit [18713e1](https://github.com/Maoyuan-li/debate/commit/18713e1c1476663bf459d1b725a315bf3f7344d8). This case is frozen and ready for the GPT-6.1-Sol FEEDBACK-only trajectory.

## Frozen identity

- Case: SEC-0001193125-17-269262 / DEAL_02
- Data package: sha256:1b5bb86f810675e3f6ce46105182eacf378b2da21dfb919f08503cf5f24998c2
- Shared protocol hash: sha256:6c2250c09bd5b23e47974939dca9f6889f410d673dd855f9eaeefacbb2427668
- Generation-view bundle ID: sha256:606a86d7374f4216a60060f60facd4579a1091bc90ab4ae859b682d3e27adb76
- 45 public documents; 8 event-dated checkpoints; 34 internal-history replay records.

## Qwen counterpart

Qwen has completed R01–R08 on the H100 with qwen3.8:27b, digest aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813, Q4_K_M, context 262,144, temperature 0, num_predict=-1. All 96 request/response pairs ended normally; technical audit passed. See [public Qwen audit bundle](../results/qwen/SEC-0001193125-17-269262/ixys_qwen_public_audit_v31.tar.xz) and [audit JSON](../audit/technical_audit_DEAL_02_QWEN.json). The public bundle has full stage inputs and final plans; returned source text in tool logs is redacted. The full raw archive is locally retained with SHA-256 sha256:80f369c4f4a9bfb91814f5e2914194cb48c0ee3a20ebff9f282c252fb099be1d.

## Required GPT-6.1-Sol run

1. Download and unpack [the generation-only archive](../generation/ixys_deal02_generation_only_v31.tar.xz). It excludes all scoring-only files.
2. Run materialize_deferred_news.py from the package root. It retrieves NEWS01 and NEWS03 from the frozen public URLs, requires their source-text SHA-256 values to match, and verifies the rebuilt corpus hash equals the frozen full corpus. Stop and report any mismatch; do not substitute article text.
3. Run exactly gpt-6.1-sol for all 8 checkpoints, FEEDBACK arm only. Verify the returned API model ID; do not substitute another model, set an output-token cap, constrain the number of items, or expose scoring-only files.
4. Use the same ordinary-language prompt, full current-plan carry-forward, dated documents, feedback delivery dates, and segmented durable submission protocol as Qwen. Each model has its own independent history. Preserve full prompts, responses, tool calls/results, model ID, package/protocol/runtime hashes, per-stage receipt, and technical recovery audit.
5. If the exact GPT-6.1-Sol API is unavailable, report the exact blocker and do not substitute a different model.
6. Save the complete result directory under results/feedback10_v3_1/gpt61sol/SEC-0001193125-17-269262/. Return one per-stage status line. Do not score the GPT model's own output and do not copy scoring answers into the generation directory.

## Stage schedule

| Stage | As of | New event |
|---|---|---|
| R01 | 2017-06-15 | Task start |
| R02 | 2017-08-04 | IXYS and Littelfuse quarterlies |
| R03 | 2017-08-28 | Signed merger agreement announced |
| R04 | 2017-11-14 | FTC notice publicly available; it records an October 2 event |
| R05 | 2017-12-13 | Proxy and German-clearance disclosure publicly available |
| R06 | 2018-01-04 | Election deadline and expected close disclosed |
| R07 | 2018-01-12 | Stockholder vote reported |
| R08 | 2018-01-17 | Acquisition completion announced |

The German-clearance disclosure first appears at R05, not on its October 6 event date. The FTC notice is usable only from its November 14 publication date. NEWS01 first becomes available on August 29, after the August 28 signing checkpoint.
