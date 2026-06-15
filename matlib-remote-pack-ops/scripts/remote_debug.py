#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import urllib.request


def require_pexpect():
    try:
        import pexpect  # type: ignore
    except ModuleNotFoundError as exc:
        raise SystemExit("pexpect is required for SSH log inspection") from exc
    return pexpect


def fetch_json(url: str):
    return json.loads(urllib.request.urlopen(url, timeout=20).read().decode())


def env_password(name: str) -> str:
    value = os.environ.get(name)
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


def ssh_privileged(
    remote_user: str,
    remote_host: str,
    *,
    ssh_password: str | None,
    sudo_password: str | None,
    identity_file: str | None,
    script: str,
    timeout: int = 120,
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
                raise TimeoutError("remote debug command timed out")
    finally:
        child.close()
    if child.exitstatus not in (0, None):
        raise SystemExit(child.exitstatus or 1)


def main() -> int:
    parser = argparse.ArgumentParser(description="Inspect a remote MatLib demo deployment.")
    parser.add_argument("--api-base", default="http://10.186.61.36:8800")
    parser.add_argument("--remote-host", default="10.186.61.36")
    parser.add_argument("--remote-user", default="root")
    parser.add_argument("--remote-project", default="/root/mat-lib-demo")
    parser.add_argument("--auth-mode", choices=["auto", "key", "password"], default="auto")
    parser.add_argument("--identity-file")
    parser.add_argument("--password-env", default="MATLIB_REMOTE_PASSWORD")
    parser.add_argument("--sudo-password-env", default="MATLIB_REMOTE_SUDO_PASSWORD")
    parser.add_argument("--run-id")
    parser.add_argument("--skip-ssh", action="store_true")
    args = parser.parse_args()

    health = fetch_json(f"{args.api_base}/health")
    print("health", json.dumps(health, ensure_ascii=False), flush=True)
    runs = fetch_json(f"{args.api_base}/runs")
    print("recent_runs", flush=True)
    for run in runs[:8]:
        print(run.get("id"), run.get("category"), run.get("status"), str(run.get("goal_intent") or "")[:100], flush=True)

    if args.run_id:
        detail = fetch_json(f"{args.api_base}/runs/{args.run_id}")
        print(
            "run_detail",
            args.run_id,
            detail.get("run", {}).get("status"),
            "events",
            len(detail.get("events", [])),
            flush=True,
        )
        awaits = [
            event.get("payload", {}).get("interaction", {}).get("component_hint")
            for event in detail.get("events", [])
            if event.get("kind") == "awaiting_user_input"
        ]
        print("awaiting_components", awaits, flush=True)

    if args.skip_ssh:
        return 0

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
        print(
            f"skip ssh: no SSH key accepted for {args.remote_user}@{args.remote_host} and {args.password_env} is not set",
            file=sys.stderr,
        )
        return 0

    sudo_password = os.environ.get(args.sudo_password_env)
    if args.remote_user != "root" and not sudo_password and env_ssh_password:
        sudo_password = env_ssh_password

    log_part = ""
    if args.run_id:
        log_part = (
            f"echo '--- skill_agent LLM calls ---'; "
            f"grep -F {shlex.quote(args.run_id)} {shlex.quote(args.remote_project)}/data/logs/matlib.log "
            "| grep 'skill_agent LLM call' | tail -80 || true;"
        )
    script = f"""
set -e
cd {shlex.quote(args.remote_project)}
echo '--- docker ---'
docker ps --format 'table {{{{.ID}}}}\\t{{{{.Image}}}}\\t{{{{.Names}}}}\\t{{{{.Ports}}}}' || true
echo '--- pack dirs ---'
test -d backend/packs/topic1_energetic_pack_v2 && echo topic1_pack_ok true || echo topic1_pack_ok false
test -d backend/packs/topic2_battery_pack_v2 && echo topic2_pack_ok true || echo topic2_pack_ok false
test -d data/ui_components/topic1_energetic_pack_v2 && echo topic1_ui_ok true || echo topic1_ui_ok false
test -d data/ui_components/topic2_battery_pack_v2 && echo topic2_ui_ok true || echo topic2_ui_ok false
echo '--- installed packs ---'
python3 - <<'PY'
import json, pathlib
for path in [pathlib.Path('data/installed_packs.json'), pathlib.Path('backend/data/installed_packs.json')]:
    if path.exists():
        data=json.loads(path.read_text())
        print(path, sorted(data.keys()))
PY
{log_part}
"""
    ssh_privileged(
        args.remote_user,
        args.remote_host,
        ssh_password=ssh_password,
        sudo_password=sudo_password,
        identity_file=args.identity_file,
        script=script,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
