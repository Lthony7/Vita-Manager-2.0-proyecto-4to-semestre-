# Progreso de desarrollo

## Fase 1 — fundamentos técnicos

**Estado:** fundamentos implementados y validaciones locales completadas.

### Incluido

- Estructura nueva backend/frontend/database/infrastructure/scripts/docs conservando la raíz heredada.
- FastAPI con OpenAPI, liveness/readiness, handler de errores y logging HTTP sin credenciales.
- Settings por entorno; engine y sesiones SQLAlchemy 2; Psycopg 3.
- Base multiempresa: empresas, sucursales, usuarios, membresías, roles, permisos y asignaciones, con FKs compuestas para evitar relaciones cross-tenant entre membresías/roles/sucursales.
- Hash y verificación Argon2id; creación/validación JWT; login de identidad con selección validada de membership; contexto tenant desde base de datos; dependencia de permisos.
- Migración Alembic inicial.
- Vue 3 + TypeScript responsive; Router, Pinia, cliente API fetch y comprobación real de readiness. No hay datos comerciales de muestra ni funciones comerciales.
- Compose con un único servicio PostgreSQL.
- Pytest: conexión SQLite de sesión, endpoints OpenAPI, hash/token, errores de autenticación, selección de membresía, tenant header spoofing, contexto/permisos; integración PostgreSQL opcional.
- Documentación vigente y versiones fijadas.

### Validación ejecutada

- `backend/.venv/Scripts/python.exe -m pytest -q`: **14 passed, 1 skipped**. La prueba omitida solicita `TEST_DATABASE_URL` para PostgreSQL real; hay una advertencia de deprecación de Starlette sobre su TestClient/httpx.
- `backend/.venv/Scripts/python.exe -m ruff check .`: pasó.
- `backend/.venv/Scripts/python.exe -m ruff format --check .`: pasó (32 archivos).
- `backend/.venv/Scripts/python.exe -m mypy app`: pasó (26 archivos).
- `frontend/npm run build`: typecheck y build Vite pasaron.
- `frontend/npm run format:check`: pasó.
- La revisión `20261128_0001` se aplicó a Supabase producción (`qtmgztvzczenzzwfdyge`); una consulta de solo lectura confirmó `alembic_version` y las nueve tablas multiempresa.

La conexión directa de FastAPI a Supabase sigue pendiente porque falta configurar `DATABASE_URL` con la contraseña de PostgreSQL. Docker no se verificó en esta sesión.

### Limitaciones conocidas

- Las tablas Supabase se verificaron en remoto; la conexión desde FastAPI y la prueba PostgreSQL de integración siguen pendientes de `DATABASE_URL`.
- Login web contra la API, selección de membresía, perfil tenant y cierre de sesión local están implementados. La sesión usa memoria de pestaña.
- No se implementaron alta/administración de empresas, usuarios y roles ni seed de permisos; el login requiere identidades provisionadas fuera de la aplicación.
- No hay módulos comerciales ni mobile.
- No hay RLS, rate limit, MFA, refresh tokens, auditoría persistente o preparación para producción.
- Las instrucciones anteriores sobre React/Expo quedan reemplazadas por Vue web y Flutter posterior; los documentos históricos del legado se conservan.

## Entrega funcional 1 — autenticación web

**Estado:** autenticación API y flujo de acceso web implementados; gestión de usuarios pendiente.

- Formulario de inicio de sesión conectado a `POST /api/v1/auth/token`.
- Selección de comercio cuando la cuenta cuenta con varias membresías; el servidor vuelve a validar contraseña y pertenencia.
- Perfil autenticado mediante `GET /api/v1/auth/me`; cabecera muestra comercio y usuario del contexto del servidor.
- Navegación protegida y salida local. JWT solo en memoria; al recargar es necesario autenticarse otra vez.
- Errores de API se muestran en el formulario, con estado de carga.
- Pruebas API: 14 pasaron; una integración de PostgreSQL quedó omitida por falta de `TEST_DATABASE_URL`.
- Ruff, formato, mypy, typecheck/build web pasaron.

**Identidad y usuarios:** implementado el aprovisionamiento inicial protegido de una empresa/sucursal y tres propietarios, solo cuando la base no contiene usuarios y con `INITIAL_ADMIN_SETUP_KEY` temporal. Sigue pendiente la administración continua de usuarios, roles y permisos desde el panel, recuperación de credenciales y política de sesión web. Los permisos/roles y la membresía de empresa ya están en el modelo base, pero todavía no hay panel para gestionarlos.

## Entrega documental — documentación automática y académica

**Estado:** entregables documentales y flujo de calidad implementados.

- Organizados los 13 documentos técnicos/académicos, expediente para tutores, resumen ejecutivo, guía de exposición e índice general.
- `scripts/generate_docs.py` lee manifiestos Python/Node, lockfile web, requirements del legado, rutas FastAPI, modelos SQLAlchemy, revisiones Alembic, árbol y changelog.
- Solo actualiza secciones delimitadas por marcadores; `--check` valida sincronización e ignora la fecha de generación.
- `.github/workflows/quality-docs.yml` ejecuta las verificaciones en `main`/pull requests.
- Ejecución registrada el 2026-11-28: Pytest **14 passed, 1 skipped**, cobertura **77%**; Ruff, Ruff format, mypy, build web y Prettier pasaron. PostgreSQL real omitido por no existir `TEST_DATABASE_URL`; Starlette TestClient emitió una advertencia de deprecación.
- El generador y el paso `--check` pasaron en el entorno local. El workflow GitHub aún no se ha ejecutado en el repositorio remoto.

**Pendiente académico:** completar institución, asignatura, equipo, tutor, calendario y validación del problema con usuarios. Se identifican como **PENDIENTE DE DEFINIR** en el expediente, sin datos institucionales inventados.
