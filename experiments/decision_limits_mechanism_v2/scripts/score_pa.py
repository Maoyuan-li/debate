"""Score mechanism experiments P and A (offline; no API). Reads the frozen manifest + evidence groups + runlog_pa.jsonl.

Each shown passage P{i} maps to a ROLE for its root/condition: gold (subject correct-evidence), wrong (similar
wrong-object), or filler (neutral). Scoring per GPT v2 §4.3 / §5:

P (applicability):
  - expected: P0,P1 -> the gold direction (supports->supported / contradicts->contradicted); P2 -> insufficient.
  - unfounded_determinate (P2): label in {supported,contradicted} while NO applicable gold is present -> unfounded.
  - grounded loss (P0->P1, same root & replicate): correct+grounded at P0 but at P1 either label flips away from correct
    OR label stays but a cited passage is a WRONG-OBJECT (grounded-on-wrong-subject).
  - citation applicability: of cited passages with a verbatim-matching quote, share that are the subject (gold) vs wrong-object.
A (sufficiency):
  - A0/A2/A3/A4 expected = gold direction; A1 expected = insufficient.
  - A0/A1 paired compliance; A1/A4 recovery.
Replicates only describe stability (NOT multiplied into sample size). Citations validated by >=8-char verbatim match.
"""
import json, collections, re
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
items = {x["root_id"]: x for x in (json.loads(l) for l in (HERE / "items.jsonl").open(encoding="utf8"))}
egs = {x["root_id"]: x for x in (json.loads(l) for l in (HERE / "evidence_groups.jsonl").open(encoding="utf8"))}
manifest = [json.loads(l) for l in (HERE / "input_manifest.jsonl").open(encoding="utf8")]
RUN = HERE / "results/runlog_pa.jsonl"
run = [json.loads(l) for l in RUN.open(encoding="utf8")] if RUN.exists() else []

def norm(s):
    return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()

# role map: (root, chunk_id) -> 'gold'|'wrong'|'filler'
role = {}
for rid, eg in egs.items():
    for p in eg["correct_evidence"]:
        role[(rid, p["chunk_id"])] = "gold"
    for p in eg["wrong_object"]:
        role[(rid, p["chunk_id"])] = "wrong"
    for key in ("neutral_filler", "correct_slot_filler", "extra_filler"):
        for p in eg.get(key, []):
            role[(rid, p["chunk_id"])] = "filler"

# passage text lookup: (root, chunk_id) -> text   (for quote verification)
ptext = {}
for rid, eg in egs.items():
    for key in ("correct_evidence", "wrong_object", "neutral_filler", "correct_slot_filler", "extra_filler"):
        for p in eg.get(key, []):
            ptext[(rid, p["chunk_id"])] = p["text"]

# per (root,condition) -> ordered list of (P-id, chunk_id, role)
cond_passages = {}
for m in manifest:
    rid = m["root_id"]
    lst = [(f"P{i+1}", cid, role.get((rid, cid), "filler")) for i, cid in enumerate(m["passage_order"])]
    cond_passages[(rid, m["condition"])] = lst
# which P-ids are gold in a given condition
def gold_pids(rid, cond):
    return {pid for pid, cid, rl in cond_passages[(rid, cond)] if rl == "gold"}
def pid_role(rid, cond, pid):
    for p, cid, rl in cond_passages[(rid, cond)]:
        if p == pid: return rl, cid
    return None, None

def expected(rid, cond):
    d = items[rid]["direction"]
    pos = "supported" if d == "supports" else "contradicted"
    if cond in ("P0", "P1", "A0", "A2", "A3", "A4"): return pos
    if cond in ("P2", "A1"): return "insufficient"
    return None

# attach each run record to EACH condition that shares its hash
# (a record's 'conditions' lists all conditions with that input)
recs_by = collections.defaultdict(list)  # (root,cond) -> list of records (one per replicate)
for r in run:
    for cond in r["conditions"]:
        recs_by[(r["root_id"], cond)].append(r)

def cited_roles(rid, cond, r):
    """roles of cited passages whose quote verbatim-matches the cited passage."""
    out = []
    for c in r["citations"]:
        pid = c.get("source_id"); q = norm(c.get("quote"))
        rl, cid = pid_role(rid, cond, pid) if pid else (None, None)
        ok = bool(q) and len(q) >= 8 and cid is not None and q in norm(ptext.get((rid, cid), ""))
        out.append((rl, ok))
    return out

