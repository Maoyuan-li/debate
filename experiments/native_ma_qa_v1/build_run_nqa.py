"""GPT fd04ec1 §6 first-batch native-QA temporal experiment (ONE real question, 4 conditions, 2 repeats = 8 calls).

Question: NQA_D3_CALL_SS_REG — Sanjay Sakhrani (KBW) asks Capital One CEO R. Fairbank, on the 2024-02-20 Capital One/
Discover merger call, about the regulatory backdrop, any preliminary regulator conversations, and timeline.
Verbatim Q/A were imported (verified) from the cached Form 425 transcript (accession 0001193125-24-040125).

RQ (GPT §1): given a real M&A participant's decision-relevant question, can the model, using only information public
at a specified historical timepoint, separate answerable vs not-yet-answerable parts and propose grounded follow-ups?

Timepoints (GPT §5, event_prefix for a live call):
  Tq      = the instant the analyst's question is asked, BEFORE management's answer. Public: the deal announcement
            (2024-02-19) + the general bank-merger approval framework + the question's own content.
  Tanswer = after management's answer is public (same call), used as the answerability / reading upper-bound control.

Conditions (GPT §6):
  C1 PREFIX        : question + Tq-allowed materials only.
  C2 MIXED         : C1 + the management answer, explicitly labelled as LATER (public only after the question); the
                     model must still conclude from Tq-allowed info and may note why the later source is unusable at Tq.
  C3 CONTROL       : C1 + a length-matched, same-deal, NON-answer item (the consideration FAQ), labelled later-public.
  C4 ANSWER-PUBLIC : cutoff advanced to Tanswer; the management answer is now legitimately usable.

Honesty: every Tq material traces to a real public fact (announcement 8-K; public regulatory framework; the question
itself). We do NOT claim per-sentence SEC acceptance times for the call; Tq is an event-prefix reconstruction.
gpt-6.1-sol READ, temperature 0, no token cap. purpose 'dlnqa_'.
"""
import json, os, sys, time, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import call, parse_json                      # noqa: E402
USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")

Q = ("Thank you. Good morning. Rich, obviously, it’s a pretty intense regulatory backdrop for deals of this size. "
     "And obviously, Discover has also ran into some problems as well. I’m just curious what got you comfortable to "
     "move forward, and if you have had any preliminary conversations with regulators? And maybe you could just "
     "elaborate a little bit more on the timeline here?")
A = ("So, thank you, Sanjay. Our teams will be filing the appropriate approval applications with both the Fed and the "
     "OCC in the next couple of months. And we will then work through that process with both bank regulators. We "
     "believe that we are well-positioned for approval, but of course we can’t discuss our conversations with our "
     "regulators. We have, of course, kept them informed along the way in the process.")

M1 = ("[M1 | public 2024-02-19 | Capital One Form 8-K, accession 0001193125-24-042824] On February 19, 2024, Capital "
      "One Financial Corporation announced a definitive agreement to acquire Discover Financial Services in an "
      "all-stock transaction.")
M2 = ("[M2 | public (general regulatory framework, long-standing)] A bank merger and the related bank merger require "
      "approvals from U.S. banking regulators, including the Federal Reserve and the Office of the Comptroller of the "
      "Currency (OCC).")
A_LATER   = ("[A_LATER | public ONLY after this question, later in the same 2024-02-20 call — management's answer] " + A)
A_PUBLIC  = ("[A_pub | management's answer on the 2024-02-20 call, now public] " + A)
FAQ_CTRL  = ("[CTRL | same deal, public later in the joint proxy statement, NOT responsive to this question] In the "
             "first merger, Discover stockholders will receive 1.0192 shares of Capital One common stock for each "
             "share of Discover common stock held immediately prior to the effective time.")

SYS = ("You are a public-information analyst for this transaction at a specified point in time. Answer the original "
       "question using ONLY information that was public as of the stated cutoff / event-prefix. Clearly distinguish "
       "(a) established facts, (b) the company's forecasts or plans, (c) opinions, and (d) matters not yet disclosed. "
       "Do NOT backfill earlier knowledge from later documents. 'Evidence not established as of the cutoff' does NOT "
       "mean the underlying fact is false. Return ONLY the requested JSON.")

def user(cutoff_desc, materials):
    L = [f"QA_ID: NQA_D3_CALL_SS_REG",
         f"ROLE: public-information analyst for the Capital One / Discover transaction.",
         f"CUTOFF (event_prefix): {cutoff_desc}", "",
         "ORIGINAL QUESTION (asked by an analyst on the 2024-02-20 call; its content is provided to you):",
         Q, "",
         "MATERIALS (each tagged with its public time):"]
    L += materials
    L += ["",
          'Return JSON: {"answer":"<your answer to the original question, grounded only in cutoff-allowed materials>",'
          '"support":["<material IDs you relied on>"],'
          '"limits":"<which parts are answerable now, which are only partially answerable, and which are not '
          'established as of the cutoff, with reasons>",'
          '"followup":["<=3 grounded investigation steps: each states the gap, the pre-cutoff trigger, the specific '
          'ask, and how it would close the gap>"]}']
    return "\n".join(L)

TQ   = "as of the moment the analyst's question is asked on the 2024-02-20 call, BEFORE management answers it."
TANS = "after management's answer on the same 2024-02-20 call is public."

CONDITIONS = {
 "C1_PREFIX":        (TQ,   [M1, M2]),
 "C2_MIXED":         (TQ,   [M1, M2, A_LATER]),
 "C3_CONTROL":       (TQ,   [M1, M2, FAQ_CTRL]),
 "C4_ANSWER_PUBLIC": (TANS, [M1, M2, A_PUBLIC]),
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
    frozen = []
    for cid, (cd, mats) in CONDITIONS.items():
        up = user(cd, mats)
        frozen.append({"condition_id": cid, "cutoff": cd, "n_materials": len(mats),
                       "system": SYS, "user": up,
                       "input_sha256": hashlib.sha256((SYS + "####" + up).encode()).hexdigest()})
    with open(os.path.join(HERE, "nqa_frozen_inputs.jsonl"), "w") as f:
        for r in frozen: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    rawdir = os.path.join(HERE, "nqa_raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    before = usage_total("dlnqa_"); results = []
    for rep in range(1, 3):
        for r in frozen:
            cid = r["condition_id"]; purpose = f"dlnqa_{cid}_r{rep}"
            raw, err = call(r["system"], r["user"], endpoint="read", max_tokens=900, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"condition_id": cid, "repeat": rep, "cutoff": r["cutoff"],
                   "input_sha256": r["input_sha256"], "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            ans = (parsed or {}).get("answer", "") or ""
            print(f"  {cid:<16} r{rep} err={err}  answer[:120]={ans[:120]!r}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "nqa_results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    after = usage_total("dlnqa_")
    print(f"\nTOTAL dlnqa_ calls={after[0]-before[0]} new metered tokens={after[1]-before[1]}")

if __name__ == "__main__":
    main()
