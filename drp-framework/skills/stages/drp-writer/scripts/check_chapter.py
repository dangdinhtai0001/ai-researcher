#!/usr/bin/env python3
"""check_chapter.py - drp-writer

Tự kiểm một chương trước khi giao S5A:
- khuôn khối theo configs/block-policy.yaml (profile, kind, depth, goal, aids);
- độ dài ±10%, citation tồn tại, key claim được trích, nhãn 'chưa xác minh',
  giới hạn trích, glossary, self-check;
- mạch lập luận: câu hỏi trung tâm xuyên khối, câu cầu nối, tiểu mục cơ chế,
  vị trí sai lầm thường gặp, ví dụ là case có phân tích;
- profile report: tóm tắt có luận điểm, phát hiện có tiểu mục + citation,
  bằng chứng đối lập có nội dung.

Chạy:
  python check_chapter.py --chapter report/S01-x.md --config config.resolved.yaml \
      --claims claims.jsonl --glossary glossary.yaml \
      [--block-policy configs/block-policy.yaml] [--outline outline.md]
  python check_chapter.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import math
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
META_RE = re.compile(r"<!--\s*drp-meta:\s*([^>]*?)\s*-->", re.I)
H2_RE = re.compile(r"^##\s+(.+?)\s*$", re.M)
H3_RE = re.compile(r"^###\s+(.+?)\s*$", re.M)
FIELD_RE = re.compile(r"^-\s*([a-z_]+):\s*(.*)$")
SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)\s*[—–-]\s*(.+)$")

BRIDGE_MARKERS = (
    "vì ", "do đó", "như vậy", "điều này", "hệ quả", "nói cách khác", "tuy nhiên",
    "ngược lại", "từ đó", "câu hỏi", "trả lời", "tiếp theo", "quay lại",
    "như đã thấy", "trong khi đó", "để trả lời", "nhìn từ",
)
FORBIDDEN_H3 = {
    "định nghĩa", "lịch sử", "vấn đề mở", "vấn đề còn mở", "tổng quan", "khái niệm",
    "ví dụ", "cơ chế", "kết luận", "giới thiệu", "bối cảnh", "mục tiêu", "tóm tắt",
}
ANALYZE_RE = re.compile(
    r"(điều này (cho thấy|chứng minh|minh họa|giải thích|phủ nhận|nghĩa là)|"
    r"hệ quả là|kết luận rút ra|điểm mấu chốt|điều đó có nghĩa)", re.I)
COUNTERFACTUAL_RE = re.compile(
    r"(nếu .{3,120}? thì |ngược lại|thay vì|nếu không|khi thay đổi|giả sử đổi|"
    r"nếu tăng|nếu giảm)", re.I | re.S)
STOPWORDS = set("""của và là có cho trong một những các khi thì vì nên nào ai gì mà để từ tới
trên dưới ra vào với không được cái này đó kia như vậy thế luôn chỉ còn lại đã đang sẽ bị bởi
tại theo đến hơn nữa rất nhiều ít mỗi cùng nhau hay hoặc nếu thì""".split())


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


# ---------------------------------------------------------------------------
# Block policy
# ---------------------------------------------------------------------------

FALLBACK_POLICY = {
    "profiles": {
        "learning": {
            "block_order": ["Mục tiêu học", "Tiền đề", "Trực giác", "Cơ chế chi tiết",
                            "Ví dụ", "Sai lầm thường gặp", "Tự kiểm tra", "Đọc thêm"],
            "always": ["Mục tiêu học", "Tiền đề", "Cơ chế chi tiết", "Đọc thêm"],
            "kinds": {"concept": {"required": ["Trực giác", "Ví dụ", "Tự kiểm tra"],
                                  "optional": ["Sai lầm thường gặp"]}},
            "rules": [
                {"when": {"depth_min": 2}, "require": ["Sai lầm thường gặp"]},
                {"when": {"learner_level": "novice"}, "require": ["Trực giác"]},
            ],
        },
        "report": {
            "block_order": ["Tóm tắt", "Câu hỏi & bối cảnh", "Phương pháp", "Phát hiện",
                            "Bằng chứng đối lập & giới hạn", "Thảo luận", "Câu hỏi mở",
                            "Nguồn tham khảo"],
            "always": ["Tóm tắt", "Câu hỏi & bối cảnh", "Phương pháp", "Phát hiện",
                       "Bằng chứng đối lập & giới hạn", "Nguồn tham khảo"],
            "kinds": {"default": {"required": ["Thảo luận", "Câu hỏi mở"], "optional": []}},
            "rules": [],
        },
    }
}


def load_block_policy(path: Path | None) -> dict:
    if yaml is None:
        return FALLBACK_POLICY
    candidates = []
    if path:
        candidates.append(path)
    for parent in Path(__file__).resolve().parents:
        candidates.append(parent / "configs" / "block-policy.yaml")
    for cand in candidates:
        if cand.exists():
            data = yaml.safe_load(cand.read_text(encoding="utf-8")) or {}
            if data.get("profiles"):
                return data
    return FALLBACK_POLICY


def required_blocks(policy: dict, profile: str, kind: str, params: dict) -> tuple[set[str], set[str], list[str]]:
    profiles = policy.get("profiles") or {}
    prof = profiles.get(profile) or profiles.get("learning") or {}
    required = set(prof.get("always") or [])
    kinds = prof.get("kinds") or {}
    kind_cfg = kinds.get(kind) or kinds.get("default") or {}
    required |= set(kind_cfg.get("required") or [])
    optional = set(kind_cfg.get("optional") or [])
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
    return required, optional, list(prof.get("block_order") or [])


# ---------------------------------------------------------------------------
# Text helpers
# ---------------------------------------------------------------------------

def chapter_meta(text: str) -> dict:
    match = META_RE.search(text)
    meta: dict = {}
    if match:
        for part in match.group(1).split():
            if "=" in part:
                key, value = part.split("=", 1)
                meta[key.strip().lower()] = value.strip()
    return meta


def split_blocks(text: str) -> dict[str, str]:
    blocks: dict[str, str] = {}
    matches = list(H2_RE.finditer(text))
    for i, match in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(text)
        blocks[match.group(1).strip()] = text[match.end():end]
    return blocks


def paragraphs(block: str) -> list[str]:
    return [p.strip() for p in re.split(r"\n\s*\n", block) if p.strip()]


def mechanism_paragraphs(block: str) -> list[str]:
    return [p for p in paragraphs(block) if not p.startswith("### ")]


def h3_headings(block: str) -> list[str]:
    return [h.strip() for h in H3_RE.findall(block)]


def content_words(text: str) -> list[str]:
    return [w for w in re.findall(r"\w+", text.lower())
            if len(w) >= 3 and w not in STOPWORDS]


def question_anchor(question: str) -> list[str]:
    return content_words(question)[:6]


def _anchor_threshold(anchor: list[str]) -> int:
    return max(2, min(3, math.ceil(0.5 * len(anchor))))


def references_question(text: str, anchor: list[str]) -> bool:
    if not anchor:
        return False
    low = text.lower()
    hits = sum(1 for word in anchor if word in low)
    return hits >= _anchor_threshold(anchor)


def locate_question(text: str, anchor: list[str], offset: int = 0) -> int:
    """Vị trí ước lượng của câu hỏi trong text, tìm từ offset; -1 nếu không thấy."""
    if not anchor:
        return -1
    low = text.lower()
    need = _anchor_threshold(anchor)
    positions = []
    for word in anchor:
        pos = low.find(word, offset)
        if pos >= 0:
            positions.append(pos)
    if len(positions) >= need:
        return min(positions)
    return -1


def central_question(intuition: str) -> str:
    match = re.search(r"Câu hỏi trung tâm\s*:\s*(.+?)(?:\n\n|\n|$)", intuition, re.I)
    if match:
        return match.group(1).strip()
    sentences = re.split(r"(?<=[.!?])\s+", intuition.strip())
    questions = [s.strip() for s in sentences if s.strip().endswith("?")]
    return questions[-1] if questions else ""


def normalize_heading(heading: str) -> str:
    heading = re.sub(r"^[\d.)\s]+", "", heading.strip())
    return heading.strip(" :.-–—").lower()


def parse_outline_sections(text: str) -> dict[str, dict]:
    sections: dict[str, dict] = {}
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            current = {"id": match.group(1), "title": match.group(2).strip()}
            sections[current["id"]] = current
            continue
        if current:
            field = FIELD_RE.match(line.strip())
            if field:
                current[field.group(1)] = field.group(2).strip()
    return sections


def parse_steps(value: str) -> list[dict]:
    steps = []
    for group in value.split("->"):
        group = group.strip()
        if not group:
            continue
        steps.append({"raw": group, "ids": re.findall(r"C-S\d{2}[a-z]?-\d{3}", group)})
    return steps


# ---------------------------------------------------------------------------
# Checks
# ---------------------------------------------------------------------------

def check_block_policy(blocks: dict[str, str], policy: dict, profile: str, kind: str,
                       params: dict) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    required, optional, order = required_blocks(policy, profile, kind, params)
    present = set(blocks)
    for name in sorted(required):
        if name not in present:
            errors.append(_err("QG-09", f"Thiếu khối bắt buộc: {name}", f"{profile}/{kind}"))
    for name in present:
        if order and name in order:
            continue
        if name not in optional and name not in required:
            warnings.append(_warn("W-BLOCK-UNKNOWN", f"Khối không thuộc policy: {name}", profile))
    positions = [(order.index(name), name) for name in present if name in order]
    positions.sort()
    seen_order = [name for _, name in positions]
    for a, b in zip(seen_order, seen_order[1:]):
        if order.index(a) > order.index(b):
            errors.append(_err("QG-09", f"Khối {b} đứng trước {a} sai thứ tự", profile))
    return errors, warnings


def check_spine(blocks: dict[str, str], profile: str) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    if profile != "learning":
        return errors, warnings
    intuition = blocks.get("Trực giác", "")
    question = central_question(intuition)
    if not question:
        errors.append(_err("SPINE-01", "Trực giác chưa có câu hỏi trung tâm (câu hỏi hoặc 'Câu hỏi trung tâm:')", "Trực giác"))
        return errors, warnings
    if "câu hỏi trung tâm" not in intuition.lower():
        warnings.append(_warn("W-SPINE-LABEL", "Nên đánh dấu rõ 'Câu hỏi trung tâm: ...' để kiểm tự động", "Trực giác"))
    anchor = question_anchor(question)
    self_check = blocks.get("Tự kiểm tra", "")
    if self_check and "câu hỏi trung tâm" not in self_check.lower() and not references_question(self_check, anchor):
        errors.append(_err("SPINE-01", "Tự kiểm tra không quay lại câu hỏi trung tâm", "Tự kiểm tra"))
    return errors, warnings


def check_bridge(blocks: dict[str, str], profile: str) -> list[dict]:
    if profile != "learning":
        return []
    intuition = blocks.get("Trực giác", "")
    question = central_question(intuition)
    opening = "\n".join(mechanism_paragraphs(blocks.get("Cơ chế chi tiết", "")))[:400]
    if not opening.strip():
        return []
    anchor = question_anchor(question)
    low = opening.strip().lower()
    has_marker = low.startswith(BRIDGE_MARKERS)
    has_question = references_question(opening, anchor) if anchor else False
    if not (has_marker or has_question):
        return [_err("BRIDGE-01",
                     "Cơ chế mở đầu mà không nối với Trực giác: cần câu trả lời cho câu hỏi trung tâm "
                     "hoặc từ nối ('Vì…', 'Do đó…', 'Tuy nhiên…')",
                     "Cơ chế chi tiết")]
    return []


def check_mechanism_shape(blocks: dict[str, str], params: dict, profile: str) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    if profile != "learning":
        return errors, warnings
    mechanism = blocks.get("Cơ chế chi tiết", "")
    headings = h3_headings(mechanism)
    depth = int(params.get("depth_level", 1))
    mech_words = words(mechanism)
    if depth >= 3 and mech_words >= 500:
        if len(headings) < 3:
            errors.append(_err("MECH-01", f"Cơ chế có {len(headings)} tiểu mục (cần >= 3 ở depth {depth})", "Cơ chế chi tiết"))
        for heading in headings:
            norm = normalize_heading(heading)
            if norm in FORBIDDEN_H3:
                errors.append(_err("MECH-01", f"Tiểu mục là nhãn chủ đề thuần túy: {heading!r}", "Cơ chế chi tiết"))
            elif "?" not in heading and len(heading.split()) < 3:
                warnings.append(_warn("W-MECH-HEADING", f"Tiểu mục nên là câu hỏi hoặc khẳng định có vị từ: {heading!r}", "Cơ chế chi tiết"))
    return errors, warnings


def check_pitfalls(blocks: dict[str, str], params: dict, profile: str) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    if profile != "learning":
        return errors, warnings
    pit = blocks.get("Sai lầm thường gặp", "")
    if not pit:
        return errors, warnings
    bullets = re.findall(r"^-\s+(.+)$", pit, re.M)
    mech = mechanism_paragraphs(blocks.get("Cơ chế chi tiết", ""))
    remote = 0
    for bullet in bullets:
        cites = CITE_RE.findall(bullet)
        if not cites:
            errors.append(_err("PITFALL-01", "Mục sai lầm không có claim đỡ (citation)", "Sai lầm thường gặp"))
            continue
        positions = [i for i, para in enumerate(mech) if any(c in para for c in cites)]
        if positions:
            distance = len(mech) - 1 - max(positions)
            if distance > 3 and not re.search(r"(xem đoạn|ở trên|như đã thấy|ngay sau|phần trên)", bullet, re.I):
                remote += 1
                warnings.append(_warn("W-PITFALL-DISTANCE",
                                      f"Sai lầm cách cơ chế tương ứng {distance} đoạn; nên đặt gần hoặc thêm tham chiếu",
                                      "Sai lầm thường gặp"))
    if remote > 2:
        errors.append(_err("PITFALL-01", f"{remote} sai lầm tách khỏi ngữ cảnh cơ chế (> 2)", "Sai lầm thường gặp"))
    if len(bullets) > 4:
        warnings.append(_warn("W-PITFALL-COUNT", f"{len(bullets)} mục sai lầm; nên giữ 2–4 mục xuyên chương", "Sai lầm thường gặp"))
    return errors, warnings


def check_examples(blocks: dict[str, str], params: dict, profile: str) -> list[dict]:
    errors: list[dict] = []
    if profile != "learning":
        return errors
    block = blocks.get("Ví dụ", "")
    if not block:
        return errors
    units = [u for u in re.split(r"(?=^Ví dụ\s*\d+\s*[:.])", block, flags=re.M) if u.strip()]
    if len(units) <= 1:
        units = paragraphs(block)
    depth = int(params.get("depth_level", 1))
    for i, unit in enumerate(units, 1):
        if not ANALYZE_RE.search(unit):
            errors.append(_err("EXAMPLE-01", f"Ví dụ {i} chưa nói nó cho thấy điều gì ('Điều này cho thấy…')", "Ví dụ"))
        if depth >= 2 and not COUNTERFACTUAL_RE.search(unit):
            errors.append(_err("EXAMPLE-01", f"Ví dụ {i} chưa có phản chứng ('Nếu đổi X thì…', 'ngược lại…')", "Ví dụ"))
    return errors


def check_spine_outline(blocks: dict[str, str], outline_path: Path, section: str,
                        claims: dict[str, dict]) -> tuple[list[dict], list[dict]]:
    errors: list[dict] = []
    warnings: list[dict] = []
    sections = parse_outline_sections(outline_path.read_text(encoding="utf-8"))
    sec = sections.get(section)
    if not sec or "argument_steps" not in sec:
        warnings.append(_warn("W-SPINE-OUTLINE", "Outline chưa có argument_steps cho section này", section))
        return errors, warnings
    steps = parse_steps(sec["argument_steps"])
    if len(steps) < 3:
        errors.append(_err("SPINE-02", f"argument_steps có {len(steps)} bước (cần >= 3)", section))
    mechanism = blocks.get("Cơ chế chi tiết", "")
    if all(step["ids"] for step in steps):
        flat = [cid for step in steps for cid in step["ids"]]
        for cid in flat:
            if claims and cid not in claims:
                errors.append(_err("SPINE-02", f"Bước lập luận trỏ claim không tồn tại: {cid}", section))
            if not cid.startswith(f"C-{section}-"):
                errors.append(_err("SPINE-02", f"Bước lập luận trỏ claim của section khác: {cid}", section))
        positions = [mechanism.find(cid) for cid in flat]
        for cid, pos in zip(flat, positions):
            if pos < 0:
                errors.append(_err("SPINE-02", f"Claim của bước lập luận không được trích trong Cơ chế: {cid}", section))
        cited = [(cid, pos) for cid, pos in zip(flat, positions) if pos >= 0]
        for (cid_a, pos_a), (cid_b, pos_b) in zip(cited, cited[1:]):
            if pos_b < pos_a:
                errors.append(_err("SPINE-02", f"Thứ tự lập luận đảo: {cid_b} đứng trước {cid_a}", section))
    else:
        chunks = []
        pos = 0
        for part in re.split(r"(\n\s*\n)", mechanism):
            if part.strip():
                chunks.append((pos, part))
            pos += len(part)
        cursor = 0
        for i, step in enumerate(steps, 1):
            anchor = question_anchor(step["raw"])
            found = -1
            for start, chunk in chunks:
                if start + len(chunk) <= cursor:
                    continue
                offset = max(0, cursor - start)
                hit = locate_question(chunk, anchor, offset)
                if hit >= 0:
                    found = start + hit
                    break
            if found < 0:
                errors.append(_err("SPINE-02", f"Bước lập luận {i} không xuất hiện trong Cơ chế: {step['raw']!r}", section))
                break
            cursor = found + 1
    return errors, warnings


def check_report(blocks: dict[str, str], profile: str, kind: str) -> list[dict]:
    errors: list[dict] = []
    if profile != "report":
        return errors
    if kind in ("deep_dive", "default"):
        question = blocks.get("Câu hỏi của nhánh", "")
        if "?" not in question:
            errors.append(_err("REPORT-01", "Câu hỏi của nhánh chưa là một câu hỏi rõ ràng", "Câu hỏi của nhánh"))
        analysis = blocks.get("Phân tích chi tiết", "")
        headings = h3_headings(analysis)
        if len(headings) < 1:
            errors.append(_err("REPORT-02", "Phân tích chi tiết cần >= 1 tiểu mục ###", "Phân tích chi tiết"))
        parts = re.split(r"^###\s+.*$", analysis, flags=re.M)[1:]
        for i, part in enumerate(parts, 1):
            if not CITE_RE.search(part):
                errors.append(_err("REPORT-02", f"Tiểu mục phân tích {i} không có citation", "Phân tích chi tiết"))
        risk = blocks.get("Điểm nghẽn & rủi ro", "")
        if words(risk) < 40:
            errors.append(_err("REPORT-03", f"Điểm nghẽn & rủi ro chỉ {words(risk)} từ (cần >= 40)", "Điểm nghẽn & rủi ro"))
    elif kind == "synthesis":
        summary = blocks.get("Tóm tắt điều hành", "")
        if words(summary) > 200:
            errors.append(_err("REPORT-04", f"Tóm tắt điều hành {words(summary)} từ (> 200)", "Tóm tắt điều hành"))
        if "luận điểm" not in summary.lower():
            errors.append(_err("REPORT-04", "Tóm tắt điều hành chưa nêu 'Luận điểm:' rõ ràng", "Tóm tắt điều hành"))
        tradeoff = blocks.get("Trade-off", "")
        if words(tradeoff) < 40:
            errors.append(_err("REPORT-05", f"Trade-off chỉ {words(tradeoff)} từ (cần >= 40)", "Trade-off"))
        recommendation = blocks.get("Khuyến nghị hành động", "").lower()
        for tag in ("ngay lập tức", "ngắn hạn", "dài hạn"):
            if tag not in recommendation:
                errors.append(_err("REPORT-06", f"Khuyến nghị thiếu mức ưu tiên {tag!r}", "Khuyến nghị hành động"))
    elif kind == "context":
        if words(blocks.get("Hiện trạng", "")) < 60:
            errors.append(_err("REPORT-07", "Hiện trạng quá ngắn (cần >= 60 từ)", "Hiện trạng"))
        if not blocks.get("Hệ quả cho câu hỏi chính", "").strip():
            errors.append(_err("REPORT-07", "Thiếu Hệ quả cho câu hỏi chính", "Hệ quả cho câu hỏi chính"))
    elif kind == "scope":
        if words(blocks.get("Cách tiếp cận & hạn chế", "")) < 40:
            errors.append(_err("REPORT-08", "Cách tiếp cận & hạn chế quá ngắn (cần >= 40 từ)", "Cách tiếp cận & hạn chế"))
    return errors


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

def run(chapter_path: Path, config_path: Path | None = None,
        claims_path: Path | None = None, glossary_path: Path | None = None,
        block_policy_path: Path | None = None,
        outline_path: Path | None = None) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    warnings: list[dict] = []
    text = chapter_path.read_text(encoding="utf-8")
    section = chapter_path.name[:3]
    params: dict = {}
    if config_path and config_path.exists():
        params = (yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}).get("params", {})
    profile = params.get("output_profile", "learning")
    meta = chapter_meta(text)
    kind = meta.get("kind", "concept" if profile == "learning" else "deep_dive")
    if meta.get("profile") and meta["profile"] != profile:
        warnings.append(_warn("W-META-PROFILE", f"Meta profile={meta['profile']} khác config {profile}", section))

    blocks = split_blocks(text)
    policy = load_block_policy(block_policy_path)

    block_errors, block_warnings = check_block_policy(blocks, policy, profile, kind, params)
    errors.extend(block_errors)
    warnings.extend(block_warnings)

    spine_errors, spine_warnings = check_spine(blocks, profile)
    errors.extend(spine_errors)
    warnings.extend(spine_warnings)
    errors.extend(check_bridge(blocks, profile))
    mech_errors, mech_warnings = check_mechanism_shape(blocks, params, profile)
    errors.extend(mech_errors)
    warnings.extend(mech_warnings)
    pit_errors, pit_warnings = check_pitfalls(blocks, params, profile)
    errors.extend(pit_errors)
    warnings.extend(pit_warnings)
    errors.extend(check_examples(blocks, params, profile))
    errors.extend(check_report(blocks, profile, kind))
    if outline_path and outline_path.exists():
        outline_errors, outline_warnings = check_spine_outline(blocks, outline_path, section, {})
        errors.extend(outline_errors)
        warnings.extend(outline_warnings)

    total = words(text)
    wmin, wmax = params.get("words_per_section", [0, 10**9])
    if not (wmin * 0.9 <= total <= wmax * 1.1):
        errors.append(_err("QG-08", f"{total} từ ngoài [{wmin * 0.9:.0f}, {wmax * 1.1:.0f}]", section))

    if profile == "learning" and "Cơ chế chi tiết" in blocks:
        mech_words = words(blocks["Cơ chế chi tiết"])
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
        block = blocks.get("Tự kiểm tra", "")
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
        "checked": {"section": section, "profile": profile, "kind": kind, "words": total,
                    "citations": len(citations), "quoted_words": quote_words,
                    "blocks": len(blocks), "mechanism_h3": len(h3_headings(blocks.get("Cơ chế chi tiết", "")))},
        "errors": errors, "warnings": warnings,
    }


# ---------------------------------------------------------------------------
# Self-test
# ---------------------------------------------------------------------------

VALID = """# S01 — Alpha

