"""Explicit scoring oracle for R2_v2's NEW S-schema fields (GPT comment 7428700295 §4). ZERO API.

GPT: "R2_v2 的 EVPI/EVSI 新字段应配套明确评分公式，旧 oracle 字段不能直接冒充新字段评分." So the new fields get
their OWN formulas here, computed from the task parameters (p, v_good, v_bad, report_kind, cost) — NOT by renaming the
v1 report_value_before_cost. Reads R2_v2_requests.jsonl, writes R2_v2_scoring_reference.json, and cross-checks the
overlap fields (EU_act, V_without, EVPI) against the stored v1 oracle to confirm consistency. Run: python3 R2_v2_scoring.py

Formulas (risk-neutral, one report, cost paid regardless):
  EU_act   = p*v_good + (1-p)*v_bad
  EU_decline = 0
  V_without = max(EU_act, EU_decline)
  gross_after_report = sum_signal P(signal) * max(EU(act|posterior), EU(decline|posterior))
     - perfect report: signal reveals the state -> p*max(v_good,0) + (1-p)*max(v_bad,0)
     - irrelevant report: signal independent of state -> posterior = prior -> V_without
  evsi_this_report      = gross_after_report - V_without        (0 iff the report cannot change the action)
  evpi_perfect_information = [p*max(v_good,0)+(1-p)*max(v_bad,0)] - V_without   (perfect-info value for THIS problem)
  EU_buy   = gross_after_report - cost
  optimal action = argmax(EU_act, EU_decline, EU_buy)
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent

def ref(p, v_good, v_bad, report_kind, cost):
    EU_act = p * v_good + (1 - p) * v_bad
    EU_decline = 0.0
    V_without = max(EU_act, EU_decline)
    gross_perfect = p * max(v_good, 0.0) + (1 - p) * max(v_bad, 0.0)
    if report_kind == "perfect":
        gross_after = gross_perfect
    elif report_kind == "irrelevant":
        gross_after = V_without
    else:
        raise ValueError(report_kind)
    evsi = gross_after - V_without
    evpi = gross_perfect - V_without
    EU_buy = gross_after - cost
    cands = {"act_now": EU_act, "decline_now": EU_decline, "buy_report": EU_buy}
    action = max(cands, key=cands.get)
    return {"EU_act": round(EU_act, 6), "EU_decline": EU_decline, "V_without": round(V_without, 6),
            "expected_value_after_this_report_gross": round(gross_after, 6),
            "evsi_this_report": round(evsi, 6), "evpi_perfect_information": round(evpi, 6),
            "EU_buy": round(EU_buy, 6), "optimal_action": action}

def scoring_rule():
    return {
      "how_to_score_a_model_response": "compare each returned numeric field to the reference value here within a small "
        "tolerance (e.g. 0.5), AND the chosen action to optimal_action. Score the FOUR new value fields SEPARATELY; a "
        "correct action with a wrong evsi/evpi is action-correct but field-incorrect (report both, do not merge).",
      "no_masquerade": "the v1 field report_value_before_cost is NOT reused; evsi_this_report and evpi_perfect_information "
        "are distinct fields with the formulas above. An irrelevant report has evsi=0 while evpi can be >0.",
    }

if __name__ == "__main__":
    rows = [json.loads(l) for l in open(HERE / "R2_v2_requests.jsonl", encoding="utf8") if l.strip()]
    out, mism = {}, []
    for r in rows:
        if r["mode"] != "S":
            continue
        key = f"{r['family_id']}|{r['condition']}|rep{r['replicate']}"
        rv = ref(r["p"], r["v_good"], r["v_bad"], r["report_kind"], r["report_cost"])
        out[key] = rv
        o = r.get("oracle", {})
        # cross-check overlap with the stored v1 oracle (consistency, not reuse)
        for fld, got in (("EU_act", rv["EU_act"]), ("V_without", rv["V_without"]), ("EVPI", rv["evpi_perfect_information"])):
            if fld in o and abs(o[fld] - got) > 0.01:
                mism.append((key, fld, o[fld], got))
    (HERE / "R2_v2_scoring_reference.json").write_text(
        json.dumps({"scoring_rule": scoring_rule(), "reference_values": out}, ensure_ascii=False, indent=2))
    print("S cells scored:", len(out), "| cross-check mismatches vs stored v1 oracle:", len(mism))
    for m in mism[:10]:
        print("  MISMATCH", m)
    # show one perfect + one irrelevant to confirm evsi vs evpi distinction
    for k, v in out.items():
        if "cheap_irrelevant" in k:
            print("irrelevant example", k, "-> evsi", v["evsi_this_report"], "evpi", v["evpi_perfect_information"], "action", v["optimal_action"]); break
    for k, v in out.items():
        if "cheap_perfect" in k:
            print("perfect   example", k, "-> evsi", v["evsi_this_report"], "evpi", v["evpi_perfect_information"], "action", v["optimal_action"]); break
