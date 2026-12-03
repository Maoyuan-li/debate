"""Export verifiable per-call usage for the decision-limits work (GPT v3 plan section 6 precondition).

NO API. Reads the real data_v06_pilot/usage.jsonl (appended live by every call; it stores t, endpoint,
model, purpose, error, and the provider-returned usage object -- never the key or the prompt text).

Writes ../results/usage_decision_limits.jsonl  : every stage2 (dl2_*) and mechanism (dlm2_*) row, verbatim.
Writes ../results/usage_reconciliation.json    : per-family counts and token sums, so GPT can recompute.

Families:
  dl2_*  = stage2 (decision_limits pilot v1 experiment) calls
  dlm2_* = mechanism v2 experiment P/A calls
These are provider-reported usage, NOT a third-party billing confirmation and NOT a USD cost
(no unit price is recorded anywhere in the repo or .env; cost remains unknown).
"""
import json, collections
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
OUTR = HERE / "results"; OUTR.mkdir(parents=True, exist_ok=True)

rows = [json.loads(l) for l in USAGE.open(encoding="utf8") if l.strip()]

def fam(p):
    p = str(p or "")
    if p.startswith("dlm2_"): return "dlm2_mechanism_v2"
    if p.startswith("dl2_"):  return "dl2_stage2"
    if p.startswith("decision_limits"): return "decision_limits_ping"
    return None

export, agg = [], collections.defaultdict(lambda: {"calls": 0, "errors": 0, "prompt_tokens": 0,
                                                   "completion_tokens": 0, "total_tokens": 0,
                                                   "cached_tokens": 0, "reasoning_tokens": 0})
for r in rows:
    f = fam(r.get("purpose"))
    if not f:
        continue
    u = r.get("usage") or {}
    rec = {"t": r.get("t"), "endpoint": r.get("endpoint"), "model": r.get("model"),
           "purpose": r.get("purpose"), "error": r.get("error"),
           "prompt_tokens": u.get("prompt_tokens", 0), "completion_tokens": u.get("completion_tokens", 0),
           "total_tokens": u.get("total_tokens", 0),
           "cached_tokens": (u.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
           "reasoning_tokens": (u.get("completion_tokens_details") or {}).get("reasoning_tokens", 0),
           "family": f}
    export.append(rec)
    a = agg[f]
    a["calls"] += 1
    a["errors"] += 1 if r.get("error") else 0
    for k in ("prompt_tokens", "completion_tokens", "total_tokens"):
        a[k] += rec[k]
    a["cached_tokens"] += rec["cached_tokens"]; a["reasoning_tokens"] += rec["reasoning_tokens"]

export.sort(key=lambda x: (x["family"], x["t"]))
(OUTR / "usage_decision_limits.jsonl").write_text(
    "\n".join(json.dumps(x, ensure_ascii=False) for x in export) + "\n")

grand = {"calls": sum(a["calls"] for a in agg.values()),
         "total_tokens": sum(a["total_tokens"] for a in agg.values())}
recon = {"source_file": "data_v06_pilot/usage.jsonl",
         "note": "provider-reported usage only; NOT third-party billing confirmation; NO USD unit price recorded -> USD cost unknown",
         "families": dict(agg), "grand_total": grand,
         "mechanism_v2_cap": 1_800_000, "cumulative_2a_cap": 5_500_000,
         "mechanism_v2_used": agg["dlm2_mechanism_v2"]["total_tokens"],
         "mechanism_v2_remaining_if_verified": 1_800_000 - agg["dlm2_mechanism_v2"]["total_tokens"]}
(OUTR / "usage_reconciliation.json").write_text(json.dumps(recon, ensure_ascii=False, indent=2))

for f, a in agg.items():
    print(f"{f:22s} calls={a['calls']:4d} errors={a['errors']} "
          f"prompt={a['prompt_tokens']:,} completion={a['completion_tokens']:,} total={a['total_tokens']:,} "
          f"(cached={a['cached_tokens']:,} reasoning={a['reasoning_tokens']:,})")
print(f"\nGRAND: calls={grand['calls']} total_tokens={grand['total_tokens']:,}")
print(f"mechanism v2 used={recon['mechanism_v2_used']:,}  remaining of 1.8M={recon['mechanism_v2_remaining_if_verified']:,}")
print("WROTE results/usage_decision_limits.jsonl, results/usage_reconciliation.json")
