#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import shlex
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path


EXCLUDES = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    "node_modules",
}

GENERATED_SKILL_MANIFESTS = {
    "skill.yaml",
    "skill.yaml.signature",
}


def require_pexpect():
    try:
        import pexpect  # type: ignore
    except ModuleNotFoundError as exc:
        raise SystemExit("pexpect is required for password-based ssh/scp") from exc
    return pexpect


def env_password(name: str, fallback: str | None = None) -> str:
    value = os.environ.get(name) or fallback
    if not value:
        raise SystemExit(f"missing required password env var: {name}")
    return value


def quote_cmd(args: list[str]) -> str:
    return " ".join(shlex.quote(arg) for arg in args)


def ssh_options(*, identity_file: str | None = None, batch_mode: bool = False) -> list[str]:
    options = ["-o", "StrictHostKeyChecking=accept-new"]
    if batch_mode:
        options.extend(["-o", "BatchMode=yes"])
    if identity_file:
        options.extend(["-i", identity_file])
    return options


def ssh_key_available(remote_user: str, remote_host: str, identity_file: str | None) -> bool:
    cmd = [
        "ssh",
        *ssh_options(identity_file=identity_file, batch_mode=True),
        "-o",
        "ConnectTimeout=8",
        f"{remote_user}@{remote_host}",
        "true",
    ]
    try:
        result = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False, timeout=12)
    except (OSError, subprocess.TimeoutExpired):
        return False
    return result.returncode == 0


def should_exclude(path: Path) -> bool:
    parts = path.parts
    if len(parts) >= 4 and parts[-1] in GENERATED_SKILL_MANIFESTS and parts[-3] == "skills":
        return True
    return any(part in EXCLUDES for part in path.parts)


def make_tarball(pack_dir: Path) -> Path:
    pack_dir = pack_dir.resolve()
    if not (pack_dir / "PACK_MANIFEST.yaml").is_file():
        raise SystemExit(f"PACK_MANIFEST.yaml not found in {pack_dir}")
    out = Path(tempfile.gettempdir()) / f"{pack_dir.name}_sync_{time.strftime('%Y%m%d%H%M%S')}.tar.gz"
    with tarfile.open(out, "w:gz") as tar:
        for path in pack_dir.rglob("*"):
            rel = path.relative_to(pack_dir.parent)
            if should_exclude(rel):
                continue
            tar.add(path, arcname=str(rel), recursive=False)
    return out


def run_password_command(cmd: str, password: str, *, timeout: int = 300) -> None:
    pexpect = require_pexpect()
    child = pexpect.spawn(cmd, encoding="utf-8", timeout=timeout)
    child.logfile_read = sys.stdout
    try:
        while True:
            index = child.expect([r"password:", r"yes/no", pexpect.EOF, pexpect.TIMEOUT])
            if index == 0:
                child.sendline(password)
            elif index == 1:
                child.sendline("yes")
            elif index == 2:
                break
            else:
                raise TimeoutError(f"command timed out: {cmd}")
    finally:
        child.close()
    if child.exitstatus not in (0, None):
        raise SystemExit(child.exitstatus or 1)


def scp_upload(
    local: Path,
    remote_user: str,
    remote_host: str,
    remote_path: str,
    *,
    password: str | None,
    identity_file: str | None,
) -> None:
    if password:
        cmd = [
            "scp",
            *ssh_options(identity_file=identity_file),
            str(local),
            f"{remote_user}@{remote_host}:{remote_path}",
        ]
        run_password_command(quote_cmd(cmd), password, timeout=300)
        return

    cmd = [
        "scp",
        *ssh_options(identity_file=identity_file, batch_mode=True),
        str(local),
        f"{remote_user}@{remote_host}:{remote_path}",
    ]
    subprocess.run(cmd, check=True, timeout=300)


def ssh_privileged_script(
    *,
    remote_user: str,
    remote_host: str,
    ssh_password: str | None,
    sudo_password: str | None,
    identity_file: str | None,
    script: str,
    timeout: int = 900,
) -> None:
    if remote_user == "root":
        remote = "bash -lc " + shlex.quote(script)
    elif sudo_password:
        remote = "sudo -S bash -lc " + shlex.quote(script)
    else:
        remote = "sudo -n bash -lc " + shlex.quote(script)

    ssh_args = [
        "ssh",
        "-tt",
        *ssh_options(identity_file=identity_file, batch_mode=ssh_password is None),
        f"{remote_user}@{remote_host}",
        remote,
    ]

    if ssh_password is None and sudo_password is None:
        subprocess.run(ssh_args, check=True, timeout=timeout)
        return

    pexpect = require_pexpect()
    cmd = quote_cmd(ssh_args)
    child = pexpect.spawn(cmd, encoding="utf-8", timeout=timeout)
    child.logfile_read = sys.stdout
    try:
        while True:
            index = child.expect([r"\[sudo\] password for .*:", r"password:", pexpect.EOF, pexpect.TIMEOUT])
            if index == 0:
                if sudo_password is None:
                    raise RuntimeError("sudo password prompt received but no sudo password is available")
                child.sendline(sudo_password)
            elif index == 1:
                if ssh_password is None:
                    raise RuntimeError("ssh password prompt received but key authentication was requested")
                child.sendline(ssh_password)
            elif index == 2:
                break
            else:
                raise TimeoutError("ssh privileged script timed out")
    finally:
        child.close()
    if child.exitstatus not in (0, None):
        raise SystemExit(child.exitstatus or 1)


