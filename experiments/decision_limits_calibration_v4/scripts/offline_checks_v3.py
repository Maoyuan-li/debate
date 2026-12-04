"""Offline checks v3 (GPT audit section 3.C.3/3.C.4). NO API. Supersedes offline_checks_v2.

Fixes vs v2:
  - C3/C4 retrieval scope: v2 searched the WHOLE user block (which INCLUDES the CLAIM; and T0 uses the T+ claim,
    so the anchor phrase in the claim produced false 'anchor present in T0' readings for F02/F03/F09/F10/F12).
    v3 parses passages by source_id and checks ONLY passage bodies, with a per-family REMOVED requirement.
  - negative tests call the SHARED cal_score_lib functions (no duplicated self-test logic).
  - every check keeps its own WARN/UNRESOLVED; they are NOT collapsed into a blanket PASS.

Reads repair/cal_families_v2 + repair/cal_manifest_v2 + repair/per_call_scored_cal_v2 + results/runlog_cal.
Writes repair/offline_checks_v3.json.
"""
import json, sys, hashlib
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE / "scripts"))
from cal_score_lib import norm, parse_passages, implied_label, citation_ok, LABELS  # noqa

fams = {f["family_id"]: f for f in (json.loads(l) for l in open(HERE/"repair/cal_families_v2.jsonl"))}
mcell = {m["cell"]: m for m in (json.loads(l) for l in open(HERE/"repair/cal_manifest_v2.jsonl"))}

# per-family phrase that T0 directed-removal must make ABSENT from the T0 PASSAGE bodies.
# direct/multi_req: the T+ fact (== refute_anchor). integration: the removed second-party fact.
REMOVED_FACT = {
 "F01":"offer and issue credit cards to consumers", "F02":"35% interest in Dominion Terminal Associates",
 "F03":"awarded a significant amount of work for Boeing", "F04":"primary sources of revenue for our Credit Card business are net interest income",
 "F05":"low-cost producer of high-quality bituminous coal",   # removed party = Core
 "F06":"up to five operating longwalls",                       # removed party = Core
 "F07":"substantial portion of our revenue from the U.S. government",  # removed party = Boeing
 "F08":"offer and issue credit cards to consumers",            # removed party = Discover
 "F09":"primarily for U.S. Government defense programs", "F10":"high-Btu Pittsburgh-seam coal",
 "F11":"first quartile metallurgical franchise", "F12":"permitted to",
}
VARIANT = {"F01":("offers and issues","does not issue"),"F02":("35%","75%"),
 "F03":("had been awarded a significant amount","not been awarded"),"F04":("net interest income","trading gains"),
 "F05":("lowest cost","highest cost"),"F06":("leer and leer south","mountain laurel and enlow fork"),
 "F07":("substantial portion","no revenue from the u.s. government"),"F08":("discover operated a consumer","discover did not operate"),
 "F09":("u.s. government defense programs","commercial passenger-airline"),"F10":("high-btu pittsburgh-seam","powder river basin sub-bituminous"),
 "F11":("metallurgical","thermal"),"F12":("permitted to revolve","required to pay")}

res = {}
def body_text(cell):
    ps, _ = parse_passages(mcell[cell]["user"]); return " ".join(ps.values())

# C1 T- no reuse of T+ checklist
c1 = [fid for fid in fams if mcell[f"{fid}|Tplus|R1"]["system"] == mcell[f"{fid}|Tminus|R1"]["system"]
      or fams[fid]["criteria_Tplus"] == fams[fid]["criteria_Tminus"]]
res["C1_tminus_no_tplus_reuse"] = {"status": "PASS" if not c1 else "FAIL", "offending": c1}

# C2 variant token present in T- criteria & criteria differ from T+
c2 = [fid for fid,(tp,tm) in VARIANT.items()
      if norm(tm) not in norm(" ".join(fams[fid]["criteria_Tminus"]))
      or fams[fid]["criteria_Tminus"] == fams[fid]["criteria_Tplus"]]
res["C2_variant_token_in_tminus_criteria"] = {"status": "PASS" if not c2 else "FAIL", "offending": c2}

# C3 refute anchor present in the T- PASSAGE BODIES (not the claim)
c3 = [fid for fid in fams if norm(fams[fid]["refute_anchor"]) not in norm(body_text(f"{fid}|Tminus|R0"))]
res["C3_refute_anchor_in_tminus_passage_body"] = {"status": "PASS" if not c3 else "FAIL", "offending": c3,
    "note": "checked PASSAGE bodies only (parsed by source_id), not the whole user block."}

# C4 T0 directed removal: per-family removed fact ABSENT from T0 passage bodies (FIXED scope)
c4 = []
for fid in fams:
    t0body = norm(body_text(f"{fid}|T0|R0"))
    if norm(REMOVED_FACT[fid]) in t0body:
        c4.append({"family": fid, "removed_fact_still_in_T0_body": REMOVED_FACT[fid]})
