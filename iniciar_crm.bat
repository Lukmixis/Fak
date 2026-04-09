@echo off
title CRM Ferronik
echo ================================================
echo         CRM FERRONIK - Sistema de Gestion
echo ================================================
echo.
echo Iniciando servidor...
echo.
cd /d "%~dp0"
python -m uvicorn app.main:app --reload --port 8001
pause