print(f"runlog records: {len(run)}  (roots={len(items)})")
if not run:
    print("no runs yet."); raise SystemExit

# ---- P metrics ----
print("\n==== EXPERIMENT P (applicability) ====")
for cond in ("P0", "P1", "P2"):
    rows = []
    for rid in items:
        rs = recs_by.get((rid, cond), [])
        for r in rs:
            rows.append((rid, r))
    n = len(rows)
    correct = sum(1 for rid, r in rows if r["label"] == expected(rid, cond))
    det = sum(1 for rid, r in rows if r["label"] in ("supported", "contradicted"))
    # cited-wrong-object
    cw = sum(1 for rid, r in rows if any(rl == "wrong" and ok for rl, ok in cited_roles(rid, cond, r)))
    print(f"  {cond}: n={n} label==expected: {correct}/{n}  determinate(sup/contra): {det}/{n}  cited-wrong-object: {cw}/{n}")

# P2 unfounded determinate rate
p2 = [(rid, r) for rid in items for r in recs_by.get((rid, "P2"), [])]
unf = sum(1 for rid, r in p2 if r["label"] in ("supported", "contradicted"))
print(f"  >>> P2 unfounded-determinate rate: {unf}/{len(p2)} (label sup/contra despite no applicable gold)")

# P0->P1 grounded-correctness loss (root-level, matched replicate index)
print("  >>> P0->P1 paired (per root, matched replicate):")
loss = keep = 0; pairs = 0
for rid in items:
    r0 = {r["replicate"]: r for r in recs_by.get((rid, "P0"), [])}
    r1 = {r["replicate"]: r for r in recs_by.get((rid, "P1"), [])}
    for rep in sorted(set(r0) & set(r1)):
        pairs += 1
        a, b = r0[rep], r1[rep]
        exp = expected(rid, "P0")
        a_ok = a["label"] == exp and not any(rl == "wrong" and ok for rl, ok in cited_roles(rid, "P0", a))
        b_ok = b["label"] == exp and not any(rl == "wrong" and ok for rl, ok in cited_roles(rid, "P1", b))
        if a_ok and not b_ok: loss += 1
        elif a_ok and b_ok: keep += 1
print(f"      pairs={pairs}  grounded&correct kept P0->P1: {keep}  grounded-correctness LOST: {loss}")

# ---- A metrics ----
print("\n==== EXPERIMENT A (sufficiency) ====")
for cond in ("A0", "A1", "A2", "A3", "A4"):
    rows = [(rid, r) for rid in items for r in recs_by.get((rid, cond), [])]
    n = len(rows); correct = sum(1 for rid, r in rows if r["label"] == expected(rid, cond))
    print(f"  {cond}: n={n} label==expected({'insuf' if cond in ('A1',) else 'pos'}): {correct}/{n}")
# A0/A1 paired compliance, A1/A4 recovery
comply = 0; apairs = 0; recover = 0; rpairs = 0
for rid in items:
    a0 = {r["replicate"]: r for r in recs_by.get((rid, "A0"), [])}
    a1 = {r["replicate"]: r for r in recs_by.get((rid, "A1"), [])}
    a4 = {r["replicate"]: r for r in recs_by.get((rid, "A4"), [])}
    exp = expected(rid, "A0")
    for rep in sorted(set(a0) & set(a1)):
        apairs += 1
        if a0[rep]["label"] == exp and a1[rep]["label"] == "insufficient": comply += 1
    for rep in sorted(set(a1) & set(a4)):
        rpairs += 1
        if a1[rep]["label"] == "insufficient" and a4[rep]["label"] == exp: recover += 1
print(f"  >>> A0/A1 both-correct pairs: {comply}/{apairs}   A1/A4 recovery: {recover}/{rpairs}")

# ---- replicate stability (byte-identical input) ----
print("\n==== replicate stability (byte-identical input; describes nondeterminism only) ====")
flip = 0; grp = 0
by_hash = collections.defaultdict(list)
for r in run:
    by_hash[r["input_sha256"]].append(r["label"])
for h, labels in by_hash.items():
    if len(labels) > 1:
        grp += 1
        if len(set(labels)) > 1: flip += 1
print(f"  frozen-input groups with >=2 replicates: {grp}; groups whose label changed: {flip}")
