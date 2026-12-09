#!/usr/bin/env python3
"""Segmented-submission + truncation/resume runner for feedback10_v3_1_20261210.

Implements 协同执行令.txt / 给Claude的执行指令.txt 第四节 ("长输出、截断与断点恢复").
Both models (Qwen on H100, GPT-6.1-Sol on READ) MUST use this same submission protocol;
output is never capped by an artificial token/direction limit.

What this module provides (technical transport & assembly ONLY — it never scores substance):

  Submission ops emitted by the model after autonomous retrieval:
    - submit_work_items      : batches of complete current_worklist items
    - submit_retired_work    : retired_work entries
    - submit_change_summary  : change_summary entries
    - commit_stage           : the complete ID manifest + termination marker

  Every submission is a complete structured object carrying:
    op, stage_id, seq (ordinal within op), is_final_part, idempotency_key, payload.

  Guarantees required by the protocol:
    * lossless assembly of accepted parts into the final JSON of 模型生成提示词.txt;
    * idempotency: a repeated idempotency_key is recorded once, never double-counted;
    * truncation capture: unfinished request, raw return, finish_reason, the last complete
      structural unit, and the stage state are all persisted; DONE is NOT set on the model's
      say-so — only a commit_stage that passes technical acceptance marks a stage done;
    * resume: a dropped/truncated stage is restored from persisted validated parts and the
      same stage continues; the resume context carries only technical state + previously
      submitted verbatim text, never scoring items / answers / "you missed risk X";
    * long fields: an over-long field is reassembled losslessly from ordered verbatim
      fragments; text is never shortened to fake a complete item;
    * revision: an item may supersede an earlier one via explicit revision_of/supersedes;
      the full history is kept and nothing is added twice.

  commit_stage technical acceptance checks (NOT answer correctness):
    item IDs, segment completeness (contiguous seqs, final part seen), duplicate & supersedes
    relations, required structural fields, and request correspondence (stage_id + unique keys).

This file defines the mechanism. It does not claim any production batch has been run.
"""
from __future__ import annotations

import hashlib
import json
import time
from pathlib import Path
from typing import Callable, Iterable, Iterator

# ---- Final-JSON structure contract (模型生成提示词.txt) --------------------------------

WORK_ITEM_REQUIRED = [
    "work_id", "previous_work_ids", "service_subject", "object", "work_direction",
    "current_basis", "proposed_work", "materials_needed", "decision_use",
    "priority", "priority_reason", "status", "source_refs",
]
RETIRED_REQUIRED = ["work_id", "reason", "replaced_by", "source_refs"]
CHANGE_REQUIRED = ["work_ids", "change", "source_refs"]

SUBMIT_OPS = {"submit_work_items", "submit_retired_work", "submit_change_summary"}
ALL_OPS = SUBMIT_OPS | {"commit_stage"}


class AcceptanceError(Exception):
    """A technical-acceptance failure. Not a judgement about answer correctness."""


