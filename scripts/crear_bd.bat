@echo off
rem Crea el rol y la base agrimarket en PostgreSQL 18 (puerto 5432). Pide la contrasena de "postgres".
cd /d "%~dp0.."
for /f "usebackq tokens=1,* delims==" %%A in (".env") do if "%%A"=="POSTGRES_PASSWORD" set "PW=%%B"
"C:\Program Files\PostgreSQL\18\bin\psql.exe" -U postgres -h 127.0.0.1 -p 5432 -d postgres -v ON_ERROR_STOP=1 -v pw=%PW% -f scripts\crear_bd.sql
if errorlevel 1 (echo Fallo la creacion de la base.) else (echo Base agrimarket lista.)
