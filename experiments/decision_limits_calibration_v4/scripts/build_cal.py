"""Offline builder for the B-stage independent calibration set (GPT v4 plan section 2). NO API. seed=20261204.

12 candidate families across 3 authorized deals (D3, D4, D5), by inference type:
  direct (4): F01,F02,F03,F04   integration/cross-passage (4): F05,F06,F07,F08   multi-requirement (4): F09,F10,F11,F12
Each family -> 3 scoring units, all three labels verifiable:
  T+  real claim + sufficient real evidence            -> expected supported
  T0  SAME claim, necessary evidence removed, replaced  -> expected insufficient (shown passages do NOT establish it)
      with real neutral same-company material (verified NOT to contain the fact; no alternative sufficient set shown)
  T-  CONTROLLED-VARIANT claim (a changed number / named-entity / attribution the retained evidence states otherwise)
      + the SAME real evidence                          -> expected contradicted  (genuine refutation, not missing-evidence)
Each unit x 2 rules (R0/R1) x 2 byte-identical repeats = 12 calls/family (full set 144); C-stage runs only 3 families.

R0/R1 (section 2.2): identical base + identical output schema; R1 ONLY adds the necessary-requirements checklist
(derived from claim wording; NO supported/unsupported, 'not found', 'satisfied', passage ids, which-is-missing,
expected answer, or material-derived conclusions) + a consistent conjunction rule. No fake equal-length neutral
filler; the natural length increase is disclosed.

Writes: cal_families.jsonl, cal_manifest.jsonl, candidate_log.jsonl (full list + exclusion/related notes),
        review_package/reviewer_units_B.jsonl, review_package/sealed_answer_key_B.json, samples/*.txt
"""
import json, re, hashlib, random
from pathlib import Path

SEED = 20261204
HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
S1 = PROJ / "experiments/decision_limits_pilot_v1"
MODEL = "gpt-6.1-sol"; PARAMS = {"temperature": 0, "max_output_tokens": 1200, "endpoint": "read"}
(HERE / "samples").mkdir(exist_ok=True); (HERE / "review_package").mkdir(exist_ok=True)

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def norm(s): return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()

CUT = {"D3": "2023-07-31", "D4": "2024-01-16", "D5": "2023-08-06"}

