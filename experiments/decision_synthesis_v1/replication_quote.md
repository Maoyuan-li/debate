# Fixed-task cross-model replication — quote & matrix (2026-12-05)

Companion to [`fixed_replication_manifest.jsonl`](fixed_replication_manifest.jsonl). This is a **result-independent**
design + cost sheet, prepared per GPT d7259db §3.C. **It authorizes nothing.** It does not start a model call, does
not recharge, and does not raise the live **12,532-token** shared balance. Any run needs a fresh, explicit
user authorization that names the model **and** a USD/token budget.

## 1. What is being replicated (frozen before any run)
The three decision oracles, each at a **main version frozen now** so a model cannot later pick the kindest variant:

| Round | Main (frozen) version | Cells | Reuse old gpt-6.1-sol outputs? | Revised additive version |
|---|---|---:|---|---|
| R1 evidence→action | `R1_v1_evidence_to_action` (E/O, provisional labels, scope dispute kept) | 96 | yes (same prompts/oracle) | — |
| R2 value of information | `R2_v1_voi_original` | 96 | yes (this version only) | `R2_v2_voi_explicit_fields` — run fresh, **no reuse** |
| R3 representation | `R3_v1_repr_original` (N approximate) | 96 | yes (this version only; hashes kept) | `R3_v2_repr_exact_N` — run fresh, **no reuse**, do not merge |

The revised versions exist because two **spec** issues (not model errors) were found: R2's `report_value_before_cost`
was under-defined (gross vs incremental), and R3's N wording was approximate ("about 70%"). A changed prompt is a new
series: revised-version outputs must **never** be merged with the original-version logs.

## 2. Call counts (layered)
- **Minimal matrix / model = 96 calls** (R1 24 + R2 24 + R3 48). *Theory:* the smallest set that still exercises every
  pre-registered error. R1 uses the O-path only (3×4×2 rules, 1 rep = 24) to test status→action without the reading
  step; R2 uses D-mode only (8×3, 1 rep = 24); R3 needs **both** T and N arms to test representation, so 8×3×2 repr,
  1 rep = 48.
- **Full matrix / model = 288 calls** (96 per round, including 2 replicates for stability). *Data:* the exact matrices
  already run for gpt-6.1-sol.

## 3. Budget projection (projection only — not an upper bound)
Observed mean **621.4 tokens/call** (*data:* 178,968 known tokens ÷ 288 attempts). This is a **planning mean**, not a
ceiling — a single call can exceed it.

| Per model | Calls | Projected tokens (calls × 621.4) |
|---|---:|---:|
| Minimal matrix | 96 | ≈ 59,654 |
| Full matrix | 288 | ≈ 178,963 |

Even the **minimal** 96-call matrix (≈59,654 projected) **exceeds the entire 12,532-token balance left in the shared
envelope.** So no replication — not even minimal, not even for the already-authorized gpt-6.1-sol — can run under the
current balance. A new model+budget authorization with its own hard token cap is a precondition.

## 4. Per-candidate-model sheet
Fields required at authorization time, per the manifest's `candidate_model` rows:

**gpt-6.1-sol** — service: project READ endpoint; version: `gpt-6.1-sol` as echoed on all 288 raw responses
(*data*); config: temperature 0, max_tokens 1200, READ endpoint; **authorized: YES** (user's existing direct
authorization — cite it, do not re-ask); **USD unit price: unknown** (no price evidence on file — do not infer a price
from token means); projected full 178,963 / minimal 59,654 tokens; **hard cap: to be set — the 12,532 balance is
insufficient, a new explicit budget is required.** Note: this model already has one full datapoint; replication would
test drift/versioning under frozen prompts, not make a new capability claim.

**Any additional cross-model candidate** — service / exact served version / config: **to be named by the user**;
**authorized: NO** — requires explicit authorization naming the specific model and a USD/token budget before any call;
**USD unit price: unknown** — record published-price or billing evidence at authorization; projected counts as above;
hard cap set at authorization. *No competitor model names or prices are invented here, because none are on file.*

## 5. Comparison protocol (so it stays science, not a leaderboard)
Under a **fixed** version, report per model: error **type** (which of the pre-registered errors, if any), **regret**
(oracle best EU − chosen EU, raw and scaled), schema/parse rates, and transport unknowns — **not** a single accuracy
ranking that would let each model be scored on its most flattering version. The frozen main version is chosen in the
manifest **before** any model runs and does not change with results.
