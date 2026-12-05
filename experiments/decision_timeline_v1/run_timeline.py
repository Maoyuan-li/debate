"""REAL runner for the timeline experiment on gpt-6.1-sol (GPT 5c4623d §6).

Runs ONE deal's T1/T2 AUTONOMOUS-SELECTION pair (default D3_DFS) within the EXISTING gpt-6.1-sol authorization and
the shared decision envelope. dltl_ purpose tags. Does NOT expand budget or change model.

Strict preflight (GPT §6): the reserve is computed from the ACTUAL serialized prompt strings (chars/4) plus a
completion cap and a safety factor, assuming the worst-case turn-2 reveal (all available bodies up to budget). If the
strict upper bound exceeds the spendable balance, the runner prints the exact shortfall and does NOT call the model.

Validity (GPT §4/§1): turn 1 sends ONLY the model_view catalog descriptions; the runner reveals ONLY the selected
bodies in turn 2; gold/status/unselected bodies never enter the model context; hard cap at BUDGET reveals.

Outputs: model_raw_outputs/dltl_*.json, run_results.jsonl, run_summary.json.
Run: python3 run_timeline.py          (optionally: DEAL=D3_DFS REPLICATES=1 python3 run_timeline.py)
"""
import json, os, sys, math
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json          # logs usage to data_v06_pilot/usage.jsonl
sys.path.insert(0, str(HERE))
from timeline_prompts import SYS, select_user, answer_user
from score_timeline import score
import budget_ledger as ledger

USAGE = PROJ / "data_v06_pilot/usage.jsonl"
V = HERE / "views"
RAW = HERE / "model_raw_outputs"; RAW.mkdir(exist_ok=True)

DEAL = os.environ.get("DEAL", "D3_DFS")
CUTOFFS = ["T1", "T2"]
REPLICATES = int(os.environ.get("REPLICATES", "1"))   # one real pair; temperature 0 -> 1 replicate is informative
MAX_OUT_SELECT = 300
MAX_OUT_ANSWER = 500         # NOTE: not hard-enforced on the READ endpoint (v1 saw completion=908 with cap=500)
# GPT audit §3: chars/4 badly under-estimated real prompt_tokens (T2-select est 960 vs actual 2193). This endpoint
# tokenizes at ~1 token/char for these prompts, so the reserve now uses TOK_PER_CHAR. The reserve is still an
# ESTIMATE, not a guaranteed bound; the runtime guard on ACTUAL metered tokens plus fail-stop is what protects spend.
TOK_PER_CHAR = 1.05         # data: observed prompt_tokens/len ~0.97 (1881/1938) on the READ endpoint; +safety
OUTCAP_SELECT = 400         # observed select completion <=312; +margin
OUTCAP_ANSWER = 1000        # observed answer completion <=908; +margin
SAFETY = 1.10
SPENDABLE_BALANCE = 7862    # shared decision envelope remaining, per this round's accounting (8,500 R1/R3 holds reserved)
SELF_CAP_NEW = 7000         # self-imposed cap on NEW metered tokens, kept under the spendable balance

def reserve(prompt_chars, outcap):
    return math.ceil((prompt_chars * TOK_PER_CHAR + outcap) * SAFETY)

def meter(purpose):
    last = 0
    if USAGE.exists():
        for l in USAGE.open(encoding="utf8"):
            l = l.strip()
            if not l:
                continue
            try:
                d = json.loads(l)
            except Exception:
                continue
            if d.get("purpose") == purpose:
                last = (d.get("usage") or {}).get("total_tokens") or 0
    return last

def load_views(cutoff):
    mv = json.loads((V / f"{DEAL}_{cutoff}_model_view.json").read_text())
    sk = json.loads((V / f"{DEAL}_{cutoff}_scoring_key.json").read_text())
    return mv, sk

def worst_case_answer_prompt(mv, sk):
    budget = mv["selection_budget_reveals"]
    body_ids = [c["source_id"] for c in mv["catalog"] if c["source_id"].endswith(":BODY")][:budget]
    return answer_user(mv, body_ids, sk["reveal_store_exact_text"])

def preflight():
    items = []
    for cutoff in CUTOFFS:
        mv, sk = load_views(cutoff)
        s = select_user(mv)
        a = worst_case_answer_prompt(mv, sk)
        items.append((f"{cutoff}:select", reserve(len(SYS) + len(s), OUTCAP_SELECT)))
        items.append((f"{cutoff}:answer", reserve(len(SYS) + len(a), OUTCAP_ANSWER)))
    per_rep = sum(r for _, r in items)
    strict_ub = per_rep * REPLICATES
    info = {"deal": DEAL, "cutoffs": CUTOFFS, "replicates": REPLICATES,
            "per_call_reserve": {k: v for k, v in items}, "strict_upper_bound": strict_ub,
            "self_cap_new": SELF_CAP_NEW, "spendable_balance": SPENDABLE_BALANCE,
            "fits": strict_ub <= min(SELF_CAP_NEW, SPENDABLE_BALANCE)}
    return info

