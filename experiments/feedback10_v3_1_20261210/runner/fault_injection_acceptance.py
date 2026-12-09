#!/usr/bin/env python3
"""Fault-injection technical acceptance for the segmented-submission / resume runner.

协同执行令.txt 第四节: "先完成一次含故障注入的技术验收：模拟中途断连，确认恢复后结构完整且不重复；
该检查不对实质答案评分，也不计入科研样本。代码、检查日志与恢复记录一并上传。"

This test uses a SCRIPTED MOCK transport (no model call, no real corpus). It exercises:
  (1) mid-connection drop after 2 of 4 work-item parts  -> ConnectionError;
  (2) resume of the SAME stage from persisted validated parts, continuing at part 3;
  (3) a duplicate re-send of an already-accepted part (idempotency) -> not double-counted;
  (4) a truncated (finish_reason=="length") part -> discarded, then re-sent whole;
  (5) a long field reassembled losslessly from ordered verbatim fragments;
  (6) an explicit revision (revision_of/supersedes) -> history kept, no duplicate;
  (7) commit_stage technical acceptance passes and the assembled final JSON is complete.

It writes a check log and recovery record, and exits non-zero on any failure.
The assembled content is synthetic placeholder text and is NOT a research sample.
"""
from __future__ import annotations

import json
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from segmented_runner import SubmissionStore, run_stage, assemble_final  # noqa: E402

CASE_ID = "FAULT-INJECTION-DEMO"
STAGE_ID = "R01"
AS_OF = "2026-12-10T00:00:00+00:00"


def _item(wid, extra=None):
    base = {
        "work_id": wid, "previous_work_ids": [], "service_subject": "demo board",
        "object": f"object-{wid}", "work_direction": f"verify-{wid}",
        "current_basis": "demo", "proposed_work": "demo", "materials_needed": [],
        "decision_use": "demo", "priority": "normal", "priority_reason": "demo",
        "status": "active", "source_refs": ["doc_demo:L1"],
    }
    if extra:
        base.update(extra)
    return base


def _part(op, seq, final, items=None, **payload_extra):
    payload = {}
    if op == "submit_work_items":
        payload["items"] = items or []
    elif op == "submit_retired_work":
        payload["retired_work"] = items or []
    elif op == "submit_change_summary":
        payload["change_summary"] = items or []
    payload.update(payload_extra)
    return {"op": op, "stage_id": STAGE_ID, "seq": seq, "is_final_part": final,
            "idempotency_key": f"{op}:{seq}", "finish_reason": "stop", "payload": payload}


# A long field delivered as ordered verbatim fragments (lossless stitch -> expected string).
LONG_FIELD_FRAGMENTS = [
    {"seq": 0, "text": "AAAA"}, {"seq": 1, "text": "BBBB"}, {"seq": 2, "text": "CCCC"},
]
LONG_FIELD_EXPECTED = "AAAABBBBCCCC"


def make_transport(fail_once: dict):
    """Return a transport callable. The first call drops after emitting W1 part0,part1.
    Subsequent calls resume from part2 using the runner's resume_state."""

    def transport(resume_state):
        accepted = resume_state["accepted_seqs_by_op"].get("submit_work_items", [])
        if not fail_once["dropped"]:
            # First connection: emit work-item parts 0 and 1, then DROP.
            yield _part("submit_work_items", 0, False, items=[_item("W1"), _item("W2")])
            yield _part("submit_work_items", 1, False, items=[_item("W3")])
            fail_once["dropped"] = True
            raise ConnectionError("injected mid-stream disconnect after seq=1")
        # Resume connection: continue from where validated parts leave off.
        # (3) duplicate re-send of an already-accepted part: must be ignored.
        if 1 in accepted:
            yield _part("submit_work_items", 1, False, items=[_item("W3")])  # dup key submit_work_items:1
        # (4) a truncated part: finish_reason length -> discarded, then full re-send.
        truncated = _part("submit_work_items", 2, False,
                          items=[_item("W4")])
        truncated["finish_reason"] = "length"
        truncated["idempotency_key"] = "submit_work_items:2:trunc"
        yield truncated
        # full re-send of seq 2 (W4 with a long field from ordered fragments) + final part.
        yield _part("submit_work_items", 2, False,
                   items=[_item("W4", {"field_fragments": {"current_basis": LONG_FIELD_FRAGMENTS}})])
        # (6) revision of W1 via explicit revision_of; final work-item part.
        yield _part("submit_work_items", 3, True,
                   items=[_item("W1", {"revision_of": "W1", "work_direction": "verify-W1-REVISED"})])
        # retired + change summary.
        yield _part("submit_retired_work", 0, True,
                   items=[{"work_id": "W0", "reason": "merged", "replaced_by": ["W1"],
                           "source_refs": []}])
        yield _part("submit_change_summary", 0, True,
                   items=[{"work_ids": ["W1"], "change": "revised direction", "source_refs": []}])
        # commit_stage with the complete manifest + termination marker.
        yield {"op": "commit_stage", "stage_id": STAGE_ID, "seq": 0, "is_final_part": True,
               "idempotency_key": "commit_stage:0", "finish_reason": "stop",
               "payload": {"manifest": {"current_worklist": ["W1", "W2", "W3", "W4"],
                                        "retired_work": ["W0"]},
                           "termination": True}}

    return transport


