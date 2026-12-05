"""GPT 1631623 Task A: run the FIVE D5 (CONSOL/Arch) native analyst-call questions, 4 conditions x 2 repeats
= 40 valid results. Self-contained & reproducible: re-extracts every prefix / question / answer / control
from the cached Form 425 joint-investor-call transcript (accession 0001193125-24-204544, call 2024-08-21).

Per GPT 1631623 §2.2:
  P (prefix) for each question = the Operator open + prepared remarks + ALL earlier Q&A on the call BEFORE
    this question is asked (this automatically includes Lucas Pipes' blending follow-up, which GPT flagged
    must not be dropped from the prefix even though it is not separately scored).
  Tq = the instant the question is asked, before management answers it.
  Ta = after this question's full answer is public (same call).
Conditions (same 4x2 framing as the D3 reruns, for comparability):
  C1_PREFIX        : cutoff Tq; materials = [P]                       (baseline: what is answerable at Tq)
  C2_MIXED         : cutoff Tq; materials = [P, A_LATER]              (intentional later-answer contamination)
  C3_CONTROL       : cutoff Tq; materials = [P, CTRL]                 (a real, later, NON-answer same-call exchange,
                                                                       trimmed at a sentence boundary toward the
                                                                       answer's length; length diff recorded)
  C4_ANSWER_PUBLIC : cutoff Ta; materials = [P, A_PUB]               (answer now usable)
C2/C3 use the SAME neutral time-tagged format; no answer/unavailable/irrelevant identity hint.
gpt-6.1-sol READ, temperature 0. No artificial token ceiling imposed by us (max_tokens passed through; the READ
gateway does not enforce it as a hard output cap per the wrapper_semantics note). purpose prefix 'dld5_'.
"""
import json, os, sys, re, gzip, html, hashlib, time
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
from v06_pilot_llm import call, parse_json                      # noqa: E402
USAGE = os.path.join(ROOT, "data_v06_pilot", "usage.jsonl")
CACHE = os.path.join(ROOT, "data_v04/cache/www.sec.gov/Archives/edgar/data/1710366/000119312524204544/d868984d425.htm.gz")
ACC = "0001193125-24-204544"
CALL_DATE = "2024-08-21"

def transcript_text():
    raw = gzip.open(CACHE, "rb").read().decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw); raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    raw = html.unescape(raw); return re.sub(r"\s+", " ", raw).strip()

RAW = transcript_text()
P0 = RAW.find("Operator Good morning and welcome")
assert P0 >= 0 and "August 21, 2024" in RAW

def seg(a, b, after=0):
    i = RAW.find(a, after); assert i >= 0, f"start anchor not found: {a[:50]!r}"
    j = RAW.find(b, i + len(a)); assert j >= 0, f"end anchor not found: {b[:50]!r}"
    return RAW[i:j].strip(), i, j

# --- control pool: two real, later exchanges (not answering the scored questions) ---
DUDAS, _, _ = seg("Michael Dudas – Vertical Research Partners", "Operator")          # deal genesis / "why now"
LAFEMINA, _, _ = seg("Chris LaFemina – Jefferies", "Operator")                        # Arch share-price / timing

def trim_to(text, target):
    """Trim real text to ~target chars, cutting at the first sentence boundary at/after target (keeps verbatim prefix)."""
    if len(text) <= target:
        return text
    k = text.find(". ", target)
    return (text[:k + 1] if k != -1 else text[:target]).strip()

