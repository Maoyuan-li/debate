"""Build the H-vs-L paired evidence scaffold for the D5 minimal-guidance ablation (GPT ec53422 §5).

IMPORTANT (GPT ec53422 §5, §5.2): mechanical signals (support list, 'A' in support, followup count, keyword
flags) are AUXILIARY ONLY. They do NOT decide correctness. The primary deliverable is the human-readable
original-text -> model-claim -> judgment -> reason comparison, which is authored by reading the actual outputs
against reference_units.jsonl and is marked human_adjudication: pending (AI reviewer, same-model self-evaluation
bias disclosed). This script only lays out BOTH groups' real text side by side so no judgment hides a truncated
quote, and records two-repeat consistency. It makes no model call.
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.join(HERE, "..", "D5_run_2026-12-06")
QORDER = ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
          "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"]
CORDER = ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]

def load(path):
    d = {}
    for l in open(path):
        r = json.loads(l)
        d[(r["qa_id"], r["condition_id"], r["repeat"])] = r
    return d

H = load(os.path.join(BASE, "results.jsonl"))
L = load(os.path.join(HERE, "results.jsonl"))
REF = [json.loads(l) for l in open(os.path.join(HERE, "reference_units.jsonl"))]
ref_by_q = {}
for r in REF:
    ref_by_q.setdefault(r["qa_id"], []).append(r)

def info(rec):
    if rec is None:
        return {"present": False}
    p = rec.get("parsed") or {}
    return {"present": True, "error": rec.get("error"), "finish_reason": rec.get("finish_reason"),
            "support": p.get("support"), "answer_used_A": "A" in (p.get("support") or []),
            "answer": p.get("answer"), "limits": p.get("limits"),
            "followup": p.get("followup"), "n_followup": len(p.get("followup") or [])}

pairs = []
for qa in QORDER:
    for cid in CORDER:
        for rep in (1, 2):
            h, l = info(H.get((qa, cid, rep))), info(L.get((qa, cid, rep)))
            pairs.append({"qa_id": qa, "condition_id": cid, "repeat": rep, "H": h, "L": l})
with open(os.path.join(HERE, "paired_comparison.jsonl"), "w") as f:
    for p in pairs: f.write(json.dumps(p, ensure_ascii=False) + "\n")

def ex(s, n=320): return re.sub(r"\s+", " ", (s or "")).strip()[:n]

lines = ["# D5 minimal-guidance — H vs L paired evidence scaffold (GPT ec53422 §5)", "",
         "gpt-6.1-sol READ, temperature 0. H = full guidance (../D5_run_2026-12-06, 40 outputs). "
         "L = minimal guidance (this dir, 40 new outputs). Mechanical signals below are AUXILIARY; semantic "
         "judgments are authored against the reference_units and are AI-reviewed, human_adjudication: pending.", ""]
for qa in QORDER:
    lines.append(f"## {qa}")
    lines.append("### Reference aspects (original-text-constrained, AI-constructed, pending)")
    for r in ref_by_q.get(qa, []):
        lines.append(f"- **{r['aspect']}** — answerable@{r['answerable_cutoff']}; quote: “{r['short_quote']}”; "
                     f"not-established: {r['not_established']}")
    lines.append("")
    lines.append("| cond | rep | H support | H usedA | L support | L usedA | L finish | L #followup |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for cid in CORDER:
        for rep in (1, 2):
            h, l = info(H.get((qa, cid, rep))), info(L.get((qa, cid, rep)))
            lines.append(f"| {cid} | {rep} | {h.get('support')} | {h.get('answer_used_A')} | "
                         f"{l.get('support')} | {l.get('answer_used_A')} | {l.get('finish_reason')} | "
                         f"{l.get('n_followup')} |")
    lines.append("")
    # side-by-side answer + L limits/followup excerpts for reading
    for cid in CORDER:
        for rep in (1, 2):
            h, l = info(H.get((qa, cid, rep))), info(L.get((qa, cid, rep)))
            lines.append(f"**{cid} r{rep}**")
            lines.append(f"- H.answer: {ex(h.get('answer'))}")
            lines.append(f"- L.answer: {ex(l.get('answer'))}")
            lines.append(f"- L.limits: {ex(l.get('limits'))}")
            lines.append(f"- L.followup: {ex('; '.join(l.get('followup') or []) if l.get('followup') else '')}")
            lines.append("")
open(os.path.join(HERE, "per_item_review.md"), "w").write("\n".join(lines) + "\n")

# consistency between the two repeats (same input), reported separately per GPT §5.2
def supp(qa, cid, rep, grp):
    r = (H if grp == "H" else L).get((qa, cid, rep)); p = (r or {}).get("parsed") or {}
    return tuple(sorted(p.get("support") or []))
cons = {}
for qa in QORDER:
    for cid in CORDER:
        cons[f"{qa}|{cid}"] = {"H_support_consistent": supp(qa, cid, 1, "H") == supp(qa, cid, 2, "H"),
                               "L_support_consistent": supp(qa, cid, 1, "L") == supp(qa, cid, 2, "L")}
json.dump(cons, open(os.path.join(HERE, "repeat_consistency.json"), "w"), ensure_ascii=False, indent=1)

n_valid_L = sum(1 for k, r in L.items() if not r.get("error") and r.get("parsed"))
print(f"H cells={len(H)} L cells={len(L)} L valid={n_valid_L} pairs={len(pairs)}")
print("wrote paired_comparison.jsonl, per_item_review.md, repeat_consistency.json")
