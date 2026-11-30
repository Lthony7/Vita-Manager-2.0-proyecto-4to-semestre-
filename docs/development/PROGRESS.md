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

## Entrega funcional 3 — usuarios, roles y permisos

**Estado:** endpoints y vistas web de administración implementados; validación local parcial completada.

- Se añadió la migración aditiva `20261130_0007`, con permisos del catálogo para gestión de usuarios/roles, clientes, catálogo, inventario, ventas, caja, compras, gastos y reportes. El rol propietario existente recibe todos los permisos sin perder acceso; el alta inicial también asocia los permisos disponibles.
- API tenant scoped bajo `/api/v1/administration`: lista sucursales accesibles, crea usuarios con Argon2, lista y actualiza estado/roles/sucursales de membresías; lista permisos, crea roles personalizados y actualiza permisos.
- Las nuevas cuentas solo aceptan roles de la misma empresa que no sean propietarios y sucursales activas ya autorizadas para el propietario autenticado. Se preservan las membresías propietarias y no se permite auto suspenderse. Emails globales existentes se rechazan con mensaje genérico.
- Las rutas comerciales ahora evalúan permisos por módulo; el backend conserva acceso para owner/administrador. Se mantiene el filtro de empresa/sucursal de cada operación.
- La web añade páginas **Usuarios** y **Roles y permisos**, enlaces según permisos y guardia de ruta. Las páginas usan API real, sin datos simulados.
- Pendiente en esta entrega: invitación por correo/recuperación de contraseña, asignación delegada de sucursales que el actor no tenga, edición de datos de usuario y baja administrativa final.
- Validaciones ejecutadas: Ruff, formato Python, mypy, TypeScript, Prettier, generación SQL offline y upgrade completo de Alembic a `head` sobre SQLite temporal pasaron. `test_authorization.py`: 4 pasaron. Las pruebas HTTP de TestClient no terminaron en el entorno Windows (incluidas pruebas de login existentes); el build Vite no terminó por `EPERM` resolviendo un archivo en `node_modules`. Quedan pendientes CI/Linux y deploy con migración `0007`.

## Entrega funcional 2 — identidad heredada y primeros módulos comerciales

**Estado:** identidad visual recuperada y módulos Clientes, Catálogo, Proveedores, Inventario, Ventas, Facturas/Pagos, Caja, Compras/Cuentas por pagar y Gastos implementados en frontend/API; resumen inicial del dashboard consume datos reales. Las migraciones aditivas están escritas y su aplicación en la base desplegada sigue pendiente.

- Se copiaron el logo y el icono originales a recursos públicos web, sin alterar las imágenes del legado.
- Se reemplazó la portada técnica vacía por un espacio de trabajo que muestra comercio real, conectividad y acceso al módulo disponible.
- Clientes: listado paginado con búsqueda, alta, edición, baja lógica, validación, unicidad de identificación por comercio y aislamiento por la membresía autenticada.
- Categorías y proveedores: alta/listado/edición/baja lógica, validación y aislamiento de empresa.
- Productos: alta/listado/edición/baja lógica, SKU único por empresa, categoría y proveedor validados en el tenant, importes decimales `NUMERIC(12,2)`.
- Inventario: kardex firmado por producto, sucursal y operador; API serializa cambios por producto, limita sucursales autorizadas y rechaza salidas que producen stock negativo.
- La API rechaza acceso a clientes de otro comercio; no recibe `company_id` como autorización.
- La web incluye catálogo con búsqueda, existencias, alertas de stock mínimo, CRUD, entradas/salidas y consulta del kardex.
- La web funciona en escritorio/tablet/móvil; la aplicación Flutter sigue fuera de esta fase.
- Ventas: factura por comercio/sucursal, líneas con snapshots, bloqueo de productos, stock validado y movimiento de salida en transacción; claves de idempotencia.
- Pagos: abonos parciales, saldo pendiente, enlace de ingreso/egreso a caja y cierre con cálculo de efectivo esperado.
- Compras: documento por proveedor/sucursal, entrada de inventario en kardex, costo actualizado, pagos parciales e idempotencia.
- Gastos: categoría, descripción, valor `NUMERIC`, método, referencia de comprobante opcional, vínculo a caja, y reintentos idempotentes.
- Dashboard: ventas del día/mes, cuentas pendientes, stock bajo y clientes activos calculados en backend desde el tenant y sucursales permitidas.
- Pruebas a la fecha: 26 aprobadas y 1 omitida (PostgreSQL de integración sin `TEST_DATABASE_URL`); Ruff, mypy, SQL offline Alembic, typecheck, formato y build web pasan.
- Diagnóstico de despliegue: Alembic serializaba la URL de SQLAlchemy con `str(url)`, que sustituye la contraseña por `***`; así el arranque rechazaba cualquier clave aunque Render tuviera una nueva. Se corrigió el renderizado interno y se añadió compatibilidad Psycopg con Transaction pooler; falta confirmar el siguiente despliegue y `alembic current` en producción.
- Pendiente de ejecutar `alembic upgrade head` en Render/Supabase; el código nuevo no debe usarse en producción antes de aplicar y verificar las revisiones 0002–0005.
- Próximas fases: anulaciones compensatorias, administración continua de usuarios/roles, reportes ampliados y planes/suscripciones.
