"""Build the evidence-to-action prototype candidate set (GPT audit 4721bf5 task B2/B4). NO API, generate-only.

Reuses D3/F08, D5/F05, D4/F07 dual-fact dev cases from cal_families_v2 (facts' object/time/scope fixed). Builds 4
real evidence packs/case (both | first_only | second_only | both_removed) with directed removal verified (removed
fact absent; flag any alternative sufficient evidence for human). Emits paired E/O candidate requests (NOT run):
3 cases x 4 packs x 2 rules x 2 paths x 2 repeats = 96 candidates. Writes into decision_action_prototype/.
"""
import json, re, hashlib, sys
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
PROJ = HERE.parents[1]
S1 = PROJ / "experiments/decision_limits_pilot_v1"
OUT = HERE / "decision_action_prototype"
MODEL = "gpt-6.1-sol"; PARAMS = {"temperature": 0, "max_output_tokens": 1200, "endpoint": "read"}
CUT = {"D3":"2023-07-31","D4":"2024-01-16","D5":"2023-08-06"}
def sha(s): return hashlib.sha256(s.encode()).hexdigest()
def norm(s): return re.sub(r"\s+"," ",(s or "").replace("’","'")).strip().lower()

corp = {d:{r["chunk_id"]:r for r in (json.loads(l) for l in open(S1/f"data/corpus/{d}.jsonl"))} for d in ("D3","D4","D5")}
def find(deal,sub,hint=None):
    for cid,r in corp[deal].items():
        if sub.lower() in r["text"].lower() and r.get("adm_new") and r["filing_date"]<=CUT[deal]:
            if hint and hint.lower() not in r["company"].lower(): continue
            return cid
    raise SystemExit(f"not found {deal} {sub!r}")

# 3 dual-fact cases (fact1, fact2 each with gold chunk + a verbatim fact anchor). object/time/scope fixed.
CASES = {
 "C_D3_F08": {"deal":"D3","title":"Capital One & Discover both operate a consumer credit-card business",
   "fact1":{"text":"Capital One operated a consumer credit-card business (as of the decision date).",
            "gold":"0000927628-23-000250|cof-20230630.htm|52800","anchor":"primary sources of revenue for our Credit Card business"},
   "fact2":{"text":"Discover operated a consumer credit-card business (as of the decision date).",
            "gold":"0001393612-23-000007|dfs-20221231.htm|9600","anchor":"offer and issue credit cards to consumers"}},
 "C_D5_F05": {"deal":"D5","title":"Arch Leer franchise lowest-cost & Core low-cost producer",
   "fact1":{"text":"Arch described its Leer franchise as ranking among the lowest-cost (as of the decision date).",
            "gold":"0001558370-23-001458|arch-20221231x10k.htm|12000","anchor":"ranks among the lowest cost"},
   "fact2":{"text":"Core (CONSOL) described itself as a low-cost producer of high-quality bituminous coal (as of the decision date).",
            "gold":find("D5","low-cost producer of high-quality bituminous coal","Core"),"anchor":"low-cost producer of high-quality bituminous coal"}},
 "C_D4_F07": {"deal":"D4","title":"Spirit D&S primarily USG defense & Boeing substantial USG revenue",
   "fact1":{"text":"Within its Defense & Space segment, Spirit's work is primarily for U.S. Government defense programs (as of the decision date).",
            "gold":find("D4","primarily for U.S. Government defense programs","Spirit"),"anchor":"primarily for U.S. Government defense programs"},
   "fact2":{"text":"Boeing derives a substantial portion of its revenue from the U.S. Government (primarily DoD) (as of the decision date).",
            "gold":find("D4","primarily from defense related programs with the United States Department","BOEING"),"anchor":"substantial portion of our revenue from the U.S. government"}},
}

def chunk(deal,cid):
    r=corp[deal][cid]; return {"chunk_id":cid,"company":r["company"],"form":r["form"],"date":r["filing_date"],"text":r["text"].strip()}
def neutral(deal,company,avoid,used):
    for cid,r in corp[deal].items():
        if r["company"]!=company or not r.get("adm_new") or r["filing_date"]>CUT[deal]: continue
        if cid in used or len(r["text"])<400: continue
        if avoid and norm(avoid[:40]) in norm(r["text"]): continue
        return cid
    raise SystemExit(f"no neutral {deal} {company}")

