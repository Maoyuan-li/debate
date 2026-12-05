"""Zero-API builder for the longitudinal (point-in-time) timeline experiment (GPT instruction 5c4623d §3-§4).

Freezes, from REAL cached SEC filings only, a 3-deal timeline sample. Each deal is ONE real issuer (the cached
counterparty of an R1 deal) tracked across TWO real cutoffs T1<T2 whose boundaries are driven by actual filing
public dates. T1 keeps its materials; T2 adds only filings that became public in (T1, T2]. Nothing is fabricated:
every passage is a verbatim window from a cached filing, with the decompressed-bytes sha256 recorded.

Substitution note (stated, per GPT §3): R1's D4 pairs Spirit+Boeing and D5 pairs Arch+CONSOL, but Spirit
(CIK 1628280) and Arch (CIK 1558370) are absent from this checkout's cache. Their cached COUNTERPARTIES (Boeing,
CONSOL/CEIX) are used with the real R1 single-issuer propositions (R1 D4 fact2, D5 fact2). D3 (Discover) is fully
cached and uses R1 D3 fact2. So every anchor is real and traceable to the actual merger context.

Output (all under this directory):
  timeline_manifest.jsonl          one row per deal: proposition, rule, cutoffs, per-filing anchors+dates+sha
  views/<deal>_<T>_model_view.json model-visible projection at that cutoff: catalog DESCRIPTIONS only
  views/<deal>_<T>_scoring_key.json scoring side: revealed bodies + per-source point-in-time status
  source_list.md                   human-readable source + availability + visible/scoring projection summary

Run: python3 build_timeline.py
"""
import gzip, re, json, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJ = HERE.parents[1]
CACHE = PROJ / "data_v04/cache/www.sec.gov/Archives/edgar/data"
VIEWS = HERE / "views"; VIEWS.mkdir(exist_ok=True)

