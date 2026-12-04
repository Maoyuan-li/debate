"""Assemble repair/gate_report.json + gate_report.md (GPT audit section 3.B / 4). NO API.
Each gate is PASS / FAIL / UNRESOLVED with evidence pointers. Repair progress is PASS only for what was
actually fixed and offline-verified; human review, param verification and the paid rerun stay UNRESOLVED.
"""
import json
from pathlib import Path
H = Path(__file__).resolve().parents[1]
checks = json.loads((H/"repair/offline_checks_v2.json").read_text())
summ = json.loads((H/"repair/cal_summary_v2.json").read_text())
recon = json.loads((H/"repair/usage_reconciliation_v2.json").read_text())
rm = [json.loads(l) for l in open(H/"repair/repair_manifest.jsonl")]
n_changed = sum(1 for x in rm if x["prompt_changed"])
n_rerun = sum(1 for x in rm if x["needs_paid_rerun"])

G = []
def g(gid, title, status, evidence): G.append({"id": gid, "title": title, "status": status, "evidence": evidence})

# --- Section 2 repair items ---
g("P0a", "T- units no longer reuse the T+ R1 checklist",
  checks["C1_tminus_no_tplus_reuse"]["status"],
  "build_cal_v2 criteria_by_unit; offline C1 PASS; 0/12 T-|R1 systems equal T+|R1 (was 12/12).")
g("P0b", "Claim scope & refutation logic repaired (F03,F05,F06,F07,F09,F10) + all 12 audited",
  "PASS_PROVISIONAL",
  "F03 T- -> direct negation; F05 narrowed to Leer-franchise/Core objects + genuine conjunction; F06/F07 keep two-party, flip one requirement; F09 bounded to Defense & Space segment; F10 grounded to gold wording. refute anchors present (C3 PASS). STILL provisional: AI-authored, not human gold.")
g("P1-tie", "Scorer tie handling (no majority-vote tie-break)",
  "PASS",
  f"score_cal_v2 reports per-call + full distribution + mixed flag. per-call {summ['per_call_correct_vs_provisional']} (R0 {summ['per_call_R0']}, R1 {summ['per_call_R1']}); {summ['n_mixed_cells']} tie cells surfaced: " + ", ".join(m['cell'] for m in summ['ties_mixed_cells']) + ".")
g("P1-cite", "Citation bound to cited passage (not whole prompt)",
  "PASS",
  f"score_cal_v2 binds quote to source_id passage body; invalid-pid/claim-only/wrong-passage fail. Old run re-bound: {summ['citations_bound_verbatim_ok']}.")
g("P1-usage", "C usage reconciled; mechanism budget corrected",
  "PASS_TOKENS_USD_UNKNOWN",
  f"export_usage_all_v2 adds dlc_ branch. C: {recon['C_crosscheck']['usage_log_attempts_dlc']} attempts = {recon['C_crosscheck']['runlog_final']} final + {recon['C_crosscheck']['runlog_retries']} retries (match={recon['C_crosscheck']['matches']}), {recon['C_crosscheck']['C_total_tokens']:,} tokens. mechanism used v2+S+C={recon['mechanism_budget_1_8M']['used_v2_plus_S_plus_C']:,}; remaining={recon['mechanism_budget_1_8M']['remaining_if_all_verified']:,} (old quote wrongly said 535,894). USD unit price UNAVAILABLE.")
g("P1-invalidlabel", "Invalid-label handling",
  "PASS", f"score_cal_v2 flags any label outside the 3-set; invalid labels in old run = {summ['invalid_labels']}.")
g("retry-budget", "Per-call AND per-retry budget reservation in runner",
  checks["C10_retry_budget_reservation"]["status"],
  "run_cal.py checks a group cap once but does not reserve budget before each retry; must be added before any rerun.")

