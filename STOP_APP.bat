@echo off
setlocal enabledelayedexpansion
title Inventory Finance Optimizer - Stop Servers
echo ==================================================
echo   Stopping Inventory Finance Optimizer Servers...
echo ==================================================
echo.

REM Stop process on port 8000 (Backend)
echo Checking Backend (Port 8000)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Stopping Backend process PID %%a
    taskkill /f /pid %%a >nul 2>&1
)

REM Stop process on port 3000 (Frontend)
echo Checking Frontend (Port 3000)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":3000" ^| findstr "LISTENING"') do (
    echo Stopping Frontend process PID %%a
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo [OK] All application servers have been stopped.
echo ==================================================
ping 127.0.0.1 -n 3 >nul

