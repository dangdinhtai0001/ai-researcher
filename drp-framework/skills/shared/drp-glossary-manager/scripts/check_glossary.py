#!/usr/bin/env python3
"""check_glossary.py - drp-glossary-manager

Kiểm tra glossary.yaml: cấu trúc, trùng thuật ngữ/alias, định nghĩa thiếu,
introduced_in/chapters_using có trong outline, forward reference, thuật ngữ in đậm
không có mục glossary.

Chạy:
  python check_glossary.py --glossary glossary.yaml --outline outline.md --report-dir report/
  python check_glossary.py --self-test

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

BOLD_RE = re.compile(r"\*\*([^*\n]{2,})\*\*")
SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)", re.MULTILINE)


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def section_order(outline_text: str) -> dict[str, int]:
    return {sid: i for i, sid in enumerate(SECTION_RE.findall(outline_text))}


def run(glossary_path: Path, outline_path: Path, report_dir: Path | None = None):
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
    entries = data.get("glossary")
    if not isinstance(entries, list):
        return {"tool": "check_glossary", "skill": "drp-glossary-manager", "status": "fail",
                "checked": {"terms": 0}, "errors": [_err("E-STRUCTURE", "glossary phải là list", str(glossary_path))],
                "warnings": []}
    order = section_order(outline_path.read_text(encoding="utf-8"))

    terms: dict[str, str] = {}
    aliases: dict[str, str] = {}
    for idx, entry in enumerate(entries, 1):
        loc = f"glossary[{idx}]"
        if not isinstance(entry, dict):
            errors.append(_err("E-ENTRY", "Mục glossary phải là object", loc))
            continue
        term = str(entry.get("term") or "").strip()
        if not term:
            errors.append(_err("E-TERM", "Thiếu term", loc))
            continue
        key = term.lower()
        if key in terms:
            errors.append(_err("E-DUP-TERM", f"Trùng thuật ngữ {term!r} (đã có ở {terms[key]})", loc))
        terms[key] = loc
        for alias in [term] + list(entry.get("aliases") or []):
            akey = str(alias).strip().lower()
            if not akey:
                continue
            if akey in aliases and aliases[akey] != loc:
                errors.append(_err("E-DUP-ALIAS", f"Alias {alias!r} đã thuộc {aliases[akey]}", loc))
            aliases[akey] = loc

        if not entry.get("definition"):
            if entry.get("status") == "verified":
                errors.append(_err("E-DEFINITION", "status verified nhưng thiếu definition", loc))
            else:
                warnings.append(_warn("W-PENDING", f"{term} chưa có định nghĩa (status={entry.get('status')})", loc))

        intro = entry.get("introduced_in")
        if intro not in order:
            errors.append(_err("E-INTRO", f"introduced_in {intro!r} không có trong outline", loc))
        for chapter in entry.get("chapters_using") or []:
            if chapter not in order:
                errors.append(_err("E-CHAPTER", f"chapters_using {chapter!r} không có trong outline", loc))
            elif intro in order and order[chapter] < order[intro]:
                errors.append(_err("E-FORWARD", f"{term} dùng ở {chapter} trước chương định nghĩa {intro}", loc))

    known = set(aliases)
    if report_dir and report_dir.exists():
        for path in sorted(report_dir.glob("S*.md")):
            text = path.read_text(encoding="utf-8")
            for match in BOLD_RE.finditer(text):
                term = match.group(1).strip().lower()
                if term not in known:
                    warnings.append(_warn("W-BOLD-UNKNOWN", f"Thuật ngữ in đậm {match.group(1)!r} không có trong glossary",
                                          f"{path.name}:{text[:match.start()].count(chr(10)) + 1}"))

    report = {
        "tool": "check_glossary",
        "skill": "drp-glossary-manager",
        "status": "pass" if not errors else "fail",
        "checked": {"terms": len(entries), "aliases": len(aliases), "outline_sections": len(order)},
        "errors": errors,
        "warnings": warnings,
    }
    return report


def _fixture(tmp: Path, glossary: dict) -> tuple[Path, Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    (tmp / "report").mkdir()
    (tmp / "outline.md").write_text(
        "## S01 — Alpha\n- prerequisites: []\n\n## S02 — Beta\n- prerequisites: [S01]\n", encoding="utf-8")
    (tmp / "report" / "S01-alpha.md").write_text("# S01\n\n**Alpha** là khái niệm.\n", encoding="utf-8")
    (tmp / "glossary.yaml").write_text(yaml.safe_dump(glossary, allow_unicode=True), encoding="utf-8")
    return tmp / "glossary.yaml", tmp / "outline.md", tmp / "report"


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    base = {"glossary": [
        {"term": "Alpha", "aliases": ["alpha"], "definition": "Khái niệm A.", "introduced_in": "S01",
         "chapters_using": ["S01"], "status": "verified"},
        {"term": "Beta", "aliases": [], "definition": "Khái niệm B.", "introduced_in": "S02",
         "chapters_using": ["S02"], "status": "verified"},
    ]}

    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), base))
        checks.append(("valid_glossary", rep["status"] == "pass"))

    dup = {"glossary": base["glossary"] + [dict(base["glossary"][0])]}
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), dup))
        checks.append(("duplicate_term", any(e["code"] == "E-DUP-TERM" for e in rep["errors"])))

    bad = {"glossary": [{"term": "Gamma", "aliases": [], "definition": None, "introduced_in": "S01",
                         "chapters_using": ["S01"], "status": "verified"}]}
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), bad))
        checks.append(("verified_without_definition", any(e["code"] == "E-DEFINITION" for e in rep["errors"])))

    forward = {"glossary": [{"term": "Beta", "aliases": [], "definition": "B.", "introduced_in": "S02",
                             "chapters_using": ["S01"], "status": "verified"}]}
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), forward))
        checks.append(("forward_reference", any(e["code"] == "E-FORWARD" for e in rep["errors"])))

    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), base))
        checks.append(("unknown_bold_is_warning", not any(w["code"] == "W-BOLD-UNKNOWN" for w in rep["warnings"])))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm tra glossary DRP")
    parser.add_argument("--glossary")
    parser.add_argument("--outline")
    parser.add_argument("--report-dir")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.glossary or not args.outline:
        parser.error("cần --glossary và --outline hoặc --self-test")
    try:
        report = run(Path(args.glossary), Path(args.outline),
                     Path(args.report_dir) if args.report_dir else None)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "check_glossary", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
