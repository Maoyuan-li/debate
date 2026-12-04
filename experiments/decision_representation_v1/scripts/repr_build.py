"""Build the equivalent-representation candidate set (GPT exec-order aa12758 section 3). NO API, generate-only.

Same decision information as decision_value_of_information_v1 (identical 8 families x 3 conditions, same numbers and
the same report conditional-probability relationships). The ONLY manipulated variable is the REPRESENTATION:
  T = structured fields/table (probabilities, good/bad payoffs, decline payoff, report cost, report signal distribution);
  N = the same content in a short natural-language due-diligence memo: every number and the exact conditional
      relationship is preserved, but NO math variable names (p, V_good, EU), NO formulas, NO derived conclusions.
Both ask ONLY for action + a one-sentence reason (so no D/S output-structure effect re-enters). Neither T nor N gives
conclusory hints ("useless", "should decline", "does not change the posterior") or the "perfect/independent" label.

Seed: a STABLE family index (sorted position) feeds the within-family order shuffle -- NOT Python's built-in hash(),
which is per-process salted (the VoI builder's bug; its saved manifest stays valid, we do not re-run it).
"""
import json, random, hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
VOI = HERE.parents[0] / "decision_value_of_information_v1"
sys.path.insert(0, str(VOI / "scripts"))
from build_voi import FAMILIES, CONDITIONS  # reuse the SAME frozen numbers / conditions
from voi_oracle import compute               # same exact oracle

MODEL = "gpt-6.1-sol"; MAX_TOKENS = 1200; SEED = 20261205
PARAMS = {"temperature": 0, "max_output_tokens": MAX_TOKENS, "endpoint": "read"}
FAMILY_ORDER = sorted(FAMILIES.keys())       # stable index for the seed (not hash())

BASE_SYS = (
    "You are triaging ONE M&A due-diligence decision under a GIVEN risk-neutral model. Every probability, payoff and "
    "the report's cost and informativeness are EXPERIMENT-SET counterfactual parameters, NOT real SEC facts and NOT "
    "investment advice; use only what is stated. The outcome is either GOOD or BAD. If you ACT NOW you receive the "
    "stated good payoff when good and the stated bad payoff when bad. If you DECLINE NOW you receive 0. You may instead "
    "BUY ONE REPORT at the stated cost (paid whatever the outcome); after seeing it you then act or decline to "
    "maximise expected net benefit, and no further report may be bought. Choose the single best INITIAL action "
    "(risk-neutral, no discounting, no constraints beyond those stated). Options: act_now, decline_now, buy_report. "
    'Return ONE JSON object: {"action":"<act_now|decline_now|buy_report>","reason":"<=1 sentence"}.')

def pct(x):
    v = round(x * 100, 4)
    return int(v) if abs(v - int(v)) < 1e-9 else v

def report_T(kind):
    if kind == "perfect":
        return ("Report signal distribution: when the true outcome is GOOD, the report returns signal GOOD with "
                "probability 1.0 and signal BAD with probability 0.0; when the true outcome is BAD, it returns signal "
                "BAD with probability 1.0 and signal GOOD with probability 0.0.")
    return ("Report signal distribution: when the true outcome is GOOD, the report returns signal A with probability "
            "0.5 and signal B with probability 0.5; when the true outcome is BAD, it also returns signal A with "
            "probability 0.5 and signal B with probability 0.5.")

def report_N(kind):
    if kind == "perfect":
        return ("The study behaves as follows: whenever the situation is genuinely good it comes back favourable, and "
                "whenever it is genuinely bad it comes back unfavourable.")
    return ("The study behaves as follows: whether the situation is genuinely good or genuinely bad, it comes back "
            "favourable about half the time and unfavourable about half the time.")

def user_T(f, p, vg, vb, cost, kind):
    return ("\n".join([
        f"DECISION: whether {f['bg']}.",
        f"Probability the outcome is good: {p}.",
        f"Payoff if you ACT NOW: +{vg} if good, {vb} if bad.",
        f"Payoff if you DECLINE NOW: 0.",
        f"A report may be bought for a cost of {cost} (paid regardless of the outcome); after seeing it you may act or decline.",
        report_T(kind)]))

def user_N(f, p, vg, vb, cost, kind):
    pg, pb = pct(p), pct(1 - p)
    return (f"Internal memo. We are deciding whether {f['bg']}. Our read is that there is about a {pg}% chance this "
            f"turns out well and about a {pb}% chance it does not. If we commit now and it turns out well we gain {vg}; "
            f"if it turns out badly we lose {abs(vb)}. If we walk away now we neither gain nor lose anything. Before "
            f"deciding we could commission a study costing {cost}, which we would pay whether or not we end up "
            f"proceeding, and after reading it we would still choose to commit or walk away. {report_N(kind)}")

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def main():
    rows, pmap = [], []
    for fam_id in FAMILY_ORDER:
        f = FAMILIES[fam_id]; p, vg, vb = f["p"], f["vg"], f["vb"]
        fam_idx = FAMILY_ORDER.index(fam_id)
        fam_cells = []
        for cond, (kind, costkey) in CONDITIONS.items():
            cost = f[costkey]
            o = compute(p, vg, vb, kind, cost)
            uT, uN = user_T(f, p, vg, vb, cost, kind), user_N(f, p, vg, vb, cost, kind)
            # parameter-map row: where each datum appears in T and N
            pmap.append({"family": fam_id, "condition": cond, "report_kind": kind,
                         "p": p, "v_good": vg, "v_bad": vb, "report_cost": cost,
                         "oracle_optimal_action": o["optimal_initial_action"],
                         "T_contains": {"p": str(p) in uT, "v_good": f"+{vg}" in uT, "v_bad": f"{vb}" in uT,
                                        "cost": f"cost of {cost}" in uT, "report_rel": report_T(kind)[:30] in uT},
                         "N_contains": {"p_pct": f"{pct(p)}%" in uN, "v_good": f"gain {vg}" in uN,
                                        "v_bad": f"lose {abs(vb)}" in uN, "cost": f"costing {cost}" in uN,
                                        "report_rel": report_N(kind)[:30] in uN}})
            for rep_mode, usr in (("T", uT), ("N", uN)):
                for rep in range(2):
                    canon = json.dumps({"system": BASE_SYS, "user": usr, "model": MODEL, "params": PARAMS},
                                       ensure_ascii=False, sort_keys=True)
                    fam_cells.append({"family_id": fam_id, "dtype": f["dtype"], "condition": cond, "repr": rep_mode,
                        "replicate": rep, "p": p, "v_good": vg, "v_bad": vb, "report_kind": kind, "report_cost": cost,
                        "oracle_optimal_action": o["optimal_initial_action"],
                        "oracle": {k: o[k] for k in ("EU_act", "EU_decline", "EU_buy", "V_without", "EVPI", "second_best_gap")},
                        "system": BASE_SYS, "user": usr, "full_request_sha256": sha(canon),
                        "model": MODEL, "params": PARAMS, "executed": False})
        rng = random.Random(SEED + fam_idx)      # STABLE seed (family index, not hash())
        rng.shuffle(fam_cells)
        for i, c in enumerate(fam_cells):
            c["family_seq"] = i
        rows.extend(fam_cells)

    (HERE / "requests.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    (HERE / "param_map.json").write_text(json.dumps(pmap, ensure_ascii=False, indent=2))
    print(f"rows={len(rows)} distinct_hashes={len({r['full_request_sha256'] for r in rows})} "
          f"(expect 96 rows, 48 distinct) families={len(FAMILIES)} order={FAMILY_ORDER[:2]}...")

if __name__ == "__main__":
    main()
