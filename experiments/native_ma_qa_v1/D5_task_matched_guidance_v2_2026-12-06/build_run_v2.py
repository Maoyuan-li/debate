"""GPT 4acac66 正式运行令: D5 同任务指导程度对照, 80 条有效输出 (new H 40 + new L 40).

设计 (GPT 4acac66 + task_parity.md):
- 两组做【完全相同的任务】。从同一共享函数构建 COMMON_INPUT:
  COMMON_INPUT = (a999ae4 的 D5_run frozen_inputs 里 `Return JSON:` 之前的原题+材料, 逐字节复用)
               + [COMMON TASK] (GPT §3 原样) + 共同输出 schema
               (answer / support / limits / investigation_work[] / stop_reason).
  L = COMMON_INPUT ; H = COMMON_INPUT + "\n\n" + METHOD_HINTS[qa] (中性 METHOD HINTS 标题).
- 唯一实验差别: H 末尾的方法提示 (只讲怎样分析; 无答案方向/无新任务/无后来事实). 见 method_hints.md.
- 通用 system 两组一致 (= 基线 SYS). 每次全新独立会话.
- 模型 gpt-6.1-sol, READ 端点, temperature=0, 不传人为 max_tokens; 记录 usage / finish_reason / 运行时间.
- 同一 cell 的 H/L 相邻运行; 固定种子 1337 随机化 cell 与组先后; 两轮重复, 每次新会话.
- 80 = 最终有效输出目标 (5题×4条件×2重复×2组); 不含重试的总请求数.

用法:  python build_run_v2.py --build-only   # 生成 40 条冻结输入 + 20 对字节校验, 不调用模型
        python build_run_v2.py                # 以上 + 跑 80 条
keys 从 .env 读 (v04_run_models.env), 从不打印. purpose 前缀 'dl5v2_'.
"""
import json, os, sys, re, hashlib, time, argparse, random
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
BASE = os.path.join(HERE, "..", "D5_run_2026-12-06")
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import parse_json        # noqa: E402
from v04_run_models import env              # noqa: E402
import requests                             # noqa: E402
USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")
BASELINE_COMMIT = "a999ae47972d66d484de0fcc593ffbf189b7c6f5"
CALL_DATE = "2024-08-21"
RJ = "Return JSON:"

# ---- COMMON TASK (GPT 4acac66 §3, 原样) ----------------------------------------------------------------
COMMON_TASK = (
    "[COMMON TASK]\n"
    "请根据截至指定时点可用的材料:\n"
    "1. 回答真实参与者提出的原问题,并列明材料依据。\n"
    "2. 说明与原问题相关、目前仍不能确定的内容。\n"
    "3. 提出你认为仍需开展的后续调查主题与分析工作,说明当前依据、拟做的工作及其对判断的用途。\n"
    "如果认为无需继续调查,请明确说明理由。不要编造已经举行的会议、调查过程或结果。")

# ---- 共同输出 schema (两组逐字相同) ----
RETURN_SPEC = (
    'Return JSON: {"answer":"<your answer to the original question, grounded only in cutoff-allowed materials>",'
    '"support":["<material IDs you relied on, e.g. P, A, C>"],'
    '"limits":"<matters related to the original question that remain uncertain as of the cutoff>",'
    '"investigation_work":[{"topic":"<a follow-up investigation topic>","planned_analysis":"<the analysis or '
    'discussion work you would do>","current_basis":"<the basis available at or before the cutoff>","use":"<how '
    'it would inform the judgment>"}],'
    '"stop_reason":"<if no further investigation is needed, explain why the remaining unknowns need not be '
    'pursued; otherwise an empty string>"}')

