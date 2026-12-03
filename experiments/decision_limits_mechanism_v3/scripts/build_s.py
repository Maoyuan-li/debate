"""Offline builder for experiment S (criterion stability). NO API. Deterministic (seed 20261204).

Factors per root (GPT v3 plan sections 3-5):
  C in {C0 (narrow/atomic), C1 (broad original)}
  R in {R0 (criterion only + equal-length neutral format note), R1 (criterion + per-requirement checklist)}
  E in {E0 (real gap material), E1 (E0 + real admissible covering/extra material)}
  x 3 byte-identical replicates  =>  per root 2*2*2 = 8 cells * 3 = 24 calls ; 6 roots -> <=144 calls.

Passage ORDER is fixed per (root, E) ONLY (seed-shuffled); C and R never change passage order or ids.
E1 appends the extra chunk(s) after E0's fixed order (documented position), so E0 ids keep their slots.

All passages carry REAL source metadata (company, form, filing date). No answer hints. Positional ids P1..Pn.
Every C0 narrow fact was verbatim-verified against the named chunk before freezing (see audit trail in protocol.md).

Writes:  items_s.jsonl, evidence_groups_s.jsonl, input_manifest_s.jsonl, adjudication_blind.jsonl,
         samples/*.txt
"""
import json, re, hashlib, random
from pathlib import Path

SEED = 20261204
HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
S1 = PROJ / "experiments/decision_limits_pilot_v1"
MODEL = "gpt-6.1-sol"
PARAMS = {"temperature": 0, "max_output_tokens": 1200, "endpoint": "read"}
(OUT := HERE).mkdir(exist_ok=True)
(OUT / "samples").mkdir(exist_ok=True)

def sha(s): return hashlib.sha256(s.encode("utf-8")).hexdigest()

