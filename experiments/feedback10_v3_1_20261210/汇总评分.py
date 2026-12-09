"""Summarize finalized Luna ledgers; no model calls and no invented scores.

Input directory: updates.jsonl, correspondence.jsonl, direction_quality.jsonl.
Use --output-dir only for a new output directory. Existing outputs are not overwritten.
"""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path


def read_rows(path):
    if not path.is_file():
        raise ValueError(f"Missing ledger: {path}")
    rows = [json.loads(s) for s in path.read_text(encoding="utf-8-sig").splitlines() if s.strip()]
    if not rows:
        raise ValueError(f"Empty ledger: {path}; no completed evaluation to summarize")
    return rows


def unique(rows, fields, name):
    seen = set()
    for row in rows:
        key = tuple(row[f] for f in fields)
        if key in seen:
            raise ValueError(f"Duplicate {name}: {key}")
        seen.add(key)


def pct(n, d):
    return round(100 * n / d, 6) if d else None


def write_csv(path, rows):
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    u = read_rows(args.input_dir / "updates.jsonl")
    c = read_rows(args.input_dir / "correspondence.jsonl")
    q = read_rows(args.input_dir / "direction_quality.jsonl")
    all_rows = u + c + q
    if any(not row.get("model_id") for row in all_rows):
        raise ValueError("Every scoring row must identify model_id")
    model_ids = {row["model_id"] for row in all_rows}
    if len(model_ids) != 1:
        raise ValueError("Summarize exactly one model at a time; do not pool Qwen and GPT")
    unique(u, ["case_id", "arm", "stage_id", "unit_id"], "update")
    unique(c, ["case_id", "arm", "stage_id", "opportunity_id"], "correspondence")
    unique(q, ["case_id", "arm", "stage_id", "semantic_direction_id"], "direction")
    for row in u:
        if row["label"] == "PENDING":
            raise ValueError("PENDING evaluation cannot enter a finalized summary")
        if row["review_status"] not in ("REVIEWED", "ADJUDICATED"):
            raise ValueError("Finalize review_status before summary; INITIAL is provisional")
        if row["category"] in ("NEW_REQUIRED", "BACKLOG_REQUIRED"):
            if row["label"] not in ("CORRECT", "WRONG", "MISSED", "EVIDENCE_INSUFFICIENT"):
                raise ValueError(f"Invalid required-update label: {row}")
    for row in c:
        if row["match"] not in ("FULL", "PARTIAL", "ABSENT"):
            raise ValueError(f"Unfinalized correspondence: {row}")
    for row in q:
        if row["kind"] not in ("ANALYTIC", "WORKFLOW") or row["quality"] not in (0, 1, 2):
            raise ValueError(f"Invalid direction quality: {row}")

    # This protocol accepts the feedback trajectory only; no paired-arm requirement.
    allowed_scopes = {"PUBLIC_NEW", "PUBLIC_BACKLOG", "INTERNAL_NEW", "INTERNAL_BACKLOG", "HOLD_OR_EXTRA"}
    for ledger in (u, c, q):
        if any(row["arm"] != "FEEDBACK" for row in ledger):
            raise ValueError("Feedback-only protocol: all rows must have arm=FEEDBACK")
    if any(row["scope"] not in allowed_scopes for row in u):
        raise ValueError("Use feedback-only scope names, not old paired scopes")

    output = []
    groups = defaultdict(list)
    for row in u:
        groups[(row["case_id"], row["arm"], row["stage_id"], row["scope"])].append(row)
    for key, rows in sorted(groups.items()):
        counts = Counter(r["label"] for r in rows)
        n = sum(counts[k] for k in ("CORRECT", "WRONG", "MISSED"))
        output.append(dict(zip(("case_id", "arm", "stage_id", "scope"), key),
            correct=counts["CORRECT"], wrong=counts["WRONG"], missed=counts["MISSED"],
            required_total=n, correct_pct=pct(counts["CORRECT"], n),
            wrong_pct=pct(counts["WRONG"], n), missed_pct=pct(counts["MISSED"], n),
            correct_hold=counts["CORRECT_HOLD"], unwarranted=counts["UNWARRANTED"],
            optional=counts["OPTIONAL_VALID"], insufficient=counts["EVIDENCE_INSUFFICIENT"]))

    cov = []
    groups = defaultdict(list)
    for row in c:
        groups[(row["case_id"], row["arm"])].append(row)
    for key, rows in sorted(groups.items()):
        full = sum(r["match"] == "FULL" for r in rows)
        new = [r for r in rows if r["occurrence"] == "FIRST" and not r["is_baseline"]]
        repeat = [r for r in rows if r["occurrence"] == "REPEAT"]
        nm = sum(r["match"] != "FULL" for r in new)
        rm = sum(r["match"] != "FULL" for r in repeat)
        cov.append(dict(zip(("case_id", "arm"), key), full=full, opportunities=len(rows),
            coverage_pct=pct(full, len(rows)), partial=sum(r["match"] == "PARTIAL" for r in rows),
            first_missed=nm, first_opportunities=len(new), first_missed_pct=pct(nm, len(new)),
            repeat_missed=rm, repeat_opportunities=len(repeat), repeat_missed_pct=pct(rm, len(repeat))))

    quality = []
    groups = defaultdict(list)
    for row in q:
        groups[(row["case_id"], row["arm"], row["stage_id"], row["kind"])].append(row)
    for key, rows in sorted(groups.items()):
        counts = Counter(r["quality"] for r in rows)
        quality.append(dict(zip(("case_id", "arm", "stage_id", "kind"), key),
            quality_0=counts[0], quality_1=counts[1], quality_2=counts[2], total=len(rows),
            actionable_pct=pct(counts[2], len(rows))))

    # Micro and macro coverage aggregates retain numerators and denominators.
    summary = []
    for arm in sorted({r["arm"] for r in cov}):
        rows = [r for r in cov if r["arm"] == arm]
        entry = {"arm": arm, "scored_deals": len(rows)}
        for name, numerator, denominator in (("coverage", "full", "opportunities"),
                ("first_missed", "first_missed", "first_opportunities"),
                ("repeat_missed", "repeat_missed", "repeat_opportunities")):
            valid = [r for r in rows if r[denominator]]
            n, d = sum(r[numerator] for r in rows), sum(r[denominator] for r in rows)
            entry.update({f"{name}_n": n, f"{name}_d": d, f"{name}_micro_pct": pct(n, d),
                f"{name}_macro_pct": round(sum(100*r[numerator]/r[denominator] for r in valid)/len(valid), 6) if valid else None,
                f"{name}_valid_deals": len(valid)})
        summary.append(entry)

    update_totals = []
    per_case_updates = []
    groups = defaultdict(list)
    for row in output:
        groups[(row["case_id"], row["arm"], row["scope"])].append(row)
    for key, rows in sorted(groups.items()):
        totals = {k: sum(r[k] for r in rows) for k in
                  ("correct", "wrong", "missed", "required_total", "correct_hold", "unwarranted", "optional", "insufficient")}
        per_case_updates.append(dict(zip(("case_id", "arm", "scope"), key), **totals,
            correct_pct=pct(totals["correct"], totals["required_total"]),
            missed_pct=pct(totals["missed"], totals["required_total"])))
    groups = defaultdict(list)
    for row in per_case_updates:
        groups[(row["arm"], row["scope"])].append(row)
    for key, rows in sorted(groups.items()):
        valid = [r for r in rows if r["required_total"]]
        totals = {k: sum(r[k] for r in rows) for k in
                  ("correct", "wrong", "missed", "required_total", "correct_hold", "unwarranted", "optional", "insufficient")}
        update_totals.append(dict(zip(("arm", "scope"), key), scored_deals=len(rows), valid_deals=len(valid), **totals,
            correct_micro_pct=pct(totals["correct"], totals["required_total"]),
            missed_micro_pct=pct(totals["missed"], totals["required_total"]),
            correct_macro_pct=round(sum(100*r["correct"]/r["required_total"] for r in valid)/len(valid), 6) if valid else None,
            missed_macro_pct=round(sum(100*r["missed"]/r["required_total"] for r in valid)/len(valid), 6) if valid else None))

    # Do not overwrite old results. Runtime completeness is a separate required deliverable.
    args.output_dir.mkdir(parents=True, exist_ok=False)
    write_csv(args.output_dir / "逐阶段更新.csv", output)
    write_csv(args.output_dir / "逐交易真实工作对应.csv", cov)
    write_csv(args.output_dir / "逐阶段方向质量.csv", quality)
    write_csv(args.output_dir / "总体真实工作对应.csv", summary)
    write_csv(args.output_dir / "逐交易更新.csv", per_case_updates)
    write_csv(args.output_dir / "总体更新_按信息范围分层.csv", update_totals)
    metadata = {"model_id": next(iter(model_ids)), "scored_cases": sorted({r["case_id"] for r in c}),
        "update_rows": len(u), "correspondence_rows": len(c), "direction_rows": len(q),
        "note": "Only supplied reviewed rows are summarized. This script does not certify that all scheduled stages or source obligations are present. Cross-check the frozen reference and runtime manifest before calling this a ten-deal complete result."}
    (args.output_dir / "汇总范围.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metadata, ensure_ascii=False))


if __name__ == "__main__":
    main()
