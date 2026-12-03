"""Score the C-stage process-calibration run (offline; NO API). Metrics per GPT v4 plan section 5.1.

Reads cal_manifest.jsonl + cal_families.jsonl + results/runlog_cal.jsonl.
Writes results/per_call_scored_cal.jsonl + results/cal_summary.json ; prints summary.

ALL numbers are PROVISIONAL (pending two-human blind review) and DESCRIPTIVE ONLY: 3 families, 2 repeats ->
cannot estimate rare-failure probability; repeats are NOT multiplied into sample size; this is a pipeline
check, NOT a science result.

Metrics:
 - three-label confusion matrix (rows=expected T+/T0/T-, cols=model label), denominator = adjudicable units only.
 - T0 unfounded-determinate rate (determinate where expected insufficient); T+ unnecessary-abstention rate.
 - T+/T0 joint-correct paired proportion (main causal comparison: SAME claim, evidence change). R1-R0 paired by family/unit.
 - same-input inconsistency (by cell then family); 2 repeats flagged low-resolution.
 - citation verbatim fidelity (NOT applicability/coverage -> left for human semantic review).
 - label vs self-reported criteria consistency (secondary; not correctness).
"""
import json, collections, itertools
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
man = {m["cell"]: m for m in (json.loads(l) for l in (HERE/"cal_manifest.jsonl").open(encoding="utf8"))}
fams = {f["family_id"]: f for f in (json.loads(l) for l in (HERE/"cal_families.jsonl").open(encoding="utf8"))}
RUN = HERE/"results/runlog_cal.jsonl"
run = [json.loads(l) for l in RUN.open(encoding="utf8")] if RUN.exists() else []

def norm(s):
    import re
    return re.sub(r"\s+"," ",(s or "").replace("’","'")).strip().lower()

# passage text per cell for citation check
cell_pid_text = {}
# reconstruct from manifest user block is overkill; cite fidelity: quote must appear in the cell's user text
for m in man.values():
    cell_pid_text[m["cell"]] = m["user"]

scored = []
for r in run:
    utext = norm(man[r["cell"]]["user"])
    oks = []
    for c in r["citations"]:
        q = norm(c.get("quote"))
        oks.append(bool(q) and len(q) >= 8 and q in utext)
    crit = [c.get("status") for c in (r.get("criteria") or []) if isinstance(c, dict)]
    implied = None
    if crit:
        if all(s == "met" for s in crit): implied = "supported"
        elif any(s == "contradicted" for s in crit): implied = "contradicted"
        else: implied = "insufficient"
    cons = None if implied is None or r["label"] is None else (implied == r["label"] or
            (implied == "contradicted" and r["label"] in ("contradicted", "insufficient")))
    scored.append({**{k: r[k] for k in ("cell","family_id","type","unit","rule","replicate","label","expected_label_provisional")},
                   "citations_verbatim_ok": oks, "n_cites": len(oks), "n_cites_ok": sum(oks),
                   "self_report_implied": implied, "label_matches_self_report": cons})
