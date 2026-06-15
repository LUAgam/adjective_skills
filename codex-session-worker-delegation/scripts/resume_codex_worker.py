#!/usr/bin/env python3
"""Resume an existing Codex worker session by explicit session id."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path


def next_resume_index(output_dir: Path) -> int:
    indices: list[int] = []
    for path in output_dir.glob("resume-*.out"):
        stem = path.stem
        try:
            indices.append(int(stem.split("-", 1)[1]))
        except (IndexError, ValueError):
            continue
    return max(indices, default=0) + 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--session-json", required=True, help="Path to worker-session.json from run_codex_worker.py.")
    parser.add_argument("--prompt-file", required=True, help="Prompt file for the resume turn.")
    parser.add_argument("--workdir", help="Working directory for codex exec resume. Defaults to session workdir.")
    parser.add_argument("--timeout", type=int, default=3600, help="Resume timeout in seconds.")
    parser.add_argument("--profile", default=os.environ.get("CODEX_PROFILE", ""), help="Optional Codex profile.")
    parser.add_argument("--codex-bin", default=os.environ.get("CODEX_BIN", "codex"), help="Codex CLI binary.")
    parser.add_argument("--no-bypass", action="store_true", help="Do not pass --dangerously-bypass-approvals-and-sandbox.")
    args = parser.parse_args(argv)

    session_json = Path(args.session_json).resolve()
    session = json.loads(session_json.read_text(encoding="utf-8"))
    session_id = session.get("session_id")
    if not session_id:
        print(f"No session_id in {session_json}", file=sys.stderr)
        return 2

    output_dir = Path(session.get("output_dir") or session_json.parent).resolve()
    workdir = Path(args.workdir or session.get("workdir") or os.getcwd()).resolve()
    prompt_file = Path(args.prompt_file).resolve()
    index = next_resume_index(output_dir)
    out_file = output_dir / f"resume-{index}.out"
    err_file = output_dir / f"resume-{index}.err"

    cmd = [args.codex_bin, "exec"]
    if args.profile:
        cmd.extend(["--profile", args.profile])
    cmd.extend(["resume", session_id])
    if not args.no_bypass:
        cmd.append("--dangerously-bypass-approvals-and-sandbox")
    cmd.extend(["-o", str(out_file), "-"])

    started_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    returncode: int
    timed_out = False
    try:
        with prompt_file.open("rb") as stdin, err_file.open("wb") as stderr:
            completed = subprocess.run(
                cmd,
                stdin=stdin,
                stderr=stderr,
                cwd=str(workdir),
                timeout=args.timeout,
                check=False,
            )
            returncode = completed.returncode
    except subprocess.TimeoutExpired:
        returncode = 124
        timed_out = True
    except FileNotFoundError as exc:
        returncode = 127
        err_file.write_text(str(exc) + "\n", encoding="utf-8")

    finished_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    resume_record = {
        "session_id": session_id,
        "resume_index": index,
        "prompt_file": str(prompt_file),
        "stdout_file": str(out_file),
        "stderr_file": str(err_file),
        "workdir": str(workdir),
        "command": cmd,
        "returncode": returncode,
        "timed_out": timed_out,
        "started_at": started_at,
        "finished_at": finished_at,
    }
    record_file = output_dir / f"resume-{index}.json"
    record_file.write_text(json.dumps(resume_record, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "ok": returncode == 0,
        "session_id": session_id,
        "resume_index": index,
        "returncode": returncode,
        "record_file": str(record_file),
    }, indent=2, ensure_ascii=False))
    return 0 if returncode == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
