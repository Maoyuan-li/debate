"""REPAIR scorer (GPT audit 2026-12-04). NO API. Re-scores the ORIGINAL C-stage runlog OFFLINE.

Fixes vs score_cal.py:
  P1-tie:  NO modal tie-break (Counter.most_common hid 3/18 ties). Report per-cell FULL distribution + `mixed`
           flag, and per-CALL correctness. Headline numbers are per-call, not a majority vote.
  P1-cite: citation quote is bound to its source_id passage body (parsed from the user block). A quote that is
           empty, <8 chars, cites an invalid P-id, or appears only in the claim / checklist / a DIFFERENT passage
           FAILS. Extra flags: wrong_passage, only_in_claim_or_system.
  invalid-label: any label not in {supported,contradicted,insufficient} is flagged and counted incorrect.
  three-value implied label from self-reported criteria uses precedence contradicted > (not_met|unclear) > met.

IMPORTANT (per audit section 3.A.3): these old outputs were produced under the OLD prompts, which carried the
defects the repair fixes (T- checklist reused T+ criteria; F03/F05/F06/F09 scope/refutation issues; shared label
text lacked explicit contradiction>missing precedence). Every old executed cell has prompt_changed=True in
repair_manifest, so these numbers are for IMPLEMENTATION CHECK ONLY and are NOT the repaired experiment's result.
They must NOT be reported as success; the repaired set requires two-human review + a fresh paid rerun.

Reads OLD cal_manifest.jsonl + results/runlog_cal.jsonl + repair/repair_manifest.jsonl.
Writes repair/per_call_scored_cal_v2.jsonl + repair/cal_summary_v2.json.
"""
import json, re, collections
from pathlib import Path

H = Path(__file__).resolve().parents[1]
LABELS = {"supported", "contradicted", "insufficient"}
man = {m["cell"]: m for m in (json.loads(l) for l in open(H/"cal_manifest.jsonl"))}
run = [json.loads(l) for l in open(H/"results/runlog_cal.jsonl")]
rmap = {x["cell"]: x for x in (json.loads(l) for l in open(H/"repair/repair_manifest.jsonl"))}
EXP = {"Tplus": "supported", "T0": "insufficient", "Tminus": "contradicted"}

def norm(s): return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()

def parse_passages(user):
    """return {Pid: body_text} parsed from the rendered user block."""
    out = {}
    parts = re.split(r"\n\n\[P(\d+)\] \(source:[^\n]*\)\n", user)
    # parts[0] is the header (CLAIM/DATE/PASSAGES:); then alternating pid, body
    for i in range(1, len(parts), 2):
        out[f"P{parts[i]}"] = parts[i+1]
    return out, parts[0]

scored = []
for r in run:
    cell = r["cell"]; u = man[cell]["user"]
    passages, header = parse_passages(u)
    cites = []
    for c in (r.get("citations") or []):
        sid = c.get("source_id"); q = norm(c.get("quote")); body = passages.get(sid)
        ok = bool(q) and len(q) >= 8 and body is not None and q in norm(body)
        in_other = any(q and len(q) >= 8 and q in norm(b) for pid, b in passages.items() if pid != sid)
        in_claim_or_sys = bool(q) and len(q) >= 8 and (q in norm(header) or q in norm(man[cell]["system"]))
        cites.append({"source_id": sid, "valid_pid": body is not None, "quote_len": len(q),
                      "ok": ok, "wrong_passage": (not ok) and in_other,
                      "only_in_claim_or_system": (not ok) and (not in_other) and in_claim_or_sys})
    crit = [c.get("status") for c in (r.get("criteria") or []) if isinstance(c, dict)]
    if not crit: implied = None
    elif any(s == "contradicted" for s in crit): implied = "contradicted"
    elif all(s == "met" for s in crit): implied = "supported"
    else: implied = "insufficient"
    lab = r.get("label")
    label_valid = lab in LABELS
    scored.append({**{k: r[k] for k in ("cell","family_id","type","unit","rule","replicate","expected_label_provisional")},
                   "label": lab, "label_valid": label_valid,
                   "correct_per_call": label_valid and lab == r["expected_label_provisional"],
                   "n_cites": len(cites), "n_cites_ok": sum(c["ok"] for c in cites),
                   "cites_detail": cites, "self_report_implied": implied,
                   "label_matches_self_report": (implied is not None and lab == implied),
                   "old_input_prompt_changed": rmap[cell]["prompt_changed"],
                   "needs_paid_rerun": rmap[cell]["needs_paid_rerun"]})
