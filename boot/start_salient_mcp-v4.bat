@echo off
setlocal EnableDelayedExpansion

:: ==============================================================================
:: start_salient_mcp.bat - Windows Desktop One-Click FastMCP Launcher Trigger
:: Single Source of Truth Alignment: server_config.json
:: Target Repository Base: C:\Users\samue\Documents\GitHub\Notebook-Server
:: Target Scripts Subdirectory: C:\Users\samue\Documents\GitHub\Notebook-Server\src
:: ==============================================================================

echo =====================================================================
echo    Salient FastMCP Server & Zero-Trust Cloudflare Tunnel Launcher   
echo =====================================================================
echo.

:: Change directory to repository root on Windows
cd /d "C:\Users\samue\Documents\GitHub\Notebook-Server"

:: Trigger interactive launcher inside WSL2 environment targeting src/launcher_interactive.py
wsl.exe -e bash -c "cd /mnt/c/Users/samue/Documents/GitHub/Notebook-Server && python3 src/launcher_interactive.py"

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo [!] Launcher exited with error code %ERRORLEVEL%.
    pause
)

endlocal
