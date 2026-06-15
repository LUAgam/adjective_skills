# MatLib Remote Workflow Reference

## Default Endpoints

- Remote SSH host: `10.186.61.36`
- Remote project: `/root/mat-lib-demo`
- Backend API: `http://10.186.61.36:8800`
- Frontend: `http://10.186.61.36:5180`
- Backend container: `matlib-backend`

SSH public-key auth is the default for this host. The local `~/.ssh/id_ed25519.pub` key should be authorized for both `root@10.186.61.36` and `newadmin@10.186.61.36`, and the remote-pack scripts default to `root`.

Do not store passwords in this file. Use `MATLIB_REMOTE_PASSWORD` and, if different, `MATLIB_REMOTE_SUDO_PASSWORD` only when explicitly running a password fallback such as `--auth-mode password --remote-user newadmin`.

## Import Boundary

Remote import must run inside the backend container:

```bash
docker exec -i matlib-backend python - <<'PY'
from pathlib import Path
from app.db import init_db
from app.skills.loader import ensure_bootstrapped
from app.packs.ejector import eject_pack
from app.packs.importer import import_pack

pack_id = "topic2_battery_pack_v2"
manifest = Path("/data/pack_refresh/topic2_battery_pack_v2/PACK_MANIFEST.yaml")

init_db()
ensure_bootstrapped()
try:
    eject_pack(pack_id, remove_category=True)
except Exception as exc:
    print("eject skipped", type(exc).__name__, str(exc))
result = import_pack(manifest, switch_active=False)
print(result)
PY
```

Host `python3` can fail with missing backend dependencies such as `sqlalchemy`.

Use `switch_active=True` only when intentionally isolating one pack. For normal topic1 + topic2 validation, keep or restore `active_pack = "__all_business__"` after import.

## Topic Runtime Product Sync Rule

Use the topic runtime product under `ai_transformation/runtime/<pack_id>` as the platform import source.

Do not use `.codex/skills/<skill_name>` as a replacement for the topic runtime pack. Those directories are Codex-side skill instructions. A platform topic product can include extra runtime entry scripts, UI components, assets, fixtures, protocol files, and tests that are not present in `.codex/skills`.

The sync script excludes generated runtime manifests automatically:

- `skills/*/skill.yaml`
- `skills/*/skill.yaml.signature`

These files are generated and signed by the platform importer. Keeping local copies in a source pack can make standard-pack import fail or leave the platform running an older generated state.

### Sync Topic1 While Preserving Topic2

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/sync_pack_to_remote.py \
  --pack-dir /opt/mat/mat-lib.ai/requirement/ai_transformation/runtime/topic1_energetic_pack_v2 \
  --remote-host 10.186.61.36 \
  --remote-user root \
  --remote-project /root/mat-lib-demo \
  --preserve-pack topic2_battery_pack_v2
```

Expected import output includes:

- `OK pack= topic1_energetic_pack_v2`
- 3 topic1 skills installed:
  - `energetic-candidate-building`
  - `energetic-structure-search-evaluation`
  - `energetic-next-window-recommendation`
- topic1 assets inserted or updated
- topic2 directories still present

### Sync Topic2 While Preserving Topic1

```bash
python3 /opt/mat/mat-lib.ai/requirement/.codex/skills/matlib-remote-pack-ops/scripts/sync_pack_to_remote.py \
  --pack-dir /opt/mat/mat-lib.ai/requirement/ai_transformation/runtime/topic2_battery_pack_v2 \
  --remote-host 10.186.61.36 \
  --remote-user root \
  --remote-project /root/mat-lib-demo \
  --preserve-pack topic1_energetic_pack_v2
