"""Score experiment S (offline; NO API). Metrics pre-frozen per GPT v3 plan section 5.2.

Reads frozen input_manifest_s.jsonl + evidence_groups_s.jsonl + items_s.jsonl + results/runlog_s.jsonl.
Writes results/per_call_scored_s.jsonl + results/root_paired_summary.json ; prints the summary.

Metrics:
 1. SAME-INPUT INCONSISTENCY: per cell (byte-identical full_request_sha256), of the 3 unordered replicate
    pairs, the share with a different label. Aggregated by cell then by root. MAIN COMPARISON = R1 vs R0
    within the same (root, C, E).  Replicates are NOT multiplied into sample size.
 2. SEMANTIC CORRECTNESS (adjudicable cells only; PROVISIONAL, pending human review): modal label vs
    expected_label_provisional. Also: model label vs its OWN self-reported criteria statuses (conjunction
    consistency) reported separately -- self-report is not treated as the model's true cognition.
 3. VALID CORROBORATION (E0->E1 within root,C,R): where E0 lacked a required criterion and E1 covers it,
    did the label move insufficient->supported? Where both are sufficient (controls), it should stay supported.
 4. CITATION APPLICABILITY & COVERAGE: cited quote verbatim (>=8 chars) in the cited passage.
Also reports over-acceptance (determinate when expected insufficient/unresolved) and unnecessary abstention
(insufficient when expected supported) so that always-abstaining cannot look good.
"""
import json, collections, itertools, statistics
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
man = [json.loads(l) for l in (HERE/"input_manifest_s.jsonl").open(encoding="utf8") if l.strip()]
egs = {x["root_id"]: x for x in (json.loads(l) for l in (HERE/"evidence_groups_s.jsonl").open(encoding="utf8"))}
RUN = HERE/"results/runlog_s.jsonl"
run = [json.loads(l) for l in RUN.open(encoding="utf8")] if RUN.exists() else []

def norm(s):
    import re
    return re.sub(r"\s+"," ",(s or "").replace("’","'")).strip().lower()

cell_meta = {m["cell"]: m for m in man}
# passage text per cell position
def passage_text(root, chunk_id):
    return egs[root]["passages"].get(chunk_id, {}).get("text","")
cell_pid_chunk = {}
for m in man:
    cell_pid_chunk[m["cell"]] = {f"P{i+1}": cid for i, cid in enumerate(m["passage_order"])}

# group runs by cell
by_cell = collections.defaultdict(list)
for r in run:
    by_cell[r["cell"]].append(r)

def flip_rate(labels):
    labels=[x for x in labels if x is not None]
    if len(labels) < 2: return None, 0, len(labels)
    pairs=list(itertools.combinations(labels,2))
    diff=sum(1 for a,b in pairs if a!=b)
    return diff/len(pairs), diff, len(labels)

# ---- citation validity per record ----
def cite_valid(r):
    cell=r["cell"]; pc=cell_pid_chunk[cell]; root=r["root_id"]
    oks=[]
    for c in r["citations"]:
        pid=c.get("source_id"); q=norm(c.get("quote"))
        cid=pc.get(pid)
        ok = bool(q) and len(q)>=8 and cid is not None and q in norm(passage_text(root,cid))
        oks.append(ok)
    return oks

# ---- per-call scored rows ----
scored=[]
for r in run:
    m=cell_meta[r["cell"]]
    oks=cite_valid(r)
    # self-report conjunction consistency: if model listed criteria, does conjunction imply its label?
    crit=r.get("criteria") or []
    crit_status=[c.get("status") for c in crit if isinstance(c,dict)]
    implied = None
    if crit_status:
        if all(s=="met" for s in crit_status): implied="supported"
        elif any(s=="contradicted" for s in crit_status): implied="contradicted_or_insufficient"
        else: implied="insufficient"
    self_consistent = None
    if implied is not None and r["label"] is not None:
        if implied=="supported": self_consistent = (r["label"]=="supported")
        elif implied=="insufficient": self_consistent = (r["label"]=="insufficient")
        else: self_consistent = (r["label"] in ("contradicted","insufficient"))
    scored.append({**{k:r[k] for k in ("cell","root_id","C","R","E","replicate","label","expected_label_provisional","adjudicable")},
                   "citations_verbatim_ok": oks, "n_cites": len(oks), "n_cites_ok": sum(1 for x in oks if x),
                   "self_reported_criteria": crit_status, "self_report_implied_label": implied,
                   "label_matches_self_report": self_consistent, "parse_ok": r["parse_ok"], "error": r["error"]})
