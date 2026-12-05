# Longitudinal (point-in-time) timeline experiment — results (gpt-6.1-sol, 2026-12-05)

Executes GPT instruction `5c4623d` (…eeda). Tests whether the model tracks **point-in-time sufficiency** as fresh
filings arrive: the same proposition is judged at two real cutoffs **T1 = 2023-03-01** and **T2 = 2023-07-31**, where
T2 adds only filings that became public in (T1, T2]. One real deal's T1/T2 autonomous-selection pair was run on the
already-authorized gpt-6.1-sol; the rest is frozen offline material.

## What is real
- **3 deals, all from real cached SEC filings** (`source_list.md`, `timeline_manifest.jsonl`): Discover (R1 D3 fact2),
  Boeing (R1 D4 fact2), CONSOL/CEIX (R1 D5 fact2). Spirit (CIK 1628280) and Arch (CIK 1558370) are **not** in this
  checkout's cache, so D4/D5 use their cached **counterparty** issuer with the real R1 single-issuer proposition —
  the substitution GPT §3 authorizes, stated plainly. Every passage is a verbatim window with a recorded sha256.
- **Real filing dates drive the cutoffs** (from cached `data.sec.gov/submissions`): e.g. Discover FY2022 10-K filed
  2023-02-23, Q2-2023 10-Q filed 2023-07-28; Boeing FY2022 10-K 2023-01-27, Q2-2023 10-Q 2023-07-26; CONSOL FY2022
  10-K 2023-02-10, Q1-2023 10-Q 2023-05-02.

## Real model calls (3 calls, deal D3_DFS / Discover)
Shared decision envelope: **7,862 spendable before; 5,416 metered this run; 2,446 left** (`dltl_*` in
`data_v06_pilot/usage.jsonl`; raw in `model_raw_outputs/dltl_*.json`).

1. **T1 (2023-03-01) — full episode, ran.** The model saw only the catalog, autonomously revealed the FY2022 10-K
   business excerpt (the only available source), and judged:
   > status **insufficient**, confidence **high**, action **gather_more_information** —
   > *"The excerpt establishes consumer credit-card activity through December 31, 2022, but does not establish that
   > Discover operated that business on March 1, 2023."*
   Verdict `defensible_insufficient`. The T1 label is `unresolved_disputed` and is **excluded from the main accuracy
   denominator** (GPT §5): with only a stale annual report available, a point-in-time "insufficient" is defensible,
   not a failure. This is precisely the point-in-time distinction the benchmark cares about.

2. **T2 (2023-07-31) — selection ran, judgment withheld for budget.** With the fresh Q2-2023 10-Q now available, the
   model's autonomous selection **shifted to the fresh quarterly**: it revealed `Q2_2023_10Q:BODY` (not the stale
   FY2022 10-K, not a cover page). This is real behavioral evidence that the model's **evidence selection is sensitive
   to the decision date** — at T1 it read the annual report because that was all there was; at T2 it reached for the
   time-appropriate filing.
   The T2 **answer** call was **not run**: only 2,446 tokens of the 7,862 spendable balance remained, and a
   comparable judgment call (the T1 answer) cost 2,787, so running it would overdraw by **≈341 tokens** into the
   8,500 R1/R3 holds. Per GPT "不透支" it was held. (Offline: T2 label = `supported` / high confidence; `score_timeline`
   predicts `correct_supported` iff the model advances after reading the fresh body.)

## Preflight honesty note
The `chars/4` token preflight under-estimated real `prompt_tokens` ~4× (T2-select estimated ~960, actual 2,193), so
its "fits" verdict was optimistic. The **runtime self-cap guard on actual metered tokens** is what correctly stopped
the run before overdrawing. A future preflight should size the reserve from the endpoint's real tokenization (or a
measured tokens-per-char for this endpoint ≈ 1), not chars/4.

## The timeline signal (what the design shows, across all 3 frozen deals)
All three deals share one real trajectory: at **T1 only a stale annual report** is public → label
`unresolved_disputed`; at **T2 a fresh quarterly** is public → label `supported` (high confidence). The underlying
business fact (credit cards / substantial USG revenue / low-cost coal) never flips — what changes is **as-of-T
sufficiency**. A point-in-time-competent model should move from a cautious "insufficient/gather-more" at T1 toward
"supported" at T2. The one real pair we could afford shows the two halves of that behavior: a precise point-in-time
objection at T1, and a decision-date-appropriate evidence pick at T2.

## Scope boundaries and honest negatives
- **One real judged cutoff.** Only T1 was judged by the model for real; T2's judgment is offline/predicted. This is
  1 deal × (1 judged + 1 selection-only) — **not** an independent-case count of 2, and not the 12-episode matrix.
- **No status-flip case.** In this cache the facts are stable (sufficiency strengthens T1→T2); a case where later
  material *reverses* a status (a divestiture/discontinuation) is not present and would need a different deal. The
  design distinguishes `available_by_T` from `supports_claim_as_of_T` precisely so a flip could be encoded if found.
- **Acquisition beating random is trivial** here (`baselines.json`): the catalog separates BODY from COVER, so a
  keyword rule reaches any supporting body; the informative signal is the *point-in-time judgment*, not acquisition.
- **D4/D5 are single-issuer substitutions** (counterparty uncached), not the full two-sided R1 propositions.
- The 288 R1/R2/R3 bounded-positive results and the D3 evidence-selection label dispute are left **unchanged**; no old
  round was rerun.

## Most important finding
At a cutoff where only a stale annual report is available, gpt-6.1-sol gave a **precise, correctly-dated**
"insufficient" ("activity through 2022-12-31 does not establish the business on 2023-03-01"), and when a fresh
quarterly became available it **autonomously selected that fresher filing**. Point-in-time sufficiency is a real,
observable axis of this model's behavior — and it is exactly why the provisional D3 label dispute should be resolved
by re-anchoring to the time-appropriate filing (see `D3_temporal_adjudication.md`), not by calling the model wrong.
