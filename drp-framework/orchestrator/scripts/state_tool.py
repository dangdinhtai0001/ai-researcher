#!/usr/bin/env python3
"""state_tool.py - drp-orchestrator

Quản lý run.state.json theo state-machine.yaml: init, transition, validate, next.
Đây là công cụ trạng thái tất định; runtime lập lịch/dispatch agent vẫn là thành phần riêng.

Chạy:
  python state_tool.py init --run-dir research/<run_id>
  python state_tool.py transition --run-dir research/<run_id> --event gate_reached --gate G1 --guard-ok
  python state_tool.py transition --run-dir research/<run_id> --event gate_approved --gate G1
  python state_tool.py validate --run-dir research/<run_id>
  python state_tool.py next --run-dir research/<run_id>
  python state_tool.py --self-test

Yêu cầu: PyYAML. Exit: 0 pass, 1 fail, 2 error.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path

try:
    import yaml
except ImportError:  # pragma: no cover
    yaml = None

ROOT = Path(__file__).resolve().parents[1]
STATE = "run.state.json"


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load_json(path: Path, default=None):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data) -> None:
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, path)


def load_yaml(path: Path):
    if yaml is None:
        raise RuntimeError("PyYAML là bắt buộc")
    return yaml.safe_load(path.read_text(encoding="utf-8")) or {}


def init_state(run_dir: Path) -> dict:
    run_dir.mkdir(parents=True, exist_ok=True)
    state = {
        "run_id": run_dir.name, "status": "initialized", "current_stage": "S0",
        "active_gate": None,
        "gates": {"G0": "pending", "G1": "pending", "G2": "pending"},
        "stages": {}, "tasks": {}, "completed_units": [],
        "budget_used": {"searches": 0, "fetches": 0},
        "last_checkpoint": None, "history": [], "updated_at": now(),
    }
    save_json(run_dir / STATE, state)
    return state


def transition(state: dict, machine: dict, event: str, gate: str | None = None,
               guard_ok: bool = False) -> dict:
    status = state["status"]
    candidates = [t for t in machine["run"]["transitions"]
                  if t["from"] == status and t["event"] == event]
    if not candidates:
        raise ValueError(f"Không có transition {event!r} từ trạng thái {status!r}")
    chosen = candidates[0]
    if chosen.get("guard") and not guard_ok:
        raise ValueError(f"Guard {chosen['guard']!r} cần được xác nhận bằng --guard-ok")
    if event == "gate_reached":
        if not gate:
            raise ValueError("gate_reached cần --gate")
        state["active_gate"] = gate
    if event in {"gate_approved", "gate_revise", "gate_rejected"}:
        gate = gate or state.get("active_gate")
        if not gate:
            raise ValueError("Thiếu --gate")
        state["gates"][gate] = {"gate_approved": "approved", "gate_revise": "revise",
                                "gate_rejected": "rejected"}[event]
        state["active_gate"] = None
    state["history"].append({"from": status, "event": event, "to": chosen["to"],
                             "gate": gate, "at": now()})
    state["status"] = chosen["to"]
    state["updated_at"] = now()
    return state


def validate(state: dict, machine: dict) -> dict:
    errors: list[str] = []
    if state.get("status") not in machine["run"]["states"]:
        errors.append(f"run status không hợp lệ: {state.get('status')!r}")
    if state.get("status") == "published" and (state.get("gates") or {}).get("G2") != "approved":
        errors.append("published nhưng G2 chưa approved")
    if state.get("status") in {"paused", "failed"} and not state.get("last_checkpoint"):
        errors.append(f"{state['status']} cần last_checkpoint")
    valid_stage = set(machine["stage"]["states"])
    for stage, status in (state.get("stages") or {}).items():
        if status not in valid_stage:
            errors.append(f"stage {stage} status không hợp lệ: {status!r}")
    valid_task = set(machine["task"]["states"])
    for task, status in (state.get("tasks") or {}).items():
        if status not in valid_task:
            errors.append(f"task {task} status không hợp lệ: {status!r}")
    return {"tool": "state_tool", "command": "validate",
            "status": "pass" if not errors else "fail", "errors": errors}


def next_stages(state: dict, pipeline: dict) -> dict:
    stages = pipeline.get("stages", [])
    stage_ids = {s["id"] for s in stages}
    completed = {sid for sid, status in (state.get("stages") or {}).items() if status == "completed"}
    ready = []
    for stage in stages:
        sid = stage["id"]
        if sid in completed or (state.get("stages") or {}).get(sid) in {"running", "awaiting_gate"}:
            continue
        ok = True
        for dep in stage.get("depends_on") or []:
            match = re.match(r"^(G\d):approved$", dep) if isinstance(dep, str) else None
            if dep in stage_ids:
                ok = ok and dep in completed
            elif match:
                ok = ok and (state.get("gates") or {}).get(match.group(1)) == "approved"
            # dependency tượng trưng (merge_claims, merge_glossary...) không chặn readiness
        if ok:
            ready.append({"stage": sid, "skill": stage.get("skill")})
    return {"tool": "state_tool", "command": "next", "status": "pass", "ready": ready}


MACHINE = {
    "run": {
        "states": {s: "" for s in ["initialized", "running", "awaiting_human_gate",
                                  "paused", "failed", "published", "revising"]},
        "transitions": [
            {"from": "initialized", "event": "intake_valid", "to": "running"},
            {"from": "running", "event": "gate_reached", "to": "awaiting_human_gate",
             "guard": "gate_enabled"},
            {"from": "awaiting_human_gate", "event": "gate_approved", "to": "running"},
            {"from": "running", "event": "publish_completed", "to": "published",
             "guard": "g2_approved_and_qg_ok_or_limitation_accepted"},
            {"from": "published", "event": "revision_requested", "to": "revising"},
        ],
    },
    "stage": {"states": ["pending", "ready", "running", "awaiting_gate", "completed", "failed", "skipped"]},
    "task": {"states": ["pending", "ready", "running", "completed", "failed", "blocked", "cancelled", "skipped"]},
}

PIPELINE = {"stages": [
    {"id": "S0", "skill": "drp-intake"},
    {"id": "S1", "skill": "drp-cartographer", "depends_on": ["S0"]},
    {"id": "S2", "skill": "drp-planner", "depends_on": ["S1", "G1:approved"]},
]}


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    with tempfile.TemporaryDirectory() as tmp:
        run_dir = Path(tmp) / "20261215-demo"
        state = init_state(run_dir)
        checks.append(("init", state["status"] == "initialized" and (run_dir / STATE).exists()))

        state = transition(state, MACHINE, "intake_valid")
        checks.append(("intake_running", state["status"] == "running"))

        try:
            transition(state, MACHINE, "gate_reached", gate="G1")
            checks.append(("guard_required", False))
        except ValueError:
            checks.append(("guard_required", True))

        state = transition(state, MACHINE, "gate_reached", gate="G1", guard_ok=True)
        checks.append(("gate_reached", state["status"] == "awaiting_human_gate" and state["active_gate"] == "G1"))

        state = transition(state, MACHINE, "gate_approved", gate="G1")
        checks.append(("gate_approved", state["status"] == "running" and state["gates"]["G1"] == "approved"))

        state = transition(state, MACHINE, "publish_completed", guard_ok=True)
        checks.append(("publish_invariant_detected", validate(state, MACHINE)["status"] == "fail"))

        state["gates"]["G2"] = "approved"
        checks.append(("validate_after_g2", validate(state, MACHINE)["status"] == "pass"))

        state["stages"] = {"S0": "completed"}
        nxt = next_stages(state, PIPELINE)
        checks.append(("next_s1", [s["stage"] for s in nxt["ready"]] == ["S1"]))

        state["stages"] = {"S0": "completed", "S1": "completed"}
        state["gates"]["G1"] = "approved"
        nxt = next_stages(state, PIPELINE)
        checks.append(("next_s2", [s["stage"] for s in nxt["ready"]] == ["S2"]))

        save_json(run_dir / STATE, state)
        checks.append(("persisted", load_json(run_dir / STATE)["status"] == "published"))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Quản lý trạng thái run DRP")
    sub = parser.add_subparsers(dest="command")
    init = sub.add_parser("init")
    init.add_argument("--run-dir", required=True)
    trans = sub.add_parser("transition")
    trans.add_argument("--run-dir", required=True)
    trans.add_argument("--event", required=True)
    trans.add_argument("--gate")
    trans.add_argument("--guard-ok", action="store_true")
    val = sub.add_parser("validate")
    val.add_argument("--run-dir", required=True)
    val.add_argument("--machine")
    nxt = sub.add_parser("next")
    nxt.add_argument("--run-dir", required=True)
    nxt.add_argument("--pipeline")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("cần lệnh con hoặc --self-test")
    try:
        run_dir = Path(args.run_dir)
        if args.command == "init":
            result = init_state(run_dir)
        else:
            state = load_json(run_dir / STATE, None)
            if state is None:
                raise ValueError("run.state.json không tồn tại")
            if args.command == "transition":
                machine = load_yaml(Path(args.machine) if getattr(args, "machine", None) else ROOT / "state-machine.yaml")
                state = transition(state, machine, args.event, args.gate, args.guard_ok)
                save_json(run_dir / STATE, state)
                result = state
            elif args.command == "validate":
                machine = load_yaml(Path(args.machine) if args.machine else ROOT / "state-machine.yaml")
                result = validate(state, machine)
            else:
                pipeline = load_yaml(Path(args.pipeline) if args.pipeline else ROOT / "pipeline.yaml")
                result = next_stages(state, pipeline)
    except (OSError, ValueError, RuntimeError, KeyError) as exc:
        print(json.dumps({"tool": "state_tool", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.command in {"init", "transition"}:
        return 0
    return 0 if result.get("status") == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
