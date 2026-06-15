#!/usr/bin/env python3
"""Run one task packet in a fresh Codex CLI worker session."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from validate_worker_output import validate_task_output  # noqa: E402


SESSION_RE = re.compile(r"^session id:\s*(?P<session>.+?)\s*$", re.MULTILINE)


def load_task(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def resolve_output_dir(task: dict[str, Any], workdir: Path, out_arg: str | None) -> Path:
    if out_arg:
        raw = out_arg
    else:
        outputs = task.get("outputs") if isinstance(task.get("outputs"), dict) else {}
        inputs = task.get("inputs") if isinstance(task.get("inputs"), dict) else {}
        raw = outputs.get("output_dir") or inputs.get("artifact_dir")
    if not raw:
        raise ValueError("Task must define outputs.output_dir, inputs.artifact_dir, or --out-dir.")
    path = Path(raw)
    return path.resolve() if path.is_absolute() else (workdir / path).resolve()


def required_files(task: dict[str, Any]) -> list[str]:
    outputs = task.get("outputs") if isinstance(task.get("outputs"), dict) else {}
    files = outputs.get("required_files")
    if isinstance(files, list) and all(isinstance(item, str) for item in files):
        return files
    return [
        "subagent-fragment.json",
        "coverage-fragment.json",
        "layer-status-fragment.json",
        "summary.md",
    ]


def render_prompt(task: dict[str, Any], task_path: Path, output_dir: Path, workdir: Path) -> str:
    task_json = json.dumps(task, indent=2, ensure_ascii=False)
    required = "\n".join(f"- {item}" for item in required_files(task))
    must_not_write = []
    bounds = task.get("bounds") if isinstance(task.get("bounds"), dict) else {}
    for item in bounds.get("must_not_write", []) if isinstance(bounds.get("must_not_write"), list) else []:
        if isinstance(item, str):
            must_not_write.append(item)
    must_not = "\n".join(f"- {item}" for item in must_not_write) or "- Any file outside the output directory unless the task explicitly allows it."

    return f"""You are a bounded Codex worker session launched by a main agent.

Working directory:
{workdir}

Task packet path:
{task_path}

Assigned output directory:
{output_dir}

Read the task packet first. Execute only the bounded task described there.

Hard rules:
1. Write only inside the assigned output directory.
2. Do not write or modify these global files:
{must_not}
3. Do not ask the user for clarification. If evidence is unavailable, write an explicit gap or blocked reason.
4. Follow the task bounds for allowed and forbidden action classes.
5. Produce valid JSON for every required JSON file.
6. Every accepted claim must include evidence paths.
7. Keep your final chat response short; the durable result is the fragment files.

Required output files:
{required}

