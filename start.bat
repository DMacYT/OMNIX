@echo off
chcp 65001 >nul
title OMNIX AI
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] OMNIX dependencies are not installed.
    echo Run install.bat first.
    pause
    exit /b 1
)

echo Starting OMNIX...
".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo OMNIX closed with an error.
    pause
)
