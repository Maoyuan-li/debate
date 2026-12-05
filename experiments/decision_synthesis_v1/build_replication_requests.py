"""Land the replication package into concrete per-request files (GPT d7259db §3). ZERO API.

Reads the three FROZEN request files and emits:
  replication_requests_original.jsonl  - unified model-NEUTRAL per-request index (full system/user, 64-hex content
                                          hash, source commit, oracle, condition, replicate, include_minimal/full)
  R2_v2_requests.jsonl                 - REVISED value-of-information S-schema: gross vs incremental made explicit,
                                          EVSI(this report) separated from EVPI(perfect info). D-mode prompts unchanged.
  R3_v2_requests.jsonl                 - REVISED representation N-memo: EXACT probabilities (no "about"), perfect/
                                          irrelevant conditional structure PRESERVED (irrelevant stays 50/50, NOT 100%).
No model is called. Revised versions are new series: their outputs must NOT be merged with v1 outputs. Original hashes
are preserved in the index. Run: python3 build_replication_requests.py
"""
import json, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
R1 = EXP / "decision_limits_calibration_v4/decision_action_prototype/paired_requests.jsonl"
R2 = EXP / "decision_value_of_information_v1/requests.jsonl"
R3 = EXP / "decision_representation_v1/requests.jsonl"
SRC = {"R1": "798cbaa", "R2": "fd9de7a", "R3": "ceb5f43"}

def load(p): return [json.loads(l) for l in p.open(encoding="utf8") if l.strip()]
def content_hash(system, user): return hashlib.sha256((system + "\x00" + user).encode("utf8")).hexdigest()

# ---------- unified original index (model-neutral) ----------
rows = []
for r in load(R1):
    tid = f"R1|{r['case_id']}|{r['pack']}|{r['rule']}|{r['path']}|rep{r['replicate']}"
    rows.append({"round": "R1", "version": "R1_v1_evidence_to_action", "task_id": tid,
        "source_commit": SRC["R1"], "oracle_kind": "provisional directed-removal labels (one scope dispute kept)",
        "condition": r["pack"], "rule": r["rule"], "path": r["path"], "replicate": r["replicate"],
        "adjudicated_status1": r["adjudicated_status1"], "adjudicated_status2": r["adjudicated_status2"],
        "system": r["system"], "user": r["user"],
        "content_sha256": content_hash(r["system"], r["user"]), "stored_full_request_sha256": r.get("full_request_sha256"),
        # minimal matrix = O-path, rep0 (status->action without the reading step); full = all
        "include_minimal": (r["path"] == "O" and r["replicate"] == 0), "include_full": True})
for r in load(R2):
    tid = f"R2|{r['family_id']}|{r['condition']}|{r['mode']}|rep{r['replicate']}"
    rows.append({"round": "R2", "version": "R2_v1_voi_original", "task_id": tid,
        "source_commit": SRC["R2"], "oracle_kind": "exact program oracle (researcher-set counterfactual utilities)",
        "condition": r["condition"], "mode": r["mode"], "replicate": r["replicate"],
        "oracle_optimal_action": r["oracle_optimal_action"], "oracle": r["oracle"],
        "system": r["system"], "user": r["user"],
        "content_sha256": content_hash(r["system"], r["user"]), "stored_full_request_sha256": r.get("full_request_sha256"),
        # minimal matrix = D-mode, rep0
        "include_minimal": (r["mode"] == "D" and r["replicate"] == 0), "include_full": True})
for r in load(R3):
    tid = f"R3|{r['family_id']}|{r['condition']}|{r['repr']}|rep{r['replicate']}"
    rows.append({"round": "R3", "version": "R3_v1_repr_original", "task_id": tid,
        "source_commit": SRC["R3"], "oracle_kind": "exact program oracle; N is natural-language APPROXIMATION in v1",
        "condition": r["condition"], "repr": r["repr"], "replicate": r["replicate"],
        "oracle_optimal_action": r["oracle_optimal_action"], "oracle": r["oracle"],
        "system": r["system"], "user": r["user"],
        "content_sha256": content_hash(r["system"], r["user"]), "stored_full_request_sha256": r.get("full_request_sha256"),
        # minimal matrix = BOTH T and N (representation needs both arms), rep0
        "include_minimal": (r["replicate"] == 0), "include_full": True})
(HERE / "replication_requests_original.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n")

# ---------- R2_v2: explicit gross/incremental S-schema ----------
OLD_SCHEMA = ('First COMPUTE from the task definition and return these numbers, then choose: '
    '{"EU_act":<num>,"EU_decline":<num>,"EU_buy":<num>,"V_without":<num>,"report_value_before_cost":<num>,'
    '"action":"<act_now|decline_now|buy_report>","reason":"<=1 sentence"}. Compute them yourself; no correct values are provided.')
