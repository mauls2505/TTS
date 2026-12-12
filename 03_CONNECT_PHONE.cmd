@echo off
setlocal
cd /d "%~dp0"
title AI Speech Studio - Tailscale Private Access
echo Tailscale Serve gives private HTTPS access only to your Tailscale network.
echo This script never uses Funnel or public internet exposure.
if not exist ".venv\Scripts\python.exe" (
 echo [ERROR] Run 01_INSTALL.cmd first.
 goto :fail
)
".venv\Scripts\python.exe" -c "import urllib.request; print(urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=5).read().decode())"
if errorlevel 1 (
 echo [ERROR] Start the server first with 02_START_SERVER.cmd.
 goto :fail
)
set "TS=tailscale.exe"
where tailscale.exe >nul 2>&1
if errorlevel 1 (
 if exist "%ProgramFiles%\Tailscale\tailscale.exe" (
  set "TS=%ProgramFiles%\Tailscale\tailscale.exe"
 ) else (
  echo [ERROR] Install Tailscale and sign in: https://tailscale.com/download/windows
  goto :fail
 )
)
"%TS%" status
if errorlevel 1 goto :fail
echo.
echo Current Serve configuration:
"%TS%" serve status
echo.
echo If another website already uses the HTTPS root on this device, cancel now.
choice /C YN /M "Start private HTTPS access to Speech Studio"
if errorlevel 2 exit /b 0
echo.
echo Copy the HTTPS URL printed below and open it on your phone while Tailscale is connected.
echo Keep this window open. Ctrl+C stops this foreground Serve session.
"%TS%" serve 8000
set "rc=%errorlevel%"
if not "%rc%"=="0" (
 echo [ERROR] Check the Tailscale login or HTTPS configuration above.
 pause
)
exit /b %rc%
:fail
pause
exit /b 1
