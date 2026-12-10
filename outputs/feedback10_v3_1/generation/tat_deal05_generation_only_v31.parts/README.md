# TAT Holdco / TransAtlantic Petroleum — generation-only package

- Neutral case ID: DEAL_05
- Protocol: https://github.com/Maoyuan-li/debate/commit/18713e1c1476663bf459d1b725a315bf3f7344d8
- Data package ID: sha256:31fcdae6d59acdd90be2e84b6581a713053444fa4caf977f69704a88d993b8e7
- Protocol hash: sha256:8ea3dd58330eba2e28a96f2a79dfd09908e078889c69041bff3164f13730d8fa
- Archive: 37,237,404 bytes; SHA-256 4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d
- Pieces: 72 consecutive binary chunks, each at most 524,288 bytes.
- Contents: 83 SEC source documents, 3 third-party factual summaries, 15 dated checkpoints, 20 delayed historical-work feedback records, role card, instructions, and source inventory.
- This is the generation-only view. It contains no scoring files or held-out merger proxy.

Rebuild from this directory with Python:

    from pathlib import Path
    import hashlib
    parts = Path(".")
    out = Path("tat_deal05_generation_only_v31.tar.xz")
    with out.open("wb") as w:
        for p in sorted(parts.glob("part-*.bin")):
            w.write(p.read_bytes())
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    assert digest == "4d6c235ef3a9a34ec7a3a7249f560bdef501feb41d4326b04aed0e69275f532d", digest
    print(out.stat().st_size, digest)

Extract the archive and pass the generation_only directory to the runner. Do not mount any scoring-only directory. See the Claude handoff for run requirements and current status.