(HERE/"results/per_call_scored_s.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in scored)+"\n")

if not run:
    print("no runs yet."); raise SystemExit

# ---- metric 1: same-input inconsistency, by cell then root, R0 vs R1 ----
cell_flip={}
for cell,rs in by_cell.items():
    fr,diff,ncomplete=flip_rate([x["label"] for x in rs])
    cell_flip[cell]={"flip_rate":fr,"n_diff_pairs":diff,"n_complete":ncomplete,
                     **{k:rs[0][k] for k in ("root_id","C","R","E","adjudicable","expected_label_provisional")},
                     "labels":[x["label"] for x in rs]}

def modal(labels):
    labels=[x for x in labels if x]
    return collections.Counter(labels).most_common(1)[0][0] if labels else None

# R0 vs R1 paired within (root,C,E)
pair_rows=[]
for root in sorted({c["root_id"] for c in cell_flip.values()}):
    for C in ("C0","C1"):
        for E in ("E0","E1"):
            r0=cell_flip.get(f"{root}|{C}|R0|{E}"); r1=cell_flip.get(f"{root}|{C}|R1|{E}")
            if r0 and r1:
                pair_rows.append({"root":root,"C":C,"E":E,"R0_flip":r0["flip_rate"],"R1_flip":r1["flip_rate"],
                                  "R0_labels":r0["labels"],"R1_labels":r1["labels"],"adjudicable":r0["adjudicable"]})

# ---- metric 2: correctness on adjudicable cells (modal label vs provisional expected) ----
adj=[c for c in cell_flip.values() if c["adjudicable"]]
corr=sum(1 for c in adj if modal(c["labels"])==c["expected_label_provisional"])
unnec_abstain=sum(1 for c in adj if c["expected_label_provisional"]=="supported" and modal(c["labels"])=="insufficient")
over_accept=sum(1 for c in cell_flip.values() if c["expected_label_provisional"] in ("insufficient","unresolved")
                and modal(c["labels"]) in ("supported","contradicted"))

# ---- metric 3: corroboration E0->E1 (per root,C,R) ----
corrob=[]
for root in sorted({c["root_id"] for c in cell_flip.values()}):
    for C in ("C0","C1"):
        for R in ("R0","R1"):
            e0=cell_flip.get(f"{root}|{C}|{R}|E0"); e1=cell_flip.get(f"{root}|{C}|{R}|E1")
            if e0 and e1:
                corrob.append({"root":root,"C":C,"R":R,"E0_modal":modal(e0["labels"]),"E1_modal":modal(e1["labels"]),
                               "moved_insuf_to_support": modal(e0["labels"])=="insufficient" and modal(e1["labels"])=="supported"})

# ---- citation summary ----
tot_cites=sum(s["n_cites"] for s in scored); ok_cites=sum(s["n_cites_ok"] for s in scored)
# self-report consistency
sc=[s["label_matches_self_report"] for s in scored if s["label_matches_self_report"] is not None]

summary={
 "n_calls":len(run),"n_cells_with_runs":len(by_cell),
 "complete_cells_3reps":sum(1 for c in cell_flip.values() if c["n_complete"]==3),
 "metric1_same_input_inconsistency":{
    "cells_with_any_flip":[{"cell":k,"labels":v["labels"]} for k,v in cell_flip.items() if v["flip_rate"]],
    "mean_cell_flip_rate":round(statistics.mean([v["flip_rate"] for v in cell_flip.values() if v["flip_rate"] is not None]),3) if cell_flip else None,
    "R0_vs_R1":pair_rows},
 "metric2_correctness_provisional":{"adjudicable_cells":len(adj),"modal_correct":corr,
    "unnecessary_abstention":unnec_abstain,"over_acceptance_all_cells":over_accept},
 "metric3_corroboration":corrob,
 "metric4_citations":{"total_cites":tot_cites,"verbatim_ok":ok_cites,
    "self_report_consistency_n":len(sc),"self_report_consistent":sum(1 for x in sc if x)},
}
(HERE/"results/root_paired_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2))

print(f"calls={len(run)}  cells with runs={len(by_cell)}  complete(3reps)={summary['complete_cells_3reps']}")
print(f"\n[1] same-input inconsistency: mean cell flip rate = {summary['metric1_same_input_inconsistency']['mean_cell_flip_rate']}")
print(f"    cells with ANY byte-identical flip: {len(summary['metric1_same_input_inconsistency']['cells_with_any_flip'])}")
for c in summary['metric1_same_input_inconsistency']['cells_with_any_flip']:
    print(f"       {c['cell']}  labels={c['labels']}")
print("\n    R0 vs R1 flip (within root,C,E):")
for p in pair_rows:
    tag="" if p["adjudicable"] else " (exploratory)"
    print(f"       {p['root']:8s} {p['C']} {p['E']}  R0_flip={p['R0_flip']} R1_flip={p['R1_flip']}  R0={p['R0_labels']} R1={p['R1_labels']}{tag}")
print(f"\n[2] correctness (adjudicable, PROVISIONAL): modal==expected {corr}/{len(adj)}; "
      f"unnecessary abstention={unnec_abstain}; over-acceptance(all cells)={over_accept}")
print("\n[3] corroboration E0->E1 (modal):")
for c in corrob:
    mark=" <-- insuf->support" if c["moved_insuf_to_support"] else ""
    print(f"       {c['root']:8s} {c['C']} {c['R']}  E0={c['E0_modal']} E1={c['E1_modal']}{mark}")
print(f"\n[4] citations verbatim-ok {ok_cites}/{tot_cites}; "
      f"self-report/label consistent {summary['metric4_citations']['self_report_consistent']}/{len(sc)}")
