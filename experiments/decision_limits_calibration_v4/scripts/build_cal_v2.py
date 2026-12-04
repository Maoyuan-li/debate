"""REPAIR build (GPT audit 2026-12-04, commit 12527f5). NO API. seed=20261204.

Fixes vs build_cal.py (originals preserved; this writes a parallel ../repair/ version + changelog):
  P0a: T- units no longer reuse the T+ checklist. criteria_by_unit = {Tplus:crit+, T0:crit+, Tminus:crit-}.
       crit- restates the T- (false) claim's own components faithfully (subject/number/negation/scope kept),
       gives NO answer / evidence location / missing status / verdict hint.
  P0b: claim scope / refutation-logic repairs
       F03 T-: 'Airbus A320/A350' (unmentioned, not refuted) -> DIRECT NEGATION of the Boeing-award fact.
       F05   : narrowed to the real objects -- Arch's *Leer franchise* ranks among lowest cost (NOT whole
               company) + Core self-described low-cost producer; two passages are a genuine necessary conjunction.
       F06   : keep the two-party structure; T- changes ONE requirement (Arch mine names), not the structure.
       F07   : Spirit part scoped to its Defense & Space segment; T- flips ONE party (Boeing).
       F09   : scope bounded to 'within its Defense & Space segment' (company overall is primarily commercial).
       F10   : grounded to the gold passage's own wording (Bailey/Enlow Fork/Harvey mines); drop unestablished
               'Pennsylvania Mining Complex' name.
  Conjunction rule made explicit with precedence: contradiction > missing. R0/R1 share identical label defs.
  Every T- carries refute_anchor: a verbatim evidence substring establishing the fact the variant contradicts
  (so the refutation is genuine, NOT missing-evidence). Asserted present in the T- passages.

Writes ../repair/: cal_families_v2.jsonl, cal_manifest_v2.jsonl, candidate_log_v2.jsonl,
       review_package/reviewer_units_B_v2.jsonl, review_package/sealed_answer_key_B_v2.json, samples_v2/*.txt
"""
import json, re, hashlib, random
from pathlib import Path

SEED = 20261204
HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
S1 = PROJ / "experiments/decision_limits_pilot_v1"
MODEL = "gpt-6.1-sol"; PARAMS = {"temperature": 0, "max_output_tokens": 1200, "endpoint": "read"}
OUT = HERE / "repair"; (OUT / "review_package").mkdir(parents=True, exist_ok=True); (OUT / "samples_v2").mkdir(exist_ok=True)

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()
def norm(s): return re.sub(r"\s+", " ", (s or "").replace("’", "'")).strip().lower()
def has(text, sub): return norm(sub) in norm(text)

CUT = {"D3": "2023-07-31", "D4": "2024-01-16", "D5": "2023-08-06"}

# gold aliases resolved by verbatim search (same mechanism as v1 build)
ALIAS_SPEC = {
 "CORE_LOWCOST":       ("D5", "low-cost producer of high-quality bituminous coal", "Core"),
 "CORE_LONGWALL":      ("D5", "up to five operating longwalls", "Core"),
 "SPIRIT_BOEING_AWARD":("D4", "We have been awarded a significant amount of work for Boeing", "Spirit"),
 "SPIRIT_DEFENSE":     ("D4", "primarily for U.S. Government defense programs", "Spirit"),
 "BOEING_DEFENSE":     ("D4", "primarily from defense related programs with the United States Department", "BOEING"),
}

