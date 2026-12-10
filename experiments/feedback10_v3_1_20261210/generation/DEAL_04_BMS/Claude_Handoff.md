# Claude run handoff — DEAL_04 Bristol-Myers Squibb / Celgene

Run only the FEEDBACK arm and use the exact GPT-6.1-Sol service specified by commit 18713e1c1476663bf459d1b725a315bf3f7344d8. Do not substitute another model.

## Frozen input

GitHub directory: experiments/feedback10_v3_1_20261210/generation/DEAL_04_BMS/  
Archive: bms_deal04_generation_only_v31.tar.gz  
Case: SEC-0001144204-19-000539 (neutral ID DEAL_04)  
Data package ID: sha256:b1b8774c3da1159ccab9b55634720a3ce5b2bf2a65855d76feb5260ed1c9a462  
Protocol hash: sha256:d1728ec39b9c0be21b28a6550607d86b9f7b78cbfe0debca63695b218b6f6b99  
Package: 86 source documents, 11 frozen checkpoints, 27 historical-work feedback records.

The archive is divided into 9 files named part-0001.bin through part-0009.bin, each no larger than 524,288 bytes. Reassemble in numeric order and verify the archive before extracting:

~~~python
from pathlib import Path
import hashlib
parts = Path("experiments/feedback10_v3_1_20261210/generation/DEAL_04_BMS/").glob("part-*.bin")
files = sorted(parts, key=lambda p: int(p.stem.split("-")[1]))
assert len(files) == 9, len(files)
out = Path("bms_deal04_generation_only_v31.tar.gz")
with out.open("wb") as w:
    for part in files:
        w.write(part.read_bytes())
assert out.stat().st_size == 4538304
assert hashlib.sha256(out.read_bytes()).hexdigest() == "ef222edf545cdf9802300bb5e5b1fec5807256b7a66d3f3c0aded554d11feaf9"
~~~

## Run

Start R01 immediately after preflight. For each checkpoint, provide all cumulative public material available by that date, the model's own complete prior trajectory, and only feedback records released by that checkpoint. Preserve the exact unabridged history. No output token cap or work-item cap. If a response is truncated, incomplete, or has an abnormal termination, retain the raw request/response and resume from the exact checkpoint under the protocol; do not silently shorten the prompt or replace content.

Before R01, record the actual API model ID/version and returned model identity, request parameters, verified archive/package/protocol hashes, runtime context, segmented-submission fault-injection acceptance, preflight result, and start time. If the required model or API is unavailable, report the exact block and do not substitute another model.

Save complete inputs, requests, raw responses, tool calls/results, stage receipts, assembled plans, runtime details, hashes, and recovery logs under:
results/feedback10_v3_1/gpt61sol/SEC-0001144204-19-000539/

Do not read or copy other-model trajectories. Do not expose scoring references, labels, or held-out data to the generation run. Generation only; do not score this trajectory.
