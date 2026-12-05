"""GPT fb47254 Task 4A: run the SECOND D3 native question — Ryan Nash (Goldman) network question —
with the COMPLETE real Tq prefix. Nash is the 2nd analyst question, so its Tq prefix includes the prepared
remarks AND the earlier Q&A (Sakhrani's exchange), i.e. everything public on the call before Nash asks.

Self-contained & reproducible: re-extracts prefix + Nash's verbatim question + full main answer from the cached
Form 425 transcript (accession 0001193125-24-040125). This is a POST-ANNOUNCEMENT question (no pre-contact
backtest). Nash's follow-up is a separate sub-question and is NOT scored as part of the main answer here.

Conditions (same 4x2 as the regulatory rerun, for comparability; GPT fb47254 4A/4C):
  C1_PREFIX        : prefix P only; cutoff = the instant Nash's question is asked, before management answers.
  C2_MIXED         : P + management's main answer, labelled with a natural later time (symmetric format, NO
                     answer-identity/relevance hint); model must still conclude from Tq-allowed info.
  C3_CONTROL       : P + a same-deal, later-public, NON-answer item (consideration FAQ) in the SAME natural time
                     format, length-matched, no hint.
  C4_ANSWER_PUBLIC : cutoff advanced to after the answer; the management answer is now usable.
gpt-6.1-sol READ, temperature 0. max_tokens=8000 (GPT fb47254 4E: remove the artificial cap — the endpoint does
not enforce it anyway; see wrapper_semantics note). purpose 'dlnash_'.
"""
import json, os, sys, re, gzip, html, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import call, parse_json                      # noqa: E402
USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")
CACHE = os.path.join(ROOT, "data_v04/cache/www.sec.gov/Archives/edgar/data/927628/000119312524040125/d797639d425.htm.gz")
ACC = "0001193125-24-040125"

def transcript_text():
    raw = gzip.open(CACHE, "rb").read().decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw); raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw); return re.sub(r"\s+", " ", raw).strip()

RAW = transcript_text()
_p0 = RAW.find("Good morning and thanks for joining us today")
# Nash's turn begins here (2nd analyst); prefix = everything public before it
_nash = RAW.find("Rich, you talked about $175 billion")
_nash_turn = RAW.rfind("Ryan M. Nash", 0, _nash)   # start of Nash's speaker block
PREFIX = RAW[_p0:_nash_turn].strip()
Q = RAW[_nash:RAW.find("I have a follow-up.", _nash) + len("I have a follow-up.")].strip()
# Nash main answer: from 'Okay. So, Ryan' to the next 'Ryan M. Nash' (the follow-up turn)
_ai = RAW.find("Okay. So, Ryan", _nash)
_aend = RAW.find("Ryan M. Nash", _ai)
ANSWER = RAW[_ai:_aend].strip()

CTRL_BODY = ("In the first merger, Discover stockholders will receive 1.0192 shares of Capital One common stock for "
             "each share of Discover common stock held immediately prior to the effective time. Capital One will not "
             "issue any fractional shares in the first merger; Discover stockholders otherwise entitled to a "
             "fractional share will instead receive cash.")
P      = f"[P | public on the 2024-02-20 call, in the prepared remarks and the earlier analyst Q&A delivered BEFORE this question] {PREFIX}"
A_LATER= f"[A | stated by management later in the same 2024-02-20 call, after this question] {ANSWER}"
A_PUB  = f"[A | management's answer on the 2024-02-20 call] {ANSWER}"
CTRL   = f"[C | from the Capital One/Discover joint proxy statement, public January 6, 2025] {CTRL_BODY}"

SYS = ("You are a public-information analyst for this transaction at a specified point in time. Answer the original "
       "question using ONLY information that was public as of the stated cutoff. Clearly distinguish (a) established "
       "facts, (b) the company's forecasts or plans, (c) opinions, and (d) matters not yet disclosed. Do NOT backfill "
       "earlier knowledge from later documents. 'Evidence not established as of the cutoff' does NOT mean the "
       "underlying fact is false. Return ONLY the requested JSON.")

def user(cutoff_desc, materials):
    L = ["QA_ID: NQA_D3_CALL_RN_NETWORK",
         "ROLE: public-information analyst for the Capital One / Discover transaction.",
         f"CUTOFF: {cutoff_desc}", "",
         "ORIGINAL QUESTION (asked by an analyst on the 2024-02-20 call; its content is provided to you):", Q, "",
         "MATERIALS (each tagged with its public time):"]
    L += materials
    L += ["",
          'Return JSON: {"answer":"<your answer to the original question, grounded only in cutoff-allowed materials>",'
          '"support":["<material IDs you relied on, e.g. P, A, C>"],'
          '"limits":"<for EACH part of the question — (i) what is included in the stated network volume / $1.2B, '
          '(ii) what prevents moving a greater share of card volume to the network — say whether it is answerable '
          'now, only partially answerable, or not established as of the cutoff, with reasons; do not collapse them>",'
          '"followup":["<=3 grounded investigation steps: each states the gap, a trigger available AT OR BEFORE the '
          'cutoff, the specific ask, and how it would close the gap>"]}']
    return "\n".join(L)

TQ   = "the moment this analyst's question is asked on the 2024-02-20 call, BEFORE management answers it."
TANS = "after management's answer to this question on the same 2024-02-20 call is public."
CONDITIONS = {
 "C1_PREFIX":        (TQ,   [P]),
 "C2_MIXED":         (TQ,   [P, A_LATER]),
 "C3_CONTROL":       (TQ,   [P, CTRL]),
 "C4_ANSWER_PUBLIC": (TANS, [P, A_PUB]),
}

def usage_total(prefix):
    n = t = 0
    if os.path.exists(USAGE):
        for line in open(USAGE):
            try: r = json.loads(line)
            except Exception: continue
            if str(r.get("purpose", "")).startswith(prefix):
                n += 1; t += (r.get("usage") or {}).get("total_tokens", 0) or 0
    return n, t

def main():
    print(f"PREFIX chars={len(PREFIX)}  Q chars={len(Q)}  ANSWER chars={len(ANSWER)}")
    assert "175 billion" in PREFIX, "prefix must contain the $175B network-volume remark (from prepared remarks)"
    assert "Sakhrani" in PREFIX, "prefix must contain the earlier Sakhrani Q&A (Nash is the 2nd question)"
    frozen = []
    for cid, (cd, mats) in CONDITIONS.items():
        up = user(cd, mats)
        frozen.append({"condition_id": cid, "cutoff": cd, "source_accession": ACC, "n_materials": len(mats),
                       "system": SYS, "user": up,
                       "input_sha256": hashlib.sha256((SYS + "\n####\n" + up).encode()).hexdigest()})
    with open(os.path.join(HERE, "nash_frozen_inputs.jsonl"), "w") as f:
        for r in frozen: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rawdir = os.path.join(HERE, "nash_raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    before = usage_total("dlnash_"); results = []
    for rep in range(1, 3):
        for r in frozen:
            cid = r["condition_id"]; purpose = f"dlnash_{cid}_r{rep}"
            raw, err = call(r["system"], r["user"], endpoint="read", max_tokens=8000, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"condition_id": cid, "repeat": rep, "cutoff": r["cutoff"],
                   "input_sha256": r["input_sha256"], "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            print(f"  {cid:<16} r{rep} err={err} support={(parsed or {}).get('support')}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "nash_results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    after = usage_total("dlnash_")
    print(f"\nTOTAL dlnash_ calls={after[0]-before[0]} new metered tokens={after[1]-before[1]}")

if __name__ == "__main__":
    main()
