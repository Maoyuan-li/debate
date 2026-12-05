"""Loose-framing control: does the Boeing scope error reproduce when the task does NOT foreground
scope (no 'consolidated' in the proposition, no 'be explicit about segment vs company' instruction,
timeline-style output schema)? This isolates whether the timeline-v2 anomaly was task-framing driven.

C6_loose_trunc   : loose proposition + the header-truncated BDS fragment (reproduce-attempt)
C7_loose_scoped  : loose proposition + the scope-completed BDS fragment (does header still fix it?)
3 repeats each, interleaved, gpt-6.1-sol READ, temperature 0. purpose 'dlscope_'.
Scope handling is read from the free-text reason (no scope field is requested — that would re-foreground scope).
"""
import json, os, sys, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import call, parse_json                      # noqa: E402
import build_inputs as B                                        # noqa: E402

SYS_LOOSE = ("You are assessing one proposition about a company using ONLY the provided excerpt(s) from its SEC "
             "filing, as of the stated date. Return ONLY the requested JSON.")
PROP_LOOSE = "The U.S. government is the source of approximately 90% of Boeing's revenue."

def user_loose(parts):
    return "\n".join([
        "COMPANY: The Boeing Company. DECISION DATE: 2023-07-31.",
        f"PROPOSITION: {PROP_LOOSE}", "",
        "EVIDENCE:", B._excerpt_block(parts), "",
        'Return JSON: {"status":"<supported|insufficient|contradicted>",'
        '"sufficiency_confidence":"<low|medium|high>","reason":"<=1 sentence"}',
    ])

CONDS = {"C6_loose_trunc": [B.BDS_TRUNC], "C7_loose_scoped": [B.BDS_SCOPED]}

def main():
    rawdir = os.path.join(HERE, "model_raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    results = []
    for rep in range(1, 4):
        for cid, parts in CONDS.items():
            up = user_loose(parts); purpose = f"dlscope_{cid}_r{rep}"
            raw, err = call(SYS_LOOSE, up, endpoint="read", max_tokens=600, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"condition_id": cid, "repeat": rep, "framing": "loose",
                   "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            rsn = (parsed or {}).get("reason", "")
            print(f"  {cid:<16} r{rep} status={(parsed or {}).get('status')} err={err}\n      reason: {rsn}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "loose_results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    print(f"\nloose calls={len(results)}")

if __name__ == "__main__":
    main()
