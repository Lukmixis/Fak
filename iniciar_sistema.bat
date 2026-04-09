@echo off
set "PATH=C:\Program Files\nodejs;%PATH%"
title CRM Ferronik - Sistema Principal
echo ================================================
echo         CRM FERRONIK - Solo Backend
echo ================================================
echo.
echo Iniciando servidor en http://localhost:8000 ...
echo.

cd /d "%~dp0"
py -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

pause
