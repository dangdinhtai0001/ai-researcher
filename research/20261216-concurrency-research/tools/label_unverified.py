#!/usr/bin/env python3
"""Gắn nhãn 'chưa xác minh' cho mọi đoạn văn cite claim có status unverified.

Dùng sau khi claims.jsonl đã merge:
  python3 label_unverified.py --chapter report/S01-*.md --claims claims.jsonl
Quy tắc DRP §5.3: claim unverified khi được cite phải kèm nhãn trong cùng đoạn.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

CITE_RE = re.compile(r"\[(C-S\d{2}[a-z]?-\d{3})\]")
LABEL = " [chưa xác minh: chưa đủ nguồn độc lập]"


def load_unverified(claims_path: Path) -> set[str]:
    out = set()
    for line in claims_path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        c = json.loads(line)
        if c.get("status") == "unverified":
            out.add(c["claim_id"])
    return out


def label_chapter(text: str, unverified: set[str]) -> tuple[str, int]:
    paragraphs = re.split(r"(\n\s*\n)", text)
    changed = 0
    for i, para in enumerate(paragraphs):
        if not para.strip() or para.startswith(("#", "```")):
            continue
        if para.lstrip().startswith("|"):
            # bảng: gắn nhãn ngay sau từng citation chưa xác minh
            lines = para.splitlines()
            for j, line in enumerate(lines):
                for cid in unverified:
                    pat = re.compile(rf"\[{re.escape(cid)}\](?!\s*\(chưa xác minh\))")
                    line = pat.sub(f"[{cid}] (chưa xác minh)", line)
                lines[j] = line
            new = "\n".join(lines)
            if new != para:
                paragraphs[i] = new
                changed += 1
            continue
        cited = set(CITE_RE.findall(para))
        if cited & unverified and "chưa xác minh" not in para:
            paragraphs[i] = para.rstrip() + LABEL
            changed += 1
    return "".join(paragraphs), changed


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--chapter", required=True, nargs="+")
    ap.add_argument("--claims", required=True)
    args = ap.parse_args()
    unverified = load_unverified(Path(args.claims))
    for pattern in args.chapter:
        for path in sorted(Path().glob(pattern)) if "*" in pattern else [Path(pattern)]:
            text = path.read_text(encoding="utf-8")
            new, changed = label_chapter(text, unverified)
            path.write_text(new, encoding="utf-8")
            print(f"{path}: {changed} đoạn được gắn nhãn")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