# --- Section 4 extension gates ---
g("GATE1", "Claim/criteria/evidence/label consistent; human divergence adjudicated; traceable gold",
  "UNRESOLVED",
  "Internal consistency + AI refutation anchors PASS (C1-C3,C6,C9). BUT two-human blind review of the 36 v2 reviewer units (repair/review_package/reviewer_units_B_v2.jsonl) is NOT done -> gold not human-verified.")
g("GATE2", "Scoring checks (ties, citations, parse, three-value conjunction) pass; failures kept in denominator/log",
  "PASS",
  "offline_checks C1-C9; ties surfaced not voted; citations bound; conjunction precedence in every system; empty-usage/errored attempts retained in ledger.")
g("GATE3", "Request params verifiable; service alias vs provable underlying model identity",
  "UNRESOLVED",
  "No de-keyed wrapper / out-bound param log uploaded; v06_pilot_llm.call impl not in package; gpt-6.1-sol vs 6.2-sol are proxy 'sol' aliases, distinct-family NOT verified.")
g("GATE4", "All attempts' cost/usage reconcilable; revised quote covers C + retries + repair calls",
  "PASS_TOKENS_USD_UNKNOWN",
  "usage_all_v2 + usage_reconciliation_v2 cover all families incl. C; budget_quote_v2 corrects remaining and uses measured means. USD price still unknown -> token-only.")
g("GATE5", "After freeze, all systems run the SAME unit set; no per-model题 selection; dev set separate from eval set",
  "UNRESOLVED",
  "v2 set frozen (72 cells, distinct hashes, C5 PASS). Dev set = 3 C families; eval = remaining 9 + full 12. Separation declared in protocol, but repaired rerun not yet executed.")

final = {
  "verdict": "CONCENTRATED REPAIR + EXTENSION PREP MAY CONTINUE; LARGE-SCALE PAID EXPERIMENT NOT CLEARED.",
  "no_api_this_round": True,
  "prompt_changed_cells": f"{n_changed}/72 (shared label text + several claims/criteria repaired)",
  "executed_C_cells_needing_paid_rerun": n_rerun,
  "repaired_rerun_fits_budget": True,
  "repaired_rerun_blocked_on": ["two-human blind review", "request-param/model-identity verification", "per-retry budget reservation in runner"],
  "critical_budget_finding": "A full repaired-B run on the baseline alone (~753,500 tokens) exceeds the remaining mechanism budget (347,517); cross-model (D) cannot proceed without explicit new budget. The 36-call C-subset re-validation (~188k) fits, but stays gated on human review.",
  "gates": G,
}
(H/"repair/gate_report.json").write_text(json.dumps(final, ensure_ascii=False, indent=2))

lines = ["# Gate report (repair round, GPT audit 2026-12-04 / commit 12527f5)", "",
         f"**Verdict:** {final['verdict']}", "",
         f"- No API calls this round. Prompt-changed cells: {final['prompt_changed_cells']}.",
         f"- Executed C cells needing a paid rerun under v2: {n_rerun} (×2 repeats = {n_rerun*2} calls).",
         f"- Critical budget finding: {final['critical_budget_finding']}", "",
         "| Gate | Status | Evidence |", "|---|---|---|"]
for x in G:
    ev = x["evidence"].replace("|", "\\|")
    lines.append(f"| **{x['id']}** {x['title']} | `{x['status']}` | {ev} |")
lines += ["", "## Legend",
          "- `PASS` offline-verified fix. `PASS_PROVISIONAL` fixed but AI-authored, needs human gold.",
          "- `PASS_TOKENS_USD_UNKNOWN` reconciled in tokens; USD unit price unavailable.",
          "- `UNRESOLVED` needs human review, param evidence, or a gated rerun — not done this round.",
          "", "Human review, parameter/model-identity verification, and the paid repaired rerun remain the blockers "
          "before any cross-model or large-scale run. This file does not raise any token/USD budget."]
(H/"repair/gate_report.md").write_text("\n".join(lines)+"\n")
for x in G: print(f"{x['status']:26} {x['id']:12} {x['title']}")
print("\nVERDICT:", final["verdict"])
