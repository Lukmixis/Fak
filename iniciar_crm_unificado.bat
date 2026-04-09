@echo off
echo ═══════════════════════════════════════
echo   CRM Ferronik - Servidor Unificado
echo ═══════════════════════════════════════
echo.
echo ⚙️  Iniciando servidor en puerto 8000...
echo.
echo 📦 Backend API:  http://localhost:8000/api/
echo 🌐 Frontend:     http://localhost:8000/
echo.

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000

pause
