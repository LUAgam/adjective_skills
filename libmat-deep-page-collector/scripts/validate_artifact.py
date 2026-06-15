#!/usr/bin/env python3
import argparse
import json
import sys
from pathlib import Path
from typing import Any


REQUIRED_BASELINE_FILES = [
    "manifest.json",
    "summary.md",
    "screenshots/viewport.png",
    "screenshots/full-page.png",
    "network/network-events.json",
    "network/failed-requests.json",
]

OPTIONAL_JSON_FILES = [
    "run-contract.json",
    "user-flow.json",
    "flow-status.json",
    "layer-status.json",
    "coverage-matrix.json",
    "page-snapshot.json",
    "storage/local-session-storage.json",
    "storage/indexeddb-summary.json",
    "accessibility/accessibility.json",
    "interactions/interaction-snapshots.json",
    "alignment/findings.json",
]

LAYER_ORDER = {
    "L0": 0,
    "L1": 1,
    "L2": 2,
    "L3": 3,
    "L4": 4,
    "L5": 5,
    "L6": 6,
}

DEPTH_ORDER = {
    f"L0-L{i}": i for i in range(0, 7)
}

ALIGNMENT_REQUIRED_FIELDS = [
    "id",
    "priority",
    "layer",
    "category",
    "page_domain",
    "component_state",
    "real_system_evidence",
    "comparison_evidence",
    "finding",
    "expected_behavior",
    "actual_behavior",
    "status",
]


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []
        self.info: list[str] = []

    def error(self, message: str) -> None:
        self.errors.append(message)

    def warning(self, message: str) -> None:
        self.warnings.append(message)

    def note(self, message: str) -> None:
        self.info.append(message)

    def to_dict(self, strict: bool) -> dict[str, Any]:
        return {
            "ok": not self.errors and not (strict and self.warnings),
            "strict": strict,
            "errors": self.errors,
            "warnings": self.warnings,
            "info": self.info,
        }


def load_json(path: Path, report: Report) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        report.error(f"Missing JSON file: {path}")
    except json.JSONDecodeError as exc:
        report.error(f"Invalid JSON {path}: {exc}")
    except UnicodeDecodeError as exc:
        report.error(f"Invalid UTF-8 {path}: {exc}")
    return None


def check_exists(artifact: Path, rel: str, report: Report, required: bool = True) -> bool:
    path = artifact / rel
    if path.exists():
        return True
    if required:
        report.error(f"Missing required artifact: {rel}")
    else:
        report.warning(f"Missing optional artifact: {rel}")
    return False


def check_baseline(artifact: Path, report: Report) -> None:
    for rel in REQUIRED_BASELINE_FILES:
        check_exists(artifact, rel, report)

    manifest = load_json(artifact / "manifest.json", report) if (artifact / "manifest.json").exists() else None
    if isinstance(manifest, dict):
        limitations = manifest.get("limitations")
        if not isinstance(limitations, list) or not limitations:
            report.error("manifest.json must include non-empty limitations.")
        meta = manifest.get("meta")
        if not isinstance(meta, dict):
            report.error("manifest.json must include meta object.")
        else:
            for field in ["targetUrl", "finalUrl", "capturedAt", "browser", "viewport"]:
                if field not in meta:
                    report.warning(f"manifest.meta missing {field}.")
        frames = manifest.get("frames")
        if not isinstance(frames, list) or not frames:
            report.warning("manifest.json has no frame inventory.")

    summary_path = artifact / "summary.md"
    if summary_path.exists():
        summary = summary_path.read_text(encoding="utf-8", errors="replace")
        if "Limitations" not in summary and "limitations" not in summary:
            report.warning("summary.md does not contain a limitations section.")

    frame_files = sorted((artifact / "frames").glob("frame-*.json"))
    if not frame_files:
        report.warning("No frames/frame-*.json files found.")
    for path in frame_files:
        load_json(path, report)

    for rel in OPTIONAL_JSON_FILES:
        path = artifact / rel
        if path.exists():
            load_json(path, report)

    for path in sorted((artifact / "network").glob("*.json")):
        load_json(path, report)

    subagent_dir = artifact / "subagents"
    if subagent_dir.exists():
        for path in sorted(subagent_dir.glob("**/*.json")):
            load_json(path, report)


