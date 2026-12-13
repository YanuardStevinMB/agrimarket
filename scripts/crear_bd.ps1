# Crea el rol y la base "agrimarket" en el PostgreSQL local usando la contraseña de .env.
# Pide la contraseña del superusuario "postgres" (se escribe en el terminal, no se guarda).
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$line = Get-Content (Join-Path $root '.env') | Where-Object { $_ -match '^POSTGRES_PASSWORD=' } | Select-Object -First 1
if (-not $line) { throw 'No hay POSTGRES_PASSWORD en .env' }
$pw = $line.Substring('POSTGRES_PASSWORD='.Length)
$psql = 'C:\Program Files\PostgreSQL\18\bin\psql.exe'
$port = if ($env:PGPORT) { $env:PGPORT } else { '5432' }
& $psql -U postgres -h 127.0.0.1 -p $port -d postgres -v ON_ERROR_STOP=1 -v "pw=$pw" -f (Join-Path $PSScriptRoot 'crear_bd.sql')
if ($LASTEXITCODE -eq 0) { Write-Host "`nBase de datos agrimarket lista." -ForegroundColor Green } else { Write-Host "`nFallo (codigo $LASTEXITCODE)." -ForegroundColor Red }
