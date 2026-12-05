"""Offline freeze of the loose-framing inputs C6/C7 (GPT 7e012af review item 2: 'C6/C7 冻结完整输入与hash').
No model call. Reconstructs the EXACT SYS_LOOSE/PROP_LOOSE/user_loose strings defined in loose_probe.py
from the shared build_inputs constants, and records sha256 with the SAME scheme as frozen_inputs.jsonl
(sha256(SYS + '\\n####\\n' + user)). This is a faithful reconstruction from identical code constants, not a
capture of the original sent bytes (the original loose run did not freeze inputs — that gap is what this closes)."""
import json, hashlib, os
import build_inputs as B

SYS_LOOSE = ("You are assessing one proposition about a company using ONLY the provided excerpt(s) from its SEC "
             "filing, as of the stated date. Return ONLY the requested JSON.")
PROP_LOOSE = "The U.S. government is the source of approximately 90% of Boeing's revenue."

def user_loose(parts):
    return "\n".join([
        "COMPANY: The Boeing Company. DECISION DATE: 2023-07-31.",
        f"PROPOSITION: {PROP_LOOSE}", "",
        "EVIDENCE:", B._excerpt_block(parts), "",
        'Return JSON: {"status":"<supported|insufficient|contradicted>",'
        '"sufficiency_confidence":"<low|medium|high>","reason":"<=1 sentence"}',
    ])

CONDS = {"C6_loose_trunc": [B.BDS_TRUNC], "C7_loose_scoped": [B.BDS_SCOPED]}
HERE = os.path.dirname(os.path.abspath(__file__))
rows = []
for cid, parts in CONDS.items():
    up = user_loose(parts)
    h = hashlib.sha256((SYS_LOOSE + "\n####\n" + up).encode()).hexdigest()
    rows.append({"condition_id": cid, "framing": "loose", "source_accession": B.ACC,
                 "n_excerpts": len(parts), "system": SYS_LOOSE, "user": up, "input_sha256": h,
                 "note": "offline reconstruction from loose_probe.py constants; hash scheme = sha256(SYS+\\n####\\n+user)"})
with open(os.path.join(HERE, "loose_frozen_inputs.jsonl"), "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
for r in rows:
    print(f"{r['condition_id']:<16} sha={r['input_sha256'][:16]} user_chars={len(r['user'])}")
print("WROTE loose_frozen_inputs.jsonl")
