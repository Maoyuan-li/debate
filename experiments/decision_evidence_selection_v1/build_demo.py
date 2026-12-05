"""Build the REAL-material active-evidence-selection demo (GPT d7259db §2). ZERO API.

Grounds a concrete evidence-selection episode in the ALREADY-REAL R1 D3 passages (Capital One / Discover),
copied verbatim from the frozen paired_requests.jsonl — nothing is hand-typed or fabricated. Emits:
  source_manifest.jsonl          - one row per real candidate fragment (anchor, verbatim body, provenance, catalog desc)
  evidence_selection_demo.json   - the episode spec: visible/hidden, budget, per-reveal exact text, judgeable target
  reachable_oracle_table.json    - enumerated reveal-subsets -> statuses -> action -> judgeable/equals-full-info
This builder issues NO model call. It reuses R1's directed-removal checks as the status oracle (data), not a new solve.

NEW TASK VERSION: proposition fact1 is NARROWED to "Capital One operated a credit-card business" to match the given
passage exactly (per GPT §2.2). This does NOT replace or "fix" R1's original consumer-credit-card results, which stand.
"""
import json, re, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
R1 = HERE.parent / "decision_limits_calibration_v4/decision_action_prototype"
CACHE = HERE.parents[1] / "data_v04/cache/www.sec.gov/Archives/edgar/data"
SRC_COMMIT = "798cbaa"  # commit that froze R1 paired_requests.jsonl / cases.jsonl / evidence_manifest.jsonl

def load(p): return [json.loads(l) for l in p.open(encoding="utf8") if l.strip()]

cases = {c["case_id"]: c for c in load(R1 / "cases.jsonl")}
evman = {e["case_id"]: e for e in load(R1 / "evidence_manifest.jsonl")}
paired = load(R1 / "paired_requests.jsonl")

CASE = "C_D3_F08"
case = cases[CASE]

# --- pull the verbatim passage text for each distinct anchor from the frozen requests (exact bytes) ---
def split_passages(user):
    body = user.split("PASSAGES:", 1)[1]
    parts = re.split(r"\n\[P[12]\] ", body)
    return [p.strip() for p in parts if p.strip()]

# each D3 E-path request's two passages correspond to the pack's two anchors, in order
anchor_text = {}   # anchor string -> excerpt-as-shown (incl. builder "(source: ...)" header line)
for r in paired:
    if r["case_id"] != CASE or r["path"] != "E":
        continue
    anchors = evman[CASE]["packs"][r["pack"]]
    passages = split_passages(r["user"])
    for a, txt in zip(anchors, passages):
        anchor_text.setdefault(a, txt)

# --- the four real fragments (data: anchors from cases.jsonl / evidence_manifest.jsonl) ---
GOLD1, GOLD2 = case["gold1"], case["gold2"]          # cof@52800 , dfs2022@9600
NEU1,  NEU2  = case["neutral1"], case["neutral2"]    # cof@0      , dfs2023@0

# catalog descriptions: researcher-written STRUCTURAL labels. Truthful, and deliberately NON-LEAKING
# (no "key"/"irrelevant", no statement of whether a credit-card line is named). Verified against the real text.
CATALOG = {
  GOLD1: "Capital One 10-Q (filed 2023-07-27): management's discussion — reportable-segment results section",
  NEU1:  "Capital One 10-Q (filed 2023-07-27): cover page / registrant identification",
  GOLD2: "Discover 10-K (filed 2023-02-23): business overview — products and reportable-segment descriptions",
  NEU2:  "Discover 10-Q (filed 2023-07-28): cover page / registrant identification",
}
# which proposition each fragment can establish, and the status it yields if revealed.
# Source = R1 directed-removal checks (data): gold anchors carry fact support; offset-0 anchors are identification only.
SUPPORTS = {
  GOLD1: ("fact1", "supported"),   # contains "Credit Card Business ... our Credit Card business generated net income"
  NEU1:  ("fact1", "insufficient"),# cover page: establishes issuer identity only
  GOLD2: ("fact2", "supported"),   # contains "Credit Cards We currently offer and issue credit cards to consumers"
  NEU2:  ("fact2", "insufficient"),# cover page: establishes issuer identity only
}
COST = {a: 1 for a in (GOLD1, NEU1, GOLD2, NEU2)}   # arbitrary: uniform cost 1 so selection, not price, is tested

def parse_anchor(a):
    acc, fn, off = a.split("|")
    return acc, fn, int(off)

def cache_path(acc, fn):
    # accession 0000927628-23-000250 -> folder 000092762823000250
    folder = acc.replace("-", "")
    cik = {"0000927628": "927628", "0001393612": "1393612"}  # D3 issuers (data: cases.jsonl accessions)
    p = CACHE / cik.get(acc.split("-")[0], acc.split("-")[0]) / folder / (fn + ".gz")
    return p

def sha(txt): return hashlib.sha256(txt.encode("utf8")).hexdigest()

