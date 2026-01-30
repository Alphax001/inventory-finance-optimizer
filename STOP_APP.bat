@echo off
echo Stopping all servers...

REM Kill Node.js (frontend)
taskkill /F /IM node.exe 2>nul
echo Frontend stopped.

REM Kill Python/Uvicorn (backend)
taskkill /F /IM python.exe 2>nul
echo Backend stopped.

echo.
echo All servers stopped.
pause
