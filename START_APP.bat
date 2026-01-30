@echo off
echo ==========================================
echo   Inventory Finance Optimizer - Startup
echo ==========================================
echo.

REM Check if PostgreSQL is running
echo Checking PostgreSQL...
sc query postgresql-x64-18 | find "RUNNING" >nul
if errorlevel 1 (
    echo [WARNING] PostgreSQL may not be running. Please start it first.
    echo.
)

echo Starting Backend Server...
start "Backend Server" cmd /k "cd /d C:\Users\nimsa\Desktop\inventory-finance-optimizer && .venv\Scripts\activate && uvicorn backend.main:app --host 127.0.0.1 --port 8000"

echo Waiting for backend to start...
timeout /t 5 /nobreak >nul

echo Starting Frontend Server...
start "Frontend Server" cmd /k "cd /d C:\Users\nimsa\Desktop\inventory-finance-optimizer\frontend && npm start"

echo.
echo ==========================================
echo   Servers Starting...
echo ==========================================
echo.
echo   Backend API:  http://127.0.0.1:8000
echo   Frontend UI:  http://localhost:3000
echo   API Docs:     http://127.0.0.1:8000/docs
echo.
echo   Press any key to open the app in browser...
pause >nul

start http://localhost:3000