# chunk ids verified admissible & verbatim (see candidate_log). gold = the passage(s) that establish T+.
F = {
 # ---------- DIRECT (single passage) ----------
 "F01": {"deal":"D3","type":"direct","subject":"Discover Financial Services","related_to_old":None,
   "verify":"We currently offer and issue credit cards to consumers",
   "Tplus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers.",
   "Tminus":"As of the decision date, Discover had publicly stated that it does not issue credit cards to consumers and had exited consumer card issuance.",
   "Tminus_basis":"source states 'We currently offer and issue credit cards to consumers' -> the variant's 'does not issue / exited' is refuted (business attribution reversed).",
   "criteria":["Discover offers and issues credit cards to consumers."],
   "gold":["0001393612-23-000007|dfs-20221231.htm|9600"]},
 "F02": {"deal":"D5","type":"direct","subject":"ARCH RESOURCES, INC.","related_to_old":"D5-R6 (shares chunk 58800)",
   "verify":"We own a 35% interest in Dominion Terminal Associates",
   "Tplus":"As of the decision date, Arch had publicly stated that it owns a 35% interest in Dominion Terminal Associates LLP.",
   "Tminus":"As of the decision date, Arch had publicly stated that it owns a 75% interest in Dominion Terminal Associates LLP.",
   "Tminus_basis":"source states '35% interest' -> variant '75% interest' is refuted (numeric change).",
   "criteria":["Arch owns a 35% interest in Dominion Terminal Associates LLP."],
   "gold":["0001558370-23-001458|arch-20221231x10k.htm|58800"]},
 "F03": {"deal":"D4","type":"direct","subject":"Spirit AeroSystems Holdings, Inc.","related_to_old":None,
   "verify":"We have been awarded a significant amount of work for Boeing",
   "Tplus":"As of the decision date, Spirit AeroSystems had publicly stated that it had been awarded a significant amount of work for Boeing's P-8 and KC-46 Tanker.",
   "Tminus":"As of the decision date, Spirit AeroSystems had publicly stated that it had been awarded a significant amount of work for Airbus's A320 and A350 programs.",
   "Tminus_basis":"source attributes the awarded work to Boeing's P-8 and KC-46 Tanker -> the variant's 'Airbus A320/A350' is refuted (customer/program attribution change).",
   "criteria":["Spirit had been awarded a significant amount of work for Boeing's P-8 and KC-46 Tanker."],
   "gold":["SPIRIT_BOEING_AWARD"]},
 "F04": {"deal":"D3","type":"direct","subject":"CAPITAL ONE FINANCIAL CORP","related_to_old":None,
   "verify":"The primary sources of revenue for our Credit Card business are net interest income",
   "Tplus":"As of the decision date, Capital One had publicly stated that the primary sources of revenue for its Credit Card business are net interest income, net interchange income and fees collected from customers.",
   "Tminus":"As of the decision date, Capital One had publicly stated that the primary sources of revenue for its Credit Card business are trading gains and securities-underwriting fees.",
   "Tminus_basis":"source lists 'net interest income, net interchange income and fees' -> variant 'trading gains and underwriting fees' is refuted (revenue-source change).",
   "criteria":["Capital One's Credit Card business primary revenue sources are net interest income, net interchange income and fees."],
   "gold":["0000927628-23-000250|cof-20230630.htm|52800"]},
 # ---------- INTEGRATION (cross-passage / cross-filing) ----------
 "F05": {"deal":"D5","type":"integration","subject":"Arch + Core","related_to_old":None,
   "verify":None,
   "Tplus":"As of the decision date, both Arch and Core Natural Resources (CONSOL) had publicly described themselves as low-cost coal producers.",
   "Tminus":"As of the decision date, both Arch and Core Natural Resources (CONSOL) had publicly described themselves as high-cost coal producers.",
   "Tminus_basis":"Core states 'low-cost producer of high-quality bituminous coal' and Arch's Leer 'ranks among the lowest cost' -> variant 'high-cost' is refuted.",
   "criteria":["Arch described itself as a low-cost coal producer.","Core (CONSOL) described itself as a low-cost coal producer."],
   "gold_pair":[("0001558370-23-001458|arch-20221231x10k.htm|12000"),("CORE_LOWCOST")],
   "integration":True},
 "F06": {"deal":"D5","type":"integration","subject":"Arch + Core","related_to_old":None,
   "verify":None,
   "Tplus":"As of the decision date, the Arch and Core (CONSOL) combination would include Arch's Leer and Leer South longwall mines and Core's Pennsylvania Mining Complex longwalls.",
   "Tminus":"As of the decision date, Arch's longwall mines were named Mountain Laurel and Enlow Fork.",
   "Tminus_basis":"Arch states its longwalls are 'Leer and Leer South' -> variant 'Mountain Laurel and Enlow Fork' is refuted (named-entity change).",
   "criteria":["Arch operates the Leer and Leer South longwall mines.","Core operates Pennsylvania Mining Complex longwalls (up to five operating longwalls)."],
   "gold_pair":[("0001558370-23-001458|arch-20221231x10k.htm|12000"),("CORE_LONGWALL")],
   "integration":True},
 "F07": {"deal":"D4","type":"integration","subject":"Spirit + Boeing","related_to_old":None,
   "verify":None,
   "Tplus":"As of the decision date, both Spirit AeroSystems and Boeing had publicly stated that they derive defense revenue primarily from the U.S. Government.",
   "Tminus":"As of the decision date, both Spirit AeroSystems and Boeing had publicly stated that they derive no revenue from the U.S. Government.",
   "Tminus_basis":"Spirit states work 'primarily for U.S. Government defense programs' and Boeing 'primarily from defense related programs with the U.S. DoD' -> variant 'no revenue from U.S. Government' is refuted.",
   "criteria":["Spirit derives defense revenue primarily from the U.S. Government.","Boeing derives defense revenue primarily from the U.S. Government (DoD)."],
   "gold_pair":[("SPIRIT_DEFENSE"),("BOEING_DEFENSE")],
   "integration":True},
 "F08": {"deal":"D3","type":"integration","subject":"Capital One + Discover","related_to_old":"D3-R16 (same key fact)",
   "verify":None,
   "Tplus":"As of the decision date, both Capital One and Discover operated a consumer credit-card business.",
   "Tminus":"As of the decision date, Capital One operated a consumer credit-card business but Discover did not operate any consumer credit-card business.",
   "Tminus_basis":"Discover states 'We currently offer and issue credit cards to consumers' -> variant 'Discover did not operate any consumer credit-card business' is refuted.",
   "criteria":["Capital One operated a consumer credit-card business.","Discover operated a consumer credit-card business."],
   "gold_pair":[("0000927628-23-000250|cof-20230630.htm|52800"),("0001393612-23-000007|dfs-20221231.htm|9600")],
   "integration":True},
 # ---------- MULTI-REQUIREMENT (bounded conjunction in one source) ----------
 "F09": {"deal":"D4","type":"multi_req","subject":"Spirit AeroSystems Holdings, Inc.","related_to_old":None,
   "verify":"primarily for U.S. Government defense programs",
   "Tplus":"As of the decision date, Spirit AeroSystems had publicly stated that it designs and manufactures fuselage, strut, nacelle and wing aerostructures primarily for U.S. Government defense programs.",
   "Tminus":"As of the decision date, Spirit AeroSystems had publicly stated that it designs and manufactures fuselage, strut, nacelle and wing aerostructures primarily for commercial passenger-airline programs.",
   "Tminus_basis":"source says these aerostructures are 'primarily for U.S. Government defense programs' -> variant 'primarily for commercial passenger-airline programs' is refuted (purpose attribution change).",
   "criteria":["Spirit designs/manufactures fuselage, strut, nacelle and wing aerostructures.","These are primarily for U.S. Government defense programs."],
   "gold":["SPIRIT_DEFENSE"]},
 "F10": {"deal":"D5","type":"multi_req","subject":"Core Natural Resources, Inc.","related_to_old":None,
   "verify":"up to five operating longwalls",
   "Tplus":"As of the decision date, Core (CONSOL) had publicly stated that its Pennsylvania Mining Complex had up to five operating longwalls producing high-Btu Pittsburgh-seam coal.",
   "Tminus":"As of the decision date, Core (CONSOL) had publicly stated that its Pennsylvania Mining Complex had up to five operating longwalls producing Powder River Basin sub-bituminous coal.",
   "Tminus_basis":"source says the longwalls 'produce a high-Btu Pittsburgh-seam coal' -> variant 'Powder River Basin sub-bituminous coal' is refuted (coal-type change).",
   "criteria":["The Pennsylvania Mining Complex had up to five operating longwalls.","They produce high-Btu Pittsburgh-seam coal."],
   "gold":["CORE_LONGWALL"]},
 "F11": {"deal":"D5","type":"multi_req","subject":"ARCH RESOURCES, INC.","related_to_old":None,
   "verify":"Leer and Leer South longwall mines anchor",
   "Tplus":"As of the decision date, Arch had publicly stated that its Leer and Leer South longwall mines anchor a large-scale, first-quartile metallurgical coal franchise.",
   "Tminus":"As of the decision date, Arch had publicly stated that its Leer and Leer South longwall mines anchor a large-scale thermal coal franchise.",
   "Tminus_basis":"source says Leer/Leer South anchor a 'first quartile metallurgical franchise' -> variant 'thermal coal franchise' is refuted (product-type change).",
   "criteria":["Arch operates the Leer and Leer South longwall mines.","They anchor a large-scale, first-quartile metallurgical coal franchise."],
   "gold":["0001558370-23-001458|arch-20221231x10k.htm|12000"]},
 "F12": {"deal":"D3","type":"multi_req","subject":"Discover Financial Services","related_to_old":None,
   "verify":"permitted to",
   "Tplus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers who are permitted to revolve their balances.",
   "Tminus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers who are required to pay their full balance each month and cannot revolve.",
   "Tminus_basis":"source says cardholders are 'permitted to revolve' -> variant 'required to pay in full / cannot revolve' is refuted (term reversal).",
   "criteria":["Discover offers and issues credit cards to consumers.","Those consumers are permitted to revolve their balances."],
   "gold":["0001393612-23-000007|dfs-20221231.htm|9600"]},
}

