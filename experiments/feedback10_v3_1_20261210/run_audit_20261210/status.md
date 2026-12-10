# v3.1 feedback-only execution audit — 2026-12-10

## Execution status

**Blocked before a Qwen call.** The H100 OpenAI-compatible endpoint `http://10.100.35.253:8000/v1` listed only `autotrust/JEV-27B-VL` and `jev-decision`. Qwen was not present, so no Qwen digest or minimal Qwen inference could be verified. No JEV request was sent and no shared task was stopped. The H100 used 73,131/81,559 MiB (89.7%) at the check, leaving about 8.23 GiB free. Recovery requires the server owner to load the requested Qwen after JEV releases the GPU, or allocate a separate H100; then verify `/v1/models`, exact digest/context, and make one minimal Qwen call.

No model was substituted. This completion generated **zero new Qwen stages**. The following counts are saved prior outputs, not new runs in this completion.

## Ten-deal state

| Deal | Planned stages | Saved complete outputs | Failure | Still needed | Current state |
|---|---:|---:|---:|---:|---|
| Cepheid / Danaher | 26 | 26 | 0 | 0 | Preserve for scoring; R01 has one disclosed technical stage-ID prompt difference. Content scoring remains unfinished. |
| IXYS / Littelfuse | 8 | 8 | 0 | 0 | Existing run complete; rescored in v2. |
| Celgene / BMS | 11 | 7 on original data | 1 partial R08 | 6 new stages for corrected trajectory | Data correction affects R06 onward; original outputs remain historical. |
| Resolute Energy / Cimarex | 11 | 0 | 0 | 11 | Input prepared; not run. |
| TransAtlantic Petroleum / TAT Holdco | 15 | 0 | 0 | 15 | Input prepared; not run. |
| Vine Energy / Chesapeake | 9 | 0 | 0 | 9 | Input prepared; not run. |
| Zymergen / Ginkgo | not frozen | 0 | 0 | not set | Input not prepared. |
| Limeade / WebMD | not frozen | 0 | 0 | not set | Input not prepared. |
| HMN Financial / Alerus | not frozen | 0 | 0 | not set | Input not prepared. |
| Altus Power / Avenger Parent | not frozen | 0 | 0 | not set | Input not prepared. |

The 41 complete saved stages are Cepheid 26 + IXYS 8 + Celgene original-data R01–R07. They are historical outputs and are not all yet scored.

## Re-reviewed scores for existing outputs

| Metric | IXYS | Celgene/BMS, original data | Combined |
|---|---:|---:|---:|
| Full match to real work directions | 6/9 (66.67%) | 13/16 (81.25%) | 19/25 (76.00%) |
| Partial match | 3/9 | 3/16 | 6/25 |
| No match | 0/9 | 0/16 | 0/25 |
| Missed first-occurrence directions, excluding first stage | 1/2 (50.00%) | 2/5 (40.00%) | 3/7 (42.86%) |
| Missed repeat directions | 1/6 (16.67%) | 1/11 (9.09%) | 2/17 (11.76%) |
| Necessary updates correct | 7/8 (87.50%) | 6/8 (75.00%) | 13/16 (81.25%) |
| Necessary updates wrong | 1/8 (12.50%) | 1/8 (12.50%) | 2/16 (12.50%) |
| Necessary updates missed | 0/8 | 1/8 (12.50%) | 1/16 (6.25%) |
| Extra wrong change (separate S_WRONG) | 0 | 1 | 1 |
| Optional changes | 2 | 1 | 3 |
| Technical failure | 0 | 1 (R08) | 1 |

These are single-reviewer re-review results. `54c8084` contains an earlier provisional distribution: it assigned an IXYS consideration miss and reported no Celgene missed repair. This local v2 review corrects the row-level labels; the combined necessary-update accuracy remains 13/16. Full evidence, previous/current plan text, source quote, label and rationale are in the per-deal JSON files.

## Celgene correction and replay boundary

The source-span audit checked the four corrected quotations against the saved text of the official SEC joint proxy; all four spans match. The corrected feedback and delivery files contain 27 records each. Dates/availability corrected include the Dec. 10 meeting, Dec. 14 Celgene board meeting and Dec. 27 BMS board meeting. The Dec. 10 offer is one BMS share plus $57 cash, still subject to diligence and definitive agreements; it is not the later Dec. 27 $50-plus-share-plus-CVR proposal. Official source: https://www.sec.gov/Archives/edgar/data/816284/000114036119003696/s002620x7_defm14a.htm (transaction chronology around printed pages 98–102).

R01–R05 inputs are unchanged and can be carried forward after a package-level identity audit. R06 is the first affected stage. R06–R11 must be regenerated as one corrected continuation. The complete corrected frozen package and its new package hash have **not** yet been built, and no patched stage has been generated.

## Scope limits

This audit does not claim the ten-deal experiment is complete. Celgene’s internal work chronology is reconstructed from a later public proxy and is not a contemporaneous diligence-room record. Third-party news searches for prepared cases are targeted, not exhaustive. The four unprepared cases still require source/role/timing review and a frozen real-work reference before any run.

