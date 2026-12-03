"""Re-score / re-audit experiment S per GPT v4 plan section 1 (NO API, no re-run of the 144 calls).

Keeps every original S field; ADDS corrected fields: condition-impurity flags, provisional/unresolved
reasons, and 'not a capability failure' markers. Does NOT rewrite old gold or delete rows.

Writes:
  ../results/rescored_s.jsonl        - per (cell, replicate), original + corrected annotation
  ../results/audit_checks.json       - section 5.2 offline checks, honestly marking which S conditions FAIL
  ../review_package/reviewer_units.jsonl - BLIND reviewer file (no model output, no prefilled answer,
                                           no condition identity, no hint notes), random blind ids
  ../review_package/sealed_answer_key.json - the sealed key (prefill + condition map), stored separately
"""
import json, hashlib, random
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
V3 = PROJ / "experiments/decision_limits_mechanism_v3"
OUTR = HERE / "results"; OUTR.mkdir(parents=True, exist_ok=True)
OUTRP = HERE / "review_package"; OUTRP.mkdir(parents=True, exist_ok=True)

man = {m["cell"]: m for m in (json.loads(l) for l in (V3/"input_manifest_s.jsonl").open(encoding="utf8"))}
run = [json.loads(l) for l in (V3/"results/runlog_s.jsonl").open(encoding="utf8")]
blind = [json.loads(l) for l in (V3/"adjudication_blind.jsonl").open(encoding="utf8")]

# ---- condition-impurity flags (GPT v4 section 1.1) ----
def impurities(cell):
    root, C, R, E = cell.split("|")
    flags = []
    if R == "R0":
        flags.append("R0_note_contains_substantive_judging_instructions_not_neutral_filler")
    if R == "R1" and cell.startswith("D5-R6|C1"):
        flags.append("R1_checklist_k3_states_evidence_not_found_ANSWER_HINT (affects D5-R6 C1 R1 E0+E1 = 6 calls)")
    if R == "R1" and cell.startswith("D3-R46|C1"):
        flags.append("R1_checklist_notes_fast-growing_undefined_INTERPRETIVE_GUIDANCE")
    if R == "R1" and cell.startswith("D3-R35|C1"):
        flags.append("R1_checklist_adds_broader-than-single-issue_requirement_POSSIBLE_SEMANTIC_CHANGE_vs_including")
    if root == "D3-R35" and E == "E0":
        flags.append("S_E0_differs_from_v2_gold_set (cross-round change is claim+material, not claim-only)")
    if root in ("D2-R33", "D3-R17"):
        flags.append("control_C0_C1_not_proven_logically_equivalent (do not call 'rephrasing only')")
    if root == "D3-R17":
        flags.append("gold_is_risk-factor_framing (hiring-difficulty != implemented-hiring fact); deviations NOT capability failure")
    return flags

scored = []
for r in run:
    cell = r["cell"]
    scored.append({**{k: r[k] for k in ("cell","root_id","C","R","E","replicate","label",
                                         "expected_label_provisional","adjudicable")},
                   "label_is_provisional": True,
                   "condition_impurity_flags": impurities(cell),
                   "capability_failure_claim_blocked": (r["root_id"] == "D3-R17"),
                   "note": "label provisional pending human review; impurity flags limit causal interpretation"})
