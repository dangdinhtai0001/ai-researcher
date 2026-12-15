#!/usr/bin/env python3
"""run_gates.py - drp-quality-gates

Đo các quality gate tất định trên một run directory và xuất qa/gates.json.
Gate cần mạng hoặc phán đoán LLM được đánh dấu 'skipped' + delegated_to, KHÔNG BAO GIỜ pass.

Đo trực tiếp : QG-01, QG-02, QG-05, QG-06, QG-08, QG-09, QG-10
               QG-13/QG-14 ở mức tất định (mặc định bật; phần ngữ nghĩa do Reviewer/Critic)
Bàn giao     : QG-03 (mẫu LLM), QG-04 (link check), QG-07 (Reviewer), QG-11 (Reviewer), QG-12 (rubric)

Chạy:
  python run_gates.py --run-dir research/<run_id> --out qa/gates.json
  python run_gates.py --self-test

Yêu cầu: Python 3.10+, PyYAML (đọc config/glossary).
Exit: 0 pass, 1 fail (có gate fail/error), 2 error input.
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

QUOTE_RE = re.compile(r"[\"“]([^\"”\n]{2,})[\"”]")
SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)\s*[—–-]\s*(.+)$")
FIELD_RE = re.compile(r"^-\s*([a-z_]+):\s*(.*)$")
CITE_RE = re.compile(r"\[(C-S\d{2}[a-z]?-\d{3})\]")


def words(text: str) -> int:
    """Quy ước đếm từ theo DRP-SPEC-001 Phụ lục H: bỏ front matter, code block, heading, citation."""
    text = re.sub(r"\A---\s*\n.*?\n---\s*\n", "", text, flags=re.DOTALL)
    text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    text = re.sub(r"^#{1,6}\s+.*$", " ", text, flags=re.MULTILINE)
    text = re.sub(r"\[C-S\d{2}[a-z]?-\d{3}\]", " ", text)
    return len(re.findall(r"\S+", text))


def load_yaml(path: Path):
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc để đọc YAML")
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def load_jsonl(path: Path) -> list[dict]:
    rows = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            rows.append(json.loads(line))
    return rows


def parse_outline(text: str) -> list[dict]:
    sections: list[dict] = []
    cur = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            cur = {"id": match.group(1), "title": match.group(2).strip(), "prerequisites": [], "maps_to": ""}
            sections.append(cur)
            continue
        if cur:
            field = FIELD_RE.match(line.strip())
            if field:
                key, value = field.group(1), field.group(2).strip()
                if key == "prerequisites":
                    cur["prerequisites"] = re.findall(r"S\d{2}[a-z]?", value)
                elif key == "maps_to":
                    cur["maps_to"] = value.strip('"').strip()
    return sections


def has_cycle(graph: dict[str, list[str]]) -> bool:
    color = {node: 0 for node in graph}

    def dfs(node: str) -> bool:
        color[node] = 1
        for nxt in graph.get(node, []):
            if nxt not in graph:
                continue
            if color[nxt] == 1:
                return True
            if color[nxt] == 0 and dfs(nxt):
                return True
        color[node] = 2
        return False

    return any(color[node] == 0 and dfs(node) for node in graph)


def topo_violations(sections: list[dict]) -> list[str]:
    order = {s["id"]: i for i, s in enumerate(sections)}
    bad = []
    for sec in sections:
        for pre in sec["prerequisites"]:
            if pre not in order:
                bad.append(f"{sec['id']}: tiền đề {pre} không tồn tại")
            elif order[pre] > order[sec["id"]]:
                bad.append(f"{sec['id']}: tiền đề {pre} đứng sau")
    return bad


META_RE = re.compile(r"<!--\s*drp-meta:\s*([^>]*?)\s*-->", re.I)


def load_block_policy() -> dict:
    if yaml is None:
        return {}
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "configs" / "block-policy.yaml"
        if candidate.exists():
            return yaml.safe_load(candidate.read_text(encoding="utf-8")) or {}
    return {}


def chapter_kind(text: str, profile: str) -> str:
    match = META_RE.search(text)
    if match:
        for part in match.group(1).split():
            if part.startswith("kind="):
                return part.split("=", 1)[1]
    return "concept" if profile == "learning" else "deep_dive"


def required_blocks(policy: dict, profile: str, kind: str, params: dict) -> set[str]:
    profiles = policy.get("profiles") or {}
    prof = profiles.get(profile) or profiles.get("learning") or {}
    required = set(prof.get("always") or [])
    kinds = prof.get("kinds") or {}
    kind_cfg = kinds.get(kind) or kinds.get("default") or {}
    required |= set(kind_cfg.get("required") or [])
    for rule in prof.get("rules") or []:
        when = rule.get("when") or {}
        ok = True
        for key, value in when.items():
            if key == "depth_min":
                ok = ok and int(params.get("depth_level", 1)) >= int(value)
            elif key == "aid":
                ok = ok and value in (params.get("study_aids") or [])
            else:
                ok = ok and params.get(key) == value
        if ok:
            required |= set(rule.get("require") or [])
    return required


def run(run_dir: Path, enable_extended: bool = True) -> dict:
    gates: list[dict] = []

    def add(gid, scope, status, threshold, measured, evidence="", routed_to=None,
            reason="", delegated_to=None, partial=False):
        gates.append({
            "id": gid, "scope": scope, "status": status, "threshold": threshold,
            "measured": measured, "evidence": evidence, "routed_to": routed_to or [],
            "reason": reason, "delegated_to": delegated_to, "partial": partial,
        })

    config = load_yaml(run_dir / "config.resolved.yaml")
    params = config.get("params", {})
    outline_text = (run_dir / "outline.md").read_text(encoding="utf-8")
    sections = parse_outline(outline_text)
    claims = load_jsonl(run_dir / "claims.jsonl")
    sources = {s["url"]: s for s in load_jsonl(run_dir / "sources.jsonl") if s.get("url")}
    chapters = {p.name[:3]: p for p in sorted((run_dir / "report").glob("S*.md"))}
    glossary_path = run_dir / "glossary.yaml"
    glossary = (load_yaml(glossary_path) or {}).get("glossary", []) if glossary_path.exists() else []

    # QG-01 - phủ outline
    in_scope = params.get("in_scope", [])
    mapped = {" ".join(s["maps_to"].lower().split()) for s in sections}
    covered = [item for item in in_scope if " ".join(item.lower().split()) in mapped]
    qg01_fail = len(covered) < len(in_scope)
    add("QG-01", "run", "fail" if qg01_fail else "pass", "100% in_scope được ánh xạ",
        f"{len(covered)}/{len(in_scope)}",
        "outline.md" if qg01_fail else "", ["S1"] if qg01_fail else [])

    # QG-02 - chu trình + glossary forward reference
    graph = {s["id"]: s["prerequisites"] for s in sections}
    cycle = has_cycle(graph)
    topo_bad = topo_violations(sections)
    order = {s["id"]: i for i, s in enumerate(sections)}
    forward = []
    for entry in glossary:
        intro = entry.get("introduced_in")
        for chapter in entry.get("chapters_using", []) or []:
            if intro in order and chapter in order and order[chapter] < order[intro]:
                forward.append(f"{entry.get('term')} dùng ở {chapter} trước {intro}")
    qg02_fail = cycle or topo_bad or forward
    add("QG-02", "run", "fail" if qg02_fail else "pass", "0 chu trình; 0 forward reference",
        f"cycle={cycle}; topo_violations={len(topo_bad)}; forward_refs={len(forward)}",
        "; ".join((["cycle"] if cycle else []) + topo_bad + forward),
        ["S1", "S5", "drp-glossary-manager"] if qg02_fail else [])

    # QG-05 - key claim confidence
    key_claims = [c for c in claims if c.get("key")]
    labeled = [c for c in key_claims if c.get("status") == "unverified"]
    high = [c for c in key_claims if float(c.get("confidence", 0)) >= 0.8 or c.get("status") == "unverified"]
    ratio = (len(labeled) / len(key_claims)) if key_claims else 0.0
    qg05_fail = len(high) < len(key_claims) or ratio > 0.05
    add("QG-05", "run", "fail" if qg05_fail else "pass",
        "100% key >= 0.8 hoặc nhãn; <= 5% nhãn",
        f"{len(high)}/{len(key_claims)} đạt; {ratio:.1%} nhãn",
        ", ".join(c.get("claim_id", "?") for c in key_claims if c not in high),
        ["S3", "S4"] if qg05_fail else [])

    # QG-06 - đa dạng nguồn theo chương
    qg06_failures = []
    for sid, path in chapters.items():
        cited = set(CITE_RE.findall(path.read_text(encoding="utf-8")))
        urls = {src["url"] for c in claims if c.get("claim_id") in cited for src in c.get("sources", [])}
        domains = {sources[u]["domain"] for u in urls if u in sources}
        tiers = {sources[u]["tier"] for u in urls if u in sources}
        if len(domains) < 2 or not (tiers & {"T1", "T2"}):
            qg06_failures.append(f"{sid}: domains={len(domains)}, T1/T2={bool(tiers & {'T1', 'T2'})}")
    add("QG-06", "chapter", "fail" if qg06_failures else "pass", ">= 2 domain gốc; >= 1 T1/T2",
        f"{len(chapters) - len(qg06_failures)}/{len(chapters)} chương đạt",
        "; ".join(qg06_failures), ["S3", "S4"] if qg06_failures else [])

    # QG-08 - độ dài
    wmin, wmax = params.get("words_per_section", [0, 0])
    qg08_failures = []
    for sid, path in chapters.items():
        count = words(path.read_text(encoding="utf-8"))
        if not (wmin * 0.9 <= count <= wmax * 1.1):
            qg08_failures.append(f"{sid}: {count} từ ngoài [{wmin}, {wmax}]")
    add("QG-08", "chapter", "fail" if qg08_failures else "pass",
        "mỗi chương trong [min x 0.9, max x 1.1]", f"{len(chapters) - len(qg08_failures)}/{len(chapters)} đạt",
        "; ".join(qg08_failures), ["S5"] if qg08_failures else [])

    # QG-09 - khuôn chương theo configs/block-policy.yaml
    policy = load_block_policy()
    profile = params.get("output_profile", "learning")
    qg09_failures = []
    for sid, path in chapters.items():
        text = path.read_text(encoding="utf-8")
        kind = chapter_kind(text, profile)
        required = required_blocks(policy, profile, kind, params)
        missing = [h for h in sorted(required) if f"## {h}" not in text]
        if missing:
            qg09_failures.append(f"{sid}: thiếu {', '.join(missing)}")
    add("QG-09", "chapter", "fail" if qg09_failures else "pass",
        "100% chương đủ mục PHẢI theo block-policy", f"{len(chapters) - len(qg09_failures)}/{len(chapters)} đạt",
        "; ".join(qg09_failures), ["S5", "S5A"] if qg09_failures else [])

    # QG-10 - trích nguyên văn
    qg10_failures = []
    for sid, path in chapters.items():
        text = path.read_text(encoding="utf-8")
        total = max(words(text), 1)
        quote_words = 0
        for quote in QUOTE_RE.findall(text):
            count = words(quote)
            quote_words += count
            if count > 15:
                qg10_failures.append(f"{sid}: trích {count} từ > 15")
        if quote_words / total > 0.02:
            qg10_failures.append(f"{sid}: tỷ lệ trích {quote_words}/{total} > 2%")
    add("QG-10", "run", "fail" if qg10_failures else "pass",
        "0 trích > 15 từ; <= 2% tổng từ", f"{len(qg10_failures)} vi phạm",
        "; ".join(qg10_failures), ["S5"] if qg10_failures else [])

    if enable_extended:
        depth = int(params.get("depth_level", 1))
        qg13_failures: list[str] = []
        qg14_failures: list[str] = []
        claim_ids = {c.get("claim_id") for c in claims}
        for sid, path in chapters.items():
            text = path.read_text(encoding="utf-8")
            if profile == "report":
                kind = chapter_kind(text, profile)
                if kind in ("deep_dive", "default"):
                    analysis = re.search(r"^##\s+Phân tích chi tiết\s*$", text, re.MULTILINE)
                    a_text = text[analysis.end():].split("\n## ", 1)[0] if analysis else ""
                    if len(re.findall(r"^###\s+", a_text, re.MULTILINE)) < 1:
                        qg13_failures.append(f"{sid}: Phân tích chi tiết chưa có tiểu mục")
                    risk = re.search(r"^##\s+Điểm nghẽn & rủi ro\s*$", text, re.MULTILINE)
                    r_text = text[risk.end():].split("\n## ", 1)[0] if risk else ""
                    if words(r_text) < 40:
                        qg13_failures.append(f"{sid}: Điểm nghẽn & rủi ro < 40 từ")
                elif kind == "synthesis":
                    summary = re.search(r"^##\s+Tóm tắt điều hành\s*$", text, re.MULTILINE)
                    s_text = text[summary.end():].split("\n## ", 1)[0] if summary else ""
                    if "luận điểm" not in s_text.lower():
                        qg13_failures.append(f"{sid}: Tóm tắt điều hành thiếu Luận điểm")
                    rec = re.search(r"^##\s+Khuyến nghị hành động\s*$", text, re.MULTILINE)
                    rec_text = (text[rec.end():].split("\n## ", 1)[0] if rec else "").lower()
                    for tag in ("ngay lập tức", "ngắn hạn", "dài hạn"):
                        if tag not in rec_text:
                            qg13_failures.append(f"{sid}: thiếu khuyến nghị mức {tag!r}")
                continue
            if depth >= 2:
                pit = re.search(r"^##\s+Sai lầm thường gặp\s*$", text, re.MULTILINE)
                pit_text = text[pit.end():].split("\n## ", 1)[0] if pit else ""
                if len(re.findall(r"^-\s+", pit_text, re.MULTILINE)) < 2:
                    qg13_failures.append(f"{sid}: < 2 sai lầm thường gặp")
                ex = re.search(r"^##\s+Ví dụ\s*$", text, re.MULTILINE)
                ex_text = re.sub(r"\[C-[^\]]+\]", " ", text[ex.end():].split("\n## ", 1)[0] if ex else "")
                if not re.search(r"\d", ex_text):
                    qg13_failures.append(f"{sid}: ví dụ chưa có số liệu/trace")
            if depth >= 3 and not re.search(
                    r"(so với|trade-?off|đánh đổi|điều kiện biên|giới hạn|hiệu năng|an toàn)",
                    text, re.IGNORECASE):
                qg13_failures.append(f"{sid}: thiếu dấu hiệu so sánh/điều kiện biên/hệ quả")
            if depth >= 4 and not re.search(
                    r"(lịch sử|thiết kế|spec|paper|vấn đề còn mở|open problem)", text, re.IGNORECASE):
                qg13_failures.append(f"{sid}: thiếu dấu hiệu bối cảnh lịch sử/thiết kế/tài liệu chuẩn")
        cited = {cid for path in chapters.values() for cid in CITE_RE.findall(path.read_text(encoding="utf-8"))}
        for cid in sorted(cited):
            if cid not in claim_ids:
                qg14_failures.append(f"{cid}: không truy vết được trong claims.jsonl")
        failed_sections = {item.split(":")[0] for item in qg13_failures}
        add("QG-13", "chapter", "fail" if qg13_failures else "pass",
            "100% thành phần bắt buộc theo depth_level",
            f"{len(chapters) - len(failed_sections)}/{len(chapters)} chương đạt cấu trúc",
            "; ".join(qg13_failures), ["S3", "S5"] if qg13_failures else [],
            reason="Heuristic cấu trúc; Reviewer xác nhận ngữ nghĩa",
            partial=True)
        add("QG-14", "chapter", "fail" if qg14_failures else "pass",
            "100% citation truy vết được (subset; fidelity mẫu do Critic/Reviewer)",
            f"{len(qg14_failures)} citation không truy vết", "; ".join(qg14_failures),
            ["S4", "S5"] if qg14_failures else [],
            reason="Phần mẫu câu không nguồn cần LLM", partial=True)
    else:
        add("QG-13", "chapter", "skipped", "100% thành phần bắt buộc theo depth_level (mở rộng)",
            "chưa đo", reason="extended gates disabled (--disable-extended)", partial=True)
        add("QG-14", "chapter", "skipped", "100% claim trong chương truy vết được (mở rộng)",
            "chưa đo", reason="extended gates disabled (--disable-extended)", partial=True)

    # Các gate bàn giao
    add("QG-03", "chapter", "skipped", ">= 95% đoạn có citation; 100% key",
        "structural subset đã có trong drp-citation-validator",
        reason="Cần mẫu LLM để xác định đoạn chứa claim", delegated_to="drp-citation-validator")
    add("QG-04", "run", "skipped", ">= 98% URL 2xx; 100% citation có trong 99-sources",
        "index subset đã có trong drp-citation-validator",
        reason="Kiểm HTTP cần network adapter", delegated_to="drp-citation-validator")
    add("QG-07", "chapter", "skipped", "0 mâu thuẫn mở không nêu",
        f"{sum(1 for c in claims if c.get('status') == 'conflicted')} conflicted claims",
        reason="Cần Reviewer đánh giá cách trình bày", delegated_to="drp-reviewer")
    add("QG-11", "chapter", "skipped", "100% chương áp dụng đạt ngưỡng tự kiểm tra",
        "presence đã kiểm bởi QG-09",
        reason="Chất lượng câu hỏi tự kiểm tra cần phán đoán", delegated_to="drp-reviewer")
    add("QG-12", "chapter", "skipped", "trung bình >= 4.0; không chương < 3",
        "chưa chấm", reason="Rubric 1-5 do Reviewer chấm", delegated_to="drp-reviewer")

    summary = {
        "total": len(gates),
        "pass": sum(g["status"] == "pass" for g in gates),
        "fail": sum(g["status"] == "fail" for g in gates),
        "error": sum(g["status"] == "error" for g in gates),
        "skipped": sum(g["status"] == "skipped" for g in gates),
    }
    blocking = summary["fail"] + summary["error"]
    return {
        "tool": "run_gates",
        "skill": "drp-quality-gates",
        "status": "fail" if blocking else "pass",
        "summary": summary,
        "gates": gates,
    }


# --------------------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------------------

CHAPTER = """# {sid} — {title}

