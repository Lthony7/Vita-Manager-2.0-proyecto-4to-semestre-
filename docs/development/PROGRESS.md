# Progreso de desarrollo

## Separación aplicada en Supabase — 2026-12-04

Con autorización expresa, se ejecutó el procedimiento protegido de separación tras un ensayo transaccional con rollback. Supabase confirmó el negocio heredado TraceFlow suspendido, el minimarket activo, tres administradores globales activos y cuatro roles comerciales en el minimarket. No se borraron documentos ni datos históricos. La plantilla del rol Administrador dejó de requerir `company:read`, que no existe en el catálogo migrado. Tres pruebas dirigidas, Ruff, formato y mypy pasaron; Render publicó `cd5d272` y la API respondió `ready` con base conectada y esquema actual. Falta comprobar el acceso de las cuentas fundadoras en navegador con sus credenciales individuales.

## Roles por negocio y latencia de Supabase — 2026-12-04

Se corrigió el rol Administrador para que gestione empleados y roles y conserve acceso total comercial; los roles Vendedor y Bodega separan lectura y cambios de inventario. El editor agrupa permisos por módulo, permite adaptar plantillas comerciales y crear roles propios, y evita dependencias incompletas. Usuarios permite reasignar roles y sucursales existentes. La revisión local `20261204_0018` añade lectura independiente de clientes e inventario. El motor reutiliza un pool pequeño de conexiones al pooler de Supabase para reducir el costo de conexión en solicitudes sucesivas. Siete pruebas aisladas, Ruff, mypy y compilación Vue aprobadas; la suite completa se bloqueó en `TestClient` en Windows. La publicación se registrará al cerrar esta entrega.

## Identidad de plataforma y negocios — 2026-12-04

El flujo inicial de una instalación vacía quedó separado: crea tres administradores globales y ninguna empresa. El registro de Negocios permite que un administrador global cree cada PYME con propietario y sucursal; cada negocio nuevo recibe roles comerciales iniciales. El acceso de plataforma conserva JWT y permisos independientes del ERP comercial. En bases existentes, el acceso global de fundadores requiere otorgamiento explícito y auditado; el tenant heredado llamado TraceFlow no se borra automáticamente porque contiene datos. La verificación y el estado de publicación se registran al cerrar esta entrega.

Verificación local: 3 pruebas directas aprobadas (alta inicial, plantillas de roles y creación de negocio), Ruff, formato y mypy de archivos Python afectados, TypeScript, compilación Vite con cargador nativo y Prettier aprobados. La suite HTTP iniciada no concluyó porque `TestClient` se detuvo en este Windows. Supabase confirmó dos empresas, tres propietarios comunes, ausencia de acceso global y ausencia de ventas/compras/movimientos en el registro heredado; el procedimiento completo pasó con rollback. La aplicación persistente en Supabase fue rechazada por la revisión automática de permisos; no hay cambios de datos ni publicación de esta entrega.

## Minimarket de demostración en Supabase — 2026-12-04

La base remota ya estaba en la revisión Alembic `20261204_0017`. Se aplicó el insert de [database/demo](../../database/demo/README.md) tras una prueba transaccional con rollback. Se verificaron una empresa nueva con sucursal, los tres propietarios de la empresa original, 10 categorías, 5 proveedores, 20 clientes, 80 productos y 72 entradas iniciales de kardex. Stock: 56 disponibles, 16 bajos y 8 agotados. La API de Render siguió respondiendo `ready` con base conectada y esquema actual. Los registros de ventas y compras no se inventaron; sus reportes permanecen en cero hasta operaciones reales. Las secciones siguientes conservan los resultados históricos de otras entregas.

## Navegación comercial — 2026-12-04

La administración global se oculta de la web mientras se prioriza el ERP del comercio. El acceso a `/plataforma` redirige al login comercial; se conservan el código y las protecciones API para retomarlos al final.

## Panel operativo local — 2026-12-04

Home incorpora series reales de 7/30 días, margen bruto con costo desconocido explícito, indicadores, alertas de stock por sucursal y enlaces al producto/kardex. El mínimo sugerido para productos nuevos en el formulario es 10; no se modifican mínimos previos. Prueba directa del servicio con SQLite comprobó aislamiento de sucursal, conteos y cálculo/desconocimiento del margen. TypeScript, compilación web y formato aprobados. Sin migración ni despliegue; validación visual autenticada y PostgreSQL siguen pendientes.

Estado local más reciente: [fase 4 completa: administración SaaS](FASE_4_SAAS.md), sobre la [consolidación comercial de fase 3](FASE_3_CONSOLIDACION.md). Sin despliegue. Las secciones siguientes conservan el historial de cada entrega.

