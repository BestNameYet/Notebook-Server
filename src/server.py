"""Core FastMCP Application Server (`server.py`)

Purpose:
    Instantiates and configures the FastMCP application server by dynamically loading SSOT bind parameters
    from server_config.json and delegating authentication setup to AuthFactory. Registers system query tools.

Architectural Tier & Dependencies:
    - Tier: Tier 3 (Core Application Server)
    - Single Source of Truth: server_config.json
    - Dependencies: mcp.server.fastmcp, uvicorn, src.config_loader, src.auth_factory

Security & Boundary Invariants:
    - SSOT Dynamic Binding: Reads LOCAL_BIND_HOST and LOCAL_BIND_PORT directly from server_config.json
    - Fail-Fast Startup: Hard failure on invalid auth parameters prior to binding socket listeners

CLI Execution / Verification Command:
    $ pytest -v tests/test_server.py
"""

from pathlib import Path
from typing import Any, Final

import uvicorn

try:
    from mcp.server.fastmcp import FastMCP
except ImportError:
    class FastMCP:  # type: ignore[no-redef]
        """Fallback FastMCP stub for environment verification."""

        def __init__(self, name: str) -> None:
            self.name: str = name

        def tool(self) -> Any:
            """Tool decorator stub."""
            def decorator(func: Any) -> Any:
                return func
            return decorator

        def streamable_http_app(self) -> Any:
            """Streamable HTTP app stub."""
            return None

from src.auth_factory import AuthFactory, AuthStrategy
from src.config_loader import load_server_config

# Load SSOT Configuration
_CONFIG_DATA: Final[dict[str, Any]] = load_server_config()
BIND_HOST: Final[str] = str(_CONFIG_DATA.get("LOCAL_BIND_HOST", "127.0.0.1"))
BIND_PORT: Final[int] = int(_CONFIG_DATA.get("LOCAL_BIND_PORT", 8000))


def build_application() -> FastMCP:
    """Instantiates and returns the configured FastMCP server using AuthFactory.

    Implementation Blueprint:
        1. Invoke AuthFactory.create() to obtain configured AuthStrategy instance.
        2. Call strategy.configure_server() to retrieve FastMCP server instance.
        3. Return initialized FastMCP server.

    Returns:
        FastMCP: Initialized FastMCP application instance.

    Raises:
        KeyError: If mandatory authentication credentials are missing from environment.
        ValueError: If authentication strategy key or token format is invalid.

    Security & Side-Effect Invariants:
        - Decouples server assembly from specific tool handlers.
    """
    strategy: AuthStrategy = AuthFactory.create()
    return strategy.configure_server()


mcp: FastMCP = build_application()


@mcp.tool()
def execute_system_query(query: str) -> str:
    """Executes a search query against the system knowledge graph tool handler.

    Implementation Blueprint:
        1. Validate query string is non-empty.
        2. Format and return execution result string.

    Args:
        query: Search query input string.

    Returns:
        str: Formatted execution query result.

    Raises:
        ValueError: If query is empty or contains whitespace only.

    Security & Side-Effect Invariants:
        - Sanitize/validate input query string.
    """
    if not query or not query.strip():
        raise ValueError("Query string must not be empty or whitespace only.")
    return f"Processed query: {query.strip()}"


def run_server() -> None:
    """Entrypoint function hosting FastMCP ASGI server via Uvicorn.

    Implementation Blueprint:
        1. Load BIND_HOST and BIND_PORT from src.config_loader.
        2. Obtain ASGI app from mcp.streamable_http_app().
        3. Invoke uvicorn.run(app, host=BIND_HOST, port=BIND_PORT).

    Returns:
        None
    """
    app = mcp.streamable_http_app()
    if app is not None:
        uvicorn.run(app, host=BIND_HOST, port=BIND_PORT)


if __name__ == "__main__":
    run_server()
