"""REPAIR usage export (GPT audit 2026-12-04 section 1.3 / P1-budget). NO API.

Fix vs export_usage_all.py: fam() had NO 'dlc_' branch, so the C-stage calls (40 attempts) were dropped from
usage_all.jsonl exactly as dls_ was dropped in v3. This adds dlc_, reconciles C against runlog_cal (36 final +
retries), recomputes the shared mechanism budget SUBTRACTING C (the old quote forgot it), and reports measured
per-call token means instead of the unsupported 230k 'upper bound'.

Writes ../repair/usage_all_v2.jsonl, ../repair/usage_reconciliation_v2.json.
"""
import json, collections
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
V3 = PROJ / "experiments/decision_limits_mechanism_v3"
OUT = HERE / "repair"; OUT.mkdir(exist_ok=True)

def fam(p):
    p = str(p or "")
    if p.startswith("dlc_"):  return "dlc_calibration_C"     # <-- added (was missing)
    if p.startswith("dls_"):  return "dls_experiment_S"
    if p.startswith("dlm2_"): return "dlm2_mechanism_v2"
    if p.startswith("dl2_"):  return "dl2_stage2"
    if p.startswith("decision_limits"): return "decision_limits_ping"
    if p.startswith("pilot") or p.startswith("pilo"): return "pilot_v06"
    return "other"

rows = [json.loads(l) for l in USAGE.open(encoding="utf8") if l.strip()]
export = []
agg = collections.defaultdict(lambda: {"attempts":0,"charged_rows":0,"errored_attempts":0,"empty_usage_rows":0,
       "prompt_tokens":0,"completion_tokens":0,"total_tokens":0,"cached_tokens":0,"reasoning_tokens":0})
dlc_cells = collections.defaultdict(lambda: {"attempts":0,"final_tokens":0,"attempt_tokens":0,"errors":0})
for r in rows:
    f = fam(r.get("purpose")); u = r.get("usage") or {}
    has_usage = bool(u) and "total_tokens" in u
    rec = {"t": r.get("t"), "endpoint": r.get("endpoint"), "model": r.get("model"), "purpose": r.get("purpose"),
           "error": r.get("error"),
           "prompt_tokens": u.get("prompt_tokens") if has_usage else None,
           "completion_tokens": u.get("completion_tokens") if has_usage else None,
           "total_tokens": u.get("total_tokens") if has_usage else None,
           "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens") if has_usage else None,
           "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens") if has_usage else None,
           "provider_request_id":"unavailable","provider_seed":"unavailable","provider_cache_routing":"unavailable",
           "family": f}
    export.append(rec)
    a = agg[f]; a["attempts"] += 1
    if r.get("error"): a["errored_attempts"] += 1
    if has_usage:
        a["charged_rows"] += 1
        a["prompt_tokens"] += u.get("prompt_tokens",0); a["completion_tokens"] += u.get("completion_tokens",0)
        a["total_tokens"] += u.get("total_tokens",0)
        a["cached_tokens"] += (u.get("prompt_tokens_details") or {}).get("cached_tokens",0)
        a["reasoning_tokens"] += (u.get("completion_tokens_details") or {}).get("reasoning_tokens",0)
    else:
        a["empty_usage_rows"] += 1
    if f == "dlc_calibration_C":
        # purpose = dlc_<family>_<unit>_<rule>_<replicate>; cell key drops the replicate for attempt grouping
        p = str(r.get("purpose")); dlc_cells[p]["attempts"] += 1
        if has_usage: dlc_cells[p]["final_tokens"] += u.get("total_tokens",0); dlc_cells[p]["attempt_tokens"] += u.get("total_tokens",0)
        if r.get("error"): dlc_cells[p]["errors"] += 1