Cierre automatizado actual: **129 pruebas SQLite aprobadas, 8 omitidas**, cobertura 89 %; Ruff, formato, mypy (91 fuentes), TypeScript/Vite y Prettier aprobados. Las omitidas son comprobaciones específicas PostgreSQL por no existir `TEST_DATABASE_URL` ni Docker en este entorno. La migración local llega a `20261130_0016`. La suite PostgreSQL/CI, la verificación responsive en navegador y el ensayo con copia controlada de producción siguen pendientes. Los grupos 1–7 de fase 4 están implementados localmente.

## Fase 4 — cierre SaaS (local)

**Estado:** grupos 1–7 implementados y verificados localmente. Sin migraciones ni publicación en producción.

- Grupo 2: API global de empresas, sucursales y membresías con propietario, RUC único, suspensión conservadora y auditoría.
- Grupo 3: planes globales y versiones inmutables con precio `NUMERIC`, periodicidad, límites y funcionalidades; migración `20261130_0016`.
- Grupo 4: suscripción por empresa, periodos administrativos, renovación, cancelación al vencimiento/inmediata, reactivación y bloqueo por vencimiento; sin pasarela de pago.
- Grupo 5: límites efectivos de usuarios/sucursales/productos activos y módulos habilitados; `409 plan_limit_reached`, `403 module_not_in_plan` y `403 subscription_inactive`. Empresas sin suscripción conservan acceso completo heredado.
- Grupo 6: vistas globales de planes y suscripciones, ficha de empresa con plan, tarjeta de suscripción en el inicio, navegación filtrada por funcionalidades y corrección del enlace de suscripciones.
- Grupo 7: 8 pruebas nuevas de suscripciones y regresión completa; Ruff/formato/mypy, TypeScript/build/Prettier y migración SQLite hasta `0016` aprobados.
- Pendiente: suite PostgreSQL/CI, navegador responsive, respaldo y `alembic upgrade head` verificado en producción. Detalle en [FASE_4_SAAS.md](FASE_4_SAAS.md).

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


## Cierre de fase 2 — estabilización y seguridad (30 de noviembre de 2026)

**Estado:** implementación y verificación locales terminadas. Sin cambios en producción, sin push ni despliegue. El legado permanece intacto.

- PostgreSQL 18 temporal: **72 pruebas aprobadas, ninguna omitida**, cobertura **83%**. Incluye migraciones reales hasta `20261130_0009`, comparación sin diferencias de modelos/esquema, aislamiento de empresa/sucursal y concurrencia de ventas/pagos.
- SQLite: **67 aprobadas, 5 omitidas**, correspondientes a comprobaciones específicas PostgreSQL.
- Ruff, formato Python, mypy (54 archivos), TypeScript, Vite y Prettier: aprobados. `git diff --check`: sin errores de espacios.
- npm audit de dependencias de producción: cero vulnerabilidades reportadas. Consistencia de 46 distribuciones Python comprobada mediante metadatos; pip no está disponible en el entorno virtual.
- Docker: YAML revisado; ejecución no verificada porque no está instalado. CI PostgreSQL 17 configurado, no ejecutado en remoto.
- Una advertencia de deprecación Starlette/httpx, sin fallos de pruebas.
- Riesgo histórico: contraseña literal del legado en commit `29910ee`; confirmar rotación si sigue vigente. No se muestra el valor ni se reescribe historial.
- El despliegue futuro requiere respaldo, revisión del esquema remoto, migración `0009` y coordinación API/frontend. JWT requiere audiencia; las sesiones antiguas deben iniciar sesión de nuevo. Inventario manual requiere `Idempotency-Key`.

Detalle de decisiones, alcance y limitaciones: [FASE_2_ESTABILIZACION.md](FASE_2_ESTABILIZACION.md). Evidencia ejecutada: [verification.json](../_generated/verification.json). Las secciones anteriores describen entregas históricas, no el estado actual de producción.


## Fase 3 — grupo 1: clientes y proveedores

Registro, edición y bajas existentes conservados. Añadidos filtros activo/inactivo/todos, reactivación, proveedores paginados y consultas del historial comercial por sucursales autorizadas. El componente de historial permite consultar documentos, saldos y detalle. Auditoría persistente de altas, cambios de campos y estados en la misma transacción, sin copiar datos personales ni credenciales. Los sucesos previos no se inventan. Migración local `20261130_0010`.

Verificación del grupo: 11 pruebas PostgreSQL aprobadas (incluye aislamiento, estados, historial y coherencia Alembic/modelos), mypy aprobado, TypeScript/build aprobado. La validación visual de navegador sigue pendiente. Sin despliegue. Los demás grupos de fase 3 continúan pendientes hasta su entrega específica.

## Fase 3 — grupo 2: catálogo

Implementados y verificados localmente: duplicados normalizados por empresa, estados/reactivación, auditoría de precios/costos del catálogo, bloqueo del cambio de unidad con historial y permiso independiente `catalog:read`. Selectores sin truncamiento en la primera página. 11 pruebas PostgreSQL aprobadas, build web aprobado; validación visual pendiente. Revisión `20261130_0011` no aplicada a producción. Cantidades fraccionarias y valoración se reservan al grupo de inventario.