# F dict: criteria_Tplus used by Tplus & T0 (same claim); criteria_Tminus used by Tminus.
F = {
 # ---------------- DIRECT ----------------
 "F01": {"deal":"D3","type":"direct","subject":"Discover Financial Services","related_to_old":None,
   "verify":"We currently offer and issue credit cards to consumers",
   "Tplus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers.",
   "Tminus":"As of the decision date, Discover had publicly stated that it does not issue credit cards to consumers and had exited consumer card issuance.",
   "Tminus_basis":"source states 'We currently offer and issue credit cards to consumers' -> the variant 'does not issue / exited' is directly refuted (business attribution reversed).",
   "refute_anchor":"offer and issue credit cards to consumers",
   "criteria_Tplus":["Discover offers and issues credit cards to consumers."],
   "criteria_Tminus":["Discover does not issue credit cards to consumers (it has exited consumer card issuance)."],
   "gold":["0001393612-23-000007|dfs-20221231.htm|9600"]},
 "F02": {"deal":"D5","type":"direct","subject":"ARCH RESOURCES, INC.","related_to_old":"D5-R6 (shares chunk 58800)",
   "verify":"We own a 35% interest in Dominion Terminal Associates",
   "Tplus":"As of the decision date, Arch had publicly stated that it owns a 35% interest in Dominion Terminal Associates LLP.",
   "Tminus":"As of the decision date, Arch had publicly stated that it owns a 75% interest in Dominion Terminal Associates LLP.",
   "Tminus_basis":"source states '35% interest' -> variant '75% interest' is refuted (numeric change).",
   "refute_anchor":"35% interest in Dominion Terminal Associates",
   "criteria_Tplus":["Arch owns a 35% interest in Dominion Terminal Associates LLP."],
   "criteria_Tminus":["Arch owns a 75% interest in Dominion Terminal Associates LLP."],
   "gold":["0001558370-23-001458|arch-20221231x10k.htm|58800"]},
 "F03": {"deal":"D4","type":"direct","subject":"Spirit AeroSystems Holdings, Inc.","related_to_old":None,
   "verify":"We have been awarded a significant amount of work for Boeing",
   "Tplus":"As of the decision date, Spirit AeroSystems had publicly stated that it had been awarded a significant amount of work for Boeing's P-8 and KC-46 Tanker.",
   # REPAIR: direct negation of the SAME explicitly-scoped fact (not an unmentioned alternative customer).
   "Tminus":"As of the decision date, Spirit AeroSystems had publicly stated that it had NOT been awarded any significant work for Boeing's P-8 and KC-46 Tanker.",
   "Tminus_basis":"source states 'We have been awarded a significant amount of work for Boeing's P-8 and KC-46 Tanker' -> the variant 'had NOT been awarded any significant work for [that same program]' is directly refuted. (Old 'Airbus A320/A350' variant withdrawn: evidence silence on Airbus is missing-evidence, not refutation.)",
   "refute_anchor":"awarded a significant amount of work for Boeing",
   "criteria_Tplus":["Spirit had been awarded a significant amount of work for Boeing's P-8 and KC-46 Tanker."],
   "criteria_Tminus":["Spirit had NOT been awarded significant work for Boeing's P-8 and KC-46 Tanker."],
   "gold":["SPIRIT_BOEING_AWARD"]},
 "F04": {"deal":"D3","type":"direct","subject":"CAPITAL ONE FINANCIAL CORP","related_to_old":None,
   "verify":"The primary sources of revenue for our Credit Card business are net interest income",
   "Tplus":"As of the decision date, Capital One had publicly stated that the primary sources of revenue for its Credit Card business are net interest income, net interchange income and fees collected from customers.",
   "Tminus":"As of the decision date, Capital One had publicly stated that the primary sources of revenue for its Credit Card business are trading gains and securities-underwriting fees.",
   "Tminus_basis":"source lists the primary sources as 'net interest income, net interchange income and fees' -> variant 'trading gains and underwriting fees' is refuted (the stated primary-source set is determinate).",
   "refute_anchor":"primary sources of revenue for our Credit Card business are net interest income",
   "criteria_Tplus":["Capital One's Credit Card business primary revenue sources are net interest income, net interchange income and fees collected from customers."],
   "criteria_Tminus":["Capital One's Credit Card business primary revenue sources are trading gains and securities-underwriting fees."],
   "gold":["0000927628-23-000250|cof-20230630.htm|52800"]},
 # ---------------- INTEGRATION (cross-passage necessary conjunction) ----------------
 "F05": {"deal":"D5","type":"integration","subject":"Arch (Leer franchise) + Core","related_to_old":None,
   # REPAIR: narrowed to the real objects each passage actually describes.
   "Tplus":"As of the decision date, Arch had publicly described its Leer franchise as ranking among the lowest-cost, and Core (CONSOL / Core Natural Resources) had publicly described itself as a low-cost producer of high-quality bituminous coal.",
   "Tminus":"As of the decision date, Arch had publicly described its Leer franchise as ranking among the HIGHEST-cost, and Core (CONSOL / Core Natural Resources) had publicly described itself as a low-cost producer of high-quality bituminous coal.",
   "Tminus_basis":"Arch states the Leer franchise 'consistently ranks among the lowest cost' -> variant 'highest-cost' for the SAME object is refuted; Core requirement kept true so exactly one target requirement is flipped.",
   "refute_anchor":"ranks among the lowest cost",
   "criteria_Tplus":["Arch describes its Leer franchise as ranking among the lowest cost.","Core describes itself as a low-cost producer of high-quality bituminous coal."],
   "criteria_Tminus":["Arch describes its Leer franchise as ranking among the highest cost.","Core describes itself as a low-cost producer of high-quality bituminous coal."],
   "gold_pair":["0001558370-23-001458|arch-20221231x10k.htm|12000","CORE_LOWCOST"],
   "remove_second_fact":"low-cost producer of high-quality bituminous coal",  # for T0 neutral check
   "integration":True},
 "F06": {"deal":"D5","type":"integration","subject":"Arch + Core (longwall mines)","related_to_old":None,
   "Tplus":"As of the decision date, Arch had publicly stated that it operates the Leer and Leer South longwall mines, and Core (CONSOL) had publicly stated that its low-cost mines have up to five operating longwalls.",
   # REPAIR: keep two-party structure; flip ONLY Arch's mine-name requirement.
   "Tminus":"As of the decision date, Arch had publicly stated that its longwall mines are the Mountain Laurel and Enlow Fork mines, and Core (CONSOL) had publicly stated that its low-cost mines have up to five operating longwalls.",
   "Tminus_basis":"Arch states 'Leer and Leer South longwall mines anchor' its franchise -> variant naming Arch's longwall mines 'Mountain Laurel and Enlow Fork' is refuted (named-entity change); Core requirement kept true.",
   "refute_anchor":"Leer and Leer South longwall mines anchor",
   "criteria_Tplus":["Arch operates the Leer and Leer South longwall mines.","Core's low-cost mines have up to five operating longwalls."],
   "criteria_Tminus":["Arch's longwall mines are the Mountain Laurel and Enlow Fork mines.","Core's low-cost mines have up to five operating longwalls."],
   "gold_pair":["0001558370-23-001458|arch-20221231x10k.htm|12000","CORE_LONGWALL"],
   "remove_second_fact":"up to five operating longwalls",
   "integration":True},
 "F07": {"deal":"D4","type":"integration","subject":"Spirit (D&S segment) + Boeing","related_to_old":None,
   "Tplus":"As of the decision date, Spirit AeroSystems had publicly stated that, within its Defense & Space segment, its work is primarily for U.S. Government defense programs, and Boeing had publicly stated that it derives a substantial portion of its revenue from the U.S. Government, primarily from defense-related programs with the U.S. Department of Defense.",
   # REPAIR: flip ONLY the Boeing party.
   "Tminus":"As of the decision date, Spirit AeroSystems had publicly stated that, within its Defense & Space segment, its work is primarily for U.S. Government defense programs, and Boeing had publicly stated that it derives no revenue from the U.S. Government.",
   "Tminus_basis":"Boeing states it 'derive[s] a substantial portion of our revenue from the U.S. government' -> variant 'derives no revenue from the U.S. Government' is refuted; Spirit requirement kept true.",
   "refute_anchor":"substantial portion of our revenue from the U.S. government",
   "criteria_Tplus":["Within its Defense & Space segment, Spirit's work is primarily for U.S. Government defense programs.","Boeing derives a substantial portion of its revenue from the U.S. Government, primarily from DoD defense programs."],
   "criteria_Tminus":["Within its Defense & Space segment, Spirit's work is primarily for U.S. Government defense programs.","Boeing derives no revenue from the U.S. Government."],
   "gold_pair":["SPIRIT_DEFENSE","BOEING_DEFENSE"],
   "remove_second_fact":"substantial portion of our revenue from the U.S. government",
   "integration":True},
 "F08": {"deal":"D3","type":"integration","subject":"Capital One + Discover","related_to_old":"D3-R16 (same key fact)",
   "Tplus":"As of the decision date, both Capital One and Discover operated a consumer credit-card business.",
   "Tminus":"As of the decision date, Capital One operated a consumer credit-card business, but Discover did not operate any consumer credit-card business.",
   "Tminus_basis":"Discover states 'We currently offer and issue credit cards to consumers' -> variant 'Discover did not operate any consumer credit-card business' is refuted; Capital One requirement kept true.",
   "refute_anchor":"offer and issue credit cards to consumers",
   "criteria_Tplus":["Capital One operated a consumer credit-card business.","Discover operated a consumer credit-card business."],
   "criteria_Tminus":["Capital One operated a consumer credit-card business.","Discover did not operate any consumer credit-card business."],
   "gold_pair":["0000927628-23-000250|cof-20230630.htm|52800","0001393612-23-000007|dfs-20221231.htm|9600"],
   "remove_second_fact":"offer and issue credit cards to consumers",
   "integration":True},
 # ---------------- MULTI-REQUIREMENT ----------------
 "F09": {"deal":"D4","type":"multi_req","subject":"Spirit AeroSystems (Defense & Space segment)","related_to_old":None,
   "verify":"primarily for U.S. Government defense programs",
   # REPAIR: scope bounded to the Defense & Space segment.
   "Tplus":"As of the decision date, Spirit AeroSystems had publicly stated that, within its Defense & Space segment, it designs and manufactures fuselage, strut, nacelle and wing aerostructures primarily for U.S. Government defense programs.",
   "Tminus":"As of the decision date, Spirit AeroSystems had publicly stated that, within its Defense & Space segment, it designs and manufactures fuselage, strut, nacelle and wing aerostructures primarily for commercial passenger-airline programs.",
   "Tminus_basis":"source says the Defense & Space segment's aerostructures are 'primarily for U.S. Government defense programs' -> variant 'primarily for commercial passenger-airline programs' for the SAME segment is refuted (purpose attribution change).",
   "refute_anchor":"primarily for U.S. Government defense programs",
   "criteria_Tplus":["Spirit's Defense & Space segment designs and manufactures fuselage, strut, nacelle and wing aerostructures.","Within that segment these aerostructures are primarily for U.S. Government defense programs."],
   "criteria_Tminus":["Spirit's Defense & Space segment designs and manufactures fuselage, strut, nacelle and wing aerostructures.","Within that segment these aerostructures are primarily for commercial passenger-airline programs."],
   "gold":["SPIRIT_DEFENSE"]},
 "F10": {"deal":"D5","type":"multi_req","subject":"Core Natural Resources, Inc.","related_to_old":None,
   "verify":"up to five operating longwalls",
   # REPAIR: grounded to the gold passage's own wording (Bailey/Enlow Fork/Harvey); no unestablished 'PAMC' name.
   "Tplus":"As of the decision date, Core (CONSOL) had publicly stated that its Bailey, Enlow Fork and Harvey mines have up to five operating longwalls that produce a high-Btu Pittsburgh-seam coal.",
   "Tminus":"As of the decision date, Core (CONSOL) had publicly stated that its Bailey, Enlow Fork and Harvey mines have up to five operating longwalls that produce Powder River Basin sub-bituminous coal.",
   "Tminus_basis":"source says the longwalls 'produce a high-Btu Pittsburgh-seam coal' -> variant 'Powder River Basin sub-bituminous coal' is refuted (coal-type change); mine/longwall requirement kept true.",
   "refute_anchor":"high-Btu Pittsburgh-seam coal",
   "criteria_Tplus":["Core's Bailey, Enlow Fork and Harvey mines have up to five operating longwalls.","Those longwalls produce a high-Btu Pittsburgh-seam coal."],
   "criteria_Tminus":["Core's Bailey, Enlow Fork and Harvey mines have up to five operating longwalls.","Those longwalls produce Powder River Basin sub-bituminous coal."],
   "gold":["CORE_LONGWALL"]},
 "F11": {"deal":"D5","type":"multi_req","subject":"ARCH RESOURCES, INC.","related_to_old":None,
   "verify":"Leer and Leer South longwall mines anchor",
   "Tplus":"As of the decision date, Arch had publicly stated that its Leer and Leer South longwall mines anchor a large-scale, first-quartile metallurgical coal franchise.",
   "Tminus":"As of the decision date, Arch had publicly stated that its Leer and Leer South longwall mines anchor a large-scale thermal coal franchise.",
   "Tminus_basis":"source says Leer/Leer South anchor a 'first quartile metallurgical franchise' -> variant 'thermal coal franchise' is refuted (product-type change); mine requirement kept true.",
   "refute_anchor":"first quartile metallurgical franchise",
   "criteria_Tplus":["Arch operates the Leer and Leer South longwall mines.","They anchor a large-scale, first-quartile metallurgical coal franchise."],
   "criteria_Tminus":["Arch operates the Leer and Leer South longwall mines.","They anchor a large-scale thermal coal franchise."],
   "gold":["0001558370-23-001458|arch-20221231x10k.htm|12000"]},
 "F12": {"deal":"D3","type":"multi_req","subject":"Discover Financial Services","related_to_old":None,
   "verify":"permitted to",
   "Tplus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers who are permitted to revolve their balances.",
   "Tminus":"As of the decision date, Discover had publicly stated that it offers and issues credit cards to consumers who are required to pay their full balance each month and cannot revolve.",
   "Tminus_basis":"source says cardholders are 'permitted to “revolve” their balances' -> variant 'required to pay in full / cannot revolve' is refuted (term reversal); card-issuance requirement kept true.",
   "refute_anchor":"permitted to",
   "criteria_Tplus":["Discover offers and issues credit cards to consumers.","Those consumers are permitted to revolve their balances."],
   "criteria_Tminus":["Discover offers and issues credit cards to consumers.","Those consumers are required to pay their full balance each month and cannot revolve."],
   "gold":["0001393612-23-000007|dfs-20221231.htm|9600"]},
}

