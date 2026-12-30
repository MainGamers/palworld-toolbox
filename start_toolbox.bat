@echo off
setlocal EnableExtensions
chcp 65001 >nul
cd /d "%~dp0"

for %%F in ("%~dp0dist\PalworldToolbox-*.exe") do (
    echo Starting packaged Palworld Toolbox: %%~nxF
    start "" "%%~fF" %*
    exit /b 0
)

call "%~dp0start_dev.bat" %*
endlocal
