@echo off
setlocal
cd /d "%~dp0"
title AI Speech Studio - Local Server
if not exist ".venv\Scripts\python.exe" (
 echo [ERROR] Run 01_INSTALL.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" windows_server.py
set "rc=%errorlevel%"
if not "%rc%"=="0" (
 echo Server exited with code %rc%.
 pause
)
exit /b %rc%
