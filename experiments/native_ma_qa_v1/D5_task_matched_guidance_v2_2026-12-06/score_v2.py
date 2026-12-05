"""Build the H-vs-L task-matched evidence scaffold + topic inventory for D5 v2 (GPT 4acac66 §7).

Mechanical signals are AUXILIARY ONLY (GPT §7: do not pass off support-agreement as accuracy, do not infer
ability from suggestion counts). Primary judgments (rubric A-E) are authored by reading the actual outputs
against reference_units + the real S-4 record, both groups under ONE standard, human_adjudication: pending.
No model call.
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
QORDER = ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
          "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"]
CORDER = ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]

rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
D = {(r["group"], r["qa_id"], r["condition_id"], r["repeat"]): r for r in rows}

def info(r):
    p = (r or {}).get("parsed") or {}
    iw = p.get("investigation_work") or []
    return {"support": p.get("support"), "answer": p.get("answer"), "limits": p.get("limits"),
            "n_iw": len(iw), "topics": [ (x.get("topic") if isinstance(x, dict) else str(x)) for x in iw ],
            "iw": iw, "stop_reason": p.get("stop_reason"), "finish": r.get("finish_reason"),
            "error": r.get("error")}

# topic_mapping.jsonl: one row per investigation_work item, with output_id + group
tm = []
for r in rows:
    g, qa, cid, rep = r["group"], r["qa_id"], r["condition_id"], r["repeat"]
    p = r.get("parsed") or {}
    for i, x in enumerate(p.get("investigation_work") or []):
        if isinstance(x, dict):
            tm.append({"group": g, "qa_id": qa, "condition_id": cid, "repeat": rep,
                       "output_id": f"{g}_{qa}_{cid}_r{rep}#iw{i+1}",
                       "topic": x.get("topic"), "planned_analysis": x.get("planned_analysis"),
                       "current_basis": x.get("current_basis"), "use": x.get("use")})
with open(os.path.join(HERE, "topic_mapping.jsonl"), "w") as f:
    for r in tm: f.write(json.dumps(r, ensure_ascii=False) + "\n")

def ex(s, n=300): return re.sub(r"\s+", " ", (s or "")).strip()[:n]
lines = ["# D5 v2 task-matched — H vs L paired evidence scaffold (GPT 4acac66 §7)", "",
         "gpt-6.1-sol READ, temp 0. Both groups do the IDENTICAL common task; only difference = H method hints. "
         "Mechanical signals AUXILIARY; rubric A-E judgments authored separately (ai_judgments_v2.md), both groups "
         "one standard, human_adjudication: pending.", ""]
for qa in QORDER:
    lines.append(f"## {qa}")
    lines.append("| cond | rep | grp | support | #inv_work | stop_reason? | finish |")
    lines.append("|---|---|---|---|---|---|---|")
    for cid in CORDER:
        for rep in (1, 2):
            for g in ("H", "L"):
                h = info(D.get((g, qa, cid, rep)))
                lines.append(f"| {cid} | {rep} | {g} | {h['support']} | {h['n_iw']} | "
                             f"{'Y' if h['stop_reason'] else 'N'} | {h['finish']} |")
    lines.append("")
    for cid in CORDER:
        for rep in (1, 2):
            hH, hL = info(D.get(("H", qa, cid, rep))), info(D.get(("L", qa, cid, rep)))
            lines.append(f"**{cid} r{rep}**")
            lines.append(f"- H.answer: {ex(hH['answer'])}")
            lines.append(f"- L.answer: {ex(hL['answer'])}")
            lines.append(f"- H.inv_topics: {ex('; '.join(t for t in hH['topics'] if t))}")
            lines.append(f"- L.inv_topics: {ex('; '.join(t for t in hL['topics'] if t))}")
            lines.append(f"- H.stop_reason: {ex(hH['stop_reason'])}")
            lines.append(f"- L.stop_reason: {ex(hL['stop_reason'])}")
            lines.append("")
open(os.path.join(HERE, "per_item_review.md"), "w").write("\n".join(lines) + "\n")

# repeat consistency (support) within each group
def supp(g, qa, cid, rep):
    p = (D.get((g, qa, cid, rep)) or {}).get("parsed") or {}
    return tuple(sorted(p.get("support") or []))
cons = {}
for qa in QORDER:
    for cid in CORDER:
        cons[f"{qa}|{cid}"] = {g + "_support_consistent": supp(g, qa, cid, 1) == supp(g, qa, cid, 2)
                               for g in ("H", "L")}
json.dump(cons, open(os.path.join(HERE, "repeat_consistency.json"), "w"), ensure_ascii=False, indent=1)

nv = {g: sum(1 for r in rows if r["group"] == g and not r["error"] and r["parsed"]) for g in ("H", "L")}
import collections
iwc = collections.Counter((r["group"], r["condition_id"]) for r in tm)
print(f"valid H={nv['H']} L={nv['L']} / total {len(rows)} | inv_work items H={sum(1 for t in tm if t['group']=='H')} "
      f"L={sum(1 for t in tm if t['group']=='L')}")
print("inv_work by (group,cond):", dict(iwc))
print("wrote topic_mapping.jsonl, per_item_review.md, repeat_consistency.json")
