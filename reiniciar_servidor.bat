@echo off
echo ========================================
echo   Reiniciando Servidor CRM Ferronik
echo ========================================
echo.

echo Buscando procesos de Python/uvicorn...
tasklist | findstr /I "python"

echo.
echo IMPORTANTE: 
echo 1. Si ves procesos de Python arriba, debes cerrarlos manualmente
echo 2. Cierra todas las ventanas de CMD que ejecutan el servidor
echo 3. Luego ejecuta de nuevo iniciar_sistema.bat
echo.
echo Presiona cualquier tecla para continuar...
pause >nul

echo.
echo Ahora puedes ejecutar iniciar_sistema.bat para reiniciar el servidor
pause
