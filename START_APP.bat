@echo off
setlocal enabledelayedexpansion
title Inventory Finance Optimizer - Startup
cd /d "%~dp0"

echo ==================================================
echo   Inventory Finance Optimizer - Startup
echo ==================================================
echo.

REM 1. Check Python virtual environment
if not exist ".venv\Scripts\python.exe" (
    echo [ERROR] Virtual environment not found at .venv!
    echo Please make sure .venv exists.
    pause
    exit /b 1
)

REM 2. Check Node.js / npm
where npm >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Node.js / npm not found in system PATH!
    echo Please install Node.js from https://nodejs.org/
    pause
    exit /b 1
)

REM 2. Check if PostgreSQL is running
echo Checking PostgreSQL...
netstat -ano | findstr /R ":5432 .*LISTENING" >nul
if errorlevel 1 (
    echo Port 5432 not listening. Checking PostgreSQL service...
    sc query postgresql-x64-18 | find "RUNNING" >nul
    if errorlevel 1 (
        echo Attempting to start PostgreSQL service...
        net start postgresql-x64-18 >nul 2>&1
        ping 127.0.0.1 -n 3 >nul
    )
    netstat -ano | findstr /R ":5432 .*LISTENING" >nul
    if errorlevel 1 (
        echo [WARNING] PostgreSQL service is not detected on port 5432.
        echo Please ensure PostgreSQL is running before using database features.
        echo.
    ) else (
        echo [OK] PostgreSQL is active on port 5432.
    )
) else (
    echo [OK] PostgreSQL is active on port 5432.
)

REM 4. Clean up any stale instances on ports 8000 or 3000
echo Checking for previous server instances...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8000" ^| findstr "LISTENING"') do (
    echo Stopping previous backend process PID %%a
    taskkill /f /pid %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":3000" ^| findstr "LISTENING"') do (
    echo Stopping previous frontend process PID %%a
    taskkill /f /pid %%a >nul 2>&1
)

REM 5. Start Backend Server
echo.
echo Starting Backend Server (FastAPI on Port 8000)...
start "Backend Server (FastAPI)" cmd /k "call "%~dp0scripts\run_backend.bat""

REM 6. Wait for backend health check
echo Waiting for backend server to initialize...
set BACKEND_READY=0
for /l %%i in (1,1,15) do (
    curl -s -m 2 http://127.0.0.1:8000/health >nul 2>&1
    if !errorlevel! equ 0 (
        echo [OK] Backend API is running and responding!
        set BACKEND_READY=1
        goto :backend_ready
    )
    ping 127.0.0.1 -n 2 >nul
)

:backend_ready
if !BACKEND_READY! equ 0 (
    echo [NOTE] Backend is still initializing. Proceeding to frontend...
)

REM 7. Start Frontend Server
echo.
echo Starting Frontend Server (React on Port 3000)...
start "Frontend Server (React)" cmd /k "call "%~dp0scripts\run_frontend.bat""

echo.
echo ==================================================
echo   Servers Starting Up!
echo ==================================================
echo.
echo   Backend API:  http://127.0.0.1:8000
echo   Frontend UI:  http://localhost:3000
echo   API Docs:     http://127.0.0.1:8000/docs
echo.
echo   To safely stop all servers, run STOP_APP.bat
echo ==================================================
echo.
echo Waiting for frontend server to become ready...

set FRONTEND_READY=0
for /l %%i in (1,1,20) do (
    curl -s -m 2 http://localhost:3000 >nul 2>&1
    if !errorlevel! equ 0 (
        echo [OK] Frontend is ready!
        set FRONTEND_READY=1
        goto :frontend_ready
    )
    ping 127.0.0.1 -n 2 >nul
)

:frontend_ready
echo Opening application in browser...
start http://localhost:3000

echo.
echo Application launched successfully.
echo Press any key to close this launcher window (servers will keep running)...
pause >nul
exit /b 0