```

Use `--switch-active` only when intentionally switching to one pack. For joint topic1/topic2 testing, keep or restore `active_pack = "__all_business__"`.

## Remote Pack Layout

The sync script keeps these paths aligned:

- Source refresh copy: `/root/mat-lib-demo/data/pack_refresh/<pack_id>`
- Backend pack copy: `/root/mat-lib-demo/backend/packs/<pack_id>`
- UI components: `/root/mat-lib-demo/data/ui_components/<pack_id>`
- Installed pack registry: `/root/mat-lib-demo/data/installed_packs.json`
- Backend runtime registry: `/root/mat-lib-demo/backend/data/installed_packs.json`

After standard import, the sync script merges `data/installed_packs.json` into `backend/data/installed_packs.json`, preserving resident/native packs that only exist in backend data, then restarts `matlib-backend`. This prevents no-switch-active imports from leaving `/console/components` with only the previously active topic visible.

When replacing topic2, check topic1 remains:

```bash
test -d /root/mat-lib-demo/backend/packs/topic1_energetic_pack_v2
test -d /root/mat-lib-demo/data/ui_components/topic1_energetic_pack_v2
```

When replacing topic1, check topic2 remains:

```bash
test -d /root/mat-lib-demo/backend/packs/topic2_battery_pack_v2
test -d /root/mat-lib-demo/data/ui_components/topic2_battery_pack_v2
```

For topic1 after sync, the source refresh copy and installed runtime should match local runtime product hashes for key files:

- `PACK_MANIFEST.yaml`
- `skills/energetic-candidate-building/SKILL.md`
- `skills/energetic-candidate-building/scripts/invoke.py`
- `skills/energetic-structure-search-evaluation/SKILL.md`
- `skills/energetic-structure-search-evaluation/scripts/tools/run_structure_search.py`
- `skills/energetic-next-window-recommendation/SKILL.md`
- `skills/energetic-next-window-recommendation/scripts/invoke.py`
- topic1 UI resources such as `element-selector.css`, `property-filter-panel.js`, and `hasem-result-panel.js`

Do not compare generated installed `skill.yaml` byte-for-byte with local source files.

## Active Scope Recovery

For topic1 + topic2 joint testing, the platform should report `active_pack = "__all_business__"` and expose 7 skills:

- topic1:
  - `energetic-candidate-building`
  - `energetic-structure-search-evaluation`
  - `energetic-next-window-recommendation`
- topic2:
  - `battery_material_multi_metric_selection`
  - `battery_material_mechanism_explanation`
  - `battery_candidate_credible_screening`
  - `battery_next_window_recommendation`

Check from host:

```bash
python3 - <<'PY'
import json, urllib.request
for url in ["http://10.186.61.36:8800/admin/active-scope", "http://10.186.61.36:8800/components/"]:
    obj = json.loads(urllib.request.urlopen(url, timeout=10).read().decode())
    print(url)
    if isinstance(obj, list):
        print(len(obj), [item.get("name") for item in obj])
    else:
        print(json.dumps(obj, ensure_ascii=False, sort_keys=True))
