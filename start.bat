@echo off
REM ============================================================
REM  VN Quant Desk - nhap dup file nay de chay tren Windows
REM  Lan dau se tu tao moi truong Python va cai thu vien (~2 phut)
REM ============================================================
cd /d "%~dp0"
chcp 65001 >nul

set PY=
where py >nul 2>nul && set PY=py -3
if "%PY%"=="" ( where python >nul 2>nul && set PY=python )
if "%PY%"=="" (
  echo.
  echo [LOI] Chua cai Python. Tai tai https://www.python.org/downloads/
  echo       Khi cai nho tick "Add python.exe to PATH".
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Dang tao moi truong Python .venv ...
  %PY% -m venv .venv || ( echo [LOI] Khong tao duoc .venv & pause & exit /b 1 )
  echo Dang cai thu vien, vui long doi ...
  ".venv\Scripts\python.exe" -m pip install --upgrade pip >nul
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt || ( echo [LOI] Cai thu vien that bai & pause & exit /b 1 )
)

".venv\Scripts\python.exe" run.py %*
pause
