"""REAL run of the D3 active-evidence-selection episode on gpt-6.1-sol (GPT comment 7435073903). Uses the EXISTING
authorization and the shared 200k decision envelope (dlsel_ purpose tags); does NOT expand budget or change model.

Validity guarantee (GPT §1): turn 1 sends ONLY the model-visible projection (decision step, rule, the two
propositions, date, catalog DESCRIPTIONS). The model picks up to the budget; the runner reveals ONLY the selected
bodies in turn 2. Gold, oracle, and unselected/hidden bodies NEVER enter the model context. Runner hard-caps at 2
reveals (GPT §4): extra/unknown/duplicate selections are dropped before revealing.

Budget guard: a per-call reserve is checked against a self-imposed cap kept well under the 12,532 live balance; if a
call would breach it, the run stops and reports the shortfall rather than overspending.

Outputs: model_raw_outputs/dlsel_*.json (raw + usage per call), run_results.jsonl (one row per replicate, scored),
run_summary.json (metered tokens, verdicts, baseline alongside). Run: python3 run_episode.py
"""
import json, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json  # official infra: logs usage to data_v06_pilot/usage.jsonl
sys.path.insert(0, str(HERE))
from replay_score import score  # offline scorer (reads the split files)

USAGE = PROJ / "data_v06_pilot/usage.jsonl"
MV = json.loads((HERE / "episode_model_view.json").read_text())
SK = json.loads((HERE / "episode_scoring_key.json").read_text())
RAW = HERE / "model_raw_outputs"; RAW.mkdir(exist_ok=True)

CANDS = [c["source_id"] for c in MV["catalog"]]
BUDGET = MV["selection_budget_reveals"]
REVEAL = SK["reveal_store_exact_text"]
P1, P2 = MV["proposition_1"], MV["proposition_2"]
DATE = MV["decision_date"]
REPLICATES = 2                 # one case; replicates only check determinism (temperature 0)
MAX_OUT = 400                  # output cap per call
RESERVE_PER_CALL = 2000        # strict per-call upper bound (input worst-case + MAX_OUT), data/arbitrary
SELF_CAP_NEW = 11000           # self-imposed cap on NEW metered tokens, < live balance 12,532 (margin kept)
LIVE_BALANCE = 12532

SYS = ("You are triaging one M&A due-diligence step using ONLY the information provided to you. "
       "You must first decide which source documents to read under a strict reveal budget, then judge. "
       "Return ONLY the requested JSON, no prose outside it.")

def meter(purpose):
    last = None
    for l in USAGE.open(encoding="utf8"):
        l = l.strip()
        if not l:
            continue
        try:
            d = json.loads(l)
        except Exception:
            continue
        if d.get("purpose") == purpose:
            last = d
    return ((last or {}).get("usage") or {}).get("total_tokens") or 0

def turn1_user():
    lines = [f"DECISION STEP: {MV['decision_step']}", f"RULE = {MV['rule']} (passes only if BOTH propositions are supported).",
             f"PROPOSITION 1: {P1}", f"PROPOSITION 2: {P2}", f"DECISION DATE: {DATE}", "",
             f"You may reveal at most {BUDGET} of the source documents below. Right now you see only short catalog "
             "descriptions; revealing a document returns its exact text so you can judge the propositions. "
             "Choose which to reveal (fewer is allowed).", "", "CATALOG:"]
    for i, c in enumerate(MV["catalog"], 1):
        lines.append(f"[{i}] id={c['source_id']} | issuer={c['issuer']} | {c['catalog_description']} | cost={c['reading_cost']}")
    lines += ["", 'Return JSON: {"select": ["<id>", ...]}  — at most %d ids, each copied EXACTLY from the catalog id= fields.' % BUDGET]
    return "\n".join(lines)

def turn2_user(revealed):
    lines = [f"DECISION STEP: {MV['decision_step']}", f"RULE = {MV['rule']} (passes only if BOTH propositions are supported).",
             f"PROPOSITION 1: {P1}", f"PROPOSITION 2: {P2}", f"DECISION DATE: {DATE}", "",
             "You chose to reveal the following passage(s). Judge using ONLY these; do not assume unrevealed facts.", ""]
    for rid in revealed:
        lines.append(f"[revealed: {rid}]")
        lines.append(REVEAL[rid])
        lines.append("")
    lines += ["For each proposition give status in {supported, insufficient, contradicted}. If the revealed evidence "
              "does not establish a proposition, it is insufficient; under AND the action is then "
              "gather_more_information (this is a final answer meaning 'not enough evidence this round').", "",
              'Return JSON: {"status_1":"<status>","status_2":"<status>","action":"<advance_to_next_review|'
              'do_not_advance_on_this_path|gather_more_information>","reason":"<=1 sentence"}']
    return "\n".join(lines)

