# Solo demostraciones: el tunel HTTPS debe iniciarse por separado con acceso protegido.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
if (-not (Test-Path '.venv\Scripts\python.exe')) { throw 'Ejecute instalar.bat primero.' }
if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { throw 'Cierre el servidor anterior en el puerto 8000.' }
$url = [uri](Read-Host 'Pegue la URL HTTPS del tunel autorizado')
if ($url.Scheme -ne 'https' -or -not $url.Host -or $url.IsLoopback -or $url.UserInfo -or $url.AbsolutePath -ne '/' -or $url.Query -or $url.Fragment) { throw 'Use solo la URL HTTPS base del tunel.' }
$secret = Read-Host 'Cree una contrasena de demostracion de al menos 12 caracteres' -AsSecureString
$ptr = [Runtime.InteropServices.Marshal]::SecureStringToBSTR($secret)
try {
    $env:FACTORYPILOT_PASSWORD = [Runtime.InteropServices.Marshal]::PtrToStringBSTR($ptr)
    if ($env:FACTORYPILOT_PASSWORD.Length -lt 12) { throw 'Contrasena demasiado corta.' }
    $env:FACTORYPILOT_HOST = $url.Host
    & '.venv\Scripts\python.exe' manage.py check
    if ($LASTEXITCODE -ne 0) { throw 'Django no pudo verificar la configuracion.' }
    & '.venv\Scripts\python.exe' manage.py migrate --noinput
    if ($LASTEXITCODE -ne 0) { throw 'Migracion fallida.' }
    Write-Host "Demostracion: $url | Usuario: demo. No publique la contrasena."
    & '.venv\Scripts\python.exe' manage.py runserver 127.0.0.1:8000 --noreload
} finally {
    [Runtime.InteropServices.Marshal]::ZeroFreeBSTR($ptr)
    Remove-Item Env:FACTORYPILOT_PASSWORD -ErrorAction SilentlyContinue
    Remove-Item Env:FACTORYPILOT_HOST -ErrorAction SilentlyContinue
}