<!-- drp-meta: profile=learning kind=mechanism -->

## Mục tiêu học
- Giải thích được Alpha.

## Tiền đề
- Không có.

## Trực giác
Alpha giống như một nhà máy nhỏ có ba công đoạn. Câu hỏi trung tâm: vì sao Alpha cần ba bước?

## Cơ chế chi tiết

Vì sao Alpha cần ba bước? Vì mỗi bước trả lời một câu hỏi khác nhau, Alpha tách thu thập, xử lý và trả kết quả [C-S01-001]. Nếu gộp ba bước thì lỗi ở đâu cũng khó định vị [C-S01-002]. Bước thứ ba ghi kết quả ra ngoài [C-S01-003].

## Ví dụ
Ví dụ 1: chạy Alpha với đầu vào 3 byte. Trace cho thấy bước một đọc 3 byte, bước hai chuẩn hóa, bước ba ghi ra. Điều này cho thấy mỗi bước quan sát được riêng [C-S01-001]. Nếu đổi đầu vào thành 0 byte thì bước hai không chạy, nên trace rỗng là dấu hiệu đầu vào rỗng chứ không phải lỗi [C-S01-002].

## Sai lầm thường gặp
- Bỏ bước hai vì dữ liệu nhỏ. Như đã thấy ở trên, bước hai là nơi chuẩn hóa định dạng [C-S01-002].

