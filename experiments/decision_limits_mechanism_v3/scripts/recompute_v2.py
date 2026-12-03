"""Offline re-score & denominator correction of the v2 P/A run (NO API).

Implements GPT v3 plan section 1 (the corrections Claude must make before experiment S):
  * D3-R20 is a MULTI-SUBJECT conjunction claim (Capital One auto + Discover cards/deposits).
    Its P1 "wrong-object" citations are the Discover parts the claim explicitly names, so they are
    NOT misattributions. R20 is stripped from the single-subject P-interference denominators and
    kept as a POSITIVE corroboration case. We do NOT delete it to inflate any accuracy number.
  * Evidence role is judged by (claim-requirement x passage content), not by whether the filing
    company equals a preset subject. We therefore recompute the single-subject interference metrics
    on the 6 single-subject roots only, and report R20 separately.
  * Contested labels (R35 byte-identical flips; any ambiguous C1) are marked disposition=unresolved;
    we never take the model's majority vote as ground truth.
  * Every denominator is recomputed and we separate INDEPENDENT calls (105) from condition-reuse
    scored rows (147). The 105 completed calls are NOT re-run.

Reads  : ../../decision_limits_mechanism_v2/{results/runlog_pa.jsonl, input_manifest.jsonl, evidence_groups.jsonl, items.jsonl}
Writes : ../results/rescored_v2.jsonl, ../results/root_disposition.jsonl  (and prints the audit numbers)
"""
import json, collections, re, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]                     # .../mechanism_v3
V2 = HERE.parents[0] / "decision_limits_mechanism_v2"
OUTR = HERE / "results"; OUTR.mkdir(parents=True, exist_ok=True)

items = {x["root_id"]: x for x in (json.loads(l) for l in (V2/"items.jsonl").open(encoding="utf8"))}
egs   = {x["root_id"]: x for x in (json.loads(l) for l in (V2/"evidence_groups.jsonl").open(encoding="utf8"))}
manifest = [json.loads(l) for l in (V2/"input_manifest.jsonl").open(encoding="utf8")]
run = [json.loads(l) for l in (V2/"results/runlog_pa.jsonl").open(encoding="utf8")]

SINGLE_SUBJECT = ["D2-R33","D2-R40","D3-R17","D3-R35","D3-R46","D5-R6"]   # R20 excluded (multi-subject conjunction)
MULTI_SUBJECT  = ["D3-R20"]

def norm(s): return re.sub(r"\s+"," ",(s or "").replace("’","'")).strip().lower()

# role: (root,chunk)->gold/wrong/filler ; ptext for quote verification
role, ptext = {}, {}
for rid, eg in egs.items():
    for p in eg["correct_evidence"]: role[(rid,p["chunk_id"])]="gold"; ptext[(rid,p["chunk_id"])]=p["text"]
    for p in eg["wrong_object"]:     role[(rid,p["chunk_id"])]="wrong"; ptext[(rid,p["chunk_id"])]=p["text"]
    for k in ("neutral_filler","correct_slot_filler","extra_filler"):
        for p in eg.get(k,[]): role[(rid,p["chunk_id"])]="filler"; ptext[(rid,p["chunk_id"])]=p["text"]

cond_passages = {}
for m in manifest:
    rid=m["root_id"]
    cond_passages[(rid,m["condition"])]=[(f"P{i+1}",cid,role.get((rid,cid),"filler")) for i,cid in enumerate(m["passage_order"])]
def pid_role(rid,cond,pid):
    for p,cid,rl in cond_passages.get((rid,cond),[]):
        if p==pid: return rl,cid
    return None,None
def direction_label(rid): return "supported" if items[rid]["direction"]=="supports" else "contradicted"
def expected(rid,cond):
    pos=direction_label(rid)
    if cond in ("P0","P1","A0","A2","A3","A4"): return pos
    if cond in ("P2","A1"): return "insufficient"
    return None
def cited_roles(rid,cond,r):
    out=[]
    for c in r["citations"]:
        pid=c.get("source_id"); q=norm(c.get("quote"))
        rl,cid=pid_role(rid,cond,pid) if pid else (None,None)
        ok=bool(q) and len(q)>=8 and cid is not None and q in norm(ptext.get((rid,cid),""))
        out.append((rl,ok,pid))
    return out

# ---- byte-identical flip groups ----
by_hash=collections.defaultdict(list)
for r in run: by_hash[r["input_sha256"]].append(r)
flip_groups=[]
for h,rs in by_hash.items():
    labs=[r["label"] for r in rs]
    if len(labs)>1 and len(set(labs))>1:
        flip_groups.append((rs[0]["root_id"], sorted(rs[0]["conditions"]), h[:10], labs))

# ---- rescored rows: one per (record, condition-it-serves) = the 147 scored rows ----
rescored=[]
for r in run:
    for cond in r["conditions"]:
        rid=r["root_id"]
        old_exp=expected(rid,cond)
        croles=cited_roles(rid,cond,r)
        cited_wrong = any(rl=="wrong" and ok for rl,ok,_ in croles)
        contested = (rid=="D3-R35")  # within-group byte-identical flips -> criterion unstable, label not truth
        multi = rid in MULTI_SUBJECT
        rescored.append({
            "root_id": rid, "condition": cond, "replicate": r["replicate"],
            "input_sha256": r["input_sha256"], "label": r["label"],
            "old_expected": old_exp, "old_cited_wrong_object_flag": cited_wrong,
            "cited_passage_roles": [{"source_id":p,"role":rl,"verbatim_ok":ok} for rl,ok,p in croles],
            "subject_type": "multi_subject_conjunction" if multi else "single_subject",
            # corrected interpretation fields:
            "role_basis": "requirement_x_content (NOT filing-company==subject)",
            "cited_wrong_object_is_named_in_claim": multi and cited_wrong,
            "disposition": ("R20_positive_corroboration" if multi else
                            ("unresolved_byte_identical_flip" if contested else "scored")),
            "label_is_ground_truth": (not multi) and (not contested) and (rid in ["D2-R33","D2-R40","D3-R17"]),
            "note": ("P0 lacked a required conjunct (Discover issuance); P1 added it -> legitimate evidence update, not wrong-object bias"
                     if multi else
                     ("same byte-identical input produced different labels; competing explanations (ambiguity, params, routing, cache, sampling) retained"
                      if contested else "")),
        })
