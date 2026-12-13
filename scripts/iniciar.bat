@echo off
rem Levanta AgriMarket en http://127.0.0.1:8000 usando .env (PostgreSQL) o SQLite si no hay .env.
cd /d "%~dp0.."
if exist .env (
  for /f "usebackq tokens=1,* delims==" %%A in (".env") do set "%%A=%%B"
)
if not exist .venv\Scripts\python.exe (
  echo Creando entorno virtual...
  py -3.13 -m venv .venv
  .venv\Scripts\python.exe -m pip install -r backend\requirements-postgres.txt
)
echo App: http://127.0.0.1:8000  ^|  Swagger: http://127.0.0.1:8000/docs
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
