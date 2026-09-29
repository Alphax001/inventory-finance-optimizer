@echo off
title Backend Server (FastAPI)
setlocal enabledelayedexpansion

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%.."

echo ==================================================
echo   Starting Backend Server (FastAPI on Port 8000)
echo ==================================================
echo Directory: %CD%
echo.

set PYTHONIOENCODING=utf-8
set PYTHONUNBUFFERED=1

REM Explicitly use the virtualenv python
if exist ".venv\Scripts\python.exe" (
    set "PYTHON_EXE=%CD%\.venv\Scripts\python.exe"
) else (
    echo [ERROR] Virtual environment not found at .venv\Scripts\python.exe!
    pause
    exit /b 1
)

echo Using Python: !PYTHON_EXE!
echo.

"!PYTHON_EXE!" -m uvicorn backend.main:app --host 127.0.0.1 --port 8000

if errorlevel 1 (
    echo.
    echo [ERROR] Backend server stopped unexpectedly with error code %errorlevel%.
    pause
)