def check_depth_files(artifact: Path, mode: str, report: Report) -> None:
    run_contract_path = artifact / "run-contract.json"
    layer_status_path = artifact / "layer-status.json"
    coverage_path = artifact / "coverage-matrix.json"

    if not run_contract_path.exists():
        report.warning("Missing run-contract.json; L0 scope is not machine-readable.")
    if not layer_status_path.exists():
        report.warning("Missing layer-status.json; requested/completed depth is not machine-readable.")
    if not coverage_path.exists():
        report.warning("Missing coverage-matrix.json; page-domain coverage is not machine-readable.")

    run_contract = load_json(run_contract_path, report) if run_contract_path.exists() else None
    layer_status = load_json(layer_status_path, report) if layer_status_path.exists() else None
    coverage = load_json(coverage_path, report) if coverage_path.exists() else None

    if isinstance(run_contract, dict):
        for field in ["mode", "requested_depth", "scope", "actions", "outputs"]:
            if field not in run_contract:
                report.error(f"run-contract.json missing required field: {field}")
        requested = run_contract.get("requested_depth")
        if requested is not None and requested not in DEPTH_ORDER:
            report.error(f"run-contract.json has invalid requested_depth: {requested}")
        if run_contract.get("mode") != mode:
            report.warning(f"run-contract mode {run_contract.get('mode')} differs from requested validation mode {mode}.")

    if isinstance(layer_status, dict):
        for field in ["mode", "requested_depth", "completed_depth", "page_domains", "blocked_layers", "unsupported_claims"]:
            if field not in layer_status:
                report.error(f"layer-status.json missing required field: {field}")
        requested = layer_status.get("requested_depth")
        completed = layer_status.get("completed_depth")
        if requested not in DEPTH_ORDER:
            report.error(f"layer-status.json has invalid requested_depth: {requested}")
        if completed not in DEPTH_ORDER:
            report.error(f"layer-status.json has invalid completed_depth: {completed}")
        if requested in DEPTH_ORDER and completed in DEPTH_ORDER and DEPTH_ORDER[completed] > DEPTH_ORDER[requested]:
            report.error("layer-status completed_depth cannot exceed requested_depth.")
        page_domains = layer_status.get("page_domains")
        if not isinstance(page_domains, list) or not page_domains:
            report.warning("layer-status.json has no page_domains entries.")

    if isinstance(coverage, dict):
        rows = coverage.get("rows")
        if not isinstance(rows, list) or not rows:
            report.warning("coverage-matrix.json has no rows.")
        elif all(not row.get("evidence") for row in rows if isinstance(row, dict)):
            report.warning("coverage-matrix rows do not include evidence paths.")

    if mode == "demo_runtime_alignment":
        for rel in ["run-contract.json", "layer-status.json", "coverage-matrix.json"]:
            if not (artifact / rel).exists():
                report.error(f"Demo/runtime alignment requires {rel}.")
        if not ((artifact / "alignment/findings.json").exists() or list((artifact / "alignment").glob("*.json"))):
            report.error("Demo/runtime alignment requires alignment/findings.json or alignment/*.json.")


def iter_alignment_findings(artifact: Path, report: Report) -> list[dict[str, Any]]:
    findings: list[dict[str, Any]] = []
    paths: list[Path] = []
    if (artifact / "alignment/findings.json").exists():
        paths.append(artifact / "alignment/findings.json")
    if (artifact / "alignment").exists():
        for path in sorted((artifact / "alignment").glob("*.json")):
            if path.name != "findings.json":
                paths.append(path)

    for path in paths:
        data = load_json(path, report)
        if isinstance(data, list):
            findings.extend(item for item in data if isinstance(item, dict))
        elif isinstance(data, dict):
            if isinstance(data.get("findings"), list):
                findings.extend(item for item in data["findings"] if isinstance(item, dict))
            else:
                findings.append(data)
    return findings


def check_alignment(artifact: Path, report: Report) -> None:
    findings = iter_alignment_findings(artifact, report)
    if not findings:
        return

    for index, finding in enumerate(findings):
        prefix = finding.get("id", f"finding[{index}]")
        for field in ALIGNMENT_REQUIRED_FIELDS:
            if field not in finding:
                report.error(f"{prefix} missing required alignment field: {field}")
        for field in ["real_system_evidence", "comparison_evidence"]:
            values = finding.get(field)
            if not isinstance(values, list) or not values:
                report.error(f"{prefix} field {field} must be a non-empty list.")
                continue
            for rel in values:
                if not isinstance(rel, str):
                    report.error(f"{prefix} has non-string evidence path in {field}.")
                    continue
                if rel.startswith("http://") or rel.startswith("https://"):
                    continue
                if not (artifact / rel).exists():
                    report.warning(f"{prefix} evidence path does not exist under artifact dir: {rel}")

        layer = finding.get("layer")
        if layer not in LAYER_ORDER:
            report.error(f"{prefix} invalid layer: {layer}")

        status = finding.get("status")
        if status == "unverified_gap" and finding.get("recommended_fix"):
            report.warning(f"{prefix} is unverified_gap but includes recommended_fix; ensure this is not treated as a confirmed defect.")


def write_report(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate LibMat deep collection artifact structure.")
    parser.add_argument("artifact_dir", help="Artifact directory to validate.")
    parser.add_argument(
        "--mode",
        choices=["baseline_capture", "targeted_deep_dive", "demo_runtime_alignment"],
        default="baseline_capture",
    )
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--write-report", help="Optional path for JSON validation report.")
    args = parser.parse_args()

    artifact = Path(args.artifact_dir)
    report = Report()
    if not artifact.exists() or not artifact.is_dir():
        report.error(f"Artifact directory does not exist: {artifact}")
    else:
        check_baseline(artifact, report)
        check_depth_files(artifact, args.mode, report)
        check_alignment(artifact, report)

    result = report.to_dict(args.strict)
    if args.write_report:
        write_report(Path(args.write_report), result)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