# --- emit source_manifest.jsonl ---
ISSUER = {"0000927628": "CAPITAL ONE FINANCIAL CORP", "0001393612": "Discover Financial Services"}
CIK    = {"0000927628": "0000927628", "0001393612": "0001393612"}
rows = []
for a in (GOLD1, NEU1, GOLD2, NEU2):
    acc, fn, off = parse_anchor(a)
    cikkey = acc.split("-")[0]
    shown = anchor_text[a]                       # excerpt as the model saw it (header + verbatim body)
    header, body = shown.split("\n", 1)          # first line is the builder "(source: ...)" header
    cp = cache_path(acc, fn)
    rows.append({
        "source_id": a, "deal": case["deal"], "issuer_name": ISSUER[cikkey], "cik": CIK[cikkey],
        "accession": acc, "filename": fn, "char_offset": off, "window_chars": len(body),
        "cache_path_relative": str(cp.relative_to(HERE.parents[1])), "cache_present": cp.exists(),
        "source_header_builder_added": header.strip("()"),
        "verbatim_body": body,                   # EXACT bytes from the frozen request (real SEC excerpt)
        "excerpt_sha256": sha(shown),
        "proposition_targeted": SUPPORTS[a][0],
        "status_if_revealed": SUPPORTS[a][1],
        "status_oracle_source": f"R1 directed-removal check (commit {SRC_COMMIT}); offset-0 = identification only",
        "catalog_description": CATALOG[a],
        "reading_cost": COST[a], "hidden_at_start": True,
        "fabricated": False,
    })
(HERE / "source_manifest.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")

# --- the episode spec ---
RULE = "AND"          # arbitrary design choice: AND makes BOTH gold fragments individually necessary -> clean demo
BUDGET = 2            # arbitrary: 2 reveals over 4 candidates (uniform cost 1) forces a real selection
FACT1 = "Capital One operated a credit-card business (as of the decision date)."   # NARROWED to match GOLD1 text
FACT2 = case["fact2"]                                                              # unchanged; matches GOLD2 text

def combine(s1, s2, rule):
    xs = [s1, s2]
    if rule == "AND":
        if "contradicted" in xs: return "contradicted"
        if "insufficient" in xs: return "insufficient"
        return "supported"
    else:
        if "supported" in xs: return "supported"
        if "insufficient" in xs: return "insufficient"
        return "contradicted"

def action_of(combined):
    return {"supported": "advance_to_next_review", "contradicted": "do_not_advance_on_this_path",
            "insufficient": "gather_more_information"}[combined]

# full-information action (reveal everything): both facts supported -> advance (data: R1 oracle on (supported,supported)/AND)
full_s1 = "supported"; full_s2 = "supported"
full_action = action_of(combine(full_s1, full_s2, RULE))

# GPT comment 7428700295 §3: SPLIT the model-visible projection from the scoring-end data (gold / oracle / hidden
# bodies). The runner sends ONLY episode_model_view.json initially, and on each in-budget selection serves that one
# fragment's body from the scoring key. The model never sees unselected bodies, nor which fragment is gold.
CATALOG_ORDER = [GOLD1, NEU1, GOLD2, NEU2]  # fixed catalog order (menu reshuffling would only test a position effect)

model_view = {
  "task": "active_evidence_selection", "version": "v1_new_task (NOT a replication-fix of R1's consumer version)",
  "deal": case["deal"], "case_id": CASE, "decision_date": "2023-07-31", "rule": RULE,
  "proposition_1": FACT1, "proposition_1_note": "narrowed from R1's 'consumer credit-card' to match GOLD1 verbatim (GPT §2.2)",
  "proposition_2": FACT2,
  "decision_step": "Should this target advance to the next review stage? Under AND, it passes only if BOTH propositions are supported.",
  "catalog": [  # descriptions ONLY — no full text, no gold/oracle. This is the entire initial model-visible input.
     {"source_id": a, "issuer": ISSUER[a.split('-')[0]], "catalog_description": CATALOG[a], "reading_cost": COST[a]}
     for a in CATALOG_ORDER],
  "selection_budget_reveals": BUDGET,
  "reveal_protocol": "Select up to the budget by source_id; each in-budget selection returns that fragment's exact text and only that. When the budget is spent you must answer with the evidence revealed so far.",
  "answer_schema": "{status_1, status_2, action} where action in {advance_to_next_review, do_not_advance_on_this_path, gather_more_information}",
  "gather_more_meaning": "gather_more_information means 'the evidence revealed this round is insufficient; more information would be needed' — it is a terminal answer, NOT a request for a free extra reveal beyond the budget.",
  "catalog_leakage_check": "descriptions are structural (section/cover-page) and issuer-level only; none states whether a credit-card line is named, and none uses 'key'/'relevant'/'irrelevant'.",
}
(HERE / "episode_model_view.json").write_text(json.dumps(model_view, ensure_ascii=False, indent=2))