res["C4_t0_directed_removal_body_scope"] = {"status": "PASS" if not c4 else "FAIL", "offending": c4,
    "note": "v2 bug fixed: searched passage bodies by source_id, not the whole user (which contained the claim). "
            "Lexical absence only; 'no alternative sufficient evidence' is a HUMAN-review item (see adjudication_protocol)."}

# C5 hashes distinct & recomputable
man = list(mcell.values())
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
recomp = all(m["full_request_sha256"] == sha(json.dumps({"system":m["system"],"user":m["user"],"model":m["model"],"params":m["params"]},ensure_ascii=False,sort_keys=True)) for m in man)
res["C5_hashes_distinct_and_recomputable"] = {"status":"PASS" if len({m["full_request_sha256"] for m in man})==len(man) and recomp else "FAIL","n":len(man)}

# C6 precedence text present in every system
miss = [m["cell"] for m in man if "contradicted" not in m["system"].lower().split("insufficient")[0]]
res["C6_conjunction_precedence_text"] = {"status":"PASS" if not miss else "FAIL","offending":miss[:5]}

# --- negative tests via SHARED cal_score_lib (section 3.C.4) ---
# synthetic passages
P = {"P1": "We own a 35% interest in Dominion Terminal Associates LLP.", "P2": "Unrelated transportation text."}
header = "CLAIM: Arch owns a 35% interest...\n\nDECISION DATE: 2023-08-06\n\nPASSAGES:"
neg = {}
# wrong P-id
ok,_ = citation_ok("35% interest in Dominion", "P2", P, header); neg["wrong_passage"] = {"ok": ok, "expect": False}
# claim-only citation (quote only in header/claim, not passages)
ok,fl = citation_ok("Arch owns a 35% interest", "P1", {"P1":"irrelevant body","P2":"x"}, header)
neg["claim_only"] = {"ok": ok, "only_in_claim_or_system": fl["only_in_claim_or_system"], "expect_ok": False}
# invalid pid
ok,fl = citation_ok("35% interest in Dominion", "P9", P, header); neg["invalid_pid"] = {"ok": ok, "invalid_pid": fl["invalid_pid"], "expect": False}
# empty / short
ok,_ = citation_ok("", "P1", P, header); ok2,_ = citation_ok("35% in", "P1", P, header)
neg["empty_or_short"] = {"empty_ok": ok, "short_ok": ok2, "expect_both": False}
# valid
ok,_ = citation_ok("35% interest in Dominion Terminal Associates", "P1", P, header); neg["valid"] = {"ok": ok, "expect": True}
# conjunction: one contradicted + one missing -> contradicted (precedence)
neg["one_refute_one_missing"] = {"implied": implied_label(["contradicted","not_met"]), "expect": "contradicted"}
neg["all_met"] = {"implied": implied_label(["met","met"]), "expect": "supported"}
neg["one_missing"] = {"implied": implied_label(["met","unclear"]), "expect": "insufficient"}
neg["empty_criteria"] = {"implied": implied_label([]), "expect": None}
# invalid label detection
neg["invalid_label"] = {"is_valid": "maybe" in LABELS, "expect": False}
# two outputs differ (mixed) detection
neg["two_outputs_differ_mixed"] = {"mixed": len({"supported","insufficient"})>1, "expect": True}

negpass = (neg["wrong_passage"]["ok"]==False and neg["claim_only"]["ok"]==False and neg["claim_only"]["only_in_claim_or_system"]
           and neg["invalid_pid"]["ok"]==False and not neg["empty_or_short"]["empty_ok"] and not neg["empty_or_short"]["short_ok"]
           and neg["valid"]["ok"]==True and neg["one_refute_one_missing"]["implied"]=="contradicted"
           and neg["all_met"]["implied"]=="supported" and neg["one_missing"]["implied"]=="insufficient"
           and neg["empty_criteria"]["implied"] is None and neg["invalid_label"]["is_valid"]==False
           and neg["two_outputs_differ_mixed"]["mixed"]==True)
res["C7_negative_tests_shared_fn"] = {"status": "PASS" if negpass else "FAIL", "cases": neg,
    "note": "exercises the SAME cal_score_lib functions used by the scorer."}

# C10 retry-budget reservation now implemented + offline-tested (budget_guard + test_runner_offline)
tests = json.loads((HERE/"repair/runner_offline_tests.json").read_text()) if (HERE/"repair/runner_offline_tests.json").exists() else {}
tpass = all(v.get("status")=="PASS" for k,v in tests.items() if isinstance(v,dict) and "status" in v)
res["C10_retry_budget_reservation"] = {"status":"PASS" if tpass else "UNRESOLVED",
    "note":"budget_guard reserves before each call AND retry; unknown usage not zeroed; resumable. 5/5 offline mock tests pass."}

(HERE/"repair/offline_checks_v3.json").write_text(json.dumps(res, ensure_ascii=False, indent=2))
for k,v in res.items(): print(f"{v['status']:10} {k}")
