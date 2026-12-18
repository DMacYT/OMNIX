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

if not exist "logs" mkdir "logs"

echo Starting OMNIX...
echo Console output is also saved to logs\omnix_console.log
echo.
".venv\Scripts\python.exe" -X faulthandler -u main.py >> "logs\omnix_console.log" 2>&1
set APP_EXIT=%ERRORLEVEL%

echo.
if not "%APP_EXIT%"=="0" (
    echo OMNIX closed with exit code %APP_EXIT%.
    echo See logs\omnix_console.log for details.
) else (
    echo OMNIX closed normally.
)
pause
