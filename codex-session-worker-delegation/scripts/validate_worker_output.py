#!/usr/bin/env python3
"""Validate a Codex worker-session output directory."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


DEFAULT_REQUIRED_FILES = [
    "subagent-fragment.json",
    "coverage-fragment.json",
    "layer-status-fragment.json",
    "summary.md",
]


def load_json(path: Path) -> tuple[Any | None, str | None]:
    try:
        return json.loads(path.read_text(encoding="utf-8")), None
    except Exception as exc:  # noqa: BLE001 - validation should report any parse/read failure
        return None, str(exc)


def resolve_output_dir(task: dict[str, Any], task_path: Path, out_arg: str | None) -> Path:
    if out_arg:
        out = Path(out_arg)
    else:
        outputs = task.get("outputs") if isinstance(task.get("outputs"), dict) else {}
        inputs = task.get("inputs") if isinstance(task.get("inputs"), dict) else {}
        out = Path(outputs.get("output_dir") or inputs.get("artifact_dir") or task_path.parent)
    if out.is_absolute():
        return out.resolve()
    return (Path.cwd() / out).resolve()


def required_files(task: dict[str, Any]) -> list[str]:
    outputs = task.get("outputs") if isinstance(task.get("outputs"), dict) else {}
    files = outputs.get("required_files")
    if isinstance(files, list) and all(isinstance(item, str) for item in files):
        return files
    return DEFAULT_REQUIRED_FILES


def iter_key_values(value: Any, key_path: tuple[str, ...] = ()) -> list[tuple[tuple[str, ...], Any]]:
    found: list[tuple[tuple[str, ...], Any]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = (*key_path, str(key))
            found.append((child_path, child))
            found.extend(iter_key_values(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(iter_key_values(child, (*key_path, str(index))))
    return found


def collect_evidence_paths(value: Any) -> list[str]:
    paths: list[str] = []
    evidence_path_keys = {
        "evidence",
        "evidence_path",
        "evidence_paths",
        "real_system_evidence",
        "comparison_evidence",
    }
    for key_path, child in iter_key_values(value):
        key = key_path[-1].lower() if key_path else ""
        if key not in evidence_path_keys:
            continue
        if isinstance(child, str):
            paths.append(child)
        elif isinstance(child, list):
            paths.extend(item for item in child if isinstance(item, str))
        elif isinstance(child, dict):
            for nested_key in ("path", "paths", "file", "files"):
                nested = child.get(nested_key)
                if isinstance(nested, str):
                    paths.append(nested)
                elif isinstance(nested, list):
                    paths.extend(item for item in nested if isinstance(item, str))
    return sorted(set(paths))


def path_exists(path_text: str, output_dir: Path, task_path: Path) -> bool:
    if "://" in path_text:
        return True
    candidate = Path(path_text)
    if candidate.is_absolute():
        return candidate.exists()
    return (output_dir / candidate).exists() or (task_path.parent / candidate).exists()


def validate_task_output(task_path: Path, out_dir_arg: str | None = None) -> dict[str, Any]:
    task_path = task_path.resolve()
    task, task_error = load_json(task_path)
    report: dict[str, Any] = {
        "ok": False,
        "task_path": str(task_path),
        "task_id": None,
        "output_dir": None,
        "required_files": [],
        "missing_files": [],
        "json_errors": [],
        "errors": [],
        "warnings": [],
        "parsed_json_files": [],
        "session_id": None,
        "worker_returncode": None,
    }

    if task_error or not isinstance(task, dict):
        report["errors"].append(f"task_json_unreadable: {task_error}")
        return report

    report["task_id"] = task.get("task_id")
    output_dir = resolve_output_dir(task, task_path, out_dir_arg)
    report["output_dir"] = str(output_dir)
    req_files = required_files(task)
    report["required_files"] = req_files

    for rel in req_files:
        if not (output_dir / rel).exists():
            report["missing_files"].append(rel)

    json_files = [rel for rel in req_files if rel.endswith(".json")]
    for extra in ("worker-session.json", "skipped-actions.json"):
        if (output_dir / extra).exists() and extra not in json_files:
            json_files.append(extra)

    parsed: dict[str, Any] = {}
    for rel in json_files:
        path = output_dir / rel
        if not path.exists():
            continue
        value, error = load_json(path)
        if error:
            report["json_errors"].append({"file": rel, "error": error})
        else:
            parsed[rel] = value
            report["parsed_json_files"].append(rel)

    session = parsed.get("worker-session.json")
    if isinstance(session, dict):
        report["session_id"] = session.get("session_id")
        report["worker_returncode"] = session.get("returncode")
        if session.get("returncode") not in (0, None):
            report["errors"].append(f"worker_returncode_nonzero: {session.get('returncode')}")
        if not session.get("session_id"):
            report["warnings"].append("worker_session_id_missing")

    fragment = parsed.get("subagent-fragment.json")
    if isinstance(fragment, dict):
        status = fragment.get("status")
        claims = fragment.get("claims")
        evidence_paths = collect_evidence_paths(fragment)
        if status == "accepted" and not evidence_paths:
            report["errors"].append("accepted_fragment_has_no_evidence_paths")
        if claims:
            claim_values = claims if isinstance(claims, list) else list(claims.values()) if isinstance(claims, dict) else []
            for index, claim in enumerate(claim_values):
                if isinstance(claim, dict) and not collect_evidence_paths(claim):
                    report["warnings"].append(f"claim_{index}_has_no_evidence_paths")
        missing_evidence = [path for path in evidence_paths if not path_exists(path, output_dir, task_path)]
        if missing_evidence:
            report["warnings"].append({"missing_evidence_paths": missing_evidence})
    elif "subagent-fragment.json" not in report["missing_files"]:
        report["errors"].append("subagent_fragment_not_object")

    for rel, value in parsed.items():
        skipped = None
        if isinstance(value, dict):
            skipped = value.get("skipped_actions")
        if isinstance(skipped, list):
            for index, item in enumerate(skipped):
                if isinstance(item, dict) and not item.get("reason"):
                    report["errors"].append(f"{rel}: skipped_actions[{index}] missing reason")

    if report["missing_files"]:
        report["errors"].append("required_files_missing")
    if report["json_errors"]:
        report["errors"].append("json_parse_errors")

    report["ok"] = not report["errors"]
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--task", required=True, help="Path to worker task JSON.")
    parser.add_argument("--out", help="Worker output directory. Defaults to task outputs.output_dir.")
    parser.add_argument("--write-report", help="Optional path to write validation report JSON.")
    args = parser.parse_args(argv)

    report = validate_task_output(Path(args.task), args.out)
    text = json.dumps(report, indent=2, ensure_ascii=False)
    if args.write_report:
        Path(args.write_report).parent.mkdir(parents=True, exist_ok=True)
        Path(args.write_report).write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