## Tự kiểm tra
1. Nhớ lại: câu hỏi trung tâm của chương là gì?
2. Vận dụng: nếu bỏ bước hai thì hỏng ở đâu?
3. Nhớ lại: mỗi bước có thể quan sát bằng gì?

## Đọc thêm
- https://example.org/a
"""

REPORT = """# S01 — Alpha

<!-- drp-meta: profile=report kind=deep_dive -->

## Câu hỏi của nhánh
Alpha có thực sự rẻ hơn Beta ở mọi mức tải không?

## Phân tích chi tiết
### Ở tải thấp
Alpha chờ 2 ms so với 3 ms của Beta [C-S01-001].
### Ở tải cao
Alpha chờ 40 ms so với 25 ms của Beta [C-S01-002].

## Bảng so sánh hoặc ma trận
| Tiêu chí | Alpha | Beta |
|---|---|---|
| Chờ ở tải 10% | 2 ms [C-S01-001] | 3 ms [C-S01-001] |
| Chờ ở tải 90% | 40 ms [C-S01-002] | 25 ms [C-S01-002] |

## Điểm nghẽn & rủi ro
Alpha có overhead cố định thấp nhưng hàng đợi phình nhanh khi tải cao, nên con số 40 ms là giới hạn dưới của độ trễ thực tế khi CPU bị chia sẻ; kết quả đo trên một máy nên rủi ro ngoại suy sang máy khác chưa được kiểm chứng.

