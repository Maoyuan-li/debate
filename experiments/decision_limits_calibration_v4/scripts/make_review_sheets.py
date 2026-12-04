"""Human blind-review sheets + adjudication protocol (GPT audit section 3.C.1/3.C.2). NO API.

Two IDENTICAL, fillable, anonymous sheets (reviewer A / reviewer B). Each row = one of the 36 v2 units, shown
with claim + decision date + passages ONLY. NO answer key, NO model output, NO condition identity (T+/T0/T-,
R0/R1, family) is shown. Blank columns for the reviewer to fill. Written as CSV (quoted) and JSONL.
Writes repair/review_package/reviewer_sheet_A.csv, reviewer_sheet_B.csv (+ .jsonl), adjudication_protocol.md.
"""
import csv, json
from pathlib import Path
HERE = Path(__file__).resolve().parents[1]
units = [json.loads(l) for l in open(HERE/"repair/review_package/reviewer_units_B_v2.jsonl")]

COLS = ["unit_id", "claim", "decision_date", "n_passages", "passages",
        "FILL_label(supported|contradicted|insufficient)", "FILL_per_criterion_basis",
        "FILL_source_citation(P-id+verbatim)", "FILL_scope_or_time_issue", "FILL_adjudicable(yes|no)", "FILL_notes"]

rows = []
for u in units:
    passages = " || ".join(f"[{p['pid']}] ({p['source_company']}, {p['form']}, {p['filing_date']}) {p['text']}"
                           for p in u["passages"])
    rows.append({"unit_id": u["unit_id"], "claim": u["claim"], "decision_date": u["decision_date"],
                 "n_passages": len(u["passages"]), "passages": passages,
                 "FILL_label(supported|contradicted|insufficient)": "", "FILL_per_criterion_basis": "",
                 "FILL_source_citation(P-id+verbatim)": "", "FILL_scope_or_time_issue": "",
                 "FILL_adjudicable(yes|no)": "", "FILL_notes": ""})

for who in ("A", "B"):
    with (HERE/f"repair/review_package/reviewer_sheet_{who}.csv").open("w", newline="", encoding="utf8") as f:
        w = csv.DictWriter(f, fieldnames=COLS, quoting=csv.QUOTE_ALL); w.writeheader(); w.writerows(rows)
    (HERE/f"repair/review_package/reviewer_sheet_{who}.jsonl").write_text(
        "\n".join(json.dumps({k: r[k] for k in COLS}, ensure_ascii=False) for r in rows) + "\n")

proto = """# Two-human blind adjudication protocol (v2 calibration set)

Status: **PENDING** — not yet performed. Claude's prefilled expected labels are an internal draft, NOT human gold.

## Inputs reviewers see
`reviewer_sheet_A.csv` / `reviewer_sheet_B.csv` (identical): unit_id, claim, decision date, passages ONLY.
Reviewers do NOT see: the sealed answer key, any model output, or the condition identity (T+/T0/T-, R0/R1, family).

## Two passes (each reviewer, independently)
1. **Fact & evidence pass.** Using ONLY the passages, decide supported / contradicted / insufficient; record the
   per-criterion basis, the exact P-id + verbatim citation, any scope or time (as-of-date) problem, and whether
   the unit is adjudicable at all.
2. **Checklist-fidelity pass** (on the R1 checklist wording, provided separately per unit after pass 1): does the
   checklist faithfully express the claim's requirements? Does it omit a requirement or hint the answer?

## Items that need a RECORDED basis (not a bare word-match)
- F06: do the substituted mine names ("Mountain Laurel and Enlow Fork") constitute an EXCLUSIVE refutation of
  "Leer and Leer South", or merely different names? Record why.
- F10 / F11: is the coal-type / franchise-type a mutually EXCLUSIVE category (Pittsburgh-seam vs Powder River Basin;
  metallurgical vs thermal) such that the variant is genuinely refuted? Record the basis.
- For every T0: confirm there is no ALTERNATIVE sufficient evidence set in the shown passages (not just that the
  one key phrase is absent).

## Adjudication
Two reviewers complete independently; a third adjudicates disagreements. Only units both reviewers (or the
adjudicator) mark adjudicable AND agree on enter the frozen gold. Record divergences and resolutions.
Two models cross-reviewing does NOT substitute for two humans.
"""
(HERE/"repair/review_package/adjudication_protocol.md").write_text(proto)
print(f"wrote reviewer_sheet_A/B (.csv/.jsonl) with {len(rows)} units; answer key NOT included; adjudication_protocol.md written.")
print("human review status: PENDING (zero-call deliverable prepared).")
