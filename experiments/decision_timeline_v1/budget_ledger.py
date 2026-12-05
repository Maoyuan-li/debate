"""Persistent, append-only budget ledger for timeline model calls (GPT audit 66738e5 §3).

Why: v1 hardcoded the balance and a rerun overwrote the run_summary, so the spend history was not durable. This
ledger is an append-only JSONL: one row per real call, each with a UNIQUE request_id, the purpose, the reserve
ESTIMATE, the ACTUAL metered tokens, and the running balances under BOTH accounting views. It is never rewritten in
place; `record()` only appends. A reliable endpoint output cap is NOT assumed (max_tokens is not hard-enforced on the
READ endpoint: v1 saw completion=908 with max_tokens=500), so `reserve_estimate` is labelled an estimate, not a bound.

Accounting views (both tracked, because the audit flagged the single-number shortfall as ambiguous):
  * balance_view  : the 7,862 spendable balance this round (8,500 R1/R3 holds reserved on top).
  * self_cap_view : the runner's self-imposed 7,000 cap kept under the balance.

NO AUTO-RESUME (GPT §3): a run that stops mid-pair does NOT silently continue. Re-running requires an explicit human
decision; `has_open_run()` reports an unfinished run so a caller can refuse to proceed automatically.
"""
import json, time, uuid
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEDGER = HERE / "budget_ledger.jsonl"
BALANCE_START = 7862        # spendable balance at the start of this experiment round (data: prior-round accounting)
SELF_CAP = 7000             # self-imposed cap (arbitrary, kept under the balance for margin)

def _rows():
    if not LEDGER.exists():
        return []
    return [json.loads(l) for l in LEDGER.read_text().splitlines() if l.strip()]

def spent():
    return sum(r.get("actual_tokens", 0) or 0 for r in _rows() if r.get("kind") == "call")

def record(purpose, reserve_estimate, actual_tokens, completion_tokens=None, note=""):
    rid = uuid.uuid4().hex[:12]
    sp = spent() + (actual_tokens or 0)
    row = {"kind": "call", "request_id": rid, "t": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "purpose": purpose, "reserve_estimate": reserve_estimate, "actual_tokens": actual_tokens,
           "completion_tokens": completion_tokens,
           "balance_view_remaining": BALANCE_START - sp, "self_cap_view_remaining": SELF_CAP - sp,
           "note": note}
    with LEDGER.open("a", encoding="utf8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row

def has_open_run():
    """True if the last marker is a run_start with no matching run_end (an interrupted pair)."""
    starts = [r for r in _rows() if r.get("kind") == "run_start"]
    ends = [r for r in _rows() if r.get("kind") == "run_end"]
    return len(starts) > len(ends)

def mark(kind, **kw):
    row = {"kind": kind, "t": time.strftime("%Y-%m-%dT%H:%M:%S"), **kw}
    with LEDGER.open("a", encoding="utf8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row

if __name__ == "__main__":
    # Seed the ledger retroactively with the v1 partial run (the real record), if empty.
    if not _rows():
        mark("run_start", run="v1_D3_DFS_T1T2_autonomous", balance_start=BALANCE_START, self_cap=SELF_CAP,
             note="retroactive seed of the already-executed partial run")
        # real metered values from data_v06_pilot/usage.jsonl (dltl_*)
        record("dltl_D3_DFS_T1_select_rep0", reserve_estimate=858, actual_tokens=436, completion_tokens=45)
        record("dltl_D3_DFS_T1_answer_rep0", reserve_estimate=2051, actual_tokens=2787, completion_tokens=908,
               note="completion 908 exceeded max_tokens=500 -> endpoint does not hard-enforce the cap")
        record("dltl_D3_DFS_T2_select_rep0", reserve_estimate=960, actual_tokens=2193, completion_tokens=312,
               note="chars/4 reserve (960) badly under-estimated actual prompt (2193); ~1 token/char on this endpoint")
        mark("budget_stop", reason="self_cap guard before T2 answer; NO auto-resume (GPT §3)",
             spent=spent(), balance_view_remaining=BALANCE_START - spent(),
             self_cap_view_remaining=SELF_CAP - spent(),
             projected_T2_answer_tokens=2787,
             shortfall_balance_view=2787 - (BALANCE_START - spent()),
             shortfall_self_cap_view=2787 - (SELF_CAP - spent()),
             shortfall_note="both figures are PROJECTIONS from the T1-answer analog (2787), not exact budgets")
        mark("run_end", run="v1_D3_DFS_T1T2_autonomous", executed_calls=3, answer_calls_run=1)
        print("seeded ledger")
    print("spent:", spent(), "| balance_view_remaining:", BALANCE_START - spent(),
          "| self_cap_view_remaining:", SELF_CAP - spent(), "| open_run:", has_open_run())
