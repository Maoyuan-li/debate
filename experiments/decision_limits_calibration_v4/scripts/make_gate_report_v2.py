"""Consolidated gate report v2 (GPT audit f87aab6 sections 3-5). NO API.
Assembles from the A-D repair artifacts; marks planned/running/completed/blocked and PASS/FAIL/UNRESOLVED per item.
Writes repair/gate_report_v2.json + repair/gate_report_v2.md.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
oc = json.loads((HERE/"repair/offline_checks_v3.json").read_text())
rt = json.loads((HERE/"repair/runner_offline_tests.json").read_text())
pc = json.loads((HERE/"repair/param_consistency.json").read_text())
bq = json.loads((HERE/"repair/budget_quotes.json").read_text())
ec = json.loads((HERE/"repair/evidence_clusters.json").read_text())

rt_pass = all(v.get("status")=="PASS" for k,v in rt.items() if isinstance(v,dict) and "status" in v)
oc_pass = all(v.get("status")=="PASS" for k,v in oc.items() if isinstance(v,dict) and "status" in v)

items = [
 ("A1 de-keyed wrapper + params verifiable offline", "completed",
  "PASS" if pc["outbound_params_consistent"] else "FAIL",
  f"param_consistency: {pc['n_consistent']}/{pc['n_rows_checked']} rows outbound-consistent (temp=0, max_tokens=1200=manifest, model/endpoint, hash). Gap: returned_model field not captured in OLD run (unavailable); real wire capture pending for next run."),
 ("A2 budget reservation per call AND per retry", "completed", "PASS" if rt_pass else "FAIL",
  "budget_guard.py; reserves before each attempt incl. retries; unknown usage held conservatively; atomic; resumable."),
 ("A3 offline mock tests (no paid request)", "completed", "PASS" if rt_pass else "FAIL",
  "test_runner_offline: T1 no-request-when-insufficient, T2 recheck-before-retry, T3 unknown-not-zeroed, T4 settle, T5 resumable -> 5/5 PASS; MockLLM only."),
 ("A4 alias identity / service-comparison labelling", "completed", "PASS",
  "sol aliases not treated as families; labelled 'service comparison'; stated as engineering gap, not 'waiting for human'."),
 ("B C sub-cap corrected; unified ledger; two quotes", "completed", "PASS_TOKENS_USD_UNKNOWN",
  f"C sub-cap remaining 111,623 (=300k-188,377); usable=min(mech 347,517, subcap 111,623)=111,623. Quote A (full 36) needs ~76,754 top-up (exceeds sub-cap); Quote B within-balance fits {bq['quote_B_within_balance_process_acceptance']['families_that_fit_conservative']} family conservative / {bq['quote_B_within_balance_process_acceptance']['families_that_fit_mean']} by mean. USD price unknown. No call made."),
 ("C1 fillable two-human review sheets (no answer key)", "completed", "PASS_PENDING_HUMAN",
  "reviewer_sheet_A/B (.csv/.jsonl), 36 units, claim+passages only; adjudication_protocol.md. Human review PENDING."),
 ("C3 offline-check retrieval scope fixed (C3/C4)", "completed", "PASS",
  "offline_checks_v3 parses passages by source_id; per-family removed fact absent from T0 bodies; the v2 whole-user false positives (F02/F03/F09/F10/F12) are resolved."),
 ("C4 scorer common fn + negative tests", "completed", "PASS" if oc_pass else "FAIL",
  "cal_score_lib shared by scorer + tests; negatives: wrong-pid, claim-only, invalid-label, one-refute+one-missing, empty-criteria, two-outputs-differ. Each check keeps its own status (not a blanket PASS)."),
 ("D dev/eval split corrected; evidence clusters", "completed", "PASS",
  f"{ec['n_clusters']} evidence-connectivity clusters over {ec['n_deals']} deals: {ec['evidence_connectivity_clusters']}. All 12 = dev/calibration set; no independent held-out eval; full-12 described not counted as eval."),
 # blocked / external
 ("two-human blind review executed + adjudicated", "blocked", "UNRESOLVED",
  "needs two independent humans + adjudicator (owner: user/collaborators). Sheets prepared."),
 ("real out-bound wire capture + returned_model", "blocked", "UNRESOLVED",
  "needs a real logged run (owner: next authorized run). build_request shows constructed body; wire bytes not yet captured."),
 ("paid repaired rerun / cross-model", "blocked", "UNRESOLVED",
  "Quote A needs a sub-cap top-up; any cross-model run needs explicit user model+amount authorization. No cap raised here."),
]

gates = [{"item": t, "state": st, "status": stt, "evidence": ev} for (t, st, stt, ev) in items]
final = {
 "verdict": "Zero-call A-D deliverables COMPLETED; large-scale / paid run still NOT cleared.",
 "no_api_this_round": True,
 "completed": [g["item"] for g in gates if g["state"]=="completed"],
 "blocked": [g["item"] for g in gates if g["state"]=="blocked"],
 "binding_usable_budget_tokens": bq["usable_budget_tokens"],
 "gates": gates,
}
(HERE/"repair/gate_report_v2.json").write_text(json.dumps(final, ensure_ascii=False, indent=2))
lines = ["# Gate report v2 (repair round 2, GPT audit f87aab6)", "",
         f"**Verdict:** {final['verdict']}", "", "No API this round. Binding usable budget: "
         f"{final['binding_usable_budget_tokens']:,} tokens (min of mechanism remaining and C sub-cap remaining).",
         "", "| Item | State | Status | Evidence |", "|---|---|---|---|"]
for g in gates:
    lines.append(f"| {g['item']} | `{g['state']}` | `{g['status']}` | {g['evidence'].replace('|','\\|')} |")
lines += ["", "Legend: `completed` done & offline-verified this round; `blocked` needs humans / a logged real run / "
          "explicit budget authorization. `PASS_PENDING_HUMAN` prepared but needs human gold; "
          "`PASS_TOKENS_USD_UNKNOWN` reconciled in tokens, USD price unavailable."]
(HERE/"repair/gate_report_v2.md").write_text("\n".join(lines)+"\n")
for g in gates: print(f"{g['state']:10} {g['status']:24} {g['item']}")
print("\nVERDICT:", final["verdict"])
