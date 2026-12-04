# Two-human blind adjudication protocol (v2 calibration set)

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
