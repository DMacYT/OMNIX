@echo off
chcp 65001 >nul
title OMNIX - Setup
cd /d "%~dp0"

echo =====================================
echo          OMNIX AI - SETUP
echo =====================================
echo.

where py >nul 2>nul
if errorlevel 1 (
    echo Python launcher was not found.
    echo Install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    py -m venv .venv
    if errorlevel 1 goto error
)

echo Installing dependencies...
".venv\Scripts\python.exe" -m pip install --upgrade pip
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error

echo.
echo Setup complete. Install Ollama, then run start.bat.
pause
exit /b 0

:error
echo.
echo Setup failed. Check the error above.
pause
exit /b 1
