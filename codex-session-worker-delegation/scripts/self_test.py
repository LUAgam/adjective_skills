#!/usr/bin/env python3
"""Smoke-test the Codex session worker launcher with a minimal task packet."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path


def build_task(out_dir: Path) -> dict[str, object]:
    return {
        "task_id": "codex_worker_smoke_attempt_1",
        "flow_id": "codex_session_worker_self_test",
        "attempt": 1,
        "max_attempts": 1,
        "assignment": {
            "page_domain": "self_test",
            "component_domain": "fragment_contract",
            "task_type": "local_fragment_smoke",
            "requested_layers": ["L0"],
        },
        "inputs": {
            "artifact_dir": str(out_dir),
        },
        "bounds": {
            "allowed_action_classes": ["local_file_write"],
            "forbidden_action_classes": ["browser", "network", "submit", "save", "delete", "download", "upload", "logout"],
            "must_not_write": [
                "coverage-matrix.json",
                "layer-status.json",
                "flow-status.json",
                "alignment/findings.json",
                "final-report.md",
            ],
        },
        "outputs": {
            "output_dir": str(out_dir),
            "required_files": [
                "subagent-fragment.json",
                "coverage-fragment.json",
                "layer-status-fragment.json",
                "summary.md",
            ],
        },
        "delegation": {
            "backend": "codex_session",
            "worker_skill": "codex-session-worker-delegation",
            "worker_type": "codex_cli_session",
            "timeout_seconds": 3600,
        },
        "acceptance": {
            "criteria": [
                "required_files_exist",
                "json_parseable",
                "accepted_claim_has_evidence_path",
                "summary_present",
                "no_global_file_writes",
            ],
        },
        "worker_instructions": [
            "This is a local smoke test. Do not browse the web and do not open a browser.",
            "Write only the required files inside outputs.output_dir.",
            "Use worker-task.json as the evidence path for the accepted claim.",
            "Write subagent-fragment.json with status accepted, completed_layers ['L0'], one claim, and evidence_paths ['worker-task.json'].",
            "Write coverage-fragment.json with one row for the self_test component and evidence_paths ['worker-task.json'].",
            "Write layer-status-fragment.json with requested_layers ['L0'], completed_layers ['L0'], blocked_layers [], unsupported_claims [].",
            "Write summary.md with one short sentence.",
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workdir", default=str(Path.cwd()), help="Working directory for codex exec.")
    parser.add_argument("--out", default="/tmp/codex-session-worker-self-test", help="Self-test output directory.")
    parser.add_argument("--timeout", type=int, default=3600, help="Worker timeout in seconds.")
    parser.add_argument("--codex-bin", default="codex", help="Codex CLI binary.")
    parser.add_argument("--skip-resume", action="store_true", help="Skip explicit session-id resume smoke check.")
    args = parser.parse_args(argv)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    task_path = out_dir / "self-test-task.json"
    task_path.write_text(json.dumps(build_task(out_dir), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    runner = Path(__file__).resolve().parent / "run_codex_worker.py"
    cmd = [
        sys.executable,
        str(runner),
        "--task",
        str(task_path),
        "--workdir",
        str(Path(args.workdir).resolve()),
        "--timeout",
        str(args.timeout),
        "--codex-bin",
        args.codex_bin,
    ]
    completed = subprocess.run(cmd, check=False, text=True, capture_output=True)
    resume_report = None
    resume_ok = True
    if completed.returncode == 0 and not args.skip_resume:
        resume_prompt = out_dir / "resume-prompt.md"
        resume_prompt.write_text(
            "Continue the same bounded worker session. Write only inside the assigned output directory. "
            "Create resume-check.json with this exact JSON shape: "
            "{\"resume_ok\": true, \"evidence_paths\": [\"worker-session.json\"]}. "
            "Do not modify the existing fragment files. Keep the final response short.\n",
            encoding="utf-8",
        )
        resume_runner = Path(__file__).resolve().parent / "resume_codex_worker.py"
        resume_cmd = [
            sys.executable,
            str(resume_runner),
            "--session-json",
            str(out_dir / "worker-session.json"),
            "--prompt-file",
            str(resume_prompt),
            "--workdir",
            str(Path(args.workdir).resolve()),
            "--timeout",
            str(args.timeout),
            "--codex-bin",
            args.codex_bin,
        ]
        resume_completed = subprocess.run(resume_cmd, check=False, text=True, capture_output=True)
        resume_check = out_dir / "resume-check.json"
        resume_json = None
        if resume_check.exists():
            try:
                resume_json = json.loads(resume_check.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                resume_json = None
        resume_ok = resume_completed.returncode == 0 and isinstance(resume_json, dict) and resume_json.get("resume_ok") is True
        resume_report = {
            "ok": resume_ok,
            "returncode": resume_completed.returncode,
            "stdout": resume_completed.stdout,
            "stderr": resume_completed.stderr,
            "resume_check": str(resume_check),
            "resume_check_json": resume_json,
        }
    report = {
        "ok": completed.returncode == 0 and resume_ok,
        "returncode": completed.returncode,
        "out_dir": str(out_dir),
        "runner_stdout": completed.stdout,
        "runner_stderr": completed.stderr,
        "resume": resume_report,
        "validation_report": str(out_dir / "worker-validation.json"),
    }
    report_path = out_dir / "self-test-report.json"
    report_path.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 0 if report["ok"] else completed.returncode or 1


if __name__ == "__main__":
    sys.exit(main())
