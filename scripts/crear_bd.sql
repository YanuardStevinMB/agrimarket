-- Crea el rol y la base de datos de AgriMarket en PostgreSQL local.
-- Uso: psql -U postgres -h 127.0.0.1 -p 5432 -v pw=<contraseña> -f scripts/crear_bd.sql
SELECT format('CREATE ROLE agrimarket LOGIN PASSWORD %L', :'pw')
WHERE NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'agrimarket') \gexec
SELECT format('ALTER ROLE agrimarket WITH LOGIN PASSWORD %L', :'pw') \gexec
SELECT 'CREATE DATABASE agrimarket OWNER agrimarket ENCODING ''UTF8'' TEMPLATE template0'
WHERE NOT EXISTS (SELECT 1 FROM pg_database WHERE datname = 'agrimarket') \gexec
\c agrimarket
ALTER SCHEMA public OWNER TO agrimarket;
