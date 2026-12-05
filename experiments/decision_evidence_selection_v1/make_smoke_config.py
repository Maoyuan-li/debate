"""Emit an actually-runnable smoke-run config + worst-case token reserve (GPT 7428700295 §5). ZERO API this round.

Computes the worst-case token reserve from REAL prompt sizes (chars/4 estimate) and explicit output caps, so the
feasibility claim is arithmetic, not the vague 'the balance runs nothing'. The smoke is NOT executed here (this round
is zero new model calls); the config is what a future authorized run would consume.
"""
import json
from pathlib import Path
HERE = Path(__file__).resolve().parent
SYN = HERE.parent / "decision_synthesis_v1"

def toks(s): return (len(s) + 3) // 4
def load(p): return [json.loads(l) for l in open(p, encoding="utf8") if l.strip()]

OUT_CAP = 400          # arbitrary cap: decision answers are short (observed outputs were well under this)
SAFETY = 1.20          # arbitrary 20% safety factor on the input-size estimate
BALANCE = 12532        # data: live shared-envelope tokens remaining

mv = json.loads((HERE / "episode_model_view.json").read_text())
sk = json.loads((HERE / "episode_scoring_key.json").read_text())
mv_in = toks(json.dumps(mv, ensure_ascii=False))
body = max(toks(b) for b in sk["reveal_store_exact_text"].values())
SYS_EST = 120          # arbitrary: a short system preamble for the evidence-selection runner

r2 = [r for r in load(SYN / "R2_v2_requests.jsonl") if r["mode"] == "S"]
r3 = [r for r in load(SYN / "R3_v2_requests.jsonl") if r["repr"] == "N"]
r2_in = toks(r2[0]["system"]) + toks(r2[0]["user"])
r3_in = toks(r3[0]["system"]) + toks(r3[0]["user"])

# Smoke A: 1 evidence-selection episode, 2-turn protocol (select, then answer on revealed bodies)
A_turn1 = mv_in + SYS_EST + 150                       # catalog in + short selection out
A_turn2 = mv_in + SYS_EST + 2 * body + OUT_CAP        # worst case: context resent + 2 bodies revealed + answer
A = A_turn1 + A_turn2
# Smoke B: 3 R2_v2 S cells (F1 x 3 conditions, rep0) -> new-field schema parse/score check
B_cells = 3
B = B_cells * (r2_in + OUT_CAP)
# Smoke C: 2 R3_v2 N cells (F1 perfect + irrelevant, rep0) -> exact-N prompt parse check
C_cells = 2
C = C_cells * (r3_in + OUT_CAP)

worst = int((A + B + C) * SAFETY)
calls = 2 + B_cells + C_cells

cfg = {
  "purpose": "smoke run to validate the evidence-selection runner/scorer and the revised R2_v2/R3_v2 schemas on the "
             "already-authorized gpt-6.1-sol, within the existing token balance. NOT the full cross-model matrix.",
  "executed": False, "note_zero_api_this_round": True,
  "model": "gpt-6.1-sol", "endpoint": "read", "temperature": 0, "max_output_tokens": OUT_CAP,
  "components": {
    "A_evidence_selection_episode": {"episodes": 1, "model_calls": 2,
        "worst_case_tokens": A, "detail": {"turn1_select": A_turn1, "turn2_answer_with_2_bodies": A_turn2,
        "inputs": {"model_view_tokens": mv_in, "largest_body_tokens": body, "system_est": SYS_EST}}},
    "B_R2_v2_schema_check": {"cells": B_cells, "which": "F1_financing_commit x {cheap_perfect,expensive_perfect,cheap_irrelevant}, mode S, rep0",
        "input_tokens_per_cell": r2_in, "worst_case_tokens": B},
    "C_R3_v2_schema_check": {"cells": C_cells, "which": "F1_financing_commit x {perfect,irrelevant}, repr N, rep0",
        "input_tokens_per_cell": r3_in, "worst_case_tokens": C},
  },
  "token_budget": {
    "estimate_basis": "data: input tokens = chars/4 of the real prompts; output capped at max_output_tokens; x1.20 safety",
    "total_model_calls": calls,
    "worst_case_tokens_with_safety": worst,
    "live_balance": BALANCE,
    "fits_in_balance": worst <= BALANCE,
    "headroom_after": BALANCE - worst,
    "full_96x_matrix_note": "a single full 96-call matrix (~59,654 projected minimal / ~178,963 full per model) does NOT fit the balance; this smoke is deliberately tiny and DOES fit.",
  },
  "authorization": "covered by the EXISTING gpt-6.1-sol token authorization (same model, within the already-authorized "
                   "envelope); no USD authorization is invented as a precondition; no budget expansion and no new model. "
                   "Not started this round (zero new API calls); run only on the user's go-ahead.",
}
(HERE / "smoke_run_config.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=2))
print("calls:", calls, "| worst-case tokens (x1.2 safety):", worst, "| balance:", BALANCE,
      "| fits:", worst <= BALANCE, "| headroom:", BALANCE - worst)
