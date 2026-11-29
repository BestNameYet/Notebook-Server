@echo off
setlocal EnableDelayedExpansion

:: ==============================================================================
:: start_salient_mcp.bat - Windows Desktop One-Click FastMCP Launcher Trigger
:: Single Source of Truth Alignment: server_config.json
:: Target Repo Root: C:\Users\samue\Documents\GitHub\Notebook-Server
:: Target WSL Repo Root: /mnt/c/Users/samue/Documents/GitHub/Notebook-Server
:: Target Python Binary: /home/samue/local-mcp-server/.venv/bin/python
:: ==============================================================================

echo =====================================================================
echo Salient FastMCP Server - Zero-Trust Cloudflare Tunnel Launcher
echo =====================================================================
echo.

:: Run from repo root so Python resolves `src.*` imports cleanly
wsl.exe -d Ubuntu -e bash -c "cd /mnt/c/Users/samue/Documents/GitHub/Notebook-Server && /home/samue/local-mcp-server/.venv/bin/python src/launcher_interactive.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Launcher exited with error code %ERRORLEVEL%.
    pause
)

endlocal