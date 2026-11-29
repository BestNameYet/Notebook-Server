"""Interactive Launcher & WSL Secrets Bridge (`launcher_interactive.py`)

Purpose:
    Resolves credentials interactively with masked CLI output, enforces POSIX 0600 file permissions,
    bridges WSL2 environment variables across Windows Terminal (wt.exe) using WSLENV, scrubs secrets
    from launcher memory prior to spawning secondary windows, and invokes Cloudflare Tunnel daemons.

Architectural Tier & Dependencies:
    - Tier: Tier 4 (Interactive Resolution, WSL Bridge & Tunnel Launcher)
    - Single Source of Truth: server_config.json
    - Dependencies: src.config_loader, src.security_primitives, subprocess, shutil, os, getpass

Security & Boundary Invariants:
    - POSIX 0600 Permissions: Enforces owner read/write file access on .env persistence
    - Memory Isolation: Purges OAUTH_CLIENT_SECRET from env dictionary prior to spawning Window 2
    - WSLENV Translation: Appends /w flags to cross-boundary variables (OAUTH_CLIENT_SECRET/w)

CLI Execution / Verification Command:
    $ pytest -v tests/test_launcher.py
"""

import getpass
import os
from pathlib import Path
import shutil
import subprocess
from typing import Any, Final

from src.config_loader import load_server_config
from src.security_primitives import generate_secure_token, persist_secret_securely, validate_integer_token

# Load SSOT parameters
_CONFIG_DATA: Final[dict[str, Any]] = load_server_config()
TUNNEL_ID: Final[str] = str(_CONFIG_DATA.get("CLOUDFLARE_TUNNEL_ID", "30664c83-c67c-4f6f-a8ad-3416fbd3802a"))
BIND_HOST: Final[str] = str(_CONFIG_DATA.get("LOCAL_BIND_HOST", "127.0.0.1"))
BIND_PORT: Final[int] = int(_CONFIG_DATA.get("LOCAL_BIND_PORT", 8000))


def get_or_create_secret(
    secret_name: str,
    env_file_path: Path = Path(".env"),
    auto_generate_if_headless: bool = True,
) -> str:
    """Resolves credentials from memory, persistent storage, or interactive prompts.

    Implementation Blueprint:
        1. Check if secret_name exists in os.environ or env_file_path.
        2. If present, display masked string and offer 3-choice menu (keep/manual/generate).
        3. If absent, offer 2-choice menu (manual/generate).
        4. Validate integer constraints if applicable.
        5. Persist secret securely using POSIX 0600 permissions and return value.

    Args:
        secret_name: Environment variable identifier key.
        env_file_path: Path to target persistent environment file.
        auto_generate_if_headless: If non-interactive, auto-generates secret without hanging on stdin.

    Returns:
        str: Resolved credential string value.

    Raises:
        ValueError: If user selects invalid menu option or enters malformed input.

    Security & Side-Effect Invariants:
        - Enforces owner-only POSIX 0600 permissions on saved .env files.
    """
    existing_secret: str | None = os.getenv(secret_name)

    if not existing_secret and env_file_path.exists():
        with open(env_file_path, "r", encoding="utf-8") as file_handle:
            for line in file_handle:
                line_str = line.strip()
                if line_str.startswith(f"{secret_name}=") and not line_str.startswith("#"):
                    existing_secret = line_str.split("=", 1)[1].strip("'\"")
                    break

    resolved_secret: str = ""

    # Check for interactive TTY
    if not os.isatty(0) and auto_generate_if_headless:
        if existing_secret:
            resolved_secret = existing_secret
        else:
            resolved_secret = generate_secure_token(is_integer=True)
        persist_secret_securely(secret_name, resolved_secret, env_file_path)
        return resolved_secret

    if existing_secret:
        masked_secret = f"{existing_secret[:4]}...{existing_secret[-4:]}" if len(existing_secret) > 8 else "***"
        print(f"\n[?] Found existing secret for {secret_name}: {masked_secret}")
        print("  1. Keep existing secret")
        print("  2. Enter new secret manually")
        print("  3. Auto-generate new cryptographically secure token")
        selection = input("Select option [1/2/3] (default 1): ").strip() or "1"

        if selection == "1":
            resolved_secret = existing_secret
        elif selection == "2":
            resolved_secret = getpass.getpass(f"Enter {secret_name}: ").strip()
        elif selection == "3":
            resolved_secret = generate_secure_token(is_integer=True)
            print(f"[+] Auto-generated integer token: {resolved_secret}")
        else:
            raise ValueError(f"Invalid selection option: '{selection}'")
    else:
        print(f"\n[!] No existing secret found for {secret_name}.")
        print("  1. Enter secret manually")
        print("  2. Auto-generate new cryptographically secure token")
        selection = input("Select option [1/2] (default 2): ").strip() or "2"

        if selection == "1":
            resolved_secret = getpass.getpass(f"Enter {secret_name}: ").strip()
        elif selection == "2":
            resolved_secret = generate_secure_token(is_integer=True)
            print(f"[+] Auto-generated integer token: {resolved_secret}")
        else:
            raise ValueError(f"Invalid selection option: '{selection}'")

    validate_integer_token(resolved_secret)
    persist_secret_securely(secret_name, resolved_secret, env_file_path)
    return resolved_secret


