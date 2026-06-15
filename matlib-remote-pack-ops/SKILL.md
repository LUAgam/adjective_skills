---
name: matlib-remote-pack-ops
description: Remote debug, sync, import, and E2E-verify MatLib topic runtime packs on the demo platform. Use when Codex needs to package a topic pack, upload it to a remote /root/mat-lib-demo deployment, import it through the backend Docker container, preserve other topic packs such as topic1, inspect logs/health, or run staged browser/API E2E validation for topic2 battery workflows.
---

# MatLib Remote Pack Ops

## Purpose

Use this skill for MatLib topic-pack deployment and remote validation work:

- package a local topic runtime pack,
- upload it to a remote `mat-lib-demo` server,
- import it using the backend container's Python environment,
- sync topic1/topic2 runtime products from `ai_transformation/runtime/<pack_id>` without replacing them with `.codex/skills/<skill_name>`,
- avoid deleting unrelated packs such as `topic1_energetic_pack_v2`,
- inspect health, pack directories, Docker state, and skill-agent logs,
- keep topic1 and topic2 jointly active through `__all_business__`,
- run a topic2 staged E2E path covering database, unified search condition, and property/model-fill confirmations.

Do not edit generated `skill.yaml` files as part of a topic pack. They are produced by the platform import path. The sync script excludes `skills/*/skill.yaml` and `skills/*/skill.yaml.signature` automatically.

## Required Safety Rules

- Never hardcode remote passwords in skill files, scripts, or final reports.
- Prefer SSH public-key auth for the configured demo host. The local `~/.ssh/id_ed25519.pub` key is expected to work for both `root@10.186.61.36` and `newadmin@10.186.61.36`.
- Use password env vars only as an explicit fallback: `MATLIB_REMOTE_PASSWORD` for SSH password auth and `MATLIB_REMOTE_SUDO_PASSWORD` when a non-root remote user needs sudo. Do not require these env vars when root key auth is available.
- Before import, back up the existing remote pack from both `data/pack_refresh/<pack_id>` and `backend/packs/<pack_id>`.
- Import through `docker exec matlib-backend python`, not host `python3`, because host Python may not have backend dependencies.
- After import, check remote health and verify unrelated pack/UI directories still exist.
- Do not use `--switch-active` for normal topic sync when topic1 and topic2 should both remain visible. Keep or restore `active_pack="__all_business__"` after sync.
- For topic2 validation, prefer ReAct/agent mode with preflight snapshot; fast-path runs can skip staged UI confirmation and LLM calls.
- Treat `suggested_asset_deposition` as a draft only. Do not claim official asset writes unless the platform asset service actually writes them.

## Scripts

### Sync and Import a Topic Pack

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/sync_pack_to_remote.py \
  --pack-dir /opt/mat/mat-lib.ai/requirement/ai_transformation/runtime/topic2_battery_pack_v2 \
  --remote-host 10.186.61.36 \
  --remote-user root \
  --remote-project /root/mat-lib-demo \
  --preserve-pack topic1_energetic_pack_v2
```

The script creates a tarball, uploads it to `/tmp`, backs up the old remote pack, ejects only the target pack, imports the new manifest from `/data/pack_refresh/<pack_id>/PACK_MANIFEST.yaml`, synchronizes `data/installed_packs.json` into the backend runtime registry while preserving resident packs, restarts the backend, and verifies health plus preserved pack directories. For normal joint-topic testing, confirm `active_pack` is `__all_business__` after sync so topic1 and topic2 are both visible in `/console/components`.

For topic1, sync the local runtime product itself and preserve topic2:

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/sync_pack_to_remote.py \
  --pack-dir /opt/mat/mat-lib.ai/requirement/ai_transformation/runtime/topic1_energetic_pack_v2 \
  --remote-host 10.186.61.36 \
  --remote-user root \
  --remote-project /root/mat-lib-demo \
  --preserve-pack topic2_battery_pack_v2
```

Do not replace `runtime/topic1_energetic_pack_v2/skills/*` with `.codex/skills/energetic-*`. The `.codex/skills/energetic-*` directories are Codex-side skill instructions; the platform runtime product is the package under `ai_transformation/runtime/topic1_energetic_pack_v2`.

### Run Topic2 Staged E2E

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/topic2_staged_e2e.py \
  --api-base http://10.186.61.36:8800 \
  --web-base http://10.186.61.36:5180 \
  --browser-screenshot \
  --out-dir /tmp/matlib-topic2-e2e
```

This starts preflight, launches ReAct/agent mode from the preflight snapshot, answers:

1. `database-selector`: HSSE / halide solid electrolyte database
2. `element-selector`: element search with include `Li`
3. `property-filter-panel`: confirm band gap filter, high-voltage ASSB boundary, and ECW/Conductivity model-fill targets

It verifies final output contains `Li2ZrCl6`, ECW/Conductivity evidence, `suggested_asset_deposition`, `result_completeness`, and no "未调用 LLM" fast-path text.

For password-based fallback only, pass `--auth-mode password` and read credentials from environment variables:

```bash
export MATLIB_REMOTE_PASSWORD='<ssh password>'
export MATLIB_REMOTE_SUDO_PASSWORD='<sudo password>' # optional; defaults to SSH password for non-root users

python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/sync_pack_to_remote.py \
  --auth-mode password \
  --remote-user newadmin \
  --pack-dir /opt/mat/mat-lib.ai/requirement/ai_transformation/runtime/topic2_battery_pack_v2 \
  --remote-host 10.186.61.36 \
  --remote-project /root/mat-lib-demo \
  --preserve-pack topic1_energetic_pack_v2
```

### Remote Debug

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/remote_debug.py \
  --remote-host 10.186.61.36 \
  --remote-user root \
  --remote-project /root/mat-lib-demo \
  --api-base http://10.186.61.36:8800 \
  --run-id <run_id>
```

For password fallback:

```bash
export MATLIB_REMOTE_PASSWORD='<ssh password>'
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/remote_debug.py \
  --auth-mode password \
  --remote-host 10.186.61.36 \
  --remote-user newadmin \
  --remote-project /root/mat-lib-demo \
  --api-base http://10.186.61.36:8800 \
  --run-id <run_id>
```

Use this for health, recent runs, Docker status, pack/UI directory checks, and optional `skill_agent LLM call` log inspection for a run.

## Reference

Read [references/remote-workflow.md](references/remote-workflow.md) when you need manual fallback commands, platform-specific caveats, active-scope recovery, or expected topic1/topic2 E2E assertions.
