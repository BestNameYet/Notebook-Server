@echo off
setlocal EnableDelayedExpansion

:: ==============================================================================
:: boot.bat - WSL2 / FastMCP Server & Cloudflare Tunnel Secure Bootstrap Batch
:: Single Source of Truth Alignment: server_config.json
:: Local Host/Port: 127.0.0.1:8000
:: Cloudflare Tunnel UUID: 30664c83-c67c-4f6f-a8ad-3416fbd3802a
:: ==============================================================================

echo [>] Initializing FastMCP Server & Cloudflare Tunnel Bootstrap...

:: 1. Delegate credential resolution and dual-window launching to launcher_interactive.py if available
if exist "launcher_interactive.py" (
    echo [+] Invoking Python SSOT Interactive Launcher...
    python3 launcher_interactive.py
    goto :end
)

:: 2. Fallback Direct Execution Pattern with Zero-Leak Memory Isolation
echo [!] Direct Batch Fallback Mode: Setting up WSLENV translation boundary...

:: Set transient process credentials
set "OAUTH_CLIENT_ID=mcp_agent_client"
set "MCP_AUTH_MODE=oauth"

:: Ask user for OAUTH_CLIENT_SECRET securely if not present in environment
if "%OAUTH_CLIENT_SECRET%"=="" (
    set /p "OAUTH_CLIENT_SECRET=[?] Enter OAUTH_CLIENT_SECRET (Large Integer): "
)

:: Declare WSLENV boundary translation flags (/u = Windows -> WSL2)
set "WSLENV=OAUTH_CLIENT_ID/u:OAUTH_CLIENT_SECRET/u:MCP_AUTH_MODE/u"

:: Spawn Window 1: FastMCP Server in WSL2 non-login shell
echo [>] Spawning Window 1: FastMCP Server (127.0.0.1:8000)...
start "FastMCP Server Window" wsl.exe -e bash -c "uvicorn server:app --host 127.0.0.1 --port 8000"

:: Scrub sensitive credentials from batch process memory BEFORE spawning tunnel daemon
echo [>] Scrubbing secrets from launcher process environment...
set "OAUTH_CLIENT_SECRET="
set "WSLENV="

:: Spawn Window 2: Cloudflare Tunnel daemon under zero-secret isolation
echo [>] Spawning Window 2: Isolated Cloudflare Tunnel (UUID: 30664c83-c67c-4f6f-a8ad-3416fbd3802a)...
start "Isolated Cloudflare Tunnel Window" cmd.exe /c "cloudflared.exe tunnel run 30664c83-c67c-4f6f-a8ad-3416fbd3802a"

:end
echo [✓] Bootstrap process complete.
endlocal
