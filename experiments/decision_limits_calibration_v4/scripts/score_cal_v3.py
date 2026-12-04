"""Production scorer (GPT audit 4721bf5 A2: the scorer ITSELF imports the shared lib). NO API.

Re-scores the ORIGINAL runlog using cal_score_lib (the SAME functions run_cal_v3 uses), proving the production
scorer and the tests share one implementation. Reproduces the v2 numbers. Still an implementation check only:
old outputs correspond to OLD prompts (all prompt_changed) -> not the repaired experiment's result.
Writes repair/cal_summary_v3.json.
"""
import json, sys, collections
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from cal_score_lib import parse_passages, implied_label, citation_ok, LABELS   # production import of shared lib

man = {m["cell"]: m for m in (json.loads(l) for l in open(HERE/"cal_manifest.jsonl"))}
run = [json.loads(l) for l in open(HERE/"results/runlog_cal.jsonl")]

scored = []
for r in run:
    m = man[r["cell"]]; passages, header = parse_passages(m["user"])
    cites = [citation_ok(c.get("quote"), c.get("source_id"), passages, header, m["system"])[0]
             for c in (r.get("citations") or []) if isinstance(c, dict)]
    statuses = [c.get("status") for c in (r.get("criteria") or []) if isinstance(c, dict)]
    scored.append({"cell": r["cell"], "unit": r["unit"], "rule": r["rule"], "replicate": r["replicate"],
                   "label": r["label"] if r["label"] in LABELS else None,
                   "label_valid": r["label"] in LABELS,
                   "correct_per_call": r["label"] in LABELS and r["label"] == r["expected_label_provisional"],
                   "n_cites": len(cites), "n_cites_ok": sum(cites),
                   "implied": implied_label(statuses)})

percall = sum(s["correct_per_call"] for s in scored)
r0 = [s for s in scored if s["rule"]=="R0"]; r1 = [s for s in scored if s["rule"]=="R1"]
by_cell = collections.defaultdict(list)
for s in scored: by_cell[s["cell"]].append(s["label"])
mixed = [c for c,ls in by_cell.items() if len(set(l for l in ls if l))>1]
summary = {
 "status": "production scorer imports cal_score_lib (shared with run_cal_v3 and the tests). Implementation check only.",
 "per_call_correct_vs_provisional": f"{percall}/{len(scored)}",
 "per_call_R0": f"{sum(s['correct_per_call'] for s in r0)}/{len(r0)}",
 "per_call_R1": f"{sum(s['correct_per_call'] for s in r1)}/{len(r1)}",
 "mixed_cells": sorted(mixed),
 "citations_bound_ok": f"{sum(s['n_cites_ok'] for s in scored)}/{sum(s['n_cites'] for s in scored)}",
 "invalid_labels": sum(1 for s in scored if not s["label_valid"]),
 "shared_lib": "cal_score_lib", "caveat": "old prompts -> not the repaired experiment result.",
}
(HERE/"repair/cal_summary_v3.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
print(json.dumps(summary, ensure_ascii=False, indent=2))