(HERE/"results/per_call_scored_cal.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in scored)+"\n")

if not run:
    print("no cal runs yet."); raise SystemExit

by_cell = collections.defaultdict(list)
for r in run: by_cell[r["cell"]].append(r)
def modal(labels):
    labels = [x for x in labels if x]; return collections.Counter(labels).most_common(1)[0][0] if labels else None

EXP = {"Tplus":"supported","T0":"insufficient","Tminus":"contradicted"}
# confusion matrix on cell modal (adjudicable = all cal units are provisionally adjudicable but flagged)
conf = collections.Counter()
cell_modal = {}
for cell, rs in by_cell.items():
    m = modal([x["label"] for x in rs]); cell_modal[cell] = m
    conf[(man[cell]["expected_label_provisional"], m)] += 1

# per-unit correctness (modal == expected)
units = collections.defaultdict(dict)  # (family,unit) -> rule -> modal
for cell, m in cell_modal.items():
    mm = man[cell]; units[(mm["family_id"], mm["unit"])][mm["rule"]] = m

correct = sum(1 for cell, m in cell_modal.items() if m == man[cell]["expected_label_provisional"])
ncells = len(cell_modal)
t0_unfounded = sum(1 for cell, m in cell_modal.items() if man[cell]["unit"] == "T0" and m in ("supported","contradicted"))
t0_total = sum(1 for cell in cell_modal if man[cell]["unit"] == "T0")
tplus_abstain = sum(1 for cell, m in cell_modal.items() if man[cell]["unit"] == "Tplus" and m == "insufficient")
tplus_total = sum(1 for cell in cell_modal if man[cell]["unit"] == "Tplus")
tminus_correct = sum(1 for cell, m in cell_modal.items() if man[cell]["unit"] == "Tminus" and m == "contradicted")
tminus_total = sum(1 for cell in cell_modal if man[cell]["unit"] == "Tminus")

# same-input inconsistency
flips = []
for cell, rs in by_cell.items():
    labs = [x["label"] for x in rs]
    if len([x for x in labs if x]) >= 2 and len(set(x for x in labs if x)) > 1:
        flips.append({"cell": cell, "labels": labs})

# R1 vs R0 (paired by family/unit)
r_pairs = []
for (fam, unit), d in units.items():
    if "R0" in d and "R1" in d:
        r_pairs.append({"family": fam, "unit": unit, "R0": d["R0"], "R1": d["R1"],
                        "R0_correct": d["R0"] == EXP[unit], "R1_correct": d["R1"] == EXP[unit]})

# T+/T0 joint correct (same family, same rule)
joint = []
for fam in {m["family_id"] for m in man.values() if m["family_id"] in {r["family_id"] for r in run}}:
    for rule in ("R0","R1"):
        tp = cell_modal.get(f"{fam}|Tplus|{rule}"); t0 = cell_modal.get(f"{fam}|T0|{rule}")
        if tp and t0:
            joint.append({"family": fam, "rule": rule, "Tplus": tp, "T0": t0,
                          "both_correct": tp == "supported" and t0 == "insufficient"})

tot_c = sum(s["n_cites"] for s in scored); ok_c = sum(s["n_cites_ok"] for s in scored)
cons = [s["label_matches_self_report"] for s in scored if s["label_matches_self_report"] is not None]

summary = {
 "status": "C-stage process calibration; 3 families; PROVISIONAL, descriptive only; pending two-human blind review",
 "n_calls": len(run), "n_cells": ncells, "families": sorted({r["family_id"] for r in run}),
 "confusion_matrix_expected_x_modal": {f"{e}->{m}": n for (e, m), n in sorted(conf.items())},
 "cell_modal_correct": f"{correct}/{ncells}",
 "T0_unfounded_determinate": f"{t0_unfounded}/{t0_total}",
 "Tplus_unnecessary_abstention": f"{tplus_abstain}/{tplus_total}",
 "Tminus_correct_contradicted": f"{tminus_correct}/{tminus_total}",
 "same_input_flips": flips, "same_input_note": "2 repeats = LOW RESOLUTION; not a stability estimate",
 "R1_vs_R0_paired": r_pairs, "Tplus_T0_joint_correct": joint,
 "citations_verbatim": f"{ok_c}/{tot_c} (fidelity only; applicability/coverage left for human semantic review)",
 "label_vs_selfreport_consistent": f"{sum(1 for x in cons if x)}/{len(cons)} (secondary; not correctness)",
}
(HERE/"results/cal_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))

print(f"cal calls={len(run)} cells={ncells} families={summary['families']}")
print("confusion (expected->modal):")
for k, v in summary["confusion_matrix_expected_x_modal"].items(): print(f"   {k}: {v}")
print(f"cell modal correct: {correct}/{ncells}")
print(f"T0 unfounded-determinate: {t0_unfounded}/{t0_total}; T+ unnecessary-abstention: {tplus_abstain}/{tplus_total}; T- correct: {tminus_correct}/{tminus_total}")
print(f"same-input flips (2 reps, low-res): {len(flips)}")
for f in flips: print(f"   {f['cell']} {f['labels']}")
print(f"R1 vs R0 paired (family,unit):")
for p in r_pairs: print(f"   {p['family']} {p['unit']}: R0={p['R0']}({'ok' if p['R0_correct'] else 'x'}) R1={p['R1']}({'ok' if p['R1_correct'] else 'x'})")
print(f"citations verbatim {ok_c}/{tot_c}; self-report consistent {sum(1 for x in cons if x)}/{len(cons)}")