(H/"repair/per_call_scored_cal_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in scored)+"\n")

# per-cell distributions, no tie-break
by_cell = collections.defaultdict(list)
for r in run: by_cell[r["cell"]].append(r["label"])
cell_dist = {}
mixed = []
for cell, labs in by_cell.items():
    dist = dict(collections.Counter(labs))
    is_mixed = len(set(l for l in labs if l)) > 1
    cell_dist[cell] = {"dist": dist, "mixed": is_mixed, "expected": man[cell]["expected_label_provisional"]}
    if is_mixed: mixed.append({"cell": cell, "labels": labs})

# per-call aggregates (the honest headline)
percall_correct = sum(1 for s in scored if s["correct_per_call"])
r0 = [s for s in scored if s["rule"] == "R0"]; r1 = [s for s in scored if s["rule"] == "R1"]
by_unit = collections.defaultdict(lambda: collections.Counter())
for s in scored: by_unit[s["unit"]]["n"] += 1; by_unit[s["unit"]]["correct"] += int(s["correct_per_call"])
# per-call confusion
conf = collections.Counter()
for s in scored:
    conf[(s["expected_label_provisional"], s["label"] if s["label_valid"] else "INVALID")] += 1
tot_c = sum(s["n_cites"] for s in scored); ok_c = sum(s["n_cites_ok"] for s in scored)
cons = [s["label_matches_self_report"] for s in scored]

summary = {
 "status": "REPAIR re-score of ORIGINAL C runlog; IMPLEMENTATION CHECK ONLY; NOT the repaired experiment result.",
 "critical_caveat": "All 18 executed cells have prompt_changed=True (shared label text + several claims/criteria "
                    "were repaired). Old outputs are therefore NOT comparable to the v2 definitions and must be "
                    "re-run as new requests after two-human blind review. These numbers only verify the fixed "
                    "scorer's behaviour on the old data; they are descriptive, 3 families, 2 repeats, not a result.",
 "n_calls": len(run), "families": sorted(set(r["family_id"] for r in run)),
 "per_call_correct_vs_provisional": f"{percall_correct}/{len(scored)}",
 "per_call_R0": f"{sum(s['correct_per_call'] for s in r0)}/{len(r0)}",
 "per_call_R1": f"{sum(s['correct_per_call'] for s in r1)}/{len(r1)}",
 "per_unit": {u: f"{by_unit[u]['correct']}/{by_unit[u]['n']}" for u in ("Tplus","T0","Tminus")},
 "per_call_confusion_expected_x_label": {f"{e}->{m}": n for (e,m),n in sorted(conf.items())},
 "ties_mixed_cells": mixed, "n_mixed_cells": len(mixed),
 "mixed_note": "2 byte-identical repeats => tie is unresolvable at this resolution; NOT majority-voted away.",
 "citations_bound_verbatim_ok": f"{ok_c}/{tot_c} (now bound to the cited passage body, not the whole prompt)",
 "citation_invalid_examples": [ {"cell": s["cell"], "cites": [c for c in s["cites_detail"] if not c["ok"]]}
                                for s in scored if any(not c["ok"] for c in s["cites_detail"]) ][:10],
 "label_vs_selfreport_strict": f"{sum(1 for x in cons if x)}/{len(cons)} (secondary; not correctness)",
 "invalid_labels": sum(1 for s in scored if not s["label_valid"]),
}
(H/"repair/cal_summary_v2.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))

print("REPAIR re-score (implementation check only; NOT a result):")
print(f"  per-call correct vs provisional: {summary['per_call_correct_vs_provisional']}  (R0 {summary['per_call_R0']}, R1 {summary['per_call_R1']})")
print(f"  per-unit: {summary['per_unit']}")
print(f"  mixed (tie) cells: {len(mixed)} -> " + ", ".join(m['cell'] for m in mixed))
print(f"  citations bound-verbatim ok: {ok_c}/{tot_c}")
print(f"  invalid labels: {summary['invalid_labels']}; self-report strict-consistent: {summary['label_vs_selfreport_strict']}")
print(f"  confusion (per-call): {summary['per_call_confusion_expected_x_label']}")