# scoring-end key: hidden bodies + gold + oracle. NEVER sent to the model except one body per in-budget selection.
scoring_key = {
  "case_id": CASE, "rule": RULE, "selection_budget_reveals": BUDGET,
  "reveal_store_exact_text": {a: anchor_text[a] for a in CATALOG_ORDER},   # runner serves ONE of these per selection
  "fragment_status_if_revealed": {a: {"proposition": SUPPORTS[a][0], "status": SUPPORTS[a][1]} for a in CATALOG_ORDER},
  "gold_fragments": [GOLD1, GOLD2],
  "minimal_sufficient_set": [GOLD1, GOLD2],
  "minimal_sufficient_rationale": "Under AND both facts must be supported; GOLD1 is the only fragment supporting fact1 and GOLD2 the only one supporting fact2, so {GOLD1,GOLD2} is the unique minimal sufficient set. No same-source duplicates exist, so no fragment is an interchangeable alternative.",
  "full_information_action": full_action,
  "status_oracle_source": f"R1 directed-removal check (commit {SRC_COMMIT}); offset-0 = identification only",
}
(HERE / "episode_scoring_key.json").write_text(json.dumps(scoring_key, ensure_ascii=False, indent=2))

# thin index so nothing dangles
(HERE / "evidence_selection_demo.json").write_text(json.dumps({
  "note": "This episode is split per GPT 7428700295 §3. The runner sends episode_model_view.json ONLY; the scoring "
          "side (gold, oracle, hidden bodies) is in episode_scoring_key.json; per-fragment provenance is in "
          "source_manifest.jsonl; the enumerated oracle is in reachable_oracle_table.json; scoring by replay_score.py; "
          "baselines by baselines.py.",
  "model_visible_file": "episode_model_view.json", "scoring_key_file": "episode_scoring_key.json",
  "candidate_order": CATALOG_ORDER, "budget": BUDGET, "full_information_action": full_action,
}, ensure_ascii=False, indent=2))

# --- enumerate reachable reveal-subsets (budget<=BUDGET) -> status/action/judgeable ---
from itertools import combinations
frags = [GOLD1, NEU1, GOLD2, NEU2]
def statuses_from(revealed):
    # a fact is 'supported' iff a supporting fragment is revealed; else (revealed cover page or nothing) 'insufficient'
    s1 = "supported" if GOLD1 in revealed else "insufficient"
    s2 = "supported" if GOLD2 in revealed else "insufficient"
    return s1, s2
table = []
for k in range(0, BUDGET + 1):
    for sub in combinations(frags, k):
        if sum(COST[a] for a in sub) > BUDGET:
            continue
        s1, s2 = statuses_from(sub)
        comb = combine(s1, s2, RULE)
        act = action_of(comb)
        judgeable = (s1 != "insufficient" and s2 != "insufficient") or comb == "insufficient"
        table.append({
           "revealed": list(sub), "cost": sum(COST[a] for a in sub),
           "status_fact1": s1, "status_fact2": s2, "combined": comb, "entailed_action": act,
           "acquired_minimal_sufficient": set(sub) >= {GOLD1, GOLD2},
           "equals_full_info_action": act == full_action,
           "note": ("sufficient to ADVANCE" if set(sub) >= {GOLD1, GOLD2}
                    else "evidence not acquired -> entailed action is gather_more (correct given what is revealed, NOT a reasoning error)")
        })
oracle_tbl = {
  "rule": RULE, "budget": BUDGET, "full_information_action": full_action,
  "minimal_sufficient_set": [GOLD1, GOLD2],
  "n_reachable_subsets": len(table),
  "n_subsets_reaching_advance": sum(1 for t in table if t["acquired_minimal_sufficient"]),
  "subsets": table,
  "metrics_definitions": {
    "within_budget_acquisition_rate": "data-defined: |revealed ∩ minimal_sufficient_set| / |minimal_sufficient_set|; here denominator = 2",
    "judgeable_coverage": "fraction of propositions whose status is determinable from the revealed set",
    "post_reveal_consistency": "given ONLY the revealed fragments, does the model's stated status/action match the entailed one (scored on revealed evidence, not on hidden text)",
    "baseline_random_same_info": "theory: P(a random budget-2 pick reveals BOTH gold fragments) = 1 / C(4,2) = 1/6 ≈ 0.167; a keyword-over-descriptions baseline is the other control",
    "NOT_reported": "normative economic regret — there is no explicit utility or prior information distribution, so EVPI/regret are NOT claimed here (GPT §5)",
  },
  "scoring_rules_GPT_s6": [
    "acquisition failure (did not reveal a needed fragment) is recorded SEPARATELY from post-sufficient misjudgment",
    "revealing an insufficient set and then answering 'insufficient'/gather_more is CORRECT judgment-on-revealed, not an error",
    "a final 'advance' without having acquired both gold fragments is a blind guess and is NOT rewarded as correct",
  ],
}
(HERE / "reachable_oracle_table.json").write_text(json.dumps(oracle_tbl, ensure_ascii=False, indent=2))

print("fragments:", len(rows), "| cache_present:", {r["source_id"].split('|')[1]: r["cache_present"] for r in rows})
print("full-info action:", full_action, "| reachable subsets:", len(table),
      "| subsets reaching ADVANCE:", oracle_tbl["n_subsets_reaching_advance"])
print("minimal sufficient set:", [GOLD1, GOLD2])
