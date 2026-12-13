# AgriMarket — Actividad 3 · MVP web

Prototipo funcional académico de la Corporación Universitaria Iberoamericana. Equipo: Yanuard Stevin Montialegre Bonilla, Luis Enrique Lemus Duque y Jesús Santiago Castillo Moyano. Docente: Tatiana Cabrera.

## Ejecutar los tres paquetes juntos

Extrae los ZIP en **la misma carpeta** (la raíz AgriMarket contiene `backend/`, `frontend/`, `docs/`, `tests/` y este README). Python 3.11–3.13 recomendado. No se necesita Node ni npm: React 16 se distribuye localmente. Abre una terminal en la raíz:

```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
python -m pip install -r backend/requirements.txt
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```

Abre http://127.0.0.1:8000. Swagger: http://127.0.0.1:8000/docs. Health: http://127.0.0.1:8000/api/health. SQLite se crea automáticamente en la raíz. Los registros sobreviven al cierre del servidor. No uses la base de datos del piloto para las pruebas automatizadas.

| Rol de prueba | Teléfono ficticio | Contraseña exclusivamente local |
|---|---|---|
| Productor A | 3000000001 | Demo2026! |
| Consumidor | 3000000002 | Demo2026! |
| Productor B | 3000000003 | Demo2026! |

No contactar los números ficticios. Con cuentas demostrativas WhatsApp solo prepara el texto. No es una plataforma comercial ni tramita pagos o entregas.

## PostgreSQL (arquitectura prevista en ERS)

Instala Docker y Compose, copia `.env.example` a `.env`, cambia la contraseña local y ejecuta `docker compose up --build`. Abre http://127.0.0.1:8000. Detén con `docker compose down` (conserva volumen). Alternativamente, instala `backend/requirements-postgres.txt` y exporta `DATABASE_URL=postgresql+psycopg://usuario:contraseña@localhost:5432/agrimarket` antes de iniciar. El perfil SQLite fue probado; PostgreSQL se suministra configurado pero requiere comprobación en el equipo, pues no había servidor/driver instalado en el entorno de validación. Desactiva datos demo mediante `SEED_DEMO=0` para una BD nueva. No publicar este MVP en internet sin endurecimiento, HTTPS, políticas de datos y revisión de dependencias.

## Validar

```bash
python -m pip install -r tests/requirements.txt
python tests/api_test.py
```

Prueba de navegador en otra terminal con BD de prueba: `TEST_URL=http://127.0.0.1:8000 python tests/browser_test.py` (PowerShell: `$env:TEST_URL='http://127.0.0.1:8000'; python tests/browser_test.py`). Instala Chromium con `python -m playwright install chromium`; el script usa `CHROMIUM_PATH` si se proporciona o Chromium del sistema si existe. La evidencia entregada se ejecutó con puente de pruebas HTTP debido a restricción del navegador del entorno; el servidor recibió solicitudes reales. En un equipo local usa el modo directo (por defecto). Consulta `docs/evidencias/*-results.json`. La versión de cierre amplía el recorrido a 40 verificaciones UI. Para lanzar una BD temporal automáticamente, usa `python tests/run_local.py chromium`. Para Firefox, ejecuta `python -m playwright install firefox` y `python tests/run_local.py firefox`. Para carga local, `python tests/load_test.py --seconds 300 --clients 20 --products 500`. El workflow `.github/workflows/validation.yml` ejecutará PostgreSQL 16, carga y ambos motores tras publicar el repositorio. No se ha ejecutado ese workflow remoto todavía.

## Alcance y documentación

- `backend/main.py`: API, modelos relacionales, sesiones, autorización, reglas de negocio y almacenamiento.
- `frontend/`: interfaz React, CSS responsive, formularios, imágenes demostrativas.
- `tests/`: pruebas reproducibles de integración y flujo UI.
- `docs/`: documentación consolidada, trazabilidad, protocolo de usabilidad, backlog, guion y capturas.

Actividades anteriores: el prototipo Figma se encuentra en https://www.figma.com/design/XTnQd4LXjKuwaqj9qraxq1. Las imágenes de demostración se recortaron de la maqueta incluida en Actividad 2 (figura 7), no certifican ofertas reales; para publicar fuera del curso reemplázalas por material propio con licencia. El proyecto reutiliza la guía verde #236548 / #173F30 y Open Sans (cuando está disponible en el sistema). Se verificaron 39 pantallas y 200 interacciones del prototipo; 13 espacios incorporan fotografías.

## GitHub y colaboración

Crear repositorio vacío privado `agrimarket` en https://github.com/new, sin README inicial, y agregar a los dos compañeros como colaboradores desde Settings → Collaborators. Cada integrante debe iniciar sesión con su **propia cuenta**, no compartir credenciales; revisar su componente, ejecutar pruebas, realizar sus aportes reales y abrir pull requests. Ver `docs/GITHUB.md`. El historial debe distinguir código base asistido y cambios efectivamente revisados o realizados. No se han realizado commits remotos ni creado repositorios desde esta entrega.

## Resultado de carga local
SQLite: 12.010 consultas. 0 errores; p95 catálogo 1.365s y solicitudes 0.406s; 20 usuarios. 500 ofertas. 300s. PostgreSQL pendiente de CI.
