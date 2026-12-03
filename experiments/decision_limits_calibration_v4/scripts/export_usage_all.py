"""Re-export ALL decision-limits per-call usage, including the dls_ (experiment S) family that the
v3 exporter omitted (GPT v4 plan section 1.3). NO API.

Fix vs v3 export_usage.py:
  - v3 fam() had no 'dls_' branch AND was run BEFORE experiment S executed, so the committed
    usage_decision_limits.jsonl (364 rows) contained 0 S rows. This re-export adds dls_ and is run
    after S, so S's success/failure/retry rows are captured.
  - Every attempt row from data_v06_pilot/usage.jsonl is kept VERBATIM, including errored attempts
    with empty usage (retries). Provider did not return request_id/seed/cache-routing -> 'unavailable'.
  - Reconciliation separates: attempts (log rows) vs charged rows (non-empty usage) vs final runlog
    records; missing/zero-usage rows are reported explicitly and NEVER auto-counted as 0 tokens silently.

Writes ../results/usage_all.jsonl, ../results/usage_reconciliation.json.
"""
import json, collections
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
V3 = PROJ / "experiments/decision_limits_mechanism_v3"
OUTR = HERE / "results"; OUTR.mkdir(parents=True, exist_ok=True)

def fam(p):
    p = str(p or "")
    if p.startswith("dls_"):  return "dls_experiment_S"
    if p.startswith("dlm2_"): return "dlm2_mechanism_v2"
    if p.startswith("dl2_"):  return "dl2_stage2"
    if p.startswith("decision_limits"): return "decision_limits_ping"
    return None

rows = [json.loads(l) for l in USAGE.open(encoding="utf8") if l.strip()]
export, agg = [], collections.defaultdict(lambda: {"attempts": 0, "charged_rows": 0, "errored_attempts": 0,
                                                   "empty_usage_rows": 0, "prompt_tokens": 0, "completion_tokens": 0,
                                                   "total_tokens": 0, "cached_tokens": 0, "reasoning_tokens": 0})
for r in rows:
    f = fam(r.get("purpose"))
    if not f:
        continue
    u = r.get("usage") or {}
    has_usage = bool(u) and "total_tokens" in u
    rec = {"t": r.get("t"), "endpoint": r.get("endpoint"), "model": r.get("model"),
           "purpose": r.get("purpose"), "error": r.get("error"),
           "prompt_tokens": u.get("prompt_tokens") if has_usage else None,
           "completion_tokens": u.get("completion_tokens") if has_usage else None,
           "total_tokens": u.get("total_tokens") if has_usage else None,
           "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens") if has_usage else None,
           "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens") if has_usage else None,
           "provider_request_id": "unavailable", "provider_seed": "unavailable", "provider_cache_routing": "unavailable",
           "family": f}
    export.append(rec)
    a = agg[f]
    a["attempts"] += 1
    if r.get("error"): a["errored_attempts"] += 1
    if has_usage:
        a["charged_rows"] += 1
        a["prompt_tokens"] += u.get("prompt_tokens", 0); a["completion_tokens"] += u.get("completion_tokens", 0)
        a["total_tokens"] += u.get("total_tokens", 0)
        a["cached_tokens"] += (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0)
        a["reasoning_tokens"] += (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0)
    else:
        a["empty_usage_rows"] += 1

export.sort(key=lambda x: (x["family"], x["t"]))
(OUTR / "usage_all.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in export) + "\n")

# cross-check S against runlog_s.jsonl final records
runlog = V3 / "results/runlog_s.jsonl"
s_final = sum(1 for _ in runlog.open(encoding="utf8")) if runlog.exists() else 0
s_retries = sum(r.get("retries", 0) for r in (json.loads(l) for l in runlog.open(encoding="utf8"))) if runlog.exists() else 0

recon = {
  "source_file": "data_v06_pilot/usage.jsonl",
  "note": "provider-reported usage only; NOT third-party billing confirmation; NO USD unit price recorded -> USD cost unknown. Empty-usage rows are errored attempts (retried); they are reported, never silently counted as 0 and never dropped.",
  "families": {k: dict(v) for k, v in agg.items()},
  "experiment_S_crosscheck": {
     "usage_log_attempts_dls": agg["dls_experiment_S"]["attempts"],
     "usage_log_charged_rows_dls": agg["dls_experiment_S"]["charged_rows"],
     "usage_log_errored_attempts_dls": agg["dls_experiment_S"]["errored_attempts"],
     "runlog_final_records": s_final, "runlog_retry_count": s_retries,
     "expected_attempts = final + retries": s_final + s_retries,
     "matches": (s_final + s_retries) == agg["dls_experiment_S"]["attempts"],
     "S_total_tokens": agg["dls_experiment_S"]["total_tokens"]},
  "grand_total_tokens_all_families": sum(v["total_tokens"] for v in agg.values()),
  "grand_total_attempts": sum(v["attempts"] for v in agg.values()),
  "mechanism_budget_1_8M": {"mechanism_v2_used": agg["dlm2_mechanism_v2"]["total_tokens"],
     "experiment_S_used": agg["dls_experiment_S"]["total_tokens"],
     "mechanism_used_v2_plus_S": agg["dlm2_mechanism_v2"]["total_tokens"] + agg["dls_experiment_S"]["total_tokens"],
     "mechanism_remaining_if_verified": 1_800_000 - (agg["dlm2_mechanism_v2"]["total_tokens"] + agg["dls_experiment_S"]["total_tokens"])},
  "cumulative_2a_cap": 5_500_000,
}
(OUTR / "usage_reconciliation.json").write_text(json.dumps(recon, ensure_ascii=False, indent=2))

for f, v in agg.items():
    print(f"{f:22s} attempts={v['attempts']:4d} charged={v['charged_rows']:4d} errored={v['errored_attempts']} "
          f"empty={v['empty_usage_rows']} total_tokens={v['total_tokens']:,}")
print(f"\nS cross-check: log attempts={agg['dls_experiment_S']['attempts']} = runlog final {s_final} + retries {s_retries}? "
      f"{recon['experiment_S_crosscheck']['matches']}")
print(f"S total tokens={agg['dls_experiment_S']['total_tokens']:,}")
print(f"mechanism used v2+S={recon['mechanism_budget_1_8M']['mechanism_used_v2_plus_S']:,} "
      f"remaining of 1.8M={recon['mechanism_budget_1_8M']['mechanism_remaining_if_verified']:,}")
print(f"grand total all families: {recon['grand_total_tokens_all_families']:,} tokens over {recon['grand_total_attempts']} attempts")
