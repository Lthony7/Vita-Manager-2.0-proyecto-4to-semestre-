# Manual técnico

## Requisitos

- Python 3.12 o posterior según `backend/pyproject.toml`.
- Node.js `>=22.12.0` y npm.
- PostgreSQL compatible con la imagen de `infrastructure/compose.yaml` para readiness y persistencia.
- Docker Compose es opción local; no es requisito para build frontend o pruebas SQLite.

## Instalación local (PowerShell)

Desde la raíz del repositorio:

```powershell
Copy-Item .env.example .env
# Editar .env y generar JWT_SECRET_KEY aleatoria (32+ caracteres).
docker compose --env-file .env -f infrastructure/compose.yaml up -d db
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

En una segunda terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Web local: `http://127.0.0.1:5173`; API: `http://127.0.0.1:8000`; OpenAPI: `/docs`. Readiness requiere base configurada. El esquema no crea empresa ni usuario inicial automáticamente.

## Operación y mantenimiento

- Revisar cambios Alembic antes de aplicarlos; respaldar datos y confirmar destino.
- No usar credenciales de ejemplo en entornos accesibles por red.
- Ejecutar generación documental y controles indicados en `docs/09_PRUEBAS/PRUEBAS.md`.
- No ejecutar scripts SQL del legado contra la nueva base.
- Para recuperación, restauración, copias y observabilidad productiva: **PENDIENTE DE DEFINIR**; no hay procedimiento probado aún.