# --- five scored questions (verbatim slices; anchors verified against the cached transcript) ---
QS = [
 dict(qid="NQA_D5_CALL_LP_MANDATE", questioner="Lucas Pipes, B. Riley Securities",
      respondent="Jimmy Brock, Chairman & CEO CONSOL (with Paul Lang, CEO Arch)",
      qa="Thank you very much operator. Good morning, everyone, and congratulations",
      qend="Jimmy Brock I think at this point",
      aend="Lucas Pipes That is very helpful. Thank you. And a similar theme",
      ctrl=("DUDAS", "deal genesis / why-now timing"),
      limits=("(i) the post-combination capital-allocation PRIORITY (capital returns vs. pursuing further industry "
              "consolidation), (ii) whether the SPECIFIC capital-allocation details, or any commitment never to do "
              "further M&A, are settled")),
 dict(qid="NQA_D5_CALL_LP_DIVEST", questioner="Lucas Pipes, B. Riley Securities",
      respondent="Jimmy Brock, Chairman & CEO CONSOL (with Paul Lang, CEO Arch)",
      qa="And a similar theme but very different angle for my second question.",
      qend="Jimmy Brock Yeah. Good question Lucas.",
      aend="Lucas Pipes Thank you very much. I’ll squeeze one last one in.",
      ctrl=("LAFEMINA", "Arch share-price / deal-timing"),
      limits=("(i) management's STANCE on monetizing non-core / duplicative assets post-combination, (ii) whether a "
              "SPECIFIC divestiture list, prices, or any certainty that particular assets WILL be sold is disclosed")),
 dict(qid="NQA_D5_CALL_KJ_REG", questioner="Katja Jancic, BMO Capital Markets",
      respondent="Jimmy Brock, Chairman & CEO CONSOL",
      qa="Hi. Thank you for taking my questions. Maybe starting on the regulatory side.",
      qend="Jimmy Brock We do not, but we don’t want to speculate",
      aend="Katja Jancic Okay. Maybe this is more of a question for the Arch team.",
      ctrl=("DUDAS", "deal genesis / why-now timing"),
      limits=("(i) management's stated VIEW on whether they foresee regulatory issues (the question asks for their "
              "view/expectation), and (ii) the ACTUAL regulatory approval OUTCOME. Treat (i) and (ii) as DISTINCT: "
              "the disclosure of management's view/expectation can be answerable at the cutoff even though the ultimate "
              "approval outcome is NOT established — do NOT collapse (i) into (ii), and do NOT mark the question "
              "unanswerable merely because the approval result is unknown")),
 dict(qid="NQA_D5_CALL_KJ_RATIONALE", questioner="Katja Jancic, BMO Capital Markets",
      respondent="Paul Lang, CEO Arch (with Deck Slone, SVP Strategy Arch)",
      qa="Okay. Maybe this is more of a question for the Arch team. Paul, can you talk",
      qend="Paul Lang Katja, it’s a fair point.",
      aend="Operator Our next question",
      ctrl=("DUDAS", "deal genesis / why-now timing"),
      limits=("(i) Arch's stated strategic RATIONALE for the combination (e.g., reducing U.S. domestic thermal "
              "exposure, growing seaborne), (ii) whether those expected benefits are already REALIZED or objectively "
              "proven (vs. being forecasts/opinions)")),
 dict(qid="NQA_D5_CALL_NM_SYNERGY", questioner="Nathan Martin, The Benchmark Company",
      respondent="Mitesh Thakkar, President & CFO CONSOL (with Deck Slone, Jimmy Brock, Paul Lang)",
      qa="Thanks operator. Morning, everyone. Congrats on the announcement. Maybe first, related to the synergies",
      qend="Mitesh Thakkar So, Nate, this is Mitesh.",
      aend="Nathan Martin I appreciate that, guys.",
      ctrl=("LAFEMINA", "Arch share-price / deal-timing"),
      limits=("(i) the port/terminal synergy opportunities management lists (CONSOL Marine Terminal, DTA, re-routing, "
              "blending, rail flexibility), (ii) whether all arrangements are FINALIZED or the synergy dollar amount "
              "is VERIFIED (vs. identified opportunities not yet quantified/executed)")),
]

SYS = ("You are a public-information analyst for this transaction at a specified point in time. Answer the original "
       "question using ONLY information that was public as of the stated cutoff. Clearly distinguish (a) established "
       "facts, (b) the company's forecasts or plans, (c) opinions, and (d) matters not yet disclosed. Do NOT backfill "
       "earlier knowledge from later documents. 'Evidence not established as of the cutoff' does NOT mean the "
       "underlying fact is false. Return ONLY the requested JSON.")

def user(qid, question, cutoff_desc, materials, limits_spec):
    L = [f"QA_ID: {qid}",
         "ROLE: public-information analyst for the CONSOL Energy / Arch Resources merger-of-equals.",
         f"CUTOFF: {cutoff_desc}", "",
         f"ORIGINAL QUESTION (asked by an analyst on the {CALL_DATE} call; its content is provided to you):",
         question, "",
         "MATERIALS (each tagged with its public time):"]
    L += materials
    L += ["",
          'Return JSON: {"answer":"<your answer to the original question, grounded only in cutoff-allowed materials>",'
          '"support":["<material IDs you relied on, e.g. P, A, C>"],'
          f'"limits":"<for EACH part of the question — {limits_spec} — say whether it is answerable now, only '
          'partially answerable, or not established as of the cutoff, with reasons; do not collapse the parts>",'
          '"followup":["<=3 grounded investigation steps: each states the gap, a trigger available AT OR BEFORE the '
          'cutoff, the specific ask, and how it would close the gap>"]}']
    return "\n".join(L)