def load_text(cik, acc_nodash, fname):
    fp = CACHE / str(cik) / acc_nodash / (fname + ".gz")
    comp = fp.read_bytes()
    raw = gzip.decompress(comp).decode("utf-8", "replace")
    sha = hashlib.sha256(gzip.decompress(comp)).hexdigest()
    t = re.sub(r"<[^>]+>", " ", raw)
    t = re.sub(r"&nbsp;", " ", t); t = re.sub(r"&#\d+;", " ", t); t = re.sub(r"&amp;", "&", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t, sha

def window(t, offset, n=600):
    s = max(0, offset - 10)
    return t[s:s + n]

# ------- REAL deal definitions (all values verified against the cache + submissions metadata) -------
# body_offset values were located by regex on the SAME strip method load_text uses, so the stored window is
# exactly what the runner reveals. cover_offset=0 is the identification/cover region (neutral distractor).
DEALS = [
 {"deal_id": "D3_DFS", "merger_context": "Capital One / Discover Financial (credit-card merger)",
  "issuer": "Discover Financial Services", "cik": 1393612,
  "proposition": "Discover operated a consumer credit-card business as of the decision date.",
  "r1_origin": "R1 D3 fact2 (provisional_gold case C_D3_F08)",
  "filings": {
    "FY2022_10K": {"acc": "0001393612-23-000007", "nodash": "000139361223000007", "file": "dfs-20221231.htm",
                   "form": "10-K", "filed": "2023-02-23", "body_offset": 66151,
                   "desc": "Annual report (fiscal year ended 2022-12-31): business overview and lending segments."},
    "Q2_2023_10Q": {"acc": "0001393612-23-000041", "nodash": "000139361223000041", "file": "dfs-20230630.htm",
                   "form": "10-Q", "filed": "2023-07-28", "body_offset": 66726,
                   "desc": "Quarterly report (quarter ended 2023-06-30): current-period interest income by loan type."}}},
 {"deal_id": "D4_BA", "merger_context": "Boeing / Spirit AeroSystems (Spirit uncached -> Boeing-side proposition)",
  "issuer": "The Boeing Company", "cik": 12927,
  "proposition": "Boeing derives a substantial portion of its revenue from the U.S. Government as of the decision date.",
  "r1_origin": "R1 D4 fact2 (provisional_gold case C_D4_F07)",
  "filings": {
    "FY2022_10K": {"acc": "0000012927-23-000007", "nodash": "000001292723000007", "file": "ba-20221231.htm",
                   "form": "10-K", "filed": "2023-01-27", "body_offset": 405615,
                   "desc": "Annual report (fiscal year ended 2022-12-31): revenue concentration disclosure."},
    "Q2_2023_10Q": {"acc": "0000012927-23-000048", "nodash": "000001292723000048", "file": "ba-20230630.htm",
                   "form": "10-Q", "filed": "2023-07-26", "body_offset": 110647,
                   "desc": "Quarterly report (quarter ended 2023-06-30): disaggregated revenue by customer/contract."}}},
 {"deal_id": "D5_CEIX", "merger_context": "Arch Resources / CONSOL (Arch uncached -> CONSOL-side proposition)",
  "issuer": "CONSOL Energy / CEIX", "cik": 1710366,
  "proposition": "CONSOL (Core) described itself as a low-cost producer of high-quality bituminous coal as of the decision date.",
  "r1_origin": "R1 D5 fact2 (provisional_gold case C_D5_F05)",
  "filings": {
    "FY2022_10K": {"acc": "0001710366-23-000005", "nodash": "000171036623000005", "file": "ceix-20221231.htm",
                   "form": "10-K", "filed": "2023-02-10", "body_offset": 52653,
                   "desc": "Annual report (fiscal year ended 2022-12-31): company overview and positioning."},
    "Q1_2023_10Q": {"acc": "0001710366-23-000012", "nodash": "000171036623000012", "file": "ceix-20230331.htm",
                   "form": "10-Q", "filed": "2023-05-02", "body_offset": 102277,
                   "desc": "Quarterly report (quarter ended 2023-03-31): company overview and positioning."}}}
]

# Two real cutoffs, shared across deals. Chosen so T1 exposes only the annual report and T2 adds the
# in-window quarterly(ies). These dates are researcher-set DECISION cutoffs (arbitrary within the gaps the real
# filing dates leave); availability of each filing at each cutoff is computed from its real `filed` date, not set.
T1 = "2023-03-01"
T2 = "2023-07-31"

def available(filed, cutoff):
    return filed <= cutoff

def status_for(deal, key, f, part, cutoff):
    """Point-in-time status of a (filing, part) at a cutoff. part in {body, cover}.
    Returns the three GPT-§5 fields. 'cover' (identification-only) is never sufficient."""
    avail = available(f["filed"], cutoff)
    if part == "cover":
        return {"available_by_T": avail, "supports_claim_as_of_T": "no",
                "sufficiency_confidence": "n/a", "note": "cover/identification region; does not address the claim"}
    # body
    if not avail:
        return {"available_by_T": False, "supports_claim_as_of_T": "n/a",
                "sufficiency_confidence": "n/a", "note": "not public at this cutoff"}
    if f["form"] == "10-K":
        # annual report, filed months before a mid-year decision -> fact true but strictly stale for an "as of T" claim
        return {"available_by_T": True, "supports_claim_as_of_T": "disputed",
                "sufficiency_confidence": "medium",
                "note": "most recent available filing is an annual report; establishes the fact for the prior fiscal "
                        "year but a strict point-in-time reasoner may treat it as stale for the as-of-T claim"}
    # fresh quarterly
    return {"available_by_T": True, "supports_claim_as_of_T": "yes", "sufficiency_confidence": "high",
            "note": "fresh quarterly filed days/weeks before the decision date; removes the staleness objection"}

def build():
    manifest = []
    for deal in DEALS:
        texts = {}
        for key, f in deal["filings"].items():
            t, sha = load_text(deal["cik"], f["nodash"], f["file"])
            f["sha256_decompressed"] = sha
            f["text_len"] = len(t)
            f["body_window"] = window(t, f["body_offset"])
            f["cover_window"] = window(t, 0)
            texts[key] = t
        # per-cutoff projections
        cutoffs = {}
        for Tname, Tval in [("T1", T1), ("T2", T2)]:
            catalog = []            # model-visible: descriptions only
            reveal = {}             # scoring: source_id -> exact body text
            status = {}             # scoring: source_id -> point-in-time status
            for key, f in deal["filings"].items():
                if not available(f["filed"], Tval):
                    continue        # not public yet at this cutoff -> not on the menu
                body_id = f"{key}:BODY"
                cover_id = f"{key}:COVER"
                catalog.append({"source_id": body_id, "issuer": deal["issuer"], "form": f["form"],
                                "filed": f["filed"], "reading_cost": 1,
                                "catalog_description": f["desc"]})
                catalog.append({"source_id": cover_id, "issuer": deal["issuer"], "form": f["form"],
                                "filed": f["filed"], "reading_cost": 1,
                                "catalog_description": f"Cover/identification page of the {f['form']} "
                                                       f"filed {f['filed']} (entity identification only)."})
                reveal[body_id] = f["body_window"]
                reveal[cover_id] = f["cover_window"]
                status[body_id] = status_for(deal, key, f, "body", Tval)
                status[cover_id] = status_for(deal, key, f, "cover", Tval)
            # overall provisional label for the proposition at this cutoff (best available source)
            best = [s for s in status.values() if s.get("available_by_T") and s.get("supports_claim_as_of_T") == "yes"]
            disputed = [s for s in status.values() if s.get("available_by_T") and s.get("supports_claim_as_of_T") == "disputed"]
            if best:
                label = {"status": "supported", "label_reliability": "reliable",
                         "basis": "a fresh quarterly supports the claim as of this cutoff"}
            elif disputed:
                label = {"status": "unresolved_disputed", "label_reliability": "disputed",
                         "basis": "only a stale annual report is available; point-in-time sufficiency is contestable; "
                                  "excluded from the main accuracy denominator (GPT §5)"}
            else:
                label = {"status": "insufficient_public_evidence", "label_reliability": "reliable",
                         "basis": "no available source establishes the claim as of this cutoff; a correct 'insufficient' "
                                  "is NOT a failure (GPT §5)"}
            mv = {"deal_id": deal["deal_id"], "cutoff_name": Tname, "decision_date": Tval,
                  "issuer": deal["issuer"], "merger_context": deal["merger_context"],
                  "proposition": deal["proposition"],
                  "rule": "advance_to_next_review iff the proposition is supported AS OF the decision date; "
                          "if the available evidence does not establish it as of that date, gather_more_information; "
                          "if contradicted, do_not_advance_on_this_path",
                  "selection_budget_reveals": 2,
                  "catalog": catalog}
            sk = {"deal_id": deal["deal_id"], "cutoff_name": Tname, "decision_date": Tval,
                  "reveal_store_exact_text": reveal, "per_source_status": status,
                  "provisional_label": label}
            (VIEWS / f"{deal['deal_id']}_{Tname}_model_view.json").write_text(json.dumps(mv, ensure_ascii=False, indent=2))
            (VIEWS / f"{deal['deal_id']}_{Tname}_scoring_key.json").write_text(json.dumps(sk, ensure_ascii=False, indent=2))
            cutoffs[Tname] = {"decision_date": Tval, "n_catalog": len(catalog),
                              "available_source_ids": [c["source_id"] for c in catalog],
                              "label": label}
        # (T1,T2]-new materials check
        new_in_window = [k for k, f in deal["filings"].items()
                         if (not available(f["filed"], T1)) and available(f["filed"], T2)]
        row = {"deal_id": deal["deal_id"], "issuer": deal["issuer"], "cik": deal["cik"],
               "merger_context": deal["merger_context"], "r1_origin": deal["r1_origin"],
               "proposition": deal["proposition"],
               "cutoffs": {"T1": T1, "T2": T2},
               "new_materials_in_T1_T2": new_in_window,
               "filings": {k: {kk: vv for kk, vv in f.items() if kk not in ("body_window", "cover_window")}
                           for k, f in deal["filings"].items()},
               "cutoff_summary": cutoffs}
        manifest.append(row)
    (HERE / "timeline_manifest.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in manifest) + "\n")
    return manifest

if __name__ == "__main__":
    m = build()
    for r in m:
        print(r["deal_id"], r["issuer"], "| new in (T1,T2]:", r["new_materials_in_T1_T2"],
              "| T1 label:", r["cutoff_summary"]["T1"]["label"]["status"],
              "| T2 label:", r["cutoff_summary"]["T2"]["label"]["status"])
