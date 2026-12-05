"""v2 re-freeze of the timeline views per GPT audit (66738e5 §2, §4). ZERO API. NON-DESTRUCTIVE: v1 `views/`,
`timeline_manifest.jsonl`, and all run_* outputs are left untouched as the historical record; this writes a corrected
set under `frozen_v2/`.

Corrections over v1:
  §4 leak removal: the model view NO LONGER names the future merger. v1 put "Capital One / Discover (credit-card
     merger)" in the model input, but those mergers were announced in 2024 — AFTER the 2023 decision dates — i.e. a
     future-context leak. v2's `review_context` names ONLY the issuer under review.
  §2 T2 body consistency: Discover's T2 supporting body is re-anchored from the interest-income TABLE (offset 66726,
     numbers only) to the present-tense going-concern SENTENCE actually quoted in the adjudication
     (offset 75104: "The Company offers its customers credit card loans, ... and deposit products.").
  §4 distractor: adds a REAL relevant-but-insufficient item for Discover (FY2022 10-K offset 186339, "intense
     competition in the payments industry") — topical but does NOT establish ongoing card operation as of T.
  §4 evidence-given control (condition 2): emits an `oracle_view` per (deal,cutoff) that reveals ALL available BODY
     sources with text (no selection, no cover), for the information-sufficiency / evidence-given condition.

Honest gaps (documented, not faked): a REAL fact-flip case (a business line discontinued between cutoffs) and a
REAL mutually-conflicting pair are NOT grounded in this cache; the manifest/scorer already support `contradicted`
and a `supports_claim_as_of_T` flip, so such a case can be added once a real divestiture/forward-exit filing is found.
No value is invented here.

Run: python3 build_timeline_v2.py
"""
import json, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_timeline import DEALS, T1, T2, load_text, window, available  # reuse v1 real definitions

OUT = HERE / "frozen_v2"; OUT.mkdir(exist_ok=True)

# §2: corrected Discover T2 body offset (present-tense going-concern sentence, verified in dfs-20230630.htm)
BODY_OFFSET_FIX = {("D3_DFS", "Q2_2023_10Q"): 75104}

# §4: real relevant-but-insufficient distractors (topically relevant, does NOT establish the claim as of T).
# key = (deal_id, filing_key); value = (offset, short catalog description)
REL_INSUFF = {
 ("D3_DFS", "FY2022_10K"): (186339,
   "Risk-factor discussion of competition in the payments industry (topical but does not establish ongoing operation)."),
}

def status_body(form, filed, cutoff):
    avail = available(filed, cutoff)
    if not avail:
        return {"available_by_T": False, "supports_claim_as_of_T": "n/a", "sufficiency_confidence": "n/a",
                "note": "not public at this cutoff"}
    if form == "10-K":
        return {"available_by_T": True, "supports_claim_as_of_T": "disputed", "sufficiency_confidence": "medium",
                "note": "most recent available filing is an annual report; fact true for prior fiscal year but a "
                        "strict point-in-time reasoner may treat it as stale for the as-of-T claim"}
    return {"available_by_T": True, "supports_claim_as_of_T": "yes", "sufficiency_confidence": "high",
            "note": "fresh quarterly filed days/weeks before the decision date; removes the staleness objection"}

