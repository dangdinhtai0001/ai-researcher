#!/usr/bin/env python3
"""Hợp nhất glossary seed với định nghĩa từ claim đã kiểm chứng (drp-glossary-manager).

Chạy sau S4:
  python3 build_glossary.py --plan plan.yaml --claims claims.jsonl --out glossary.yaml
Không sáng tác định nghĩa: thuật ngữ không tìm được claim định nghĩa verified giữ `pending`.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

import yaml

DEF_PATTERNS = [
    r"\blà\b", r"\bđược định nghĩa\b", r"\bnghĩa là\b", r"\bđược gọi là\b",
    r"\brefers to\b", r"\bis defined\b", r"\bis a\b", r"\bis an\b", r"\bmeans\b",
]


def load_claims(path: Path) -> list[dict]:
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def definitional(text: str) -> bool:
    low = text.lower()
    return any(re.search(p, low) for p in DEF_PATTERNS)


def score(claim: dict, term: str, term_vi: str, introduced_in: str) -> float:
    text = claim["text"]
    low = text.lower()
    s = 0.0
    if claim.get("status") != "verified":
        return -1.0
    if low.startswith(term.lower()) or low.startswith(term_vi.lower()):
        s += 3.0
    elif term.lower() in low or term_vi.lower() in low:
        s += 1.5
    else:
        return -1.0
    if definitional(text):
        s += 2.0
    n = len(text.split())
    if 8 <= n <= 45:
        s += 1.5
    elif n <= 70:
        s += 0.5
    if claim.get("section") == introduced_in:
        s += 1.0
    s += min(len(claim.get("sources") or []), 3) * 0.3
    return s


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plan", required=True)
    ap.add_argument("--claims", required=True)
    ap.add_argument("--chapters", default=None, help="glob thư mục report để tính chapters_using")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    plan = yaml.safe_load(Path(args.plan).read_text(encoding="utf-8"))["plan"]
    claims = load_claims(Path(args.claims))
    chapters_text = {}
    if args.chapters:
        for p in sorted(Path().glob(args.chapters)):
            chapters_text[p.stem[:3]] = p.read_text(encoding="utf-8").lower()

    entries, pending = [], []
    for seed in plan.get("glossary_seed") or []:
        term, term_vi = seed["term"], seed.get("term_vi", "")
        cands = [(score(c, term, term_vi, seed.get("introduced_in", "")), c) for c in claims]
        cands = [x for x in cands if x[0] >= 0]
        cands.sort(key=lambda x: (-x[0], x[1]["claim_id"]))
        if cands and cands[0][0] >= 4.0:
            best = cands[0][1]
            definition = best["text"]
            source_ids = [best["claim_id"]]
            status = "verified"
        else:
            definition = seed.get("short_definition")
            source_ids = []
            status = "pending"
            pending.append(term)
        using = sorted(sid for sid, txt in chapters_text.items()
                       if term.lower() in txt or (term_vi and term_vi.lower() in txt))
        entries.append({
            "term": term, "term_vi": term_vi,
            "aliases": sorted({term.lower(), term_vi.lower()} - {""}) if term_vi else [term.lower()],
            "definition": definition, "source_claim_ids": source_ids,
            "introduced_in": seed.get("introduced_in"), "chapters_using": using,
            "status": status,
        })
    Path(args.out).write_text(yaml.safe_dump({"glossary": entries}, allow_unicode=True, sort_keys=False),
                              encoding="utf-8")
    print(json.dumps({"terms": len(entries), "verified": len(entries) - len(pending),
                      "pending": len(pending), "pending_terms": pending}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
