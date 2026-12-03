"""C-stage: process-calibration run of experiment Cal on EXISTING model gpt-6.1-sol (GPT v4 plan section 3). NO new models.

Pre-selects 3 families (1 per inference type, by seed=20261204 -- NOT by difficulty/success) from the frozen
cal_manifest.jsonl, and runs: 3 families x 3 units (T+/T0/T-) x 2 rules (R0/R1) x 2 byte-identical repeats = 36 calls.
Purpose: verify the execution/logging/scoring pipeline, NOT to decide science from 3 families.

- interleaved (all cells repeat 0, then repeat 1), each call an independent session, byte-identical repeats.
- resumable (skips (full_request_sha256, replicate) in runlog_cal.jsonl); TOKEN_CAP 300,000 (section 3); reserve before call.
- up to 2 retries per cell; parse failure -> label null (NOT coerced); provider request_id/seed/cache -> unavailable.
- usage -> data_v06_pilot/usage.jsonl, purpose 'dlc_...'. first-10 error>10%/invalid>20% stop.

Usage: run_cal.py [--limit N] [--dry-run]
"""
import argparse, json, sys, random, collections
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json  # noqa: E402

MANIFEST = HERE / "cal_manifest.jsonl"
RUNLOG = HERE / "results/runlog_cal.jsonl"
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
MODEL = "gpt-6.1-sol"; MAXTOK = 1200; REPLICATES = 2; TOKEN_CAP = 300_000; SEED = 20261204
VALID = ("supported", "contradicted", "insufficient")


def tokens_used(prefix="dlc_"):
    if not USAGE.exists(): return 0
    t = 0
    for l in USAGE.open(encoding="utf8"):
        try: r = json.loads(l)
        except Exception: continue
        if str(r.get("purpose", "")).startswith(prefix) and r.get("usage"):
            t += r["usage"].get("total_tokens", 0)
    return t


def select_families(cells):
    by_type = collections.defaultdict(set)
    for c in cells:
        by_type[c["type"]].add(c["family_id"])
    rng = random.Random(SEED)
    chosen = {}
    for t in ("direct", "integration", "multi_req"):
        fams = sorted(by_type[t]); chosen[t] = rng.choice(fams)
    return chosen


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--limit", type=int); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    cells = [json.loads(l) for l in MANIFEST.open(encoding="utf8") if l.strip()]
    chosen = select_families(cells)
    sel = set(chosen.values())
    cells = [c for c in cells if c["family_id"] in sel]
    rng = random.Random(SEED + 1); order = cells[:]; rng.shuffle(order)
    todo = [(c, rep) for rep in range(REPLICATES) for c in order]

    RUNLOG.parent.mkdir(exist_ok=True)
    done = set()
    if RUNLOG.exists():
        for l in RUNLOG.open(encoding="utf8"):
            r = json.loads(l); done.add((r["full_request_sha256"], r["replicate"]))
    todo = [(c, rep) for c, rep in todo if (c["full_request_sha256"], rep) not in done]
    if a.limit: todo = todo[: a.limit]

    print(f"selected families (1/type by seed): {chosen}")
    print(f"cells: {len(cells)}; planned calls: {len(cells)*REPLICATES}; done: {len(done)}; to run: {len(todo)}; "
          f"tokens(dlc_): {tokens_used():,}; cap {TOKEN_CAP:,}", flush=True)
    if a.dry_run:
        print("units:", collections.Counter((c["family_id"], c["unit"]) for c in cells)); return

    n = errors = invalid = 0
    for c, rep in todo:
        if tokens_used() >= TOKEN_CAP:
            print(f"TOKEN CAP reached; stop after {n}", flush=True); break
        purpose = f"dlc_{c['family_id']}_{c['unit']}_{c['rule']}_{rep}"
        raw = err = None; tries = 0
        while tries < 3:
            raw, err = call(c["system"], c["user"], endpoint="read", model=MODEL, max_tokens=MAXTOK, purpose=purpose)
            tries += 1
            if not err: break
        parsed = parse_json(raw) or {}; label = parsed.get("label")
        if err: errors += 1
        if label not in VALID: invalid += 1
        cites = [{"source_id": x.get("source_id") or x.get("passage_id"), "quote": x.get("quote")}
                 for x in (parsed.get("citations") or []) if isinstance(x, dict)]
        rec = {"cell": c["cell"], "family_id": c["family_id"], "type": c["type"], "deal": c["deal"],
               "unit": c["unit"], "rule": c["rule"], "replicate": rep,
               "full_request_sha256": c["full_request_sha256"], "user_sha256": c["user_sha256"],
               "model": MODEL, "params": c["params"], "scorer_version": c["scorer_version"],
               "expected_label_provisional": c["expected_label_provisional"], "independent": c["independent"],
               "label": label if label in VALID else None, "raw_label": label,
               "evidence_sufficient": parsed.get("evidence_sufficient"), "criteria": parsed.get("criteria"),
               "missing_requirements": parsed.get("missing_requirements"), "citations": cites,
               "brief_reason": parsed.get("brief_reason"), "parse_ok": label in VALID, "retries": tries - 1,
               "error": err, "provider_request_id": "unavailable", "provider_seed": "unavailable",
               "provider_cache_info": "unavailable", "raw": raw}
        with RUNLOG.open("a", encoding="utf8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        if n >= 10 and (errors / n > 0.10 or invalid / n > 0.20):
            print(f"STOP: error {errors}/{n} invalid {invalid}/{n} too high", flush=True); break
        if n % 10 == 0:
            print(f"  {n}/{len(todo)} tokens {tokens_used():,} last {c['cell']}#{rep}->{label} err={err}", flush=True)
    print(f"done: {n} new; errors={errors} invalid={invalid}; tokens(dlc_) {tokens_used():,}", flush=True)


if __name__ == "__main__":
    main()
