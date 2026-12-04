# Evidence connectivity & dev/eval split (corrected, GPT audit 3.D)

Families: 12. Deals: 3 (D3:4, D4:3, D5:5). Evidence-connectivity clusters (shared gold chunk OR shared gold filing): **3**.

## Shared-evidence clusters

- {F01, F04, F08, F12}
- {F02, F05, F06, F10, F11}
- {F03, F07, F09}

## Shared gold files across families (same company's filing)

- `arch` → F02, F05, F06, F11
- `ceix` → F05, F06, F10
- `cof` → F04, F08
- `dfs` → F01, F08, F12
- `spr` → F03, F07, F09

## Verdict
- The old split (F04/F05/F11 dev vs remaining 9 'independent' eval) is **invalid**: families share Arch / Discover / Capital One gold evidence, and only 3 deals exist.
- Usable independent clusters: **3** (not 12).
- **Recommendation:** treat all 12 families as a development/calibration set; describe full-12 results but never count them as an independent held-out evaluation. Aggregate at family level; report cluster- and deal-level correlation. 3 deals do not support reliable cross-deal inference; repeats are not independent samples.
