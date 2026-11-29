@echo off
setlocal EnableDelayedExpansion

:: ==============================================================================
:: start_salient_mcp.bat - Windows Desktop One-Click FastMCP Launcher Trigger
:: Single Source of Truth Alignment: server_config.json
:: Target Windows Launcher Dir: C:\Users\samue\Documents\GitHub\Notebook-Server\src
:: Target WSL Source Dir: /mnt/c/Users/samue/Documents/GitHub/Notebook-Server/src
:: Target Python Binary: /home/samue/local-mcp-server/.venv/bin/python
:: ==============================================================================

echo =====================================================================
echo    Salient FastMCP Server & Zero-Trust Cloudflare Tunnel Launcher   
echo =====================================================================
echo.

:: Trigger interactive launcher directly inside WSL2 environment using virtualenv python
wsl.exe -d Ubuntu -e bash -c "cd /mnt/c/Users/samue/Documents/GitHub/Notebook-Server/src && /home/samue/local-mcp-server/.venv/bin/python launcher_interactive.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Launcher exited with error code %ERRORLEVEL%.
    pause
)

endlocal