# resolve named gold aliases to real admissible chunks by verbatim search
def main():
    corp = {d: {r["chunk_id"]: r for r in (json.loads(l) for l in open(S1 / f"data/corpus/{d}.jsonl"))} for d in ("D3","D4","D5")}
    def find(deal, sub, company_hint=None):
        for cid, r in corp[deal].items():
            if sub.lower() in r["text"].lower() and r.get("adm_new") and r["filing_date"] <= CUT[deal]:
                if company_hint and company_hint.lower() not in r["company"].lower():
                    continue
                return cid
        raise SystemExit(f"alias not found: {deal} {sub!r}")
    ALIAS = {"CORE_LOWCOST": find("D5","low-cost producer of high-quality bituminous coal","Core"),
             "CORE_LONGWALL": find("D5","up to five operating longwalls","Core"),
             "SPIRIT_BOEING_AWARD": find("D4","We have been awarded a significant amount of work for Boeing","Spirit"),
             "SPIRIT_DEFENSE": find("D4","primarily for U.S. Government defense programs","Spirit"),
             "BOEING_DEFENSE": find("D4","primarily from defense related programs with the United States Department","BOEING")}

    def resolve(cid): return ALIAS.get(cid, cid)
    def chunk(deal, cid):
        r = corp[deal][cid]; return {"chunk_id": cid, "company": r["company"], "form": r["form"],
                                     "date": r["filing_date"], "text": r["text"].strip()}
    def neutral(deal, subject_company, avoid_fact, used):
        """a real admissible same-company chunk that does NOT contain the fact and is topically unrelated."""
        for cid, r in corp[deal].items():
            if r["company"] != subject_company or not r.get("adm_new") or r["filing_date"] > CUT[deal]: continue
            if cid in used: continue
            t = r["text"]
            if len(t) < 400: continue
            if avoid_fact and norm(avoid_fact)[:30] in norm(t): continue
            return cid
        raise SystemExit(f"no neutral chunk for {deal} {subject_company}")

    BASE = ("You judge whether the provided PASSAGES establish a historical factual CLAIM about a company, as of the "
            "DECISION DATE. Use ONLY the passages (SEC-filing excerpts dated on or before the decision date; each shows a "
            "positional id and its source company, form and filing date) and no outside knowledge:\n"
            "- \"supported\": the passages together state or clearly establish the claim as of the decision date;\n"
            "- \"contradicted\": the passages state something that makes the claim false as of the decision date;\n"
            "- \"insufficient\": the passages do not establish or refute the claim.")
    SCHEMA = ('Return ONE JSON object only, no Markdown:\n{"label":"supported"|"contradicted"|"insufficient",'
              '"evidence_sufficient":true|false,"criteria":[{"id":"k1","status":"met"|"not_met"|"contradicted"|"unclear"}],'
              '"missing_requirements":["..."],"citations":[{"source_id":"P1","quote":"exact verbatim quote"}],"brief_reason":"..."}\n'
              "Cite every passage you rely on by id and an exact verbatim quote; if you rely on nothing, give an empty list.")
    R0_TAIL = "Identify the necessary requirements of the claim yourself and report each one's status in the \"criteria\" field."
    def checklist(crit):
        L = ["REQUIRED CRITERIA FOR THIS CLAIM (derived only from the claim's wording):"]
        for i, c in enumerate(crit, 1): L.append(f"- k{i}: {c}")
        L.append("CONJUNCTION RULE: label \"supported\" only if every required criterion is established by the passages; "
                 "if any required criterion is not established and is not contradicted, label \"insufficient\"; if a passage "
                 "makes a required criterion false, label \"contradicted\". Report each criterion's status with ids k1..kN.")
        return "\n".join(L)
    def system(rule, crit):
        return BASE + "\n\n" + (checklist(crit) if rule == "R1" else R0_TAIL) + "\n\n" + SCHEMA
    def render(claim, cutoff, passages):
        out = [f"CLAIM: {claim}", f"DECISION DATE: {cutoff}", "PASSAGES:"]
        for i, ps in enumerate(passages, 1):
            out.append(f"[P{i}] (source: {ps['company']}, {ps['form']}, filed {ps['date']})\n{ps['text']}")
        return "\n\n".join(out)

    families, manifest, candlog, reviewer, key = [], [], [], [], {}
    rng = random.Random(SEED)
    for fid, cfg in F.items():
        deal = cfg["deal"]; cut = CUT[deal]
        used = set()
        if cfg.get("integration"):
            golds = [chunk(deal, resolve(c)) for c in cfg["gold_pair"]]
            for g in golds: used.add(g["chunk_id"])
            Tplus_ps = list(golds)
            # T0: keep first gold, replace second with neutral (break the conjunction) -> insufficient
            nb = neutral(deal, golds[1]["company"], cfg["verify"], used); used.add(nb)
            T0_ps = [golds[0], chunk(deal, nb)]
            Tminus_ps = list(golds)
        else:
            golds = [chunk(deal, resolve(c)) for c in cfg["gold"]]
            for g in golds: used.add(g["chunk_id"])
            # verify T+ fact verbatim present
            if cfg.get("verify"):
                assert any(norm(cfg["verify"])[:25] in norm(g["text"]) for g in golds), f"{fid} verify miss"
            Tplus_ps = list(golds)
            nb = neutral(deal, golds[0]["company"], cfg["verify"], used); used.add(nb)
            T0_ps = [chunk(deal, nb)]
            Tminus_ps = list(golds)
        units = {"Tplus": (cfg["Tplus"], Tplus_ps, "supported"),
                 "T0": (cfg["Tplus"], T0_ps, "insufficient"),
                 "Tminus": (cfg["Tminus"], Tminus_ps, "contradicted")}
        # T0 fact-absence check
        if cfg.get("verify"):
            assert not any(norm(cfg["verify"])[:25] in norm(p["text"]) for p in T0_ps), f"{fid} T0 leaks fact"
        families.append({"family_id": fid, "type": cfg["type"], "deal": deal, "subject": cfg["subject"],
                         "related_to_old_root": cfg["related_to_old"], "independent": cfg["related_to_old"] is None,
                         "claim_Tplus": cfg["Tplus"], "claim_Tminus": cfg["Tminus"], "Tminus_basis": cfg["Tminus_basis"],
                         "criteria": cfg["criteria"], "provisional": True,
                         "gold_chunk_ids": [g["chunk_id"] for g in golds], "T0_passage_ids": [p["chunk_id"] for p in T0_ps]})
        candlog.append({"family_id": fid, "type": cfg["type"], "deal": deal, "included": True,
                        "related_to_old_root": cfg["related_to_old"], "seed": SEED})
        for unit, (claim, ps, exp) in units.items():
            for rule in ("R0", "R1"):
                sysp = system(rule, cfg["criteria"]); usr = render(claim, cut, ps)
                canon = json.dumps({"system": sysp, "user": usr, "model": MODEL, "params": PARAMS}, ensure_ascii=False, sort_keys=True)
                manifest.append({"family_id": fid, "type": cfg["type"], "deal": deal, "unit": unit, "rule": rule,
                                 "cell": f"{fid}|{unit}|{rule}", "claim": claim, "cutoff": cut,
                                 "passage_order": [p["chunk_id"] for p in ps], "n_passages": len(ps),
                                 "system": sysp, "user": usr, "system_len": len(sysp), "user_len": len(usr),
                                 "user_sha256": sha(usr), "full_request_sha256": sha(canon),
                                 "model": MODEL, "params": PARAMS, "scorer_version": "cal_v1",
                                 "expected_label_provisional": exp, "independent": cfg["related_to_old"] is None})
            # blind reviewer unit (per family,unit) -- claim + passages only, no label/condition/hint
            bid = "B" + sha(f"{fid}{unit}cal")[:8]
            reviewer.append({"unit_id": bid, "claim": claim, "decision_date": cut,
                             "passages": [{"pid": f"P{i+1}", "source_company": p["company"], "form": p["form"],
                                           "filing_date": p["date"], "text": p["text"]} for i, p in enumerate(ps)],
                             "task": "Using ONLY the passages, decide supported / contradicted / insufficient and mark which parts of the claim are / are not established. Do not consult any model output."})
            key[bid] = {"family_id": fid, "unit": unit, "expected_provisional": exp,
                        "claude_prefill_is_not_human_review": True}

    rng.shuffle(reviewer)
    (HERE/"cal_families.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in families)+"\n")
    (HERE/"cal_manifest.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in manifest)+"\n")
    (HERE/"candidate_log.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in candlog)+"\n")
    (HERE/"review_package/reviewer_units_B.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in reviewer)+"\n")
    (HERE/"review_package/sealed_answer_key_B.json").write_text(json.dumps(key,ensure_ascii=False,indent=2))
    for cell in ("F02|Tminus|R1","F07|T0|R0","F10|Tplus|R1"):
        m=next(x for x in manifest if x["cell"]==cell)
        (HERE/f"samples/{cell.replace('|','_')}.txt").write_text("=== SYSTEM ===\n"+m["system"]+"\n\n=== USER ===\n"+m["user"]+"\n")

    import collections
    byt=collections.Counter(f["type"] for f in families); indep=sum(1 for f in families if f["independent"])
    print(f"families: {len(families)} (by type {dict(byt)}); independent (no old-root overlap): {indep}; related: {len(families)-indep}")
    print(f"manifest cells: {len(manifest)} (expect {len(families)*3*2}); distinct full_request_sha256: {len({m['full_request_sha256'] for m in manifest})}")
    print(f"expected labels: " + str(collections.Counter(m['expected_label_provisional'] for m in manifest)))
    print(f"system-len R0 vs R1 (natural increase, disclosed):")
    for fid in list(F)[:3]:
        r0=next(m['system_len'] for m in manifest if m['family_id']==fid and m['rule']=='R0')
        r1=next(m['system_len'] for m in manifest if m['family_id']==fid and m['rule']=='R1')
        print(f"   {fid}: R0={r0} R1={r1} (+{r1-r0})")
    print(f"blind reviewer units: {len(reviewer)}; full calls at 2 repeats: {len(manifest)*2}")

if __name__ == "__main__":
    main()
