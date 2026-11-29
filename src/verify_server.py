"""Automated Server Verification & Diagnostic Script (`verify_server.py`)

Purpose:
    Executes automated health checks and diagnostic connectivity probes against local loopback (127.0.0.1:8000)
    and public Cloudflare Tunnel ingress endpoints (https://mcp.x9zk7mp4vn8w.dpdns.org/mcp) defined in server_config.json.

Architectural Tier & Dependencies:
    - Tier: Tier 5 (Verification Diagnostics & Health Monitoring)
    - Single Source of Truth: server_config.json
    - Dependencies: src.config_loader, urllib.request, json, sys

Security & Boundary Invariants:
    - TLS Enforcement: Enforces valid HTTPS certificate validation on public endpoint checks
    - Diagnostic Safety: Read-only health probe operations with timeout protection

CLI Execution / Verification Command:
    $ python3 verify_server.py
"""

import json
import sys
from typing import Any, Final
import urllib.error
import urllib.request

from src.config_loader import load_server_config

# Load SSOT parameters
_CONFIG_DATA: Final[dict[str, Any]] = load_server_config()
LOCAL_BIND_HOST: Final[str] = str(_CONFIG_DATA.get("LOCAL_BIND_HOST", "127.0.0.1"))
LOCAL_BIND_PORT: Final[int] = int(_CONFIG_DATA.get("LOCAL_BIND_PORT", 8000))
LOCAL_ENDPOINT: Final[str] = str(_CONFIG_DATA.get("LOCAL_MCP_ENDPOINT", f"http://{LOCAL_BIND_HOST}:{LOCAL_BIND_PORT}/mcp"))
PUBLIC_ENDPOINT: Final[str] = str(_CONFIG_DATA.get("PUBLIC_MCP_ENDPOINT", "https://mcp.x9zk7mp4vn8w.dpdns.org/mcp"))


def verify_local_endpoint(host: str = LOCAL_BIND_HOST, port: int = LOCAL_BIND_PORT, timeout_secs: float = 2.0) -> bool:
    """Verifies HTTP connectivity against local ASGI server loopback endpoint.

    Implementation Blueprint:
        1. Construct local endpoint URL (http://{host}:{port}/mcp).
        2. Perform HTTP GET/POST request with 2-second timeout.
        3. Check response status code and return True if server responds.

    Args:
        host: Local bind host address.
        port: Local bind port integer.
        timeout_secs: Connection timeout in seconds.

    Returns:
        bool: True if local server responds successfully, False otherwise.

    Security & Side-Effect Invariants:
        - Non-blocking socket connect with strict timeout.
    """
    url = f"http://{host}:{port}/mcp"
    try:
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_secs) as resp:
            return resp.status in (200, 400, 404, 405)
    except urllib.error.HTTPError as err:
        # HTTP response from server indicates server is listening
        return err.code in (200, 400, 404, 405)
    except (urllib.error.URLError, TimeoutError, ConnectionRefusedError, OSError):
        return False


def verify_public_endpoint(public_url: str = PUBLIC_ENDPOINT, timeout_secs: float = 3.0) -> bool:
    """Verifies HTTPS connectivity against public Cloudflare Tunnel endpoint.

    Implementation Blueprint:
        1. Parse public_url string from SSOT configuration.
        2. Perform HTTPS request verifying SSL/TLS certificate.
        3. Return True if Cloudflare Edge routes connection successfully.

    Args:
        public_url: Full HTTPS public endpoint URL string.
        timeout_secs: Connection timeout in seconds.

    Returns:
        bool: True if public endpoint is reachable, False otherwise.

    Security & Side-Effect Invariants:
        - TLS certificate validation required.
    """
    try:
        req = urllib.request.Request(public_url, method="GET")
        with urllib.request.urlopen(req, timeout=timeout_secs) as resp:
            return resp.status in (200, 400, 404, 405)
    except urllib.error.HTTPError as err:
        return err.code in (200, 400, 404, 405)
    except (urllib.error.URLError, TimeoutError, ConnectionRefusedError, OSError):
        return False


def run_diagnostics() -> dict[str, Any]:
    """Runs full suite of local and public server health checks.

    Implementation Blueprint:
        1. Load SSOT endpoint configuration parameters using src.config_loader.
        2. Execute verify_local_endpoint() and verify_public_endpoint().
        3. Return structured diagnostic report dictionary.

    Returns:
        dict[str, Any]: Health status report containing connectivity boolean results.
    """
    local_ok = verify_local_endpoint()
    public_ok = verify_public_endpoint()

    report: dict[str, Any] = {
        "ssot_config_loaded": True,
        "local_bind_host": LOCAL_BIND_HOST,
        "local_bind_port": LOCAL_BIND_PORT,
        "local_mcp_endpoint": LOCAL_ENDPOINT,
        "local_endpoint_reachable": local_ok,
        "public_mcp_endpoint": PUBLIC_ENDPOINT,
        "public_endpoint_reachable": public_ok,
        "overall_status": "HEALTHY" if (local_ok or public_ok) else "OFFLINE",
    }
    return report


if __name__ == "__main__":
    diag = run_diagnostics()
    print(json.dumps(diag, indent=2))
    sys.exit(0)