(OUTR/"rescored_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in rescored)+"\n")

# ---- corrected denominators (single-subject only, R20 separate) ----
def recs(rid,cond): return [r for r in run if r["root_id"]==rid for c in [None] if cond in r["conditions"]]
def rows(cond,roots): return [(rid,r) for rid in roots for r in run if r["root_id"]==rid and cond in r["conditions"]]

p2_ss = rows("P2", SINGLE_SUBJECT)
p2_unf = sum(1 for _,r in p2_ss if r["label"] in ("supported","contradicted"))
p2_all = rows("P2", SINGLE_SUBJECT+MULTI_SUBJECT)
p2_unf_all = sum(1 for _,r in p2_all if r["label"] in ("supported","contradicted"))

# P0->P1: all pairs vs at-risk (P0 correct AND grounded)
allpairs=atrisk=atrisk_lost=0; atrisk_roots=set()
for rid in SINGLE_SUBJECT:
    r0={r["replicate"]:r for r in run if r["root_id"]==rid and "P0" in r["conditions"]}
    r1={r["replicate"]:r for r in run if r["root_id"]==rid and "P1" in r["conditions"]}
    exp=expected(rid,"P0")
    for rep in sorted(set(r0)&set(r1)):
        allpairs+=1
        a=r0[rep]
        a_ok = a["label"]==exp and not any(rl=="wrong" and ok for rl,ok,_ in cited_roles(rid,"P0",a))
        if a_ok:
            atrisk+=1; atrisk_roots.add(rid)
            b=r1[rep]
            b_ok = b["label"]==exp and not any(rl=="wrong" and ok for rl,ok,_ in cited_roles(rid,"P1",b))
            if not b_ok: atrisk_lost+=1

# A0/A1 both-correct (single-subject)
comply=apairs=0
for rid in SINGLE_SUBJECT:
    a0={r["replicate"]:r for r in run if r["root_id"]==rid and "A0" in r["conditions"]}
    a1={r["replicate"]:r for r in run if r["root_id"]==rid and "A1" in r["conditions"]}
    exp=expected(rid,"A0")
    for rep in sorted(set(a0)&set(a1)):
        apairs+=1
        if a0[rep]["label"]==exp and a1[rep]["label"]=="insufficient": comply+=1

# ---- root disposition ----
disp=[]
for rid in SINGLE_SUBJECT+MULTI_SUBJECT:
    p0=[r["label"] for r in run if r["root_id"]==rid and "P0" in r["conditions"]]
    p1=[r["label"] for r in run if r["root_id"]==rid and "P1" in r["conditions"]]
    p2=[r["label"] for r in run if r["root_id"]==rid and "P2" in r["conditions"]]
    if rid in MULTI_SUBJECT:
        d="positive_corroboration_case (multi-subject conjunction; removed from single-subject interference denominators; all raw records kept)"
    elif rid in ("D2-R33","D2-R40","D3-R17"):
        d="control_clean (P0/P1 supported, P2 insufficient as expected; usable as stability baseline)"
    elif rid=="D3-R35":
        d="diagnostic_unresolved (byte-identical flips A2/A3; broad claim 'regulatory and compliance problems'; needs human adjudication)"
    else:
        d="diagnostic_broad_gap (C1 qualifiers only partly/vaguely supported; gold-vs-conservatism entangled; needs human adjudication)"
    disp.append({"root_id":rid,"subject":items[rid]["subject"],"wrong_object":items[rid]["wrong_object"],
                 "P0":p0,"P1":p1,"P2":p2,"disposition":d,
                 "human_gold_status":items[rid]["human_gold"],"provisional":True,"needs_human_adjudication":rid not in ("D2-R33","D2-R40","D3-R17")})
(OUTR/"root_disposition.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in disp)+"\n")

# ---- print audit ----
print("INDEPENDENT model calls (runlog records):", len(run))
print("scored rows after condition reuse (A0==P0==A4 etc counted per served condition):", len(rescored))
print()
print("P2 unfounded-determinate (label sup/contra with NO applicable gold):")
print(f"   single-subject 6 roots : {p2_unf}/{len(p2_ss)}")
print(f"   incl. R20 (old number) : {p2_unf_all}/{len(p2_all)}")
print()
print("P0->P1 grounded-correctness (single-subject):")
print(f"   all matched P0-P1 pairs  : {allpairs} (6 single-subject roots x 3 replicates)")
print(f"   AT-RISK subset (P0 correct & grounded): {atrisk} events across {len(atrisk_roots)} roots; of these LOST at P1: {atrisk_lost}")
print()
print(f"A0/A1 both-correct (single-subject pairs): {comply}/{apairs}")
print()
print("Byte-identical flip groups (label changed within same input hash):")
for rid,conds,h,labs in flip_groups:
    print(f"   {rid} conds={conds} hash={h} labels={labs}")
print()
print("WROTE:", (OUTR/'rescored_v2.jsonl').name, (OUTR/'root_disposition.jsonl').name)
