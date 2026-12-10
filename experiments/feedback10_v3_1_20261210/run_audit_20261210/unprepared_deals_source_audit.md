# Source audit for DEAL_07–10 — 2026-12-10

**State: audit only. These are not frozen v3.1 inputs and none has a Qwen run.**

The legacy folder contains 19 Zymergen, 33 Limeade, 129 HMN and 39 Altus public documents, plus 40, 42, 32 and 32 preliminary historical-work rows respectively. All four legacy corpora have **zero third-party news items**. Each old config has 12 fixed stages; those are not accepted as v3.1 trigger lists. The old rows are candidate work references, not a final benchmark.

| Deal | Official-doc date range | Old docs | Preliminary work rows | Third-party news in old corpus | Targeted search result |
|---|---|---:|---:|---:|---|
| Zymergen / Ginkgo | 2021-04-26–2022-07-25 | 19 | 40 | 0 | Fierce Biotech and Boston Globe acquisition-day stories located; full text not integrated. |
| Limeade / WebMD | 2021-01-22–2023-06-09 | 33 | 42 | 0 | No independent report located in targeted search; an Aug. 10, 2023 WebMD/PR Newswire completion announcement is company-issued, not independent reporting. |
| HMN Financial / Alerus | 2020-03-06–2024-05-15 | 129 | 32 | 0 | Official joint release and Nasdaq market notice located; no independent transaction report located in targeted search. |
| Altus Power / Avenger Parent | 2022-11-14–2025-02-06 | 39 | 32 | 0 | Reuters reported TPG talks on Dec. 23, 2024; a secondary news report also covered the Oct. 15 strategic review. Neither is yet integrated into the model-visible package. |

These searches were targeted, run on Dec. 10, 2026, and are not exhaustive. A search that did not locate a third-party article does not prove that no such article exists. The dataset must record that limit instead of saying it contains all contemporaneously available news.

Before any model call, each deal still needs a role/timeline/source review, a source-grounded trigger list, exact event date separated from disclosure date, a de-duplicated actual-work reference with actor/object/work/basis/result, and a frozen generation/scoring split. In particular, board meetings without a disclosed work scope cannot be expanded into invented diligence tasks.
