@echo off
setlocal EnableDelayedExpansion

:: ==============================================================================
:: start_salient_mcp.bat - Windows Desktop One-Click FastMCP Launcher Trigger
:: Single Source of Truth Alignment: server_config.json
:: Expected Script Dir (Windows): C:\Users\samue\Documents\GitHub\Notebook-Server\src
:: Expected Script Dir (WSL2):    /mnt/c/Users/samue/Documents/GitHub/Notebook-Server/src
:: Target Python Binary:          /home/samue/local-mcp-server/.venv/bin/python
:: ==============================================================================

echo =====================================================================
echo Salient FastMCP Server - Zero-Trust Cloudflare Tunnel Launcher
echo =====================================================================
echo.

:: cd into expected script dir in WSL2, prepend parent repo root to PYTHONPATH for `src.*` imports, and run launcher_interactive.py
wsl.exe -d Ubuntu -e bash -c "cd /mnt/c/Users/samue/Documents/GitHub/Notebook-Server/src && PYTHONPATH=/mnt/c/Users/samue/Documents/GitHub/Notebook-Server /home/samue/local-mcp-server/.venv/bin/python launcher_interactive.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Launcher exited with error code %ERRORLEVEL%.
    pause
)

endlocal