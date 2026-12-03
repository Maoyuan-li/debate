#!/usr/bin/env python3
"""Offline reconciliation of stage2 billed calls vs runlog records vs README claims.
Reads only existing artifacts; makes no API calls."""
import json, collections, hashlib
from pathlib import Path

ROOT = Path("/Users/lmy/Documents/Codex/2026-10-31/m-a-disclosurebench-agents-md-codex")
S2 = ROOT / "experiments/decision_limits_pilot_v1/stage2"
USAGE = ROOT / "data_v06_pilot/usage.jsonl"
RUNLOG = S2 / "results/runlog.jsonl"
SCORED = S2 / "results/per_call_scored.jsonl"
PROPS = S2 / "data/propositions.json"

def loadl(p):
    return [json.loads(l) for l in p.open(encoding="utf8") if l.strip()]

# ---- usage.jsonl (billing ledger) ----
usage = loadl(USAGE)
dl2 = [r for r in usage if str(r.get("purpose","")).startswith("dl2_")]
non_dl2 = [r for r in usage if not str(r.get("purpose","")).startswith("dl2_")]
tot = sum((r.get("usage") or {}).get("total_tokens",0) for r in dl2)
ptot = sum((r.get("usage") or {}).get("prompt_tokens",0) for r in dl2)
ctot = sum((r.get("usage") or {}).get("completion_tokens",0) for r in dl2)
errs = [r for r in dl2 if r.get("error")]
purpose_counts = collections.Counter(r["purpose"] for r in dl2)
dup_purposes = {k:v for k,v in purpose_counts.items() if v>1}
# purposes with zero-usage (failed, uncharged) vs charged
zero_usage = [r for r in dl2 if not (r.get("usage") or {}).get("total_tokens")]

print("="*70)
print("USAGE LEDGER (data_v06_pilot/usage.jsonl)")
print("="*70)
print(f"total usage rows (all purposes): {len(usage)}")
print(f"  non-dl2 rows (other project work): {len(non_dl2)}")
print(f"  dl2_ rows (THIS stage2, = billed call attempts): {len(dl2)}")
print(f"dl2 tokens: total={tot:,}  prompt(input)={ptot:,}  completion(output)={ctot:,}")
print(f"dl2 rows with error!=null: {len(errs)}")
for r in errs:
    print(f"    ERROR {r['error']}  {r['purpose']}  usage={r.get('usage')}")
print(f"dl2 rows with zero/empty usage (failed, likely uncharged): {len(zero_usage)}")
print(f"distinct dl2 purposes (prop_cond_sample keys ever called): {len(purpose_counts)}")
print(f"purposes called MORE THAN ONCE (reruns): {len(dup_purposes)}")
for k,v in sorted(dup_purposes.items()):
    print(f"    x{v}  {k}")

# ---- runlog.jsonl (final kept records) ----
run = loadl(RUNLOG)
keys = [(r["proposition_id"], r["condition"], r["sample"]) for r in run]
by_cond = collections.Counter(r["condition"] for r in run)
dup_keys = {k:v for k,v in collections.Counter(keys).items() if v>1}
run_err = [r for r in run if r.get("error")]
print()
print("="*70)
print("RUNLOG (results/runlog.jsonl) — final kept records")
print("="*70)
print(f"records: {len(run)}   unique (prop,cond,sample) keys: {len(set(keys))}")
print(f"duplicate keys in runlog: {len(dup_keys)}  {dup_keys if dup_keys else ''}")
print(f"records with error!=null: {len(run_err)}")
print("by condition:")
for c,n in sorted(by_cond.items()):
    print(f"    {c:16s} {n}")

# ---- per_call_scored.jsonl ----
sc = loadl(SCORED)
sc_cond = collections.Counter(r.get("condition") for r in sc)
print()
print("="*70)
print("SCORED (results/per_call_scored.jsonl)")
print("="*70)
print(f"scored records: {len(sc)}")
for c,n in sorted(sc_cond.items()):
    print(f"    {c}: {n}" for c in [c])
print("by condition:", dict(sc_cond))

# ---- propositions ----
props = loadl(PROPS) if PROPS.suffix==".jsonl" else json.load(PROPS.open(encoding="utf8"))
if isinstance(props, dict):
    props = props.get("propositions", list(props.values()))
n_props = len(props)
inmain = [p for p in props if p.get("include_in_main")]
dec = [p for p in props if p.get("include_in_main") and p.get("corpus_status_c2")=="supported"]
berr = [p for p in props if p.get("benchmark_error")]
print()
print("="*70)
print("PROPOSITIONS (data/propositions.json)")
print("="*70)
print(f"total propositions: {n_props}")
print(f"include_in_main: {len(inmain)}")
print(f"decidable (include_in_main and corpus_status_c2==supported): {len(dec)}")
print(f"benchmark_error flagged: {len(berr)}")

# ---- reconciliation arithmetic ----
print()
print("="*70)
print("RECONCILIATION")
print("="*70)
print(f"README claims: 215 calls, 1,143,034 total tokens")
print(f"Ledger dl2 billed attempts: {len(dl2)}  (= 215 first run + reruns)")
print(f"Ledger dl2 total tokens: {tot:,}")
print(f"Final runlog records kept: {len(run)}")
print(f"=> billed attempts - kept records = {len(dl2)-len(run)} (superseded short-Oracle + errored + reruns)")
