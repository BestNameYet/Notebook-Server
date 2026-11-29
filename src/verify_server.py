"""Automated Diagnostic & Verification Suite (`verify_server.py`)"""

import json
from pathlib import Path
import sys
from typing import Any, Final
import urllib.error
import urllib.request

from src.config_loader import load_server_config

_CONFIG_DATA: Final[dict[str, Any]] = load_server_config()
LOCAL_ENDPOINT: Final[str] = str(_CONFIG_DATA.get("LOCAL_MCP_ENDPOINT", "http://127.0.0.1:8000/mcp"))
PUBLIC_ENDPOINT: Final[str] = str(_CONFIG_DATA.get("PUBLIC_MCP_ENDPOINT", "https://mcp.x9zk7mp4vn8w.dpdns.org/mcp"))


def verify_endpoint(endpoint_url: str, timeout_sec: float = 5.0) -> bool:
    """Sends HTTP probe to verify endpoint liveness."""
    print(f"[>] Testing endpoint: {endpoint_url}...")
    try:
        req = urllib.request.Request(endpoint_url, headers={"User-Agent": "FastMCP-Verifier/1.0"})
        with urllib.request.urlopen(req, timeout=timeout_sec) as response:
            status = response.getcode()
            print(f"    [✓] Response Status: {status} OK")
            return True
    except urllib.error.HTTPError as http_err:
        if http_err.code in (200, 401, 405):
            print(f"    [✓] Live Listener Detected (HTTP {http_err.code})")
            return True
        print(f"    [!] HTTP Error: {http_err.code} - {http_err.reason}")
        return False
    except Exception as err:
        print(f"    [x] Connection Failed: {err}")
        return False


def run_diagnostics() -> dict[str, bool]:
    """Runs complete health verification across local and public endpoints."""
    print("=====================================================================")
    print("      FastMCP Server & Cloudflare Tunnel Verification Diagnostic     ")
    print("=====================================================================")

    local_ok = verify_endpoint(LOCAL_ENDPOINT)
    public_ok = verify_endpoint(PUBLIC_ENDPOINT)

    summary = {
        "local_mcp_endpoint": local_ok,
        "public_mcp_endpoint": public_ok,
    }

    print("\n[Diagnostic Summary]")
    print(f"  Local Loopback ({LOCAL_ENDPOINT}): {'PASS' if local_ok else 'FAIL'}")
    print(f"  Public Tunnel ({PUBLIC_ENDPOINT}): {'PASS' if public_ok else 'FAIL'}")

    return summary


if __name__ == "__main__":
    results = run_diagnostics()
    if not results["local_mcp_endpoint"]:
        sys.exit(1)
    sys.exit(0)
