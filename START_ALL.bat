@echo off
title MightyLion + ALPHA Startup
color 0A
echo.
echo  =============================================
echo    MightyLion + ALPHA -- Starting All Services
echo  =============================================
echo.

echo [1/6] Starting Docker Desktop...
start "" "C:\Program Files\Docker\Docker\Docker Desktop.exe"
timeout /t 15 /nobreak >nul

echo [2/6] Starting n8n container...
start "n8n" cmd /k "docker start n8n && echo n8n started on port 5678 && echo. && echo [Keep this window open] && pause"
timeout /t 3 /nobreak >nul

echo [3/6] Starting PC Bridge...
start "PC Bridge (8765)" cmd /k "python C:\MightLionWorkspace\mightylion_pc_bridge.py"
timeout /t 2 /nobreak >nul

echo [4/6] Starting ALPHA Server...
start "ALPHA Server (8766)" cmd /k "cd C:\ALPHA && venv_new\Scripts\python.exe alpha_server.py"
timeout /t 3 /nobreak >nul

echo [5/6] Starting ngrok (Telegram webhook)...
start "ngrok -> n8n" cmd /k "ngrok http --domain=unimpeded-renae-nounally.ngrok-free.dev 5678"
timeout /t 3 /nobreak >nul

echo [6/6] Starting ALPHA Tunnel (sends URL to Telegram)...
start "ALPHA Tunnel -> Cloudflare" cmd /k "python C:\MightLionWorkspace\start_alpha_tunnel.py"
timeout /t 5 /nobreak >nul

echo.
echo  =============================================
echo    All services started!
echo    Check your Telegram for ALPHA URL
echo    Each service has its own window
echo  =============================================
echo.
echo  Window names:
echo    - n8n
echo    - PC Bridge (8765)
echo    - ALPHA Server (8766)
echo    - ngrok -^> n8n
echo    - ALPHA Tunnel -^> Cloudflare
echo.
pause

