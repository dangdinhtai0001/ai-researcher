#!/usr/bin/env python3
"""check_chapter.py - drp-writer

Tự kiểm một chương trước khi giao S5A: khuôn §6.2, độ dài ±10%, citation tồn tại,
key claim được trích, nhãn 'chưa xác minh', giới hạn trích, glossary, self-check.

Chạy:
  python check_chapter.py --chapter report/S01-x.md --config config.resolved.yaml \
      --claims claims.jsonl --glossary glossary.yaml
  python check_chapter.py --self-test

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

CITE_RE = re.compile(r"\[(C-S\d{2}[a-z]?-\d{3})\]")
QUOTE_RE = re.compile(r"[\"“]([^\"”\n]{2,})[\"”]")
BOLD_RE = re.compile(r"\*\*([^*\n]{2,})\*\*")


def words(text: str) -> int:
    """Quy ước đếm từ theo DRP-SPEC-001 Phụ lục H: bỏ front matter, code block, heading, citation."""
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"^#{1,6}\s+.*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"\[C-S\d{2}[a-z]?-\d{3}\]", " ", text)
    return len(re.findall(r"\S+", text))


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def run(chapter_path: Path, config_path: Path | None = None,
        claims_path: Path | None = None, glossary_path: Path | None = None) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    text = chapter_path.read_text(encoding="utf-8")
    section = chapter_path.name[:3]
    params: dict = {}
    if config_path and config_path.exists():
        params = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})

    required = ["## Mục tiêu học", "## Tiền đề", "## Cơ chế chi tiết", "## Ví dụ", "## Đọc thêm"]
    if params.get("learner_level") == "novice":
        required.append("## Trực giác")
    if int(params.get("depth_level", 1)) >= 2:
        required.append("## Sai lầm thường gặp")
    if "self_check" in (params.get("study_aids") or []):
        required.append("## Tự kiểm tra")
    for heading in required:
        if heading not in text:
            errors.append(_err("QG-09", f"Thiếu mục bắt buộc: {heading}", section))

    total = words(text)
    wmin, wmax = params.get("words_per_section", [0, 10**9])
    if not (wmin * 0.9 <= total <= wmax * 1.1):
        errors.append(_err("QG-08", f"{total} từ ngoài [{wmin * 0.9:.0f}, {wmax * 1.1:.0f}]", section))

    mech = re.search(r"^##\s+Cơ chế chi tiết\s*$", text, re.MULTILINE)
    if mech:
        rest = text[mech.end():]
        nxt = re.search(r"^##\s+", rest, re.MULTILINE)
        mech_words = words(rest[:nxt.start()] if nxt else rest)
        ratio = mech_words / max(total, 1)
        if not 0.4 <= ratio <= 0.6:
            warnings.append(_warn("W-MECHANISM", f"Cơ chế chiếm {ratio:.0%} (chuẩn 40-60%)", section))

    claims: dict[str, dict] = {}
    if claims_path and claims_path.exists():
        for line in claims_path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                claim = json.loads(line)
                if claim.get("claim_id"):
                    claims[claim["claim_id"]] = claim
    citations = CITE_RE.findall(text)
    for cid in citations:
        if claims and cid not in claims:
            errors.append(_err("QG-03", f"Citation {cid} không có trong claims.jsonl", section))
    if claims:
        for cid, claim in claims.items():
            if claim.get("section") == section and claim.get("key") and cid not in citations:
                errors.append(_err("QG-03", f"Key claim {cid} không được trích", section))
            if claim.get("status") == "unverified" and cid in citations:
                for para in re.split(r"\n\s*\n", text):
                    if cid in para and "chưa xác minh" not in para.lower():
                        errors.append(_err("5.3", f"{cid} chưa gắn nhãn 'chưa xác minh'", section))

    quote_words = 0
    for quote in QUOTE_RE.findall(text):
        count = words(quote)
        quote_words += count
        if count > 15:
            errors.append(_err("QG-10", f"Trích {count} từ > 15", section))
    if quote_words / max(total, 1) > 0.02:
        errors.append(_err("QG-10", f"Tỷ lệ trích {quote_words}/{total} > 2%", section))

    if glossary_path and glossary_path.exists():
        data = yaml.safe_load(glossary_path.read_text(encoding="utf-8")) or {}
        known = set()
        for entry in data.get("glossary") or []:
            known.add(str(entry.get("term", "")).lower())
            known.update(str(a).lower() for a in entry.get("aliases") or [])
        for bold in BOLD_RE.findall(text):
            if bold.strip().lower() not in known:
                warnings.append(_warn("W-BOLD", f"Thuật ngữ in đậm {bold!r} không có glossary", section))

    if "## Tự kiểm tra" in text:
        block = text.split("## Tự kiểm tra", 1)[1]
        block = re.split(r"^##\s+", block, 1, flags=re.MULTILINE)[0]
        items = re.findall(r"^\s*\d+[.)]\s", block, re.MULTILINE)
        min_items = 2 if params.get("preset") == "quick" else 3
        if params.get("goal") == "exam":
            min_items = max(min_items, 5)
        if len(items) < min_items:
            warnings.append(_warn("W-SELFCHECK", f"Chỉ có {len(items)} câu tự kiểm tra (< {min_items})", section))
        low = block.lower()
        if "nhớ" not in low:
            warnings.append(_warn("W-SELFCHECK", "Thiếu câu hỏi dạng nhớ (recall)", section))
        if "vận dụng" not in low:
            warnings.append(_warn("W-SELFCHECK", "Thiếu câu hỏi dạng vận dụng (apply)", section))

    warnings.append(_warn("QG03-SEMANTIC", "Độ phủ claim ngữ nghĩa cần mẫu LLM", section))
    return {
        "tool": "check_chapter", "skill": "drp-writer",
        "status": "pass" if not errors else "fail",
        "checked": {"section": section, "words": total, "citations": len(citations),
                    "quoted_words": quote_words},
        "errors": errors, "warnings": warnings,
    }


CHAPTER = """# S01 — Alpha

