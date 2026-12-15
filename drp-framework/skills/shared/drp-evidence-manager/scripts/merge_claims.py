#!/usr/bin/env python3
"""merge_claims.py - drp-evidence-manager

Merge claim shards thành claims.jsonl và tính confidence tất định.
Input : shard JSONL (nhiều tệp), sources registry JSONL, verdicts JSONL (tùy chọn)
Output: claims JSONL (khi --out và không lỗi) + merge report JSON ra stdout.

Chạy:
  python merge_claims.py notes/*.claims.jsonl --sources sources.jsonl \
      --verdicts claims.review.jsonl --rounds-used 1 --max-rounds 2 \
      --out claims.jsonl --report merge-report.json
  python merge_claims.py --self-test

Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

TIER_WEIGHT = {"T1": 1.0, "T2": 0.8, "T3": 0.5, "T4": 0.2}
STATUSES = {"verified", "unverified", "conflicted", "resolved"}


def root_domain(url: str) -> str:
    host = (urlsplit(url).hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    labels = host.split(".")
    return ".".join(labels[-2:]) if len(labels) > 2 else host


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def validate_claim(claim: object, loc: str) -> list[dict]:
    if not isinstance(claim, dict):
        return [_err("E-JSON", "Không phải object", loc)]
    errs: list[dict] = []
    for field in ("claim_id", "section", "text", "key", "sources"):
        if field not in claim:
            errs.append(_err("E-FIELD", f"Thiếu {field}", loc))
    if errs:
        return errs
    if not isinstance(claim["text"], str) or len(claim["text"].strip()) < 10:
        errs.append(_err("E-TEXT", "text phải là chuỗi >= 10 ký tự", loc))
    if not isinstance(claim["key"], bool):
        errs.append(_err("E-KEY", "key phải là boolean", loc))
    sources = claim["sources"]
    if not isinstance(sources, list) or not sources:
        errs.append(_err("E-SOURCES", "sources phải là mảng không rỗng", loc))
        return errs
    for idx, src in enumerate(sources):
        sloc = f"{loc}:sources[{idx}]"
        if not isinstance(src, dict):
            errs.append(_err("E-SOURCE", "Nguồn không phải object", sloc))
            continue
        for field in ("url", "tier", "accessed"):
            if field not in src:
                errs.append(_err("E-SOURCE-FIELD", f"Thiếu {field}", sloc))
        if src.get("tier") not in TIER_WEIGHT:
            errs.append(_err("E-SOURCE-TIER", f"Tier không hợp lệ: {src.get('tier')!r}", sloc))
        if urlsplit(str(src.get("url", ""))).scheme not in {"http", "https"}:
            errs.append(_err("E-SOURCE-URL", "URL không hợp lệ", sloc))
        quote_words = src.get("quote_words", 0)
        if not isinstance(quote_words, int) or not 0 <= quote_words <= 15:
            errs.append(_err("E-QUOTE", "quote_words phải là int 0..15", sloc))
    return errs


def load_jsonl(path: Path) -> list[tuple[int, object]]:
    rows: list[tuple[int, object]] = []
    text = path.read_text(encoding="utf-8")
    for no, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append((no, json.loads(line)))
        except json.JSONDecodeError as exc:
            rows.append((no, exc))
    return rows


def load_verdicts(paths: list[Path] | None) -> dict[str, dict]:
    verdicts: dict[str, dict] = {}
    for path in paths or []:
        for _, obj in load_jsonl(path):
            if isinstance(obj, dict) and obj.get("claim_id") and obj.get("verdict") in STATUSES:
                verdicts[obj["claim_id"]] = obj
    return verdicts


def merge(shards: list[tuple[str, list[tuple[int, object]]]],
          source_urls: set[str] | None = None,
          verdicts: dict[str, dict] | None = None,
          rounds_used: int = 0,
          max_rounds: int = 0):
    errors: list[dict] = []
    warnings: list[dict] = []
    merged: dict[tuple[str, str], dict] = {}
    order: list[tuple[str, str]] = []
    rejected = 0

    for shard_name, lines in shards:
        for line_no, obj in lines:
            loc = f"{shard_name}:{line_no}"
            if isinstance(obj, Exception):
                errors.append(_err("E-JSON", f"JSON lỗi: {obj}", loc))
                rejected += 1
                continue
            errs = validate_claim(obj, loc)
            if source_urls is not None:
                for src in obj.get("sources", []) if isinstance(obj, dict) else []:
                    if src.get("url") not in source_urls:
                        errs.append(_err("E-SOURCE-REGISTRY", "Nguồn không có trong registry", loc))
            if errs:
                errors.extend(errs)
                rejected += 1
                continue
            key = (obj["section"], " ".join(obj["text"].split()).lower())
            if key not in merged:
                rec = dict(obj)
                rec["sources"] = [dict(s) for s in obj["sources"]]
                rec.setdefault("status", "verified")
                merged[key] = rec
                order.append(key)
            else:
                rec = merged[key]
                existing = {s["url"] for s in rec["sources"]}
                for src in obj["sources"]:
                    if src["url"] not in existing:
                        rec["sources"].append(dict(src))
                        existing.add(src["url"])
                rec["key"] = bool(rec["key"] or obj["key"])
                if obj.get("as_of") and not rec.get("as_of"):
                    rec["as_of"] = obj["as_of"]

    claims: list[dict] = []
    for key in order:
        rec = merged[key]
        uniq: dict[str, dict] = {}
        for src in rec["sources"]:
            uniq.setdefault(src["url"], src)
        sources = list(uniq.values())
        independent = len({root_domain(s["url"]) for s in sources if s["tier"] != "T4"})
        best = max(TIER_WEIGHT[s["tier"]] for s in sources)
        verdict = (verdicts or {}).get(rec["claim_id"], {})
        status = verdict.get("verdict", rec.get("status", "verified"))
        if status not in STATUSES:
            status = "unverified"
        open_conflict = 1 if status == "conflicted" else 0
        confidence = round(min(1.0, best + 0.1 * (independent - 1)) - 0.3 * open_conflict, 3)
        confidence = max(0.0, confidence)
        if rec["key"] and confidence < 0.5:
            errors.append(_err("E-KEY-LOW", f"Key claim {rec['claim_id']} có confidence {confidence} < 0.5",
                               rec["claim_id"]))
        if rec["key"] and confidence < 0.8 and status == "verified" and rounds_used >= max_rounds:
            status = "unverified"
        claims.append({
            "claim_id": rec["claim_id"],
            "section": rec["section"],
            "text": rec["text"],
            "key": rec["key"],
            "sources": sources,
            "independent_sources": independent,
            "confidence": confidence,
            "status": status,
            "as_of": rec.get("as_of"),
        })

    by_status: dict[str, int] = {}
    for claim in claims:
        by_status[claim["status"]] = by_status.get(claim["status"], 0) + 1
    report = {
        "tool": "merge_claims",
        "skill": "drp-evidence-manager",
        "status": "pass" if not errors else "fail",
        "checked": {"claims": len(claims), "shards": len(shards), "rejected_lines": rejected},
        "by_status": by_status,
        "errors": errors,
        "warnings": warnings,
    }
    return claims, report


def self_test() -> int:
    checks: list[tuple[str, bool]] = []

    def shard(*objs):
        return [(i + 1, o) for i, o in enumerate(objs)]

    base = {"claim_id": "C-S01-001", "section": "S01", "text": "Tiến trình có không gian địa chỉ riêng.",
            "key": True, "as_of": None}
    t2 = {"url": "https://a.example.org/x", "tier": "T2", "accessed": "2026-12-15"}
    t3 = {"url": "https://b.example.net/y", "tier": "T3", "accessed": "2026-12-15"}
    t1 = {"url": "https://c.example.com/z", "tier": "T1", "accessed": "2026-12-15"}

    claims, rep = merge([("s1", shard({**base, "sources": [t2]}))])
    checks.append(("single_t2_confidence_0_8", rep["status"] == "pass" and claims[0]["confidence"] == 0.8))

    claims, _ = merge([("s1", shard({**base, "sources": [t2]})), ("s2", shard({**base, "sources": [t3]}))])
    checks.append(("dedupe_two_domains_0_9", len(claims) == 1 and claims[0]["confidence"] == 0.9
                   and claims[0]["independent_sources"] == 2))

    claims, _ = merge([("s1", shard({**base, "sources": [t2, t3]}))],
                      verdicts={"C-S01-001": {"claim_id": "C-S01-001", "verdict": "conflicted"}})
    checks.append(("conflict_penalty", claims[0]["confidence"] == 0.6 and claims[0]["status"] == "conflicted"))

    claims, _ = merge([("s1", shard({**base, "sources": [t3]}))], rounds_used=2, max_rounds=2)
    checks.append(("key_low_after_rounds_unverified", claims[0]["status"] == "unverified"
                   and claims[0]["confidence"] == 0.5))

    _, rep_bad = merge([("s1", shard({**base, "sources": [{"url": "https://x.example.org", "tier": "T9",
                                                           "accessed": "2026-12-15"}]}))])
    checks.append(("invalid_tier_rejected", rep_bad["status"] == "fail"))

    _, rep_reg = merge([("s1", shard({**base, "sources": [t1]}))], source_urls={"https://other.example.org"})
    checks.append(("unregistered_source_rejected", rep_reg["status"] == "fail"))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Merge claim shard và tính confidence")
    parser.add_argument("shards", nargs="*", help="Các tệp claim shard JSONL")
    parser.add_argument("--sources", help="Registry JSONL")
    parser.add_argument("--verdicts", nargs="*", default=[], help="claims.review.jsonl")
    parser.add_argument("--rounds-used", type=int, default=0)
    parser.add_argument("--max-rounds", type=int, default=0)
    parser.add_argument("--out", help="claims.jsonl đầu ra")
    parser.add_argument("--report", help="Merge report JSON đầu ra")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.shards:
        parser.error("cần ít nhất một shard hoặc --self-test")

    try:
        shards = [(p, load_jsonl(Path(p))) for p in args.shards]
        source_urls = None
        if args.sources:
            source_urls = set()
            for _, obj in load_jsonl(Path(args.sources)):
                if isinstance(obj, dict):
                    source_urls.add(obj.get("url"))
                    source_urls.add(obj.get("canonical_url"))
        verdicts = load_verdicts([Path(p) for p in args.verdicts])
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "merge_claims", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2

    claims, report = merge(shards, source_urls, verdicts, args.rounds_used, args.max_rounds)
    if args.out and report["status"] == "pass":
        Path(args.out).write_text(
            "\n".join(json.dumps(c, ensure_ascii=False) for c in claims) + "\n", encoding="utf-8")
    if args.report:
        Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