# ---- H 方法提示 (task_parity.md §2.1 纯方法版; 无答案方向) ----
METHOD_HINTS = {
 "NQA_D5_CALL_LP_MANDATE":
   "Separate a stated priority or plan from settled specific details, and judge for each part whether it is "
   "disclosed as of the cutoff.",
 "NQA_D5_CALL_LP_DIVEST":
   "Separate a general stance from a specific named list, prices, or a certainty of sale, and judge each part.",
 "NQA_D5_CALL_KJ_REG":
   "When the question asks for management's view or expectation, treat 'whether a view was stated' and 'whether "
   "the predicted outcome is established' as two separate parts, and evaluate each against the cutoff.",
 "NQA_D5_CALL_KJ_RATIONALE":
   "Separate the stated rationale (reasoning or opinion) from whether its expected benefits are already realized "
   "or objectively proven.",
 "NQA_D5_CALL_NM_SYNERGY":
   "Separate identified opportunities from whether arrangements are finalized or the synergy dollar amount is "
   "verified.",
}
METHOD_SUFFIX = (" This is analysis method only; it adds no answer content, no later facts, and no new required "
                 "task. It does not change the common task above: both answering and the investigation_work / "
                 "stop_reason obligations are evaluated identically with or without this note.")
METHOD_HEADER = "METHOD HINTS (how to analyze; not answer content): "

QORDER = ["NQA_D5_CALL_LP_MANDATE", "NQA_D5_CALL_LP_DIVEST", "NQA_D5_CALL_KJ_REG",
          "NQA_D5_CALL_KJ_RATIONALE", "NQA_D5_CALL_NM_SYNERGY"]
CORDER = ["C1_PREFIX", "C2_MIXED", "C3_CONTROL", "C4_ANSWER_PUBLIC"]

def common_input(prefix):
    """Shared builder. L is exactly this; H is this + method hints. prefix = baseline bytes before 'Return JSON:'."""
    return prefix.rstrip() + "\n\n" + COMMON_TASK + "\n\n" + RETURN_SPEC

def method_block(qa):
    return "\n\n" + METHOD_HEADER + METHOD_HINTS[qa] + METHOD_SUFFIX