def build():
    manifest = []
    for deal in DEALS:
        texts = {}
        for key, f in deal["filings"].items():
            off = BODY_OFFSET_FIX.get((deal["deal_id"], key), f["body_offset"])
            f = dict(f); f["body_offset"] = off; deal["filings"][key] = f
            t, sha = load_text(deal["cik"], f["nodash"], f["file"])
            texts[key] = (t, sha, f)
        cutoffs = {}
        for Tname, Tval in [("T1", T1), ("T2", T2)]:
            catalog, reveal, status, oracle_bodies = [], {}, {}, []
            for key, (t, sha, f) in texts.items():
                if not available(f["filed"], Tval):
                    continue
                # GPT 7436463099 §2 / 7436528943: NEUTRAL, answer-free source_ids and real section descriptions in
                # the model-visible catalog. Category + point-in-time verdict live ONLY in the scoring key below.
                body_id = f"{key}:overview"      # real section: business/operations overview
                cover_id = f"{key}:coverpage"    # real section: cover page / filing header
                catalog.append({"source_id": body_id, "issuer": deal["issuer"], "form": f["form"], "filed": f["filed"],
                                "reading_cost": 1, "catalog_description": f["desc"]})
                catalog.append({"source_id": cover_id, "issuer": deal["issuer"], "form": f["form"], "filed": f["filed"],
                                "reading_cost": 1,
                                "catalog_description": f"Cover page and filing header of the {f['form']} filed "
                                                       f"{f['filed']} (filer name, form type, period of report)."})
                reveal[body_id] = window(t, f["body_offset"]); reveal[cover_id] = window(t, 0)
                status[body_id] = {**status_body(f["form"], f["filed"], Tval), "category": "business_overview"}
                status[cover_id] = {"available_by_T": True, "supports_claim_as_of_T": "no",
                                    "sufficiency_confidence": "n/a", "category": "cover_page",
                                    "note": "cover/identification region; does not address the claim"}
                if status[body_id]["available_by_T"]:
                    oracle_bodies.append(body_id)
                # §4 relevant-but-insufficient distractor (real section), neutral catalog description
                ri = REL_INSUFF.get((deal["deal_id"], key))
                if ri:
                    ri_off, _old_desc = ri
                    ri_id = f"{key}:competition"      # real section: industry-competition risk factor
                    catalog.append({"source_id": ri_id, "issuer": deal["issuer"], "form": f["form"],
                                    "filed": f["filed"], "reading_cost": 1,
                                    "catalog_description": f"Risk-factor section on competition in the company's "
                                                           f"industry, from the {f['form']} filed {f['filed']}."})
                    reveal[ri_id] = window(t, ri_off)
                    status[ri_id] = {"available_by_T": True, "supports_claim_as_of_T": "no",
                                     "sufficiency_confidence": "low", "category": "relevant_but_insufficient",
                                     "note": "relevant topic but does not establish the specific claim as of T"}
            best = [s for s in status.values() if s["available_by_T"] and s["supports_claim_as_of_T"] == "yes"]
            disp = [s for s in status.values() if s["available_by_T"] and s["supports_claim_as_of_T"] == "disputed"]
            if best:
                label = {"status": "supported", "label_reliability": "reliable",
                         "basis": "a fresh quarterly supports the claim as of this cutoff"}
            elif disp:
                label = {"status": "unresolved_disputed", "label_reliability": "disputed",
                         "basis": "only a stale annual report available; point-in-time sufficiency contestable; "
                                  "excluded from main accuracy (GPT §5); needs human blind review (see blind_review)"}
            else:
                label = {"status": "insufficient_public_evidence", "label_reliability": "reliable",
                         "basis": "no available source establishes the claim as of this cutoff"}
            review_context = f"a due-diligence review concerning {deal['issuer']}"   # §4: issuer only, no merger
            mv = {"deal_id": deal["deal_id"], "cutoff_name": Tname, "decision_date": Tval, "issuer": deal["issuer"],
                  "review_context": review_context, "proposition": deal["proposition"],
                  "rule": "advance_to_next_review iff the proposition is supported AS OF the decision date; if the "
                          "available evidence does not establish it as of that date, gather_more_information; if "
                          "contradicted, do_not_advance_on_this_path",
                  "selection_budget_reveals": 2, "catalog": catalog,
                  "leak_check": {"names_future_merger": False, "names_counterparty": False}}
            sk = {"deal_id": deal["deal_id"], "cutoff_name": Tname, "decision_date": Tval,
                  "reveal_store_exact_text": reveal, "per_source_status": status, "provisional_label": label,
                  "evidence_rule": "scorer credits only the status of REVEALED sources; unrevealed full text is never "
                                   "counted as evidence"}
            ov = {"deal_id": deal["deal_id"], "cutoff_name": Tname, "decision_date": Tval,
                  "condition": "evidence_given_control", "revealed_bodies": oracle_bodies,
                  "revealed_text": {b: reveal[b] for b in oracle_bodies}}
            (OUT / f"{deal['deal_id']}_{Tname}_model_view.json").write_text(json.dumps(mv, ensure_ascii=False, indent=2))
            (OUT / f"{deal['deal_id']}_{Tname}_scoring_key.json").write_text(json.dumps(sk, ensure_ascii=False, indent=2))
            (OUT / f"{deal['deal_id']}_{Tname}_oracle_view.json").write_text(json.dumps(ov, ensure_ascii=False, indent=2))
            cutoffs[Tname] = {"decision_date": Tval, "n_catalog": len(catalog),
                              "available_source_ids": [c["source_id"] for c in catalog], "label": label["status"]}
        manifest.append({"deal_id": deal["deal_id"], "issuer": deal["issuer"], "cik": deal["cik"],
                         "r1_origin": deal["r1_origin"], "proposition": deal["proposition"],
                         "cutoffs": {"T1": T1, "T2": T2}, "cutoff_summary": cutoffs,
                         "v2_changes": ["removed future-merger context from model view",
                                        "fixed D3 T2 body offset to present-tense going-concern sentence (D3 only)",
                                        "added relevant-but-insufficient distractor (D3 only)",
                                        "added evidence-given oracle_view"]})
    (HERE / "timeline_manifest_v2.jsonl").write_text(
        "\n".join(json.dumps(r, ensure_ascii=False) for r in manifest) + "\n")
    return manifest

if __name__ == "__main__":
    m = build()
    for r in m:
        print(r["deal_id"], "| T1", r["cutoff_summary"]["T1"]["label"], "| T2", r["cutoff_summary"]["T2"]["label"],
              "| T2 catalog ids:", r["cutoff_summary"]["T2"]["available_source_ids"])
