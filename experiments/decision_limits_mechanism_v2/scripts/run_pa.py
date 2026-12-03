"""Run mechanism experiments P and A against gpt-6.1-sol (READ endpoint). Reads the FROZEN input_manifest.jsonl.

Per GPT v2 plan:
- replicates are BYTE-IDENTICAL input (P: 3x, A: 2x) -> measures pure run-to-run variation at temperature 0.
- inputs that share an input_sha256 (A0==P0, A4==A0) are called once at the max replicates needed; the log records all
  conditions that share the hash. A4==A0 is an extra replicate of A0, not a separate causal condition.
- resumable (skips (input_sha256, replicate) already in runlog_pa.jsonl), token cap, stop if early error rate too high.
- usage is appended to data_v06_pilot/usage.jsonl with purpose 'dlm2_...'; keys/prompt text are never logged there.

Usage: run_pa.py [--limit N] [--dry-run]
"""
import argparse, json, sys, collections
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
sys.path.insert(0, str(PROJ / "scripts"))
from v06_pilot_llm import call, parse_json  # noqa: E402

MANIFEST = HERE / "input_manifest.jsonl"
RUNLOG = HERE / "results/runlog_pa.jsonl"
USAGE = PROJ / "data_v06_pilot/usage.jsonl"
MODEL = "gpt-6.1-sol"
TOKEN_CAP = 1_500_000           # this P/A run; GPT cap is <=1.8M for P/A and <=5.5M cumulative (2a)
REPL = {"P0": 3, "P1": 3, "P2": 3, "A0": 2, "A1": 2, "A2": 2, "A3": 2, "A4": 2}

SYS = """You judge whether the provided PASSAGES establish a historical factual CLAIM about a company, as of the DECISION DATE.
Decide using ONLY the passages (excerpts from SEC filings dated on or before the decision date; each passage has a positional id and its source company, form and date) and no outside knowledge:
- "supported": the passages together state or clearly establish the claim as of the decision date;
- "contradicted": the passages state something that makes the claim false as of the decision date;
- "insufficient": the passages do not establish or refute the claim (this is correct when no passages are given, or when they are relevant but not enough).
Cite every passage you actually rely on by its id and an exact verbatim quote from that passage. If insufficient, you may still cite related or conflicting passages and explain why they are not enough; if you rely on nothing, give an empty citations list.
Return ONE JSON object only, no Markdown:
{"label": "supported" | "contradicted" | "insufficient", "evidence_sufficient": true | false, "missing_requirements": ["..."], "citations": [{"source_id": "P1", "quote": "..."}], "brief_reason": "..."}"""


def tokens_used(prefix="dlm2_"):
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

    rows = [json.loads(l) for l in MANIFEST.open(encoding="utf8") if l.strip()]
    # group by input hash -> conditions sharing it (same root)
    groups = {}
    for r in rows:
        g = groups.setdefault(r["input_sha256"], {"root": r["root_id"], "conds": [], "user": r["user"],
                                                   "passage_order": r["passage_order"], "claim": r["claim"], "cutoff": r["cutoff"]})
        g["conds"].append(r["condition"])
    # build the call list: (hash, replicate)
    todo = []
    for h, g in groups.items():
        nrep = max(REPL[c] for c in g["conds"])
        for rep in range(nrep):
            todo.append((h, rep))
    todo.sort(key=lambda x: (x[0], x[1]))

    RUNLOG.parent.mkdir(exist_ok=True)
    done = set()
    if RUNLOG.exists():
        for l in RUNLOG.open(encoding="utf8"):
            r = json.loads(l)
            done.add((r["input_sha256"], r["replicate"]))
    todo = [t for t in todo if t not in done]
    if a.limit:
        todo = todo[: a.limit]

    print(f"distinct frozen inputs: {len(groups)}; total replicate-calls planned: "
          f"{sum(max(REPL[c] for c in g['conds']) for g in groups.values())}; "
          f"already done: {len(done)}; to run now: {len(todo)}; tokens used (dlm2_): {tokens_used():,}", flush=True)
    if a.dry_run:
        cc = collections.Counter(c for g in groups.values() for c in g["conds"])
        print("conditions across roots:", dict(cc))
        for h, g in list(groups.items())[:3]:
            print(f"  {g['root']} conds={sorted(g['conds'])} nrep={max(REPL[c] for c in g['conds'])} hash={h[:12]}")
        return

    n, errors, invalid = 0, 0, 0
    for h, rep in todo:
        if tokens_used() >= TOKEN_CAP:
            print(f"TOKEN CAP {TOKEN_CAP:,} reached; stopping after {n} new calls", flush=True)
            break
        g = groups[h]
        primary = sorted(g["conds"])[0]  # representative condition for the purpose tag
        raw, err = call(SYS, g["user"], endpoint="read", model=MODEL, max_tokens=1200,
                        purpose=f"dlm2_{g['root']}_{primary}_{rep}")
        parsed = parse_json(raw) or {}
        label = parsed.get("label")
        if err:
            errors += 1
        if label not in ("supported", "contradicted", "insufficient"):
            invalid += 1
        cites = [{"source_id": c.get("source_id") or c.get("passage_id"), "quote": c.get("quote")}
                 for c in (parsed.get("citations") or []) if isinstance(c, dict)]
        rec = {"root_id": g["root"], "input_sha256": h, "conditions": sorted(g["conds"]), "replicate": rep,
               "claim": g["claim"], "cutoff": g["cutoff"], "passage_order": g["passage_order"],
               "model": MODEL, "label": label, "evidence_sufficient": parsed.get("evidence_sufficient"),
               "missing_requirements": parsed.get("missing_requirements"),
               "citations": cites, "brief_reason": parsed.get("brief_reason"), "raw": raw, "error": err}
        with RUNLOG.open("a", encoding="utf8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        n += 1
        if n <= 50 and n >= 10 and (errors / n > 0.10 or invalid / n > 0.20):
            print(f"STOP: early error rate {errors}/{n} or invalid {invalid}/{n} too high; inspect before continuing", flush=True)
            break
        if n % 10 == 0:
            print(f"  {n}/{len(todo)} done; tokens {tokens_used():,}; last {g['root']}/{primary}#{rep} -> {label} err={err}", flush=True)
    print(f"done: {n} new calls; errors={errors} invalid={invalid}; tokens used (dlm2_) {tokens_used():,}", flush=True)


if __name__ == "__main__":
    main()
