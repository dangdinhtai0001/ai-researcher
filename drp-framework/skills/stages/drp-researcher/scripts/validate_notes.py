#!/usr/bin/env python3
"""validate_notes.py - drp-researcher

Kiểm notes/<section>.md và claim shard theo R-S3-01..R-S3-05: frontmatter,
claim schema, quota nguồn, domain, tier, trích dẫn, as_of, ngân sách.

Chạy:
  python validate_notes.py --notes notes/S01.md --claims notes/S01.claims.jsonl \
      --section S01 --config config.resolved.yaml --budget-searches 20 --budget-fetches 22
  python validate_notes.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlsplit

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

CLAIM_RE = re.compile(r"^C-S\d{2}[a-z]?-\d{3}$")
VERSION_HINT = re.compile(r"(phiên bản|version|\bv\d+(\.\d+)*\b|kernel\s+\d)", re.IGNORECASE)
TIERS = {"T1", "T2", "T3", "T4"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def root_domain(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    return ".".join(labels[-2:]) if len(labels) > 2 else host


def split_front_matter(text: str) -> tuple[dict, str]:
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    meta = yaml.safe_load(text[3:end]) or {} if yaml else {}
    return meta, text[end + 4:]


def run(notes_path: Path, claims_path: Path, section: str,
        config_path: Path | None = None,
        budget_searches: int | None = None, budget_fetches: int | None = None) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    meta, body = split_front_matter(notes_path.read_text(encoding="utf-8"))
    if meta.get("section") != section:
        errors.append(_err("R-S3-01", f"Frontmatter section {meta.get('section')!r} != {section!r}", "notes"))
    if "searches_used" not in meta or "fetches_used" not in meta:
        warnings.append(_warn("W-METRICS", "Thiếu searches_used/fetches_used trong frontmatter", "notes"))
    if budget_searches is not None and int(meta.get("searches_used", 0)) > budget_searches:
        errors.append(_err("OR-09", f"searches_used {meta.get('searches_used')} > budget {budget_searches}", "notes"))
    if budget_fetches is not None and int(meta.get("fetches_used", 0)) > budget_fetches:
        errors.append(_err("OR-09", f"fetches_used {meta.get('fetches_used')} > budget {budget_fetches}", "notes"))

    params: dict = {}
    if config_path and config_path.exists():
        params = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})

    seen: set[str] = set()
    urls: set[str] = set()
    tiers_used: set[str] = set()
    claims = 0
    for no, line in enumerate(claims_path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        loc = f"claims:{no}"
        try:
            claim = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(_err("E-JSON", f"JSON lỗi: {exc}", loc))
            continue
        claims += 1
        cid = claim.get("claim_id")
        if not CLAIM_RE.match(str(cid)):
            errors.append(_err("R-S3-03", f"claim_id không hợp lệ: {cid!r}", loc))
        if cid in seen:
            errors.append(_err("E-DUP-CLAIM", f"Trùng claim_id {cid}", loc))
        seen.add(cid)
        if claim.get("section") != section:
            errors.append(_err("R-S3-01", f"Claim thuộc section {claim.get('section')!r} != {section!r}", loc))
        sources = claim.get("sources") or []
        if not sources:
            errors.append(_err("R-S3-03", "Claim không có nguồn", loc))
        for src in sources:
            tier = src.get("tier")
            if tier not in TIERS:
                errors.append(_err("R-S3-03", f"Tier không hợp lệ: {tier!r}", loc))
                continue
            tiers_used.add(tier)
            if tier == "T4":
                errors.append(_err("R-S3-02", "T4 không được là nguồn của claim", loc))
            if not src.get("accessed"):
                errors.append(_err("R-S3-03", "Thiếu ngày truy cập", loc))
            quote_words = int(src.get("quote_words", 0))
            if quote_words > 15:
                errors.append(_err("R-S3-03", f"Trích {quote_words} từ > 15", loc))
            if src.get("url"):
                urls.add(src["url"])
        if claim.get("as_of") is None and VERSION_HINT.search(str(claim.get("text", ""))):
            warnings.append(_warn("R-S3-04", f"{cid} có dấu hiệu phụ thuộc phiên bản nhưng as_of null", loc))

    min_sources = int(params.get("sources_per_section_min", 0))
    domains = {root_domain(u) for u in urls}
    if len(urls) < min_sources:
        errors.append(_err("R-S3-02", f"{len(urls)} nguồn < sources_per_section_min {min_sources}", "notes"))
    if len(domains) < 2:
        errors.append(_err("R-S3-02", f"Chỉ có {len(domains)} domain gốc (< 2)", "notes"))
    if not (tiers_used & {"T1", "T2"}):
        errors.append(_err("R-S3-02", "Không có nguồn T1/T2", "notes"))

    return {
        "tool": "validate_notes", "skill": "drp-researcher",
        "status": "pass" if not errors else "fail",
        "checked": {"claims": claims, "sources": len(urls), "root_domains": len(domains),
                    "tiers": sorted(tiers_used)},
        "errors": errors, "warnings": warnings,
    }


NOTES = """---
section: S01
researcher_run: 1
searches_used: 5
fetches_used: 3
sources_collected: 3
claims_extracted: 2
open_gaps: 0
---

