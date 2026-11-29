# Inventario de tecnologías

La tabla siguiente se genera desde manifiestos y lockfiles del checkout. Las restricciones del manifiesto, versiones resueltas y versiones del runtime son conceptos distintos; no se sustituye una por otra.

<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-11-28T22:43:31-05:00** · Fuentes: `backend/pyproject.toml`, `frontend/package.json`, `frontend/package-lock.json`, `infrastructure/compose.yaml`.

| Componente/dependencia | Versión declarada o bloqueada | Fuente |
|---|---|---|
| Python | `>=3.12` | `backend/pyproject.toml` |
| Vita Manager API | `0.1.0` | `backend/pyproject.toml` |
| fastapi | `==0.141.1` | `backend/pyproject.toml` |
| uvicorn[standard] | `==0.41.0` | `backend/pyproject.toml` |
| sqlalchemy | `==2.0.58` | `backend/pyproject.toml` |
| alembic | `==1.20.1` | `backend/pyproject.toml` |
| pydantic | `==2.14.4` | `backend/pyproject.toml` |
| pydantic-settings | `==2.15.0` | `backend/pyproject.toml` |
| email-validator | `>=2.2,<3` | `backend/pyproject.toml` |
| psycopg[binary] | `==3.3.9` | `backend/pyproject.toml` |
| argon2-cffi | `==25.1.0` | `backend/pyproject.toml` |
| PyJWT | `==2.10.1` | `backend/pyproject.toml` |
| httpx | `>=0.28,<1` | `backend/pyproject.toml` |
| mypy | `>=1.19,<2` | `backend/pyproject.toml` |
| pytest | `>=9,<10` | `backend/pyproject.toml` |
| pytest-cov | `>=7,<8` | `backend/pyproject.toml` |
| ruff | `>=0.14,<1` | `backend/pyproject.toml` |
| Legado · psycopg2-binary | `>=2.9.0` | `requirements.txt (aplicación Tkinter)` |
| Legado · Pillow | `>=10.0.0` | `requirements.txt (aplicación Tkinter)` |
| Legado · reportlab | `>=4.0.0` | `requirements.txt (aplicación Tkinter)` |
| Legado · openpyxl | `>=3.1.0` | `requirements.txt (aplicación Tkinter)` |
| Legado · matplotlib | `>=3.7.0` | `requirements.txt (aplicación Tkinter)` |
| pinia | `4.1.0` | `package.json (4.1.0) / package-lock.json` |
| vue | `3.5.46` | `package.json (3.5.46) / package-lock.json` |
| vue-router | `5.5.3` | `package.json (5.5.3) / package-lock.json` |
| @vitejs/plugin-vue | `6.0.11` | `package.json (6.0.11) / package-lock.json` |
| prettier | `3.7.4` | `package.json (3.7.4) / package-lock.json` |
| typescript | `5.9.3` | `package.json (5.9.3) / package-lock.json` |
| vite | `8.4.0` | `package.json (8.4.0) / package-lock.json` |
| vue-tsc | `3.3.14` | `package.json (3.3.14) / package-lock.json` |
| PostgreSQL | `17-alpine (imagen Compose)` | `infrastructure/compose.yaml` |
| Docker Compose | `servicio db declarado` | `infrastructure/compose.yaml` |
<!-- END GENERATED CONTENT -->

## Notas de interpretación

- Los paquetes Python provienen de `backend/pyproject.toml`; una restricción de rango no garantiza una versión instalada idéntica.
- Las dependencias web resueltas se leen desde `frontend/package-lock.json`.
- La presencia de configuración Compose no demuestra que Docker o PostgreSQL estén operativos.
- `requirements.txt` de la raíz corresponde a la aplicación heredada y se mantiene separado de la API nueva.
