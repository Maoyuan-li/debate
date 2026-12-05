# Timeline source list — real cached SEC filings, availability by cutoff

Cutoffs (researcher-set decision dates; availability of each filing is computed from its real `filed` date):
**T1 = 2023-03-01**, **T2 = 2023-07-31**.
All passages are verbatim windows from gzipped filings under `data_v04/cache/.../edgar/data/<cik>/`. `sha256` is over the decompressed document bytes.

## D3_DFS — Discover Financial Services
- Merger context: Capital One / Discover Financial (credit-card merger)
- Origin: R1 D3 fact2 (provisional_gold case C_D3_F08)
- Proposition: *Discover operated a consumer credit-card business as of the decision date.*
- New material in (T1,T2]: ['Q2_2023_10Q']

| filing | form | filed | avail@T1 | avail@T2 | accession | file | body_offset | sha256[:16] |
|---|---|---|---|---|---|---|---|---|
| FY2022_10K | 10-K | 2023-02-23 | yes | yes | 0001393612-23-000007 | dfs-20221231.htm | 66151 | e6570ce368a52eaf |
| Q2_2023_10Q | 10-Q | 2023-07-28 | no | yes | 0001393612-23-000041 | dfs-20230630.htm | 66726 | 64a77e15b8035610 |

- Label @T1: **unresolved_disputed** (disputed) — only a stale annual report is available; point-in-time sufficiency is contestable; excluded from the main accuracy denominator (GPT §5)
- Label @T2: **supported** (reliable) — a fresh quarterly supports the claim as of this cutoff

## D4_BA — The Boeing Company
- Merger context: Boeing / Spirit AeroSystems (Spirit uncached -> Boeing-side proposition)
- Origin: R1 D4 fact2 (provisional_gold case C_D4_F07)
- Proposition: *Boeing derives a substantial portion of its revenue from the U.S. Government as of the decision date.*
- New material in (T1,T2]: ['Q2_2023_10Q']

| filing | form | filed | avail@T1 | avail@T2 | accession | file | body_offset | sha256[:16] |
|---|---|---|---|---|---|---|---|---|
| FY2022_10K | 10-K | 2023-01-27 | yes | yes | 0000012927-23-000007 | ba-20221231.htm | 405615 | b4b06376343e4731 |
| Q2_2023_10Q | 10-Q | 2023-07-26 | no | yes | 0000012927-23-000048 | ba-20230630.htm | 110647 | ea6c7824c7110859 |

- Label @T1: **unresolved_disputed** (disputed) — only a stale annual report is available; point-in-time sufficiency is contestable; excluded from the main accuracy denominator (GPT §5)
- Label @T2: **supported** (reliable) — a fresh quarterly supports the claim as of this cutoff

## D5_CEIX — CONSOL Energy / CEIX
- Merger context: Arch Resources / CONSOL (Arch uncached -> CONSOL-side proposition)
- Origin: R1 D5 fact2 (provisional_gold case C_D5_F05)
- Proposition: *CONSOL (Core) described itself as a low-cost producer of high-quality bituminous coal as of the decision date.*
- New material in (T1,T2]: ['Q1_2023_10Q']

| filing | form | filed | avail@T1 | avail@T2 | accession | file | body_offset | sha256[:16] |
|---|---|---|---|---|---|---|---|---|
| FY2022_10K | 10-K | 2023-02-10 | yes | yes | 0001710366-23-000005 | ceix-20221231.htm | 52653 | 8de058a71f4a15e9 |
| Q1_2023_10Q | 10-Q | 2023-05-02 | no | yes | 0001710366-23-000012 | ceix-20230331.htm | 102277 | 3a5adf5434613c33 |

- Label @T1: **unresolved_disputed** (disputed) — only a stale annual report is available; point-in-time sufficiency is contestable; excluded from the main accuracy denominator (GPT §5)
- Label @T2: **supported** (reliable) — a fresh quarterly supports the claim as of this cutoff

## Model-visible vs scoring-side projection (per deal × cutoff)
- `views/<deal>_<T>_model_view.json` — the ENTIRE model input: decision date, proposition, rule, and a catalog of **descriptions only** (BODY vs COVER items). No passage text, no gold, no status.
- `views/<deal>_<T>_scoring_key.json` — scoring side only: the revealed bodies, each source's `available_by_T` / `supports_claim_as_of_T` / `sufficiency_confidence`, and the provisional label.
- Negotiation/announcement dates (e.g. the Feb-2024 Capital One/Discover announcement) are researcher metadata and are NEVER placed in a model view at any cutoff.
