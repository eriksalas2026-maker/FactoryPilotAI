@echo off
setlocal
chcp 65001 >nul
cd /d "%~dp0"
title FactoryPilot AI 2.1 - Inicio local
set "FACTORYPILOT_HOST="
set "CLOUDFLARE_HOST="
set "FACTORYPILOT_PASSWORD="
if not exist ".venv\Scripts\python.exe" (
    echo Ejecute primero instalar.bat.
    pause
    exit /b 1
)
where ollama >nul 2>&1
if errorlevel 1 goto django
powershell -NoProfile -Command "try { Invoke-RestMethod 'http://127.0.0.1:11434/api/tags' -TimeoutSec 3 | Out-Null; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    start "Ollama" /min ollama serve
    timeout /t 3 /nobreak >nul
)
:django
".venv\Scripts\python.exe" manage.py check
if errorlevel 1 goto error
".venv\Scripts\python.exe" manage.py migrate --noinput
if errorlevel 1 goto error
powershell -NoProfile -Command "if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { exit 1 } else { exit 0 }"
if errorlevel 1 (
    echo El puerto 8000 ya esta en uso. Cierre el servidor anterior.
    pause
    exit /b 1
)
echo FactoryPilot AI 2.1: http://127.0.0.1:8000/
echo No cierre esta ventana mientras use el simulador.
start "" powershell -NoProfile -WindowStyle Hidden -Command "for ($i=0; $i -lt 25; $i++) { try { Invoke-WebRequest 'http://127.0.0.1:8000/' -UseBasicParsing -TimeoutSec 2 | Out-Null; Start-Process 'http://127.0.0.1:8000/'; exit } catch { Start-Sleep -Seconds 1 } }"
".venv\Scripts\python.exe" manage.py runserver 127.0.0.1:8000 --noreload
if errorlevel 1 goto error
pause
exit /b 0
:error
echo ERROR: revise la terminal.
pause
exit /b 1