PY
```

If active scope is wrong, restore it inside the backend container and restart the backend:

```bash
docker exec matlib-backend python - <<'PY'
from app.config.runtime_config import update_runtime_config, get_active_pack
update_runtime_config(active_pack="__all_business__")
print(get_active_pack())
PY
docker restart matlib-backend
```

Inside the backend container, routes are mounted without the frontend `/api` prefix. Use `/admin/active-scope` and `/components/`, not `/api/admin/active-scope`.

## Health and Logs

Health:

```bash
curl -fsS http://127.0.0.1:8800/health
```

Recent runs:

```bash
curl -fsS http://10.186.61.36:8800/runs
```

Skill-agent LLM calls for one run:

```bash
grep -F '<run_id>' /root/mat-lib-demo/data/logs/matlib.log | grep 'skill_agent LLM call'
```

Expected topic2 ReAct validation shows LLM calls for:

- `battery_material_multi_metric_selection`
- `battery_material_mechanism_explanation`
- `battery_candidate_credible_screening`
- `battery_next_window_recommendation`

## Topic1 E2E Scenario

Use this input:

```text
帮我围绕一个新的含能母体寻找低敏共晶 coformer。目标结构、元素边界、共形成体类型、配比和性质阈值都需要在流程中补充确认；允许使用当前已配置资产生成候选草案，最终关注密度、爆速、爆压和生成能。
```

Expected staged interactions:

1. Understanding page: click `继续`.
2. Route page: if a recommended route appears, choose `制定新的研究路线`; after the new route is generated, click `开始研究`.
3. `ketcher-editor`: enter SMILES `C1=NN=NN1[N+](=O)[O-]`, then click `确认结构`.
4. `element-selector`: select `C`, `H`, `N`, `O`, then click `搜索` or confirm.
5. `property-filter-panel`:
   - property metrics: `density`, `detonation_velocity`, `detonation_pressure`, `heat_of_formation` or `formation_energy`
   - coformer families: `HMX-like`, `TNT-like`, `多氮杂环` / `polynitrogen heterocycle`
   - ratios: `1:1`, `1:2`
   - `允许使用当前已配置资产生成候选草案` should be checked by default; check it manually if needed
   - click `过滤` / confirm
6. `review-selection-panel`: keep the default 2 selected candidates and confirm:
   - `draft-hmx-like-1-1`
   - `draft-tnt-like-1-1`
   - keep other `1:2` and polynitrogen branches held/deferred
7. `hasem-result-panel`: confirm MACE/HASEM parameters and continue.

Expected final output:

- `运行已完成`
- priority candidate: `CL-20 / HMX-like nitramine coformer 1:1`
- conditional candidate: `CL-20 / TNT-like nitroaromatic coformer 1:1`
- expert-confirmation boundaries include:
  - `targetScore` is ranking evidence only
  - sensitivity reduction still requires expert confirmation
  - when CIF is missing, do not claim a stable crystal structure

The platform health endpoint should report real LLM mode:

```json
{"mock_mode": false, "provider": "openai"}
```

## Topic2 E2E Scenario

Use this input:

```text
我想筛选适合高压全固态锂电池的固态电解质候选；请逐步确认，让我先选择数据库，再选择检索方式，打开元素周期表确认元素范围，最后确认性质过滤条件和 ECW/Conductivity 模型补算目标。最终输出候选排序、可信度矩阵、指标复核、专家确认边界和 suggested_asset_deposition 草案；本次不写正式资产。
```

Expected staged interactions:

1. `database-selector`: choose `hsse` / `卤化物固态电解质材料数据库`
2. `element-selector`: choose `element` search and include `Li`, no excluded elements
3. `property-filter-panel`: confirm high-voltage all-solid-state lithium battery boundary, `bandGap` filter, and ECW/Conductivity model-fill targets

Expected final output:

- `kind = topic2_battery_final`
- top candidate `hsse:gs-1` / `Li2ZrCl6`
- ECW `4.72 V` as a draft model-fill value
- Conductivity `0.016 S/m` as a draft model-fill value
- `suggested_asset_deposition.proposed_payload.no_asset_write_performed = true`
- `result_completeness.state = complete_draft_result`
- no fast-path text such as `未调用 LLM`

## Browser Notes

Use conservative Chromium flags when the local automation environment crashes default Chromium:

```python
browser = p.chromium.launch(
    headless=True,
    args=[
        "--no-sandbox",
        "--disable-gpu",
        "--disable-dev-shm-usage",
        "--single-process",
        "--no-zygote",
        "--disable-extensions",
        "--disable-webgl",
        "--disable-software-rasterizer",
    ],
)
```

Use Firefox for Playwright if Chromium still hangs:

```python
browser = p.firefox.launch(headless=True)
```

For final browser evidence, open:

```text
http://10.186.61.36:5180/history/<run_id>
```

Capture both the visual tab and JSON tab when validating final result rendering.
