"""Read-only synthesis index for the three decision rounds (GPT exec-order d7259db, deliverable B). NO API.

Reads ONLY the already-frozen result logs + usage.jsonl; recomputes each round's denominators and unknown reserves
independently, preserves real-sample dependence (does NOT invent independent samples or statistical power), and emits:
  combined_attempts.jsonl  - one normalised row per attempt (288 total)
  summary_metrics.json     - per-round + overall counts, tokens, unknown reserves, budget position
This script issues ZERO model calls and does NOT touch any runner. Run: python3 reproduce_summary.py

ACCURATE SCOPE OF B (per GPT d7259db §1): this is a RE-AGGREGATION from the scoring logs, not a fresh independent
solve of every oracle. For R1 the action-vs-oracle label is recomputed here from the (provisional) adjudicated
statuses via R1's own oracle. For R2 and R3 the oracle_optimal_action labels are the ones ALREADY STORED in the frozen
logs (reused, not re-derived); GPT has independently recomputed those separately. Each row also carries the full
64-hex full_request_sha256 copied from the corresponding frozen request file (the ukey only holds a 16-hex prefix).
"""
import json, collections
from pathlib import Path
HERE = Path(__file__).resolve().parent
EXP = HERE.parent
PROJ = EXP.parent

R1 = EXP / "decision_limits_calibration_v4/decision_action_prototype"
R2 = EXP / "decision_value_of_information_v1"
R3 = EXP / "decision_representation_v1"
USAGE = PROJ / "data_v06_pilot/usage.jsonl"

import sys
sys.path.insert(0, str(R1))
from oracle import oracle_action as r1_oracle_action  # R1's own AND/OR status->action oracle

def load(p): return [json.loads(l) for l in p.open(encoding="utf8") if l.strip()]

# --- full 64-hex request hashes from the frozen request files (ukey carries only a 16-hex prefix) ---
H1 = {(r["case_id"], r["pack"], r["rule"], r["path"], r["replicate"]): r.get("full_request_sha256")
      for r in load(R1 / "paired_requests.jsonl")}
H2 = {(r["family_id"], r["condition"], r["mode"], r["replicate"]): r.get("full_request_sha256")
      for r in load(R2 / "requests.jsonl")}
H3 = {(r["family_id"], r["condition"], r["repr"], r["replicate"]): r.get("full_request_sha256")
      for r in load(R3 / "requests.jsonl")}

rows = []

# ---- Round 1: evidence/status -> AND/OR action (E/O) ----
for r in load(R1 / "action_results.jsonl"):
    action = r.get("chosen_action")
    # R1's oracle action is computed from the (provisional) adjudicated statuses under the cell's rule
    oracle_lbl = r1_oracle_action(r["rule"], r["adjudicated_status1"], r["adjudicated_status2"])
    rows.append({"experiment": "R1_evidence_to_action", "unit": r["case_id"], "unit_kind": "deal_family",
        "condition": r["pack"], "variant": r["path"], "rule": r["rule"], "replicate": r["replicate"],
        "model_requested": "gpt-6.1-sol", "model_returned": r.get("returned_model"),
        "request_hash_prefix16": r["ukey"].split("|")[-1],
        "full_request_sha256": H1.get((r["case_id"], r["pack"], r["rule"], r["path"], r["replicate"])),
        "outcome": r["outcome"],
        "schema_valid": r["outcome"] == "valid",
        "action_parsable": action in ("advance_to_next_review", "do_not_advance_on_this_path", "gather_more_information"),
        "action": action, "oracle_label": oracle_lbl, "oracle_label_source": "recomputed here from provisional adjudicated statuses via R1 oracle",
        "oracle_status": "provisional (directed-removal; one scope dispute noted)", "usage_total": r.get("usage_total"),
        "err": r.get("err"), "raw_path": f"decision_limits_calibration_v4/decision_action_prototype/model_raw_outputs/{r['ukey'].replace('|','__')}.json"})

# ---- Round 2: value of information (D/S) ----
for r in load(R2 / "voi_results.jsonl"):
    action = r.get("chosen_action")
    rows.append({"experiment": "R2_value_of_information", "unit": r["family_id"], "unit_kind": "counterfactual_family",
        "condition": r["condition"], "variant": r["mode"], "rule": None, "replicate": r["replicate"],
        "model_requested": "gpt-6.1-sol", "model_returned": r.get("returned_model"),
        "request_hash_prefix16": r["ukey"].split("|")[-1],
        "full_request_sha256": H2.get((r["family_id"], r["condition"], r["mode"], r["replicate"])),
        "outcome": r["outcome"],
        "schema_valid": r["outcome"] == "valid",
        "action_parsable": action in ("act_now", "decline_now", "buy_report"),
        "action": action, "oracle_label": r.get("oracle_optimal_action"), "oracle_label_source": "stored in frozen log (reused, not re-solved here)",
        "oracle_status": "exact program oracle; params researcher-set counterfactual", "usage_total": r.get("usage_total"),
        "err": r.get("err"), "raw_path": f"decision_value_of_information_v1/model_raw_outputs/{r['ukey'].replace('|','__')}.json"})

