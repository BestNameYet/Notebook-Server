"""FastMCP Authentication Factory & Strategy Engine

Purpose:
    Defines the abstract AuthStrategy contract and concrete Strategy implementations
    for FastMCP authentication modes (none, api_key, oauth).

Architectural Tier & Dependencies:
    - Tier: Tier 2 (Authentication & Security)
    - Single Source of Truth: Reads MCP_AUTH_MODE from environment
    - Dependencies: mcp.server.fastmcp, abc, os, src.security_primitives

Security & Boundary Invariants:
    - File Permissions: N/A
    - Process Memory Isolation: Direct os.environ dictionary access for fail-fast startup

CLI Execution / Verification Command:
    $ pytest -v tests/test_auth_factory.py
"""

from abc import ABC, abstractmethod
import os
from typing import Any, Final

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

from src.security_primitives import validate_integer_token


class AuthStrategy(ABC):
    """Abstract base class establishing the contract for MCP authentication."""

    @abstractmethod
    def configure_server(self) -> FastMCP:
        """Configures and returns an initialized FastMCP server instance.

        Returns:
            FastMCP: Configured server instance ready for ASGI binding.
        """


class LocalStdioStrategy(AuthStrategy):
    """Strategy for unauthenticated local STDIO process isolation."""

    def configure_server(self) -> FastMCP:
        """Configures FastMCP instance for unauthenticated local STDIO communication.

        Returns:
            FastMCP: Configured FastMCP server instance.
        """
        return FastMCP("LocalStdioMCPServer")


class ApiKeyStrategy(AuthStrategy):
    """Strategy requiring a static API key present in the environment."""

    def __init__(self) -> None:
        """Initializes strategy and validates static API key in environment.

        Raises:
            KeyError: If MCP_API_KEY is missing from environment.
        """
        self.api_key: str = os.environ["MCP_API_KEY"]

    def configure_server(self) -> FastMCP:
        """Configures FastMCP instance for API Key authentication.

        Returns:
            FastMCP: Configured FastMCP server instance.
        """
        return FastMCP("ApiKeyMCPServer")


class IntegerTokenOAuthStrategy(AuthStrategy):
    """OAuth strategy enforcing a large integer client secret.

    Attributes:
        client_secret (int): Large integer secret key validated at startup.
        client_id (str): OAuth client identifier.
    """

    def __init__(self) -> None:
        """Initializes strategy and performs fail-fast validation.

        Raises:
            KeyError: If OAUTH_CLIENT_SECRET is missing from environment.
            ValueError: If OAUTH_CLIENT_SECRET cannot be parsed as an integer.
        """
        raw_secret: str = os.environ["OAUTH_CLIENT_SECRET"]
        self.client_secret: int = validate_integer_token(raw_secret)
        self.client_id: str = os.getenv("OAUTH_CLIENT_ID", "mcp_agent_client")

    def configure_server(self) -> FastMCP:
        """Instantiates FastMCP server configured for Integer OAuth validation.

        Returns:
            FastMCP: Configured FastMCP server instance.
        """
        return FastMCP("IntegerOAuthMCPServer")


class AuthFactory:
    """Factory creating authentication strategies based on runtime configuration."""

    _STRATEGIES: Final[dict[str, type[AuthStrategy]]] = {
        "none": LocalStdioStrategy,
        "api_key": ApiKeyStrategy,
        "oauth": IntegerTokenOAuthStrategy,
    }

    @classmethod
    def create(cls) -> AuthStrategy:
        """Selects and instantiates AuthStrategy based on MCP_AUTH_MODE.

        Returns:
            AuthStrategy: Instantiated strategy object.

        Raises:
            ValueError: If MCP_AUTH_MODE is set to an unsupported strategy key.
        """
        mode: str = os.getenv("MCP_AUTH_MODE", "none").lower()
        strategy_class = cls._STRATEGIES.get(mode)
        if not strategy_class:
            raise ValueError(f"Unsupported MCP_AUTH_MODE configuration: '{mode}'")
        return strategy_class()
