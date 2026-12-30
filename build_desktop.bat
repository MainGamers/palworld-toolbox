@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

set PYTHONUTF8=1
python "%~dp0build_desktop.py"
if errorlevel 1 pause
endlocal
