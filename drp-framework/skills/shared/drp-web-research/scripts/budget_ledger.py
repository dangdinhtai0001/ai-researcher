#!/usr/bin/env python3
"""budget_ledger.py - drp-web-research

Sổ ngân sách search/fetch và trạng thái circuit breaker, tách khỏi network adapter.
Mọi lời gọi web phải đi qua sổ này trước khi thực thi (OR-09).

Lệnh:
  init   --ledger ledger.json --searches 100 --fetches 80 [--max-parallel 5]
  record --ledger ledger.json --kind search|fetch --status ok|fail [--task TASK-S03-001] [--ts ISO]
  check  --ledger ledger.json --kind search|fetch [--at ISO]
  state  --ledger ledger.json [--at ISO]

Chạy self-test: python budget_ledger.py --self-test
Exit: 0 pass/allowed, 1 fail/blocked, 2 error.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path


def now() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def load(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def save(path: str | Path, data: dict) -> None:
    target = Path(path)
    tmp = target.with_name(target.name + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    os.replace(tmp, target)


def init_ledger(searches: int, fetches: int, max_parallel: int = 1) -> dict:
    return {
        "pools": {
            "search": {"limit": searches, "used": 0},
            "fetch": {"limit": fetches, "used": 0},
        },
        "max_parallel": max_parallel,
        "events": [],
        "circuit": {"window": 20, "fail_ratio": 0.30, "pause_seconds": 60,
                    "state": "closed", "opened_at": None, "window_start": 0},
    }


def _parse(ts: str | None) -> datetime:
    if not ts:
        return datetime.now(timezone.utc)
    try:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
    except ValueError:
        return datetime.now(timezone.utc)


def circuit_state(ledger: dict, at: str | None = None) -> dict:
    circuit = ledger["circuit"]
    at_dt = _parse(at)
    if circuit.get("state") == "open" and circuit.get("opened_at"):
        elapsed = (at_dt - _parse(circuit["opened_at"])).total_seconds()
        if elapsed >= circuit["pause_seconds"]:
            circuit["state"] = "closed"
            circuit["opened_at"] = None
            circuit["window_start"] = len(ledger["events"])
    window = ledger["events"][circuit.get("window_start", 0):][-circuit["window"]:]
    fails = sum(1 for event in window if event["status"] == "fail")
    ratio = fails / len(window) if window else 0.0
    if len(window) >= circuit["window"] and ratio > circuit["fail_ratio"]:
        if circuit["state"] != "open":
            circuit["state"] = "open"
            circuit["opened_at"] = at or now()
    return {"state": circuit["state"], "fail_ratio": round(ratio, 3), "window": len(window),
            "blocked": circuit["state"] == "open", "opened_at": circuit.get("opened_at")}


def check(ledger: dict, kind: str, at: str | None = None) -> dict:
    if kind not in ledger["pools"]:
        raise ValueError(f"kind không hợp lệ: {kind}")
    pool = ledger["pools"][kind]
    remaining = max(0, pool["limit"] - pool["used"])
    circuit = circuit_state(ledger, at)
    finalize = pool["limit"] > 0 and pool["used"] / pool["limit"] >= 0.9
    return {
        "tool": "budget_ledger", "command": "check", "kind": kind,
        "limit": pool["limit"], "used": pool["used"], "remaining": remaining,
        "allowed": remaining > 0 and not circuit["blocked"],
        "finalize": finalize, "circuit": circuit,
    }


def record(ledger: dict, kind: str, status: str, ts: str | None = None,
           task: str | None = None) -> dict:
    if kind not in ledger["pools"]:
        raise ValueError(f"kind không hợp lệ: {kind}")
    if status not in {"ok", "fail"}:
        raise ValueError(f"status không hợp lệ: {status}")
    ledger["pools"][kind]["used"] += 1
    ledger["events"].append({"ts": ts or now(), "kind": kind, "status": status, "task": task})
    return check(ledger, kind, at=ts)


def self_test() -> int:
    checks: list[tuple[str, bool]] = []
    ledger = init_ledger(10, 10)
    checks.append(("init", ledger["pools"]["search"]["limit"] == 10))
    res = check(ledger, "search")
    checks.append(("fresh_allowed", res["allowed"] and not res["finalize"]))
    for i in range(9):
        record(ledger, "search", "ok", ts=f"2026-12-15T10:00:{i:02d}+00:00")
    res = check(ledger, "search")
    checks.append(("finalize_at_90pct", res["finalize"] and res["used"] == 9))
    record(ledger, "search", "ok", ts="2026-12-15T10:01:00+00:00")
    res = check(ledger, "search")
    checks.append(("exhausted_blocks", not res["allowed"] and res["remaining"] == 0))

    breaker = init_ledger(100, 100)
    for i in range(20):
        record(breaker, "fetch", "fail" if i < 7 else "ok", ts=f"2026-12-15T11:00:{i:02d}+00:00")
    state = check(breaker, "fetch", at="2026-12-15T11:00:20+00:00")
    checks.append(("breaker_open_35pct", state["circuit"]["blocked"]))
    state = check(breaker, "fetch", at="2026-12-15T11:01:30+00:00")
    checks.append(("breaker_closes_after_pause", not state["circuit"]["blocked"]))

    below = init_ledger(100, 100)
    for i in range(20):
        record(below, "fetch", "fail" if i < 6 else "ok", ts=f"2026-12-15T12:00:{i:02d}+00:00")
    state = check(below, "fetch", at="2026-12-15T12:00:20+00:00")
    checks.append(("breaker_stays_closed_30pct", not state["circuit"]["blocked"]))

    for name, ok in checks:
        print(("PASS " if ok else "FAIL ") + name)
    return 0 if all(ok for _, ok in checks) else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Sổ ngân sách web search/fetch")
    sub = parser.add_subparsers(dest="command")
    init = sub.add_parser("init")
    init.add_argument("--ledger", required=True)
    init.add_argument("--searches", type=int, required=True)
    init.add_argument("--fetches", type=int, required=True)
    init.add_argument("--max-parallel", type=int, default=1)
    rec = sub.add_parser("record")
    rec.add_argument("--ledger", required=True)
    rec.add_argument("--kind", required=True, choices=["search", "fetch"])
    rec.add_argument("--status", required=True, choices=["ok", "fail"])
    rec.add_argument("--task")
    rec.add_argument("--ts")
    chk = sub.add_parser("check")
    chk.add_argument("--ledger", required=True)
    chk.add_argument("--kind", required=True, choices=["search", "fetch"])
    chk.add_argument("--at")
    st = sub.add_parser("state")
    st.add_argument("--ledger", required=True)
    st.add_argument("--at")
    parser.add_argument("--self-test", action="store_true")
    args = parser.parse_args(argv)

    if args.self_test:
        return self_test()
    if not args.command:
        parser.error("cần lệnh con hoặc --self-test")
    try:
        if args.command == "init":
            save(args.ledger, init_ledger(args.searches, args.fetches, args.max_parallel))
            result = {"tool": "budget_ledger", "command": "init", "status": "pass",
                      "ledger": args.ledger}
        elif args.command == "record":
            ledger = load(args.ledger)
            result = record(ledger, args.kind, args.status, args.ts, args.task)
            save(args.ledger, ledger)
        elif args.command == "check":
            result = check(load(args.ledger), args.kind, args.at)
        else:
            ledger = load(args.ledger)
            result = {"tool": "budget_ledger", "command": "state",
                      "circuit": circuit_state(ledger, args.at),
                      "pools": ledger["pools"]}
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps({"tool": "budget_ledger", "status": "error", "message": str(exc)},
                         ensure_ascii=False, indent=2))
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.command == "record" or args.command == "check":
        return 0 if result["allowed"] else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
