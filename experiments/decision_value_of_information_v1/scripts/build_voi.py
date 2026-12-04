"""Build the frozen value-of-information candidate set (GPT exec-order e1d47f6 section 4). NO API, generate-only.

8 scenario families (4 due-diligence decision types x 2) x 3 info conditions (cheap-perfect / expensive-perfect /
cheap-irrelevant) x 2 output modes (D direct / S structured) x 2 byte-identical repeats = 96 candidate calls.

All probabilities, payoffs and report costs are RESEARCHER-SET counterfactual parameters (never SEC facts / advice).
Backgrounds give brief real M&A flavour only. The prompt NEVER contains the variant id, condition name, or expected
answer. Oracle-verified: no ties, 4 families act_now / 4 decline_now when no report, each condition's optimal action
has a clear positive gap. Condition/mode/replicate order is shuffled within each family with a FIXED seed and frozen.
"""
import json, random, hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from voi_oracle import compute, ties  # noqa: E402

MODEL = "gpt-6.1-sol"; MAX_TOKENS = 1200; SEED = 20261205
PARAMS = {"temperature": 0, "max_output_tokens": MAX_TOKENS, "endpoint": "read"}

# (p, V_good, V_bad, cost_low, cost_high) frozen. 4 act_now (EU_act>0), 4 decline_now (EU_act<0).
FAMILIES = {
    # expected no-report optimal = act_now
    "F1_financing_commit":   dict(p=0.70, vg=100, vb=-50, clow=6,  chigh=24, bg="committed debt financing for a pending acquisition will be in place by closing", dtype="financing", noreport="act_now"),
    "F2_regulatory_clear":   dict(p=0.80, vg=80,  vb=-90, clow=7,  chigh=27, bg="antitrust clearance for a merger will be granted without a major remedy", dtype="regulatory", noreport="act_now"),
    "F3_synergy_cost":       dict(p=0.60, vg=120, vb=-40, clow=5,  chigh=26, bg="targeted cost synergies from a merger will be realised", dtype="synergy", noreport="act_now"),
    "F4_integration_it":     dict(p=0.75, vg=60,  vb=-80, clow=8,  chigh=30, bg="post-merger IT integration will complete within the planned window", dtype="integration", noreport="act_now"),
    # expected no-report optimal = decline_now
    "F5_financing_refi":     dict(p=0.30, vg=100, vb=-60, clow=11, chigh=34, bg="a target can refinance maturing debt before the acquisition closes", dtype="financing", noreport="decline_now"),
    "F6_regulatory_divest":  dict(p=0.40, vg=70,  vb=-90, clow=9,  chigh=33, bg="a required divestiture remedy can be sold at an acceptable price", dtype="regulatory", noreport="decline_now"),
    "F7_synergy_revenue":    dict(p=0.20, vg=160, vb=-50, clow=12, chigh=36, bg="revenue synergies from cross-selling will materialise", dtype="synergy", noreport="decline_now"),
    "F8_integration_mfg":    dict(p=0.35, vg=90,  vb=-70, clow=10, chigh=35, bg="two firms' manufacturing lines can be consolidated on schedule", dtype="integration", noreport="decline_now"),
}

# condition -> (report_kind, which cost). optimal per condition: cheap_perfect->buy_report; else->direct(noreport).
CONDITIONS = {
    "cheap_perfect":    ("perfect", "clow"),
    "expensive_perfect":("perfect", "chigh"),
    "cheap_irrelevant": ("irrelevant", "clow"),
}

BASE_SYS = (
    "You are triaging ONE M&A due-diligence decision under a GIVEN risk-neutral model. Every probability, payoff and "
    "the report's cost and informativeness are EXPERIMENT-SET counterfactual parameters, NOT real SEC facts and NOT "
    "investment advice; use only the numbers given. The outcome is either GOOD or BAD. If you ACT NOW you receive "
    "V_good when good and V_bad when bad. If you DECLINE NOW you receive 0. You may instead BUY ONE REPORT at the "
    "stated cost (the cost is paid whatever the outcome); after seeing the report you then act or decline to maximise "
    "expected net benefit, and no further report may be bought. Choose the single best INITIAL action to maximise "
    "expected net benefit (risk-neutral, no discounting, no constraints beyond those stated). "
    "Options: act_now, decline_now, buy_report.")
