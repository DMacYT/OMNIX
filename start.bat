@echo off
chcp 65001 >nul
title OMNIX AI
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo Run install.bat first.
    pause
    exit /b 1
)

".venv\Scripts\python.exe" main.py
if errorlevel 1 (
    echo.
    echo OMNIX closed with an error.
    pause
)