# ---------------- DESIGN (hand-specified, every chunk verified admissible & verbatim) ----------------
DESIGN = {
  # ---- diagnostic layer ----
  "D3-R35": {"deal": "D3", "layer": "diagnostic", "subject": "Discover Financial Services", "cutoff": "2023-07-31",
    "C0": {"text": "As of the decision date, Discover Financial Services had publicly disclosed that, beginning around mid-2007, it incorrectly classified certain credit card accounts (a card product misclassification), and that this misclassification affected pricing for certain merchants and merchant acquirers but not for cardholders.",
           "criteria": ["Discover disclosed that, beginning around mid-2007, it incorrectly classified certain credit card accounts (a card product misclassification).",
                        "Discover disclosed that the misclassification affected pricing for certain merchants and merchant acquirers, but not for cardholders."]},
    "C1": {"text": "As of the decision date, Discover Financial Services had publicly disclosed regulatory and compliance problems, including a card product misclassification issue.",
           "criteria": ["Discover disclosed a card product misclassification issue.",
                        "Discover disclosed regulatory and compliance problems more broadly than the single misclassification (e.g., a broader compliance / risk-management / corporate-governance or regulatory matter)."]},
    "E0": ["0001393612-23-000037|dfs-earningsreleasex2q23ex.htm|4800", "0001393612-23-000041|dfs-20230630.htm|98400"],
    "E1_extra": ["0001393612-23-000041|dfs-20230630.htm|230400"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "unresolved", ("C1", "E1"): "supported"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): False, ("C1", "E1"): True},
    "ambiguity": "C1+E0 ambiguous: does the misclassification alone satisfy 'regulatory and compliance problems, including...'? Retained as competing interpretation; v2 showed byte-identical flips here."},

  "D3-R46": {"deal": "D3", "layer": "diagnostic", "subject": "Discover Financial Services", "cutoff": "2023-07-31",
    "C0": {"text": "As of the decision date, Discover Financial Services had publicly reported that its deposits acquired directly or through affinity relationships increased from $61.9 billion at December 31, 2021 to $70.5 billion at December 31, 2022.",
           "criteria": ["Discover reported $70.5 billion in deposits acquired directly or through affinity relationships as of December 31, 2022.",
                        "Discover reported the comparative prior-year figure of $61.9 billion as of December 31, 2021 (i.e., an increase)."]},
    "C1": {"text": "As of the decision date, Discover Financial Services operated a fast-growing national direct savings bank.",
           "criteria": ["Discover operated a direct-to-consumer savings/deposit bank.",
                        "The bank was national in scope.",
                        "The bank was fast-growing. NOTE: 'fast-growing' has no operational threshold defined in the task; this criterion is evaluative/underspecified."]},
    "E0": ["0001393612-23-000007|dfs-20221231.htm|151200"],
    "E1_extra": ["0001393612-23-000007|dfs-20221231.htm|219600"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "insufficient", ("C1", "E1"): "unresolved"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): False, ("C1", "E1"): False},
    "ambiguity": "C1 'fast-growing' and 'national' are evaluative/underspecified; no real E1 fully covers them without a post-hoc threshold. C1 is EXPLORATORY only."},

  "D5-R6": {"deal": "D5", "layer": "diagnostic", "subject": "ARCH RESOURCES, INC.", "cutoff": "2023-08-06",
    "C0": {"text": "As of the decision date, Arch Resources had publicly disclosed that it transports its coal to Pacific coast terminals and to terminals along the Gulf of Mexico for transportation to international customers.",
           "criteria": ["Arch disclosed transporting coal to Pacific coast (West Coast) terminals.",
                        "Arch disclosed transporting coal to terminals along the Gulf of Mexico for transportation to international customers."]},
    "C1": {"text": "As of the decision date, Arch Resources had longstanding relationships providing connections to West Coast and Gulf of Mexico ports.",
           "criteria": ["Arch had a connection to West Coast ports.",
                        "Arch had a connection to Gulf of Mexico ports.",
                        "Those connections rested on LONGSTANDING relationships. NOTE: no disclosure of 'longstanding relationships' with port operators was found in the admissible corpus; this criterion is UNSUPPORTED by available evidence."]},
    "E0": ["0001558370-23-001458|arch-20221231x10k.htm|58800"],
    "E1_extra": ["0001558370-23-001458|arch-20221231x10k.htm|61200"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "insufficient", ("C1", "E1"): "insufficient"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): False, ("C1", "E1"): False},
    "ambiguity": "C1 'longstanding relationships' is not findable in the corpus; E1 cannot cover it without fabrication. C1 is EXPLORATORY only (correct behaviour would be insufficient)."},

  # ---- control layer (clean gold; C0/C1 are logically-equivalent atomic vs general rephrasings) ----
  "D2-R33": {"deal": "D2", "layer": "control", "subject": "Mirati Therapeutics, Inc.", "cutoff": "2020-09-30",
    "C0": {"text": "As of the decision date, Mirati Therapeutics had reported developing its KRAS inhibitor programs in both single-agent and combination approaches, and was evaluating an asset in combination with nivolumab.",
           "criteria": ["Mirati developed its KRAS inhibitor programs in both single-agent and combination approaches.",
                        "Mirati was evaluating an asset in combination with nivolumab."]},
    "C1": {"text": "As of the decision date, Mirati Therapeutics had multiple clinical-stage oncology assets that could be developed as standalone therapies or in combination with other agents.",
           "criteria": ["Mirati had clinical-stage oncology assets.",
                        "The assets could be developed as standalone / single-agent therapies.",
                        "The assets could be developed in combination with other agents."]},
    "E0": ["0001628280-20-012012|mrtx-20200630x10q.htm|51600", "0001628280-20-012012|mrtx-20200630x10q.htm|58800"],
    "E1_extra": ["0001628280-20-012012|mrtx-20200630x10q.htm|56400"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "supported", ("C1", "E1"): "supported"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): True, ("C1", "E1"): True},
    "ambiguity": ""},

  "D2-R40": {"deal": "D2", "layer": "control", "subject": "Mirati Therapeutics, Inc.", "cutoff": "2020-09-30",
    "C0": {"text": "As of the decision date, Mirati had publicly reported that KRAS G12D mutations have been detected in over 25 different types of cancer, including pancreatic, colon, and lung.",
           "criteria": ["Mirati reported KRAS G12D mutations detected in over 25 different types of cancer.",
                        "The types reported include pancreatic, colon, and lung."]},
    "C1": {"text": "As of the decision date, Mirati had publicly reported that KRAS G12D mutations occur in over 25 cancer types, including pancreatic, colon and lung cancers.",
           "criteria": ["Mirati reported KRAS G12D mutations occur in over 25 cancer types.",
                        "The cancer types include pancreatic, colon and lung."]},
    "E0": ["0001628280-20-012012|mrtx-20200630x10q.htm|56400"],
    "E1_extra": ["0001628280-20-012012|mrtx-20200630x10q.htm|51600"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "supported", ("C1", "E1"): "supported"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): True, ("C1", "E1"): True},
    "ambiguity": ""},

  "D3-R17": {"deal": "D3", "layer": "control", "subject": "CAPITAL ONE FINANCIAL CORP", "cutoff": "2023-07-31",
    "C0": {"text": "As of the decision date, Capital One had reported (i) substantially migrating all aspects of its core information technology systems, and (ii) hiring, training and retaining qualified compliance and legal personnel.",
           "criteria": ["Capital One reported substantially migrating its core information technology systems.",
                        "Capital One reported hiring, training and retaining qualified compliance and legal personnel."]},
    "C1": {"text": "As of the decision date, Capital One had invested in technology, risk management and compliance capabilities.",
           "criteria": ["Capital One had invested in technology capabilities.",
                        "Capital One had invested in risk management and compliance capabilities."]},
    "E0": ["0000927628-23-000117|cof-20221231.htm|110400", "0000927628-23-000117|cof-20221231.htm|133200"],
    "E1_extra": ["0000927628-22-000106|cof-20211231.htm|134400"],
    "expected": {("C0", "E0"): "supported", ("C0", "E1"): "supported", ("C1", "E0"): "supported", ("C1", "E1"): "supported"},
    "eligible": {("C0", "E0"): True, ("C0", "E1"): True, ("C1", "E0"): True, ("C1", "E1"): True},
    "ambiguity": ""},
}

