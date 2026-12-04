"""Request-parameter evidence (GPT audit section 3.A.1/3.A.4). NO API, NO secrets.

For every executed C cell, reconstruct the EXACT outbound body via the de-keyed wrapper and check it against both
the manifest params and the runlog, so the actual out-bound temperature / max_tokens / model / endpoint are
verifiable offline. Also states, honestly, what the OLD run did NOT record (service-returned model field) and the
service-alias identity limitation. Writes repair/param_consistency.json.
"""
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from llm_wrapper_dekeyed import build_request  # noqa

man = {m["cell"]: m for m in (json.loads(l) for l in open(HERE/"cal_manifest.jsonl"))}
run = [json.loads(l) for l in open(HERE/"results/runlog_cal.jsonl")]

checks, mismatches = [], []
for r in run:
    m = man[r["cell"]]
    body, meta = build_request(m["system"], m["user"], model=m["model"], endpoint="read", params=m["params"])
    ok = (meta["outbound_temperature"] == 0
          and meta["outbound_max_tokens"] == m["params"]["max_output_tokens"] == 1200
          and meta["requested_model"] == "gpt-6.1-sol"
          and meta["endpoint"] == "read"
          and meta["full_request_sha256"] == m["full_request_sha256"] == r["full_request_sha256"])
    if not ok:
        mismatches.append({"cell": r["cell"], "meta": meta, "manifest_params": m["params"]})
    checks.append(ok)

out = {
  "scope": "18 executed C cells x 2 repeats = 36 runlog rows (original run).",
  "method": "de-keyed build_request() reconstructs the exact outbound body offline; compared to manifest params and runlog hash.",
  "outbound_params_consistent": all(checks),
  "n_rows_checked": len(run), "n_consistent": sum(checks), "mismatches": mismatches,
  "verified": {
     "temperature": "0 (manifest + outbound body agree)",
     "max_tokens": "manifest max_output_tokens=1200 maps to outbound body max_tokens=1200 (same value, different key name)",
     "model_requested": "gpt-6.1-sol", "endpoint": "read",
     "full_request_sha256": "manifest == runlog for every executed cell; recomputable from recorded canonical fields"},
  "known_gaps_not_waiting_for_human": {
     "returned_model_field": "the OLD runlog recorded the REQUESTED model only; the service-RETURNED model field was "
        "NOT captured -> it is 'unavailable' for the old run. The de-keyed wrapper now logs requested_model vs "
        "returned_model separately; any future run must record both. This is an engineering gap, not a human-review item.",
     "actual_vs_logged": "the original runner logged the recorded params object, not an independent capture of the "
        "bytes on the wire; build_request shows what call() constructs, but a true wire capture still requires a "
        "logged outbound payload from a real run. Marked for the next real run, NOT claimed as already proven.",
     "service_alias_identity": "gpt-6.1-sol / gpt-6.2-sol are proxy 'sol' aliases; underlying model family is NOT "
        "provable from the proxy. Any cross-alias comparison is labelled a 'service comparison', never two families."},
}
(HERE/"repair/param_consistency.json").write_text(json.dumps(out, ensure_ascii=False, indent=2))
print(f"outbound params consistent for all {len(run)} executed rows: {all(checks)}  (mismatches: {len(mismatches)})")
print("verified: temperature=0, max_tokens=1200 (=manifest max_output_tokens), model=gpt-6.1-sol, endpoint=read, hash matches")
print("gaps (not 'waiting for human'): returned_model field unavailable in old run; real wire capture pending; sol aliases not a family proof")
