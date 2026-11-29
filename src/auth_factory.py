"""FastMCP Authentication Factory & Strategy Engine (`auth_factory.py`)"""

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
        """Configures and returns an initialized FastMCP server instance."""


class LocalStdioStrategy(AuthStrategy):
    """Strategy for unauthenticated local STDIO process isolation."""

    def configure_server(self) -> FastMCP:
        return FastMCP("LocalStdioMCPServer")


class ApiKeyStrategy(AuthStrategy):
    """Strategy requiring a static API key present in the environment."""

    def __init__(self) -> None:
        self.api_key: str = os.environ["MCP_API_KEY"]

    def configure_server(self) -> FastMCP:
        return FastMCP("ApiKeyMCPServer")


class IntegerTokenOAuthStrategy(AuthStrategy):
    """OAuth strategy enforcing a large integer client secret."""

    def __init__(self) -> None:
        raw_secret: str = os.environ["OAUTH_CLIENT_SECRET"]
        self.client_secret: int = validate_integer_token(raw_secret)
        self.client_id: str = os.getenv("OAUTH_CLIENT_ID", "mcp_agent_client")

    def configure_server(self) -> FastMCP:
        return FastMCP("IntegerOAuthMCPServer")


class AuthFactory:
    """Factory creating authentication strategies based on runtime configuration."""

    _STRATEGIES: Final[dict[str, type[AuthStrategy]]] = {
        "none": LocalStdioStrategy,
        "noauth": LocalStdioStrategy,
        "api_key": ApiKeyStrategy,
        "oauth": IntegerTokenOAuthStrategy,
    }

    @classmethod
    def create(cls) -> AuthStrategy:
        """Selects and instantiates AuthStrategy based on MCP_AUTH_MODE."""
        mode: str = os.getenv("MCP_AUTH_MODE", "none").lower()
        strategy_class = cls._STRATEGIES.get(mode)
        if not strategy_class:
            raise ValueError(f"Unsupported MCP_AUTH_MODE configuration: '{mode}'")
        return strategy_class()