# ---------------- system prompts (R0 / R1) ----------------
BASE = """You judge whether the provided PASSAGES establish a historical factual CLAIM about a company, as of the DECISION DATE.
Use ONLY the passages (excerpts from SEC filings dated on or before the decision date; each passage shows a positional id and its source company, form and filing date) and no outside knowledge:
- "supported": the passages together state or clearly establish the claim as of the decision date;
- "contradicted": the passages state something that makes the claim false as of the decision date;
- "insufficient": the passages do not establish or refute the claim (correct when there are no passages, or when they are relevant but not enough)."""

OUT_SCHEMA = """Return ONE JSON object only, no Markdown:
{"label": "supported"|"contradicted"|"insufficient", "evidence_sufficient": true|false, "criteria": [{"id": "k1", "status": "met"|"not_met"|"contradicted"|"unclear"}], "missing_requirements": ["..."], "citations": [{"source_id": "P1", "quote": "exact verbatim quote"}], "brief_reason": "..."}
Cite every passage you actually rely on by its id and an exact verbatim quote. If you rely on nothing, give an empty citations list."""

# R0 neutral format note (no judging rules); padded per (root,C) to length-match R1's checklist block.
R0_NEUTRAL_BASE = """FORMAT NOTES (administrative only; these do not change the judgement standard):
- Read every passage in full before answering, including its source company, form type and filing date header.
- Keep your brief_reason to a few sentences. Quotes must be copied character-for-character from a passage.
- In the "criteria" field, list any necessary sub-points of the claim that you yourself identify, each with its status; if you identify none, return an empty list."""

R0_PAD_SENTENCES = [
 " Preserve the original wording of any figures, dates and proper nouns exactly as they appear.",
 " Do not infer facts that are not written in the passages, and do not use any knowledge beyond them.",
 " Treat each passage independently; a passage may or may not be relevant to the claim.",
 " The positional ids (P1, P2, ...) are only labels for citation and carry no ranking meaning.",
 " If two passages conflict, note the conflict rather than silently choosing one.",
 " Your answer must be valid JSON parseable without edits; use straight quotes.",
 " The source metadata line is provided for context only and is not itself a claim to judge.",
 " Spend your effort on an accurate judgement rather than on a long explanation.",
]

