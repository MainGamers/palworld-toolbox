@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

echo [DEV] Starting Palworld Toolbox from Python source...

set "PY_EXE="
set "PY_LAUNCHER="
if exist "%~dp0.venv\Scripts\python.exe" set "PY_EXE=%~dp0.venv\Scripts\python.exe"
if not defined PY_EXE (
    where python >nul 2>&1
    if not errorlevel 1 set "PY_EXE=python"
)
if not defined PY_EXE (
    where py >nul 2>&1
    if not errorlevel 1 set "PY_LAUNCHER=py -3"
)
if not defined PY_EXE if not defined PY_LAUNCHER (
    echo [ERROR] Python 3 not found.
    pause
    exit /b 1
)

set PYTHONUTF8=1
if defined PY_EXE (
    "%PY_EXE%" "%~dp0palworld_toolbox.py" %*
) else (
    %PY_LAUNCHER% "%~dp0palworld_toolbox.py" %*
)
if errorlevel 1 pause
endlocal