## Mục tiêu học
- Giải thích được {title}.

## Tiền đề
- {prereq}

## Trực giác
{title} là một khái niệm cơ bản trong ví dụ này [C-{sid}-001].

## Cơ chế chi tiết
Cơ chế của {title} được giải thích ngắn gọn và có nguồn [C-{sid}-001].

## Ví dụ
Một ví dụ cụ thể cho {title} với 3 trạng thái [C-{sid}-001].

## Sai lầm thường gặp
- Nhầm {title} với một khái niệm khác.
- Bỏ qua điều kiện biên của {title}.

## Tự kiểm tra
1. Nhớ lại: {title} là gì?
2. Vận dụng: nêu một ví dụ?
3. Nhớ lại: cơ chế chính là gì?

## Đọc thêm
- https://example.org/a
"""


def _make_run(tmp: Path) -> Path:
    (tmp / "report").mkdir(parents=True)
    outline = "## S01 — Alpha\n- objective: Giải thích Alpha.\n- prerequisites: []\n- maps_to: \"Alpha\"\n- structural_sources: [https://example.org/a]\n\n## S02 — Beta\n- objective: Giải thích Beta.\n- prerequisites: [S01]\n- maps_to: \"Beta\"\n- structural_sources: [https://example.org/a]\n"
    (tmp / "outline.md").write_text(outline, encoding="utf-8")
    for sid, title, prereq in (("S01", "Alpha", "Không có."), ("S02", "Beta", "S01.")):
        (tmp / "report" / f"{sid}-{title.lower()}.md").write_text(
            CHAPTER.format(sid=sid, title=title, prereq=prereq), encoding="utf-8")
    counts = [words((tmp / "report" / f"{sid}-{t}.md").read_text(encoding="utf-8"))
              for sid, t in (("S01", "alpha"), ("S02", "beta"))]
    config = {
        "run_id": "20261215-demo", "spec_version": "1.1.0", "framework_version": "1.0.0",
        "resolved_at": "2026-12-15T10:00:00Z",
        "params": {
            "topic": "Demo", "in_scope": ["Alpha", "Beta"], "words_per_section": [min(counts) - 2, max(counts) + 2],
            "depth_level": 2, "learner_level": "novice", "study_aids": ["glossary", "self_check"],
        },
        "budget_pools": {"s1_reserved": {"searches": 8, "fetches": 6},
                         "section_work": {"searches": 10, "fetches": 10},
                         "gap_fill_reserve": {"searches": 5, "fetches": 5}},
        "warnings": [], "gates": {"G0": "off", "G1": "on", "G2": "on"},
    }
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc cho self-test")
    (tmp / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    claims = [
        {"claim_id": "C-S01-001", "section": "S01", "text": "Alpha có cơ chế A.", "key": True,
         "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"},
                     {"url": "https://docs.example.net/b", "tier": "T2", "accessed": "2026-12-15"}],
         "independent_sources": 2, "confidence": 1.0, "status": "verified", "as_of": None},
        {"claim_id": "C-S02-001", "section": "S02", "text": "Beta có cơ chế B.", "key": True,
         "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"},
                     {"url": "https://docs.example.net/b", "tier": "T2", "accessed": "2026-12-15"}],
         "independent_sources": 2, "confidence": 1.0, "status": "verified", "as_of": None},
    ]
    (tmp / "claims.jsonl").write_text("\n".join(json.dumps(c) for c in claims) + "\n", encoding="utf-8")
    sources = [
        {"source_id": "S-0001", "url": "https://example.org/a", "canonical_url": "https://example.org/a",
         "domain": "example.org", "tier": "T1", "accessed_at": "2026-12-15", "status": "active"},
        {"source_id": "S-0002", "url": "https://docs.example.net/b", "canonical_url": "https://docs.example.net/b",
         "domain": "example.net", "tier": "T2", "accessed_at": "2026-12-15", "status": "active"},
    ]
    (tmp / "sources.jsonl").write_text("\n".join(json.dumps(s) for s in sources) + "\n", encoding="utf-8")
    glossary = {"glossary": [
        {"term": "Alpha", "introduced_in": "S01", "chapters_using": ["S01"], "status": "verified"},
        {"term": "Beta", "introduced_in": "S02", "chapters_using": ["S02"], "status": "verified"},
    ]}
    (tmp / "glossary.yaml").write_text(yaml.safe_dump(glossary, allow_unicode=True), encoding="utf-8")
    return tmp


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []

    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_make_run(Path(tmp)))
        checks.append(("baseline_pass", rep["status"] == "pass"))

    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        outline = (path / "outline.md").read_text(encoding="utf-8").replace("prerequisites: [S01]", "prerequisites: [S02]")
        (path / "outline.md").write_text(outline, encoding="utf-8")
        rep = run(path)
        checks.append(("cycle_detected", any(g["id"] == "QG-02" and g["status"] == "fail" for g in rep["gates"])))

    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        claims = [json.loads(line) for line in (path / "claims.jsonl").read_text(encoding="utf-8").splitlines()]
        claims[1]["confidence"] = 0.3
        (path / "claims.jsonl").write_text("\n".join(json.dumps(c) for c in claims) + "\n", encoding="utf-8")
        rep = run(path)
        checks.append(("low_key_claim_detected", any(g["id"] == "QG-05" and g["status"] == "fail" for g in rep["gates"])))

    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        chapter = path / "report" / "S01-alpha.md"
        chapter.write_text(chapter.read_text(encoding="utf-8").replace("## Ví dụ", "## Vi du"), encoding="utf-8")
        rep = run(path)
        checks.append(("missing_heading_detected", any(g["id"] == "QG-09" and g["status"] == "fail" for g in rep["gates"])))

    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        config = yaml.safe_load((path / "config.resolved.yaml").read_text(encoding="utf-8"))
        config["params"]["words_per_section"] = [10000, 20000]
        (path / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
        rep = run(path)
        checks.append(("word_count_detected", any(g["id"] == "QG-08" and g["status"] == "fail" for g in rep["gates"])))

    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_make_run(Path(tmp)), enable_extended=False)
        checks.append(("extended_disabled_skipped",
                       all(any(g["id"] == qg and g["status"] == "skipped" for g in rep["gates"])
                           for qg in ("QG-13", "QG-14"))))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(_make_run(Path(tmp)), enable_extended=True)
        checks.append(("extended_baseline", rep["status"] == "pass"
                       and any(g["id"] == "QG-13" and g["status"] == "pass" for g in rep["gates"])))
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        chapter = path / "report" / "S01-alpha.md"
        chapter.write_text(chapter.read_text(encoding="utf-8").replace("với 3 trạng thái ", "với ba trạng thái "),
                           encoding="utf-8")
        rep = run(path, enable_extended=True)
        checks.append(("extended_qg13_numeric_example",
                       any(g["id"] == "QG-13" and g["status"] == "fail" for g in rep["gates"])))
    with tempfile.TemporaryDirectory() as tmp:
        path = _make_run(Path(tmp))
        chapter = path / "report" / "S01-alpha.md"
        chapter.write_text(chapter.read_text(encoding="utf-8").replace("[C-S01-001]", "[C-S01-999]", 1),
                           encoding="utf-8")
        rep = run(path, enable_extended=True)
        checks.append(("extended_qg14_traceability",
                       any(g["id"] == "QG-14" and g["status"] == "fail" for g in rep["gates"])))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Đo quality gate tất định cho DRP run")
    parser.add_argument("--run-dir")
    parser.add_argument("--out", help="qa/gates.json")
    extended = parser.add_mutually_exclusive_group()
    extended.add_argument("--enable-extended", "--enable-proposed", dest="enable_extended",
                          action="store_true", help="Bật QG-13/QG-14 (mặc định; alias cũ vẫn được nhận)")
    extended.add_argument("--disable-extended", dest="enable_extended",
                          action="store_false", help="Tắt QG-13/QG-14 cho lần chạy nhanh")
    parser.set_defaults(enable_extended=True)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.run_dir:
        parser.error("cần --run-dir hoặc --self-test")
    try:
        report = run(Path(args.run_dir), args.enable_extended)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        print(json.dumps({"tool": "run_gates", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out:
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