## Mục tiêu học
- Giải thích được Alpha.

## Tiền đề
- Không có.

## Trực giác
Alpha là khái niệm cơ bản cần hiểu trước khi đi vào chi tiết.

## Cơ chế chi tiết
Alpha hoạt động theo ba bước rõ ràng và có nguồn [C-S01-001].
Bước một thu thập thông tin, bước hai xử lý, bước ba trả kết quả.
Mỗi bước đều có thể quan sát được bằng trace.

## Ví dụ
Một ví dụ cụ thể cho Alpha [C-S01-001].

## Sai lầm thường gặp
- Nhầm Alpha với khái niệm khác.

## Tự kiểm tra
1. Nhớ lại: Alpha là gì?
2. Vận dụng: nêu ví dụ?
3. Nhớ lại: ba bước là gì?

## Đọc thêm
- https://example.org/a
"""


def _fixture(tmp: Path, chapter: str = CHAPTER, wmin: int | None = None,
             wmax: int | None = None) -> tuple[Path, Path, Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    path = tmp / "S01-alpha.md"
    path.write_text(chapter, encoding="utf-8")
    total = words(chapter)
    config = {"params": {"words_per_section": [wmin if wmin is not None else total - 5,
                                              wmax if wmax is not None else total + 5],
                         "depth_level": 2, "learner_level": "novice", "study_aids": ["glossary", "self_check"]}}
    (tmp / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    (tmp / "claims.jsonl").write_text(json.dumps({
        "claim_id": "C-S01-001", "section": "S01", "text": "Alpha A.", "key": True,
        "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"}],
        "confidence": 1.0, "status": "verified", "as_of": None}) + "\n", encoding="utf-8")
    (tmp / "glossary.yaml").write_text(yaml.safe_dump({"glossary": [
        {"term": "Alpha", "aliases": ["alpha"]}]}, allow_unicode=True), encoding="utf-8")
    return path, tmp / "config.resolved.yaml", tmp / "claims.jsonl", tmp / "glossary.yaml"


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        checks.append(("valid_chapter", run(*_fixture(Path(tmp)))["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=CHAPTER.replace("## Ví dụ", "## Vi du")))
        checks.append(("missing_heading", any(e["code"] == "QG-09" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), wmin=10000, wmax=20000))
        checks.append(("word_count", any(e["code"] == "QG-08" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=CHAPTER.replace("[C-S01-001]", "[C-S01-999]", 1)))
        checks.append(("unknown_citation", any(e["code"] == "QG-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        long_quote = '"' + " ".join(["word"] * 20) + '"'
        rep = run(*_fixture(Path(tmp), chapter=CHAPTER + "\n" + long_quote + "\n"))
        checks.append(("quote_limit", any(e["code"] == "QG-10" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        fixture = _fixture(Path(tmp))
        (Path(tmp) / "claims.jsonl").write_text(json.dumps({
            "claim_id": "C-S01-001", "section": "S01", "text": "Alpha A.", "key": True,
            "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"}],
            "confidence": 0.5, "status": "unverified", "as_of": None}) + "\n", encoding="utf-8")
        rep = run(*fixture)
        checks.append(("unverified_unlabeled", any(e["code"] == "5.3" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=CHAPTER.replace("Alpha", "**Zeta**", 1)))
        checks.append(("unknown_bold_warning", any(w["code"] == "W-BOLD" for w in rep["warnings"])))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tự kiểm một chương của Writer")
    parser.add_argument("--chapter")
    parser.add_argument("--config")
    parser.add_argument("--claims")
    parser.add_argument("--glossary")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.chapter:
        parser.error("cần --chapter hoặc --self-test")
    try:
        report = run(Path(args.chapter), Path(args.config) if args.config else None,
                     Path(args.claims) if args.claims else None,
                     Path(args.glossary) if args.glossary else None)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "check_chapter", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