def main():
    # GPT audit: paid calls are PAUSED pending the user's separate explicit approval. This runner refuses to spend
    # unless a human sets RUN_PAID=1 in the environment. (Guardrail: no model budget is used on an automatic run.)
    if os.environ.get("RUN_PAID") != "1":
        print("PAUSED: paid model calls require explicit user authorization. Set RUN_PAID=1 to run. "
              "Not calling the model; see budget_ledger.jsonl for the spend record.")
        return
    # GPT audit §3: NO AUTO-RESUME. If the ledger shows an unfinished run, refuse unless a human sets ALLOW_RESUME=1.
    if ledger.has_open_run() and os.environ.get("ALLOW_RESUME") != "1":
        print("REFUSING: ledger shows an open (interrupted) run. Auto-resume is forbidden (GPT §3). "
              "A human must review budget_ledger.jsonl and set ALLOW_RESUME=1 to continue.")
        return
    pf = preflight()
    print("preflight:", json.dumps(pf, ensure_ascii=False))
    if not pf["fits"]:
        short = pf["strict_upper_bound"] - min(SELF_CAP_NEW, SPENDABLE_BALANCE)
        print(f"SHORTFALL {short} tokens; NOT running.")
        (HERE / "run_summary.json").write_text(json.dumps(
            {"preflight": pf, "executed": False, "shortfall_tokens": short}, ensure_ascii=False, indent=2))
        return

    new_metered = 0
    results = []
    for rep in range(REPLICATES):
        for cutoff in CUTOFFS:
            mv, sk = load_views(cutoff)
            budget = mv["selection_budget_reveals"]
            cands = [c["source_id"] for c in mv["catalog"]]
            # ---- turn 1: autonomous selection ----
            if new_metered + reserve(len(SYS) + len(select_user(mv)), OUTCAP_SELECT) > SELF_CAP_NEW:
                print("budget guard: stop before select", cutoff, rep); break
            psel = f"dltl_{DEAL}_{cutoff}_select_rep{rep}"
            rsv_sel = reserve(len(SYS) + len(select_user(mv)), OUTCAP_SELECT)
            raw1, err1 = call(SYS, select_user(mv), endpoint="read", max_tokens=MAX_OUT_SELECT, purpose=psel)
            m1 = meter(psel); new_metered += m1
            ledger.record(psel, reserve_estimate=rsv_sel, actual_tokens=m1)
            (RAW / f"{psel}.json").write_text(json.dumps({"purpose": psel, "err": err1, "raw": raw1}, ensure_ascii=False, indent=2))
            sel = parse_json(raw1) or {}
            picked_raw = sel.get("select", []) if isinstance(sel, dict) else []
            seen, picked, dropped = set(), [], []
            for x in (picked_raw if isinstance(picked_raw, list) else []):
                if x in cands and x not in seen and len(picked) < budget:
                    picked.append(x); seen.add(x)
                else:
                    dropped.append(x)
            # ---- turn 2: judge on revealed bodies only ----
            if new_metered + reserve(len(SYS) + len(worst_case_answer_prompt(mv, sk)), OUTCAP_ANSWER) > SELF_CAP_NEW:
                print("budget guard: stop before answer", cutoff, rep); break
            pans = f"dltl_{DEAL}_{cutoff}_answer_rep{rep}"
            au = answer_user(mv, picked, sk["reveal_store_exact_text"])
            rsv_ans = reserve(len(SYS) + len(au), OUTCAP_ANSWER)
            raw2, err2 = call(SYS, au, endpoint="read", max_tokens=MAX_OUT_ANSWER, purpose=pans)
            m2 = meter(pans); new_metered += m2
            ledger.record(pans, reserve_estimate=rsv_ans, actual_tokens=m2)
            (RAW / f"{pans}.json").write_text(json.dumps({"purpose": pans, "err": err2, "raw": raw2}, ensure_ascii=False, indent=2))
            ans = parse_json(raw2) or {}
            trace = {"revealed": picked,
                     "model_status": ans.get("status") if isinstance(ans, dict) else None,
                     "model_sufficiency_confidence": ans.get("sufficiency_confidence") if isinstance(ans, dict) else None,
                     "model_action": ans.get("action") if isinstance(ans, dict) else None}
            sc = score(mv, sk, trace)
            results.append({"replicate": rep, "cutoff": cutoff, "selected": picked, "dropped_by_runner": dropped,
                            "answer": {k: (ans.get(k) if isinstance(ans, dict) else None)
                                       for k in ("status", "sufficiency_confidence", "action", "reason")},
                            "score": sc, "err_turn1": err1, "err_turn2": err2})
            print(f"rep{rep} {cutoff}: picked={picked} action={trace['model_action']} "
                  f"status={trace['model_status']} conf={trace['model_sufficiency_confidence']} -> {sc['verdict']}")

    (HERE / "run_results.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    summary = {"preflight": pf, "executed": True, "model": "gpt-6.1-sol", "endpoint": "read",
               "deal": DEAL, "episodes_run": len(results), "new_metered_tokens": new_metered,
               "spendable_balance_before": SPENDABLE_BALANCE,
               "spendable_balance_after": SPENDABLE_BALANCE - new_metered,
               "per_episode": [{"cutoff": r["cutoff"], "label": r["score"]["label_status"],
                                "verdict": r["score"]["verdict"], "model_action": r["score"]["model_action"],
                                "model_conf": r["score"]["model_sufficiency_confidence"],
                                "counts_in_accuracy": r["score"]["counts_in_accuracy"]} for r in results],
               "interpretation_caveat": "ONE deal, T1/T2 paired -> 1 independent case across 2 cutoffs; not an "
                   "independent-case count of 2. T1 label is unresolved_disputed and excluded from accuracy (GPT §5)."}
    (HERE / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("new_metered_tokens:", new_metered, "| balance_after:", SPENDABLE_BALANCE - new_metered)

if __name__ == "__main__":
    main()
