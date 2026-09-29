@echo off
title Frontend Server (React)
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%..\frontend"

echo ==================================================
echo   Starting Frontend Server (React on Port 3000)
echo ==================================================
echo Directory: %CD%
echo.

where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js / npm not found in system PATH!
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

call npm start

if errorlevel 1 (
    echo.
    echo [ERROR] Frontend server stopped with error code %errorlevel%.
    pause
)
