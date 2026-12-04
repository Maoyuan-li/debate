# Human-Review Handoff — round 4721bf5 (Tasks A/B/C)

This round is a **zero-API engineering + design round**. Nothing below has been adjudicated or marked passed by a
human; everything is a draft for your review. No model call was made.

## What needs a human (and who owns it)

| Item | File(s) | What to check | Responsibility |
|---|---|---|---|
| Fact gold labels | `decision_action_prototype/cases.jsonl`, `evidence_manifest.jsonl` | Confirm each gold chunk really establishes its fact as of the decision date, and each neutral chunk really does not. `gold_version` is **provisional** until you sign off. | Domain adjudicator (you / WP4) |
| Fact wording vs source | `cases.jsonl` fact1/fact2 text | Object/time/scope match the filing; no overclaim (e.g. Boeing "substantial portion…U.S. Government"). | Domain adjudicator |
| Directed removal | `evidence_manifest.jsonl` `directed_removal_checks` | All 12 packs `removal_ok=true` programmatically; confirm the neutral chunk introduces no *alternative* sufficient evidence for the removed fact. | Domain adjudicator |
| No fabricated contradiction | `protocol.md` §3 | Agree that `contradicted` is NOT manufactured from real text and is left to synthetic oracle tests only. | WP4 lead |
| Budget decision | `repair/budget_decision_table.json` | Pick an option + token amount, or decline. Book balance 111,623 is not confirmed spendable. | Budget owner (you) |
| Runner acceptance | `repair/runner_acceptance.json` | Re-run `scripts/accept_runner.py` yourself; it is offline and regenerates, does not reuse prior PASS. | Engineering reviewer |

## Fill steps to turn the draft into a real run (only after sign-off + budget authorization)
1. Human-adjudicate the 3 cases → set `provisional_gold=false`, freeze `gold_version`.
2. Choose Option B or D from `budget_decision_table.json`; get an explicit token amount from the user.
3. Execute the chosen subset of `paired_requests.jsonl` through `run_cal_v3.run(..., real=True, transport=HttpTransport)`
   (HttpTransport is currently a stub that raises — it must be implemented against the READ endpoint first).
4. Write raw outputs to `decision_action_prototype/model_raw_outputs/` (empty today, by design).
5. Score with `metrics.compute()`; report repeats as mixed, never majority-voted.

## Known ambiguous / open items (flagged, not silently resolved)
- **D5 fact2 gold** was located by text search (`low-cost producer of high-quality bituminous coal`) in the Core/CEIX
  filing; confirm it is the intended CONSOL/Core entity and not a quoted third party.
- **D4 fact2 (Boeing)** anchor "substantial portion of our revenue from the U.S. government" — confirm the passage
  body (not just a heading) carries it on/before 2024-01-16.
- **Neutral chunks** are the chunk at offset 0 of a same-company filing; they are assumed topic-neutral for the fact
  but were only checked to *not contain the anchor phrase*. A human should confirm they are not accidentally
  sufficient by other wording.
- **Output token cap (1200)**: worst-case output for 96 calls (115,200) alone approaches the book balance; realistic
  output is far smaller, but the real run must be metered live by `BudgetGuard`, not assumed.
- **USD cost** is unavailable (no unit price on record); all costs are in tokens only.

## Explicitly NOT done this round
- No human adjudication performed (not my role).
- No gate item re-marked as passed because of this round's engineering tests (see `gate_report_v3`).
- No model/API call, no write to v0.2–v0.6 / v2 / v3 data, no SEC content invented.
