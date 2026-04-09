@echo off
echo ═══════════════════════════════════════
echo   Iniciando CRM Ferronik - Full Stack
echo ═══════════════════════════════════════
echo.

echo [1/2] Iniciando Backend (FastAPI)...
start "CRM Backend" cmd /k "cd /d %~dp0 && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000"

timeout /t 3 /nobreak > nul

echo [2/2] Iniciando Frontend (React + Vite)...
start "CRM Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ═══════════════════════════════════════
echo   ¡CRM Ferronik Iniciado!
echo ═══════════════════════════════════════
echo.
echo Backend:  http://localhost:8000
echo Frontend: http://localhost:5173
echo.
echo Presiona cualquier tecla para cerrar esta ventana...
pause > nul
