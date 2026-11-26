@echo off
setlocal
cd /d "%~dp0"
set "FACTORYPILOT_HOST="
set "CLOUDFLARE_HOST="
set "FACTORYPILOT_PASSWORD="
if not exist ".venv\Scripts\python.exe" goto error
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py test -v 2
if errorlevel 1 goto error
".venv\Scripts\python.exe" probar_mcp.py
if errorlevel 1 goto error
echo VERIFICACION AUTOMATIZADA COMPLETADA
pause
exit /b 0
:error
echo ERROR EN VERIFICACION. Revise los mensajes anteriores.
pause
exit /b 1
