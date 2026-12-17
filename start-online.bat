@echo off
REM ============================================================
REM  Chay VN Quant Desk tren may nay VA mo link online tam thoi
REM  Can cai cloudflared truoc:  winget install --id Cloudflare.cloudflared
REM  Link https://....trycloudflare.com se hien trong cua so thu 2
REM ============================================================
cd /d "%~dp0"
where cloudflared >nul 2>nul || (
  echo [LOI] Chua cai cloudflared. Mo Command Prompt va go:
  echo        winget install --id Cloudflare.cloudflared
  pause
  exit /b 1
)
start "VN Quant Desk" cmd /c start.bat --no-browser
echo Doi may chu khoi dong 15 giay...
timeout /t 15 >nul
echo Tim dong co chu https://....trycloudflare.com ben duoi - do la link online:
cloudflared tunnel --url http://localhost:8000
pause
