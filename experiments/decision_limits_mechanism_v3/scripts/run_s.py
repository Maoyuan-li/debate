"""Run experiment S against gpt-6.1-sol (READ endpoint, temperature 0). Reads FROZEN input_manifest_s.jsonl.

GPT v3 plan sections 4.3 / 6:
- 48 cells (root x C x R x E); 3 BYTE-IDENTICAL replicates each = 144 calls.
- Interleaved: run replicate 0 of all cells (in a fixed seed-shuffled order), then replicate 1, then 2 --
  never finish one condition before another. Each call is an independent request (no carried state).
- Resumable: skips (full_request_sha256, replicate) already in runlog_s.jsonl.
- TOKEN_CAP = 1,000,000 = min(1.0M GPT cap, mechanism remaining 1,252,466). Reserve before each call; hard stop.
- Up to 2 retries per cell on transport error; a parse failure is stored as label=null (NOT coerced to insufficient).
- Error monitoring: after >=10 calls, stop if error-rate >10% or invalid-rate >20%; re-check every 10.
- Usage appended to data_v06_pilot/usage.jsonl with purpose 'dls_...' (never key/prompt text).
- Provider request_id / seed / cache-routing are not exposed by the harness -> recorded as "unavailable".

Usage: run_s.py [--limit N] [--dry-run]
"""
import argparse, json, sys, random, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json  # noqa: E402

MANIFEST = HERE / "input_manifest_s.jsonl"
RUNLOG = HERE / "results/runlog_s.jsonl"
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
MODEL = "gpt-6.1-sol"
MAXTOK = 1200
REPLICATES = 3
TOKEN_CAP = 1_000_000
SEED = 20261204
VALID = ("supported", "contradicted", "insufficient")


def tokens_used(prefix="dls_"):
    if not USAGE.exists():
        return 0
    t = 0
    for l in USAGE.open(encoding="utf8"):
        try:
            r = json.loads(l)
        except Exception:
            continue
        if str(r.get("purpose", "")).startswith(prefix) and r.get("usage"):
            t += r["usage"].get("total_tokens", 0)
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    cells = [json.loads(l) for l in MANIFEST.open(encoding="utf8") if l.strip()]
    rnd = random.Random(SEED)
    order = cells[:]; rnd.shuffle(order)
    todo = [(c, rep) for rep in range(REPLICATES) for c in order]   # interleaved: all cells rep0, then rep1, rep2

    RUNLOG.parent.mkdir(exist_ok=True)
    done = set()
    if RUNLOG.exists():
        for l in RUNLOG.open(encoding="utf8"):
            r = json.loads(l)
            done.add((r["full_request_sha256"], r["replicate"]))
    todo = [(c, rep) for c, rep in todo if (c["full_request_sha256"], rep) not in done]
    if a.limit:
        todo = todo[: a.limit]

    print(f"cells: {len(cells)}; planned calls: {len(cells)*REPLICATES}; already done: {len(done)}; "
          f"to run now: {len(todo)}; tokens used (dls_): {tokens_used():,}; cap {TOKEN_CAP:,}", flush=True)
    if a.dry_run:
        import collections
        byRE = collections.Counter((c["C"], c["R"], c["E"]) for c in cells)
        print("cells by (C,R,E):", dict(byRE))
        print("first 3 interleaved:", [(c["cell"], rep) for c, rep in todo[:3]])
        return

    n = errors = invalid = 0
    for c, rep in todo:
        if tokens_used() >= TOKEN_CAP:
            print(f"TOKEN CAP {TOKEN_CAP:,} reached; stopping after {n} new calls", flush=True)
            break
        purpose = f"dls_{c['root_id']}_{c['C']}_{c['R']}_{c['E']}_{rep}"
        raw, err, tries = None, None, 0
        while tries < 3:
            raw, err = call(c["system"], c["user"], endpoint="read", model=MODEL, max_tokens=MAXTOK, purpose=purpose)
            tries += 1
            if not err:
                break
        parsed = parse_json(raw) or {}
        label = parsed.get("label")
        if err:
            errors += 1
        if label not in VALID:
            invalid += 1
        cites = [{"source_id": x.get("source_id") or x.get("passage_id"), "quote": x.get("quote")}
                 for x in (parsed.get("citations") or []) if isinstance(x, dict)]
        rec = {"cell": c["cell"], "root_id": c["root_id"], "item_id": c["item_id"], "layer": c["layer"],
               "C": c["C"], "R": c["R"], "E": c["E"], "replicate": rep,
               "full_request_sha256": c["full_request_sha256"], "user_sha256": c["user_sha256"],
               "model": MODEL, "params": c["params"], "scorer_version": c["scorer_version"],
               "expected_label_provisional": c["expected_label_provisional"], "adjudicable": c["adjudicable"],
               "label": label if label in VALID else None, "raw_label": label,
               "evidence_sufficient": parsed.get("evidence_sufficient"),
               "criteria": parsed.get("criteria"), "missing_requirements": parsed.get("missing_requirements"),
               "citations": cites, "brief_reason": parsed.get("brief_reason"),
               "parse_ok": label in VALID, "retries": tries - 1, "error": err,
               "provider_request_id": "unavailable", "provider_seed": "unavailable", "provider_cache_info": "unavailable",
               "raw": raw}
        with RUNLOG.open("a", encoding="utf8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        if n >= 10 and (errors / n > 0.10 or invalid / n > 0.20):
            print(f"STOP: error-rate {errors}/{n} or invalid-rate {invalid}/{n} too high; inspect before continuing", flush=True)
            break
        if n % 10 == 0:
            print(f"  {n}/{len(todo)} done; tokens {tokens_used():,}; last {c['cell']}#{rep} -> {label} err={err}", flush=True)
    print(f"done: {n} new calls; errors={errors} invalid={invalid}; tokens used (dls_) {tokens_used():,}", flush=True)


if __name__ == "__main__":
    main()
