#!/usr/bin/env python3
"""validate_citations.py - drp-citation-validator

Kiểm citation/provenance trong report: claim tồn tại, nguồn có trong registry và
99-sources.md, nhãn 'chưa xác minh', giới hạn trích nguyên văn, key claim được trích.
Phần ngữ nghĩa (đoạn nào thực sự chứa claim) vẫn cần mẫu LLM - script chỉ cảnh báo.

Chạy:
  python validate_citations.py --run-dir research/<run_id> --out qa/citation-report.json
  python validate_citations.py --self-test

Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

CITATION_RE = re.compile(r"\[(C-S\d{2}[a-z]?-\d{3})\]")
QUOTE_RE = re.compile(r"[\"“]([^\"”\n]{2,})[\"”]")
URL_RE = re.compile(r"https?://[^\s\)\]<>\"']+")
VERSION_HINT_RE = re.compile(r"(phiên bản|version|\bv\d+(\.\d+)*\b|kernel\s+\d|release\s+\d)", re.IGNORECASE)


def count_words(text: str) -> int:
    """Quy ước đếm từ theo DRP-SPEC-001 Phụ lục H: bỏ front matter, code block, heading, citation."""
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"^#{1,6}\s+.*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"\[C-S\d{2}[a-z]?-\d{3}\]", " ", text)
    return len(re.findall(r"\S+", text))


def normalize_url(url: str) -> str:
    return url.strip().rstrip(".,;)]").rstrip("/")


def check_url(url: str, timeout: int = 10) -> dict:
    """HEAD, fallback GET khi server không hỗ trợ HEAD. Timeout/lỗi -> status None."""
    import urllib.error
    import urllib.request

    def request(method: str) -> dict:
        req = urllib.request.Request(url, method=method,
                                     headers={"User-Agent": "DRP-citation-validator/1.0"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return {"url": url, "method": method, "status": resp.status,
                    "ok": 200 <= resp.status < 300}

    try:
        return request("HEAD")
    except urllib.error.HTTPError as exc:
        if exc.code in (405, 501):
            try:
                return request("GET")
            except urllib.error.HTTPError as exc2:
                return {"url": url, "method": "GET", "status": exc2.code, "ok": False}
            except Exception as exc2:  # noqa: BLE001
                return {"url": url, "method": "GET", "status": None,
                        "ok": False, "error": f"{type(exc2).__name__}: {exc2}"}
        return {"url": url, "method": "HEAD", "status": exc.code, "ok": False}
    except Exception as exc:  # noqa: BLE001
        return {"url": url, "method": "HEAD", "status": None, "ok": False,
                "error": f"{type(exc).__name__}: {exc}"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{no}: JSON lỗi: {exc}") from exc
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def load_claims(path: Path) -> dict[str, dict]:
    return {c["claim_id"]: c for c in _load_jsonl(path) if c.get("claim_id")}


def load_sources(path: Path) -> set[str]:
    urls: set[str] = set()
    for obj in _load_jsonl(path):
        for field in ("url", "canonical_url"):
            if obj.get(field):
                urls.add(normalize_url(obj[field]))
    return urls


def index_urls(path: Path) -> set[str]:
    return {normalize_url(u) for u in URL_RE.findall(path.read_text(encoding="utf-8"))}


def run(run_dir: Path, max_quote_words: int = 15, max_quote_ratio: float = 0.02,
        max_quotes_per_source: int = 1, check_urls: bool = False, timeout: int = 10):
    errors: list[dict] = []
    warnings: list[dict] = []
    stats = {"chapters": 0, "citations": 0, "valid_citations": 0,
             "missing_claim": 0, "missing_source_registry": 0, "missing_source_index": 0,
             "unverified_unlabeled": 0, "quote_violations": 0, "uncited_key_claims": 0,
             "urls_checked": 0, "urls_ok": 0}
    urls_to_check: set[str] = set()

    report_dir = run_dir / "report"
    claims = load_claims(run_dir / "claims.jsonl")
    sources = load_sources(run_dir / "sources.jsonl")
    index_path = report_dir / "99-sources.md"
    index = index_urls(index_path) if index_path.exists() else set()
    if not index:
        errors.append(_err("MISSING_SOURCE_INDEX", "Không đọc được URL từ report/99-sources.md",
                           "report/99-sources.md"))

    chapters = sorted(p for p in report_dir.glob("*.md") if re.match(r"^S\d{2}", p.name))
    if not chapters:
        errors.append(_err("NO_CHAPTERS", "Không có chương Sxx-*.md trong report/", str(report_dir)))
    stats["chapters"] = len(chapters)

    for path in chapters:
        section = path.name[:3]
        text = path.read_text(encoding="utf-8")
        total_words = count_words(text)
        cited: set[str] = set()
        per_source: dict[str, int] = {}
        quote_words_total = 0

        for p_idx, para in enumerate(re.split(r"\n\s*\n", text), 1):
            loc = f"{path.name}:para{p_idx}"
            cites = CITATION_RE.findall(para)
            cited.update(cites)
            for cid in cites:
                stats["citations"] += 1
                claim = claims.get(cid)
                if claim is None:
                    stats["missing_claim"] += 1
                    errors.append(_err("MISSING_CLAIM", f"{cid} không có trong claims.jsonl", loc))
                    continue
                stats["valid_citations"] += 1
                for src in claim.get("sources", []):
                    if src.get("url"):
                        urls_to_check.add(src["url"])
                    url = normalize_url(src.get("url", ""))
                    if sources and url not in sources:
                        stats["missing_source_registry"] += 1
                        errors.append(_err("MISSING_SOURCE_REGISTRY", f"{url} không có trong sources.jsonl", loc))
                    if index and url not in index:
                        stats["missing_source_index"] += 1
                        errors.append(_err("MISSING_SOURCE_INDEX", f"{url} không có trong 99-sources.md", loc))
                if claim.get("status") == "unverified" and "chưa xác minh" not in para.lower():
                    stats["unverified_unlabeled"] += 1
                    errors.append(_err("UNVERIFIED_UNLABELED", f"{cid} chưa được gắn nhãn 'chưa xác minh'", loc))
                if claim.get("as_of") is None and VERSION_HINT_RE.search(claim.get("text", "")):
                    warnings.append(_warn("AS_OF_MISSING", f"{cid} có dấu hiệu phụ thuộc phiên bản nhưng as_of null", loc))

            for quote in QUOTE_RE.findall(para):
                words = count_words(quote)
                quote_words_total += words
                if words > max_quote_words:
                    stats["quote_violations"] += 1
                    errors.append(_err("QUOTE_TOO_LONG", f"Trích {words} từ > {max_quote_words}", loc))
                if cites:
                    first = claims.get(cites[0])
                    if first and first.get("sources"):
                        src_url = normalize_url(first["sources"][0]["url"])
                        per_source[src_url] = per_source.get(src_url, 0) + 1
                else:
                    warnings.append(_warn("UNATTRIBUTED_QUOTE", "Trích nguyên văn nhưng đoạn không có citation", loc))

        for src_url, count in per_source.items():
            if count > max_quotes_per_source:
                stats["quote_violations"] += 1
                errors.append(_err("QUOTE_PER_SOURCE", f"{count} trích từ {src_url} > {max_quotes_per_source}",
                                   path.name))
        if total_words and quote_words_total / total_words > max_quote_ratio:
            stats["quote_violations"] += 1
            errors.append(_err("QUOTE_RATIO", f"Tỷ lệ trích {quote_words_total}/{total_words} > {max_quote_ratio:.0%}",
                               path.name))

        for cid, claim in claims.items():
            if claim.get("section") == section and claim.get("key") and cid not in cited:
                stats["uncited_key_claims"] += 1
                errors.append(_err("UNCITED_KEY_CLAIM", f"Key claim {cid} không được trích trong {path.name}",
                                   path.name))

    url_checks: list[dict] = []
    if check_urls:
        for url in sorted(urls_to_check):
            result = check_url(url, timeout)
            url_checks.append(result)
            if result["status"] is None:
                errors.append(_err("URL_UNKNOWN", f"Không kiểm được {url}: {result.get('error')}", url))
            elif not result["ok"]:
                errors.append(_err("URL_UNREACHABLE", f"{url} trả HTTP {result['status']}", url))
        stats["urls_checked"] = len(url_checks)
        stats["urls_ok"] = sum(1 for check in url_checks if check["ok"])

    warnings.append(_warn("QG03_SEMANTIC", "Độ phủ citation ngữ nghĩa cần mẫu LLM; script chỉ kiểm cấu trúc", "run"))
    report = {
        "tool": "validate_citations",
        "skill": "drp-citation-validator",
        "status": "pass" if not errors else "fail",
        "checked": stats,
        "url_checks": url_checks if check_urls else "not_run",
        "errors": errors,
        "warnings": warnings,
    }
    return report


def _fixture(tmp: Path, chapter: str, status: str = "verified",
             source_in_index: bool = True, source_url: str = "https://example.org/a") -> Path:
    (tmp / "report").mkdir()
    (tmp / "report" / "S01-demo.md").write_text(f"# S01\n\n{chapter}\n", encoding="utf-8")
    claim = {
        "claim_id": "C-S01-001", "section": "S01",
        "text": "Tiến trình có không gian địa chỉ riêng.", "key": True,
        "sources": [{"url": source_url, "tier": "T1", "accessed": "2026-12-15"}],
        "independent_sources": 1, "confidence": 1.0, "status": status, "as_of": "2024",
    }
    (tmp / "claims.jsonl").write_text(json.dumps(claim) + "\n", encoding="utf-8")
    (tmp / "sources.jsonl").write_text(json.dumps({
        "source_id": "S-0001", "url": source_url, "canonical_url": source_url,
        "domain": "example.org", "tier": "T1", "accessed_at": "2026-12-15", "status": "active",
    }) + "\n", encoding="utf-8")
    index = source_url if source_in_index else "https://other.example.org/b"
    (tmp / "report" / "99-sources.md").write_text(index + "\n", encoding="utf-8")
    return tmp


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung hợp lệ."))
        checks.append(("valid_chapter", rep["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "[C-S09-999] Claim lạ."))
        checks.append(("missing_claim", any(e["code"] == "MISSING_CLAIM" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung.", source_in_index=False))
        checks.append(("missing_source_index", any(e["code"] == "MISSING_SOURCE_INDEX" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung.", status="unverified"))
        checks.append(("unverified_unlabeled", any(e["code"] == "UNVERIFIED_UNLABELED" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung. [chưa xác minh]", status="unverified"))
        checks.append(("unverified_labeled", not any(e["code"] == "UNVERIFIED_UNLABELED" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), '"' + " ".join(["word"] * 20) + '" [C-S01-001]'))
        checks.append(("quote_too_long", any(e["code"] == "QUOTE_TOO_LONG" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_fixture(Path(tmp), "Đoạn không trích key claim."))
        checks.append(("uncited_key_claim", any(e["code"] == "UNCITED_KEY_CLAIM" for e in rep["errors"])))

    import http.server
    import threading

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_HEAD(self):
            self._respond()

        def do_GET(self):
            self._respond()

        def _respond(self):
            self.send_response(200 if self.path == "/ok" else 404)
            self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{server.server_address[1]}"
    try:
        with tempfile.TemporaryDirectory() as tmp:
            rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung.", source_url=base + "/ok"),
                      check_urls=True)
            checks.append(("url_check_2xx", rep["status"] == "pass" and rep["checked"]["urls_ok"] == 1))
        with tempfile.TemporaryDirectory() as tmp:
            rep = run(_fixture(Path(tmp), "[C-S01-001] Nội dung.", source_url=base + "/missing"),
                      check_urls=True)
            checks.append(("url_check_404", any(e["code"] == "URL_UNREACHABLE" for e in rep["errors"])))
    finally:
        server.shutdown()

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm citation/provenance của DRP report")
    parser.add_argument("--run-dir", help="research/<run_id>")
    parser.add_argument("--out", help="qa/citation-report.json")
    parser.add_argument("--max-quote-words", type=int, default=15)
    parser.add_argument("--max-quote-ratio", type=float, default=0.02)
    parser.add_argument("--max-quotes-per-source", type=int, default=1)
    parser.add_argument("--check-urls", action="store_true", help="Kiểm HTTP status của nguồn được trích")
    parser.add_argument("--timeout", type=int, default=10)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.run_dir:
        parser.error("cần --run-dir hoặc --self-test")
    try:
        report = run(Path(args.run_dir), args.max_quote_words, args.max_quote_ratio,
                     args.max_quotes_per_source, args.check_urls, args.timeout)
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "validate_citations", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