def remote_import_script(
    *,
    project: str,
    pack_id: str,
    remote_tar: str,
    switch_active: bool,
    preserve_pack: str | None,
) -> str:
    switch = "True" if switch_active else "False"
    preserve_checks = ""
    if preserve_pack:
        preserve_checks = f"""
test -d {shlex.quote(project)}/backend/packs/{shlex.quote(preserve_pack)}
test -d {shlex.quote(project)}/data/ui_components/{shlex.quote(preserve_pack)}
echo preserve_pack_ok {shlex.quote(preserve_pack)}
"""
    return f"""
set -euo pipefail
PROJECT={shlex.quote(project)}
PACK_ID={shlex.quote(pack_id)}
REMOTE_TAR={shlex.quote(remote_tar)}
cd "$PROJECT"

if ! docker ps --format '{{{{.Names}}}}' | grep -qx matlib-backend; then
  echo "matlib-backend container is not running" >&2
  exit 2
fi

stamp=$(date +%Y%m%d%H%M%S)
backup_dir="$PROJECT/data/backups/pack_sync_${{PACK_ID}}_$stamp"
mkdir -p "$backup_dir"
if [ -d "$PROJECT/data/pack_refresh/$PACK_ID" ]; then
  cp -a "$PROJECT/data/pack_refresh/$PACK_ID" "$backup_dir/pack_refresh_$PACK_ID"
fi
if [ -d "$PROJECT/backend/packs/$PACK_ID" ]; then
  cp -a "$PROJECT/backend/packs/$PACK_ID" "$backup_dir/backend_pack_$PACK_ID"
fi
echo backup_dir="$backup_dir"

restore_previous() {{
  echo "import failed; attempting restore from $backup_dir" >&2
  if [ -d "$backup_dir/pack_refresh_$PACK_ID" ]; then
    rm -rf "$PROJECT/data/pack_refresh/$PACK_ID"
    cp -a "$backup_dir/pack_refresh_$PACK_ID" "$PROJECT/data/pack_refresh/$PACK_ID"
  fi
  if [ -d "$backup_dir/backend_pack_$PACK_ID" ]; then
    rm -rf "$PROJECT/backend/packs/$PACK_ID"
    cp -a "$backup_dir/backend_pack_$PACK_ID" "$PROJECT/backend/packs/$PACK_ID"
  fi
  if [ -f "$PROJECT/data/pack_refresh/$PACK_ID/PACK_MANIFEST.yaml" ]; then
    docker exec -i matlib-backend python - <<PY || true
from pathlib import Path
from app.db import init_db
from app.skills.loader import ensure_bootstrapped
from app.packs.importer import import_pack
init_db()
ensure_bootstrapped()
try:
    print(import_pack(Path('/data/pack_refresh/{pack_id}/PACK_MANIFEST.yaml'), switch_active={switch}))
except Exception as exc:
    print('restore import failed', type(exc).__name__, exc)
PY
  fi
}}
trap restore_previous ERR

docker exec -i matlib-backend python - <<PY
from app.db import init_db
from app.skills.loader import ensure_bootstrapped
from app.packs.ejector import eject_pack
init_db()
ensure_bootstrapped()
try:
    result = eject_pack({pack_id!r}, remove_category=True)
    print('OK ejected', result.get('pack_id'), 'skills_removed', result.get('skills_removed'))
except Exception as exc:
    print('eject skipped', type(exc).__name__, str(exc))
PY

rm -rf "$PROJECT/data/pack_refresh/$PACK_ID"
mkdir -p "$PROJECT/data/pack_refresh"
tar -xzf "$REMOTE_TAR" -C "$PROJECT/data/pack_refresh"
rm -rf "$PROJECT/backend/packs/$PACK_ID"
mkdir -p "$PROJECT/backend/packs"
cp -a "$PROJECT/data/pack_refresh/$PACK_ID" "$PROJECT/backend/packs/$PACK_ID"

docker exec -i matlib-backend python - <<PY
from pathlib import Path
from app.db import init_db
from app.skills.loader import ensure_bootstrapped
from app.packs.importer import import_pack
init_db()
ensure_bootstrapped()
result = import_pack(Path('/data/pack_refresh/{pack_id}/PACK_MANIFEST.yaml'), switch_active={switch})
print('OK pack=', result.get('pack_id'))
print('skills=', result.get('skills'))
print('assets=', result.get('assets'))
print('active_pack=', result.get('active_pack'))
PY

python3 - <<'PY'
import json
from pathlib import Path

project = Path({project!r})
source = project / "data" / "installed_packs.json"
target = project / "backend" / "data" / "installed_packs.json"
target.parent.mkdir(parents=True, exist_ok=True)

source_data = json.loads(source.read_text(encoding="utf-8")) if source.exists() else {{}}
target_data = json.loads(target.read_text(encoding="utf-8")) if target.exists() else {{}}

# Preserve resident/native packs that may only exist in backend/data, while
# ensuring standard imported packs from data/installed_packs are visible to the
# running backend after no-switch-active imports.
merged = dict(target_data)
merged.update(source_data)
target.write_text(json.dumps(merged, ensure_ascii=False, indent=2, sort_keys=True), encoding="utf-8")
print("installed_packs_synced", sorted(merged))
PY

docker restart matlib-backend >/dev/null

for i in $(seq 1 30); do
  if curl -fsS http://127.0.0.1:8800/health; then
    echo
    echo backend_health_ready attempt="$i"
    break
  fi
  if [ "$i" -eq 30 ]; then
    echo "backend health check failed after restart" >&2
    exit 3
  fi
  sleep 2
done

trap - ERR
test -d "$PROJECT/backend/packs/$PACK_ID"
test -d "$PROJECT/data/pack_refresh/$PACK_ID"
{preserve_checks}
echo import_complete pack="$PACK_ID"
"""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Package, upload, and import a MatLib topic pack on a remote demo server.")
    parser.add_argument("--pack-dir", required=True, type=Path)
    parser.add_argument("--remote-host", default="10.186.61.36")
    parser.add_argument("--remote-user", default="root")
    parser.add_argument("--remote-project", default="/root/mat-lib-demo")
    parser.add_argument("--auth-mode", choices=["auto", "key", "password"], default="auto")
    parser.add_argument("--identity-file")
    parser.add_argument("--password-env", default="MATLIB_REMOTE_PASSWORD")
    parser.add_argument("--sudo-password-env", default="MATLIB_REMOTE_SUDO_PASSWORD")
    parser.add_argument("--preserve-pack", default="topic1_energetic_pack_v2")
    parser.add_argument("--switch-active", action="store_true")
    parser.add_argument("--no-switch-active", action="store_true")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    pack_dir = args.pack_dir.resolve()
    pack_id = pack_dir.name
    env_ssh_password = os.environ.get(args.password_env)
    if args.auth_mode == "password":
        ssh_password: str | None = env_password(args.password_env)
        print("ssh_auth=password", flush=True)
    elif args.auth_mode == "key":
        ssh_password = None
        print("ssh_auth=key", flush=True)
    elif ssh_key_available(args.remote_user, args.remote_host, args.identity_file):
        ssh_password = None
        print("ssh_auth=key", flush=True)
    elif env_ssh_password:
        ssh_password = env_ssh_password
        print("ssh_auth=password_fallback", flush=True)
    else:
        raise SystemExit(
            f"no SSH key accepted for {args.remote_user}@{args.remote_host} and {args.password_env} is not set"
        )

    sudo_password = os.environ.get(args.sudo_password_env)
    if args.remote_user != "root" and not sudo_password and env_ssh_password:
        sudo_password = env_ssh_password
    tarball = make_tarball(pack_dir)
    remote_tar = f"/tmp/{tarball.name}"
    print(f"tarball={tarball}", flush=True)
    scp_upload(
        tarball,
        args.remote_user,
        args.remote_host,
        remote_tar,
        password=ssh_password,
        identity_file=args.identity_file,
    )
    switch_active = bool(args.switch_active and not args.no_switch_active)
    script = remote_import_script(
        project=args.remote_project,
        pack_id=pack_id,
        remote_tar=remote_tar,
        switch_active=switch_active,
        preserve_pack=args.preserve_pack,
    )
    ssh_privileged_script(
        remote_user=args.remote_user,
        remote_host=args.remote_host,
        ssh_password=ssh_password,
        sudo_password=sudo_password,
        identity_file=args.identity_file,
        script=script,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
