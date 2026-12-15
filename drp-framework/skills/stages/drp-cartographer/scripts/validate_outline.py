#!/usr/bin/env python3
"""validate_outline.py - drp-cartographer

Kiểm outline.md theo R-S1-02..R-S1-05: trường bắt buộc, DAG, thứ tự topo,
số section, phủ in_scope, structural_sources.

Chạy:
  python validate_outline.py --outline outline.md --config config.resolved.yaml
  python validate_outline.py --self-test

Exit: 0 pass, 1 fail, 2 error.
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

SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)\s*[—–-]\s*(.+)$")
FIELD_RE = re.compile(r"^-\s*([a-z_]+):\s*(.*)$")
URL_RE = re.compile(r"https?://[^\s,\)\]]+")
MEASURABLE_VERBS = ("giải thích", "so sánh", "tính", "mô tả", "phân tích", "trình bày",
                    "áp dụng", "thiết kế", "đánh giá", "chứng minh", "liệt kê", "xác định")
SECTION_KINDS = {"concept", "mechanism", "measurement", "diagnosis", "tradeoff", "api"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def parse_outline(text: str) -> list[dict]:
    sections: list[dict] = []
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            current = {"id": match.group(1), "title": match.group(2).strip(), "objective": "",
                       "prerequisites": [], "maps_to": "", "structural_sources": [],
                       "kind": "", "central_question": "", "thesis": "", "argument_steps": ""}
            sections.append(current)
            continue
        if current:
            field = FIELD_RE.match(line.strip())
            if field:
                key, value = field.group(1), field.group(2).strip()
                if key == "objective":
                    current["objective"] = value
                elif key == "prerequisites":
                    current["prerequisites"] = re.findall(r"S\d{2}[a-z]?", value)
                elif key == "maps_to":
                    current["maps_to"] = value.strip('"').strip()
                elif key == "structural_sources":
                    current["structural_sources"] = URL_RE.findall(value)
                elif key in ("kind", "central_question", "thesis", "argument_steps"):
                    current[key] = value
    return sections


def has_cycle(graph: dict[str, list[str]]) -> bool:
    color = {node: 0 for node in graph}

    def dfs(node: str) -> bool:
        color[node] = 1
        for nxt in graph.get(node, []):
            if nxt not in graph:
                continue
            if color[nxt] == 1:
                return True
            if color[nxt] == 0 and dfs(nxt):
                return True
        color[node] = 2
        return False

    return any(color[node] == 0 and dfs(node) for node in graph)


def run(outline_path: Path, config_path: Path | None = None) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    sections = parse_outline(outline_path.read_text(encoding="utf-8"))
    params: dict = {}
    if config_path and config_path.exists() and yaml is not None:
        params = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})

    if not sections:
        errors.append(_err("R-S1-01", "Outline không có section", str(outline_path)))
    ids = [s["id"] for s in sections]
    for sid in {x for x in ids if ids.count(x) > 1}:
        errors.append(_err("R-S1-03", f"Trùng section id {sid}", sid))

    section_range = params.get("max_sections")
    if section_range and not (section_range[0] <= len(sections) <= section_range[1]):
        errors.append(_err("R-S1-02", f"{len(sections)} section ngoài {section_range}", "outline"))

    for section in sections:
        loc = section["id"]
        if not section["title"]:
            errors.append(_err("R-S1-03", "Thiếu title", loc))
        if not section["objective"]:
            errors.append(_err("R-S1-03", "Thiếu objective", loc))
        else:
            if section["objective"].count(".") > 1:
                warnings.append(_warn("W-OBJECTIVE", "Objective nên là một câu", loc))
            if not section["objective"].lower().startswith(MEASURABLE_VERBS):
                warnings.append(_warn("W-VERB", "Objective nên mở đầu bằng động từ đo được", loc))
        if not section["maps_to"]:
            errors.append(_err("R-S1-05", "Thiếu maps_to", loc))
        if not section["structural_sources"]:
            errors.append(_err("R-S1-03", "Thiếu structural_sources (>= 1 URL)", loc))
        depth = int(params.get("depth_level", 1))
        if section["kind"] and section["kind"] not in SECTION_KINDS:
            errors.append(_err("R-S1-07", f"kind không hợp lệ: {section['kind']!r}", loc))
        if not section["kind"] and depth >= 2:
            warnings.append(_warn("W-SPINE", "Thiếu kind; mặc định concept", loc))
        question = section["central_question"]
        if question:
            if not question.rstrip().endswith("?"):
                errors.append(_err("R-S1-07", "central_question phải là một câu hỏi", loc))
        elif depth >= 2:
            warnings.append(_warn("W-SPINE", "Thiếu central_question", loc))
        if section["thesis"]:
            if len(section["thesis"].split()) < 5:
                errors.append(_err("R-S1-07", "thesis quá ngắn (cần >= 5 từ)", loc))
        elif depth >= 3:
            warnings.append(_warn("W-SPINE", "Thiếu thesis", loc))
        steps = [s.strip() for s in section["argument_steps"].split("->") if s.strip()]
        if steps:
            if len(steps) < 3:
                errors.append(_err("R-S1-07", f"argument_steps có {len(steps)} bước (cần >= 3)", loc))
            for i, step in enumerate(steps):
                if not step.rstrip().endswith("?") and not re.search(r"C-S\d{2}[a-z]?-\d{3}", step):
                    errors.append(_err("R-S1-07", f"Bước {i + 1} không là câu hỏi hoặc claim id: {step!r}", loc))
                if i and step.lower() == steps[i - 1].lower():
                    warnings.append(_warn("W-SPINE", f"Hai bước trùng nhau liên tiếp: {step!r}", loc))
        elif depth >= 3:
            warnings.append(_warn("W-SPINE", "Thiếu argument_steps", loc))

    graph = {s["id"]: s["prerequisites"] for s in sections}
    if has_cycle(graph):
        errors.append(_err("R-S1-04", "Đồ thị tiền đề có chu trình", "outline"))
    order = {s["id"]: i for i, s in enumerate(sections)}
    for section in sections:
        for pre in section["prerequisites"]:
            if pre not in order:
                errors.append(_err("R-S1-04", f"Tiền đề {pre} không tồn tại", section["id"]))
            elif order[pre] > order[section["id"]]:
                errors.append(_err("R-S1-04", f"Tiền đề {pre} đứng sau {section['id']}", section["id"]))

    in_scope = params.get("in_scope") or []
    mapped = {" ".join(s["maps_to"].lower().split()) for s in sections}
    for item in in_scope:
        if " ".join(str(item).lower().split()) not in mapped:
            errors.append(_err("R-S1-05", f"in_scope {item!r} chưa được ánh xạ", "outline"))

    return {
        "tool": "validate_outline", "skill": "drp-cartographer",
        "status": "pass" if not errors else "fail",
        "checked": {"sections": len(sections), "in_scope_items": len(in_scope),
                    "structural_sources": sum(len(s["structural_sources"]) for s in sections)},
        "errors": errors, "warnings": warnings,
    }


def _fixture(tmp: Path, outline: str, in_scope=("Alpha", "Beta"), max_sections=(1, 8),
             depth: int = 1) -> tuple[Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    (tmp / "outline.md").write_text(outline, encoding="utf-8")
    (tmp / "config.resolved.yaml").write_text(
        yaml.safe_dump({"params": {"in_scope": list(in_scope), "max_sections": list(max_sections),
                                  "depth_level": depth}},
                       allow_unicode=True), encoding="utf-8")
    return tmp / "outline.md", tmp / "config.resolved.yaml"


VALID = """## S01 — Alpha
- objective: Giải thích được Alpha.
- prerequisites: []
- maps_to: "Alpha"
- structural_sources: [https://example.org/a]
- kind: concept
- central_question: Vì sao Alpha cần ba bước?
- thesis: Ba bước tách được ba câu hỏi khác nhau.
- argument_steps: vì sao Alpha cần ba bước? -> điều gì xảy ra nếu gộp? -> bước ba làm gì?

## S02 — Beta
- objective: So sánh được Beta với Alpha.
- prerequisites: [S01]
- maps_to: "Beta"
- structural_sources: [https://example.org/a]
- kind: mechanism
- central_question: Beta khác Alpha ở đâu?
- thesis: Beta thêm một bước kiểm tra.
- argument_steps: Beta khác Alpha ở đâu? -> bước kiểm tra làm gì? -> khi nào nên dùng Beta?
"""


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID))
        checks.append(("valid_outline", rep["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID.replace("prerequisites: [S01]", "prerequisites: [S02]")))
        checks.append(("cycle_detected", any(e["code"] == "R-S1-04" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID.replace("- objective: Giải thích được Alpha.\n", "")))
        checks.append(("missing_objective", any(e["code"] == "R-S1-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID, in_scope=("Alpha", "Beta", "Gamma")))
        checks.append(("unmapped_scope", any(e["code"] == "R-S1-05" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID, max_sections=(5, 8)))
        checks.append(("section_count_range", any(e["code"] == "R-S1-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID.replace("- structural_sources: [https://example.org/a]\n", "",
                                                  1)))
        checks.append(("missing_structural_source", any(e["code"] == "R-S1-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID.replace("- kind: concept", "- kind: nonsense")))
        checks.append(("invalid_kind", any(e["code"] == "R-S1-07" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), VALID.replace(
            "vì sao Alpha cần ba bước? -> điều gì xảy ra nếu gộp? -> bước ba làm gì?",
            "vì sao Alpha cần ba bước? -> bước ba làm gì?")))
        checks.append(("short_argument", any(e["code"] == "R-S1-07" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        outline = "\n".join(line for line in VALID.splitlines()
                            if not line.startswith(("- kind", "- central_question", "- thesis", "- argument_steps")))
        rep = run(*_fixture(Path(tmp), outline, depth=4))
        checks.append(("missing_spine_warning", any(w["code"] == "W-SPINE" for w in rep["warnings"])))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm outline DRP")
    parser.add_argument("--outline")
    parser.add_argument("--config")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.outline:
        parser.error("cần --outline hoặc --self-test")
    try:
        report = run(Path(args.outline), Path(args.config) if args.config else None)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "validate_outline", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