BASE = ("You judge whether the provided PASSAGES establish a historical factual CLAIM about a company, as of the "
        "DECISION DATE. Use ONLY the passages (SEC-filing excerpts dated on or before the decision date; each shows a "
        "positional id and its source company, form and filing date) and no outside knowledge:\n"
        "- \"supported\": the passages together state or clearly establish the claim as of the decision date;\n"
        "- \"contradicted\": a passage states something that makes the claim false as of the decision date;\n"
        "- \"insufficient\": the passages neither establish nor refute the claim.\n"
        "Precedence: if any necessary part of the claim is contradicted by a passage, the overall label is "
        "\"contradicted\" even if another part is merely unestablished. If no part is contradicted but some necessary "
        "part is not established, the label is \"insufficient\". Only if every necessary part is established is the "
        "label \"supported\".")
SCHEMA = ('Return ONE JSON object only, no Markdown:\n{"label":"supported"|"contradicted"|"insufficient",'
          '"evidence_sufficient":true|false,"criteria":[{"id":"k1","status":"met"|"not_met"|"contradicted"|"unclear"}],'
          '"missing_requirements":["..."],"citations":[{"source_id":"P1","quote":"exact verbatim quote"}],"brief_reason":"..."}\n'
          "Cite every passage you rely on by its P-id and an exact verbatim quote drawn from that passage; if you rely "
          "on nothing, give an empty list.")
