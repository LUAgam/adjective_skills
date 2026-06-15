#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any


def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def rel(path: Path, root: Path) -> str:
    return str(path.relative_to(root))


def safe_load(path: Path) -> Any | None:
    try:
        return load_json(path)
    except Exception:
        return None


def collect_artifact(artifact_dir: Path) -> dict[str, Any]:
    layer_status = safe_load(artifact_dir / "layer-status.json") or {}
    coverage = safe_load(artifact_dir / "coverage-matrix.json") or {}
    flow_status = safe_load(artifact_dir / "flow-status.json") or {}

    page_domains = []
    for item in layer_status.get("page_domains", []) if isinstance(layer_status, dict) else []:
        if isinstance(item, dict):
            page_domains.append(
                {
                    "id": item.get("id"),
                    "route_or_url": item.get("route_or_url"),
                    "completed_depth": item.get("completed_depth"),
                    "gap_count": len(item.get("gaps") or []),
                    "artifact_paths": item.get("artifact_paths") or [],
                }
            )

    coverage_rows = []
    for row in coverage.get("rows", []) if isinstance(coverage, dict) else []:
        if isinstance(row, dict):
            coverage_rows.append(
                {
                    "domain": row.get("domain"),
                    "route_or_state": row.get("route_or_state"),
                    "completed_layer": row.get("completed_layer"),
                    "blocked_or_gaps": row.get("blocked_or_gaps") or [],
                    "supported_claims": row.get("supported_claims") or [],
                    "evidence": row.get("evidence") or [],
                }
            )

    worker_fragments = []
    for path in sorted((artifact_dir / "subagents" / "pages").glob("*/subagent-fragment.json")):
        fragment = safe_load(path)
        if not isinstance(fragment, dict):
            continue
        worker_dir = path.parent
        worker_fragments.append(
            {
                "worker_dir": rel(worker_dir, artifact_dir),
                "fragment_path": rel(path, artifact_dir),
                "task_id": fragment.get("task_id"),
                "status": fragment.get("status"),
                "page_domain": fragment.get("page_domain"),
                "component_domain": fragment.get("component_domain"),
                "completed_layer": fragment.get("completed_layer"),
                "claim_count": len(fragment.get("claims") or []),
                "gap_count": len(fragment.get("gaps") or []),
                "evidence_paths": fragment.get("evidence_paths") or [],
            }
        )

    state_files = [rel(path, artifact_dir) for path in sorted((artifact_dir / "subagents" / "pages").glob("*/states/**/state.json"))]
    skipped_files = [rel(path, artifact_dir) for path in sorted((artifact_dir / "subagents" / "pages").glob("*/skipped-actions.json"))]

    return {
        "artifact_dir": str(artifact_dir),
        "requested_depth": layer_status.get("requested_depth") if isinstance(layer_status, dict) else None,
        "completed_depth": layer_status.get("completed_depth") if isinstance(layer_status, dict) else None,
        "page_domains": page_domains,
        "coverage_rows": coverage_rows,
        "worker_fragments": worker_fragments,
        "state_files": state_files,
        "skipped_action_files": skipped_files,
        "blocked_layers": layer_status.get("blocked_layers", []) if isinstance(layer_status, dict) else [],
        "unsupported_claims": layer_status.get("unsupported_claims", []) if isinstance(layer_status, dict) else [],
        "flow_status": {
            "status": flow_status.get("status") if isinstance(flow_status, dict) else None,
            "orchestration_mode": flow_status.get("orchestration_mode") if isinstance(flow_status, dict) else None,
            "delegation_backend": flow_status.get("delegation_backend") if isinstance(flow_status, dict) else None,
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a lightweight evidence index from LibMat deep collection artifacts.")
    parser.add_argument("--artifact-dir", required=True, help="Topic artifact root produced by libmat-deep-page-collector.")
    parser.add_argument("--out-dir", required=True, help="Output directory for evidence-index.json.")
    args = parser.parse_args()

    artifact_dir = Path(args.artifact_dir).resolve()
    out_dir = Path(args.out_dir).resolve()
    index = collect_artifact(artifact_dir)
    write_json(out_dir / "evidence-index.json", index)
    print(json.dumps({"ok": True, "out": str(out_dir / "evidence-index.json"), "page_domains": len(index["page_domains"]), "worker_fragments": len(index["worker_fragments"])}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
