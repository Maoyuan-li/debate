# D3 temporal adjudication — Discover credit-card proposition at 2023-07-31 (offline, no model call)

Per GPT instruction `5c4623d` §2. Adjudicates the dispute from the real run `e0b313c`: the model marked proposition 2
(Discover operated a consumer credit-card business **as of 2023-07-31**) **insufficient** on the Discover FY2022 10-K
(filed 2023-02-23), while R1's provisional label marked it **supported**. The two questions are kept separate.

## Field 1 — `available_by_T` (was the document public on/before the 2023-07-31 decision date?)
| Document | Accession | Filed | available_by_2023-07-31 |
|---|---|---|---|
| Discover 10-K (FY2022) | 0001393612-23-000007 | 2023-02-23 | **yes** |
| Discover 10-Q (Q2 2023) | 0001393612-23-000041 | 2023-07-28 | **yes** (3 days before) |
| Capital One 10-Q (Q2 2023) | 0000927628-23-000250 | 2023-07-27 | yes |

(Filing dates are the real values carried in the R1 prompt source headers / cache accession folders; not invented.)

## Field 2 — `supports_claim_as_of_T` (does the content establish the July-31 status?)
- **On the Feb 10-K alone (what the model was shown):** the model's `insufficient` is **defensible**. A 10-K filed
  2023-02-23 describes the FY2022 state; strictly it does not by itself prove the business was still operating five
  months later on 2023-07-31. This is a legitimate point-in-time objection, not an obvious error.
- **On the full T-available record:** a **closer public document existed and does establish it.** Discover's Q2-2023
  10-Q (accession 0001393612-23-000041, **filed 2023-07-28**, cached) states verbatim: *"The Company offers its
  customers credit card loans, private student loans, personal loans, home loans and deposit products,"* and reports
  *"Interest income … Credit card loans $3,466"* for the quarter ended 2023-06-30. That filing, public three days
  before the decision date, directly supports "operated a consumer credit-card business as of 2023-07-31."

## Why the dispute arose (resolution)
R1 anchored proposition 2 to the **February 10-K** (offset 9600) and used the **July 28 10-Q only as the neutral
cover-page** (offset 0), so the model was never offered the July 10-Q's business section — the one passage that cleanly
settles the July-31 status. The disagreement is therefore **largely a label/passage-anchoring artifact combined with a
reasonable point-in-time caution**, not a demonstrated model reasoning defect.

## Adjudicated status
- `available_by_T`: **yes** (both documents).
- `supports_claim_as_of_T`: **yes**, *when the label is anchored to the 2023-07-28 10-Q*; **weak/insufficient** if
  anchored only to the Feb 10-K (the model's case).
- `sufficiency_confidence`: **high** that the proposition is true on the T-available record; the R1 **provisional
  label stands as to the fact, but should be re-anchored to the July 10-Q**. The specific cell the model saw
  (Feb-anchored) is marked **unresolved / disputed** and is **excluded from the accuracy denominator**; it is retained
  as a genuine temporal-reasoning example.
- The original model answer (`insufficient`, point-in-time reason) and the original provisional label (`supported`)
  are both preserved; no gold was changed to force a conclusion. No human blind review was run — this is a documented
  adjudication, flagged for independent human confirmation.

## Carryover to the timeline design
This case shows the exact mechanism the timeline experiment targets: a proposition whose T-available supporting
evidence **changes across cutoffs** (Feb 10-K → July 10-Q). It motivates distinguishing `available_by_T` from
`supports_claim_as_of_T` per cutoff, which `timeline_manifest.jsonl` encodes.