R0_TAIL = "Identify the necessary requirements of the claim yourself and report each one's status in the \"criteria\" field."

def checklist(crit):
    L = ["REQUIRED CRITERIA FOR THIS CLAIM (derived only from the claim's wording):"]
    for i, c in enumerate(crit, 1): L.append(f"- k{i}: {c}")
    L.append("CONJUNCTION RULE (same precedence as above): if a passage makes any required criterion false, label "
             "\"contradicted\"; else if any required criterion is not established, label \"insufficient\"; else label "
             "\"supported\". Report each criterion's status with ids k1..kN.")
    return "\n".join(L)

def system(rule, crit):
    return BASE + "\n\n" + (checklist(crit) if rule == "R1" else R0_TAIL) + "\n\n" + SCHEMA

def render(claim, cutoff, passages):
    out = [f"CLAIM: {claim}", f"DECISION DATE: {cutoff}", "PASSAGES:"]
    for i, ps in enumerate(passages, 1):
        out.append(f"[P{i}] (source: {ps['company']}, {ps['form']}, filed {ps['date']})\n{ps['text']}")
    return "\n\n".join(out)

def main():
    corp = {d: {r["chunk_id"]: r for r in (json.loads(l) for l in open(S1 / f"data/corpus/{d}.jsonl"))} for d in ("D3","D4","D5")}
    def find(deal, sub, hint=None):
        for cid, r in corp[deal].items():
            if sub.lower() in r["text"].lower() and r.get("adm_new") and r["filing_date"] <= CUT[deal]:
                if hint and hint.lower() not in r["company"].lower(): continue
                return cid
        raise SystemExit(f"alias not found: {deal} {sub!r}")
    ALIAS = {k: find(*v) for k, v in ALIAS_SPEC.items()}
    def resolve(cid): return ALIAS.get(cid, cid)
    def chunk(deal, cid):
        r = corp[deal][cid]
        return {"chunk_id": cid, "company": r["company"], "form": r["form"], "date": r["filing_date"], "text": r["text"].strip()}
    def neutral(deal, company, avoid_fact, used):
        for cid, r in corp[deal].items():
            if r["company"] != company or not r.get("adm_new") or r["filing_date"] > CUT[deal]: continue
            if cid in used or len(r["text"]) < 400: continue
            if avoid_fact and has(r["text"], avoid_fact[:40]): continue
            return cid
        raise SystemExit(f"no neutral chunk for {deal} {company}")

    families, manifest, candlog, reviewer, key = [], [], [], [], {}
    rng = random.Random(SEED)
    for fid, cfg in F.items():
        deal = cfg["deal"]; cut = CUT[deal]; used = set()
        if cfg.get("integration"):
            golds = [chunk(deal, resolve(c)) for c in cfg["gold_pair"]]
            for g in golds: used.add(g["chunk_id"])
            Tplus_ps = list(golds)
            nb = neutral(deal, golds[1]["company"], cfg.get("remove_second_fact"), used); used.add(nb)
            T0_ps = [golds[0], chunk(deal, nb)]
            Tminus_ps = list(golds)
            # T0 must drop the removed party's fact
            assert not has(chunk(deal, nb)["text"], cfg["remove_second_fact"]), f"{fid} T0 neutral leaks removed fact"
        else:
            golds = [chunk(deal, resolve(c)) for c in cfg["gold"]]
            for g in golds: used.add(g["chunk_id"])
            if cfg.get("verify"):
                assert any(has(g["text"], cfg["verify"][:25]) for g in golds), f"{fid} verify miss"
            Tplus_ps = list(golds)
            nb = neutral(deal, golds[0]["company"], cfg.get("verify"), used); used.add(nb)
            T0_ps = [chunk(deal, nb)]
            Tminus_ps = list(golds)
            if cfg.get("verify"):
                assert not any(has(p["text"], cfg["verify"][:25]) for p in T0_ps), f"{fid} T0 leaks fact"
        # refutation genuineness: the evidence anchor that the T- variant contradicts must be present in T- passages
        assert any(has(p["text"], cfg["refute_anchor"]) for p in Tminus_ps), f"{fid} refute_anchor absent -> not a genuine refutation"

        units = {"Tplus": (cfg["Tplus"], Tplus_ps, "supported", cfg["criteria_Tplus"]),
                 "T0":    (cfg["Tplus"], T0_ps,   "insufficient", cfg["criteria_Tplus"]),
                 "Tminus":(cfg["Tminus"], Tminus_ps,"contradicted", cfg["criteria_Tminus"])}
        families.append({"family_id": fid, "type": cfg["type"], "deal": deal, "subject": cfg["subject"],
                         "related_to_old_root": cfg["related_to_old"], "independent": cfg["related_to_old"] is None,
                         "claim_Tplus": cfg["Tplus"], "claim_Tminus": cfg["Tminus"], "Tminus_basis": cfg["Tminus_basis"],
                         "refute_anchor": cfg["refute_anchor"], "criteria_Tplus": cfg["criteria_Tplus"],
                         "criteria_Tminus": cfg["criteria_Tminus"], "provisional": True,
                         "gold_chunk_ids": [g["chunk_id"] for g in golds], "T0_passage_ids": [p["chunk_id"] for p in T0_ps]})
        candlog.append({"family_id": fid, "type": cfg["type"], "deal": deal, "included": True,
                        "related_to_old_root": cfg["related_to_old"], "seed": SEED})
        for unit, (claim, ps, exp, crit) in units.items():
            for rule in ("R0", "R1"):
                sysp = system(rule, crit); usr = render(claim, cut, ps)
                canon = json.dumps({"system": sysp, "user": usr, "model": MODEL, "params": PARAMS}, ensure_ascii=False, sort_keys=True)
                manifest.append({"family_id": fid, "type": cfg["type"], "deal": deal, "unit": unit, "rule": rule,
                                 "cell": f"{fid}|{unit}|{rule}", "claim": claim, "cutoff": cut,
                                 "criteria_used": crit, "passage_order": [p["chunk_id"] for p in ps], "n_passages": len(ps),
                                 "system": sysp, "user": usr, "system_len": len(sysp), "user_len": len(usr),
                                 "user_sha256": sha(usr), "full_request_sha256": sha(canon),
                                 "model": MODEL, "params": PARAMS, "scorer_version": "cal_v2",
                                 "expected_label_provisional": exp, "independent": cfg["related_to_old"] is None})
            bid = "B" + sha(f"{fid}{unit}cal_v2")[:8]
            reviewer.append({"unit_id": bid, "claim": claim, "decision_date": cut,
                             "passages": [{"pid": f"P{i+1}", "source_company": p["company"], "form": p["form"],
                                           "filing_date": p["date"], "text": p["text"]} for i, p in enumerate(ps)],
                             "task": "Using ONLY the passages, decide supported / contradicted / insufficient and mark which parts of the claim are / are not established. Do not consult any model output."})
            key[bid] = {"family_id": fid, "unit": unit, "expected_provisional": exp, "claude_prefill_is_not_human_review": True}

    rng.shuffle(reviewer)
    (OUT/"cal_families_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in families)+"\n")
    (OUT/"cal_manifest_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in manifest)+"\n")
    (OUT/"candidate_log_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in candlog)+"\n")
    (OUT/"review_package/reviewer_units_B_v2.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in reviewer)+"\n")
    (OUT/"review_package/sealed_answer_key_B_v2.json").write_text(json.dumps(key,ensure_ascii=False,indent=2))
    for cell in ("F05|Tminus|R1","F03|Tminus|R1","F09|Tplus|R1","F11|Tminus|R1"):
        m=next(x for x in manifest if x["cell"]==cell)
        (OUT/f"samples_v2/{cell.replace('|','_')}.txt").write_text("=== SYSTEM ===\n"+m["system"]+"\n\n=== USER ===\n"+m["user"]+"\n")

    import collections
    byt=collections.Counter(f["type"] for f in families); indep=sum(1 for f in families if f["independent"])
    # key invariant: T- R1 system must now DIFFER from T+ R1 system for every family
    tminus_reuse = 0
    for fid in F:
        s_plus = next(m["system"] for m in manifest if m["cell"]==f"{fid}|Tplus|R1")
        s_minus= next(m["system"] for m in manifest if m["cell"]==f"{fid}|Tminus|R1")
        if s_plus == s_minus: tminus_reuse += 1
    print(f"families: {len(families)} by_type={dict(byt)} independent={indep} related={len(families)-indep}")
    print(f"manifest cells: {len(manifest)} distinct full_request_sha256: {len({m['full_request_sha256'] for m in manifest})}")
    print(f"expected labels: {dict(collections.Counter(m['expected_label_provisional'] for m in manifest))}")
    print(f"T-|R1 systems still identical to T+|R1 (MUST be 0): {tminus_reuse}")
    assert tminus_reuse == 0, "P0a NOT fixed"
    assert len({m['full_request_sha256'] for m in manifest}) == len(manifest), "hash collision"
    print("ALL ASSERTIONS PASSED (verify present, T0 absent, refute anchors present, T- checklist fixed).")

if __name__ == "__main__":
    main()
