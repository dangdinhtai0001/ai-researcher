#!/usr/bin/env python3
"""validate_plan.py - drp-planner

Kiểm plan.yaml theo R-S2-01..R-S2-04 và C-01/C-06/C-07: số câu hỏi, độ phủ loại,
task id, ngân sách <= 80%, glossary seed, output contract.

Chạy:
  python validate_plan.py --plan plan.yaml --config config.resolved.yaml --outline outline.md
  python validate_plan.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

TASK_RE = re.compile(r"^TASK-S03-\d{3}$")
SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)", re.MULTILINE)
TYPES = {"definition", "mechanism", "example", "tradeoff", "pitfall",
         "history", "comparison", "open_problem"}
MANDATORY_TYPES = {1: 2, 2: 4, 3: 5, 4: 8}


def mandatory_types(depth: int, goal: str) -> int:
    """Số loại câu hỏi bắt buộc theo DRP-SPEC-001 §3.2 + §3.6."""
    count = MANDATORY_TYPES.get(max(1, min(4, depth)), 2)
    if goal == "design" and depth == 2:
        count = 5
    return count


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def run(plan_path: Path, config_path: Path | None = None,
        outline_path: Path | None = None) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    raw = yaml.safe_load(plan_path.read_text(encoding="utf-8")) or {}
    plan = raw.get("plan", raw) if isinstance(raw, dict) else {}
    params: dict = {}
    if config_path and config_path.exists():
        params = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})
    outline_ids = SECTION_RE.findall(outline_path.read_text(encoding="utf-8")) if outline_path else []

    sections = plan.get("sections")
    if not isinstance(sections, list) or not sections:
        errors.append(_err("E-STRUCTURE", "plan.sections phải là list không rỗng", "plan"))
        sections = []

    q_range = params.get("research_questions_per_section", [0, 9999])
    depth = int(params.get("depth_level", 1))
    budget = params.get("budget") or {}
    max_searches = int(budget.get("max_searches", 0))
    max_fetches = int(budget.get("max_fetches", 0))
    task_ids: list[str] = []
    total_searches = 0
    total_fetches = 0

    for idx, section in enumerate(sections, 1):
        loc = f"sections[{idx}]"
        sid = section.get("section_id")
        if not sid:
            errors.append(_err("R-S2-01", "Thiếu section_id", loc))
        elif outline_ids and sid not in outline_ids:
            errors.append(_err("R-S1-05", f"{sid} không có trong outline", loc))

        questions = section.get("questions") or []
        if not (q_range[0] <= len(questions) <= q_range[1]):
            errors.append(_err("R-S2-01", f"{len(questions)} câu hỏi ngoài {q_range}", loc))
        qids = [q.get("id") for q in questions]
        if len(qids) != len(set(qids)):
            errors.append(_err("R-S2-01", "Trùng question id", loc))
        types = {q.get("type") for q in questions}
        required = mandatory_types(depth, params.get("goal", "understand"))
        if len(types & TYPES) < required:
            errors.append(_err("R-S2-02",
                               f"Chỉ phủ {len(types & TYPES)} loại câu hỏi (< {required} loại bắt buộc)", loc))

        key_questions = section.get("key_questions") or []
        if not key_questions:
            warnings.append(_warn("W-KEY", "Chưa đánh dấu key question", loc))
        if not set(key_questions) <= set(qids):
            errors.append(_err("R-S2-02", "key_questions chứa id không tồn tại", loc))

        task_id = section.get("task_id")
        if not TASK_RE.match(str(task_id)):
            errors.append(_err("OR-02", f"task_id không hợp lệ: {task_id!r}", loc))
        if task_id in task_ids:
            errors.append(_err("OR-02", f"Trùng task_id: {task_id}", loc))
        task_ids.append(task_id)

        constraints = section.get("constraints") or {}
        sources_min = int(constraints.get("sources_per_section_min", 0))
        per_claim = int(constraints.get("min_sources_per_claim", params.get("min_sources_per_claim", 1)))
        if sources_min < per_claim:
            errors.append(_err("C-01", f"{sources_min} nguồn/section < {per_claim} nguồn/claim", loc))

        section_budget = section.get("budget") or {}
        total_searches += int(section_budget.get("searches", 0))
        total_fetches += int(section_budget.get("fetches", 0))

        output = section.get("output") or {}
        if not output.get("notes_path") or not output.get("claims_path"):
            errors.append(_err("OR-03", "Thiếu notes_path/claims_path", loc))

    allocation = plan.get("budget_allocation") or {}
    if max_searches:
        cap = 0.8 * max_searches
        if total_searches > cap:
            errors.append(_err("R-S2-03", f"Tổng search {total_searches} > 80% ({cap:.1f})", "budget"))
        reserve = (allocation.get("reserve_gap_fill") or {}).get("searches")
        if reserve is not None and reserve < max_searches - total_searches:
            errors.append(_err("R-S2-03", f"Reserve {reserve} < phần còn lại {max_searches - total_searches}", "budget"))
    if max_fetches:
        cap = 0.8 * max_fetches
        if total_fetches > cap:
            errors.append(_err("C-06", f"Tổng fetch {total_fetches} > 80% ({cap:.1f})", "budget"))

    terms: set[str] = set()
    for idx, entry in enumerate(plan.get("glossary_seed") or [], 1):
        loc = f"glossary_seed[{idx}]"
        term = str(entry.get("term") or "").strip()
        if not term:
            errors.append(_err("R-S2-04", "Thiếu term", loc))
            continue
        if term.lower() in terms:
            errors.append(_err("R-S2-04", f"Trùng thuật ngữ {term}", loc))
        terms.add(term.lower())
        if outline_ids and entry.get("introduced_in") not in outline_ids:
            errors.append(_err("R-S2-04", f"introduced_in {entry.get('introduced_in')!r} không có trong outline", loc))
        if not entry.get("short_definition"):
            warnings.append(_warn("W-DEF", f"{term} chưa có định nghĩa ngắn", loc))

    return {
        "tool": "validate_plan", "skill": "drp-planner",
        "status": "pass" if not errors else "fail",
        "checked": {"sections": len(sections), "tasks": len(task_ids),
                    "searches_allocated": total_searches, "fetches_allocated": total_fetches,
                    "glossary_terms": len(terms)},
        "errors": errors, "warnings": warnings,
    }


def _fixture(tmp: Path) -> tuple[Path, Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    (tmp / "outline.md").write_text("## S01 — Alpha\n- objective: Giải thích Alpha.\n", encoding="utf-8")
    config = {"params": {"depth_level": 2, "goal": "understand",
                         "research_questions_per_section": [4, 5],
                         "min_sources_per_claim": 2,
                         "budget": {"max_searches": 160, "max_fetches": 130}}}
    (tmp / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    plan = {
        "plan": {"run_id": "20261215-demo", "version": 1, "depth_level": 2,
                 "budget_allocation": {"sections_total": {"searches": 10, "fetches": 10},
                                       "reserve_gap_fill": {"searches": 150, "fetches": 120}},
                 "glossary_seed": [{"term": "Alpha", "term_vi": "Alpha", "short_definition": "Khái niệm A.",
                                    "introduced_in": "S01", "provisional": True}],
                 "sections": [{
                     "section_id": "S01", "task_id": "TASK-S03-001",
                     "questions": [
                         {"id": "Q-S01-01", "type": "definition", "question": "Alpha là gì?"},
                         {"id": "Q-S01-02", "type": "mechanism", "question": "Alpha hoạt động thế nào?"},
                         {"id": "Q-S01-03", "type": "example", "question": "Ví dụ Alpha?"},
                         {"id": "Q-S01-04", "type": "pitfall", "question": "Sai lầm thường gặp với Alpha?"},
                     ],
                     "key_questions": ["Q-S01-01"],
                     "constraints": {"sources_per_section_min": 4, "min_sources_per_claim": 2},
                     "budget": {"searches": 10, "fetches": 10},
                     "output": {"notes_path": "notes/S01.md", "claims_path": "notes/S01.claims.jsonl"},
                 }]},
    }
    (tmp / "plan.yaml").write_text(yaml.safe_dump(plan, allow_unicode=True), encoding="utf-8")
    return tmp / "plan.yaml", tmp / "config.resolved.yaml", tmp / "outline.md"


def _mutate(tmp: Path, fn) -> tuple[Path, Path, Path]:
    paths = _fixture(tmp)
    data = yaml.safe_load(paths[0].read_text(encoding="utf-8"))
    fn(data)
    paths[0].write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return paths


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        checks.append(("valid_plan", run(*_fixture(Path(tmp)))["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_mutate(Path(tmp), lambda d: d["plan"]["sections"][0]["questions"].pop()))
        checks.append(("question_count", any(e["code"] == "R-S2-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        def no_tradeoff(d):
            d["plan"]["sections"][0]["questions"] = [
                {"id": "Q1", "type": "definition", "question": "?"},
                {"id": "Q2", "type": "mechanism", "question": "?"},
                {"id": "Q3", "type": "example", "question": "?"},
            ]
        rep = run(*_mutate(Path(tmp), no_tradeoff))
        config = yaml.safe_load((Path(tmp) / "config.resolved.yaml").read_text(encoding="utf-8"))
        config["params"]["depth_level"] = 3
        (Path(tmp) / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
        rep = run(Path(tmp) / "plan.yaml", Path(tmp) / "config.resolved.yaml", Path(tmp) / "outline.md")
        checks.append(("mandatory_types_depth3", any(e["code"] == "R-S2-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        def overspend(d):
            d["plan"]["sections"][0]["budget"]["searches"] = 140
        rep = run(*_mutate(Path(tmp), overspend))
        checks.append(("budget_80pct", any(e["code"] == "R-S2-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        def bad_task(d):
            d["plan"]["sections"][0]["task_id"] = "TASK-BAD"
        rep = run(*_mutate(Path(tmp), bad_task))
        checks.append(("task_id_format", any(e["code"] == "OR-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        def bad_term(d):
            d["plan"]["glossary_seed"][0]["introduced_in"] = "S99"
        rep = run(*_mutate(Path(tmp), bad_term))
        checks.append(("glossary_section", any(e["code"] == "R-S2-04" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        def bad_section(d):
            d["plan"]["sections"][0]["section_id"] = "S99"
        rep = run(*_mutate(Path(tmp), bad_section))
        checks.append(("section_not_in_outline", any(e["code"] == "R-S1-05" for e in rep["errors"])))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm plan.yaml của DRP")
    parser.add_argument("--plan")
    parser.add_argument("--config")
    parser.add_argument("--outline")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.plan:
        parser.error("cần --plan hoặc --self-test")
    try:
        report = run(Path(args.plan), Path(args.config) if args.config else None,
                     Path(args.outline) if args.outline else None)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "validate_plan", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
