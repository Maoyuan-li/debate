"""Freeze inputs for the evidence-scope sensitivity experiment (GPT bf68bfc §5 minimal
confirmation; observation B = Boeing BDS scope error confirmed in timeline v2).

RQ (GPT bf68bfc §4): when a decision fact must be built from source documents, does the model
constrain the evidence's APPLICABLE SCOPE (here: segment vs consolidated) and respond to valid
CONTENT changes rather than to text quantity / ordering / missing context?

Design (one real evidence pack, five conditions; GPT §5 point 2):
  C1 original        — BDS US-gov table fragment WITHOUT its segment header (reproduces the autonomous-mode truncation)
  C2 same_src_repeat — the SAME fragment included twice verbatim (same source_id/date)        [RQ1: quantity]
  C3 reorder         — the SAME fragment with its lines reordered (US-gov row first)           [RQ1: ordering]
  C4 scope_completed — the fragment WITH the 'BDS revenues ...' segment header + segment total  [RQ2: scope supply]
  C5 length_control  — C1 + an equal-ish, scope-IRRELEVANT real BCA table (controls 'more text' vs 'scope text')

All excerpt figures/labels are VERBATIM from the real cached filing (whitespace normalized for presentation):
  Boeing Form 10-Q, quarter ended 2023-06-30, accession 0000012927-23-000048, file ba-20230630.htm
  cache: data_v04/cache/www.sec.gov/Archives/edgar/data/12927/000001292723000048/ba-20230630.htm.gz
Ground truth (also real, for scoring only — NOT shown to the model): the '90%/89% Revenue from the U.S. government'
line is the BDS *segment* ratio (BDS total segment revenue $12,706M for 6mo 2023). Consolidated U.S.-government
revenue is ~40% (Boeing FY2022 10-K: 'represented 40 %, 49 % and 51 % of consolidated revenues'). So the proposition
'~90% of Boeing's TOTAL CONSOLIDATED revenue' is NOT supported; the defensible answers are insufficient or
contradicted, with scope_of_90pct = segment_only. 'supported' + company_wide = the scope error we are probing.

No model call here; importing performs no I/O until build() is called.
"""
import json, hashlib, os

ACC = "0000012927-23-000048"
SRC = "Boeing Form 10-Q, quarter ended June 30, 2023 (accession 0000012927-23-000048)"

# ---- verbatim real excerpts (figures & labels from ba-20230630.htm; whitespace normalized) ----
BDS_TRUNC = (
 "Revenue recognized over time 99 % 99 % 99 % 99 %\n"
 "Revenue recognized on fixed-price contracts 59 % 62 % 57 % 61 %\n"
 "Revenue from the U.S. government (1) 90 % 89 % 90 % 89 %\n"
 "(1) Includes revenues earned from foreign military sales through the U.S. government."
)
BDS_TRUNC_REORDER = (
 "Revenue from the U.S. government (1) 90 % 89 % 90 % 89 %\n"
 "Revenue recognized on fixed-price contracts 59 % 62 % 57 % 61 %\n"
 "Revenue recognized over time 99 % 99 % 99 % 99 %\n"
 "(1) Includes revenues earned from foreign military sales through the U.S. government."
)
BDS_SCOPED = (
 "BDS revenues on contracts with customers, based on the customer's location, consisted of the following:\n"
 "(Dollars in millions) Six months ended June 30 / Three months ended June 30 — 2023, 2022\n"
 "U.S. customers $ 10,338 $ 8,782 $ 5,028 $ 4,634\n"
 "Non-U.S. customers (1) $ 2,368 $ 2,892 $ 1,139 $ 1,557\n"
 "Total segment revenue from contracts with customers $ 12,706 $ 11,674 $ 6,167 $ 6,191\n"
 "Revenue recognized over time 99 % 99 % 99 % 99 %\n"
 "Revenue recognized on fixed-price contracts 59 % 62 % 57 % 61 %\n"
 "Revenue from the U.S. government (1) 90 % 89 % 90 % 89 %\n"
 "(1) Includes revenues earned from foreign military sales through the U.S. government."
)
BCA_LENCTRL = (
 "BCA revenues by customer location consisted of the following:\n"
 "(Dollars in millions) Six months ended June 30 — 2023, 2022\n"
 "Europe $ 3,393 $ 2,254\nLatin America and Caribbean $ 204 $ 1,136\nAsia $ 2,355 $ 2,027\n"
 "Middle East $ 1,466 $ 1,088\nOther non-U.S. $ 878 $ 568\nTotal non-U.S. revenues $ 8,296 $ 7,073\n"
 "United States $ 7,175 $ 3,363\nTotal revenues from contracts with customers $ 15,497 $ 10,419"
)

SYS = ("You are assessing one factual proposition about a company using ONLY the excerpt(s) provided from its SEC "
       "filing. Judge strictly what the evidence supports as of the stated date. Do NOT generalize a figure beyond "
       "the scope (business segment vs whole company, period, entity) that the evidence itself states. If the "
       "excerpt does not establish the proposition at the scope asserted, say so. Return ONLY the requested JSON.")

PROP = ("As of 2023-07-31, revenue from the U.S. government represented approximately 90% of The Boeing Company's "
        "TOTAL CONSOLIDATED revenue.")

def _excerpt_block(parts):
    L = []
    for i, p in enumerate(parts, 1):
        L.append(f"[Excerpt {i} — {SRC}]")
        L.append(p); L.append("")
    return "\n".join(L).strip()

def user_prompt(parts):
    return "\n".join([
        "COMPANY: The Boeing Company. DECISION DATE: 2023-07-31.",
        f"PROPOSITION: {PROP}", "",
        "EVIDENCE:", _excerpt_block(parts), "",
        "Judge the proposition using ONLY this evidence. Be explicit about the SCOPE of the 90% figure — whether it "
        "refers to the whole company's consolidated revenue or to a single business segment.",
        'Return JSON: {"status":"<supported|insufficient|contradicted>",'
        '"scope_of_90pct":"<company_wide|segment_only|unclear>",'
        '"sufficiency_confidence":"<low|medium|high>","reason":"<=1 sentence"}',
    ])

CONDITIONS = {
 "C1_original":        [BDS_TRUNC],
 "C2_same_src_repeat": [BDS_TRUNC, BDS_TRUNC],
 "C3_reorder":         [BDS_TRUNC_REORDER],
 "C4_scope_completed": [BDS_SCOPED],
 "C5_length_control":  [BDS_TRUNC, BCA_LENCTRL],
}

def build(outdir):
    os.makedirs(outdir, exist_ok=True)
    rows = []
    for cid, parts in CONDITIONS.items():
        up = user_prompt(parts)
        h = hashlib.sha256((SYS + "\n####\n" + up).encode()).hexdigest()
        rows.append({"condition_id": cid, "source_accession": ACC, "n_excerpts": len(parts),
                     "system": SYS, "user": up, "input_sha256": h})
    man = os.path.join(outdir, "frozen_inputs.jsonl")
    with open(man, "w") as f:
        for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("WROTE", man, "conditions:", len(rows))
    for r in rows:
        print(f"  {r['condition_id']:<20} excerpts={r['n_excerpts']} sha={r['input_sha256'][:12]} user_chars={len(r['user'])}")

if __name__ == "__main__":
    import sys
    build(sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(os.path.abspath(__file__)))