def main():
    out = HERE / "acceptance_logs"
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    stage_dir = out / "stage_R01"
    store = SubmissionStore(stage_dir)
    transport = make_transport({"dropped": False})

    checks = []

    def check(name, ok, detail=""):
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    # First run: expect an injected ConnectionError (the drop).
    dropped = False
    try:
        run_stage(store, case_id=CASE_ID, stage_id=STAGE_ID, as_of=AS_OF, transport=transport)
    except ConnectionError as e:
        dropped = True
        drop_detail = str(e)
    check("injected_disconnect_raised", dropped, drop_detail if dropped else "no drop seen")

    # State persisted at drop: 2 parts validated (seq 0,1), stage INTERRUPTED.
    state = json.loads((stage_dir / "stage_state.json").read_text(encoding="utf-8"))
    check("validated_parts_after_drop==2", state.get("accepted_part_count") == 2,
          f"accepted_part_count={state.get('accepted_part_count')}")
    check("stage_interrupted", state.get("status") == "INTERRUPTED", f"status={state.get('status')}")

    # Resume: new store from the SAME dir (reload persisted parts), drive again to commit.
    store2 = SubmissionStore(stage_dir)
    check("resume_sees_validated_parts", len(store2.parts()) == 2, f"{len(store2.parts())} parts")
    report = run_stage(store2, case_id=CASE_ID, stage_id=STAGE_ID, as_of=AS_OF, transport=transport)

    check("commit_acceptance_passed", report.get("passed"), json.dumps(report.get("problems"), ensure_ascii=False))

    final = json.loads((stage_dir / "assembled_final.json").read_text(encoding="utf-8"))
    wids = [i["work_id"] for i in final["current_worklist"]]

    # (7) completeness: exactly W1..W4, each once (no duplicate despite dup re-send + revision).
    check("exactly_four_work_items", len(final["current_worklist"]) == 4, f"wids={wids}")
    check("no_duplicate_work_ids", len(wids) == len(set(wids)), f"wids={wids}")
    check("manifest_ids_present", set(wids) == {"W1", "W2", "W3", "W4"}, f"wids={wids}")

    # (6) revision applied and history kept.
    w1 = next(i for i in final["current_worklist"] if i["work_id"] == "W1")
    check("revision_applied", w1["work_direction"] == "verify-W1-REVISED", w1["work_direction"])
    check("revision_history_kept", bool(final.get("_revision_history", {}).get("W1")),
          json.dumps(final.get("_revision_history", {}).get("W1", []), ensure_ascii=False)[:120])

    # (5) long field reassembled losslessly from ordered fragments.
    w4 = next(i for i in final["current_worklist"] if i["work_id"] == "W4")
    check("long_field_lossless", w4["current_basis"] == LONG_FIELD_EXPECTED, w4["current_basis"])

    # (4) truncated part discarded: its idempotency key never entered accepted parts.
    accepted_keys = {p["idempotency_key"] for p in store2.parts()}
    check("truncated_part_discarded", "submit_work_items:2:trunc" not in accepted_keys,
          f"accepted={sorted(accepted_keys)}")

    # (3) idempotency: the duplicate re-send of seq 1 did not create a second W3 or extra part.
    check("idempotent_duplicate_ignored", wids.count("W3") == 1, f"W3 count={wids.count('W3')}")

    # retired / change summary carried through.
    check("retired_carried", [r["work_id"] for r in final["retired_work"]] == ["W0"],
          json.dumps(final["retired_work"], ensure_ascii=False))
    check("change_summary_carried", len(final["change_summary"]) == 1,
          json.dumps(final["change_summary"], ensure_ascii=False))

    all_pass = all(c["pass"] for c in checks)
    log = {
        "experiment": "feedback10_two_models_v3_1_20261210",
        "artifact": "fault_injection_technical_acceptance",
        "not_a_research_sample": True,
        "scores_substance": False,
        "ran_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "all_pass": all_pass,
        "checks": checks,
        "acceptance_report": report,
        "assembled_work_ids": wids,
    }
    (out / "acceptance_log.json").write_text(json.dumps(log, ensure_ascii=False, indent=2), encoding="utf-8")
    recovery = {
        "scenario": "mid-stream disconnect after 2/4 work-item parts, then resume",
        "drop_detail": drop_detail,
        "parts_validated_before_drop": 2,
        "resumed_and_committed": report.get("passed"),
        "final_work_items": len(final["current_worklist"]),
        "duplicates_after_recovery": len(wids) - len(set(wids)),
        "raw_captures_dir": str((stage_dir / "raw").relative_to(out.parent)),
        "stage_state_path": str((stage_dir / "stage_state.json").relative_to(out.parent)),
    }
    (out / "recovery_record.json").write_text(json.dumps(recovery, ensure_ascii=False, indent=2), encoding="utf-8")

    print(json.dumps({"all_pass": all_pass,
                      "failed": [c["check"] for c in checks if not c["pass"]]}, ensure_ascii=False))
    sys.exit(0 if all_pass else 1)


if __name__ == "__main__":
    main()
