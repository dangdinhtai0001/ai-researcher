#!/usr/bin/env python3
"""assemble_report.py - drp-assembler

Hợp nhất các chương theo outline thành tài liệu hoàn chỉnh: front matter, lộ trình học,
glossary, nguồn, full.md và manifest. Không sửa nội dung chương.

Chạy:
  python assemble_report.py --run-dir research/<run_id> [--version 1.0.0] [--date 2026-12-15]
  python assemble_report.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import date, datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)\s*[—–-]\s*(.+)$")
FIELD_RE = re.compile(r"^-\s*([a-z_]+):\s*(.*)$")
DISCLAIMER_TOPICS = ("pháp lý", "y tế", "tài chính", "legal", "medical", "financial")


def words(text: str) -> int:
    """Quy ước đếm từ theo DRP-SPEC-001 Phụ lục H: bỏ front matter, code block, heading, citation."""
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"^#{1,6}\s+.*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"\[C-S\d{2}[a-z]?-\d{3}\]", " ", text)
    return len(re.findall(r"\S+", text))


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def parse_outline(text: str) -> list[dict]:
    sections: list[dict] = []
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            current = {"id": match.group(1), "title": match.group(2).strip(), "prerequisites": []}
            sections.append(current)
            continue
        if current:
            field = FIELD_RE.match(line.strip())
            if field and field.group(1) == "prerequisites":
                current["prerequisites"] = re.findall(r"S\d{2}[a-z]?", field.group(2))
    return sections


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def run(run_dir: Path, version: str = "1.0.0", doc_date: str | None = None) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    doc_date = doc_date or date.today().isoformat()
    config = {}
    config_path = run_dir / "config.resolved.yaml"
    if config_path.exists():
        config = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})
    outline_path = run_dir / "outline.md"
    sections = parse_outline(outline_path.read_text(encoding="utf-8")) if outline_path.exists() else []
    if not sections:
        errors.append(_err("E-OUTLINE", "Không có section trong outline.md", "outline.md"))

    report_dir = run_dir / "report"
    chapters: dict[str, Path] = {}
    for section in sections:
        matches = sorted(p for p in report_dir.glob(f"{section['id']}-*.md")
                         if p.name not in {"98-glossary.md", "99-sources.md"})
        if not matches:
            errors.append(_err("E-MISSING", f"Thiếu chương cho {section['id']}", section["id"]))
        elif len(matches) > 1:
            errors.append(_err("E-DUPLICATE", f"Nhiều chương cho {section['id']}: {[m.name for m in matches]}",
                               section["id"]))
        else:
            chapters[section["id"]] = matches[0]
    if errors:
        return _report(errors, warnings, 0)

    glossary_path = run_dir / "glossary.yaml"
    glossary = (yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}).get("glossary", []) \
        if glossary_path.exists() else []
    sources = []
    sources_path = run_dir / "sources.jsonl"
    if sources_path.exists():
        for line in sources_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                sources.append(json.loads(line))

    topic = config.get("topic", run_dir.name)
    in_scope = ", ".join(config.get("in_scope") or []) or "(Cartographer đề xuất)"
    out_scope = ", ".join(config.get("out_of_scope") or []) or "—"
    front = [
        f"# {topic}", "",
        f"- **Run:** `{run_dir.name}`",
        f"- **Phiên bản:** {version}",
        f"- **Ngày:** {doc_date}",
        f"- **Mục tiêu:** {config.get('goal', '')}",
        f"- **Người học:** {config.get('learner_level', '')}",
        f"- **Trong phạm vi:** {in_scope}",
        f"- **Ngoài phạm vi:** {out_scope}",
        "",
        "## Cách đọc tài liệu",
        "Đọc theo thứ tự ở bảng lộ trình học. Mỗi chương gồm mục tiêu, tiền đề, trực giác, cơ chế, "
        "ví dụ, sai lầm thường gặp, tự kiểm tra và đọc thêm. Citation dạng `[C-Sxx-nnn]` trỏ tới claim "
        "trong hệ thống bằng chứng của run.",
    ]
    if any(k in topic.lower() or k in in_scope.lower() for k in DISCLAIMER_TOPICS):
        front += ["", "> **Lưu ý:** Tài liệu này không thay thế tư vấn chuyên môn."]
    limitation_path = run_dir / "qa" / "limitations.md"
    if limitation_path.exists():
        front += ["", "## Báo cáo hạn chế", limitation_path.read_text(encoding="utf-8").strip()]

    path_table = ["## Lộ trình học", "", "| # | Chương | Tiền đề | Thời gian đọc |", "|---|---|---|---|"]
    for idx, section in enumerate(sections, 1):
        chapter_words = words(chapters[section["id"]].read_text(encoding="utf-8"))
        minutes = max(1, round(chapter_words / 200))
        prereq = ", ".join(section["prerequisites"]) or "—"
        path_table.append(f"| {idx} | {section['id']} — {section['title']} | {prereq} | ~{minutes} phút |")

    glossary_md = ["## Glossary", "", "| Thuật ngữ | VI | Định nghĩa | Chương |", "|---|---|---|---|"]
    for entry in sorted(glossary, key=lambda e: str(e.get("term", "")).lower()):
        glossary_md.append(f"| {entry.get('term', '')} | {entry.get('term_vi', '')} | "
                           f"{entry.get('definition') or '*(chưa có định nghĩa)*'} | {entry.get('introduced_in', '')} |")

    sources_md = ["## Nguồn", ""]
    for tier in ("T1", "T2", "T3", "T4"):
        rows = [s for s in sources if s.get("tier") == tier]
        if rows:
            sources_md.append(f"### {tier}")
            for src in sorted(rows, key=lambda s: s.get("url", "")):
                sources_md.append(f"- {src.get('url')} — truy cập {str(src.get('accessed_at', ''))[:10]}")
            sources_md.append("")

    chapter_texts = [(section["id"], chapters[section["id"]].read_text(encoding="utf-8"))
                     for section in sections]
    full = "\n\n".join(["\n".join(front), "\n".join(path_table)]
                       + [text for _, text in chapter_texts]
                       + ["\n".join(glossary_md), "\n".join(sources_md)])
    for sid, text in chapter_texts:
        if text not in full:
            errors.append(_err("E-CONTENT", f"Nội dung {sid} bị thay đổi khi ghép", sid))
    if errors:
        return _report(errors, warnings, len(chapters))

    (report_dir / "00-front-matter.md").write_text("\n".join(front) + "\n", encoding="utf-8")
    (report_dir / "98-glossary.md").write_text("\n".join(glossary_md) + "\n", encoding="utf-8")
    (report_dir / "99-sources.md").write_text("\n".join(sources_md) + "\n", encoding="utf-8")
    (report_dir / "full.md").write_text(full + "\n", encoding="utf-8")

    manifest = {
        "run_id": run_dir.name,
        "version": version,
        "assembled_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "order": [s["id"] for s in sections],
        "chapters": [{"section": sid, "file": str(chapters[sid].relative_to(run_dir)), "sha256": sha256(text)}
                     for sid, text in chapter_texts],
        "glossary_entries": len(glossary),
        "sources": len(sources),
        "limitation_report": limitation_path.exists(),
        "warnings": [w["message"] for w in warnings],
    }
    (report_dir / "assembly.manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    report = _report(errors, warnings, len(chapters))
    report["manifest"] = manifest
    return report


def _report(errors, warnings, chapter_count):
    return {"tool": "assemble_report", "skill": "drp-assembler",
            "status": "pass" if not errors else "fail",
            "checked": {"chapters": chapter_count},
            "errors": errors, "warnings": warnings}


def _fixture(tmp: Path) -> Path:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    run_dir = tmp / "20261215-demo"
    (run_dir / "report").mkdir(parents=True)
    (run_dir / "qa").mkdir()
    (run_dir / "outline.md").write_text(
        "## S01 — Alpha\n- prerequisites: []\n\n## S02 — Beta\n- prerequisites: [S01]\n", encoding="utf-8")
    (run_dir / "config.resolved.yaml").write_text(yaml.safe_dump({"params": {
        "topic": "Demo", "goal": "understand", "learner_level": "novice",
        "in_scope": ["Alpha", "Beta"], "out_of_scope": []}}, allow_unicode=True), encoding="utf-8")
    (run_dir / "report" / "S01-alpha.md").write_text("# S01 Alpha\n\nNội dung A [C-S01-001].\n", encoding="utf-8")
    (run_dir / "report" / "S02-beta.md").write_text("# S02 Beta\n\nNội dung B [C-S02-001].\n", encoding="utf-8")
    (run_dir / "glossary.yaml").write_text(yaml.safe_dump({"glossary": [
        {"term": "Alpha", "term_vi": "Alpha", "definition": "Khái niệm A.", "introduced_in": "S01"},
        {"term": "Beta", "term_vi": "Beta", "definition": None, "introduced_in": "S02"}]},
        allow_unicode=True), encoding="utf-8")
    sources = [
        {"source_id": "S-0001", "url": "https://example.org/a", "tier": "T1", "accessed_at": "2026-12-15", "status": "active"},
        {"source_id": "S-0002", "url": "https://docs.example.net/b", "tier": "T2", "accessed_at": "2026-12-15", "status": "active"},
    ]
    (run_dir / "sources.jsonl").write_text("\n".join(json.dumps(s) for s in sources) + "\n", encoding="utf-8")
    return run_dir


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = _fixture(Path(tmp))
        rep = run(run_dir, "1.0.0", "2026-12-15")
        full = (run_dir / "report" / "full.md").read_text(encoding="utf-8")
        checks.append(("valid_assembly", rep["status"] == "pass" and len(rep["manifest"]["chapters"]) == 2))
        checks.append(("chapter_content_preserved", "Nội dung A [C-S01-001]." in full))
        checks.append(("outline_order", full.index("S01 Alpha") < full.index("S02 Beta")))
        checks.append(("glossary_rendered", "## Glossary" in full and "*(chưa có định nghĩa)*" in full))
        checks.append(("sources_rendered", "https://example.org/a" in full))
        checks.append(("manifest_written", (run_dir / "report" / "assembly.manifest.json").exists()))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = _fixture(Path(tmp))
        (run_dir / "report" / "S02-beta.md").unlink()
        rep = run(run_dir)
        checks.append(("missing_chapter", rep["status"] == "fail"))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = _fixture(Path(tmp))
        (run_dir / "report" / "S01-dup.md").write_text("dup", encoding="utf-8")
        rep = run(run_dir)
        checks.append(("duplicate_chapter", rep["status"] == "fail"))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = _fixture(Path(tmp))
        (run_dir / "qa" / "limitations.md").write_text("Thiếu bằng chứng ở S02.", encoding="utf-8")
        rep = run(run_dir)
        full = (run_dir / "report" / "full.md").read_text(encoding="utf-8")
        checks.append(("limitation_report", rep["status"] == "pass" and "Báo cáo hạn chế" in full))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Hợp nhất tài liệu DRP (S5A)")
    parser.add_argument("--run-dir")
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--date")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.run_dir:
        parser.error("cần --run-dir hoặc --self-test")
    try:
        report = run(Path(args.run_dir), args.version, args.date)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "assemble_report", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
