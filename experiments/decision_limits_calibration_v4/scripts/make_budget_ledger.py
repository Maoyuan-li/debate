"""Unified budget ledger + two executable quotes (GPT audit section 3.B). NO API.

Corrects the prior reasoning: the binding cap for C is the C-stage SUB-CAP (<=300,000 incl. retries, from v4 plan
section 3), NOT the mechanism remaining. C already used 188,377 -> sub-cap remaining = 111,623 (before a
conservative reserve for unknown usage). usable = min over all applicable caps' remaining.
Writes repair/budget_ledger.json + repair/budget_quotes.json.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
recon = json.loads((HERE/"repair/usage_reconciliation_v2.json").read_text())

v2 = recon["families"]["dlm2_mechanism_v2"]["total_tokens"]
S  = recon["families"]["dls_experiment_S"]["total_tokens"]
C  = recon["families"]["dlc_calibration_C"]["total_tokens"]
MECH_TOTAL = 1_800_000; C_SUBCAP = 300_000

# conservative per-call reserve = observed MAX final-call total among dlc rows (>= mean 5,233)
usage = [json.loads(l) for l in open(HERE/"repair/usage_all_v2.jsonl")]
dlc_tot = [u["total_tokens"] for u in usage if u["family"] == "dlc_calibration_C" and u["total_tokens"]]
mean_call = round(sum(dlc_tot)/len(dlc_tot), 1); max_call = max(dlc_tot)

mech_remaining = MECH_TOTAL - (v2 + S + C)
c_remaining = C_SUBCAP - C
usable = min(mech_remaining, c_remaining)

ledger = {
  "authorizations": [
    {"name": "mechanism_total", "scope": "shared mechanism experiments (v2 + S + C)", "total": MECH_TOTAL,
     "used": v2 + S + C, "used_breakdown": {"v2_dlm2": v2, "S_dls": S, "C_dlc": C},
     "reserved": 0, "remaining": mech_remaining, "cumulative": True},
    {"name": "C_stage_subcap", "scope": "C calibration stage incl. retries (v4 plan section 3)", "total": C_SUBCAP,
     "used": C, "reserved": 0, "remaining": c_remaining, "cumulative": True,
     "note": "a renamed repair rerun is STILL the C stage; it does NOT get a fresh 300k."},
    {"name": "cumulative_2a_cap", "scope": "stage-2a cumulative ceiling (context)", "total": 5_500_000,
     "used_context": {"dl2_stage2": recon["families"]["dl2_stage2"]["total_tokens"]}, "remaining": "not the binding cap here"},
  ],
  "user_direct_authorization_on_record": {
     "model": "gpt-6.1-sol", "verbatim_2026-12-04": ["不用核实了，直接做", "拿6.1sol跑"],
     "scope": "run gpt-6.1-sol at a token cap, USD unknown; does NOT raise any cap and does NOT extend to other models.",
     "note": "a Claude paraphrase is NOT user authorization; cited verbatim here, not re-requested."},
  "binding_usable_budget": {"mechanism_remaining": mech_remaining, "C_subcap_remaining": c_remaining,
     "usable = min": usable, "unknown_usage_reserve": "subtract a conservative hold before committing; not yet applied here"},
  "planning_means_not_a_price": {"per_call_mean": mean_call, "per_call_observed_max": max_call,
     "usd_unit_price": "UNAVAILABLE -> cost in tokens only"},
}
(HERE/"repair/budget_ledger.json").write_text(json.dumps(ledger, ensure_ascii=False, indent=2))

# ---- two quotes (NO call made) ----
full_new = 36 * mean_call                       # full 36-call repaired rerun, mean-based
full_new_consv = 36 * max_call                  # conservative
old_plus_new = C + full_new
topup_needed = max(0, round(old_plus_new - C_SUBCAP))
# within-balance: how many calls fit under conservative reserve
fit_calls_consv = usable // max_call
fit_calls_mean = usable // mean_call
fit_families_consv = int(fit_calls_consv // 12)   # one family = 3 units x 2 rules x 2 repeats = 12 calls
fit_families_mean = int(fit_calls_mean // 12)

quotes = {
  "no_call_made_this_round": True,
  "usable_budget_tokens": usable,
  "quote_A_full_36_paired_rerun": {
     "design": "re-run all 18 executed C cells under v2 x 2 repeats = 36 calls (full T+/T0/T- x R0/R1 x 2 structure for F04/F05/F11).",
     "estimated_new_tokens_mean": round(full_new), "estimated_new_tokens_conservative": round(full_new_consv),
     "C_used_so_far": C, "old_plus_new_vs_subcap": {"sum": round(old_plus_new), "C_subcap": C_SUBCAP,
        "exceeds_subcap": old_plus_new > C_SUBCAP, "subcap_topup_needed_tokens": topup_needed},
     "requires": "an explicit user sub-cap top-up (>= ~%d tokens, plus a retry/unknown reserve); does NOT fit the current C sub-cap." % topup_needed,
     "will_run": False},
  "quote_B_within_balance_process_acceptance": {
     "design": "keep a chosen family's full T+/T0/T- x R0/R1 x 2 structure (12 calls/family); size to the usable balance under a CONSERVATIVE per-call reserve.",
     "per_call_reserve_used": max_call, "usable_budget": usable,
     "families_that_fit_conservative": fit_families_consv, "families_that_fit_mean": fit_families_mean,
     "calls_if_%d_families" % max(fit_families_consv,1): 12 * max(fit_families_consv,1),
     "est_tokens_conservative": 12 * max(fit_families_consv,1) * max_call,
     "claim_scope": "engineering-behaviour check ONLY; does NOT claim three-task coverage or any statistical conclusion.",
     "will_run": False},
  "note": "usable = min of applicable caps = %d. Means are planning only; no plan is guaranteed under cap. "
          "No cap is raised by this file; a top-up or any cross-model run needs explicit user model+amount authorization." % usable,
}
(HERE/"repair/budget_quotes.json").write_text(json.dumps(quotes, ensure_ascii=False, indent=2))
print(f"mechanism remaining={mech_remaining:,}  C-subcap remaining={c_remaining:,}  usable=min={usable:,}")
print(f"per-call mean={mean_call} max={max_call}")
print(f"Quote A full 36 rerun: new~{round(full_new):,} (consv {round(full_new_consv):,}); old+new={round(old_plus_new):,} vs subcap {C_SUBCAP:,} -> topup {topup_needed:,}")
print(f"Quote B within-balance: families fit (conservative)={fit_families_consv}, (mean)={fit_families_mean}; calls={12*max(fit_families_consv,1)}")
