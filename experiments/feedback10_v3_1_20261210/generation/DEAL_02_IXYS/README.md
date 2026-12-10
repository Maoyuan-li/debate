# DEAL_02 IXYS generation-only package

- Protocol commit: `18713e1c1476663bf459d1b725a315bf3f7344d8`
- Case ID: `SEC-0001193125-17-269262`
- Data package ID: `sha256:1b5bb86f810675e3f6ce46105182eacf378b2da21dfb919f08503cf5f24998c2`
- Protocol hash: `sha256:6c2250c09bd5b23e47974939dca9f6889f410d673dd855f9eaeefacbb2427668`
- Package state: frozen before generation; visible-file hashes were checked against the manifest.
- Contents: 45 model-visible documents, 8 dated checkpoints, 34 delayed historical-work feedback records.
- Archive: 2,245,858 bytes; SHA-256 `15e4a8ee30b450b65069c78da8685a97f2924881e70a41e12b29be159eeae7f8`.
- Parts: 5 consecutive raw binary pieces, each no larger than 524,288 bytes.

Reassemble numeric order, verify the archive hash, then extract `generation_only/`:

```python
from pathlib import Path
import hashlib
parts = Path("experiments/feedback10_v3_1_20261210/generation/DEAL_02_IXYS")
out = Path("ixys_deal02_generation_only_v31.tar.gz")
files = sorted(parts.glob("part-*.bin"), key=lambda p: int(p.stem.split("-")[1]))
assert len(files) == 5, len(files)
with out.open("wb") as w:
    for p in files:
        w.write(p.read_bytes())
assert out.stat().st_size == 2_245_858
assert hashlib.sha256(out.read_bytes()).hexdigest() == "15e4a8ee30b450b65069c78da8685a97f2924881e70a41e12b29be159eeae7f8"
```

The archive is generation-only. It contains no scoring reference, hidden answer labels, or later proxy text.