(OUTR/"rescored_s.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in scored)+"\n")

# ---- section 5.2 offline checks: honest self-audit of S ----
cells = list(man)
checks = {
 "no_answer_or_evidence_status_hint_in_prompt": {
    "pass": False,
    "failures": ["D5-R6|C1|R1|* : checklist k3 states 'no disclosure found ... UNSUPPORTED'",
                 "D3-R46|C1|R1|* : checklist notes 'fast-growing has no threshold ... evaluative/underspecified'"],
    "note": "these cells cannot test autonomous gap detection; marked exploratory, excluded from clean R1 effect"},
 "R0_is_truly_neutral_filler": {
    "pass": False,
    "note": "R0 note included 'read every passage', 'do not infer facts not written', 'treat each passage independently' "
            "-> substantive process/judging instructions, not neutral. v4 B-stage R0 is fixed to share identical task rules."},
 "checklist_semantics_match_claim": {
    "pass": False,
    "failures": ["D3-R35|C1|R1|* : added 'broader than the single misclassification'; original 'including' does not "
                 "uniquely require a second independent problem -> possible semantic change"],
    "note": "re-examine R35 C1 wording in v4"},
 "three_labels_present_in_expected": {"pass": False,
    "note": "S expected labels are only supported/insufficient/unresolved; NO 'contradicted' unit exists. "
            "v4 B-stage adds T- (contradicted) units so all three labels are testable."},
 "blind_package_has_no_prefilled_answer_or_condition_key": {"pass": False,
    "note": "v3 adjudication_blind.jsonl embedded claude_prefill_expected, C/E in blind_id, and evidence-insufficiency "
            "hints inside criteria -> NOT a valid blind UI. Fixed here: reviewer_units.jsonl + sealed_answer_key.json."},
 "control_C0_C1_logical_equivalence_proven": {"pass": False,
    "note": "D2-R33 / D3-R17 C0 vs C1 equivalence was asserted, not proven; claim retracted."},
 "full_request_hash_recomputes": {"pass": True, "note": "48 distinct full_request_sha256; recomputable from manifest system+user+model+params."},
 "usage_includes_all_retries": {"pass": True, "note": "usage_all.jsonl: dls_ 158 attempts = 144 final + 14 retries; empty-usage rows kept."},
 "citation_id_mapping_correct": {"pass": True, "note": "P-id->chunk mapping from passage_order; 259/260 verbatim (fidelity only, not applicability)."},
}
retractions = [
  "RETRACT: '0/48 over-acceptance => model will not fabricate support'. 38/48 cells expected supported; "
  "the insufficient/unresolved-expected cells are exactly the prompt-impure exploratory C1 cells; no clean "
  "opportunity to fabricate was presented. unresolved is NOT counted as insufficient.",
  "RETRACT: 'H2 cleanly refuted / checklist ineffective'. KEEP only: 'this round did not observe R1 reducing "
  "label flips' (R0/R1 each 4/72 differing replicate-pairs; descriptive diff 0). Prompt impurity + small n remain.",
  "RETRACT (soften): 'R17 instability is a reasonable reflection of ambiguity, not randomness' is an unidentified "
  "causal claim; retain competing explanations (evidence ambiguity, information repetition, judgment threshold, "
  "service params, routing).",
  "CLARIFY: 34/38 modal-correct counts 4 deviating CONDITIONS (all D3-R17), not 4 calls. All labels provisional.",
  "CLARIFY: cross-round 'narrowing fixed over-abstention' is confounded: S R35 E0 changed material vs v2, so claim "
  "AND material both changed; report as a NEW-condition observation, not a clean claim-only effect.",
  "CLARIFY: citation 259/260 and self-report/label 144/144 are fidelity/consistency only, NOT correctness or "
  "subject/event/period applicability or full-requirement coverage.",
]
(OUTR/"audit_checks.json").write_text(json.dumps({"section_5_2_checks": checks, "retractions": retractions,
    "positive_result_kept": "three diagnostic roots' C0: 36 supported outputs (stable); retained as a positive observation, provisional."},
    ensure_ascii=False, indent=2))

# ---- split v3 blind into a TRUE blind reviewer file + sealed key ----
rng = random.Random(20261204)
order = blind[:]; rng.shuffle(order)
reviewer, key = [], {}
for i, b in enumerate(order, 1):
    bid = "U" + hashlib.sha256((b["blind_id"]+"salt").encode()).hexdigest()[:8]
    reviewer.append({"unit_id": bid, "claim": b["claim"], "decision_date": b["cutoff"],
                     "passages": [{"pid": p["pid"], "source_company": p["company"], "form": p["form"],
                                   "filing_date": p["filing_date"], "text": p["text"]} for p in b["passages_shown"]],
                     "task": "Using ONLY the passages, decide supported / contradicted / insufficient and (optionally) note which parts of the claim are / are not established. Do not consult any model output."})
    key[bid] = {"orig_blind_id": b["blind_id"], "claude_prefill_expected": b["claude_prefill_expected"],
                "claude_prefill_is_not_human_review": True}
(OUTRP/"reviewer_units.jsonl").write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in reviewer)+"\n")
(OUTRP/"sealed_answer_key.json").write_text(json.dumps(key, ensure_ascii=False, indent=2))

npass = sum(1 for c in checks.values() if c["pass"])
print(f"rescored_s rows: {len(scored)}")
print(f"audit_checks: {npass}/{len(checks)} pass; {len(checks)-npass} FAIL (honestly reported)")
for k, c in checks.items():
    if not c["pass"]:
        print(f"   FAIL: {k}")
print(f"blind reviewer units: {len(reviewer)} (sealed key separate)")
print(f"retractions recorded: {len(retractions)}")
