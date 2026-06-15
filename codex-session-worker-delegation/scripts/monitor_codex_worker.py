#!/usr/bin/env python3
"""Read-only progress monitor for a Codex worker output directory."""

from __future__ import annotations

import argparse
import json
import os
import re
import time
from pathlib import Path
from typing import Any


SESSION_RE = re.compile(r"^session id:\s*(?P<session>.+?)\s*$", re.MULTILINE)
DEFAULT_REQUIRED_FILES = [
    "subagent-fragment.json",
    "coverage-fragment.json",
    "layer-status-fragment.json",
    "summary.md",
]


def read_json(path: Path) -> Any | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001 - monitor should tolerate partial files
        return None


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except FileNotFoundError:
        return ""


def tail_lines(path: Path, count: int) -> list[str]:
    text = read_text(path)
    if not text:
        return []
    return text.splitlines()[-count:]


def process_alive(pid: Any) -> bool | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def process_cmdline(pid: Any) -> str | None:
    if not isinstance(pid, int) or pid <= 0:
        return None
    path = Path("/proc") / str(pid) / "cmdline"
    try:
        raw = path.read_bytes()
    except Exception:  # noqa: BLE001 - /proc may be unavailable or permission-limited
        return None
    return raw.replace(b"\x00", b" ").decode("utf-8", errors="replace").strip()


def extract_session_id(output_dir: Path, launch: dict[str, Any] | None, session: dict[str, Any] | None) -> str | None:
    if isinstance(session, dict) and session.get("session_id"):
        return str(session["session_id"])
    if isinstance(launch, dict) and launch.get("session_id"):
        return str(launch["session_id"])
    stderr_text = read_text(output_dir / "worker.err")
    match = SESSION_RE.search(stderr_text)
    return match.group("session") if match else None


def required_files(output_dir: Path, task_path_arg: str | None) -> list[str]:
    task_paths = []
    if task_path_arg:
        task_paths.append(Path(task_path_arg))
    task_paths.append(output_dir / "worker-task.json")
    for path in task_paths:
        task = read_json(path)
        if not isinstance(task, dict):
            continue
        outputs = task.get("outputs") if isinstance(task.get("outputs"), dict) else {}
        files = outputs.get("required_files")
        if isinstance(files, list) and all(isinstance(item, str) for item in files):
            return files
    return DEFAULT_REQUIRED_FILES


def json_status(path: Path) -> str | None:
    if not path.exists() or path.suffix != ".json":
        return None
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return "invalid"
    except Exception:  # noqa: BLE001
        return "unreadable"
    return "ok"


def file_inventory(output_dir: Path) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    files: list[dict[str, Any]] = []
    newest: dict[str, Any] | None = None
    now = time.time()
    for path in sorted(output_dir.glob("**/*")):
        if not path.is_file():
            continue
        stat = path.stat()
        rel = str(path.relative_to(output_dir))
        item = {
            "path": rel,
            "size": stat.st_size,
            "mtime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(stat.st_mtime)),
            "age_seconds": round(now - stat.st_mtime, 3),
        }
        files.append(item)
        if newest is None or stat.st_mtime > newest["mtime_epoch"]:
            newest = {**item, "mtime_epoch": stat.st_mtime}
    if newest is not None:
        newest.pop("mtime_epoch", None)
    return files, newest


def infer_status(launch: dict[str, Any] | None, session: dict[str, Any] | None, worker_alive: bool | None, required_complete: bool) -> str:
    if isinstance(session, dict):
        if session.get("timed_out"):
            return "timed_out_artifacts_complete" if required_complete else "timed_out_incomplete"
        if session.get("returncode") == 0:
            return "finished"
        return "finished_nonzero"
    if worker_alive is True:
        return "running_artifacts_complete" if required_complete else "running"
    if isinstance(launch, dict) and launch.get("status") == "running":
        return "unknown_maybe_running"
    return "not_started_or_no_session_record"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, help="Worker output directory.")
    parser.add_argument("--task", help="Optional task JSON path; defaults to worker-task.json in output dir.")
    parser.add_argument("--tail-lines", type=int, default=40, help="Number of stdout/stderr lines to include.")
    args = parser.parse_args()

    output_dir = Path(args.out).resolve()
    launch = read_json(output_dir / "worker-launch.json")
    session = read_json(output_dir / "worker-session.json")
    launch = launch if isinstance(launch, dict) else None
    session = session if isinstance(session, dict) else None

    launcher_pid = launch.get("runner_pid") if launch else None
    worker_pid = launch.get("worker_pid") if launch else None
    launcher_alive = process_alive(launcher_pid)
    worker_alive = process_alive(worker_pid)
    req_files = required_files(output_dir, args.task)
    req_status = []
    for rel in req_files:
        path = output_dir / rel
        req_status.append({
            "path": rel,
            "exists": path.exists(),
            "json_status": json_status(path),
            "size": path.stat().st_size if path.exists() else None,
        })
    required_complete = all(item["exists"] for item in req_status)

    files, newest = file_inventory(output_dir)
    report = {
        "output_dir": str(output_dir),
        "status": infer_status(launch, session, worker_alive, required_complete),
        "session_id": extract_session_id(output_dir, launch, session),
        "pids": {
            "launcher_pid": launcher_pid,
            "launcher_alive": launcher_alive,
            "launcher_cmdline": process_cmdline(launcher_pid),
            "worker_pid": worker_pid,
            "worker_alive": worker_alive,
            "worker_cmdline": process_cmdline(worker_pid),
        },
        "required_complete": required_complete,
        "required_files": req_status,
        "newest_file": newest,
        "file_count": len(files),
        "recent_files": files[-20:],
        "worker_session": session,
        "worker_launch": launch,
        "stderr_tail": tail_lines(output_dir / "worker.err", args.tail_lines),
        "stdout_tail": tail_lines(output_dir / "worker.out", args.tail_lines),
    }
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
