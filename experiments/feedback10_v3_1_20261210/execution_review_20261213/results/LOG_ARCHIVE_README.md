# Resolute R01 v31.4 / v31.5 audit bundle

The raw trace is split into 25 binary pieces under `log_archive_parts/` because one GitHub file would exceed the transfer limit of this upload path. Reassemble the files in numeric order; do not sort lexicographically by any other field.

```python
from pathlib import Path
parts = Path("log_archive_parts")
with open("DEAL_03_R01_v31_4_full_plus_v31_5_overlay.zip", "wb") as out:
    for part in sorted(parts.glob("part-*.bin")):
        out.write(part.read_bytes())
```

Verify the reconstructed ZIP SHA-256 is:

`02de2dbbfadec6ed83485f1d4aa0301f37d4a2a0b7f4999d9092f9d382162539`

The ZIP contains the complete v31.4 R01 trace and a lossless file overlay for v31.5 R01. `RECONSTRUCTION_MANIFEST.json` inside the ZIP identifies the 130 byte-identical files inherited by v31.5 and the 25 changed or new overlay files. To reconstruct the v31.5 directory, copy the v31.4 directory and then overlay those 25 files at their listed relative paths. The two local original directories are preserved unchanged.

The separate `runtime_v31_5/` files contain the candidate runtime source, its lock record, exact data binding, preflight record, and 21-test offline receipt. The candidate is not frozen because the real R01 recovery hit the same submission structure error again.
