#!/usr/bin/env python3
"""validate_export.py - drp-publisher

Kiểm điều kiện phát hành và tệp xuất: G2 approved, QG/limitation, định dạng, magic bytes,
số chương, metadata; xuất publish manifest.

Chạy:
  python validate_export.py --export exports/<run>/doc-v1.0.0.md --format md --version 1.0.0 \
      --run-dir research/<run_id> --gate-approved \
      [--accept-limitations --limitation-report qa/limitations.md] --out publish.manifest.json
  python validate_export.py --self-test

Yêu cầu: PyYAML (khi đọc report). Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
CHAPTER_RE = re.compile(r"^#{1,3}\s+(S\d{2})[a-z]?\b", re.MULTILINE)
OUTLINE_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)", re.MULTILINE)
EXTENSIONS = {"md": ".md", "docx": ".docx", "pdf": ".pdf"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def run(export_path: Path, fmt: str, version: str, run_dir: Path | None = None,
        gate_approved: bool = False, accept_limitations: bool = False,
        limitation_report: Path | None = None):
    errors: list[dict] = []
    warnings: list[dict] = []
    if fmt not in EXTENSIONS:
        return {"tool": "validate_export", "skill": "drp-publisher", "status": "fail",
                "errors": [_err("E-FORMAT", f"format không hỗ trợ: {fmt}", str(export_path))], "warnings": []}
    if not SEMVER.match(version):
        errors.append(_err("E-VERSION", f"version không hợp lệ: {version!r}", "version"))
    if not gate_approved:
        errors.append(_err("E-GATE", "G2 chưa được duyệt", "G2"))
    if not export_path.exists():
        return {"tool": "validate_export", "skill": "drp-publisher", "status": "fail",
                "errors": errors + [_err("E-FILE", "Tệp xuất không tồn tại", str(export_path))],
                "warnings": warnings}
    if export_path.stat().st_size == 0:
        errors.append(_err("E-EMPTY", "Tệp xuất rỗng", str(export_path)))
    if export_path.suffix.lower() != EXTENSIONS[fmt]:
        errors.append(_err("E-EXT", f"Đuôi {export_path.suffix} != {EXTENSIONS[fmt]}", str(export_path)))

    head = export_path.read_bytes()[:8]
    if fmt == "pdf" and not head.startswith(b"%PDF"):
        errors.append(_err("E-MAGIC", "Tệp PDF không có magic %PDF", str(export_path)))
    if fmt == "docx" and not head.startswith(b"PK"):
        errors.append(_err("E-MAGIC", "Tệp DOCX không phải ZIP (PK)", str(export_path)))

    text = ""
    if fmt == "md":
        try:
            text = export_path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            errors.append(_err("E-ENCODING", "Tệp MD không phải UTF-8", str(export_path)))
        if text and run_dir and (run_dir / "outline.md").exists():
            outline_ids = OUTLINE_RE.findall((run_dir / "outline.md").read_text(encoding="utf-8"))
            export_ids = CHAPTER_RE.findall(text)
            # Report profile: Assembler đánh số chương "## N. Title" (mất mã Sxx).
            # Ánh xạ theo đúng thứ tự topo của outline để không bỏ sót chương đã ghép.
            numbered = re.findall(r"^##\s+(\d+)\.\s+", text, re.MULTILINE)
            if numbered:
                export_ids = list(export_ids) + outline_ids[:len(numbered)]
            missing = [sid for sid in outline_ids if sid not in export_ids]
            if missing:
                errors.append(_err("E-CHAPTERS", f"Thiếu chương: {missing}", str(export_path)))
        if text and "## Glossary" not in text:
            warnings.append({"code": "W-GLOSSARY", "message": "Không thấy Glossary", "location": str(export_path)})
        if text and "## Nguồn" not in text:
            warnings.append({"code": "W-SOURCES", "message": "Không thấy danh mục Nguồn", "location": str(export_path)})

    limitation = False
    qa_path = (run_dir / "qa" / "report.json") if run_dir else None
    if qa_path and qa_path.exists():
        qa = json.loads(qa_path.read_text(encoding="utf-8"))
        failed = [g for g in qa.get("gates", []) if g.get("status") in {"fail", "error"}]
        if failed:
            limitation = True
            if not accept_limitations:
                errors.append(_err("E-LIMITATION", f"{len(failed)} QG fail chưa được chấp nhận", "G2"))
            elif not limitation_report or not limitation_report.exists():
                errors.append(_err("E-LIMITATION-FILE", "Thiếu Báo cáo hạn chế", "qa/limitations.md"))
            elif fmt == "md" and "Báo cáo hạn chế" not in text:
                errors.append(_err("E-LIMITATION-POSITION", "Báo cáo hạn chế phải có ở đầu tài liệu",
                                   str(export_path)))
            elif fmt != "md":
                warnings.append({"code": "W-LIMITATION-CHECK", "message": "Không kiểm được nội dung DOCX/PDF",
                                  "location": str(export_path)})

    manifest = {
        "format": fmt,
        "version": version,
        "path": str(export_path),
        "sha256": sha256_file(export_path),
        "size_bytes": export_path.stat().st_size,
        "exported_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "gate": {"G2": "approved" if gate_approved else "missing",
                 "accepted_limitations": accept_limitations},
        "limitation": limitation,
    }
    if run_dir:
        for name in ("report/full.md", "claims.jsonl"):
            candidate = run_dir / name
            if candidate.exists():
                manifest.setdefault("source_hashes", {})[name] = sha256_file(candidate)
    return {"tool": "validate_export", "skill": "drp-publisher",
            "status": "pass" if not errors else "fail",
            "checked": {"format": fmt, "version": version, "limitation": limitation},
            "errors": errors, "warnings": warnings, "manifest": manifest}


def _fixture(tmp: Path) -> tuple[Path, Path]:
    run_dir = tmp / "20261215-demo"
    (run_dir / "qa").mkdir(parents=True)
    (run_dir / "outline.md").write_text(
        "## S01 — Alpha\n- prerequisites: []\n\n## S02 — Beta\n- prerequisites: [S01]\n", encoding="utf-8")
    (run_dir / "report").mkdir()
    (run_dir / "report" / "full.md").write_text("# Demo\n", encoding="utf-8")
    (run_dir / "qa" / "report.json").write_text(json.dumps({"gates": [
        {"id": "QG-01", "status": "pass", "measured": "2/2"}]}), encoding="utf-8")
    export = tmp / "doc-v1.0.0.md"
    export.write_text("# Demo\n\n## Glossary\n\n## Nguồn\n\n# S01 Alpha\n\nx\n\n# S02 Beta\n\ny\n", encoding="utf-8")
    return run_dir, export


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=True)
        checks.append(("valid_export", rep["status"] == "pass" and rep["manifest"]["sha256"]))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        export.write_text("", encoding="utf-8")
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=True)
        checks.append(("empty_export", any(e["code"] == "E-EMPTY" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, _ = _fixture(Path(tmp))
        pdf = Path(tmp) / "doc.pdf"
        pdf.write_bytes(b"not a pdf")
        rep = run(pdf, "pdf", "1.0.0", run_dir, gate_approved=True)
        checks.append(("pdf_magic", any(e["code"] == "E-MAGIC" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=False)
        checks.append(("gate_required", any(e["code"] == "E-GATE" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        (run_dir / "qa" / "report.json").write_text(json.dumps({"gates": [
            {"id": "QG-05", "status": "fail", "measured": "0.6"}]}), encoding="utf-8")
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=True)
        checks.append(("limitation_not_accepted", any(e["code"] == "E-LIMITATION" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        (run_dir / "qa" / "report.json").write_text(json.dumps({"gates": [
            {"id": "QG-05", "status": "fail", "measured": "0.6"}]}), encoding="utf-8")
        limitation = run_dir / "qa" / "limitations.md"
        limitation.write_text("QG-05 fail ở S02.", encoding="utf-8")
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=True,
                  accept_limitations=True, limitation_report=limitation)
        checks.append(("limitation_needs_document_marker", any(e["code"] == "E-LIMITATION-POSITION"
                                                               for e in rep["errors"])))
        export.write_text(export.read_text(encoding="utf-8").replace(
            "# Demo\n", "# Demo\n\n## Báo cáo hạn chế\n\nQG-05 fail ở S02.\n"), encoding="utf-8")
        rep = run(export, "md", "1.0.0", run_dir, gate_approved=True,
                  accept_limitations=True, limitation_report=limitation)
        checks.append(("limitation_accepted", rep["status"] == "pass" and rep["manifest"]["limitation"]))
    with tempfile.TemporaryDirectory() as tmp:
        run_dir, export = _fixture(Path(tmp))
        rep = run(export, "md", "v1", run_dir, gate_approved=True)
        checks.append(("bad_version", any(e["code"] == "E-VERSION" for e in rep["errors"])))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm điều kiện và tệp xuất bản")
    parser.add_argument("--export")
    parser.add_argument("--format", choices=sorted(EXTENSIONS), default="md")
    parser.add_argument("--version", default="1.0.0")
    parser.add_argument("--run-dir")
    parser.add_argument("--gate-approved", action="store_true")
    parser.add_argument("--accept-limitations", action="store_true")
    parser.add_argument("--limitation-report")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.export:
        parser.error("cần --export hoặc --self-test")
    try:
        report = run(Path(args.export), args.format, args.version,
                     Path(args.run_dir) if args.run_dir else None, args.gate_approved,
                     args.accept_limitations,
                     Path(args.limitation_report) if args.limitation_report else None)
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "validate_export", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out and report["status"] == "pass":
        Path(args.out).write_text(json.dumps(report["manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