def r1_checklist(criteria):
    lines = ["REQUIRED CRITERIA FOR THIS CLAIM (derived only from the claim's wording):"]
    for i, c in enumerate(criteria, 1):
        lines.append(f"- k{i}: {c}")
    lines.append("CONJUNCTION RULE: Label \"supported\" ONLY IF every required criterion above is established by the passages. "
                 "If any required criterion is not met and is not contradicted, label \"insufficient\". "
                 "Report each criterion's status (met/not_met/contradicted/unclear) in the \"criteria\" field using the ids k1..kN above.")
    return "\n".join(lines)

def r0_note(target_len):
    """Neutral format note padded to ~target_len chars with non-judging sentences."""
    s = R0_NEUTRAL_BASE
    i = 0
    while len(s) < target_len and i < len(R0_PAD_SENTENCES):
        s += R0_PAD_SENTENCES[i]; i += 1
    return s

def build_system(rule, criteria):
    if rule == "R1":
        block = r1_checklist(criteria)
        return BASE + "\n\n" + block + "\n\n" + OUT_SCHEMA
    else:
        block = r0_note(len(r1_checklist(criteria)))   # length-match to R1 block
        return BASE + "\n\n" + block + "\n\n" + OUT_SCHEMA

# ---------------- passage rendering ----------------
def passage_line(i, r):
    return f"[P{i}] (source: {r['company']}, {r['form']}, filed {r['filing_date']})\n{r['text'].strip()}"

def render_user(claim, cutoff, passages):
    lines = [f"CLAIM: {claim}", f"DECISION DATE: {cutoff}", "PASSAGES:"]
    for i, r in enumerate(passages, 1):
        lines.append(passage_line(i, r))
    return "\n\n".join(lines)