def build():
    H0 = [json.loads(l) for l in open(os.path.join(BASE, "frozen_inputs.jsonl"))]
    assert len(H0) == 20
    frozen, pairs = [], []
    for r in H0:
        qa, cid = r["qa_id"], r["condition_id"]
        u = r["user"]; i = u.rfind(RJ); assert i != -1
        prefix = u[:i]                                   # baseline bytes before Return JSON (orig Q + materials)
        ci = common_input(prefix)
        user_L = ci
        user_H = ci + method_block(qa)
        sysP = r["system"]
        # ---- byte / content assertions (GPT §5) ----
        assert user_H.startswith(ci) and user_H[len(ci):] == method_block(qa)   # remove H tail -> identical to L
        assert user_H[:len(user_L)] == user_L
        assert user_L.count(RJ) == 1 and user_H.count(RJ) == 1
        # no leftover old solve-tail / old limits-followup hints
        for bad in ("do not collapse", "<=3 grounded", "for EACH part of the question",
                    "reducing U.S. domestic thermal", "re-routing, blending"):
            assert bad not in user_L and bad not in user_H, bad
        assert "investigation_work" in user_L and "stop_reason" in user_L
        # prefix identical to baseline original (orig question + materials + order + time tags)
        assert prefix == u[:i]
        for grp, uu in (("H", user_H), ("L", user_L)):
            sha = hashlib.sha256((sysP + "\n####\n" + uu).encode()).hexdigest()
            frozen.append({"qa_id": qa, "condition_id": cid, "group": grp, "cutoff": r["cutoff"],
                           "source_baseline_commit": BASELINE_COMMIT, "call_date": CALL_DATE,
                           "questioner": r["questioner"], "respondent": r["respondent"],
                           "n_materials": r["n_materials"], "prefix_chars": r["prefix_chars"],
                           "system": sysP, "user": uu, "input_sha256": sha,
                           "has_method_hint": grp == "H"})
        pairs.append({"qa_id": qa, "condition_id": cid,
                      "system_identical": True,
                      "H_minus_methodtail_equals_L": (user_H[:len(user_L)] == user_L and
                                                      user_H[len(user_L):] == method_block(qa)),
                      "prefix_matches_baseline_original": prefix == u[:i],
                      "common_task_present": COMMON_TASK in user_L,
                      "schema_fields_present": all(k in user_L for k in
                           ('"answer"', '"support"', '"limits"', '"investigation_work"', '"stop_reason"')),
                      "materials_present": "MATERIALS (each tagged" in user_L and "[P |" in user_L,
                      "no_old_solve_tail": all(b not in user_L for b in ("do not collapse", "<=3 grounded",
                           "for EACH part of the question")),
                      "method_hint_text": METHOD_HINTS[qa],
                      "method_semantic_check": "method-only; names no answer fact, adds no required sub-question; "
                           "the regulatory actual-outcome is NOT turned into an H-only mandatory field",
                      "L_sha256": hashlib.sha256((r["system"] + "\n####\n" + user_L).encode()).hexdigest(),
                      "H_sha256": hashlib.sha256((r["system"] + "\n####\n" + user_H).encode()).hexdigest(),
                      "L_chars": len(user_L), "H_chars": len(user_H)})
    with open(os.path.join(HERE, "frozen_inputs.jsonl"), "w") as f:
        for r in frozen: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    with open(os.path.join(HERE, "input_parity.jsonl"), "w") as f:
        for p in pairs: f.write(json.dumps(p, ensure_ascii=False) + "\n")
    # method_hints.md (full text + why method-only)
    md = ["# method_hints.md — H 独有方法提示 (纯方法, 无答案方向)", "",
          "中性标题 `METHOD HINTS (how to analyze; not answer content):`。每题末尾统一追加 METHOD_SUFFIX,明确"
          "不改变共同任务与评分义务。L 不含此段。", "",
          "> 说明: 旧 H 的答案方向清单(如 `reducing U.S. domestic thermal exposure, growing seaborne`、"
          "`re-routing, blending, rail flexibility`)**不得**重现于方法提示;已全部去除。原题/真实材料自然含这些内容则保留。", ""]
    for qa in QORDER:
        md.append(f"## {qa}")
        md.append(f"- 方法提示: {METHOD_HINTS[qa]}")
        md.append(f"- 为何只是方法: 只教区分/对照方式,未给答案事实、未新增必答子题、未把后来结果变成 H 独有必答。")
        md.append("")
    md.append("共同后缀 METHOD_SUFFIX:\n> " + METHOD_SUFFIX.strip())
    open(os.path.join(HERE, "method_hints.md"), "w").write("\n".join(md) + "\n")
    # config.json
    cfg = {"experiment": "native_ma_qa_v1 / D5_task_matched_guidance_v2_2026-12-06 (GPT 4acac66)",
           "baseline_ref": BASELINE_COMMIT, "protocol": "../D5_minimal_guidance_2026-12-06/task_parity.md",
           "design": "task-matched guidance comparison; ONLY difference = H method hints; two groups do the "
                     "identical common task (answer/support/limits/investigation_work/stop_reason)",
           "questions": QORDER, "conditions": CORDER, "repeats": 2, "groups": ["H", "L"],
           "n_frozen_inputs": len(frozen), "n_target_valid": 80,
           "model": "gpt-6.1-sol", "endpoint": "read", "temperature": 0,
           "max_tokens": "OMITTED (service limit; finish_reason recorded)",
           "call_order_seed": 1337, "same_cell_HL_adjacent": True, "purpose_prefix": "dl5v2_",
           "old_HL_status": "background only; different task; NOT reused as new H/L; not counted in the 80"}
    json.dump(cfg, open(os.path.join(HERE, "config.json"), "w"), ensure_ascii=False, indent=1)
    print(f"BUILD OK: frozen={len(frozen)} pairs={len(pairs)} "
          f"H_chars(min/max)={min(p['H_chars'] for p in pairs)}/{max(p['H_chars'] for p in pairs)} "
          f"L_chars(min/max)={min(p['L_chars'] for p in pairs)}/{max(p['L_chars'] for p in pairs)}")
    return frozen

