@echo off
setlocal
cd /d "%~dp0"
title AI Speech Studio - Installation
echo Installing AI Speech Studio for Windows 10/11
echo Requires Python 3.11 or 3.12 (64-bit), FFmpeg, and internet.
echo Existing user data and project files will not be deleted.
where ffmpeg >nul 2>&1
if errorlevel 1 (
 echo [ERROR] FFmpeg was not found in PATH. Install FFmpeg and reopen this window.
 goto :fail
)
if exist ".venv\Scripts\python.exe" goto :install
where py >nul 2>&1
if errorlevel 1 goto :python
py -3.12 -c "import struct; assert struct.calcsize('P') == 8" >nul 2>&1
if not errorlevel 1 (
 py -3.12 -m venv .venv
 if errorlevel 1 goto :fail
 goto :install
)
py -3.11 -c "import struct; assert struct.calcsize('P') == 8" >nul 2>&1
if not errorlevel 1 (
 py -3.11 -m venv .venv
 if errorlevel 1 goto :fail
 goto :install
)
:python
python -c "import sys,struct; assert sys.version_info[:2] in ((3,11),(3,12)) and struct.calcsize('P') == 8" >nul 2>&1
if errorlevel 1 (
 echo [ERROR] Install Python 3.11/3.12 64-bit from https://www.python.org/downloads/windows/
 goto :fail
)
python -m venv .venv
if errorlevel 1 goto :fail
:install
".venv\Scripts\python.exe" -c "import sys,struct; assert sys.version_info[:2] in ((3,11),(3,12)) and struct.calcsize('P') == 8"
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m pip install --only-binary=:all: -r requirements.txt
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" prepare_windows.py
if errorlevel 1 goto :fail
echo [OK] Installation complete. Run 02_START_SERVER.cmd
pause
exit /b 0
:fail
echo [ERROR] Installation incomplete. Check the error above and retry.
pause
exit /b 1
