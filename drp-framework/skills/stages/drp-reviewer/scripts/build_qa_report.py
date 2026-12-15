#!/usr/bin/env python3
"""build_qa_report.py - drp-reviewer

Tổng hợp qa/gates.json (script) và qa/rubric.json (QG-12) thành qa/report.json.
Không sửa nội dung; gate script chạy trước rubric theo R-S6-01.

Chạy:
  python build_qa_report.py --gates qa/gates.json --rubric qa/rubric.json \
      --run-id 20261215-os-internals --out qa/report.json
  python build_qa_report.py --self-test

Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

QG12_MIN_AVG = 4.0
QG12_MIN_CHAPTER = 3.0
STATUSES = {"pass", "fail", "error", "skipped"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def run(gates_path: Path, rubric_path: Path, run_id: str | None = None):
    errors: list[dict] = []
    gates_doc = json.loads(gates_path.read_text(encoding="utf-8"))
    gates = gates_doc.get("gates", [])
    rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
    sections = rubric.get("sections") or {}
    if not sections:
        errors.append(_err("E-RUBRIC", "rubric.sections rỗng", str(rubric_path)))

    rubric_results: dict[str, dict] = {}
    for sid, item in sections.items():
        scores = item.get("scores") or {}
        values = [float(v) for v in scores.values()]
        if not values:
            errors.append(_err("E-SCORE", f"{sid} không có điểm", sid))
            continue
        if any(v < 1 or v > 5 for v in values):
            errors.append(_err("E-SCORE", f"{sid} có điểm ngoài 1-5", sid))
        rubric_results[sid] = {"average": round(sum(values) / len(values), 2),
                               "min": min(values), "scores": scores,
                               "notes": item.get("notes", "")}

    averages = [r["average"] for r in rubric_results.values()]
    overall = round(sum(averages) / len(averages), 2) if averages else 0.0
    min_chapter = min((r["min"] for r in rubric_results.values()), default=0.0)
    qg12_pass = bool(averages) and overall >= QG12_MIN_AVG and min_chapter >= QG12_MIN_CHAPTER

    merged = []
    for gate in gates:
        status = gate.get("status")
        if status not in STATUSES:
            errors.append(_err("E-GATE", f"{gate.get('id')} status không hợp lệ: {status!r}", gate.get("id", "")))
        if status == "pass" and not gate.get("measured"):
            errors.append(_err("E-NOMEASURE", f"{gate.get('id')} pass nhưng thiếu measured", gate.get("id", "")))
        merged.append(gate)
    merged = [g for g in merged if g.get("id") != "QG-12"]
    merged.append({
        "id": "QG-12", "scope": "chapter", "status": "pass" if qg12_pass else "fail",
        "threshold": "trung bình >= 4.0; không chương < 3",
        "measured": f"trung bình {overall}; thấp nhất {min_chapter}",
        "evidence": "qa/rubric.json", "routed_to": [] if qg12_pass else ["S5"],
    })

    routing: dict[str, list[str]] = {}
    for gate in merged:
        if gate["status"] in {"fail", "error"}:
            for target in gate.get("routed_to") or []:
                routing.setdefault(target, []).append(gate["id"])
    blocking = [g for g in merged if g["status"] in {"fail", "error"}]
    report = {
        "run_id": run_id or gates_doc.get("run_id"),
        "reviewed_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "summary": {
            "gates_total": len(merged),
            "pass": sum(g["status"] == "pass" for g in merged),
            "fail": sum(g["status"] == "fail" for g in merged),
            "error": sum(g["status"] == "error" for g in merged),
            "skipped": sum(g["status"] == "skipped" for g in merged),
            "chapters_scored": len(rubric_results),
        },
        "qg12": {"average": overall, "min_chapter": min_chapter, "status": "pass" if qg12_pass else "fail",
                 "sections": rubric_results},
        "gates": merged,
        "routing": [{"target": target, "gates": ids} for target, ids in sorted(routing.items())],
        "status": "pass" if not blocking else "fail",
    }
    return report, errors


def _fixture(tmp: Path) -> tuple[Path, Path]:
    gates = {"run_id": "20261215-demo", "gates": [
        {"id": "QG-01", "scope": "run", "status": "pass", "measured": "2/2", "routed_to": []},
        {"id": "QG-05", "scope": "run", "status": "pass", "measured": "2/2", "routed_to": []},
        {"id": "QG-12", "scope": "chapter", "status": "skipped", "measured": "chưa chấm", "routed_to": []},
    ]}
    rubric = {"sections": {
        "S01": {"scores": {"terminology": 4, "reasoning": 4, "examples": 5, "intuition": 4}},
        "S02": {"scores": {"terminology": 3, "reasoning": 4, "examples": 4, "intuition": 4}},
    }}
    (tmp / "gates.json").write_text(json.dumps(gates), encoding="utf-8")
    (tmp / "rubric.json").write_text(json.dumps(rubric), encoding="utf-8")
    return tmp / "gates.json", tmp / "rubric.json"


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        rep, errs = run(*_fixture(Path(tmp)))
        checks.append(("valid_report", not errs and rep["status"] == "pass" and rep["qg12"]["status"] == "pass"))
        checks.append(("qg12_replaces_skipped", sum(g["id"] == "QG-12" for g in rep["gates"]) == 1
                       and next(g for g in rep["gates"] if g["id"] == "QG-12")["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        gates_path, rubric_path = _fixture(Path(tmp))
        gates = json.loads(gates_path.read_text(encoding="utf-8"))
        gates["gates"][1]["status"] = "fail"
        gates["gates"][1]["routed_to"] = ["S3", "S4"]
        gates_path.write_text(json.dumps(gates), encoding="utf-8")
        rep, _ = run(gates_path, rubric_path)
        checks.append(("gate_fail_blocks", rep["status"] == "fail"
                       and any(r["target"] == "S3" for r in rep["routing"])))
    with tempfile.TemporaryDirectory() as tmp:
        gates_path, rubric_path = _fixture(Path(tmp))
        rubric = json.loads(rubric_path.read_text(encoding="utf-8"))
        rubric["sections"]["S01"]["scores"]["terminology"] = 2
        rubric_path.write_text(json.dumps(rubric), encoding="utf-8")
        rep, _ = run(gates_path, rubric_path)
        checks.append(("rubric_low_chapter", rep["qg12"]["status"] == "fail"))
    with tempfile.TemporaryDirectory() as tmp:
        gates_path, rubric_path = _fixture(Path(tmp))
        gates = json.loads(gates_path.read_text(encoding="utf-8"))
        gates["gates"][0]["measured"] = ""
        gates_path.write_text(json.dumps(gates), encoding="utf-8")
        _, errs = run(gates_path, rubric_path)
        checks.append(("pass_without_measure", any(e["code"] == "E-NOMEASURE" for e in errs)))
    with tempfile.TemporaryDirectory() as tmp:
        gates_path, rubric_path = _fixture(Path(tmp))
        rubric_path.write_text(json.dumps({"sections": {}}), encoding="utf-8")
        _, errs = run(gates_path, rubric_path)
        checks.append(("empty_rubric", any(e["code"] == "E-RUBRIC" for e in errs)))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tổng hợp QA report của Reviewer")
    parser.add_argument("--gates")
    parser.add_argument("--rubric")
    parser.add_argument("--run-id")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.gates or not args.rubric:
        parser.error("cần --gates và --rubric hoặc --self-test")
    try:
        report, errors = run(Path(args.gates), Path(args.rubric), args.run_id)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"tool": "build_qa_report", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if errors:
        report["input_errors"] = errors
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" and not errors else 1


if __name__ == "__main__":
    sys.exit(main())
