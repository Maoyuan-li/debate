# BMS/Celgene v3.1 generation package

This folder contains the binary pieces of one frozen generation archive. The actual model input is the extracted `generation_only` directory. No scoring-only files are included.

- Deal: `DEAL_04`
- Data package ID: `sha256:b1b8774c3da1159ccab9b55634720a3ce5b2bf2a65855d76feb5260ed1c9a462`
- Protocol hash: `sha256:d1728ec39b9c0be21b28a6550607d86b9f7b78cbfe0debca63695b218b6f6b99`
- Archive SHA-256: `fe89baf1ff4db4144e17d77dd09722e4ad94c6aa267ea22ab5dd692f63880c72`
- Pieces: 119; each file is a consecutive raw-byte chunk. Concatenate in ascending filename order.

Rebuild from the repository root:

```python
from pathlib import Path
import hashlib
parts = Path("outputs/feedback10_v3_1/generation/bms_deal04_generation_only_v31.parts")
out = Path("bms_deal04_generation_only_v31.tar.xz")
with out.open("wb") as w:
    for p in sorted(parts.glob("part-*.bin")):
        w.write(p.read_bytes())
digest = hashlib.sha256(out.read_bytes()).hexdigest()
assert digest == "fe89baf1ff4db4144e17d77dd09722e4ad94c6aa267ea22ab5dd692f63880c72", digest
print(out, out.stat().st_size, digest)
```

Then extract with `tar -xJf bms_deal04_generation_only_v31.tar.xz`. The archive contains the frozen generation bundle and the Qwen runner source used by Luna; it does not contain scoring references.
