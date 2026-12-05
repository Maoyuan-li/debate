"""GPT 1631623 Task B: expand native QA (FAQ-type) + specific diligence for D1/D2/D4, from cached filings.
Reproducible: strips each cached SEC filing (.gz) and slices verbatim by anchors. NO model calls.
Per GPT 1631623 §3.1: FAQ is whole-document public at once -> no fake intra-doc time ordering, no 4-condition
experiment; keep questioner identity + FAQ type. §3.2: diligence recorded at granularity 1/2/3, event time vs
first verifiable public time vs cutoff, specificity, dedup id; prefer type-2 (specific investigation subject).
"""
import os, re, gzip, html, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", "..", ".."))
CACHE = os.path.join(ROOT, "data_v04/cache/www.sec.gov/Archives/edgar/data")
SRC = {
 "D1_DEFM14A": ("923571/000110465923064190/tm231775-7_defm14a.htm.gz", "0001104659-23-064190", "2023-05-24",
                "U.S. Xpress DEFM14A (definitive merger proxy)"),
 "D2_DEFM14A": ("1576263/000114036123051002/edge20012673x2_defm14a.htm.gz", "0001140361-23-051002", "2023-11-02",
                "Mirati DEFM14A (definitive merger proxy)"),
 "D4_EMP_FAQ": ("1364885/000110465924080712/tm2418602d10_425.htm.gz", "0001104659-24-080712", "2024-07-18",
                "Spirit AeroSystems employee communications FAQ (Form 425)"),
}
def text(key):
    raw = gzip.open(os.path.join(CACHE, SRC[key][0]), "rb").read().decode("utf-8", "replace")
    raw = re.sub(r"(?is)<(script|style).*?</\1>", " ", raw); raw = re.sub(r"(?s)<[^>]+>", " ", raw)
    return re.sub(r"\s+", " ", html.unescape(raw)).strip()
def sha_of(key):
    return hashlib.sha256(gzip.open(os.path.join(CACHE, SRC[key][0]), "rb").read()).hexdigest()
def slice_between(t, a, b):
    i = t.find(a); assert i >= 0, f"missing {a[:40]!r}"
    j = t.find(b, i + len(a)); assert j >= 0, f"missing end {b[:40]!r}"
    return t[i:j].strip()

T1, T2, T4 = text("D1_DEFM14A"), text("D2_DEFM14A"), text("D4_EMP_FAQ")

def faq(qa_id, deal, parties, srckey, qtext, atext, native_type, questioner, note):
    acc, pub, desc = SRC[srckey][1], SRC[srckey][2], SRC[srckey][3]
    return {"qa_id": qa_id, "deal_id": deal, "parties": parties, "accession": acc,
            "native_type": native_type, "questioner": questioner, "respondent": f"{desc} (issuer-posed FAQ)",
            "doc_public_date": pub, "question_verbatim": qtext, "answer_verbatim": atext, "answer_complete": True,
            "faq_time_note": "FAQ is whole-document public at once on doc_public_date; no intra-document time "
                             "ordering, so NO call-style 4-condition time experiment is applied (GPT 1631623 §3.1).",
            "phase": "post-announcement issuer FAQ", "selection_note": note}

faqs = []
# ---- D1 (US Xpress DEFM14A): decision-relevant, not pure procedural ----
faqs.append(faq("NQA_D1_FAQ_PREMIUM", "D1", ["Knight-Swift", "U.S. Xpress"], "D1_DEFM14A",
  slice_between(T1, "Q: How does the per share price compare to the market price of Class A common stock?",
                "Q: When and where is the Special Meeting?").split("A:",1)[0].replace(
                "Q: How does the per share price compare to the market price of Class A common stock?","").strip()
    or "How does the per share price compare to the market price of Class A common stock?",
  slice_between(T1, "A: The per share price ($6.15) constitutes a premium", "Q: When and where is the Special Meeting?"),
  "issuer_stockholder_faq", "U.S. Xpress stockholder FAQ (issuer-posed)",
  "valuation/premium disclosure — decision-relevant, not procedural"))
