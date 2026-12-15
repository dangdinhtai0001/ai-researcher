#!/usr/bin/env python3
"""artifact_tool.py - drp-artifact-manager

Quản lý artifact manifest, write scope và checkpoint của một DRP run.

Lệnh:
  init       --run-dir DIR
  register   --run-dir DIR --path notes/S01.md --type research_notes --producer researcher
             [--task-id TASK-S03-001] [--supersedes ART-0001]
  check      --run-dir DIR --agent writer --path report/S01-x.md --scope report/ [--scope ...]
  verify     --run-dir DIR
  checkpoint --run-dir DIR --stage S3 --unit S01 --status completed [--searches 3] [--fetches 2]
  resume     --run-dir DIR

Chạy self-test: python artifact_tool.py --self-test
Exit: 0 pass/allow, 1 fail/deny, 2 error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

MANIFEST = "artifact.manifest.json"
STATE = "run.state.json"
SUBDIRS = ["notes", "report/aids", "qa", "cache", "tasks", "exports"]


def _now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def init_run(run_dir: Path) -> dict:
    created = []
    for sub in SUBDIRS:
        target = run_dir / sub
        if not target.exists():
            target.mkdir(parents=True)
            created.append(sub)
    manifest_path = run_dir / MANIFEST
    if not manifest_path.exists():
        save_json(manifest_path, {"run_id": run_dir.name, "artifacts": []})
        created.append(MANIFEST)
    state_path = run_dir / STATE
    if not state_path.exists():
        save_json(state_path, {
            "run_id": run_dir.name, "status": "initialized", "current_stage": "S0",
            "completed_units": [], "tasks": {}, "budget_used": {"searches": 0, "fetches": 0},
            "updated_at": _now(),
        })
        created.append(STATE)
    return {"tool": "artifact_tool", "command": "init", "status": "pass", "created": created}


def register(run_dir: Path, rel_path: str, art_type: str, producer: str,
             task_id: str | None = None, supersedes: str | None = None) -> dict:
    target = (run_dir / rel_path).resolve()
    root = run_dir.resolve()
    if target != root and root not in target.parents:
        raise ValueError(f"path ngoài run dir: {rel_path}")
    if not target.exists():
        raise ValueError(f"artifact không tồn tại: {rel_path}")
    manifest_path = run_dir / MANIFEST
    manifest = load_json(manifest_path, {"run_id": run_dir.name, "artifacts": []})
    artifacts = manifest["artifacts"]
    normal = rel_path.replace("\\", "/")
    previous = [a for a in artifacts if a["path"] == normal and a["status"] == "active"]
    if supersedes:
        if not any(a["artifact_id"] == supersedes for a in artifacts):
            raise ValueError(f"supersedes không tồn tại: {supersedes}")
    for old in previous:
        old["status"] = "superseded"
        supersedes = supersedes or old["artifact_id"]
    version = max([a["version"] for a in artifacts if a["path"] == normal], default=0) + 1
    record = {
        "artifact_id": f"ART-{len(artifacts) + 1:04d}",
        "path": normal,
        "type": art_type,
        "producer": producer,
        "task_id": task_id,
        "version": version,
        "sha256": sha256(target),
        "size_bytes": target.stat().st_size,
        "created_at": _now(),
        "supersedes": supersedes,
        "status": "active",
    }
    artifacts.append(record)
    save_json(manifest_path, manifest)
    return {"tool": "artifact_tool", "command": "register", "status": "pass", "artifact": record}


def check_scope(run_dir: Path, agent: str, rel_path: str, scopes: list[str]) -> dict:
    import posixpath
    normal = posixpath.normpath(rel_path.replace("\\", "/"))
    traversal = normal == ".." or normal.startswith("../")
    allowed = False
    if not traversal:
        for scope in scopes:
            scope = posixpath.normpath(scope.replace("\\", "/"))
            if scope.endswith("/"):
                allowed = allowed or normal.startswith(scope)
            else:
                allowed = allowed or normal == scope or normal.startswith(scope + "/")
    return {
        "tool": "artifact_tool", "command": "check", "status": "pass" if allowed else "fail",
        "agent": agent, "path": normal, "decision": "allow" if allowed else "deny",
        "reason": "within scope" if allowed else "ngoài write scope được cấp",
    }


def verify(run_dir: Path) -> dict:
    manifest = load_json(run_dir / MANIFEST, {"artifacts": []})
    problems = []
    checked = 0
    for art in manifest["artifacts"]:
        if art["status"] != "active":
            continue
        checked += 1
        path = run_dir / art["path"]
        if not path.exists():
            problems.append({"artifact_id": art["artifact_id"], "path": art["path"], "problem": "missing"})
        elif sha256(path) != art["sha256"]:
            problems.append({"artifact_id": art["artifact_id"], "path": art["path"], "problem": "hash_mismatch"})
    return {"tool": "artifact_tool", "command": "verify",
            "status": "pass" if not problems else "fail", "checked": checked, "problems": problems}


def checkpoint(run_dir: Path, stage: str, unit: str, status: str,
               searches: int = 0, fetches: int = 0) -> dict:
    state_path = run_dir / STATE
    state = load_json(state_path, {
        "run_id": run_dir.name, "status": "running", "current_stage": stage,
        "completed_units": [], "tasks": {}, "budget_used": {"searches": 0, "fetches": 0},
    })
    task_key = f"{stage}:{unit}"
    state["tasks"][task_key] = status
    if status == "completed" and task_key not in state["completed_units"]:
        state["completed_units"].append(task_key)
    state["current_stage"] = stage
    state["budget_used"]["searches"] += searches
    state["budget_used"]["fetches"] += fetches
    state["status"] = "running"
    state["updated_at"] = _now()
    save_json(state_path, state)
    return {"tool": "artifact_tool", "command": "checkpoint", "status": "pass",
            "task": task_key, "state_status": state["status"], "budget_used": state["budget_used"]}


def resume(run_dir: Path) -> dict:
    state = load_json(run_dir / STATE, None)
    if state is None:
        raise ValueError("run.state.json không tồn tại")
    ready = []
    for task_key, status in state.get("tasks", {}).items():
        if status == "running":
            state["tasks"][task_key] = "ready"
        if state["tasks"][task_key] in {"ready", "pending"}:
            ready.append(task_key)
    save_json(run_dir / STATE, state)
    return {"tool": "artifact_tool", "command": "resume", "status": "pass",
            "current_stage": state.get("current_stage"),
            "skip_completed": state.get("completed_units", []),
            "ready_tasks": ready}


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp) / "20261215-demo"
        run_dir.mkdir()
        init_run(run_dir)
        checks.append(("init_tree", (run_dir / "notes").is_dir() and (run_dir / MANIFEST).exists()))

        (run_dir / "notes" / "S01.md").write_text("notes", encoding="utf-8")
        reg1 = register(run_dir, "notes/S01.md", "research_notes", "researcher")
        reg2 = register(run_dir, "notes/S01.md", "research_notes", "researcher")
        checks.append(("versioning", reg1["artifact"]["version"] == 1 and reg2["artifact"]["version"] == 2))
        manifest = load_json(run_dir / MANIFEST, {})
        checks.append(("auto_supersede",
                       sum(1 for a in manifest["artifacts"] if a["status"] == "active") == 1))

        allow = check_scope(run_dir, "writer", "report/S01-x.md", ["report/"])
        deny = check_scope(run_dir, "writer", "claims.jsonl", ["report/"])
        checks.append(("write_scope", allow["decision"] == "allow" and deny["decision"] == "deny"))

        checkpoint(run_dir, "S3", "S01", "completed", searches=3, fetches=2)
        state = load_json(run_dir / STATE, {})
        checks.append(("checkpoint", "S3:S01" in state["completed_units"] and state["budget_used"]["searches"] == 3))

        state["tasks"]["S5:S01"] = "running"
        save_json(run_dir / STATE, state)
        res = resume(run_dir)
        checks.append(("resume_running_to_ready", "S5:S01" in res["ready_tasks"]
                       and load_json(run_dir / STATE, {})["tasks"]["S5:S01"] == "ready"))

        checks.append(("verify_ok", verify(run_dir)["status"] == "pass"))
        (run_dir / "notes" / "S01.md").write_text("tampered", encoding="utf-8")
        checks.append(("verify_detects_tamper", verify(run_dir)["status"] == "fail"))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Artifact manifest / write scope / checkpoint")
    sub = parser.add_subparsers(dest="command")
    for name in ("init", "verify", "resume"):
        sub.add_parser(name).add_argument("--run-dir", required=True)
    reg = sub.add_parser("register")
    reg.add_argument("--run-dir", required=True)
    reg.add_argument("--path", required=True)
    reg.add_argument("--type", required=True)
    reg.add_argument("--producer", required=True)
    reg.add_argument("--task-id")
    reg.add_argument("--supersedes")
    chk = sub.add_parser("check")
    chk.add_argument("--run-dir", required=True)
    chk.add_argument("--agent", required=True)
    chk.add_argument("--path", required=True)
    chk.add_argument("--scope", action="append", default=[])
    cp = sub.add_parser("checkpoint")
    cp.add_argument("--run-dir", required=True)
    cp.add_argument("--stage", required=True)
    cp.add_argument("--unit", required=True)
    cp.add_argument("--status", required=True, choices=["pending", "ready", "running", "completed", "failed", "blocked", "cancelled", "skipped"])
    cp.add_argument("--searches", type=int, default=0)
    cp.add_argument("--fetches", type=int, default=0)
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("cần lệnh con hoặc --self-test")
    try:
        run_dir = Path(args.run_dir)
        if args.command == "init":
            result = init_run(run_dir)
        elif args.command == "register":
            result = register(run_dir, args.path, args.type, args.producer, args.task_id, args.supersedes)
        elif args.command == "check":
            result = check_scope(run_dir, args.agent, args.path, args.scope)
        elif args.command == "verify":
            result = verify(run_dir)
        elif args.command == "checkpoint":
            result = checkpoint(run_dir, args.stage, args.unit, args.status, args.searches, args.fetches)
        else:
            result = resume(run_dir)
    except (OSError, ValueError) as exc:
        print(json.dumps({"tool": "artifact_tool", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("status") in {"pass", "allow"} else 1


if __name__ == "__main__":
    sys.exit(main())