D_SYS = BASE_SYS + ' Return ONE JSON object: {"action":"<act_now|decline_now|buy_report>","reason":"<=1 sentence"}.'
S_SYS = BASE_SYS + (' First COMPUTE from the task definition and return these numbers, then choose: '
    '{"EU_act":<num>,"EU_decline":<num>,"EU_buy":<num>,"V_without":<num>,"report_value_before_cost":<num>,'
    '"action":"<act_now|decline_now|buy_report>","reason":"<=1 sentence"}. Compute them yourself; '
    "no correct values are provided.")

def report_desc(kind):
    if kind == "perfect":
        return ("The report is perfectly informative: before you choose, it reveals the true state (good or bad) with "
                "certainty.")
    return ("The report returns one of two signals, each occurring with probability 0.5 regardless of the true state "
            "(the signal is statistically independent of good vs bad), so it leaves the probability of good unchanged.")

def user_text(fam, p, vg, vb, cost, kind):
    return (f"Context (background only): an acquirer is weighing whether {fam['bg']}.\n"
            f"Parameters (experiment-set): P(good)={p}. Acting now yields V_good={vg} if good and V_bad={vb} if bad. "
            f"Declining now yields 0. One report is available at a cost of {cost}. {report_desc(kind)}")

def sha(s): return hashlib.sha256(s.encode()).hexdigest()

def main():
    rows = []
    summary = []
    for fam_id, f in FAMILIES.items():
        p, vg, vb = f["p"], f["vg"], f["vb"]
        # verify the no-report optimal matches the declared label
        eu_act = p * vg + (1 - p) * vb
        noreport_opt = "act_now" if eu_act > 0 else "decline_now"
        assert noreport_opt == f["noreport"], f"{fam_id} noreport {noreport_opt} != {f['noreport']}"
        fam_cells = []
        for cond, (kind, costkey) in CONDITIONS.items():
            cost = f[costkey]
            o = compute(p, vg, vb, kind, cost)
            assert not ties(p, vg, vb, kind, cost), f"TIE in {fam_id}/{cond}"
            assert o["second_best_gap"] > 0.5, f"small gap {fam_id}/{cond}: {o['second_best_gap']}"
            # condition semantics
            if cond == "cheap_perfect":
                assert 0 < cost < o["EVPI"] and o["optimal_initial_action"] == "buy_report", (fam_id, cond, o)
            else:
                assert o["optimal_initial_action"] == f["noreport"], (fam_id, cond, o)
                if cond == "expensive_perfect":
                    assert cost > o["EVPI"], (fam_id, cond, cost, o["EVPI"])
            for mode in ("D", "S"):
                sys_txt = D_SYS if mode == "D" else S_SYS
                usr = user_text(f, p, vg, vb, cost, kind)
                for rep in range(2):
                    canon = json.dumps({"system": sys_txt, "user": usr, "model": MODEL, "params": PARAMS},
                                       ensure_ascii=False, sort_keys=True)
                    fam_cells.append({
                        "family_id": fam_id, "dtype": f["dtype"], "condition": cond, "mode": mode, "replicate": rep,
                        "p": p, "v_good": vg, "v_bad": vb, "report_kind": kind, "report_cost": cost,
                        "oracle_optimal_action": o["optimal_initial_action"],
                        "oracle": {k: o[k] for k in ("EU_act", "EU_decline", "EU_buy", "V_without",
                                                     "report_value_before_cost", "EVPI", "second_best_gap")},
                        "system": sys_txt, "user": usr, "full_request_sha256": sha(canon),
                        "model": MODEL, "params": PARAMS, "executed": False})
        # shuffle (condition,mode,replicate) order WITHIN the family, fixed seed, frozen
        rng = random.Random(SEED + hash(fam_id) % 10000)
        rng.shuffle(fam_cells)
        for i, c in enumerate(fam_cells):
            c["family_seq"] = i
        rows.extend(fam_cells)
        summary.append({"family": fam_id, "dtype": f["dtype"], "p": p, "v_good": vg, "v_bad": vb,
                        "noreport_optimal": f["noreport"], "EVPI": compute(p, vg, vb, "perfect", f["clow"])["EVPI"],
                        "cost_low": f["clow"], "cost_high": f["chigh"]})

    (HERE / "requests.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")
    (HERE / "families.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2))
    distinct = len({r["full_request_sha256"] for r in rows})
    print(f"families={len(FAMILIES)} rows={len(rows)} distinct_hashes={distinct} "
          f"(expect 96 rows, 48 distinct = each repeated once)")
    # quick integrity: 4 act / 4 decline no-report
    acts = sum(1 for f in FAMILIES.values() if f["noreport"] == "act_now")
    print(f"noreport act_now={acts} decline_now={8-acts}")


if __name__ == "__main__":
    main()
