# IXYS (DEAL_02) - Claude generation handoff

Follow protocol commit [`18713e1`](https://github.com/Maoyuan-li/debate/commit/18713e1c1476663bf459d1b725a315bf3f7344d8). This case is now frozen and ready for the GPT-6.1-Sol **FEEDBACK-only** trajectory.

## Frozen identity

- Case: `SEC-0001193125-17-269262` / neutral ID `DEAL_02`
- Data package: `sha256:1b5bb86f810675e3f6ce46105182eacf378b2da21dfb919f08503cf5f24998c2`
- Shared protocol hash: `sha256:6c2250c09bd5b23e47974939dca9f6889f410d673dd855f9eaeefacbb2427668`
- Generation-view bundle ID: `sha256:606a86d7374f4216a60060f60facd4579a1091bc90ab4ae859b682d3e27adb76`
- 45 public documents; 8 event-dated checkpoints; 34 verbatim internal-history excerpts used only as simulated feedback replay.

## Required run

1. Download and unpack `ixys_deal02_generation_only_v31.tar.xz` from this directory. It contains the timed generation materials and no scoring-only files.
2. Before starting GPT, run `materialize_deferred_news.py` from the package root. It retrieves `NEWS01` and `NEWS03` from the URLs in `source_inventory.json`, requires both frozen text SHA-256 values to match, and verifies that the rebuilt `generation/corpus.json` hash equals the original frozen corpus hash. If either check fails, stop and report the exact failure; do not substitute another article body.
3. Run exactly `gpt-6.1-sol` for the 8 checkpoints below, FEEDBACK arm only. Verify the returned API model ID. Do not substitute another model, set a maximum output-token limit, force an item count, or expose scoring-only files.
4. Use the same user prompt, current-plan carry-forward, dated documents, internal-history delivery dates, and segmented durable submission protocol as the Qwen run. Keep all original prior prompts, replies, tool calls/results, and complete current plans losslessly retrievable. Do not send future documents or future feedback early.
5. Preserve raw request/response and tool records, model ID, package ID, protocol hash, runtime config hash, per-stage receipt, and technical recovery audit. Return the complete `results/feedback10_v3_1/gpt61sol/SEC-0001193125-17-269262/` directory plus a per-stage status line. Do not score this model's own results.

## Stage schedule

| Stage | As of | New event |
|---|---|---|
| R01 | 2017-06-15 | Task start |
| R02 | 2017-08-04 | IXYS and Littelfuse quarterly filings |
| R03 | 2017-08-28 | Signed merger agreement announced |
| R04 | 2017-11-14 | FTC notice publicly available (the notice records an October 2 event) |
| R05 | 2017-12-13 | Proxy and German-clearance disclosure publicly available |
| R06 | 2018-01-04 | Election deadline and expected close disclosed |
| R07 | 2018-01-12 | Stockholder vote reported |
| R08 | 2018-01-17 | Acquisition completion announced |

The full German-clearance disclosure first appears at R05, not on its October 6 event date. The FTC notice is usable only from its November 14 publication date. `NEWS01` is first available at its August 29 publication date, after the August 28 signing checkpoint.

## Current Qwen status (not a completed-case claim)

The matching H100 Qwen run has completed R01 and R02 and is currently processing R03. Model: `qwen3.8:27b`, digest `aaee06c39dcf2437cde036998d960e1fc1494b8191be7cc9657d01e509097813`, Q4_K_M, context 262,144, `temperature=0`, `num_predict=-1` (no output cap). The H100 card was confirmed as NVIDIA H100 PCIe; `nvidia-smi` itself reported a driver/library mismatch, so the card model was verified from `/proc/driver/nvidia/gpus/*/information` and the loaded model/context from Ollama.

The archive's materialized corpus hash and data package ID bind the original full corpus. Deferred articles are retrieved only from their public URLs and must reproduce their frozen text hashes before GPT can see them. Scoring units and real-work references remain withheld until both generation trajectories are complete.