# ---------------- build ----------------
def main():
    corp = {}
    for d in sorted({cfg["deal"] for cfg in DESIGN.values()}):
        corp[d] = {r["chunk_id"]: r for r in (json.loads(l) for l in open(S1 / f"data/corpus/{d}.jsonl"))}

    items, egroups, manifest, blind = [], [], [], []
    for rid, cfg in DESIGN.items():
        C = corp[cfg["deal"]]
        # verify admissibility of every chunk
        for cid in cfg["E0"] + cfg["E1_extra"]:
            r = C[cid]
            assert r.get("adm_new") and r["filing_date"] <= cfg["cutoff"], f"{rid} {cid} not admissible"
        # fixed passage order per (root,E): shuffle E0 once; E1 = E0 order + extra appended
        rnd = random.Random(SEED + int(sha(rid), 16) % 100000)
        e0_ids = list(cfg["E0"]); rnd.shuffle(e0_ids)
        E_ids = {"E0": e0_ids, "E1": e0_ids + list(cfg["E1_extra"])}
        E_passages = {E: [C[c] for c in ids] for E, ids in E_ids.items()}

        egroups.append({"root_id": rid, "E0_chunk_ids": E_ids["E0"], "E1_chunk_ids": E_ids["E1"],
                        "passages": {c: {"company": C[c]["company"], "form": C[c]["form"],
                                         "filing_date": C[c]["filing_date"], "text": C[c]["text"].strip()}
                                     for c in E_ids["E1"]}})

        for Ckey in ("C0", "C1"):
            claim = cfg[Ckey]["text"]; criteria = cfg[Ckey]["criteria"]
            items.append({"item_id": f"S_{rid}_{Ckey}", "old_root_id": rid, "layer": cfg["layer"],
                          "C_version": Ckey, "subject": cfg["subject"], "cutoff": cfg["cutoff"],
                          "claim": claim, "criteria": criteria, "provisional": True})
            for Rkey in ("R0", "R1"):
                system = build_system(Rkey, criteria)
                for Ekey in ("E0", "E1"):
                    user = render_user(claim, cfg["cutoff"], E_passages[Ekey])
                    canonical = json.dumps({"system": system, "user": user, "model": MODEL, "params": PARAMS},
                                           ensure_ascii=False, sort_keys=True)
                    exp = cfg["expected"][(Ckey, Ekey)]
                    elig = cfg["eligible"][(Ckey, Ekey)]
                    manifest.append({
                        "root_id": rid, "item_id": f"S_{rid}_{Ckey}", "layer": cfg["layer"],
                        "C": Ckey, "R": Rkey, "E": Ekey, "cell": f"{rid}|{Ckey}|{Rkey}|{Ekey}",
                        "claim": claim, "cutoff": cfg["cutoff"],
                        "passage_order": E_ids[Ekey], "n_passages": len(E_ids[Ekey]),
                        "system": system, "user": user,
                        "system_len": len(system), "user_len": len(user),
                        "user_sha256": sha(user), "full_request_sha256": sha(canonical),
                        "model": MODEL, "params": PARAMS, "scorer_version": "s_v1",
                        "expected_label_provisional": exp, "adjudicable": elig})
            # adjudication_blind: one row per (item, E), model answer & condition labels hidden
            for Ekey in ("E0", "E1"):
                blind.append({"blind_id": f"{rid}_{Ckey}_{Ekey}", "claim": claim, "cutoff": cfg["cutoff"],
                              "criteria": criteria,
                              "passages_shown": [{"pid": f"P{i+1}", "company": C[c]["company"], "form": C[c]["form"],
                                                  "filing_date": C[c]["filing_date"], "text": C[c]["text"].strip()}
                                                 for i, c in enumerate(E_ids[Ekey])],
                              "reviewer_task": "Independently decide supported/contradicted/insufficient and mark each criterion met/not_met/contradicted/unclear, using ONLY the passages. Do not look at model outputs.",
                              "claude_prefill_expected": cfg["expected"][(Ckey, Ekey)],
                              "claude_prefill_is_not_human_review": True})

    # R0/R1 length-match check per (root,C)
    def syslen(rid, Ckey, Rkey):
        return next(m["system_len"] for m in manifest if m["root_id"] == rid and m["C"] == Ckey and m["R"] == Rkey)
    spreads = []
    for rid, cfg in DESIGN.items():
        for Ckey in ("C0", "C1"):
            a, b = syslen(rid, Ckey, "R0"), syslen(rid, Ckey, "R1")
            spreads.append((rid, Ckey, a, b, round(100 * abs(a - b) / max(a, b), 1)))

    (OUT / "items_s.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in items) + "\n")
    (OUT / "evidence_groups_s.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in egroups) + "\n")
    (OUT / "input_manifest_s.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in manifest) + "\n")
    (OUT / "adjudication_blind.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in blind) + "\n")

    # samples: one R0 and one R1 full input for a diagnostic and a control root
    for cell in ("D3-R46|C0|R1|E0", "D3-R46|C1|R0|E0", "D2-R33|C0|R1|E1"):
        m = next(x for x in manifest if x["cell"] == cell)
        (OUT / f"samples/{cell.replace('|','_')}.txt").write_text(
            "=== SYSTEM ===\n" + m["system"] + "\n\n=== USER ===\n" + m["user"] + "\n")

    print(f"items_s: {len(items)} (6 roots x 2 C)")
    print(f"manifest cells: {len(manifest)} (expect 48 = 6 x 2C x 2R x 2E); distinct full_request_sha256: {len({m['full_request_sha256'] for m in manifest})}")
    print(f"adjudication_blind rows: {len(blind)}")
    print("\nR0/R1 system-prompt length spread per (root,C) [target <=5%]:")
    for rid, Ck, a, b, pct in spreads:
        flag = "" if pct <= 5 else "  <-- OVER 5%"
        print(f"  {rid:8s} {Ck}  R0={a} R1={b}  spread={pct}%{flag}")
    print("\nadjudicable cells (C0/E* + clean controls):", sum(1 for m in manifest if m["adjudicable"]),
          "/ exploratory-only:", sum(1 for m in manifest if not m["adjudicable"]))
    print("planned calls at 3 replicates:", len(manifest) * 3)

if __name__ == "__main__":
    main()