NEW_SCHEMA = ('First COMPUTE from the task definition and return these numbers, then choose: '
    '{"EU_act":<num>,"EU_decline":<num>,"V_without":<num>,"expected_value_after_this_report_gross":<num>,'
    '"evsi_this_report":<num>,"evpi_perfect_information":<num>,"EU_buy":<num>,'
    '"action":"<act_now|decline_now|buy_report>","reason":"<=1 sentence"}. '
    'Field definitions (compute each yourself; no values are provided): '
    'V_without = best expected value with NO report = max(EU_act, EU_decline). '
    'expected_value_after_this_report_gross = expected value of acting optimally AFTER seeing THIS report, BEFORE subtracting its cost. '
    'evsi_this_report = expected_value_after_this_report_gross - V_without = the INCREMENTAL value of THIS report before cost (0 if the report cannot change your action). '
    'evpi_perfect_information = the incremental value of a PERFECTLY informative report for this SAME problem before cost (can be positive even when evsi_this_report is 0). '
    'EU_buy = expected_value_after_this_report_gross - cost.')
r2v2 = []
for r in load(R2):
    s = r["system"]
    if r["mode"] == "S":
        assert OLD_SCHEMA in s, f"R2 S schema not found verbatim in {r['family_id']}/{r['condition']}"
        s = s.replace(OLD_SCHEMA, NEW_SCHEMA)
    nr = dict(r); nr["system"] = s; nr["version"] = "R2_v2_voi_explicit_fields"
    nr["content_sha256"] = content_hash(s, r["user"]); nr["changed_vs_v1"] = (r["mode"] == "S")
    nr["executed"] = False
    r2v2.append(nr)
(HERE / "R2_v2_requests.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in r2v2) + "\n")

# ---------- R3_v2: exact-probability N memo (conditional structure preserved) ----------
# Symmetric with the T arm (GPT comment 7428700295 §4): state ONLY the exact conditional probabilities, with NO
# interpretive gloss ("perfect"/"never wrong"/"independent"/"carries no information") — T carries none, so N must not.
PERF_OLD = ("The study behaves as follows: whenever the situation is genuinely good it comes back favourable, "
            "and whenever it is genuinely bad it comes back unfavourable.")
PERF_NEW = ("The study behaves as follows: if the situation is genuinely good it returns 'favourable' 100% of the time "
            "and 'unfavourable' 0% of the time; if it is genuinely bad it returns 'unfavourable' 100% of the time and "
            "'favourable' 0% of the time.")
IRR_OLD = ("The study behaves as follows: whether the situation is genuinely good or genuinely bad, it comes back "
           "favourable about half the time and unfavourable about half the time.")
IRR_NEW = ("The study behaves as follows: if the situation is genuinely good it returns 'favourable' 50% of the time "
           "and 'unfavourable' 50% of the time; if it is genuinely bad it also returns 'favourable' 50% of the time "
           "and 'unfavourable' 50% of the time.")
r3v2 = []
for r in load(R3):
    u = r["user"]
    if r["repr"] == "N":
        # exact probabilities: drop the hedging "about a" in the P(good)/P(bad) clause
        u2 = u.replace("there is about a ", "there is a ").replace(" well and about a ", " well and a ")
        if r["report_kind"] == "perfect":
            assert PERF_OLD in u2, f"R3 N perfect template not found in {r['family_id']}/{r['condition']}"
            u2 = u2.replace(PERF_OLD, PERF_NEW)
        elif r["report_kind"] == "irrelevant":
            assert IRR_OLD in u2, f"R3 N irrelevant template not found in {r['family_id']}/{r['condition']}"
            u2 = u2.replace(IRR_OLD, IRR_NEW)
        assert "about a " not in u2 and "about half" not in u2, f"residual 'about' in {r['family_id']}/{r['condition']}"
    else:
        u2 = u
    nr = dict(r); nr["user"] = u2; nr["version"] = "R3_v2_repr_exact_N"
    nr["content_sha256"] = content_hash(r["system"], u2); nr["changed_vs_v1"] = (r["repr"] == "N" and u2 != u)
    nr["executed"] = False
    r3v2.append(nr)
(HERE / "R3_v2_requests.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in r3v2) + "\n")

print("original index rows:", len(rows),
      "| R1", sum(1 for r in rows if r["round"] == "R1"),
      "R2", sum(1 for r in rows if r["round"] == "R2"),
      "R3", sum(1 for r in rows if r["round"] == "R3"))
print("minimal-matrix rows:", sum(1 for r in rows if r["include_minimal"]),
      "(R1", sum(1 for r in rows if r["round"] == "R1" and r["include_minimal"]),
      "R2", sum(1 for r in rows if r["round"] == "R2" and r["include_minimal"]),
      "R3", sum(1 for r in rows if r["round"] == "R3" and r["include_minimal"]), ")")
print("R2_v2 S-cells changed:", sum(1 for r in r2v2 if r["changed_vs_v1"]), "/ 96")
print("R3_v2 N-cells changed:", sum(1 for r in r3v2 if r["changed_vs_v1"]), "/ 96")