## Điều chỉnh nhận thức
Giả thuyết Alpha luôn rẻ hơn chỉ đúng ở tải thấp [C-S01-001] [C-S01-002].
"""

SYNTHESIS = """# S02 — Tổng hợp

<!-- drp-meta: profile=report kind=synthesis -->

## Tóm tắt điều hành
Luận điểm: Alpha rẻ hơn ở tải thấp và đắt hơn ở tải cao, nên chọn theo tải mục tiêu chứ không theo trung bình.
- Ở tải 10%, Alpha chờ 2 ms so với 3 ms [C-S01-001].
- Ở tải 90%, Alpha chờ 40 ms so với 25 ms [C-S01-002].

## Trade-off
Chọn Alpha mua độ trễ thấp ở tải nhẹ nhưng trả giá hàng đợi dài khi tải cao; chọn Beta ngược lại. Quyết định phụ thuộc phân bố tải mục tiêu và mức chịu đuôi trễ của ứng dụng. Nếu tải gần như luôn thấp, Alpha thắng rõ; nếu tải dao động mạnh, Beta an toàn hơn.

## Khuyến nghị hành động
### Ngay lập tức
Đo lại trên workload thật trước khi đổi mặc định.
### Ngắn hạn
Đặt cảnh báo độ trễ đuôi nếu chọn Alpha.
### Dài hạn
Kiểm tra lại khi số nhân tăng hoặc kernel đổi bộ lập lịch.