def sha256_text(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _stitch_fragments(fragments: list[dict]) -> str:
    """Reassemble a long field from ordered verbatim fragments; lossless, never truncated."""
    ordered = sorted(fragments, key=lambda f: f["seq"])
    seqs = [f["seq"] for f in ordered]
    if seqs != list(range(len(seqs))):
        raise AcceptanceError(f"fragment seq gap: {seqs}")
    return "".join(f["text"] for f in ordered)


def _materialize_item(item: dict) -> dict:
    """Apply field_fragments (if any) into their fields, losslessly."""
    item = json.loads(json.dumps(item))  # deep copy
    frags = item.pop("field_fragments", None)
    if frags:
        for field, parts in frags.items():
            item[field] = _stitch_fragments(parts)
    return item


class SubmissionStore:
    """File-backed, idempotent store of accepted submission parts for one (case, arm, stage)."""

    def __init__(self, stage_dir: Path):
        self.dir = stage_dir
        self.raw_dir = stage_dir / "raw"
        self.dir.mkdir(parents=True, exist_ok=True)
        self.raw_dir.mkdir(parents=True, exist_ok=True)
        self.parts_path = stage_dir / "accepted_parts.jsonl"
        self.state_path = stage_dir / "stage_state.json"
        self._seen_keys: set[str] = set()
        self._parts: list[dict] = []
        if self.parts_path.is_file():
            for line in self.parts_path.read_text(encoding="utf-8").splitlines():
                if line.strip():
                    p = json.loads(line)
                    self._parts.append(p)
                    self._seen_keys.add(p["idempotency_key"])

    # -- raw / state capture (truncation safety) --
    def record_raw(self, op: dict, *, finish_reason: str, http_status=None, raw_text=None):
        idx = len(list(self.raw_dir.glob("*.json")))
        rec = {
            "received_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "op": op.get("op"), "stage_id": op.get("stage_id"), "seq": op.get("seq"),
            "idempotency_key": op.get("idempotency_key"),
            "is_final_part": op.get("is_final_part"),
            "finish_reason": finish_reason, "http_status": http_status,
            "raw_text_sha256": sha256_text(raw_text) if raw_text is not None else None,
            "op_json": op,
        }
        (self.raw_dir / f"{idx:04d}_{op.get('op','?')}.json").write_text(
            json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")

    def save_state(self, **kw):
        state = {"saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
                 "accepted_part_count": len(self._parts),
                 "accepted_keys": sorted(self._seen_keys)}
        state.update(kw)
        self.state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    # -- idempotent accept --
    def accept_part(self, op: dict) -> bool:
        """Persist a valid submit_* part. Returns False if the idempotency key was already seen."""
        key = op["idempotency_key"]
        if key in self._seen_keys:
            return False  # duplicate -> recorded once, never double-counted
        self._basic_part_check(op)
        self._seen_keys.add(key)
        self._parts.append(op)
        with self.parts_path.open("a", encoding="utf-8") as f:
            f.write(json.dumps(op, ensure_ascii=False) + "\n")
        return True

    @staticmethod
    def _basic_part_check(op: dict):
        if op["op"] not in SUBMIT_OPS:
            raise AcceptanceError(f"not a submit op: {op['op']}")
        for k in ("stage_id", "seq", "idempotency_key", "payload"):
            if k not in op:
                raise AcceptanceError(f"part missing field {k}")
        if not isinstance(op["seq"], int) or op["seq"] < 0:
            raise AcceptanceError(f"bad seq: {op.get('seq')}")

    # -- resume view --
    def resume_state(self, stage_id: str) -> dict:
        """Technical-only resume state: which op seqs are already validated. No scoring content."""
        by_op: dict[str, list[int]] = {}
        for p in self._parts:
            by_op.setdefault(p["op"], []).append(p["seq"])
        return {"stage_id": stage_id,
                "accepted_seqs_by_op": {k: sorted(v) for k, v in by_op.items()},
                "accepted_part_count": len(self._parts)}

    def parts(self) -> list[dict]:
        return list(self._parts)


# ---- Assembly ----------------------------------------------------------------------------

def assemble_final(parts: list[dict], case_id: str, stage_id: str, as_of: str) -> dict:
    """Losslessly assemble accepted submit_* parts into the final JSON structure.

    Applies revisions (revision_of) so a work_id appears once with its latest body, while the
    superseded bodies are retained under _revision_history. No entry is added twice.
    """
    work_by_id: dict[str, dict] = {}
    revision_history: dict[str, list[dict]] = {}
    retired: list[dict] = []
    change: list[dict] = []
    limits: list[str] = []

    for p in sorted(parts, key=lambda x: (x["op"], x["seq"])):
        payload = p["payload"]
        if p["op"] == "submit_work_items":
            for raw_item in payload.get("items", []):
                item = _materialize_item(raw_item)
                wid = item["work_id"]
                if wid in work_by_id:
                    # revision/supersede: keep history, replace current, do not duplicate
                    if item.get("revision_of") == wid or wid in (item.get("supersedes") or []):
                        revision_history.setdefault(wid, []).append(work_by_id[wid])
                        work_by_id[wid] = item
                    else:
                        raise AcceptanceError(
                            f"duplicate work_id {wid} without explicit revision_of/supersedes")
                else:
                    work_by_id[wid] = item
            for lim in payload.get("limits", []):
                if lim not in limits:
                    limits.append(lim)
        elif p["op"] == "submit_retired_work":
            retired.extend(payload.get("retired_work", []))
        elif p["op"] == "submit_change_summary":
            change.extend(payload.get("change_summary", []))

    final = {
        "case_id": case_id,
        "stage_id": stage_id,
        "as_of": as_of,
        "current_worklist": list(work_by_id.values()),
        "retired_work": retired,
        "change_summary": change,
        "limits": limits,
    }
    if revision_history:
        final["_revision_history"] = revision_history
    return final


# ---- commit_stage technical acceptance ---------------------------------------------------

def technical_acceptance(parts: list[dict], commit_op: dict, *, case_id: str,
                         stage_id: str, as_of: str) -> dict:
    """Return an acceptance report. Checks transport/structure integrity only."""
    problems: list[str] = []

    # 1. request correspondence: every part belongs to this stage; keys unique.
    keys = [p["idempotency_key"] for p in parts]
    if len(keys) != len(set(keys)):
        problems.append("duplicate idempotency_key among accepted parts")
    for p in parts:
        if p["stage_id"] != stage_id:
            problems.append(f"part stage_id {p['stage_id']} != {stage_id}")
    if commit_op.get("stage_id") != stage_id:
        problems.append("commit_stage stage_id mismatch")

    # 2. segment completeness: contiguous seqs and a final part per submitted op.
    by_op: dict[str, list[dict]] = {}
    for p in parts:
        by_op.setdefault(p["op"], []).append(p)
    for op_name, op_parts in by_op.items():
        seqs = sorted(p["seq"] for p in op_parts)
        if seqs != list(range(len(seqs))):
            problems.append(f"{op_name}: non-contiguous seqs {seqs}")
        if not any(p.get("is_final_part") for p in op_parts):
            problems.append(f"{op_name}: no final part submitted")

    # 3. assemble & check required structural fields + long-field integrity.
    final = None
    try:
        final = assemble_final(parts, case_id, stage_id, as_of)
        for item in final["current_worklist"]:
            for k in WORK_ITEM_REQUIRED:
                if k not in item:
                    problems.append(f"work item {item.get('work_id','?')} missing {k}")
        for r in final["retired_work"]:
            for k in RETIRED_REQUIRED:
                if k not in r:
                    problems.append(f"retired item {r.get('work_id','?')} missing {k}")
        for c in final["change_summary"]:
            for k in CHANGE_REQUIRED:
                if k not in c:
                    problems.append(f"change_summary entry missing {k}")
    except AcceptanceError as e:
        problems.append(f"assembly: {e}")

    # 4. manifest correspondence: commit IDs == assembled IDs, no missing/extra.
    manifest = commit_op.get("payload", {}).get("manifest", {})
    if final is not None:
        assembled_ids = {i["work_id"] for i in final["current_worklist"]}
        manifest_ids = set(manifest.get("current_worklist", []))
        if assembled_ids != manifest_ids:
            problems.append(
                f"manifest current_worklist mismatch: "
                f"missing={sorted(manifest_ids - assembled_ids)} "
                f"extra={sorted(assembled_ids - manifest_ids)}")
        retired_ids = {r["work_id"] for r in final["retired_work"]}
        # supersedes targets must exist among known work_ids or retired ids.
        known = assembled_ids | retired_ids
        for item in final["current_worklist"]:
            for sid in (item.get("supersedes") or []):
                if sid not in known and sid != item["work_id"]:
                    problems.append(f"supersedes target {sid} not found")

    # 5. termination marker present.
    if not commit_op.get("payload", {}).get("termination"):
        problems.append("commit_stage missing termination marker")

    return {
        "stage_id": stage_id,
        "passed": not problems,
        "problems": problems,
        "accepted_parts": len(parts),
        "assembled_work_items": None if final is None else len(final["current_worklist"]),
        "checked_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "note": "Technical/data-integrity acceptance only; does not check answer correctness.",
    }


# ---- Stage driver ------------------------------------------------------------------------

# A transport is: Callable[[resume_state: dict], Iterator[op: dict]].
# Each yielded op is one submission. It may raise ConnectionError mid-iteration to model a drop.
# On resume the driver is called again; the transport should continue from resume_state.

def run_stage(store: SubmissionStore, *, case_id: str, stage_id: str, as_of: str,
              transport: Callable[[dict], Iterable[dict]]) -> dict:
    """Drive one stage to a committed, acceptance-passed result, or capture the failure/drop.

    Returns the acceptance report on commit; re-raises ConnectionError after persisting state
    so the caller can resume by calling run_stage again with the same store.
    """
    resume = store.resume_state(stage_id)
    try:
        for op in transport(resume):
            finish = op.get("finish_reason", "stop")
            store.record_raw(op, finish_reason=finish,
                             http_status=op.get("http_status"),
                             raw_text=op.get("raw_text"))
            # A truncated/length-terminated part is NOT a valid part: discard, keep validated.
            if finish == "length" or op.get("truncated"):
                store.save_state(stage_id=stage_id, finish_reason="length",
                                 last_complete_unit=_last_complete(store),
                                 detail="truncated part discarded; awaiting re-submission")
                continue
            if op["op"] == "commit_stage":
                report = technical_acceptance(store.parts(), op, case_id=case_id,
                                              stage_id=stage_id, as_of=as_of)
                if report["passed"]:
                    final = assemble_final(store.parts(), case_id, stage_id, as_of)
                    (store.dir / "assembled_final.json").write_text(
                        json.dumps(final, ensure_ascii=False, indent=2), encoding="utf-8")
                    store.save_state(stage_id=stage_id, status="DONE",
                                     finish_reason="commit_accepted", acceptance=report)
                else:
                    store.save_state(stage_id=stage_id, status="COMMIT_REJECTED",
                                     finish_reason="commit_rejected", acceptance=report)
                (store.dir / "acceptance_report.json").write_text(
                    json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
                return report
            else:
                store.accept_part(op)  # idempotent
                store.save_state(stage_id=stage_id, finish_reason="stop",
                                 last_complete_unit=_last_complete(store))
    except ConnectionError as e:
        store.save_state(stage_id=stage_id, status="INTERRUPTED",
                         finish_reason="disconnect", detail=str(e),
                         last_complete_unit=_last_complete(store))
        raise
    # Transport ended without commit_stage: not DONE.
    store.save_state(stage_id=stage_id, status="INCOMPLETE_NO_COMMIT",
                     finish_reason="no_commit")
    return {"stage_id": stage_id, "passed": False,
            "problems": ["stage ended without commit_stage"],
            "note": "DONE is never set on the model's say-so without a passing commit_stage."}


def _last_complete(store: SubmissionStore):
    parts = store.parts()
    if not parts:
        return None
    p = parts[-1]
    return {"op": p["op"], "seq": p["seq"], "idempotency_key": p["idempotency_key"]}
