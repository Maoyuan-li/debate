# Cepheid / Danaher — generation-only package

- Case: DEAL_01; case ID SEC-0001193125-16-701334
- Protocol commit: 18713e1c1476663bf459d1b725a315bf3f7344d8
- Data package ID: sha256:5b3b5620d6f30eb98148c3716c532bfc4639258bd34f43b4c5b89cc6379de62d
- Model-neutral protocol hash: sha256:51ff8a80dc9174942497859d159602795a029cf6f658ade26f4d67fbc0c4c693
- Archive size: 560,608 bytes
- Archive SHA-256: e6f3fc5b1b8bb78b31b0cc0c44c1bbd2ec3191c4d33f1a77ca30ff7ee0471f95
- Pieces: 2 consecutive raw-byte chunks, each at most 524,288 bytes.
- Contents: 71 dated source documents, 26 checkpoints, 67 source-linked historical-work feedback records, role card and common prompt.
- Scoring-only labels, trigger registry, response units, raw folder, and the held-out later merger proxy are excluded.

Rebuild in this folder with Python:

    from pathlib import Path
    import hashlib
    out = Path("cepheid_deal01_generation_only_v31.tar.xz")
    with out.open("wb") as w:
        for p in sorted(Path(".").glob("part-*.bin")):
            w.write(p.read_bytes())
    sha = hashlib.sha256(out.read_bytes()).hexdigest()
    assert sha == "e6f3fc5b1b8bb78b31b0cc0c44c1bbd2ec3191c4d33f1a77ca30ff7ee0471f95", sha

Extract and mount only the generation_only folder. The earlier Qwen trajectory is retained as a legacy artifact but is not part of this paired sample because it used a different, model-specific protocol hash. See the Claude handoff and status file.