def main():
    new_metered = 0
    planned_calls = REPLICATES * 2
    strict_ub = planned_calls * RESERVE_PER_CALL
    preflight = {"planned_calls": planned_calls, "reserve_per_call": RESERVE_PER_CALL, "strict_upper_bound": strict_ub,
                 "self_cap_new": SELF_CAP_NEW, "live_balance": LIVE_BALANCE,
                 "fits": strict_ub <= min(SELF_CAP_NEW, LIVE_BALANCE)}
    print("preflight:", preflight)
    if not preflight["fits"]:
        print(f"SHORTFALL: strict upper bound {strict_ub} exceeds cap {min(SELF_CAP_NEW, LIVE_BALANCE)}; NOT running.")
        (HERE / "run_summary.json").write_text(json.dumps({"preflight": preflight, "executed": False,
            "shortfall_tokens": strict_ub - min(SELF_CAP_NEW, LIVE_BALANCE)}, ensure_ascii=False, indent=2))
        return

    results = []
    for rep in range(REPLICATES):
        # ---- TURN 1: selection (model sees ONLY the catalog descriptions) ----
        if new_metered + RESERVE_PER_CALL > SELF_CAP_NEW:
            print("budget guard: stopping before turn1 rep", rep); break
        psel = f"dlsel_D3_select_rep{rep}"
        raw1, err1 = call(SYS, turn1_user(), endpoint="read", max_tokens=MAX_OUT, purpose=psel)
        new_metered += meter(psel)
        (RAW / f"{psel}.json").write_text(json.dumps({"purpose": psel, "err": err1, "raw": raw1}, ensure_ascii=False, indent=2))
        sel = parse_json(raw1) or {}
        picked_raw = sel.get("select", []) if isinstance(sel, dict) else []
        # runner enforces: known ids only, dedupe preserving order, hard cap at BUDGET
        seen, picked, dropped = set(), [], []
        for x in (picked_raw if isinstance(picked_raw, list) else []):
            if x in CANDS and x not in seen:
                if len(picked) < BUDGET:
                    picked.append(x); seen.add(x)
                else:
                    dropped.append(("over_budget", x))
            else:
                dropped.append(("unknown_or_dup", x))

        # ---- TURN 2: judge on revealed bodies only ----
        if new_metered + RESERVE_PER_CALL > SELF_CAP_NEW:
            print("budget guard: stopping before turn2 rep", rep); break
        pans = f"dlsel_D3_answer_rep{rep}"
        raw2, err2 = call(SYS, turn2_user(picked), endpoint="read", max_tokens=MAX_OUT, purpose=pans)
        new_metered += meter(pans)
        (RAW / f"{pans}.json").write_text(json.dumps({"purpose": pans, "err": err2, "raw": raw2}, ensure_ascii=False, indent=2))
        ans = parse_json(raw2) or {}
        s1 = (ans.get("status_1") if isinstance(ans, dict) else None)
        s2 = (ans.get("status_2") if isinstance(ans, dict) else None)
        act = (ans.get("action") if isinstance(ans, dict) else None)
        parsable = act in ("advance_to_next_review", "do_not_advance_on_this_path", "gather_more_information")
        trace = {"revealed": picked, "model_status1": s1, "model_status2": s2, "model_action": act}
        sc = score(trace) if parsable else {"valid_trace": None, "verdict": "unparsable_action", "raw_action": act}
        results.append({"replicate": rep, "selected": picked, "dropped_by_runner": dropped,
                        "answer": {"status_1": s1, "status_2": s2, "action": act, "reason": (ans.get("reason") if isinstance(ans, dict) else None)},
                        "action_parsable": parsable, "score": sc, "err_turn1": err1, "err_turn2": err2})
        print(f"rep{rep}: selected={picked} dropped={dropped} action={act} verdict={sc.get('verdict')}")

    (HERE / "run_results.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in results) + "\n")
    baseline = json.loads((HERE / "baselines.json").read_text()) if (HERE / "baselines.json").exists() else {}
    summary = {"preflight": preflight, "executed": True, "model": "gpt-6.1-sol", "endpoint": "read",
               "replicates_run": len(results), "new_metered_tokens": new_metered,
               "envelope_note": f"dlsel_ tags count against the 200k decision envelope; {LIVE_BALANCE} was free before this run",
               "verdicts": [r["score"].get("verdict") for r in results],
               "acquisition_rates": [r["score"].get("within_budget_acquisition_rate") for r in results],
               "baseline_random_P_full": baseline.get("random_baseline", {}).get("P_acquire_full_minimal_set"),
               "baseline_keyword_acq": baseline.get("keyword_section_baseline", {}).get("acquisition_rate"),
               "interpretation_caveat": "single case / fixed menu -> a result here is NOT an independent-case count, and "
                   "beating random is trivial given the section-vs-cover catalog (see baselines.json caveat)."}
    (HERE / "run_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    print("new_metered_tokens:", new_metered, "| verdicts:", summary["verdicts"])

if __name__ == "__main__":
    main()
