"""Single Source of Truth (SSOT) Config Loader

Purpose:
    Loads and provides typed access to server_config.json declarative parameters,
    including network endpoints, bind host/port, Cloudflare Tunnel UUID, and WSL2 paths.

Architectural Tier & Dependencies:
    - Tier: Tier 1 (Foundation Config Loader)
    - Single Source of Truth: server_config.json
    - Primary External Dependencies: None (Standard Library: json, pathlib)

Security & Boundary Invariants:
    - SSOT Integrity: Fallbacks strictly match server_config.json declarations

CLI Execution / Verification Command:
    $ pytest -v tests/test_config_loader.py
"""

import json
from pathlib import Path
from typing import Any, Final

_DEFAULT_CONFIG_PATH: Final[Path] = Path(__file__).parent.parent / "server_config.json"

_FALLBACK_SSOT: Final[dict[str, Any]] = {
    "PUBLIC_MCP_ENDPOINT": "https://mcp.x9zk7mp4vn8w.dpdns.org/mcp",
    "LOCAL_MCP_ENDPOINT": "http://127.0.0.1:8000/mcp",
    "LOCAL_BIND_HOST": "127.0.0.1",
    "LOCAL_BIND_PORT": 8000,
    "CLOUDFLARE_HOSTNAME": "mcp.x9zk7mp4vn8w.dpdns.org",
    "CLOUDFLARE_TUNNEL_ID": "30664c83-c67c-4f6f-a8ad-3416fbd3802a",
    "CLOUDFLARE_TUNNEL_TOKEN_ENV": "CLOUDFLARE_TUNNEL_TOKEN",
    "WSL_REPO_DIR": "/home/samue/local-mcp-server",
    "WSL_PYTHON_BIN": "/home/samue/local-mcp-server/.venv/bin/python",
    "WSL_UVICORN_LOG": "/tmp/uvicorn_mcp.log",
    "UVICORN_ASGI_APP": "server:app",
    "VERIFY_SCRIPT": "/home/samue/local-mcp-server/verify_server.py",
    "WSL_BOOT_SCRIPT": "/home/samue/local-mcp-server/boot.bat",
    "WSL_START_SCRIPT": "/home/samue/local-mcp-server/start_server.bat",
    "WINDOWS_BOOT_SCRIPT": "C:\\Users\\samue\\Desktop\\start_salient_mcp.bat",
}


def load_server_config(config_path: Path = _DEFAULT_CONFIG_PATH) -> dict[str, Any]:
    """Loads and parses the server_config.json Single Source of Truth file.

    Implementation Blueprint:
        1. Check if config_path exists on disk.
        2. If present, read JSON contents and parse into dictionary.
        3. If absent or invalid, return default SSOT dictionary matching server_config.json.

    Args:
        config_path: Path to the server_config.json configuration file.

    Returns:
        dict[str, Any]: Dictionary containing configuration key-value pairs.

    Raises:
        ValueError: If JSON file exists but contains invalid syntax.

    Security & Side-Effect Invariants:
        - Read-only operations. Does not modify configuration on disk.
    """
    if config_path.exists():
        try:
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                return {**_FALLBACK_SSOT, **data}
        except json.JSONDecodeError as error:
            raise ValueError(f"Invalid JSON syntax in {config_path}: {error}") from error
    return _FALLBACK_SSOT.copy()
