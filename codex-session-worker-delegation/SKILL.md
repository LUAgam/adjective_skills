---
name: codex-session-worker-delegation
description: Run bounded worker tasks in isolated Codex CLI sessions from task-packet files, then validate fragment outputs for main-agent orchestration. Use when Codex needs subagent-like delegation through local `codex exec` sessions, explicit session-id resume, disjoint worker output directories, retryable page/component collection tasks, LibMat deep-collection worker backends, or any workflow where a main agent must schedule, launch, validate, and merge independent Codex worker artifacts.
---

# Codex Session Worker Delegation

## Purpose

Use this skill when a main agent needs worker-style delegation but the execution backend is a new local Codex CLI session instead of an in-process subagent.

The orchestration semantics stay the same:

```text
main agent -> task packet -> Codex worker session -> fragment files -> main agent validation and merge
```

## Core Rules

- Treat the main agent as scheduler, credential owner, merge owner, retry owner, and final adjudicator.
- Treat each Codex session as a bounded worker for exactly one page-domain, component-domain, review, or collection task.
- Pass all worker context through files. Do not rely on prior conversation memory.
- Give every worker a disjoint output directory.
- Let workers write only their assigned output directory.
- Do not let workers update global files such as `coverage-matrix.json`, `layer-status.json`, `flow-status.json`, `alignment/findings.json`, or final reports.
- When a task sets `isolation.mode=strict`, launch the worker from its own workspace and output root. The worker workspace must not be the main repo, and the worker output must not be the main artifact directory.
- In strict mode, archive accepted output only from the main agent after validation; workers must not copy their own output into global artifact directories.
- Validate worker artifacts mechanically before merging any claim.
- Retry failed or incomplete work with a fresh Codex session and a narrower task packet.

## Workflow

1. Create or receive a task packet, usually shaped like `subagent-task.json`.
2. Ensure the packet contains `task_id`, assignment, inputs, bounds, outputs, and acceptance criteria.
3. Run a worker session with `scripts/run_codex_worker.py`.
4. Inspect `worker-session.json`, `worker-validation.json`, stdout, stderr, and fragment files.
5. Merge only accepted fragment evidence into global artifacts.
6. If validation fails, preserve the failed output directory and start a new attempt with a fresh task packet.

While a worker is running, inspect progress only with `scripts/monitor_codex_worker.py` or read-only file commands. Do not send stdin to the worker session, do not call resume, and do not kill the worker just to check progress.

Use `references/worker-contract.md` for the task packet and fragment contract details.

## Scripts

### Start One Worker

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py \
  --task topic2/tasks/battery_anode_periodic_filter/worker-task.json \
  --workdir /opt/mat/mat-lib.ai/requirement \
  --timeout 3600
```

For strict isolation, prepare the worker root first and pass the isolated workspace and output directory:

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/run_codex_worker.py \
  --task /tmp/libmat-isolated-runs/topic2/task_a/worker-task.json \
  --workdir /tmp/libmat-isolated-runs/topic2/task_a/workspace \
  --out-dir /tmp/libmat-isolated-runs/topic2/task_a/output \
  --timeout 3600
```

Set per-worker environment variables before launch when browser collection may write temp/cache/profile files:

```bash
export TMPDIR=/tmp/libmat-isolated-runs/topic2/task_a/tmp
export PLAYWRIGHT_BROWSERS_PATH=/tmp/libmat-isolated-runs/topic2/task_a/playwright-browsers
```

Default timeout is one hour (`3600` seconds). If `--timeout` is omitted, the runner uses `delegation.timeout_seconds` from the task packet, then `CODEX_WORKER_TIMEOUT_SECONDS`, then `3600`.

The script writes these files inside the worker output directory:

- `worker-task.json`
- `worker-prompt.md`
- `worker-launch.json`
- `worker.out`
- `worker.err`
- `worker-session.json`
- `worker-validation.json`

The worker itself must write the task-required fragment files, normally:

- `subagent-fragment.json`
- `coverage-fragment.json`
- `layer-status-fragment.json`
- `summary.md`

### Monitor Without Interrupting

Use this while a worker is still running:

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/monitor_codex_worker.py \
  --out topic2/tasks/example \
  --tail-lines 60
```

The monitor is read-only. It reports session id, launcher/worker PIDs, whether required fragment files exist, newest file age, stdout/stderr tails, and current artifact status. It does not write stdin, resume, or terminate the worker.

### Resume One Worker Session

Use resume only when the same worker task naturally needs a continuation. Do not use resume for retries; retries should use a new task packet and a fresh session.

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/resume_codex_worker.py \
  --session-json topic2/tasks/example/worker-session.json \
  --prompt-file topic2/tasks/example/resume-prompt.md \
  --workdir /opt/mat/mat-lib.ai/requirement
```

### Validate Output Only

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/validate_worker_output.py \
  --task topic2/tasks/example/worker-task.json \
  --out topic2/tasks/example \
  --write-report topic2/tasks/example/worker-validation.json
```

### Smoke Test

Run the bundled smoke test before using this as an orchestration backend in a new environment:

```bash
python3 .codex/skills/codex-session-worker-delegation/scripts/self_test.py \
  --workdir /opt/mat/mat-lib.ai/requirement \
  --out /tmp/codex-session-worker-self-test
```

The smoke test starts a real `codex exec` worker that writes minimal fragment files, then validates them.

## LibMat Deep-Collection Use

For `libmat-deep-page-collector`, set:

```json
{
  "orchestration_mode": "subagent_backed",
  "delegation_backend": "codex_session",
  "worker_type": "codex_cli_session",
  "worker_timeout_seconds": 3600,
  "isolation": {
    "mode": "strict"
  },
  "archive": {
    "mode": "main_agent_verified_archive"
  }
}
```

Keep LibMat page-domain and component-domain task semantics unchanged. When `isolation.mode=strict`, the main agent must allocate a per-worker workspace, output directory, temp/cache/browser-profile directories, and private storage-state copy before launch. The Codex-session worker is only an execution backend. The LibMat main agent still owns skeleton discovery, storage-state handling, high-risk decisions, accepted-output archiving, global merges, L5/L6 adjudication, and final reporting.

For state-differentiated filter components, require the worker task packet to name the visual groups, behavior probes, request-payload evidence, and downstream result evidence needed for L4/L5. If the worker returns style-only or click-only evidence for a data/filter claim, validate it as incomplete.

## Failure Handling

Classify a worker task as failed or incomplete when:

- `codex exec` exits nonzero or times out;
- no session id is captured;
- required files are missing;
- JSON fragments are not parseable;
- claims lack evidence paths;
- skipped actions lack reasons;
- the worker wrote outside its output directory;
- strict isolation paths are missing, shared with the main repo, or overlap another worker;
- completed layer exceeds the captured evidence depth.

Preserve failed artifacts and record the failure in the parent flow status. Do not merge incomplete fragments as complete evidence.
