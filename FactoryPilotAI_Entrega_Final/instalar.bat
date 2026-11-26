@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title FactoryPilot AI 2.1 - Instalacion
set "FACTORYPILOT_HOST="
set "CLOUDFLARE_HOST="
set "FACTORYPILOT_PASSWORD="
echo [1/5] Entorno Python 3.13
if not exist ".venv\Scripts\python.exe" (
    py -3.13 --version
    if errorlevel 1 goto pythonerror
    py -3.13 -m venv .venv
    if errorlevel 1 goto error
)
echo [2/5] Dependencias Python
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto error
echo [3/5] SQLite y Django
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto error
echo [4/5] Pruebas automatizadas
".venv\Scripts\python.exe" manage.py test
if errorlevel 1 goto error
echo [5/5] IA local opcional
where ollama >nul 2>&1
if errorlevel 1 goto noia
powershell -NoProfile -Command "try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    start "Ollama" /min ollama serve
    timeout /t 5 /nobreak >nul
)
ollama show qwen2.5:1.5b >nul 2>&1
if errorlevel 1 (
    echo Descargando Qwen2.5:1.5b. Requiere Internet.
    ollama pull qwen2.5:1.5b
    if errorlevel 1 goto noia
)
echo Modelo Ollama disponible.
goto fin
:noia
echo AVISO: IA local no disponible. Las reglas siguen funcionando.
echo Instale Ollama desde https://ollama.com/download/windows
echo Luego ejecute: ollama pull qwen2.5:1.5b
:fin
echo INSTALACION BASE COMPLETADA. Ejecute iniciar.bat.
pause
exit /b 0
:pythonerror
echo Instale Python 3.13 y el lanzador py desde https://www.python.org/downloads/
:error
echo ERROR: revise el mensaje anterior. No se certifica la instalacion.
pause
exit /b 1