export.sort(key=lambda x:(x["family"], x["t"] or ""))
(OUT/"usage_all_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in export)+"\n")

# C cross-check against runlog_cal
rl = HERE/"results/runlog_cal.jsonl"
crun = [json.loads(l) for l in rl.open(encoding="utf8")] if rl.exists() else []
c_final = len(crun); c_retries = sum(r.get("retries",0) for r in crun)
# S cross-check
sl = V3/"results/runlog_s.jsonl"
s_final = sum(1 for _ in sl.open(encoding="utf8")) if sl.exists() else 0
s_retries = sum(r.get("retries",0) for r in (json.loads(l) for l in sl.open(encoding="utf8"))) if sl.exists() else 0

v2t = agg["dlm2_mechanism_v2"]["total_tokens"]; st = agg["dls_experiment_S"]["total_tokens"]; ct = agg["dlc_calibration_C"]["total_tokens"]
mech_used = v2t + st + ct
c_means = {"per_call_total_token_mean_final": round(ct / max(c_final,1), 1),
           "n_final_calls": c_final}
recon = {
  "source_file": "data_v06_pilot/usage.jsonl",
  "fix_note": "export_usage_all.py had no dlc_ branch -> C's 40 attempts were omitted (same class of bug as the "
              "earlier dls_ omission). dlc_ is now included; C total is independently reconciled against runlog_cal.",
  "provider_note": "provider-reported usage only; NOT third-party billing confirmation; NO USD unit price recorded "
                   "-> USD cost UNKNOWN. Empty-usage rows are errored attempts (retried); reported, never silently 0.",
  "families": {k: dict(v) for k, v in agg.items()},
  "C_crosscheck": {"usage_log_attempts_dlc": agg["dlc_calibration_C"]["attempts"],
     "usage_log_charged_rows": agg["dlc_calibration_C"]["charged_rows"],
     "usage_log_empty_usage_rows": agg["dlc_calibration_C"]["empty_usage_rows"],
     "runlog_final": c_final, "runlog_retries": c_retries,
     "expected_attempts = final + retries": c_final + c_retries,
     "matches": (c_final + c_retries) == agg["dlc_calibration_C"]["attempts"],
     "C_total_tokens": ct, "distinct_dlc_purposes": len(dlc_cells)},
  "S_crosscheck": {"usage_log_attempts_dls": agg["dls_experiment_S"]["attempts"], "runlog_final": s_final,
     "runlog_retries": s_retries, "matches": (s_final + s_retries) == agg["dls_experiment_S"]["attempts"],
     "S_total_tokens": st},
  "mechanism_budget_1_8M": {
     "v2_dlm2": v2t, "S_dls": st, "C_dlc": ct,
     "used_v2_plus_S_plus_C": mech_used,
     "remaining_if_all_verified": 1_800_000 - mech_used,
     "old_quote_claimed_remaining": 535894,
     "old_quote_error": "old budget_quote.json subtracted only v2+S and OMITTED C; corrected remaining is lower."},
  "C_measured_means_not_a_price": c_means,
  "separate_budgets": {"stage2_dl2": agg["dl2_stage2"]["total_tokens"], "pilot_v06": agg["pilot_v06"]["total_tokens"],
     "cumulative_2a_cap": 5_500_000,
     "note": "dl2_/pilot draw on other caps, not the mechanism 1.8M; listed for completeness."},
  "grand_total_tokens_all_families": sum(v["total_tokens"] for v in agg.values()),
  "grand_total_attempts": sum(v["attempts"] for v in agg.values()),
}
(OUT/"usage_reconciliation_v2.json").write_text(json.dumps(recon, ensure_ascii=False, indent=2))
for f, v in sorted(agg.items()):
    print(f"{f:22s} attempts={v['attempts']:4d} charged={v['charged_rows']:4d} empty={v['empty_usage_rows']:3d} total_tokens={v['total_tokens']:,}")
print(f"\nC cross-check: dlc attempts={agg['dlc_calibration_C']['attempts']} = final {c_final} + retries {c_retries}? {recon['C_crosscheck']['matches']}; distinct purposes={len(dlc_cells)}")
print(f"mechanism used v2+S+C = {mech_used:,}; remaining of 1.8M = {1_800_000-mech_used:,} (old quote wrongly said 535,894)")
print(f"C per-call mean (final) = {c_means['per_call_total_token_mean_final']} tokens")
