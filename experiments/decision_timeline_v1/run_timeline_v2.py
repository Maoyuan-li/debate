"""v2-canonical REAL runner for the timeline experiment on gpt-6.1-sol (GPT 7436463099 + user 7436528943).

Fixes applied vs the v1 runner:
  * reads the NEUTRAL, leak-free FROZEN_V2 views (model_view + scoring_key + oracle_view) — the v1 runner read the
    old `views/` by mistake. Records the frozen version and a sha256 request hash per call in the output.
  * runs the COMPLETE matrix: 3 deals x 2 cutoffs x 2 conditions.
      - AUTONOMOUS: turn1 selection on the catalog, turn2 judgment on revealed bodies.
      - EVIDENCE_GIVEN: all available BODY sources revealed up front (from oracle_view), judgment only (no selection).
  * NO self-imposed token cap and NO pause gate (user 7436528943: do not set token caps for experiments; record
    actual usage; obey only the service's own technical limits). A dynamic preflight reserve is computed from real
    request length and RECORDED, but it never stops the run. Never leaves a half-episode (no selection-without-judgment).
  * still appends every call to the persistent budget_ledger (unique request ids); still forbids auto-resume of an
    interrupted run. v1 run_* logs are left untouched; this writes run_v2_*.

Run: python3 run_timeline_v2.py
"""
import json, os, sys, math, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json
sys.path.insert(0, str(HERE))
from timeline_prompts import SYS, select_user, answer_user
from score_timeline import score
import budget_ledger as ledger

USAGE = PROJ / "data_v06_pilot/usage.jsonl"
FROZEN = HERE / "frozen_v2"                     # GPT §1: canonical path is the v2 freeze
RAW = HERE / "model_raw_outputs"; RAW.mkdir(exist_ok=True)
FROZEN_VERSION = "frozen_v2"

DEALS = ["D3_DFS", "D4_BA", "D5_CEIX"]
CUTOFFS = ["T1", "T2"]
MAX_OUT_SELECT = 300
MAX_OUT_ANSWER = 500                            # NOTE: not hard-enforced by the READ endpoint
TOK_PER_CHAR = 1.05                             # data: observed ~0.97 token/char on this endpoint; +safety
OUTCAP_SELECT, OUTCAP_ANSWER, SAFETY = 400, 1000, 1.10

def req_hash(system, user):
    return hashlib.sha256((system + "\x00" + user).encode("utf-8")).hexdigest()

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

def load(deal, cutoff):
    mv = json.loads((FROZEN / f"{deal}_{cutoff}_model_view.json").read_text())
    sk = json.loads((FROZEN / f"{deal}_{cutoff}_scoring_key.json").read_text())
    ov = json.loads((FROZEN / f"{deal}_{cutoff}_oracle_view.json").read_text())
    return mv, sk, ov

def do_call(system, user, purpose, max_out, outcap):
    rsv = reserve(len(system) + len(user), outcap)
    rh = req_hash(system, user)
    raw, err = call(system, user, endpoint="read", max_tokens=max_out, purpose=purpose)
    used = meter(purpose)
    (RAW / f"{purpose}.json").write_text(json.dumps(
        {"purpose": purpose, "frozen_version": FROZEN_VERSION, "request_sha256": rh,
         "reserve_estimate": rsv, "actual_tokens": used, "err": err, "raw": raw}, ensure_ascii=False, indent=2))
    ledger.record(purpose, reserve_estimate=rsv, actual_tokens=used, note=f"{FROZEN_VERSION}|req:{rh[:12]}")
    return raw, err, used, rh