Task packet JSON:
```json
{task_json}
```
"""


def extract_session_id(stderr_text: str) -> str | None:
    match = SESSION_RE.search(stderr_text)
    return match.group("session") if match else None


def build_command(args: argparse.Namespace, workdir: Path, out_file: Path) -> list[str]:
    cmd = [args.codex_bin, "exec"]
    if args.profile:
        cmd.extend(["--profile", args.profile])
    if not args.no_bypass:
        cmd.append("--dangerously-bypass-approvals-and-sandbox")
    cmd.extend(["-C", str(workdir), "-o", str(out_file), "-"])
    return cmd


def resolve_timeout_seconds(task: dict[str, Any], cli_timeout: int | None) -> int:
    if cli_timeout is not None:
        return cli_timeout
    delegation = task.get("delegation") if isinstance(task.get("delegation"), dict) else {}
    timeout = delegation.get("timeout_seconds")
    if isinstance(timeout, int) and timeout > 0:
        return timeout
    env_timeout = os.environ.get("CODEX_WORKER_TIMEOUT_SECONDS")
    if env_timeout:
        try:
            parsed = int(env_timeout)
            if parsed > 0:
                return parsed
        except ValueError:
            pass
    return 3600


def write_json(path: Path, value: dict[str, Any]) -> None:
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, help="Path to worker task JSON.")
    parser.add_argument("--workdir", default=os.getcwd(), help="Working directory for codex exec.")
    parser.add_argument("--out-dir", help="Override worker output directory.")
    parser.add_argument("--timeout", type=int, default=None, help="Worker timeout in seconds. Defaults to task delegation.timeout_seconds, CODEX_WORKER_TIMEOUT_SECONDS, or 3600.")
    parser.add_argument("--profile", default=os.environ.get("CODEX_PROFILE", ""), help="Optional Codex profile.")
    parser.add_argument("--codex-bin", default=os.environ.get("CODEX_BIN", "codex"), help="Codex CLI binary.")
    parser.add_argument("--no-bypass", action="store_true", help="Do not pass --dangerously-bypass-approvals-and-sandbox.")
    parser.add_argument("--allow-incomplete", action="store_true", help="Exit 0 even when validation fails.")
    args = parser.parse_args(argv)

    task_source = Path(args.task).resolve()
    workdir = Path(args.workdir).resolve()
    task = load_task(task_source)
    timeout_seconds = resolve_timeout_seconds(task, args.timeout)
    output_dir = resolve_output_dir(task, workdir, args.out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    task_copy = output_dir / "worker-task.json"
    if task_source != task_copy:
        shutil.copy2(task_source, task_copy)

    prompt_file = output_dir / "worker-prompt.md"
    prompt = render_prompt(task, task_copy, output_dir, workdir)
    prompt_file.write_text(prompt, encoding="utf-8")

    out_file = output_dir / "worker.out"
    err_file = output_dir / "worker.err"
    cmd = build_command(args, workdir, out_file)

    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    launch_record = {
        "task_id": task.get("task_id"),
        "task_path": str(task_copy),
        "output_dir": str(output_dir),
        "workdir": str(workdir),
        "prompt_file": str(prompt_file),
        "stdout_file": str(out_file),
        "stderr_file": str(err_file),
        "command": cmd,
        "runner_pid": os.getpid(),
        "worker_pid": None,
        "timeout_seconds": timeout_seconds,
        "status": "starting",
        "started_at": started_at,
    }
    write_json(output_dir / "worker-launch.json", launch_record)

    returncode: int | None = None
    timed_out = False
    try:
        with prompt_file.open("rb") as stdin, err_file.open("wb") as stderr:
            process = subprocess.Popen(
                cmd,
                stdin=stdin,
                stderr=stderr,
                cwd=str(workdir),
            )
            launch_record["worker_pid"] = process.pid
            launch_record["status"] = "running"
            write_json(output_dir / "worker-launch.json", launch_record)
            try:
                returncode = process.wait(timeout=timeout_seconds)
            except subprocess.TimeoutExpired:
                timed_out = True
                returncode = 124
                process.kill()
                process.wait()
    except subprocess.TimeoutExpired:
        timed_out = True
        returncode = 124
    except FileNotFoundError as exc:
        returncode = 127
        err_file.write_text(str(exc) + "\n", encoding="utf-8")

    finished_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    stderr_text = err_file.read_text(encoding="utf-8", errors="replace") if err_file.exists() else ""
    session_id = extract_session_id(stderr_text)

    launch_record["status"] = "timed_out" if timed_out else "finished"
    launch_record["returncode"] = returncode
    launch_record["timed_out"] = timed_out
    launch_record["session_id"] = session_id
    launch_record["finished_at"] = finished_at
    write_json(output_dir / "worker-launch.json", launch_record)

    session_record = {
        "task_id": task.get("task_id"),
        "task_path": str(task_copy),
        "output_dir": str(output_dir),
        "workdir": str(workdir),
        "prompt_file": str(prompt_file),
        "stdout_file": str(out_file),
        "stderr_file": str(err_file),
        "session_id": session_id,
        "command": cmd,
        "returncode": returncode,
        "timed_out": timed_out,
        "started_at": started_at,
        "finished_at": finished_at,
    }
    write_json(output_dir / "worker-session.json", session_record)

    validation = validate_task_output(task_copy, str(output_dir))
    if returncode not in (0, None):
        validation["ok"] = False
        validation.setdefault("errors", []).append(f"worker_returncode_nonzero: {returncode}")
    if timed_out:
        validation["ok"] = False
        validation.setdefault("errors", []).append("worker_timed_out")
    write_json(output_dir / "worker-validation.json", validation)

    print(json.dumps({
        "ok": validation["ok"],
        "task_id": task.get("task_id"),
        "output_dir": str(output_dir),
        "session_id": session_id,
        "returncode": returncode,
        "validation_report": str(output_dir / "worker-validation.json"),
    }, indent=2, ensure_ascii=False))

    if validation["ok"] or args.allow_incomplete:
        return 0
    return 1


if __name__ == "__main__":
    sys.exit(main())
