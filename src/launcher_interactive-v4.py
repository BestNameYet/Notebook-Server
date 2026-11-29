"""Interactive Launcher & WSL Secrets Bridge (`launcher_interactive.py`)

Purpose:
    Enforces exact order of operation:
      1. Mode selection (oauth vs noauth)
      2. Choice of mode is fed to AuthFactory (MCP_AUTH_MODE)
      3. Mode-specific secret/key menu options:
         - oauth mode -> OAUTH_CLIENT_SECRET options menu (keep existing / manual / CSPRNG integer token)
         - noauth mode -> NOAUTH key options menu (manual input key vs programmatically generated key)
      4. Bridges WSL2 environment variables across Windows Terminal (wt.exe) using WSLENV
      5. Scrubs secrets from launcher memory prior to spawning secondary windows
      6. Invokes Cloudflare Tunnel daemons

Architectural Tier & Dependencies:
    - Tier: Tier 4 (Interactive Resolution, WSL Bridge & Tunnel Launcher)
    - Single Source of Truth: server_config.json
    - Dependencies: src.config_loader, src.security_primitives, subprocess, shutil, os, getpass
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
WSL_REPO_DIR: Final[str] = str(_CONFIG_DATA.get("WSL_REPO_DIR", "/mnt/c/Users/samue/Documents/GitHub/Notebook-Server"))
UVICORN_ASGI_APP: Final[str] = str(_CONFIG_DATA.get("UVICORN_ASGI_APP", "src.server:app"))


def select_auth_mode(default_mode: str = "oauth") -> str:
    """Step 1: Interactively prompts user for authentication mode selection (oauth vs noauth).

    Order of Operations:
        Mode selection (oauth or noauth) -> Choice fed to AuthFactory (MCP_AUTH_MODE).

    Args:
        default_mode: Fallback strategy mode ('oauth' or 'noauth').

    Returns:
        str: Selected authentication mode ('oauth' or 'noauth').
    """
    if not os.isatty(0):
        mode = os.getenv("MCP_AUTH_MODE", default_mode).lower()
        return "oauth" if mode == "oauth" else "noauth"

    print("\n=====================================================================")
    print("   STEP 1: AUTHENTICATION MODE SELECTION                             ")
    print("=====================================================================")
    print("[?] Select FastMCP Authentication Strategy Mode:")
    print("  1. OAuth Mode (Requires OAuth Client Secret integer token)")
    print("  2. NoAuth Mode (Local Unauthenticated / Key-based Resolution)")
    selection = input("Select mode option [1/2] (default 1): ").strip() or "1"

    if selection == "1":
        return "oauth"
    elif selection == "2":
        return "noauth"
    else:
        raise ValueError(f"Invalid auth mode selection: '{selection}'")


def resolve_oauth_secret(env_file_path: Path = Path(".env")) -> str:
    """OAuth Mode Options Menu: Resolves OAUTH_CLIENT_SECRET integer token."""
    secret_name = "OAUTH_CLIENT_SECRET"
    existing_secret: str | None = os.getenv(secret_name)

    if not existing_secret and env_file_path.exists():
        with open(env_file_path, "r", encoding="utf-8") as file_handle:
            for line in file_handle:
                line_str = line.strip()
                if line_str.startswith(f"{secret_name}=") and not line_str.startswith("#"):
                    existing_secret = line_str.split("=", 1)[1].strip("'\"")
                    break

    resolved_secret: str = ""

    if not os.isatty(0):
        resolved_secret = existing_secret if existing_secret else generate_secure_token(is_integer=True)
        persist_secret_securely(secret_name, resolved_secret, env_file_path)
        return resolved_secret

    print("\n=====================================================================")
    print("   STEP 2: OAUTH CLIENT SECRET OPTIONS MENU                          ")
    print("=====================================================================")

    if existing_secret:
        masked_secret = f"{existing_secret[:4]}...{existing_secret[-4:]}" if len(existing_secret) > 8 else "***"
        print(f"[?] Found existing OAuth secret: {masked_secret}")
        print("  1. Keep existing OAuth secret")
        print("  2. Enter new OAuth secret manually")
        print("  3. Auto-generate new cryptographically secure integer token")
        selection = input("Select option [1/2/3] (default 1): ").strip() or "1"

        if selection == "1":
            resolved_secret = existing_secret
        elif selection == "2":
            resolved_secret = getpass.getpass("Enter OAUTH_CLIENT_SECRET (Integer): ").strip()
        elif selection == "3":
            resolved_secret = generate_secure_token(is_integer=True)
            print(f"[+] Auto-generated OAuth integer token: {resolved_secret}")
        else:
            raise ValueError(f"Invalid OAuth secret option: '{selection}'")
    else:
        print("[!] No existing OAuth secret found.")
        print("  1. Enter OAuth secret manually")
        print("  2. Auto-generate new cryptographically secure integer token")
        selection = input("Select option [1/2] (default 2): ").strip() or "2"

        if selection == "1":
            resolved_secret = getpass.getpass("Enter OAUTH_CLIENT_SECRET (Integer): ").strip()
        elif selection == "2":
            resolved_secret = generate_secure_token(is_integer=True)
            print(f"[+] Auto-generated OAuth integer token: {resolved_secret}")
        else:
            raise ValueError(f"Invalid OAuth secret option: '{selection}'")

    validate_integer_token(resolved_secret)
    persist_secret_securely(secret_name, resolved_secret, env_file_path)
    return resolved_secret


def resolve_noauth_key(env_file_path: Path = Path(".env")) -> str:
    """NoAuth Mode Options Menu: Resolves key via manual user input or CSPRNG generation."""
    secret_name = "NOAUTH_KEY"
    existing_key: str | None = os.getenv(secret_name)

    if not existing_key and env_file_path.exists():
        with open(env_file_path, "r", encoding="utf-8") as file_handle:
            for line in file_handle:
                line_str = line.strip()
                if line_str.startswith(f"{secret_name}=") and not line_str.startswith("#"):
                    existing_key = line_str.split("=", 1)[1].strip("'\"")
                    break

    resolved_key: str = ""

    if not os.isatty(0):
        resolved_key = existing_key if existing_key else generate_secure_token(is_integer=False)
        persist_secret_securely(secret_name, resolved_key, env_file_path)
        return resolved_key

    print("\n=====================================================================")
    print("   STEP 2: NOAUTH KEY OPTIONS MENU                                   ")
    print("=====================================================================")

    if existing_key:
        masked_key = f"{existing_key[:4]}...{existing_key[-4:]}" if len(existing_key) > 8 else "***"
        print(f"[?] Found existing NoAuth key: {masked_key}")
        print("  1. Keep existing NoAuth key")
        print("  2. Input key manually")
        print("  3. Programmatically generate new key")
        selection = input("Select option [1/2/3] (default 1): ").strip() or "1"

        if selection == "1":
            resolved_key = existing_key
        elif selection == "2":
            resolved_key = getpass.getpass("Enter NoAuth Key manually: ").strip()
        elif selection == "3":
            resolved_key = generate_secure_token(is_integer=False)
            print(f"[+] Programmatically generated NoAuth key: {resolved_key}")
        else:
            raise ValueError(f"Invalid NoAuth key option: '{selection}'")
    else:
        print("[!] NoAuth Mode Key Selection Menu:")
        print("  1. Input key manually")
        print("  2. Programmatically generate new key")
        selection = input("Select option [1/2] (default 2): ").strip() or "2"

        if selection == "1":
            resolved_key = getpass.getpass("Enter NoAuth Key manually: ").strip()
        elif selection == "2":
            resolved_key = generate_secure_token(is_integer=False)
            print(f"[+] Programmatically generated NoAuth key: {resolved_key}")
        else:
            raise ValueError(f"Invalid NoAuth key option: '{selection}'")

    persist_secret_securely(secret_name, resolved_key, env_file_path)
    return resolved_key


def launch_dual_windows(
    tunnel_mode: str = "named",
    auth_mode: str | None = None,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Spawns dual Windows Terminal windows based on mode selection and secret/key menu resolution."""
    # Step 1: Mode Selection (oauth or noauth)
    selected_auth_mode: str = auth_mode or select_auth_mode()

    # Step 2: Feed choice of mode to AuthFactory & execute mode-specific secret menu
    child_env: dict[str, str] = os.environ.copy()
    child_env["MCP_AUTH_MODE"] = selected_auth_mode
    child_env["OAUTH_CLIENT_ID"] = os.getenv("OAUTH_CLIENT_ID", "mcp_agent_client")

    scrub_key_name: str = ""
    if selected_auth_mode == "oauth":
        client_secret = resolve_oauth_secret()
        child_env["OAUTH_CLIENT_SECRET"] = client_secret
        child_env["WSLENV"] = "OAUTH_CLIENT_ID/w:OAUTH_CLIENT_SECRET/w:MCP_AUTH_MODE/w"
        scrub_key_name = "OAUTH_CLIENT_SECRET"
    else:
        noauth_key = resolve_noauth_key()
        child_env["NOAUTH_KEY"] = noauth_key
        child_env["WSLENV"] = "NOAUTH_KEY/w:MCP_AUTH_MODE/w"
        scrub_key_name = "NOAUTH_KEY"

    wt_executable: str = shutil.which("wt.exe") or "wt.exe"

    server_cmd: str = (
        f'{wt_executable} new-window --title "FastMCP Server Window" '
        'wsl.exe -e bash -c '
        f'"cd {WSL_REPO_DIR} && uvicorn {UVICORN_ASGI_APP} --host {BIND_HOST} --port {BIND_PORT}"'
    )

    if not dry_run:
        print("\n[>] Spawning Window 1 (FastMCP Server)...")
        subprocess.Popen(server_cmd, shell=True, env=child_env)

    # Step 3: Zero-leak memory scrubbing
    scrubbed_keys: list[str] = []
    for key_to_scrub in ("WSLENV", scrub_key_name):
        if key_to_scrub and key_to_scrub in child_env:
            child_env.pop(key_to_scrub)
            scrubbed_keys.append(key_to_scrub)
        if key_to_scrub and key_to_scrub in os.environ:
            os.environ.pop(key_to_scrub)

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
        "auth_mode": selected_auth_mode,
        "tunnel_mode": tunnel_mode,
        "server_cmd": server_cmd,
        "tunnel_cmd": tunnel_cmd,
        "scrubbed_keys": scrubbed_keys,
        "tunnel_env_contains_secret": any(k in child_env for k in ("OAUTH_CLIENT_SECRET", "NOAUTH_KEY")),
    }


if __name__ == "__main__":
    launch_dual_windows()