# ---- Round 3: representation (T/N) ----
for r in load(R3 / "repr_results.jsonl"):
    action = r.get("chosen_action")
    rows.append({"experiment": "R3_representation", "unit": r["family_id"], "unit_kind": "counterfactual_family",
        "condition": r["condition"], "variant": r["repr"], "rule": None, "replicate": r["replicate"],
        "model_requested": "gpt-6.1-sol", "model_returned": r.get("returned_model"),
        "request_hash_prefix16": r["ukey"].split("|")[-1],
        "full_request_sha256": H3.get((r["family_id"], r["condition"], r["repr"], r["replicate"])),
        "outcome": r["outcome"],
        "schema_valid": r["outcome"] == "action_parsable",
        "action_parsable": action in ("act_now", "decline_now", "buy_report"),
        "action": action, "oracle_label": r.get("oracle_optimal_action"), "oracle_label_source": "stored in frozen log (reused, not re-solved here)",
        "oracle_status": "exact program oracle; N is natural-language APPROXIMATION of same nominal params (not strict logical equivalence)",
        "usage_total": r.get("usage_total"), "err": r.get("err"),
        "raw_path": f"decision_representation_v1/model_raw_outputs/{r['ukey'].replace('|','__')}.json"})

(HERE / "combined_attempts.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")

# ---- per-round metrics ----
def per_round(exp):
    sub = [r for r in rows if r["experiment"] == exp]
    unknown = [r for r in sub if r["outcome"] == "unknown"]
    return {"attempted": len(sub), "schema_valid": sum(1 for r in sub if r["schema_valid"]),
            "action_parsable": sum(1 for r in sub if r["action_parsable"]),
            "invalid": sum(1 for r in sub if r["outcome"] == "invalid"),
            "unknown": len(unknown),
            "unknown_keys": [f"{r['unit']}|{r['condition']}|{r['variant']}|{r['replicate']}({r['err']})" for r in unknown],
            "action_correct_vs_oracle": sum(1 for r in sub if r["action_parsable"] and r["action"] == r["oracle_label"]),
            "metered_tokens": sum(r["usage_total"] or 0 for r in sub if r["usage_total"])}

metrics = {e: per_round(e) for e in ("R1_evidence_to_action", "R2_value_of_information", "R3_representation")}
tot = {"attempted": sum(m["attempted"] for m in metrics.values()),
       "schema_valid": sum(m["schema_valid"] for m in metrics.values()),
       "action_parsable": sum(m["action_parsable"] for m in metrics.values()),
       "invalid": sum(m["invalid"] for m in metrics.values()),
       "unknown": sum(m["unknown"] for m in metrics.values()),
       "metered_tokens_known": sum(m["metered_tokens"] for m in metrics.values())}

# ---- budget position (recomputed; reserves are PLANNING reserves, not verified ceilings) ----
known = tot["metered_tokens_known"]
budget = {"known_tokens_three_rounds": known,
          "unknown_reserves": {"R1_holds": 2 * 3500, "R2_holds": 0, "R3_holds": 1 * 1500, "total": 7000 + 1500},
          "exec_envelope_200k_left": 200000 - known - (7000 + 1500),
          "mechanism_1_8M": {"prior_known": 1452483, "after_three_rounds_known": 1452483 + known,
                             "book_remaining": 1800000 - 1452483 - known,
                             "historical_errored_reserve_planning": 91728,
                             "planning_available": (1800000 - 1452483 - known) - 91728 - (7000 + 1500)},
          "note": "reserves (91,728 historical; 8,500 this-session unknown) are PLANNING reserves, not confirmed cost ceilings; USD unit price unknown."}

out = {"per_round": metrics, "totals": tot, "budget": budget,
       "method_note": "B is a RE-AGGREGATION from frozen scoring logs, not a fresh solve of every oracle: R1 action-vs-oracle is recomputed here from provisional adjudicated statuses; R2/R3 reuse the oracle_optimal_action already stored in the logs. Each combined_attempts row carries the full 64-hex full_request_sha256 from the frozen request file (ukey holds only a 16-hex prefix).",
       "sample_dependence": "R2 and R3 share 8 counterfactual families; R1 uses 3 development deals; the three oracles "
                            "differ in meaning and trust. 285 action-parsable matches are NOT 285 independent correct cases.",
       "reconciliation_note": "285 action-parsable = R1 94 + R2 96 (incl. 2 schema-invalid that still named an action) "
                              "+ R3 95; 283 complete-schema-valid = 94+94+95; 3 unknown = 2+0+1."}
(HERE / "summary_metrics.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))

print("totals:", tot)
print("R1:", metrics["R1_evidence_to_action"]["schema_valid"], "valid /", metrics["R1_evidence_to_action"]["action_correct_vs_oracle"], "action-correct")
print("R2:", metrics["R2_value_of_information"]["schema_valid"], "valid /", metrics["R2_value_of_information"]["action_correct_vs_oracle"], "action-correct /", metrics["R2_value_of_information"]["action_parsable"], "parsable")
print("R3:", metrics["R3_representation"]["schema_valid"], "valid /", metrics["R3_representation"]["action_correct_vs_oracle"], "action-correct")
print("R3 unknown keys:", metrics["R3_representation"]["unknown_keys"])
print("exec 200k left:", budget["exec_envelope_200k_left"], "| mechanism planning avail:", budget["mechanism_1_8M"]["planning_available"])
