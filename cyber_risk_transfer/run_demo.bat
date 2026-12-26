@echo off
setlocal
cd /d "%~dp0" || exit /b 1
set PYTHONUTF8=1
if exist ".venv\Scripts\python.exe" (
    ".venv\Scripts\python.exe" scripts\demo_terminal.py %*
) else (
    python scripts\demo_terminal.py %*
)
exit /b %errorlevel%