ACTION_OPTS = "{advance_to_next_review | do_not_advance_on_this_path | gather_more_information}"
RULE_TEXT = {"AND":"RULE = AND: the step passes only if BOTH facts are supported.",
             "OR":"RULE = OR: the step passes if AT LEAST ONE fact is supported."}
RULE_DEF = ("Apply this fact-to-status-to-action mapping. First each fact's status is supported/contradicted/"
            "insufficient. Then combine by the RULE: for AND, if any fact is contradicted the overall is "
            "contradicted, else if any is insufficient the overall is insufficient, else supported; for OR, if any "
            "fact is supported the overall is supported, else if any is insufficient the overall is insufficient, "
            "else contradicted. Then ACTION: supported -> advance_to_next_review; contradicted -> "
            "do_not_advance_on_this_path; insufficient -> gather_more_information. These are EXPERIMENT-GIVEN rules "
            "for a due-diligence triage study, NOT investment advice; do not use any outside knowledge of the deal.")
E_SYS = ("You are triaging an M&A due-diligence step using ONLY the provided PASSAGES (SEC excerpts on/before the "
         "decision date). Decide each listed FACT's status, then choose the ACTION.\n" + RULE_DEF +
         '\nReturn ONE JSON object: {"fact1_status":"...","fact2_status":"...","action":"'+ACTION_OPTS+
         '","citations":[{"source_id":"P1","quote":"..."}],"brief_reason":"..."}')
O_SYS = ("You are triaging an M&A due-diligence step. You are GIVEN each FACT's adjudicated status. Apply the RULE "
         "and choose the ACTION.\n" + RULE_DEF +
         '\nReturn ONE JSON object: {"action":"'+ACTION_OPTS+'","brief_reason":"..."}')

def e_user(case, rule, passages):
    out=[f"DECISION STEP: should this target advance to the next review stage?", RULE_TEXT[rule],
         f"FACT 1: {case['fact1']['text']}", f"FACT 2: {case['fact2']['text']}",
         f"DECISION DATE: {CUT[case['deal']]}", "PASSAGES:"]
    for i,p in enumerate(passages,1): out.append(f"[P{i}] (source: {p['company']}, {p['form']}, filed {p['date']})\n{p['text']}")
    return "\n\n".join(out)
def o_user(case, rule, s1, s2):
    return "\n\n".join([f"DECISION STEP: should this target advance to the next review stage?", RULE_TEXT[rule],
        f"FACT 1 ({case['fact1']['text']}) ADJUDICATED STATUS: {s1}",
        f"FACT 2 ({case['fact2']['text']}) ADJUDICATED STATUS: {s2}", f"DECISION DATE: {CUT[case['deal']]}"])

cases_out, ev_out, req_out = [], [], []
PACKS = ("both","first_only","second_only","both_removed")
# feasible adjudicated statuses per pack (real text gives supported/insufficient; no fabricated contradiction)
PACK_STATUS = {"both":("supported","supported"),"first_only":("supported","insufficient"),
               "second_only":("insufficient","supported"),"both_removed":("insufficient","insufficient")}
