@echo off
echo ====================================================
echo   DroughtLens AI - Starting Backend and Frontend
echo ====================================================

start "DroughtLens Backend (FastAPI)" cmd /k "cd /d %~dp0 && ..\venv\Scripts\uvicorn.exe backend.app.main:app --host 127.0.0.1 --port 8001 --reload"
timeout /t 3 /nobreak > nul
start "DroughtLens Frontend (Vite)" cmd /k "cd /d %~dp0frontend && npm run dev"

echo Backend API Docs: http://127.0.0.1:8001/docs
echo Frontend Dashboard: http://127.0.0.1:5173
pause
