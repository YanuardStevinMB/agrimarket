# Levanta AgriMarket (API + frontend) en http://127.0.0.1:8000 con la base definida en .env.
# Sin .env (o sin DATABASE_URL) usa SQLite en la raíz del proyecto.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$envFile = Join-Path $root '.env'
if (Test-Path $envFile) {
    foreach ($l in Get-Content $envFile) {
        if ($l -match '^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*)$') { Set-Item -Path "Env:$($Matches[1])" -Value $Matches[2] }
    }
}
$py = Join-Path $root '.venv\Scripts\python.exe'
if (-not (Test-Path $py)) {
    Write-Host 'Creando entorno virtual (.venv)...'
    py -3.13 -m venv .venv
    & $py -m pip install -r backend\requirements-postgres.txt
}
$db = if ($env:DATABASE_URL) { ($env:DATABASE_URL -split '@')[-1] } else { 'SQLite (agrimarket.db)' }
Write-Host "Base de datos: $db" -ForegroundColor Cyan
Write-Host 'App: http://127.0.0.1:8000  |  Swagger: http://127.0.0.1:8000/docs' -ForegroundColor Cyan
& $py -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