faqs.append(faq("NQA_D1_FAQ_TRANSACTION", "D1", ["Knight-Swift", "U.S. Xpress"], "D1_DEFM14A",
  "What is the proposed transaction?",
  slice_between(T1, "A: The proposed transaction is the acquisition of U.S. Xpress by Knight-Swift",
                "Q: What will I receive if the Merger is completed?"),
  "issuer_stockholder_faq", "U.S. Xpress stockholder FAQ (issuer-posed)", "transaction structure/effects"))
faqs.append(faq("NQA_D1_FAQ_RECEIVE", "D1", ["Knight-Swift", "U.S. Xpress"], "D1_DEFM14A",
  "What will I receive if the Merger is completed?",
  slice_between(T1, "A: If the Merger is completed, you will have the right to receive the per share price",
                "Q: What will happen to Company RSUs"),
  "issuer_stockholder_faq", "U.S. Xpress stockholder FAQ (issuer-posed)", "consideration"))
# ---- D2 (Mirati DEFM14A): effects, consideration, CVR ----
faqs.append(faq("NQA_D2_FAQ_EFFECTS", "D2", ["Bristol-Myers Squibb", "Mirati"], "D2_DEFM14A",
  "What is the proposed Merger and what effects will it have on Mirati?",
  slice_between(T2, "A: The proposed Merger is the acquisition of Mirati by Parent.",
                "Q: What will I receive if the Merger is completed?"),
  "issuer_stockholder_faq", "Mirati stockholder FAQ (issuer-posed)", "effects/delisting"))
faqs.append(faq("NQA_D2_FAQ_CONSIDERATION", "D2", ["Bristol-Myers Squibb", "Mirati"], "D2_DEFM14A",
  "What will I receive if the Merger is completed?",
  slice_between(T2, "A: Upon completion of the Merger, you will be entitled to receive the Merger Consideration",
                "Q: What is a CVR and how does it work?"),
  "issuer_stockholder_faq", "Mirati stockholder FAQ (issuer-posed)", "consideration $58 + 1 CVR"))
faqs.append(faq("NQA_D2_FAQ_CVR", "D2", ["Bristol-Myers Squibb", "Mirati"], "D2_DEFM14A",
  "What is a CVR and how does it work?",
  slice_between(T2, "A: While no guarantee can be given that any proceeds will be received, each CVR",
                "Q: Is it possible that I wil"),
  "issuer_stockholder_faq", "Mirati stockholder FAQ (issuer-posed)", "CVR mechanics $12 contingent"))
# ---- D4 (Spirit employee FAQ): employee-facing, decision-relevant subset ----
faqs.append(faq("NQA_D4_EMPFAQ_IMPACT", "D4", ["Boeing", "Spirit AeroSystems"], "D4_EMP_FAQ",
  "What immediate impact does the announced transaction have for employees and the Company?",
  slice_between(T4, "What immediate impact does the announced transaction have for employees and the Company?",
                "Are there any immediate changes to employee pension or benefit plans?"),
  "issuer_employee_faq", "Spirit employee FAQ (issuer-posed to employees)", "operational continuity / go-forward decided by acquirers"))
faqs.append(faq("NQA_D4_EMPFAQ_LAYOFFS", "D4", ["Boeing", "Spirit AeroSystems"], "D4_EMP_FAQ",
  "Can we anticipate any furloughs or layoffs?",
  slice_between(T4, "Can we anticipate any furloughs or layoffs?", "II. Integration Planning"),
  "issuer_employee_faq", "Spirit employee FAQ (issuer-posed to employees)", "layoffs stance"))
faqs.append(faq("NQA_D4_EMPFAQ_STOCK", "D4", ["Boeing", "Spirit AeroSystems"], "D4_EMP_FAQ",
  "What will happen to my shares of Spirit stocks? When can I sell Spirit shares? Can I buy Boeing or Airbus shares?",
  slice_between(T4, "You must make your own decisions about whether and when to sell stock",
                "What will happen to the Employee Stock Purchase Program"),
  "issuer_employee_faq", "Spirit employee FAQ (issuer-posed to employees)", "exchange ratio floor/ceiling $149/$206.94"))