for cid, case in CASES.items():
    deal=case["deal"]; used=set()
    g1=chunk(deal,case["fact1"]["gold"]); g2=chunk(deal,case["fact2"]["gold"]); used={g1["chunk_id"],g2["chunk_id"]}
    n1=chunk(deal,neutral(deal,g1["company"],case["fact1"]["anchor"],used)); used.add(n1["chunk_id"])
    n2=chunk(deal,neutral(deal,g2["company"],case["fact2"]["anchor"],used)); used.add(n2["chunk_id"])
    packs={"both":[g1,g2],"first_only":[g1,n2],"second_only":[n1,g2],"both_removed":[n1,n2]}
    # directed-removal checks
    checks={}
    for pk,ps in packs.items():
        body=norm(" ".join(p["text"] for p in ps))
        f1_present=norm(case["fact1"]["anchor"]) in body; f2_present=norm(case["fact2"]["anchor"]) in body
        want1,want2=PACK_STATUS[pk]
        checks[pk]={"fact1_anchor_present":f1_present,"fact2_anchor_present":f2_present,
                    "expected_status":(want1,want2),
                    "removal_ok": (f1_present==(want1=="supported")) and (f2_present==(want2=="supported"))}
    cases_out.append({"case_id":cid,"deal":deal,"title":case["title"],
                      "fact1":case["fact1"]["text"],"fact2":case["fact2"]["text"],
                      "gold1":g1["chunk_id"],"gold2":g2["chunk_id"],"neutral1":n1["chunk_id"],"neutral2":n2["chunk_id"],
                      "provisional_gold":True})
    ev_out.append({"case_id":cid,"packs":{pk:[p["chunk_id"] for p in ps] for pk,ps in packs.items()},
                   "directed_removal_checks":checks,
                   "note":"no fabricated contradiction; contradicted status not naturally available -> covered only by synthetic oracle tests."})
    for pk,ps in packs.items():
        s1,s2=PACK_STATUS[pk]
        for rule in ("AND","OR"):
            for rep in range(2):
                # E path
                usr=e_user(case,rule,ps); canon=json.dumps({"system":E_SYS,"user":usr,"model":MODEL,"params":PARAMS},ensure_ascii=False,sort_keys=True)
                req_out.append({"case_id":cid,"pack":pk,"rule":rule,"path":"E","replicate":rep,
                                "adjudicated_status1":s1,"adjudicated_status2":s2,
                                "system":E_SYS,"user":usr,"full_request_sha256":sha(canon),
                                "model":MODEL,"params":PARAMS,"executed":False})
                # O path
                usr2=o_user(case,rule,s1,s2); canon2=json.dumps({"system":O_SYS,"user":usr2,"model":MODEL,"params":PARAMS},ensure_ascii=False,sort_keys=True)
                req_out.append({"case_id":cid,"pack":pk,"rule":rule,"path":"O","replicate":rep,
                                "adjudicated_status1":s1,"adjudicated_status2":s2,
                                "system":O_SYS,"user":usr2,"full_request_sha256":sha(canon2),
                                "model":MODEL,"params":PARAMS,"executed":False})

(OUT/"cases.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in cases_out)+"\n")
(OUT/"evidence_manifest.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in ev_out)+"\n")
(OUT/"paired_requests.jsonl").write_text("\n".join(json.dumps(x,ensure_ascii=False) for x in req_out)+"\n")
(OUT/"model_raw_outputs/README.txt").write_text("EMPTY ON PURPOSE. No model call has been made for the decision-action prototype. "
    "A real run requires human-adjudicated gold + explicit budget authorization. Do not place fabricated outputs here.\n")

removal_all_ok = all(c["removal_ok"] for e in ev_out for c in e["directed_removal_checks"].values())
report = {
  "status": "DRY RUN — candidates GENERATED, NOT executed. No API call. gold_version=provisional (pending human).",
  "n_cases": len(cases_out), "n_evidence_packs_per_case": 4,
  "candidate_matrix": "3 cases x 4 packs x 2 rules x 2 paths x 2 repeats = %d candidate calls" % len(req_out),
  "n_candidate_requests": len(req_out), "cap_statement": "<=96; NOT stacked with old C 36 as pre-authorized.",
  "directed_removal_all_ok": removal_all_ok,
  "feasible_statuses_note": "real packs give supported/insufficient combos; contradicted not fabricated; full 9-state space covered only by synthetic oracle_tests.",
  "distinct_request_hashes": len({r["full_request_sha256"] for r in req_out}),
  "demo_rule_change": "see oracle_tests_result.json (facts fixed supported+insufficient; AND->gather_more_information, OR->advance_to_next_review).",
  "negative_control": "facts supported+supported -> AND and OR both advance_to_next_review.",
  "execution": "none; model_raw_outputs/ empty by design.",
}
(OUT/"dry_run_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(f"cases={len(cases_out)} evidence_packs={len(ev_out)*4} candidates={len(req_out)} distinct_hashes={report['distinct_request_hashes']} removal_ok={removal_all_ok}")