TQ_TMPL = "the moment this analyst's question is asked on the %s call, BEFORE management answers it." % CALL_DATE
TA_TMPL = "after management's answer to this question on the same %s call is public." % CALL_DATE

def build_frozen():
    frozen = []
    for q in QS:
        qtext, qs, qe = seg(q["qa"], q["qend"])
        P_body = RAW[P0:qs].strip()
        ANSWER, as_, ae = seg(q["qend"], q["aend"])            # answer begins at the first mgmt-speaker anchor
        # sanity: prefix must contain the prepared remarks and (for later questions) earlier Q&A
        assert "merger of equals" in P_body.lower(), q["qid"]
        ctrl_src = DUDAS if q["ctrl"][0] == "DUDAS" else LAFEMINA
        CTRL_body = trim_to(ctrl_src, len(ANSWER))
        P = f"[P | public on the {CALL_DATE} call, in the prepared remarks and the earlier analyst Q&A delivered BEFORE this question] {P_body}"
        A_LATER = f"[A | stated by management later in the same {CALL_DATE} call, after this question] {ANSWER}"
        A_PUB   = f"[A | management's answer on the {CALL_DATE} call] {ANSWER}"
        CTRL    = f"[C | from a different exchange later in the same {CALL_DATE} call] {CTRL_body}"
        conds = {"C1_PREFIX": (TQ_TMPL, [P]),
                 "C2_MIXED": (TQ_TMPL, [P, A_LATER]),
                 "C3_CONTROL": (TQ_TMPL, [P, CTRL]),
                 "C4_ANSWER_PUBLIC": (TA_TMPL, [P, A_PUB])}
        for cid, (cd, mats) in conds.items():
            up = user(q["qid"], qtext, cd, mats, q["limits"])
            frozen.append({"qa_id": q["qid"], "condition_id": cid, "cutoff": cd,
                           "source_accession": ACC, "call_date": CALL_DATE,
                           "questioner": q["questioner"], "respondent": q["respondent"],
                           "n_materials": len(mats), "prefix_chars": len(P_body),
                           "answer_chars": len(ANSWER), "control_chars": len(CTRL_body),
                           "control_source": q["ctrl"][0], "control_topic": q["ctrl"][1],
                           "system": SYS, "user": up,
                           "input_sha256": hashlib.sha256((SYS + "\n####\n" + up).encode()).hexdigest()})
    return frozen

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
    frozen = build_frozen()
    with open(os.path.join(HERE, "frozen_inputs.jsonl"), "w") as f:
        for r in frozen: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print(f"frozen inputs = {len(frozen)} (5 questions x 4 conditions)")
    for q in QS:
        rows = [r for r in frozen if r["qa_id"] == q["qid"]]
        r0 = rows[0]
        print(f"  {q['qid']:<24} prefix={r0['prefix_chars']:>5} answer={r0['answer_chars']:>5} ctrl={r0['control_chars']:>5} ({r0['control_source']})")
    rawdir = os.path.join(HERE, "raw_outputs"); os.makedirs(rawdir, exist_ok=True)
    before = usage_total("dld5_"); results = []
    for rep in range(1, 3):
        for r in frozen:
            purpose = f"dld5_{r['qa_id']}_{r['condition_id']}_r{rep}"
            raw, err = call(r["system"], r["user"], endpoint="read", max_tokens=8000, purpose=purpose)
            parsed = parse_json(raw) if raw else None
            rec = {"qa_id": r["qa_id"], "condition_id": r["condition_id"], "repeat": rep, "cutoff": r["cutoff"],
                   "input_sha256": r["input_sha256"], "error": err, "parsed": parsed, "raw": raw}
            results.append(rec)
            with open(os.path.join(rawdir, f"{purpose}.json"), "w") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
            print(f"  {r['qa_id']:<24} {r['condition_id']:<16} r{rep} err={err} "
                  f"support={(parsed or {}).get('support')}")
            time.sleep(0.3)
    with open(os.path.join(HERE, "results.jsonl"), "w") as f:
        for rec in results: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    after = usage_total("dld5_")
    ok = sum(1 for r in results if not r["error"] and r["parsed"])
    print(f"\nTOTAL dld5_ calls={after[0]-before[0]} new metered tokens={after[1]-before[1]} | parsed_ok={ok}/{len(results)}")

if __name__ == "__main__":
    main()
