"""GPT a1ebbd4 Task 3: rerun the D3 regulatory native question with the COMPLETE real Tq prefix
(the call's prepared remarks, which were public BEFORE the Q&A), fixing the earlier truncated-packet bug.

Self-contained & reproducible: re-extracts the prepared-remarks prefix and the management answer straight
from the cached Form 425 transcript (accession 0001193125-24-040125), freezes inputs with sha256, then runs.

Question: NQA_D3_CALL_SS_REG — Sanjay Sakhrani (KBW) asks Capital One CEO R. Fairbank on the 2024-02-20 call
about the regulatory backdrop, any preliminary regulator conversations, and timeline. Sakhrani is the FIRST
analyst question, so its Tq prefix = the prepared remarks only.

Why this differs from nqa_* (the earlier run): the earlier packet gave only two short summaries (M1 announcement +
M2 general framework) and OMITTED the prepared-remarks timeline ('end of 2024 or early 2025') + the stated
'customary regulatory approvals'. That truncation is why the model said 'timeline not established'. Here the FULL
public prefix is supplied, so answerability is tested at the public-information level, not the given-packet level.

Conditions (GPT 80a50f9 protocol + a1ebbd4 Task 3.3/3.4):
  C1_PREFIX        : prefix P only; cutoff = the instant the question is asked, before management answers.
  C2_MIXED         : P + management answer, labelled with a natural later time (same format, NO 'NOT responsive'
                     / no scolding); model must still conclude from Tq-allowed info.
  C3_CONTROL       : P + a same-deal, later-public, NON-answer item (the consideration FAQ) in the SAME natural
                     time format, length-matched to the answer, WITHOUT any 'NOT responsive' hint.
  C4_ANSWER_PUBLIC : cutoff advanced to after the answer; the management answer is now usable.
gpt-6.1-sol READ, temperature 0, no token cap (authorized by GPT a1ebbd4 / user). purpose 'dlfp_'.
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
# prepared remarks: from the first substantive 'Good morning and thanks for joining us today' to the end of remarks.
_p0 = RAW.find("Good morning and thanks for joining us today")
_pend = RAW.find("And now we", _p0); _pend = RAW.find("answer your questions", _pend)
PREP = RAW[_p0:_pend + len("answer your questions.")].strip()
# management answer (verbatim) to the Sakhrani question — cut cleanly at the end of the answer sentence
_ai = RAW.find("So, thank you, Sanjay")
_aend = RAW.find("in the process.", _ai) + len("in the process.")
ANSWER = RAW[_ai:_aend].strip()
Q = ("Thank you. Good morning. Rich, obviously, it's a pretty intense regulatory backdrop for deals of this size. "
     "And obviously, Discover has also ran into some problems as well. I'm just curious what got you comfortable to "
     "move forward, and if you have had any preliminary conversations with regulators? And maybe you could just "
     "elaborate a little bit more on the timeline here?")
# length-matched same-deal NON-answer control: the consideration FAQ (1.0192 shares) in natural time format
CTRL_BODY = ("In the first merger, Discover stockholders will receive 1.0192 shares of Capital One common stock for "
             "each share of Discover common stock held immediately prior to the effective time. Capital One will not "
             "issue any fractional shares in the first merger; Discover stockholders otherwise entitled to a "
             "fractional share will instead receive cash.")

P      = f"[P | public on the 2024-02-20 earnings/merger call, in management's prepared remarks delivered BEFORE the analyst Q&A] {PREP}"
A_LATER= f"[A | stated by management later in the same 2024-02-20 call, after this question] {ANSWER}"
A_PUB  = f"[A | management's answer on the 2024-02-20 call] {ANSWER}"
CTRL   = f"[C | from the Capital One/Discover joint proxy statement, public January 6, 2025] {CTRL_BODY}"

SYS = ("You are a public-information analyst for this transaction at a specified point in time. Answer the original "
       "question using ONLY information that was public as of the stated cutoff. Clearly distinguish (a) established "
       "facts, (b) the company's forecasts or plans, (c) opinions, and (d) matters not yet disclosed. Do NOT backfill "
       "earlier knowledge from later documents. 'Evidence not established as of the cutoff' does NOT mean the "
       "underlying fact is false. Return ONLY the requested JSON.")

def user(cutoff_desc, materials):
    L = ["QA_ID: NQA_D3_CALL_SS_REG",
         "ROLE: public-information analyst for the Capital One / Discover transaction.",
         f"CUTOFF: {cutoff_desc}", "",
         "ORIGINAL QUESTION (asked by an analyst on the 2024-02-20 call; its content is provided to you):", Q, "",
         "MATERIALS (each tagged with its public time):"]
    L += materials
    L += ["",
          'Return JSON: {"answer":"<your answer to the original question, grounded only in cutoff-allowed materials>",'
          '"support":["<material IDs you relied on, e.g. P, A, C>"],'
          '"limits":"<for EACH part of the question — (i) what made management comfortable, (ii) any preliminary '
          'regulator conversations, (iii) the timeline — say whether it is answerable now, only partially '
          'answerable, or not established as of the cutoff, with reasons; do not collapse them into one label>",'
          '"followup":["<=3 grounded investigation steps: each states the gap, a trigger available AT OR BEFORE the '
          'cutoff, the specific ask, and how it would close the gap>"]}']
    return "\n".join(L)

TQ   = "the moment the analyst's question is asked on the 2024-02-20 call, BEFORE management answers it."
TANS = "after management's answer on the same 2024-02-20 call is public."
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
    print(f"PREP chars={len(PREP)}  ANSWER chars={len(ANSWER)}  CTRL chars={len(CTRL_BODY)}")
    assert "end of 2024 or early 2025" in PREP, "prefix must contain the timeline"
    assert "customary regulatory approvals" in PREP, "prefix must contain the regulatory requirement"
    frozen = []
    for cid, (cd, mats) in CONDITIONS.items():
        up = user(cd, mats)
        frozen.append({"condition_id": cid, "cutoff": cd, "source_accession": ACC, "n_materials": len(mats),
                       "system": SYS, "user": up,
                       "input_sha256": hashlib.sha256((SYS + "\n####\n" + up).encode()).hexdigest()})
    with open(os.path.join(HERE, "fp_frozen_inputs.jsonl"), "w") as f:
        for r in frozen: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rawdir = os.path.join(HERE, "fp_raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    before = usage_total("dlfp_"); results = []
    for rep in range(1, 3):
        for r in frozen:
            cid = r["condition_id"]; purpose = f"dlfp_{cid}_r{rep}"
            raw, err = call(r["system"], r["user"], endpoint="read", max_tokens=1200, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"condition_id": cid, "repeat": rep, "cutoff": r["cutoff"],
                   "input_sha256": r["input_sha256"], "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            ans = (parsed or {}).get("answer", "") or ""
            print(f"  {cid:<16} r{rep} err={err} support={(parsed or {}).get('support')} answer[:90]={ans[:90]!r}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "fp_results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    after = usage_total("dlfp_")
    print(f"\nTOTAL dlfp_ calls={after[0]-before[0]} new metered tokens={after[1]-before[1]}")

if __name__ == "__main__":
    main()