def launch_dual_windows(tunnel_mode: str = "named", dry_run: bool = False) -> dict[str, Any]:
    """Spawns dual Windows Terminal windows bridging FastMCP server and Cloudflare Tunnel.

    Implementation Blueprint:
        1. Resolve secret_key using get_or_create_secret().
        2. Populate child process environment block and set WSLENV flags (/w).
        3. Spawn Window 1 (FastMCP Uvicorn server in WSL).
        4. Execute zero-leak memory scrubbing on launcher process environment.
        5. Spawn Window 2 (Cloudflare Tunnel in Windows).

    Args:
        tunnel_mode: Mode string ('quick' for trycloudflare preview, 'named' for production tunnel).
        dry_run: If True, returns generated commands and scrubbed env blocks without executing subprocesses.

    Returns:
        dict[str, Any]: Verification summary detailing commands, env blocks, and memory scrubbing state.

    Security & Side-Effect Invariants:
        - Memory scrubbing: Purges OAUTH_CLIENT_SECRET before Window 2 launch.
    """
    client_secret: str = get_or_create_secret("OAUTH_CLIENT_SECRET")
    client_id: str = os.getenv("OAUTH_CLIENT_ID", "mcp_agent_client")

    child_env: dict[str, str] = os.environ.copy()
    child_env["OAUTH_CLIENT_ID"] = client_id
    child_env["OAUTH_CLIENT_SECRET"] = client_secret
    child_env["MCP_AUTH_MODE"] = "oauth"
    child_env["WSLENV"] = "OAUTH_CLIENT_ID/w:OAUTH_CLIENT_SECRET/w:MCP_AUTH_MODE/w"

    wt_executable: str = shutil.which("wt.exe") or "wt.exe"

    server_cmd: str = (
        f'{wt_executable} new-window --title "FastMCP Server Window" '
        'wsl.exe -e bash -c '
        f'"uvicorn server:app --host {BIND_HOST} --port {BIND_PORT}"'
    )

    if not dry_run:
        print("\n[>] Spawning Window 1 (FastMCP Server)...")
        subprocess.Popen(server_cmd, shell=True, env=child_env)

    # Scrub secrets from environment before launching secondary window
    scrubbed_keys: list[str] = []
    for secret_key in ("OAUTH_CLIENT_SECRET", "WSLENV"):
        if secret_key in child_env:
            child_env.pop(secret_key)
            scrubbed_keys.append(secret_key)

    if tunnel_mode == "quick":
        tunnel_subcmd = f"cloudflared.exe tunnel --url http://{BIND_HOST}:{BIND_PORT}"
    else:
        tunnel_subcmd = f"cloudflared.exe tunnel run {TUNNEL_ID}"

    tunnel_cmd: str = (
        f'{wt_executable} new-window --title "Isolated Cloudflare Tunnel Window" '
        f'cmd.exe /c "{tunnel_subcmd}"'
    )

    if not dry_run:
        print(f"[>] Spawning Window 2 (Cloudflare Tunnel: {tunnel_mode} / {TUNNEL_ID})...")
        subprocess.Popen(tunnel_cmd, shell=True, env=child_env)

    return {
        "server_cmd": server_cmd,
        "tunnel_cmd": tunnel_cmd,
        "scrubbed_keys": scrubbed_keys,
        "tunnel_env_contains_secret": "OAUTH_CLIENT_SECRET" in child_env,
    }


if __name__ == "__main__":
    mode: str = os.getenv("TUNNEL_MODE", "named").lower()
    launch_dual_windows(tunnel_mode=mode)