## Câu hỏi mở / bước tiếp theo
Alpha có giữ lợi thế khi số nhân tăng lên 128 không?
"""

OUTLINE = """## S01 — Alpha
- objective: Giải thích được Alpha.
- prerequisites: []
- maps_to: "Alpha"
- structural_sources: [https://example.org/a]
- kind: mechanism
- central_question: Vì sao Alpha cần ba bước?
- thesis: Ba bước tách được ba câu hỏi khác nhau.
- argument_steps: C-S01-001 -> C-S01-002 -> C-S01-003
"""

PAD = ("Đoạn bổ sung: mỗi bước của Alpha được thiết kế để trả lời một câu hỏi riêng "
       "và có thể quan sát độc lập [C-S01-001].")

QUESTION_OUTLINE = OUTLINE.replace(
    "- argument_steps: C-S01-001 -> C-S01-002 -> C-S01-003",
    "- argument_steps: vì sao nhà máy cần ba dây chuyền? -> điều gì xảy ra nếu thiếu kho nguyên liệu? -> ai giữ chìa khóa kho?")

QUESTION_CHAPTER = VALID.replace(
    "Vì sao Alpha cần ba bước? Vì mỗi bước trả lời một câu hỏi khác nhau, Alpha tách thu thập, xử lý và trả kết quả [C-S01-001]. Nếu gộp ba bước thì lỗi ở đâu cũng khó định vị [C-S01-002]. Bước thứ ba ghi kết quả ra ngoài [C-S01-003].",
    "Vì sao nhà máy cần ba dây chuyền? Vì mỗi dây chuyền làm một công đoạn khác nhau [C-S01-001].\n\n"
    "Điều gì xảy ra nếu thiếu kho nguyên liệu? Khi kho cạn, cả ba dây chuyền dừng vì nguyên liệu chung [C-S01-002].\n\n"
    "Ai giữ chìa khóa kho? Người quản kho giữ chìa khóa duy nhất [C-S01-003].")

VALID_D3 = VALID.replace(
    "## Tự kiểm tra",
    "## So sánh phương án & trade-off\nAlpha so với Beta: ít bước hơn nhưng chậm hơn [C-S01-001].\n\n"
    "## Điều kiện biên & hệ quả\nVới đầu vào rỗng, Alpha trả ngay; hệ quả là trace rỗng [C-S01-002].\n\n"
    "## Tự kiểm tra").replace("## Ví dụ", (PAD + "\n\n") * 25 + "## Ví dụ")


def _fixture(tmp: Path, chapter: str = VALID, depth: int = 2, learner: str = "novice",
             profile: str = "learning", aids=("glossary", "self_check"),
             wmin: int | None = None, wmax: int | None = None,
             outline: str | None = None) -> tuple:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    path = tmp / "S01-alpha.md"
    path.write_text(chapter, encoding="utf-8")
    total = words(chapter)
    config = {"params": {
        "words_per_section": [wmin if wmin is not None else total - 30,
                              wmax if wmax is not None else total + 30],
        "depth_level": depth, "learner_level": learner, "study_aids": list(aids),
        "goal": "understand", "output_profile": profile, "preset": "standard"}}
    (tmp / "config.resolved.yaml").write_text(yaml.safe_dump(config, allow_unicode=True), encoding="utf-8")
    (tmp / "claims.jsonl").write_text(
        json.dumps({"claim_id": "C-S01-001", "section": "S01", "text": "Alpha A.", "key": True,
                    "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"}],
                    "confidence": 1.0, "status": "verified", "as_of": None}) + "\n" +
        json.dumps({"claim_id": "C-S01-002", "section": "S01", "text": "Alpha B.", "key": False,
                    "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"}],
                    "confidence": 1.0, "status": "verified", "as_of": None}) + "\n" +
        json.dumps({"claim_id": "C-S01-003", "section": "S01", "text": "Alpha C.", "key": False,
                    "sources": [{"url": "https://example.org/a", "tier": "T1", "accessed": "2026-12-15"}],
                    "confidence": 1.0, "status": "verified", "as_of": None}) + "\n",
        encoding="utf-8")
    (tmp / "glossary.yaml").write_text(yaml.safe_dump({"glossary": [
        {"term": "Alpha", "aliases": ["alpha"]}]}, allow_unicode=True), encoding="utf-8")
    outline_path = None
    if outline is not None:
        outline_path = tmp / "outline.md"
        outline_path.write_text(outline, encoding="utf-8")
    return (path, tmp / "config.resolved.yaml", tmp / "claims.jsonl",
            tmp / "glossary.yaml", None, outline_path)


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        checks.append(("valid_chapter", run(*_fixture(Path(tmp)))["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace("## Ví dụ", "## Vi du")))
        checks.append(("missing_heading", any(e["code"] == "QG-09" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), wmin=10000, wmax=20000))
        checks.append(("word_count", any(e["code"] == "QG-08" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace("[C-S01-001]", "[C-S01-999]", 1)))
        checks.append(("unknown_citation", any(e["code"] == "QG-03" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        long_quote = '"' + " ".join(["word"] * 20) + '"'
        rep = run(*_fixture(Path(tmp), chapter=VALID + "\n" + long_quote + "\n"))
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
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace("Alpha", "**Zeta**", 1)))
        checks.append(("unknown_bold_warning", any(w["code"] == "W-BOLD" for w in rep["warnings"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace(
            "Câu hỏi trung tâm: vì sao Alpha cần ba bước?", "")))
        checks.append(("spine_missing_question", any(e["code"] == "SPINE-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace(
            "Vì sao Alpha cần ba bước? Vì mỗi bước trả lời một câu hỏi khác nhau, Alpha tách thu thập, xử lý và trả kết quả [C-S01-001]. Nếu gộp ba bước thì lỗi ở đâu cũng khó định vị [C-S01-002]. Bước thứ ba ghi kết quả ra ngoài [C-S01-003].",
            "Cơ chế của chương gồm ba phần [C-S01-001].")))
        checks.append(("bridge_missing", any(e["code"] == "BRIDGE-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID_D3, depth=3))
        checks.append(("mech_h3_missing", any(e["code"] == "MECH-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), depth=3))
        checks.append(("block_policy_depth3", any(
            e["code"] == "QG-09" and "So sánh phương án" in e["message"] for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace(
            "Như đã thấy ở trên, bước hai là nơi chuẩn hóa định dạng [C-S01-002].",
            "Bước hai là nơi chuẩn hóa định dạng.")))
        checks.append(("pitfall_without_claim", any(e["code"] == "PITFALL-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=VALID.replace(
            "Nếu đổi đầu vào thành 0 byte thì bước hai không chạy, nên trace rỗng là dấu hiệu đầu vào rỗng chứ không phải lỗi [C-S01-002].",
            "Trace rỗng là dấu hiệu đầu vào rỗng [C-S01-002].")))
        checks.append(("example_without_counterfactual", any(e["code"] == "EXAMPLE-01" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), profile="report", learner="intermediate",
                            chapter=REPORT, aids=("glossary",)))
        checks.append(("report_valid", rep["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), profile="report", learner="intermediate",
                            chapter=SYNTHESIS, aids=("glossary",)))
        checks.append(("report_synthesis_valid", rep["status"] == "pass"))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), profile="report", learner="intermediate",
                            chapter=SYNTHESIS.replace("Luận điểm:", ""), aids=("glossary",)))
        checks.append(("report_missing_thesis", any(e["code"] == "REPORT-04" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), profile="report", learner="intermediate",
                            chapter=SYNTHESIS.replace("### Dài hạn", "### Sau này"), aids=("glossary",)))
        checks.append(("report_missing_recommendations", any(e["code"] == "REPORT-06" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), outline=OUTLINE))
        checks.append(("spine_outline_order_ok", not any(e["code"] == "SPINE-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), outline=OUTLINE.replace(
            "C-S01-001 -> C-S01-002 -> C-S01-003", "C-S01-002 -> C-S01-001 -> C-S01-003")))
        checks.append(("spine_outline_order_bad", any(e["code"] == "SPINE-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=QUESTION_CHAPTER, outline=QUESTION_OUTLINE))
        checks.append(("spine_outline_questions_ok", not any(e["code"] == "SPINE-02" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), chapter=QUESTION_CHAPTER, outline=QUESTION_OUTLINE.replace(
            "vì sao nhà máy cần ba dây chuyền? -> điều gì xảy ra nếu thiếu kho nguyên liệu?",
            "điều gì xảy ra nếu thiếu kho nguyên liệu? -> vì sao nhà máy cần ba dây chuyền?")))
        checks.append(("spine_outline_questions_bad", any(e["code"] == "SPINE-02" for e in rep["errors"])))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Tự kiểm một chương của Writer")
    parser.add_argument("--chapter")
    parser.add_argument("--config")
    parser.add_argument("--claims")
    parser.add_argument("--glossary")
    parser.add_argument("--block-policy")
    parser.add_argument("--outline")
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
                     Path(args.glossary) if args.glossary else None,
                     Path(args.block_policy) if args.block_policy else None,
                     Path(args.outline) if args.outline else None)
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