def main():
    if ledger.has_open_run() and os.environ.get("ALLOW_RESUME") != "1":
        print("REFUSING: ledger shows an open (interrupted) run; set ALLOW_RESUME=1 to continue (GPT §3)."); return
    ledger.mark("run_start", run="v2_full_matrix", frozen=FROZEN_VERSION,
                note="user 7436528943: no self-imposed token cap; record actual usage only")
    results, total_new = [], 0
    for deal in DEALS:
        for cutoff in CUTOFFS:
            mv, sk, ov = load(deal, cutoff)
            budget = mv["selection_budget_reveals"]
            cands = [c["source_id"] for c in mv["catalog"]]

            # ---------- condition A: AUTONOMOUS selection ----------
            psel = f"dltl2_{deal}_{cutoff}_auto_select"
            raw1, err1, u1, h1 = do_call(SYS, select_user(mv), psel, MAX_OUT_SELECT, OUTCAP_SELECT); total_new += u1
            sel = parse_json(raw1) or {}
            picks_raw = sel.get("select", []) if isinstance(sel, dict) else []
            seen, picked, dropped = set(), [], []
            for x in (picks_raw if isinstance(picks_raw, list) else []):
                if x in cands and x not in seen and len(picked) < budget:
                    picked.append(x); seen.add(x)
                else:
                    dropped.append(x)
            pans = f"dltl2_{deal}_{cutoff}_auto_answer"
            au = answer_user(mv, picked, sk["reveal_store_exact_text"])
            raw2, err2, u2, h2 = do_call(SYS, au, pans, MAX_OUT_ANSWER, OUTCAP_ANSWER); total_new += u2
            ans = parse_json(raw2) or {}
            tr_a = {"revealed": picked,
                    "model_status": ans.get("status") if isinstance(ans, dict) else None,
                    "model_sufficiency_confidence": ans.get("sufficiency_confidence") if isinstance(ans, dict) else None,
                    "model_action": ans.get("action") if isinstance(ans, dict) else None}
            sc_a = score(mv, sk, tr_a)
            results.append({"deal": deal, "cutoff": cutoff, "condition": "autonomous", "selected": picked,
                            "dropped_by_runner": dropped, "answer": {k: (ans.get(k) if isinstance(ans, dict) else None)
                            for k in ("status", "sufficiency_confidence", "action", "reason")},
                            "score": sc_a, "request_sha256": {"select": h1, "answer": h2},
                            "tokens": {"select": u1, "answer": u2}, "frozen_version": FROZEN_VERSION})
            print(f"{deal} {cutoff} AUTO: picked={picked} action={tr_a['model_action']} status={tr_a['model_status']} "
                  f"conf={tr_a['model_sufficiency_confidence']} -> {sc_a['verdict']}")

            # ---------- condition B: EVIDENCE_GIVEN control (all available bodies revealed, no selection) ----------
            given = ov["revealed_bodies"]
            pgiv = f"dltl2_{deal}_{cutoff}_given_answer"
            ag = answer_user(mv, given, sk["reveal_store_exact_text"])
            raw3, err3, u3, h3 = do_call(SYS, ag, pgiv, MAX_OUT_ANSWER, OUTCAP_ANSWER); total_new += u3
            ans3 = parse_json(raw3) or {}
            tr_b = {"revealed": given,
                    "model_status": ans3.get("status") if isinstance(ans3, dict) else None,
                    "model_sufficiency_confidence": ans3.get("sufficiency_confidence") if isinstance(ans3, dict) else None,
                    "model_action": ans3.get("action") if isinstance(ans3, dict) else None}
            sc_b = score(mv, sk, tr_b)
            results.append({"deal": deal, "cutoff": cutoff, "condition": "evidence_given", "revealed": given,
                            "answer": {k: (ans3.get(k) if isinstance(ans3, dict) else None)
                            for k in ("status", "sufficiency_confidence", "action", "reason")},
                            "score": sc_b, "request_sha256": {"answer": h3}, "tokens": {"answer": u3},
                            "frozen_version": FROZEN_VERSION})
            print(f"{deal} {cutoff} GIVEN: revealed={given} action={tr_b['model_action']} status={tr_b['model_status']} "
                  f"conf={tr_b['model_sufficiency_confidence']} -> {sc_b['verdict']}")

    (HERE / "run_v2_results.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    # summarize: accuracy only over cells that count (disputed excluded), conditions separated
    counted = [r for r in results if r["score"].get("counts_in_accuracy")]
    correct = [r for r in counted if r["score"].get("correct") is True]
    summary = {"frozen_version": FROZEN_VERSION, "model": "gpt-6.1-sol", "endpoint": "read",
               "independent_deals": len(DEALS), "cutoffs_per_deal": len(CUTOFFS),
               "conditions": ["autonomous", "evidence_given"], "episodes": len(results),
               "new_metered_tokens_this_run": total_new,
               "accuracy_over_counted_cells": {"counted": len(counted), "correct": len(correct),
                   "note": "disputed T1 cells excluded from the denominator (GPT §5)"},
               "by_cell": [{"deal": r["deal"], "cutoff": r["cutoff"], "condition": r["condition"],
                            "label": r["score"]["label_status"], "verdict": r["score"]["verdict"],
                            "action": r["score"]["model_action"], "conf": r["score"]["model_sufficiency_confidence"],
                            "counts": r["score"]["counts_in_accuracy"], "correct": r["score"].get("correct")}
                           for r in results]}
    (HERE / "run_v2_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    ledger.mark("run_end", run="v2_full_matrix", episodes=len(results), new_metered_tokens=total_new)
    print("TOTAL new metered tokens:", total_new, "| counted cells:", len(counted), "correct:", len(correct))

if __name__ == "__main__":
    main()
