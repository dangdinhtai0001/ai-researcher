#!/usr/bin/env python3
"""resolve_config.py - drp-intake

Phân giải brief + preset + overrides thành config.resolved.yaml và kiểm tra C-01..C-08 (+ FW-01).
Đây là nguồn quyết định tất định của S0; LLM chỉ diễn giải lỗi/cảnh báo cho người dùng.

Chạy:
  python resolve_config.py --brief brief.yaml --presets ../../configs/presets.yaml \
      --out config.resolved.yaml [--overrides '{"depth_level": 3}'] [--date 2026-12-15]
  python resolve_config.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 vi phạm ràng buộc, 2 input error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

FRAMEWORK_VERSION = "1.0.0"
# Ngưỡng của framework (ngoài SPEC): cảnh báo chương quá ngắn theo depth.
WORD_FLOOR = {1: 300, 2: 600, 3: 1000, 4: 1500}
# Hạn mức con cho S1 trong 20% dự phòng (DRP-SPEC-001 §8.1).
S1_CAP_SEARCH = 10
S1_CAP_FETCH = 10
# Số loại câu hỏi bắt buộc theo depth (DRP-SPEC-001 §3.2).
MANDATORY_TYPES = {1: 2, 2: 4, 3: 5, 4: 8}

ALLOWED_KEYS = {
    "spec_version", "run_id", "topic", "goal", "learner_level", "prior_knowledge", "in_scope",
    "out_of_scope", "seed_sources", "preset", "overrides", "depth_level", "max_sections",
    "research_questions_per_section", "sources_per_section_min", "min_sources_per_claim",
    "source_tiers_allowed", "recency_window_years", "verification_rounds",
    "gap_fill_max_iterations", "words_per_section", "language", "style", "study_aids",
    "output_format", "budget", "human_gates", "output_profile", "citation_style",
}

DEFAULTS = {
    "goal": "understand", "learner_level": "novice", "prior_knowledge": [], "in_scope": [],
    "out_of_scope": [], "seed_sources": [], "preset": "standard", "min_sources_per_claim": 2,
    "source_tiers_allowed": ["T1", "T2", "T3"], "recency_window_years": None,
    "language": "vi", "style": "intuition_first", "study_aids": ["glossary", "self_check"],
    "output_format": "md", "human_gates": ["outline", "final"],
    "output_profile": "learning", "citation_style": "claim_id",
}


def slugify(text: str, max_len: int = 50) -> str:
    text = unicodedata.normalize("NFD", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
    text = text.replace("đ", "d").replace("Đ", "D")
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:max_len].rstrip("-") or "research"


def _pair(values, fallback):
    if not isinstance(values, (list, tuple)) or len(values) != 2:
        return fallback
    return [int(values[0]), int(values[1])]


def mandatory_types(depth: int, goal: str) -> int:
    """Số loại câu hỏi bắt buộc theo DRP-SPEC-001 §3.2 + §3.6."""
    count = MANDATORY_TYPES.get(max(1, min(4, depth)), 2)
    if goal == "design" and depth == 2:
        count = 5  # design thêm tradeoff từ depth 2
    return count


def resolve(brief: dict, presets_doc: dict, cli_overrides: dict | None = None,
            today: date | None = None):
    errors: list[tuple[str, str]] = []
    warnings: list[tuple[str, str]] = []
    cli_overrides = cli_overrides or {}
    if not isinstance(brief, dict):
        return None, [("E-BRIEF", "brief phải là object")], []

    unknown = set(brief) - ALLOWED_KEYS
    if unknown:
        errors.append(("E-KEY", f"Khóa không hợp lệ: {sorted(unknown)}"))
        return None, errors, warnings
    topic = brief.get("topic")
    if not topic:
        errors.append(("E-TOPIC", "Thiếu topic (bắt buộc)"))
    elif not 3 <= len(str(topic)) <= 200:
        errors.append(("E-TOPIC", "topic phải dài 3-200 ký tự"))

    brief_overrides = brief.get("overrides") or {}
    if not isinstance(brief_overrides, dict):
        errors.append(("E-OVERRIDES", "overrides phải là object"))
        brief_overrides = {}
    duplicates = set(brief) & set(brief_overrides)
    if duplicates:
        errors.append(("E-DUP", f"Khóa xuất hiện cả top-level và overrides: {sorted(duplicates)}"))
    for label, keys in (("brief.overrides", brief_overrides), ("cli", cli_overrides)):
        bad = set(keys) - ALLOWED_KEYS
        if bad:
            errors.append(("E-OVERRIDE-KEY", f"{label} có khóa không hợp lệ: {sorted(bad)}"))
    if errors:
        return None, errors, warnings

    preset_name = brief.get("preset", "standard")
    preset = (presets_doc.get("presets") or {}).get(preset_name)
    if preset is None:
        return None, [("E-PRESET", f"Preset không tồn tại: {preset_name}")], warnings

    params = dict(DEFAULTS)
    params.update(presets_doc.get("defaults") or {})
    params.update(preset)
    for key, value in brief.items():
        if key not in {"spec_version", "run_id", "overrides", "budget"}:
            params[key] = value
    params.update(brief_overrides)
    params.update(cli_overrides)

    budget = dict(preset.get("budget") or {})
    for layer in (brief.get("budget"), brief_overrides.get("budget"), cli_overrides.get("budget")):
        if isinstance(layer, dict):
            budget.update(layer)
    params["budget"] = budget

    params["max_sections"] = _pair(params.get("max_sections"), [3, 60])
    params["research_questions_per_section"] = _pair(params.get("research_questions_per_section"), [2, 10])
    params["words_per_section"] = _pair(params.get("words_per_section"), [150, 4000])
    params.setdefault("depth_level", 1)
    params.setdefault("verification_rounds", 0)
    params.setdefault("gap_fill_max_iterations", 0)

    def require(condition: bool, code: str, message: str) -> None:
        if not condition:
            errors.append((code, message))

    ms = params["max_sections"][1]
    rq = params["research_questions_per_section"][0]
    max_searches = int(budget.get("max_searches", 0))
    max_fetches = int(budget.get("max_fetches", 0))
    depth = int(params["depth_level"])

    if params["max_sections"][0] > params["max_sections"][1]:
        errors.append(("E-RANGE", "max_sections min > max"))
    if params["research_questions_per_section"][0] > params["research_questions_per_section"][1]:
        errors.append(("E-RANGE", "research_questions_per_section min > max"))
    if params["words_per_section"][0] > params["words_per_section"][1]:
        errors.append(("E-RANGE", "words_per_section min > max"))

    goal = params.get("goal", "understand")
    require(params["sources_per_section_min"] >= params["min_sources_per_claim"],
            "C-01", "sources_per_section_min phải >= min_sources_per_claim")
    require(not (depth >= 3 and params["verification_rounds"] < 1),
            "C-02", "depth_level >= 3 yêu cầu verification_rounds >= 1")
    require(ms * rq * 1.5 <= 0.8 * max_searches,
            "C-03", f"{ms} section x {rq} câu hỏi x 1.5 = {ms * rq * 1.5} > 0.8 x {max_searches}; "
                    f"tăng budget.max_searches hoặc giảm max_sections/độ rộng câu hỏi")
    require(ms * params["sources_per_section_min"] <= 0.8 * max_fetches,
            "C-06", f"{ms} section x {params['sources_per_section_min']} nguồn = {ms * params['sources_per_section_min']} "
                    f"> 0.8 x {max_fetches}; tăng budget.max_fetches hoặc giảm sources_per_section_min")
    required_types = mandatory_types(depth, goal)
    require(rq >= required_types,
            "C-07", f"research_questions_per_section.min {rq} < {required_types} loại câu hỏi bắt buộc "
                    f"của depth {depth} (goal={goal})")
    if params["words_per_section"][0] < WORD_FLOOR.get(depth, 0):
        warnings.append(("FW-01", f"words_per_section.min {params['words_per_section'][0]} < "
                                  f"WORD_FLOOR[{depth}] = {WORD_FLOOR.get(depth)} (ngưỡng framework, ngoài SPEC)"))

    gates = set(params.get("human_gates") or [])
    if not params.get("in_scope") and "outline" not in gates:
        gates.add("outline")
        params["human_gates"] = [g for g in ("brief", "outline", "final") if g in gates]
        warnings.append(("C-04", "in_scope rỗng: đã tự bật G1 (outline)"))

    max_parallel = int(budget.get("max_parallel", 1)) or 1
    waves = (ms + max_parallel - 1) // max_parallel
    time_limit = int(budget.get("time_limit_min", 0))
    if time_limit < 6 * waves:
        warnings.append(("C-05", f"time_limit_min {time_limit} < 6 x ⌈{ms}/{max_parallel}⌉ = {6 * waves}; "
                                 f"nên tăng thời gian (ước lượng lạc quan theo SPEC)"))
    if depth >= 3 and params.get("learner_level") == "novice":
        warnings.append(("C-08", "depth_level >= 3 với learner_level novice: nguy cơ QG-12 fail hàng loạt"))

    if errors:
        return None, errors, warnings

    run_id = brief.get("run_id", "auto")
    if run_id == "auto":
        run_id = f"{(today or date.today()).strftime('%Y%m%d')}-{slugify(str(topic))}"
    elif not re.match(r"^\d{8}-[a-z0-9-]+$", str(run_id)):
        return None, [("E-RUNID", f"run_id không hợp lệ: {run_id}")], warnings

    section_s = int(0.8 * max_searches)
    section_f = int(0.8 * max_fetches)
    reserve_s = max_searches - section_s
    reserve_f = max_fetches - section_f
    s1_s = min(S1_CAP_SEARCH, reserve_s)
    s1_f = min(S1_CAP_FETCH, reserve_f)
    config = {
        "run_id": run_id,
        "spec_version": str(brief.get("spec_version", "1.1")),
        "framework_version": FRAMEWORK_VERSION,
        "resolved_at": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "params": dict(sorted(params.items())),
        "budget_pools": {
            "s1_reserved": {"searches": s1_s, "fetches": s1_f},
            "section_work": {"searches": section_s, "fetches": section_f},
            "gap_fill_reserve": {"searches": reserve_s - s1_s, "fetches": reserve_f - s1_f},
        },
        "warnings": [f"{code}: {msg}" for code, msg in warnings],
        "gates": {
            "G0": "on" if "brief" in gates else "off",
            "G1": "on" if "outline" in gates else "off",
            "G2": "on" if "final" in gates else "off",
        },
        "config_hash": "sha256:" + hashlib.sha256(
            json.dumps(params, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest(),
    }
    return config, errors, warnings


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    presets = {
        "presets": {"standard": {
            "depth_level": 2, "max_sections": [10, 20], "research_questions_per_section": [4, 6],
            "sources_per_section_min": 4, "verification_rounds": 1, "gap_fill_max_iterations": 1,
            "words_per_section": [600, 1000],
            "budget": {"max_searches": 160, "max_fetches": 130, "max_parallel": 5, "time_limit_min": 90},
        }},
        "defaults": {"min_sources_per_claim": 2, "source_tiers_allowed": ["T1", "T2", "T3"],
                     "language": "vi", "style": "intuition_first", "study_aids": ["glossary", "self_check"],
                     "output_format": "md", "human_gates": ["outline", "final"]},
    }
    checks: list[tuple[str, bool]] = []

    config, errors, _ = resolve({"topic": "Hệ điều hành cơ bản"}, presets, today=date(2026, 12, 15))
    checks.append(("valid_minimal", not errors and config is not None))
    checks.append(("run_id_slug", config and config["run_id"] == "20261215-he-dieu-hanh-co-ban"))

    _, errors, _ = resolve({}, presets)
    checks.append(("missing_topic", any(code == "E-TOPIC" for code, _ in errors)))

    _, errors, _ = resolve({"topic": "X hợp lệ", "unknown_key": 1}, presets)
    checks.append(("unknown_key", any(code == "E-KEY" for code, _ in errors)))

    _, errors, _ = resolve({"topic": "X hợp lệ", "depth_level": 2, "overrides": {"depth_level": 3}}, presets)
    checks.append(("duplicate_key", any(code == "E-DUP" for code, _ in errors)))

    config, errors, warnings = resolve({"topic": "X hợp lệ", "in_scope": [], "human_gates": ["final"]}, presets)
    checks.append(("c04_forces_g1", not errors and config["gates"]["G1"] == "on"
                   and any(code == "C-04" for code, _ in warnings)))

    _, errors, _ = resolve({"topic": "X hợp lệ", "overrides": {"max_sections": [60, 60]}}, presets)
    checks.append(("c03_violation", any(code == "C-03" for code, _ in errors)))

    _, errors, _ = resolve({"topic": "X hợp lệ", "overrides": {
        "research_questions_per_section": [2, 3]}}, presets)
    checks.append(("c07_question_types", any(code == "C-07" for code, _ in errors)))

    _, errors, warnings = resolve({"topic": "X hợp lệ", "overrides": {
        "words_per_section": [100, 200]}}, presets)
    checks.append(("fw01_word_floor_warning", not errors
                   and any(code == "FW-01" for code, _ in warnings)))

    _, errors, warnings = resolve({"topic": "X hợp lệ", "overrides": {
        "depth_level": 3, "research_questions_per_section": [5, 7],
        "max_sections": [5, 5]}}, presets)
    checks.append(("c08_novice_warning", not errors
                   and any(code == "C-08" for code, _ in warnings)))

    _, errors, _ = resolve({"topic": "X hợp lệ", "sources_per_section_min": 1,
                            "min_sources_per_claim": 2}, presets)
    checks.append(("c01_violation", any(code == "C-01" for code, _ in errors)))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phân giải cấu hình DRP (S0)")
    parser.add_argument("--brief")
    parser.add_argument("--presets")
    parser.add_argument("--overrides", default="{}", help="JSON override từ CLI")
    parser.add_argument("--date", help="YYYY-MM-DD cho run_id")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.brief or not args.presets:
        parser.error("cần --brief và --presets hoặc --self-test")
    if yaml is None:
        print(json.dumps({"tool": "resolve_config", "status": "error", "message": "PyYAML là bắt buộc"},
                         ensure_ascii=False, indent=2))
        return 2
    try:
        brief = yaml.safe_load(Path(args.brief).read_text(encoding="utf-8")) or {}
        presets = yaml.safe_load(Path(args.presets).read_text(encoding="utf-8")) or {}
        overrides = json.loads(args.overrides)
        today = date.fromisoformat(args.date) if args.date else None
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "resolve_config", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2

    config, errors, warnings = resolve(brief, presets, overrides, today)
    result = {
        "tool": "resolve_config", "skill": "drp-intake",
        "status": "pass" if not errors else "fail",
        "errors": [{"code": c, "message": m} for c, m in errors],
        "warnings": [{"code": c, "message": m} for c, m in warnings],
    }
    if config is not None:
        if args.out:
            Path(args.out).write_text(yaml.safe_dump(config, allow_unicode=True, sort_keys=False),
                                      encoding="utf-8")
        result["config"] = {"run_id": config["run_id"], "gates": config["gates"],
                            "budget_pools": config["budget_pools"], "config_hash": config["config_hash"]}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if not errors else 1


if __name__ == "__main__":
    sys.exit(main())
