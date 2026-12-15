#!/usr/bin/env python3
"""normalize_sources.py - drp-source-manager

Chuẩn hóa URL nguồn, khử trùng registry và kiểm tra quy tắc tier/T4.
Input : JSONL candidate source {url, tier, accessed_at, title?, published_at?, used_by_claims?, content_hash?}
Output: JSONL registry (ghi khi --out và không có lỗi) + JSON report ra stdout.

Chạy:
  python normalize_sources.py candidates.jsonl --out sources.jsonl --year 2026 --window 5
  python normalize_sources.py --self-test

Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

TIERS = ("T1", "T2", "T3", "T4")
TRACKING_PARAMS = {
    "utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content",
    "fbclid", "gclid", "mc_cid", "mc_eid", "igshid", "ref_src",
}
MULTI_LABEL_SUFFIXES = {
    "co.uk", "ac.uk", "org.uk", "com.au", "edu.au", "co.jp", "or.jp",
    "com.br", "com.cn", "co.in", "co.kr", "com.tr",
}


def canonicalize(url: str) -> str:
    """Canonical URL: lowercase host, bỏ www, fragment và tracking param, sort query."""
    parts = urlsplit(url.strip())
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise ValueError(f"URL không hợp lệ: {url!r}")
    host = parts.hostname.lower()
    if host.startswith("www."):
        host = host[4:]
    try:
        port = parts.port
    except ValueError as exc:
        raise ValueError(f"port không hợp lệ: {url!r}") from exc
    if port and not ((parts.scheme == "http" and port == 80) or (parts.scheme == "https" and port == 443)):
        host = f"{host}:{port}"
    path = parts.path or "/"
    if path != "/":
        path = path.rstrip("/")
    query = sorted(
        (k, v) for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if k.lower() not in TRACKING_PARAMS
    )
    return urlunsplit((parts.scheme, host, path, urlencode(query), ""))


def root_domain(url_or_host: str) -> str:
    """Domain gốc dùng để đếm nguồn độc lập (heuristic, không cần public suffix list)."""
    host = urlsplit(url_or_host).hostname if "://" in url_or_host else url_or_host
    host = (host or "").lower()
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    if len(labels) <= 2:
        return host
    if ".".join(labels[-2:]) in MULTI_LABEL_SUFFIXES:
        return ".".join(labels[-3:])
    return ".".join(labels[-2:])


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def run(candidates: list[dict], year: int | None = None, window: int | None = None):
    errors: list[dict] = []
    warnings: list[dict] = []
    registry: list[dict] = []
    by_url: dict[str, dict] = {}

    for idx, cand in enumerate(candidates, 1):
        loc = f"candidate[{idx}]"
        if not isinstance(cand, dict) or not cand.get("url"):
            errors.append(_err("E-URL", "Thiếu url", loc))
            continue
        try:
            canon = canonicalize(cand["url"])
        except ValueError as exc:
            errors.append(_err("E-URL", str(exc), loc))
            continue
        tier = cand.get("tier")
        if tier not in TIERS:
            errors.append(_err("E-TIER", f"Tier không hợp lệ hoặc chưa phân loại: {tier!r}", loc))
            continue
        accessed = cand.get("accessed_at")
        if not accessed:
            errors.append(_err("E-ACCESSED", "Thiếu accessed_at", loc))
            continue
        used = list(cand.get("used_by_claims") or [])
        if tier == "T4" and used:
            errors.append(_err("E-T4-SOLE", "Nguồn T4 không được là nguồn của claim", loc))

        if canon in by_url:
            existing = by_url[canon]
            existing["used_by_claims"] = sorted(set(existing["used_by_claims"]) | set(used))
            if cand.get("content_hash") and existing.get("content_hash") and cand["content_hash"] != existing["content_hash"]:
                warnings.append(_warn("W-VARIANT", "Cùng canonical URL nhưng content hash khác; giữ bản ghi đầu", loc))
            continue

        rec = {
            "source_id": f"S-{len(registry) + 1:04d}",
            "url": cand["url"],
            "canonical_url": canon,
            "domain": root_domain(canon),
            "tier": tier,
            "tier_reason": cand.get("tier_reason", ""),
            "title": cand.get("title", ""),
            "accessed_at": accessed,
            "published_at": cand.get("published_at"),
            "stale": False,
            "clue_only": tier == "T4",
            "status": "active",
            "used_by_claims": sorted(set(used)),
            "variant_of": None,
            "content_hash": cand.get("content_hash"),
        }
        if window is not None:
            if rec["published_at"]:
                try:
                    pub_year = int(str(rec["published_at"])[:4])
                except ValueError:
                    pub_year = None
                if pub_year is not None and year is not None and pub_year < year - window:
                    rec["stale"] = True
                    warnings.append(_warn("W-STALE", f"{canon} cũ hơn cửa sổ {window} năm", loc))
            else:
                warnings.append(_warn("W-NODATE", f"Không có published_at, không kiểm được thời sự: {canon}", loc))
        by_url[canon] = rec
        registry.append(rec)

    tiers: dict[str, int] = {}
    for rec in registry:
        tiers[rec["tier"]] = tiers.get(rec["tier"], 0) + 1
    report = {
        "tool": "normalize_sources",
        "skill": "drp-source-manager",
        "status": "pass" if not errors else "fail",
        "checked": {
            "candidates": len(candidates),
            "unique_sources": len(registry),
            "tiers": tiers,
            "root_domains": len({r["domain"] for r in registry}),
        },
        "errors": errors,
        "warnings": warnings,
    }
    return registry, report


def _load_jsonl(path: Path) -> list[dict]:
    rows = []
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{no}: JSON lỗi: {exc}") from exc
    return rows


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    checks.append(("canonicalize_tracking_fragment_www",
                   canonicalize("https://WWW.Example.org/a/?utm_source=x&b=2&a=1#frag")
                   == "https://example.org/a?a=1&b=2"))
    checks.append(("root_domain_multi_label", root_domain("https://sub.example.co.uk/x") == "example.co.uk"))

    ok = [{"url": "https://example.org/a?utm_source=x", "tier": "T1",
           "accessed_at": "2026-12-15T10:00:00Z", "used_by_claims": []}]
    reg, rep = run(ok)
    checks.append(("valid_registry", rep["status"] == "pass" and len(reg) == 1 and reg[0]["source_id"] == "S-0001"))

    dup = ok + [{"url": "https://example.org/a", "tier": "T1",
                 "accessed_at": "2026-12-15T11:00:00Z", "used_by_claims": ["C-S01-001"]}]
    reg2, _ = run(dup)
    checks.append(("dedupe_and_merge_claims", len(reg2) == 1 and reg2[0]["used_by_claims"] == ["C-S01-001"]))

    bad_t4 = [{"url": "https://example.org/x", "tier": "T4",
               "accessed_at": "2026-12-15", "used_by_claims": ["C-S01-001"]}]
    _, rep3 = run(bad_t4)
    checks.append(("t4_claim_source_rejected",
                   rep3["status"] == "fail" and any(e["code"] == "E-T4-SOLE" for e in rep3["errors"])))

    _, rep4 = run([{"url": "https://example.org/y", "accessed_at": "2026-12-15"}])
    checks.append(("missing_tier_rejected", rep4["status"] == "fail"))

    for name, ok_case in checks:
        print(("PASS " if ok_case else "FAIL ") + name)
    return 0 if all(ok_case for _, ok_case in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Chuẩn hóa và khử trùng nguồn DRP")
    parser.add_argument("candidates", nargs="?", help="JSONL candidate sources")
    parser.add_argument("--out", help="Đường dẫn registry JSONL đầu ra")
    parser.add_argument("--year", type=int, help="Năm hiện tại cho kiểm tra thời sự")
    parser.add_argument("--window", type=int, help="recency_window_years")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.candidates:
        parser.error("cần đường dẫn candidates hoặc --self-test")
    try:
        candidates = _load_jsonl(Path(args.candidates))
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "normalize_sources", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2

    registry, report = run(candidates, args.year, args.window)
    if args.out and report["status"] == "pass":
        Path(args.out).write_text(
            "\n".join(json.dumps(r, ensure_ascii=False) for r in registry) + "\n",
            encoding="utf-8",
        )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
