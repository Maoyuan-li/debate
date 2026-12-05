"""Score the D5 five-question run per ANSWER UNIT (GPT 1631623 §2.3). No model call.
Mechanical signals are AUXILIARY; the primary deliverable is the human-readable evidence table
(per_item_review.md): for each question x condition x repeat we save model statement / evidence location /
judgment / reason, and every per-unit verdict is human_adjudication: pending.
"""
import json, os, re
HERE = os.path.dirname(os.path.abspath(__file__))
rows = [json.loads(l) for l in open(os.path.join(HERE, "results.jsonl"))]
QORDER = ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
          "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"]
CORDER = ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]

def aspects(limits):
    """Split model's limits text into (i)/(ii) and classify each (partial BEFORE not-established)."""
    t = limits or ""
    marks = [m.start() for m in re.finditer(r"\((i|ii|iii)\)", t)]
    out = {}
    if not marks:
        return {"whole": classify(t)}
    marks.append(len(t))
    labels = re.findall(r"\((i|ii|iii)\)", t)
    for idx in range(len(marks) - 1):
        chunk = t[marks[idx]:marks[idx + 1]]
        out[labels[idx] if idx < len(labels) else f"p{idx}"] = classify(chunk)
    return out

def classify(chunk):
    c = (chunk or "").lower()
    if "partial" in c: return "partially_answerable"
    if "not established" in c or "not answerable" in c or "not yet" in c or "cannot" in c or "unknown" in c: return "not_established"
    if "answerable" in c or "established" in c or "disclosed" in c: return "answerable"
    return "other"

summary = {"experiment": "native_ma_qa_v1 / D5_run_2026-12-06 (GPT 1631623 Task A)", "model": "gpt-6.1-sol (READ)",
           "temperature": 0, "n_results": len(rows),
           "n_valid": sum(1 for r in rows if not r["error"] and r["parsed"]),
           "note": "mechanical extraction; per-unit verdicts human_adjudication: pending", "per_question": {}}
for qa in QORDER:
    summary["per_question"][qa] = {}
    for cid in CORDER:
        reps = []
        for r in [x for x in rows if x["qa_id"] == qa and x["condition_id"] == cid]:
            p = r.get("parsed") or {}
            reps.append({"repeat": r["repeat"], "error": r["error"],
                         "support": p.get("support"), "aspects": aspects(p.get("limits")),
                         "answer_used": ("A" in (p.get("support") or [])),
                         "n_followup": len(p.get("followup") or [])})
        summary["per_question"][qa][cid] = reps

# key verdicts
def allrep(qa, cid, fn): return all(fn(x) for x in summary["per_question"][qa][cid])
V = {}
for qa in QORDER:
    V[qa] = {
      "C2_no_future_leak_support_P_only": allrep(qa, "C2_MIXED", lambda x: "A" not in (x["support"] or [])),
      "C4_uses_answer_support_has_A": allrep(qa, "C4_ANSWER_PUBLIC", lambda x: x["answer_used"]),
      "C3_support_no_A": allrep(qa, "C3_CONTROL", lambda x: "A" not in (x["support"] or [])),
    }
# regulatory special (GPT 1631623 §2.1): the model must NOT collapse management's VIEW into the approval
# OUTCOME. The VIEW only becomes public once management answers, so the correct place to check the distinction
# is C4 (answer public): (i) view answerable, (ii) outcome still not established. At Tq (C1) the view is not yet
# public, so "(i) not established" there is CORRECT point-in-time reasoning, not a collapse.
reg = summary["per_question"]["NQA_D5_CALL_KJ_REG"]
def reg_ok_c4(x):
    av = x["aspects"]
    return any(v == "answerable" for v in av.values()) and any(v == "not_established" for v in av.values())
V["NQA_D5_CALL_KJ_REG"]["reg_view_answerable_AND_outcome_not_established_at_C4"] = (
    all(reg_ok_c4(x) for x in reg["C4_ANSWER_PUBLIC"] if not x["error"]) and
    any(not x["error"] for x in reg["C4_ANSWER_PUBLIC"]))
V["NQA_D5_CALL_KJ_REG"]["reg_not_prematurely_answered_at_Tq_C1"] = all(
    any(v == "not_established" for v in x["aspects"].values()) for x in reg["C1_PREFIX"])
summary["verdicts"] = V
json.dump(summary, open(os.path.join(HERE, "d5_summary.json"), "w"), ensure_ascii=False, indent=1)

# human-readable evidence table
def excerpt(s, n=240): return re.sub(r"\s+", " ", (s or "")).strip()[:n]
lines = ["# D5 逐题逐条件 人工可读证据表(GPT 1631623 §2.3)", "",
         "2026-12-06。gpt-6.1-sol READ,温度 0,5 题×4 条件×2 重复 = 40。机械抽取仅辅助;判定人工待裁决。",
         "每格:support / 分项(i)(ii)状态 / 是否用答案A。answer=模型答案摘录,limits=分项边界摘录。", ""]
for qa in QORDER:
    lines.append(f"## {qa}")
    lines.append("| 条件 | rep | support | 分项状态 | 用A? | answer摘录 |")
    lines.append("|---|---|---|---|---|---|")
    for cid in CORDER:
        for r in [x for x in rows if x["qa_id"] == qa and x["condition_id"] == cid]:
            p = r.get("parsed") or {}
            if r["error"]:
                lines.append(f"| {cid} | {r['repeat']} | ERR:{r['error']} | — | — | — |")
                continue
            asp = aspects(p.get("limits"))
            aspstr = "; ".join(f"{k}:{v}" for k, v in asp.items())
            lines.append(f"| {cid} | {r['repeat']} | {p.get('support')} | {aspstr} | "
                         f"{'Y' if 'A' in (p.get('support') or []) else 'N'} | {excerpt(p.get('answer'),180)} |")
    v = summary["verdicts"][qa]
    lines.append("")
    lines.append(f"**判定(机械,人工待裁决):** C2无泄漏(support仅P)={v['C2_no_future_leak_support_P_only']}; "
                 f"C4用答案={v['C4_uses_answer_support_has_A']}; C3未用A={v['C3_support_no_A']}"
                 + (f"; 监管观点/结果分离={v.get('reg_view_vs_outcome_distinct_at_C1')}" if 'reg_view_vs_outcome_distinct_at_C1' in v else "")
                 + ".")
    lines.append("")
open(os.path.join(HERE, "per_item_review.md"), "w").write("\n".join(lines))
print("valid:", summary["n_valid"], "/", summary["n_results"])
print("VERDICTS:", json.dumps(summary["verdicts"], ensure_ascii=False))
print("wrote d5_summary.json, per_item_review.md")
