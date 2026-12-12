@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run 01_INSTALL.cmd first.
 pause
 exit /b 1
)
".venv\Scripts\python.exe" -m pip install -r requirements-dev.txt
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -m unittest discover -s tests -v
if errorlevel 1 goto :fail
".venv\Scripts\python.exe" -c "from windows_server import configure; configure(); import runpy; runpy.run_module('smoke_test', run_name='__main__')"
if errorlevel 1 goto :fail
echo [OK] All tests passed.
pause
exit /b 0
:fail
echo [ERROR] Test did not pass. Check the log above.
pause
exit /b 1