faqs.append(faq("NQA_D4_EMPFAQ_DEFENSE_DOD", "D4", ["Boeing", "Spirit AeroSystems"], "D4_EMP_FAQ",
  "Must DoD approve the sale of Spirit's defense programs to Boeing?",
  slice_between(T4, "Yes, the U.S. Department of Defense must approve the sale of Spirit", "IV. Spirit Operations"),
  "issuer_employee_faq", "Spirit employee FAQ (issuer-posed to employees)", "regulatory/DoD approval required"))

with open(os.path.join(HERE, "native_qa_faq.jsonl"), "w") as f:
    for r in faqs: f.write(json.dumps(r, ensure_ascii=False) + "\n")

# ---- diligence (Background of the Merger) ----
dil = []
def drec(did, deal, srckey, event_time, public_time, verbatim, granularity, specificity, matches, parent):
    return {"diligence_id": did, "deal_id": deal, "accession": SRC[srckey][1],
            "event_time": event_time, "first_verifiable_public_time": public_time,
            "granularity": granularity, "specificity": specificity, "verbatim": verbatim,
            "matches_question": matches, "source_event_dedup_id": parent,
            "eval_side_only": True,
            "note": "later material; kept on evaluation side only, never in an early-baseline model request (GPT §3.2)"}
dil.append(drec("D2_DILIG_CONFID_2020-10", "D2", "D2_DEFM14A", "2020-10", "2023-11-02 (DEFM14A)",
  slice_between(T2, "In connection with exploratory discussions of potential strategic transactions, in October 2020",
                "On March 23, 2022"),
  "type-2/3: named counterparties (BMS, Party A, Party D) + activity (shared limited non-public DD info); specific materials not enumerated",
  "parties + activity named; specific DD materials not listed", "D2 KJ_RATIONALE-type / strategic-review gap",
  "D2_BG_2020_2022"))
dil.append(drec("D2_DILIG_CLINICAL_2022-04-08", "D2", "D2_DEFM14A", "2022-04-08", "2023-11-02 (DEFM14A)",
  slice_between(T2, "Mirati provided representatives of BMS limited confidential due diligence materials focused on",
                "On April 13, 2022"),
  "type-2: SPECIFIC diligence subject disclosed (latest clinical data for adagrasib and other pipeline candidates)",
  "specific DD subject (adagrasib/pipeline clinical data)", "what BMS actually diligenced on Mirati",
  "D2_BG_2020_2022"))
dil.append(drec("D1_DILIG_INTERMEDIARY_2022-07_09", "D1", "D1_DEFM14A", "2022-07-14..2022-09-06", "2023-05-24 (DEFM14A)",
  slice_between(T1, "On July 14, 2022, Mark Scudder", "During September, Mr. Scudder had various discussions"),
  "type-3: process/intermediary meetings (Scudder) with some specific substance (topics discussed, premium stance)",
  "process-level; topics named (business plan, profitability, freight market, premium requirement)",
  "D1 intermediary/prior-relationship flag (manifest)", "D1_BG_2022"))
with open(os.path.join(HERE, "diligence.jsonl"), "w") as f:
    for r in dil: f.write(json.dumps(r, ensure_ascii=False) + "\n")

# ---- source registry ----
reg = []
for k, (relpath, acc, pub, desc) in SRC.items():
    reg.append({"source_key": k, "deal_id": k.split("_")[0], "accession": acc, "public_date": pub,
                "description": desc, "cache_relpath": "data_v04/cache/www.sec.gov/Archives/edgar/data/" + relpath,
                "sha256_gz": sha_of(k)})
with open(os.path.join(HERE, "source_registry.jsonl"), "w") as f:
    for r in reg: f.write(json.dumps(r, ensure_ascii=False) + "\n")

print(f"native_qa_faq.jsonl = {len(faqs)}  (D1={sum(1 for r in faqs if r['deal_id']=='D1')} "
      f"D2={sum(1 for r in faqs if r['deal_id']=='D2')} D4={sum(1 for r in faqs if r['deal_id']=='D4')})")
print(f"diligence.jsonl = {len(dil)}")
print(f"source_registry.jsonl = {len(reg)}")
for r in faqs:
    print(f"  {r['qa_id']:<26} Q({len(r['question_verbatim'])}) A({len(r['answer_verbatim'])})  {r['native_type']}")
for r in dil:
    print(f"  {r['diligence_id']:<30} verbatim={len(r['verbatim'])} {r['granularity'][:28]}")
