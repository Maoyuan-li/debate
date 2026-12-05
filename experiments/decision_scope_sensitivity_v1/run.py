"""Run the evidence-scope sensitivity experiment on gpt-6.1-sol (READ endpoint).

5 conditions x REPEATS (default 3), interleaved (round-robin across conditions each repeat; GPT §5 point 3).
temperature 0 (the call() helper sets it). Records raw model output, parsed JSON, and per-call token usage
(from data_v06_pilot/usage.jsonl, purpose-tagged 'dlscope_'). No budget cap (user: no token cap).
"""
import json, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))        # canonical repo root
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import call, parse_json                      # noqa: E402

USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")
REPEATS = int(os.environ.get("SCOPE_REPEATS", "3"))

def usage_total(prefix):
    if not os.path.exists(USAGE): return (0, 0)
    n = tok = 0
    for line in open(USAGE):
        try: r = json.loads(line)
        except Exception: continue
        if str(r.get("purpose", "")).startswith(prefix):
            n += 1; tok += (r.get("usage") or {}).get("total_tokens", 0) or 0
    return (n, tok)

def main():
    rows = [json.loads(l) for l in open(os.path.join(HERE, "frozen_inputs.jsonl"))]
    rawdir = os.path.join(HERE, "model_raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    before = usage_total("dlscope_")
    results = []
    for rep in range(1, REPEATS + 1):                 # interleave: all conditions each repeat
        for r in rows:
            cid = r["condition_id"]; purpose = f"dlscope_{cid}_r{rep}"
            raw, err = call(r["system"], r["user"], endpoint="read", max_tokens=600, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"condition_id": cid, "repeat": rep, "input_sha256": r["input_sha256"],
                   "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            st = (parsed or {}).get("status"); sc = (parsed or {}).get("scope_of_90pct")
            print(f"  {cid:<20} r{rep}  status={st}  scope={sc}  err={err}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "run_results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    after = usage_total("dlscope_")
    print(f"\nTOTAL dlscope_ calls={after[0]-before[0]}  new metered tokens={after[1]-before[1]}")

if __name__ == "__main__":
    main()
