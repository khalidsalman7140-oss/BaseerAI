@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
where py >nul 2>&1
if %errorlevel% equ 0 (
  py -3.12 scripts\launcher.py
) else (
  where python >nul 2>&1
  if errorlevel 1 (
    echo Python not found. Install Python 3.12 x64 from python.org and enable Add to PATH.
    pause
    exit /b 1
  )
  python scripts\launcher.py
)
if errorlevel 1 pause
endlocal
