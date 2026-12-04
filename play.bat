@echo off
setlocal
cd /d "%~dp0"

rem Try Python installations that have pygame / pygame-ce installed
for %%P in (
    "%LOCALAPPDATA%\Python\bin\python.exe"
    "%LOCALAPPDATA%\Python\pythoncore-3.15-64\python.exe"
    "py"
    "python"
) do (
    %%~P -c "import pygame" >nul 2>&1
    if not errorlevel 1 (
        echo Launching Blitz and Chips Retro Arcade using %%~P ...
        %%~P arcade_menu.py
        exit /b %errorlevel%
    )
)

echo.
echo [ERROR] Could not find a Python interpreter with pygame-ce installed.
echo Run: "%LOCALAPPDATA%\Python\bin\python.exe" -m pip install -r requirements.txt
pause
exit /b 1
