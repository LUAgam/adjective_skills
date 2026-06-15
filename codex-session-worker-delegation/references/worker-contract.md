# Worker Contract

Use this contract when a main agent delegates a bounded task to a local Codex CLI worker session.

## Task Packet

The task packet should be JSON. It may reuse existing `subagent-task.json` files.

Required top-level intent:

```json
{
  "task_id": "battery_anode_periodic_filter_attempt_1",
  "flow_id": "topic2_l5_collection",
  "attempt": 1,
  "max_attempts": 2,
  "assignment": {
    "page_domain": "battery_anode",
    "component_domain": "periodic_filter",
    "task_type": "component_deep_collection",
    "requested_layers": ["L3", "L4", "L5"]
  },
  "inputs": {
    "url_or_route": "https://dev.lib-mat.ac.cn/...",
    "storage_state_path": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/auth/storage-state.json",
    "baseline_artifact_dir": "topic2/baseline/battery_anode",
    "artifact_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/output"
  },
  "bounds": {
    "allowed_action_classes": ["read_only_safe", "query_safe"],
    "forbidden_action_classes": ["submit", "save", "delete", "download", "upload", "logout"],
    "must_not_write": [
      "coverage-matrix.json",
      "layer-status.json",
      "flow-status.json",
      "alignment/findings.json",
      "final-report.md"
    ]
  },
  "outputs": {
    "output_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/output",
    "required_files": [
      "subagent-fragment.json",
      "coverage-fragment.json",
      "layer-status-fragment.json",
      "summary.md"
    ]
  },
  "delegation": {
    "backend": "codex_session",
    "worker_skill": "codex-session-worker-delegation",
    "worker_type": "codex_cli_session",
    "timeout_seconds": 3600
  },
  "isolation": {
    "mode": "strict",
    "root_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1",
    "workspace_policy": "per_worker_worktree_or_copy",
    "workspace_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/workspace",
    "output_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/output",
    "tmp_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/tmp",
    "browser_profile_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/browser-profile",
    "downloads_dir": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/downloads",
    "storage_state_policy": "copy",
    "storage_state_copy": "/tmp/libmat-isolated-runs/topic2_l5_collection/battery_anode_periodic_filter_attempt_1/auth/storage-state.json",
    "codex_home_policy": "shared_default",
    "write_scope": "output_dir_only"
  },
  "archive": {
    "mode": "main_agent_verified_archive",
    "main_artifact_subdir": "subagents/battery_anode_periodic_filter_attempt_1",
    "archive_after_validation": true
  },
  "acceptance": {
    "criteria": [
      "required_files_exist",
      "json_parseable",
      "claims_have_evidence_paths",
      "worker_workspace_isolated",
      "output_dir_disjoint",
      "storage_state_private_copy",
      "evidence_paths_within_output_or_baseline",
      "skipped_actions_have_reason",
      "no_global_file_writes",
      "summary_present"
    ]
  },
  "worker_instructions": [
    "Use browser evidence as primary evidence.",
    "Record gaps instead of asking the user for clarification.",
    "Write only to outputs.output_dir.",
    "Do not copy output into the main artifact directory; the main agent archives accepted output after validation."
  ]
}
```

`isolation.mode=strict` means the main agent launches the worker from `isolation.workspace_dir`, not from the main repo. `strict_plus` additionally isolates `CODEX_HOME` and requires a task-local `codex-home/`; use it only when Codex configuration, skill/plugin cache, or session history must not be shared.

## Worker Output Directory

The worker output directory should contain:

```text
worker-task.json
worker-prompt.md
worker-launch.json
worker.out
worker.err
worker-session.json
worker-validation.json
subagent-fragment.json
coverage-fragment.json
layer-status-fragment.json
summary.md
screenshots/
inventory/
behavior/
network/
skipped-actions.json
```

The launcher writes `worker-task.json`, `worker-prompt.md`, `worker-launch.json`, `worker-session.json`, and `worker-validation.json`. The Codex CLI writes `worker.out` and `worker.err`. The fragment files and evidence directories are written by the worker session.

In archive mode, this directory remains the worker's isolated output. The main agent may copy accepted files into `<main-artifact-dir>/subagents/<task-id>/` only after `worker-validation.json` passes or after a partial output is explicitly accepted with recorded gaps.

## Progress Monitoring

Long-running Codex worker sessions can be slow to start or slow to exit. Check progress without interfering:

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/monitor_codex_worker.py \
  --out topic2/workers/battery_anode_periodic_filter_attempt_1
```

The monitor is read-only. It may inspect:

- `worker-launch.json` for runner PID, worker PID, command, output paths, and start time;
- `worker.err` for the explicit session id and tool-call progress;
- `worker.out` for final assistant output if already written;
- required fragment files and JSON parseability;
- newest file timestamp and age;
- `/proc/<pid>` liveness when available.

Do not use `resume_codex_worker.py` for progress checks. Resume changes the session by sending a new prompt. Monitoring must not write stdin, resume the worker, or kill the worker process.

## Fragment Expectations

`subagent-fragment.json` should identify:

- `task_id`
- `status`: `accepted`, `partial`, `blocked`, or `failed`
- `completed_layers`
- `claims`
- `evidence`
- `gaps`
- `skipped_actions`

`coverage-fragment.json` should include coverage rows or a comparable list of collected states. Every completed state should include evidence paths.

`layer-status-fragment.json` should state requested layers, completed layers, blocked layers, and unsupported claims.

`summary.md` should be concise. It should not replace machine-readable evidence.

## Evidence Path Rule

Do not accept a fragment claim unless it points to evidence inside the worker output directory or to an explicitly provided baseline artifact path.

Acceptable evidence examples:

- `screenshots/default.png`
- `inventory/control-inventory.json`
- `behavior/click-probe-highlight.json`
- `network/search-request.json`
- `../baseline/page-snapshot.json`

Unsupported examples:

- "observed in browser" with no path
- "API says so" with no captured response path
- "worker confirmed complete" with no structured fragment
- evidence written directly into the main artifact directory by the worker

## Strict Isolation Expectations

For tasks with `isolation.mode=strict`, require:

- `worker-session.json` has a non-empty `session_id`;
- `isolation.workspace_dir` is not the main repo and is the `codex exec -C` working directory;
- `outputs.output_dir` equals or is inside `isolation.output_dir`;
- output directories do not overlap across workers;
- copied `storage_state_path` points to the task-local `auth/storage-state.json` when browser auth is needed;
- `TMPDIR`, browser profile, downloads, and cache paths are task-local when browser collection can write them;
- retries use a new `attempt`, new isolation root, and fresh Codex session.

## Retry Rule

Retries should start a new Codex session. Do not resume a failed worker for retry unless the task was designed as an interaction continuation.

For retries:

1. Preserve the failed worker directory.
2. Write a new task packet with `attempt` incremented.
3. Include the failure reason and narrower acceptance guidance.
4. Launch a fresh worker session.
5. Mark the task `blocked` or `unverified_gap` after `max_attempts`.

## Resume Rule

Resume is for same-task continuation only:

- continuing after an `interaction_required` style handoff;
- supplying additional local artifact paths;
- asking the worker to complete a missing fragment file before the task has been adjudicated.

Resume is not the normal retry path.
