#!/usr/bin/env python3
"""impact_analysis.py - drp-revision

Từ danh sách change item, xác định section ảnh hưởng trực tiếp và gián tiếp
(đồ thị tiền đề + tham chiếu chéo), stage cần chạy lại, gate và semver.

Chạy:
  python impact_analysis.py --outline outline.md --xref report/xref-index.json \
      --changes changes.yaml [--out revision-plan.yaml]
  python impact_analysis.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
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

SECTION_RE = re.compile(r"^##\s+(S\d{2}[a-z]?)")
STAGE_ORDER = ["S0", "S1", "S2", "S3", "S4", "S5", "S5A", "S6", "S6A", "S7"]
RULES = {
    "typo": {"stages": ["S5", "S5A", "S6"], "semver": "PATCH", "gates": []},
    "format": {"stages": ["S5", "S5A", "S6"], "semver": "PATCH", "gates": []},
    "content_fix": {"stages": ["S5", "S5A", "S6"], "semver": "MINOR", "gates": []},
    "deepen": {"stages": ["S3", "S4", "S5", "S5A", "S6"], "semver": "MINOR", "gates": []},
    "update_source": {"stages": ["S3", "S4", "S5", "S5A", "S6"], "semver": "MINOR", "gates": []},
    "add_section": {"stages": ["S1", "S2", "S3", "S4", "S5", "S5A", "S6", "S6A"], "semver": "MAJOR",
                    "gates": ["G1", "G2"]},
    "remove_section": {"stages": ["S1", "S2", "S3", "S4", "S5", "S5A", "S6", "S6A"], "semver": "MAJOR",
                       "gates": ["G1", "G2"]},
    "config_change": {"stages": ["S0", "S2", "S3", "S4", "S5", "S5A", "S6", "S6A"], "semver": "MINOR",
                      "gates": ["G2"]},
}
SEMVER_RANK = {"PATCH": 0, "MINOR": 1, "MAJOR": 2}


def _err(code: str, message: str, location: str) -> dict:
    return {"code": code, "message": message, "location": location}


def parse_outline(text: str) -> list[dict]:
    sections: list[dict] = []
    current = None
    for line in text.splitlines():
        match = SECTION_RE.match(line.strip())
        if match:
            current = {"id": match.group(1), "prerequisites": []}
            sections.append(current)
            continue
        if current:
            field = re.match(r"^-\s*prerequisites:\s*(.*)$", line.strip())
            if field:
                current["prerequisites"] = re.findall(r"S\d{2}[a-z]?", field.group(1))
    return sections


def run(outline_path: Path, xref_path: Path | None, changes_path: Path) -> dict:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    errors: list[dict] = []
    sections = parse_outline(outline_path.read_text(encoding="utf-8"))
    ids = [s["id"] for s in sections]
    xref = {}
    if xref_path and xref_path.exists():
        xref = json.loads(xref_path.read_text(encoding="utf-8"))
    changes = (yaml.safe_load(changes_path.read_text(encoding="utf-8")) or {}).get("changes", [])
    if not changes:
        errors.append(_err("E-CHANGES", "changes rỗng", str(changes_path)))

    direct: set[str] = set()
    stages: set[str] = set()
    gates: set[str] = set()
    semver = "PATCH"
    for idx, change in enumerate(changes, 1):
        loc = f"changes[{idx}]"
        ctype = change.get("type")
        target = change.get("target")
        if ctype not in RULES:
            errors.append(_err("E-TYPE", f"type không hợp lệ: {ctype!r}", loc))
            continue
        if target not in ids:
            errors.append(_err("E-TARGET", f"target không có trong outline: {target!r}", loc))
            continue
        direct.add(target)
        stages.update(RULES[ctype]["stages"])
        gates.update(RULES[ctype]["gates"])
        if SEMVER_RANK[RULES[ctype]["semver"]] > SEMVER_RANK[semver]:
            semver = RULES[ctype]["semver"]

    affected = set(direct)
    queue = list(direct)
    while queue:
        current = queue.pop()
        dependents = {s["id"] for s in sections if current in s["prerequisites"]}
        dependents |= set(xref.get(current, []))
        for dep in dependents:
            if dep in ids and dep not in affected:
                affected.add(dep)
                queue.append(dep)

    shared: set[str] = set()
    if stages & {"S3"}:
        shared |= {"sources.jsonl", "claims.jsonl"}
    if "S4" in stages:
        shared.add("claims.jsonl")
    if "S5" in stages:
        shared |= {"glossary.yaml", "report/"}
    if "S5A" in stages:
        shared.add("report/full.md")

    plan = {"revision": {
        "change_items": changes,
        "direct_sections": sorted(direct),
        "cross_referenced_sections": sorted(affected - direct),
        "affected_sections": sorted(affected),
        "reused_sections": sorted(set(ids) - affected),
        "rerun_stages": sorted(stages, key=STAGE_ORDER.index),
        "gates": sorted(gates),
        "affected_shared_artifacts": sorted(shared),
        "semver": semver,
    }}
    return {"tool": "impact_analysis", "skill": "drp-revision",
            "status": "pass" if not errors else "fail",
            "checked": {"changes": len(changes), "sections": len(ids), "affected": len(affected)},
            "errors": errors, "plan": plan}


def _fixture(tmp: Path, changes: list[dict]) -> tuple[Path, Path, Path]:
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    (tmp / "outline.md").write_text(
        "## S01 — Alpha\n- prerequisites: []\n\n## S02 — Beta\n- prerequisites: [S01]\n\n"
        "## S03 — Gamma\n- prerequisites: [S02]\n", encoding="utf-8")
    (tmp / "xref.json").write_text(json.dumps({"S01": ["S02"], "S02": ["S03"]}), encoding="utf-8")
    (tmp / "changes.yaml").write_text(yaml.safe_dump({"changes": changes}, allow_unicode=True), encoding="utf-8")
    return tmp / "outline.md", tmp / "xref.json", tmp / "changes.yaml"


def self_test() -> int:
    if yaml is None:
        print("FAIL pyyaml_required")
        return 1
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), [{"type": "deepen", "target": "S01"}]))
        plan = rep["plan"]["revision"]
        checks.append(("transitive_impact", rep["status"] == "pass"
                       and plan["affected_sections"] == ["S01", "S02", "S03"]
                       and plan["semver"] == "MINOR"))
        checks.append(("stages_for_deepen", plan["rerun_stages"] == ["S3", "S4", "S5", "S5A", "S6"]))
    with tempfile.TemporaryDirectory() as tmp:
        plan = run(*_fixture(Path(tmp), [{"type": "typo", "target": "S03"}]))["plan"]["revision"]
        checks.append(("typo_patch", plan["affected_sections"] == ["S03"] and plan["semver"] == "PATCH"
                       and plan["rerun_stages"] == ["S5", "S5A", "S6"]))
    with tempfile.TemporaryDirectory() as tmp:
        plan = run(*_fixture(Path(tmp), [{"type": "add_section", "target": "S02"}]))["plan"]["revision"]
        checks.append(("add_section_major_gates", plan["semver"] == "MAJOR"
                       and plan["gates"] == ["G1", "G2"] and "S1" in plan["rerun_stages"]))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), [{"type": "typo", "target": "S99"}]))
        checks.append(("unknown_target", any(e["code"] == "E-TARGET" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        rep = run(*_fixture(Path(tmp), [{"type": "unknown", "target": "S01"}]))
        checks.append(("unknown_type", any(e["code"] == "E-TYPE" for e in rep["errors"])))
    with tempfile.TemporaryDirectory() as tmp:
        plan = run(*_fixture(Path(tmp), [{"type": "config_change", "target": "S01"}]))["plan"]["revision"]
        checks.append(("config_change_includes_s0", "S0" in plan["rerun_stages"] and plan["gates"] == ["G2"]))
    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phân tích ảnh hưởng cho revision DRP (S7)")
    parser.add_argument("--outline")
    parser.add_argument("--xref")
    parser.add_argument("--changes")
    parser.add_argument("--out")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.outline or not args.changes:
        parser.error("cần --outline và --changes hoặc --self-test")
    try:
        report = run(Path(args.outline), Path(args.xref) if args.xref else None, Path(args.changes))
    except (OSError, ValueError, RuntimeError) as exc:
        print(json.dumps({"tool": "impact_analysis", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    if args.out and report["status"] == "pass":
        Path(args.out).write_text(yaml.safe_dump(report["plan"], allow_unicode=True, sort_keys=False),
                                  encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
