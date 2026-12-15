#!/usr/bin/env python3
"""extract_text.py - drp-document-parser

Trích văn bản có cấu trúc từ tài liệu đã fetch, giữ provenance và hash.
Hỗ trợ: HTML, Markdown/TXT, JSON, XML. PDF cần OCR/engine ngoài -> báo lỗi rõ ràng.

Chạy:
  python extract_text.py cache/DOC-0001.bin --content-type text/html \
      --source-url https://example.org/a --accessed-at 2026-12-15T11:00:05Z \
      --out cache/DOC-0001.txt
  python extract_text.py --self-test

Exit: 0 pass, 1 fail (không trích được), 2 error (input sai).
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path

SUPPORTED = {"text/html", "text/markdown", "text/plain", "application/json", "application/xml", "text/xml"}
BOILER_TAGS = {"script", "style", "nav", "footer", "aside", "noscript", "iframe", "svg"}
BLOCK_TAGS = {"p", "div", "section", "article", "li", "tr", "br", "h1", "h2", "h3", "h4", "h5", "h6",
              "pre", "blockquote", "table", "ul", "ol", "header", "main"}
KEEP_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6", "pre", "code", "table", "blockquote", "li"}


class _HTMLText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self._skip = 0
        self._pre = 0
        self.title: str | None = None
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        if tag in BOILER_TAGS:
            self._skip += 1
        elif tag == "title":
            self._in_title = True
        elif tag in ("pre", "code"):
            self._pre += 1
            self.parts.append("\n```\n" if tag == "pre" else "`")
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
            self.parts.append("#" * int(tag[1]) + " ")

    def handle_endtag(self, tag):
        if tag in BOILER_TAGS and self._skip:
            self._skip -= 1
        elif tag == "title":
            self._in_title = False
        elif tag in ("pre", "code"):
            self._pre = max(0, self._pre - 1)
            self.parts.append("\n```\n" if tag == "pre" else "`")
        elif tag in BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title = (self.title or "") + data.strip()
        self.parts.append(data if self._pre else re.sub(r"\s+", " ", data))

    def text(self) -> str:
        return "".join(self.parts)


def _clean(text: str) -> str:
    text = re.sub(r"[ \t]+\n", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def extract(raw: str, content_type: str, max_chars: int | None = None) -> tuple[str, dict]:
    meta: dict = {}
    if content_type == "text/html":
        parser = _HTMLText()
        parser.feed(raw)
        text = _clean(parser.text())
        meta["title"] = parser.title
    elif content_type in {"application/json"}:
        import json as _json
        text = _json.dumps(_json.loads(raw), ensure_ascii=False, indent=2)
    elif content_type in {"application/xml", "text/xml"}:
        text = _clean(re.sub(r"<[^>]+>", " ", raw))
    elif content_type in {"text/markdown", "text/plain"}:
        text = _clean(raw)
    else:
        raise ValueError(f"content-type không hỗ trợ: {content_type}")
    if max_chars and len(text) > max_chars:
        text = text[:max_chars] + "\n\n[...truncated...]"
        meta["truncated"] = True
    return text, meta


def run(path: Path, content_type: str, source_url: str, accessed_at: str,
        max_chars: int | None = None) -> dict:
    raw = path.read_text(encoding="utf-8", errors="replace")
    text, meta = extract(raw, content_type, max_chars)
    return {
        "tool": "extract_text",
        "skill": "drp-document-parser",
        "status": "pass" if text else "fail",
        "document": {
            "source_url": source_url,
            "accessed_at": accessed_at,
            "content_type": content_type,
            "title": meta.get("title"),
            "chars": len(text),
            "truncated": meta.get("truncated", False),
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        },
        "warnings": [] if text else ["empty_text"],
    }


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    html = "<html><head><title>T</title><script>bad()</script></head><body><h1>Hi</h1><p>Hello world</p><nav>menu</nav></body></html>"
    text, meta = extract(html, "text/html")
    checks.append(("html_strip_boilerplate", "Hello world" in text and "bad()" not in text and "menu" not in text))
    checks.append(("html_keep_heading", "# Hi" in text and meta.get("title") == "T"))

    md = "# A\n\n```py\nx = 1\n```\n"
    text, _ = extract(md, "text/markdown")
    checks.append(("markdown_passthrough", "x = 1" in text))

    text, _ = extract('{"b": 1, "a": 2}', "application/json")
    checks.append(("json_pretty", '"a": 2' in text))

    text, meta = extract("word " * 50, "text/plain", max_chars=20)
    checks.append(("truncate_marker", meta.get("truncated") and "truncated" in text))

    try:
        extract("x", "application/pdf")
        checks.append(("pdf_rejected", False))
    except ValueError:
        checks.append(("pdf_rejected", True))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Trích văn bản tài liệu đã fetch")
    parser.add_argument("document", nargs="?")
    parser.add_argument("--content-type", default="text/html")
    parser.add_argument("--source-url", default="")
    parser.add_argument("--accessed-at", default="")
    parser.add_argument("--max-chars", type=int)
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.document:
        parser.error("cần đường dẫn document hoặc --self-test")
    try:
        result = run(Path(args.document), args.content_type, args.source_url, args.accessed_at, args.max_chars)
        if args.out and result["status"] == "pass":
            raw = Path(args.document).read_text(encoding="utf-8", errors="replace")
            text, _ = extract(raw, args.content_type, args.max_chars)
            Path(args.out).write_text(text, encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "extract_text", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
