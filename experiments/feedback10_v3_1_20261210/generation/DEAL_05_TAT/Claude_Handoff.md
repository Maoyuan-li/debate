# Claude run handoff — DEAL_05 TransAtlantic / TAT Holdco

Run the FEEDBACK arm with the exact GPT-6.1-Sol service specified in commit `18713e1c1476663bf459d1b725a315bf3f7344d8`. Do not run an unfeedbacked arm and do not substitute another model.

## Frozen generation package

GitHub directory: `experiments/feedback10_v3_1_20261210/generation/DEAL_05_TAT/`.
It contains 72 ordered binary pieces of one generation-only archive. Reassemble the pieces in numeric order, check the archive SHA-256 below, then extract `generation_only/` and pass that directory to the runner. The archive includes only model-visible material; do not use scoring-only data or the held-out later proxy.

- Case: `SEC-0001564590-20-038406` (neutral ID `DEAL_05`)
- Data package ID: `sha256:31fcdae6d59acdd90be2e84b6581a713053444fa4caf977f69704a88d993b8e7`
- Protocol hash: `sha256:8ea3dd58330eba2e28a96f2a79dfd09908e078889c69041bff3164f13730d8fa`
- Archive size: `37,237,404` bytes
- Archive SHA-256: `4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d`
- Package contents: 86 source documents (83 SEC, 3 dated third-party factual summaries), 15 frozen checkpoints, 20 delayed historical-work feedback records.

Reassembly:

```python
from pathlib import Path
import hashlib
parts = Path("experiments/feedback10_v3_1_20261210/generation/DEAL_05_TAT")
out = Path("tat_deal05_generation_only_v31.tar.xz")
files = sorted(parts.glob("part-*.bin"), key=lambda p: int(p.stem.split("-")[1]))
assert len(files) == 72, len(files)
with out.open("wb") as w:
    for p in files:
        w.write(p.read_bytes())
assert out.stat().st_size == 37_237_404
assert hashlib.sha256(out.read_bytes()).hexdigest() == "4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d"
```

## Start and run

This transaction starts on 2018-01-16 and has 15 frozen event checkpoints. Start R01 as soon as preflight succeeds; do not wait for the other nine deals. At each checkpoint, use cumulative public materials plus this model's own complete, losslessly preserved history, and release only the historical-work records that the frozen package makes available at that checkpoint. Do not expose triggers, gold labels, response units, or scoring references.

Before the first call, record the API model ID/version and returned model name, actual request parameters, confirmed package/protocol hashes, the same segmented-submission fault-injection acceptance, R01 preflight, and start time. No output-token or work-item count cap. If GPT-6.1-Sol is unavailable, report the exact block; do not use another GPT model.

Output: `results/feedback10_v3_1/gpt61sol/SEC-0001564590-20-038406/`. Save complete stage inputs, requests, raw responses, tool calls/results, receipts, assembled plans, runtime details, hashes, and any failure/recovery logs. Do not copy Qwen outputs into this run. Generation is not scoring; do not score the trajectory.

The current Qwen H100 service check found no listener at `127.0.0.1:11434`; the live vLLM API on port 8000 reports a different JEV model. This blocks Qwen generation only. Claude should proceed with GPT-6.1-Sol on this already-frozen package and report actual service identity.