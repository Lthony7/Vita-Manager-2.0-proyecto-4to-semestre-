# Desarrollo local

## Versiones elegidas

Python `>=3.12` (el entorno inspeccionado cuenta con Python 3.14; se deja 3.12 como base ampliamente compatible). Las dependencias directas del backend quedan fijadas en `backend/pyproject.toml`; el frontend fija las directas en `frontend/package.json` y resuelve el árbol transitivo en `package-lock.json`.

Backend base: FastAPI 0.141.1, SQLAlchemy 2.0.58, Alembic 1.20.1, Pydantic 2.14.4 + pydantic-settings 2.15.0, Psycopg 3.3.9, argon2-cffi 25.1.0 y PyJWT 2.10.1. Desarrollo: Pytest, Ruff y mypy.

Web base: Vue 3.5.46, Vue Router 5.5.3, Pinia 4.1.0, Vite 8.4.0, plugin Vue 6.0.11, TypeScript 5.9.3, vue-tsc 3.3.14 y Prettier 3.7.4. Requiere Node `>=22.12` (entorno inspeccionado: Node 24.21.0; npm 11.19.0).

Versiones escogidas por rangos de compatibilidad y releases estables consultadas el 2026-11-28. Consultar la documentación oficial al actualizar: [FastAPI](https://fastapi.tiangolo.com/release-notes/), [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/), [Alembic](https://alembic.sqlalchemy.org/en/latest/), [Pydantic Settings](https://pydantic.dev/docs/validation/latest/concepts/pydantic_settings/), [Vue](https://vuejs.org/about/releases), [Vite](https://vite.dev/guide/) y [Psycopg 3](https://www.psycopg.org/psycopg3/docs/).

## Configuración inicial (PowerShell)

```powershell
Copy-Item .env.example .env
# Edita .env: define JWT_SECRET_KEY aleatoria y cambia los valores de desarrollo si corresponde.
docker compose --env-file .env -f infrastructure/compose.yaml up -d db

cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -e ".[dev]"
alembic upgrade head
uvicorn app.main:app --reload
```

Otra terminal:

```powershell
cd frontend
npm ci
npm run dev
```

Vite sirve en `http://127.0.0.1:5173` y proxy `/api` a `http://127.0.0.1:8000`. Se pueden iniciar API/web sin Docker para revisar shell/liveness; readiness requiere PostgreSQL.

## Verificaciones

Desde `backend/`:

```powershell
pytest
pytest --cov=app --cov-report=term-missing
ruff check .
ruff format --check .
mypy app
```

La prueba PostgreSQL real se omite a menos que `TEST_DATABASE_URL` apunte a una base de prueba desechable. El resto usa SQLite aislada en memoria.

Desde `frontend/`:

```powershell
npm run typecheck
npm run build
npm run format:check
```

## Migraciones

Las migraciones operativas son solo de backend nuevo y jamás alteran automáticamente el esquema legado. Revisar una revisión autogenerada antes de aplicarla. El downgrade de la migración inicial elimina todo su esquema de identidad; no ejecutarlo sobre datos a conservar.

La configuración interna de Alembic debe renderizar `DATABASE_URL` con la contraseña sin ocultar, escapando `%` para ConfigParser; SQLAlchemy oculta contraseñas al convertir un objeto `URL` con `str(url)`. Este valor se mantiene solo en memoria y nunca debe registrarse. Para Supabase Transaction pooler (`*.pooler.supabase.com:6543`), el backend usa `NullPool` y `prepare_threshold=None` con Psycopg 3.

## Estado y límites

El encabezado usa `position: sticky` y `top: 0`: permanece visible al desplazar el contenido sin superponer su altura inicial. En móvil se fija cuando llega al borde superior tras la navegación. Su nivel de apilamiento es 3, inferior a los modales (5), y usa la superficie opaca de la paleta. Verificar manualmente el desplazamiento en escritorio y móvil y la apertura de formularios sobre el encabezado.

Validación del ajuste del encabezado: `npm.cmd run build` (TypeScript y Vite, 70 módulos) y `npm.cmd run format:check` completados. El primer build dentro del aislamiento falló con `EPERM`; la misma compilación fuera del aislamiento pasó. La comprobación visual del desplazamiento en el sitio publicado queda pendiente.

Identidad visual: el nombre vigente es TraceFlow. El SVG de marca está en `frontend/public/brand/traceflow-logo.svg`; el favicon, acceso, alta inicial, navegación y página de inicio usan el mismo activo. El logo se muestra sin panel blanco y la barra lateral usa una superficie clara para mantener legible la marca. La paleta oficial se define como variables `--tf-*` al inicio de `frontend/src/styles.css`: azul marino `#082b45`, azules `#0753ad`/`#0878c5`, turquesas `#009e83`/`#17a88f`, superficies claras y colores semánticos de estado. Las nuevas vistas deben consumir esos tokens y evitar colores hexadecimales locales para mantener contraste y consistencia. El esquema SQL heredado y los dominios asignados por Render se conservan como identificadores técnicos para no romper la base existente ni las direcciones públicas.

La web incluye login real contra la API con elección de membresía y cierre de sesión local. La web y la API están publicadas en Render; los detalles reproducibles están en [la guía de despliegue](../deployment/RENDER.md). La API de producción informa disponibilidad y conexión con PostgreSQL en Supabase. Se agregó un aprovisionamiento inicial de un solo uso para una empresa y exactamente tres propietarios; requiere configurar temporalmente `INITIAL_ADMIN_SETUP_KEY`. No hay todavía administración continua de empresas/usuarios ni gestión de roles desde la web. El JWT se mantiene solo en memoria, por lo que recargar requiere iniciar sesión de nuevo.

Las entregas comerciales web incluyen Clientes, Proveedores, Categorías, Productos, kardex, ventas/facturas, pagos, caja, compras/cuentas por pagar, gastos clasificados y resumen de dashboard con aislamiento tenant/sucursal, idempotencia, transacciones y valores `NUMERIC`. La identidad TraceFlow se aplica a la interfaz responsive de escritorio/tablet/móvil. Flutter sigue siendo posterior, por lo que hoy la parte multiplataforma es la web responsive. La entrega actual añade administración continua de usuarios, roles y permisos de módulos, incluida la migración Alembic `20261130_0007`. La migración `20261130_0008` actualiza la identidad comercial inicial a TraceFlow y se aplica durante el despliegue backend. Siguen pendientes administración de empresas/sucursales (alta y edición), invitaciones y recuperación de credenciales, anulaciones compensatorias, reportes ampliados, planes/suscripciones, refresh token, rate limiting, auditoría persistente y controles PostgreSQL RLS. La guía de despliegue registra el nivel de migración verificado en producción; actualizarlo luego de aplicar esta revisión.

Verificación de la entrega previa: backend **26 passed, 1 skipped**, Ruff y formato limpios, mypy sin errores; el skip corresponde a PostgreSQL real sin `TEST_DATABASE_URL`. Frontend previo: typecheck, Prettier y build completados. En la entrega 3, Ruff/formato/mypy, TypeScript/Prettier y Alembic hasta `20261130_0007` sobre SQLite temporal pasaron; 4 pruebas de autorización pasaron. La suite HTTP se quedó esperando en TestClient en Windows y Vite build fue bloqueado por EPERM en `node_modules`; se requiere repetir en CI/Linux. La migración `0007` está en el repositorio y falta su despliegue en Render/Supabase.
