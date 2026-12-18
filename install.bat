@echo off
chcp 65001 >nul
title OMNIX - Setup
cd /d "%~dp0"

echo ==========================================
echo              OMNIX AI SETUP
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    echo [ERROR] Python launcher was not found.
    echo Install 64-bit Python 3.10+ from:
    echo https://www.python.org/downloads/
    echo Enable "Add Python to PATH" during installation.
    pause
    exit /b 1
)

echo [1/3] Checking Python...
py -3 --version
if errorlevel 1 (
    echo [ERROR] Python 3 was not found. Install Python 3.10 or newer.
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo.
    echo [2/3] Creating virtual environment...
    py -3 -m venv .venv
    if errorlevel 1 goto error
) else (
    echo [2/3] Existing virtual environment found.
)

echo.
echo [3/3] Installing/updating dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto error
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo ==========================================
echo Setup complete!
echo Next: install and launch Ollama, then run start.bat.
echo ==========================================
pause
exit /b 0

:error
echo.
echo [ERROR] Setup failed. Check the message above.
pause
exit /b 1