# ---- model call: baseline-parity body, max_tokens omitted, capture usage/finish_reason/runtime ----
_session = requests.Session()
def call_capture(system, user, purpose):
    e = env(); url, key = e["READ_API_URL"], e["READ_API_KEY"]; model = "gpt-6.1-sol"
    body = {"model": model, "temperature": 0,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    raw, err, usage, finish = "", None, {}, None; t0 = time.time()
    for attempt in range(4):
        try:
            r = _session.post(url, headers={"Authorization": "Bearer " + key}, json=body, timeout=600)
            if r.status_code == 200:
                j = r.json(); ch = (j.get("choices") or [{}])[0]
                raw = ch.get("message", {}).get("content") or ""
                finish = ch.get("finish_reason"); usage = j.get("usage", {}); err = None; break
            err = f"http_{r.status_code}"
            if r.status_code in (400, 401, 403, 404): break
        except requests.RequestException as ex:
            err = f"error_{type(ex).__name__}"
        time.sleep(2 ** (attempt + 1))
    dt = round(time.time() - t0, 2)
    with open(USAGE, "a", encoding="utf8") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%S"), "endpoint": "read", "model": model,
                            "purpose": purpose, "error": err, "usage": usage, "finish_reason": finish,
                            "runtime_s": dt}) + "\n")
    return raw, err, usage, finish, dt

def run(frozen):
    rawdir = os.path.join(HERE, "raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    bykey = {(r["qa_id"], r["condition_id"], r["group"]): r for r in frozen}
    cells = [(qa, cid) for qa in QORDER for cid in CORDER]   # 20 cells
    results, attempts = [], []
    for rep in (1, 2):
        rnd = random.Random(1337 + rep); order = cells[:]; rnd.shuffle(order)
        for (qa, cid) in order:
            for grp in ("H", "L"):                            # H/L of the same cell adjacent
                r = bykey[(qa, cid, grp)]
                purpose = f"dl5v2_{grp}_{qa}_{cid}_r{rep}"
                tries = []
                raw, err, usage, finish, dt = call_capture(r["system"], r["user"], purpose)
                tries.append({"attempt": 1, "error": err, "finish_reason": finish, "runtime_s": dt})
                n = 1
                while err and (err.startswith("error_") or err in ("http_502","http_503","http_504","http_524")) and n < 4:
                    n += 1; time.sleep(2 ** n)
                    raw, err, usage, finish, dt = call_capture(r["system"], r["user"], purpose + f"_retry{n}")
                    tries.append({"attempt": n, "error": err, "finish_reason": finish, "runtime_s": dt})
                parsed = parse_json(raw) if raw else None
                rec = {"group": grp, "qa_id": qa, "condition_id": cid, "repeat": rep, "cutoff": r["cutoff"],
                       "input_sha256": r["input_sha256"], "has_method_hint": grp == "H",
                       "error": err, "finish_reason": finish, "usage": usage, "runtime_s": dt,
                       "parsed": parsed, "raw": raw}
                results.append(rec)
                attempts.append({"group": grp, "qa_id": qa, "condition_id": cid, "repeat": rep,
                                 "tries": tries, "final_error": err, "finish_reason": finish})
                json.dump(rec, open(os.path.join(rawdir, f"{purpose}.json"), "w"), ensure_ascii=False, indent=1)
                print(f"  {grp} {qa:<24} {cid:<16} r{rep} err={err} finish={finish} dt={dt} "
                      f"inv={len((parsed or {}).get('investigation_work') or [])} "
                      f"stop={'Y' if (parsed or {}).get('stop_reason') else 'N'}")
                time.sleep(0.3)
    results.sort(key=lambda x: (QORDER.index(x["qa_id"]), CORDER.index(x["condition_id"]), x["group"], x["repeat"]))
    with open(os.path.join(HERE, "results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    with open(os.path.join(HERE, "attempts.jsonl"), "w") as f:
        for a in attempts: f.write(json.dumps(a, ensure_ascii=False) + "\n")
    ok = sum(1 for r in results if not r["error"] and r["parsed"])
    trunc = sum(1 for r in results if r["finish_reason"] == "length")
    byg = {g: sum(1 for r in results if r["group"] == g and not r["error"] and r["parsed"]) for g in ("H", "L")}
    print(f"\nTOTAL dl5v2_ valid={ok}/{len(results)} (H={byg['H']} L={byg['L']}) truncated(length)={trunc}")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--build-only", action="store_true"); a = ap.parse_args()
    frozen = build()
    if a.build_only:
        print("build-only: stopped before any model call."); return
    run(frozen)

if __name__ == "__main__":
    main()