## Q-S01-01 (definition): Alpha là gì?
- claim: Alpha là khái niệm A.
  - key: true
  - sources: [{url: "https://example.org/a", tier: T1, accessed: 2026-12-15}]
"""

CLAIMS = [
    {"claim_id": "C-S01-001", "section": "S01", "text": "Alpha là khái niệm A.", "key": True,
     "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15", "quote_words": 0},
                 {"url": "https://docs.example.net/b", "tier": "T2", "accessed": "2026-12-15", "quote_words": 0}],
     "as_of": None},
    {"claim_id": "C-S01-002", "section": "S01", "text": "Beta là khái niệm B.", "key": False,
     "sources": [{"url": "https://other.example.org/c", "tier": "T3", "accessed": "2026-12-15", "quote_words": 0}],
     "as_of": None},
]


def _fixture(tmp: Path, notes: str = NOTES, claims=None, min_sources: int = 2) -> tuple[Path, Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    (tmp / "notes.md").write_text(notes, encoding="utf-8")
    rows = claims if claims is not None else CLAIMS
    (tmp / "claims.jsonl").write_text("\n".join(json.dumps(c) for c in rows) + "\n", encoding="utf-8")
    (tmp / "config.resolved.yaml").write_text(
        yaml.safe_dump({"params": {"sources_per_section_min": min_sources}}, allow_unicode=True), encoding="utf-8")
    return tmp / "notes.md", tmp / "claims.jsonl", tmp / "config.resolved.yaml"


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []

    def run_fixture(tmp, notes=NOTES, claims=None, min_sources=2, bs=5, bf=3):
        notes_p, claims_p, config_p = _fixture(Path(tmp), notes, claims, min_sources)
        return run(notes_p, claims_p, "S01", config_p, bs, bf)

    with tempfile.TemporaryDirectory() as tmp:
        checks.append(("valid_notes", run_fixture(tmp)["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        dup = CLAIMS + [dict(CLAIMS[0])]
        rep = run_fixture(tmp, claims=dup)
        checks.append(("duplicate_claim", any(e["code"] == "E-DUP-CLAIM" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        bad = [dict(CLAIMS[0], sources=[{"url": "https://x.example.org", "tier": "T4",
                                         "accessed": "2026-12-15", "quote_words": 0}])]
        rep = run_fixture(tmp, claims=bad)
        checks.append(("t4_source_rejected", any(e["code"] == "R-S3-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        bad = [dict(CLAIMS[0], sources=[{"url": "https://x.example.org", "tier": "T1",
                                         "accessed": "2026-12-15", "quote_words": 20}])]
        rep = run_fixture(tmp, claims=bad)
        checks.append(("quote_limit", any(e["code"] == "R-S3-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_fixture(tmp, min_sources=4)
        checks.append(("insufficient_sources", any(e["code"] == "R-S3-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run_fixture(tmp, bs=1)
        checks.append(("budget_exceeded", any(e["code"] == "OR-09" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        same_domain = [dict(CLAIMS[0], sources=[{"url": "https://example.org/a", "tier": "T1",
                                                "accessed": "2026-12-15", "quote_words": 0},
                                               {"url": "https://example.org/b", "tier": "T2",
                                                "accessed": "2026-12-15", "quote_words": 0}])]
        rep = run_fixture(tmp, claims=same_domain)
        checks.append(("single_root_domain", any(e["code"] == "R-S3-02" and "domain" in e["message"]
                                                 for e in rep["errors"])))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm notes và claim shard của Researcher")
    parser.add_argument("--notes")
    parser.add_argument("--claims")
    parser.add_argument("--section")
    parser.add_argument("--config")
    parser.add_argument("--budget-searches", type=int)
    parser.add_argument("--budget-fetches", type=int)
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.notes or not args.claims or not args.section:
        parser.error("cần --notes, --claims, --section hoặc --self-test")
    try:
        report = run(Path(args.notes), Path(args.claims), args.section,
                     Path(args.config) if args.config else None,
                     args.budget_searches, args.budget_fetches)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "validate_notes", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
