#!/usr/bin/env python3
"""validate_reviews.py - drp-critic

Kiểm claims.review.jsonl và gaps.yaml: claim tồn tại, verdict hợp lệ, confidence
tái lập đúng công thức, đủ key claim được review, mâu thuẫn có đủ nguồn, gap schema.

Chạy:
  python validate_reviews.py --claims claims.jsonl --reviews claims.review.jsonl \
      --gaps gaps.yaml
  python validate_reviews.py --self-test

Yêu cầu: PyYAML (khi kiểm gaps.yaml). Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

VERDICTS = {"verified", "unverified", "conflicted", "resolved"}
GAP_TYPES = {"insufficient_sources", "low_confidence", "conflict"}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _warn(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def _lines(path: Path):
    for no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            yield no, json.loads(line)
        except json.JSONDecodeError as exc:
            yield no, exc


def run(claims_path: Path, reviews_path: Path, gaps_path: Path | None = None) -> dict:
    errors: list[dict] = []
    warnings: list[dict] = []
    claims = {}
    for _, obj in _lines(claims_path):
        if isinstance(obj, dict) and obj.get("claim_id"):
            claims[obj["claim_id"]] = obj

    reviewed: set[str] = set()
    seen: set[str] = set()
    for no, obj in _lines(reviews_path):
        loc = f"reviews:{no}"
        if isinstance(obj, Exception):
            errors.append(_err("E-JSON", f"JSON lỗi: {obj}", loc))
            continue
        cid = obj.get("claim_id")
        if cid not in claims:
            errors.append(_err("E-CLAIM", f"{cid} không có trong claims.jsonl", loc))
        if cid in seen:
            errors.append(_err("E-DUP", f"Trùng review cho {cid}", loc))
        seen.add(cid)
        reviewed.add(cid)

        verdict = obj.get("verdict")
        if verdict not in VERDICTS:
            errors.append(_err("E-VERDICT", f"Verdict không hợp lệ: {verdict!r}", loc))
        confidence = obj.get("confidence")
        if not isinstance(confidence, (int, float)) or not 0 <= confidence <= 1:
            errors.append(_err("E-CONFIDENCE", f"confidence không hợp lệ: {confidence!r}", loc))
            confidence = None
        independent = obj.get("independent_sources")
        best = obj.get("best_weight")
        open_conflict = obj.get("open_conflict")
        fields_ok = (isinstance(independent, int) and independent >= 0
                     and isinstance(best, (int, float)) and 0 <= best <= 1
                     and open_conflict in (0, 1))
        if not fields_ok:
            errors.append(_err("E-FIELDS", "independent_sources/best_weight/open_conflict không hợp lệ", loc))
        elif confidence is not None:
            expected = round(min(1.0, float(best) + 0.1 * (independent - 1)) - 0.3 * open_conflict, 3)
            if abs(expected - confidence) > 0.001:
                errors.append(_err("E-CONFIDENCE", f"confidence {confidence} != công thức {expected}", loc))

        evidence = obj.get("evidence") or []
        if confidence is not None and confidence < 0.8 and not evidence:
            errors.append(_err("R-S4-03", "Key claim < 0.8 phải có nguồn phản bác/xác nhận trong evidence", loc))
        if verdict == "conflicted" and len(evidence) < 2:
            errors.append(_err("R-S4-02", "Mâu thuẫn phải nêu cả hai nguồn", loc))
        if verdict == "verified" and confidence is not None and confidence < 0.8:
            warnings.append(_warn("W-VERIFIED-LOW", f"{cid} verified nhưng confidence {confidence} < 0.8", loc))

    for cid, claim in claims.items():
        if claim.get("key") and cid not in reviewed:
            errors.append(_err("R-S4-01", f"Key claim {cid} chưa được review", cid))

    gaps_checked = 0
    if gaps_path and gaps_path.exists():
        if yaml is None:
            raise RuntimeError("PyYAML là bắt buộc để đọc gaps.yaml")
        data = yaml.safe_load(gaps_path.read_text(encoding="utf-8")) or {}
        gaps = data.get("gaps")
        if not isinstance(gaps, list):
            errors.append(_err("E-GAPS", "gaps phải là list", str(gaps_path)))
        else:
            sections = {c.get("section") for c in claims.values()}
            ids: set[str] = set()
            for idx, gap in enumerate(gaps, 1):
                loc = f"gaps[{idx}]"
                gaps_checked += 1
                gid = gap.get("id")
                if not gid:
                    errors.append(_err("E-GAP-ID", "Thiếu id", loc))
                elif gid in ids:
                    errors.append(_err("E-GAP-DUP", f"Trùng gap id {gid}", loc))
                ids.add(gid)
                if gap.get("section") not in sections:
                    errors.append(_err("E-GAP-SECTION", f"Section {gap.get('section')!r} không có claim", loc))
                if gap.get("type") not in GAP_TYPES:
                    errors.append(_err("E-GAP-TYPE", f"type không hợp lệ: {gap.get('type')!r}", loc))
                if gap.get("status") not in {"open", "closed"}:
                    errors.append(_err("E-GAP-STATUS", f"status không hợp lệ: {gap.get('status')!r}", loc))
                if not isinstance(gap.get("iteration"), int):
                    errors.append(_err("E-GAP-ITER", "iteration phải là int", loc))

    return {
        "tool": "validate_reviews", "skill": "drp-critic",
        "status": "pass" if not errors else "fail",
        "checked": {"claims": len(claims), "reviews": len(seen),
                    "key_claims_reviewed": sum(1 for c in claims.values() if c.get("key") and c["claim_id"] in reviewed),
                    "gaps": gaps_checked},
        "errors": errors, "warnings": warnings,
    }


CLAIMS = [
    {"claim_id": "C-S01-001", "section": "S01", "text": "Alpha A.", "key": True, "confidence": 0.9},
    {"claim_id": "C-S01-002", "section": "S01", "text": "Beta B.", "key": True, "confidence": 0.5},
    {"claim_id": "C-S01-003", "section": "S01", "text": "Gamma C.", "key": False, "confidence": 0.8},
]

REVIEWS = [
    {"claim_id": "C-S01-001", "verdict": "verified", "confidence": 0.9,
     "independent_sources": 2, "best_weight": 0.8, "open_conflict": 0,
     "evidence": ["https://example.org/a"], "round": 1},
    {"claim_id": "C-S01-002", "verdict": "unverified", "confidence": 0.5,
     "independent_sources": 1, "best_weight": 0.5, "open_conflict": 0,
     "evidence": ["https://example.org/b"], "round": 1},
]


def _fixture(tmp: Path, claims=None, reviews=None, gaps=None) -> tuple[Path, Path, Path]:
    (tmp / "claims.jsonl").write_text("\n".join(json.dumps(c) for c in (claims or CLAIMS)), encoding="utf-8")
    (tmp / "reviews.jsonl").write_text("\n".join(json.dumps(r) for r in (reviews or REVIEWS)), encoding="utf-8")
    gap_path = tmp / "gaps.yaml"
    if gaps is not None:
        if yaml is None:
            raise RuntimeError("PyYAML là bắt buộc")
        gap_path.write_text(yaml.safe_dump({"gaps": gaps}, allow_unicode=True), encoding="utf-8")
    return tmp / "claims.jsonl", tmp / "reviews.jsonl", gap_path


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        checks.append(("valid_reviews", run(*_fixture(Path(tmp)))["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), reviews=REVIEWS[:1]))
        checks.append(("missing_key_review", any(e["code"] == "R-S4-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        bad = [dict(REVIEWS[0], confidence=0.7), REVIEWS[1]]
        rep = run(*_fixture(Path(tmp), reviews=bad))
        checks.append(("confidence_mismatch", any(e["code"] == "E-CONFIDENCE" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        bad = [dict(REVIEWS[0], claim_id="C-S99-999"), REVIEWS[1]]
        rep = run(*_fixture(Path(tmp), reviews=bad))
        checks.append(("unknown_claim", any(e["code"] == "E-CLAIM" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        bad = [dict(REVIEWS[0], verdict="conflicted", confidence=0.6, open_conflict=1,
                    evidence=["https://example.org/a"]), REVIEWS[1]]
        rep = run(*_fixture(Path(tmp), reviews=bad))
        checks.append(("conflict_needs_two_sources", any(e["code"] == "R-S4-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        gaps = [{"id": "G-S01-001", "section": "S01", "type": "unknown", "detail": "x",
                 "iteration": 1, "status": "open"}]
        rep = run(*_fixture(Path(tmp), gaps=gaps))
        checks.append(("bad_gap_type", any(e["code"] == "E-GAP-TYPE" for e in rep["errors"])))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Kiểm review verdict và gaps của Critic")
    parser.add_argument("--claims")
    parser.add_argument("--reviews")
    parser.add_argument("--gaps")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.claims or not args.reviews:
        parser.error("cần --claims và --reviews hoặc --self-test")
    try:
        report = run(Path(args.claims), Path(args.reviews), Path(args.gaps) if args.gaps else None)
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "validate_reviews", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
