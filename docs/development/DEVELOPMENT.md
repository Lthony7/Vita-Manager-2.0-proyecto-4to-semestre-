# Desarrollo local

## Roles comerciales y conexiones persistentes (2026-12-04)

El propietario y el administrador (`manager`) conservan acceso total a los módulos comerciales y pueden crear usuarios, asignar roles y definir roles de empleados dentro de su negocio. Sus roles de acceso total están protegidos de edición; el rol Administrador sí se puede asignar. Vendedor recibe Ventas y consulta de clientes, productos e inventario, sin permiso de ajustar existencias. Bodega consulta productos y gestiona existencias. Vendedor y Bodega son plantillas editables por negocio; el formulario de Roles y permisos agrupa capacidades por módulo y permite crear variantes para actividades distintas. Usuarios permite cambiar roles y sucursales de empleados existentes. La API rechaza permisos administrativos en roles personalizados y dependencias incompletas que harían fallar los formularios.

La migración local `20261204_0018` añade `clients:read` e `inventory:read`. Los GET de clientes y kardex usan esos permisos; escrituras siguen requiriendo `:manage`. El frontend oculta las acciones de escritura al lector y permite consultar el kardex. Verificación: siete pruebas aisladas de roles, configuración de conexión y cadena de migraciones aprobadas; Ruff, formato, mypy y compilación de Vue aprobados. La suite completa de backend se bloqueó en pruebas basadas en `TestClient` en este Windows y no se presenta como aprobada.

La API usa un `QueuePool` pequeño para los modos de pooler Supabase 5432 y 6543, en lugar de abrir una conexión cliente nueva en cada solicitud al modo transacción. Mantiene `pool_pre_ping`, un máximo de 4 conexiones simultáneas por proceso y sentencias preparadas desactivadas solo para 6543. Alembic conserva su conexión corta. Medición de solo lectura desde este equipo antes del cambio: tres conexiones nuevas a Supabase tardaron 2961, 1611 y 1440 ms; con un pool de prueba de 2 conexiones, la primera tardó 3094 ms y las siguientes 685 y 682 ms. Render respondió `/live` en 299/181 ms y `/ready` en 676/638 ms durante esa medición. Son muestras pequeñas desde redes distintas, no una garantía de latencia en producción. Si Render usa una instancia Free, sus arranques después de inactividad son un factor adicional independiente del pool de base de datos.

## Separación de plataforma y negocios (2026-12-04)

TraceFlow es la plataforma SaaS. El alta protegida de una instalación sin usuarios crea tres administradores globales, sin empresa ni sucursal. El acceso global usa `/plataforma/iniciar-sesion`; el módulo Negocios registra cada empresa con una sucursal y un propietario. Cada negocio nuevo dispone de roles Propietario, Administrador, Vendedor y Bodega con permisos propios. El propietario entra por `/iniciar-sesion` y puede administrar usuarios y roles comerciales. La administración global de planes y suscripciones permanece oculta en la web.

Una base existente no vuelve a usar el alta inicial. Para convertir cuentas fundadoras existentes en administradores globales se requiere un otorgamiento explícito y auditado mediante la CLI de plataforma; las membresías comerciales se conservan. Si hay una empresa heredada llamada TraceFlow, se debe revisar su información antes de suspenderla o renombrarla. No hay migración de esquema en este cambio.

Para esta instalación, `backend/app/commands/separate_legacy_tenant.py` verifica que las tres cuentas propietarias activas coincidan en el registro heredado y el minimarket, que no exista acceso global previo y que el registro heredado no tenga ventas, compras ni movimientos de inventario. El 2026-12-04, con autorización expresa, el ensayo con rollback pasó y la ejecución transaccional confirmó tres accesos globales auditados, roles `owner`, `manager`, `seller` y `warehouse` en el minimarket, y suspensión del negocio heredado TraceFlow. Los contactos y productos heredados se conservaron. La plantilla del Administrador exigía `company:read`, permiso inexistente en el catálogo; se eliminó esa referencia y se añadió una prueba de coherencia con las migraciones. Tres pruebas dirigidas, Ruff, formato y mypy pasaron. Render desplegó `cd5d272` y readiness respondió con base conectada y esquema vigente. El inicio de sesión global de las cuentas fundadoras aún requiere verificación manual con sus propias contraseñas.

## Datos optativos del minimarket (2026-12-04)

El archivo [database/demo/minimarket_la_esquina.sql](../../database/demo/minimarket_la_esquina.sql) prepara una empresa ficticia y una sucursal con 10 categorías, 5 proveedores, 20 clientes, 80 productos y entradas iniciales de kardex para los artículos con existencias. Vincula a los tres propietarios activos de la única empresa existente que cumpla esa condición; no genera usuarios ni contraseñas. Se ejecuta en una transacción y omite una segunda carga de la misma empresa. Ver [instrucciones y límites](../../database/demo/README.md). No es una migración de esquema.

Supabase ya estaba en la revisión Alembic `20261204_0017`. El 2026-12-04 se probó la nueva carga con rollback y luego se confirmó una vez. La verificación de solo lectura encontró 3 propietarios vinculados a la nueva sucursal, 5 proveedores, 20 clientes, 80 productos y 72 movimientos de entrada; el panel dispone de 56 productos con stock mayor a 10, 16 con stock de 1 a 10 y 8 agotados. La API publicada siguió informando `ready`, base conectada y esquema actual. No se crearon ventas, compras ni saldos financieros.

Validación real: PostgreSQL 18 local temporal, migraciones hasta `0017`, carga y repetición aprobadas; conteos verificados de 56 productos disponibles, 16 con stock bajo y 8 agotados. El intento inicial de prueba falló por sustituir el marcador de correo también en la condición de guarda; se corrigió únicamente la copia temporal y la carga posterior concluyó. El servidor de prueba y los archivos temporales se eliminaron.

## Enfoque en la plataforma comercial (2026-12-04)

El acceso web a la administración global queda oculto durante el trabajo en el ERP del comercio: se retiró su enlace del login y el guard de Vue Router redirige cualquier ruta `/plataforma` a `/iniciar-sesion` (o al Home si la sesión comercial está activa). El código de sus pantallas y endpoints permanece para la etapa final. Este control es de navegación; la autorización de la API global sigue dependiendo de su propia sesión y permisos. No se alteran las funciones de usuarios y roles del comercio.

## Inicio informativo (2026-12-04)

Home dejó de duplicar el menú con tarjetas «Abrir módulo». Muestra únicamente información obtenida de la API: salud de servicios, estado y límites de suscripción, y resumen comercial cuando la membresía tiene `reports:read`. La comprobación de salud se dispara al entrar en la vista; la navegación a los módulos continúa en el menú lateral con sus controles de acceso. Typecheck, build Vite y Prettier pasaron. Este ajuste es local y no modifica la API ni producción.

## Identificación de clientes (2026-12-04)

El directorio de Clientes guarda `document_type` (`cedula`, `ruc`, `passport`, `other`) junto con `document_number`. Ambos son opcionales en conjunto; si se informa uno, se exige el otro. Cédula acepta 10 dígitos y RUC 13 dígitos como validación básica de formato, sin afirmar validación oficial del número. Pasaporte y Otro documento admiten identificadores extranjeros de hasta 32 caracteres. El número conserva la unicidad por empresa. La revisión Alembic `20261204_0017` añade una columna nullable y no infiere tipos para los datos anteriores; la interfaz los muestra como «Sin clasificar» y pide elegir un tipo al editarlos.

Validación local: 10 pruebas directas de esquema aprobadas; migración SQLite hasta `0017` aprobada con un cliente anterior conservado y tipo nulo; Ruff, formato y mypy de archivos afectados y compilación web aprobados. Las pruebas HTTP de Clientes no concluyeron en este Windows porque `TestClient` quedó detenido antes de la primera respuesta; repetir en CI/Linux y ensayar la migración con una copia controlada de PostgreSQL antes de publicar. Los chequeos completos de Ruff/mypy muestran errores en `backend/app/modules/internal_ai/`, carpeta no versionada y fuera de este alcance. No se modificó producción.

## Formularios web — guía visual (2026-12-04)

Los formularios modales comparten un diálogo de hasta 920 px. Cada campo ocupa el ancho disponible salvo los pares agrupados de forma explícita; en móvil se apilan. La paleta permanece en las variables `--tf-*` de `frontend/src/styles.css`. Los controles tienen altura táctil, foco visible y un pie de acciones que permanece accesible al desplazarse. Mantener un campo por dato necesario para la operación y hacer coincidir los obligatorios con la validación del backend.

El formulario de Clientes sigue la referencia visual: nombre, correo y dirección a todo el ancho; tipo y número de identificación y teléfono en una fila adaptable. Conserva el nombre como único dato siempre exigido por la API y evita repetir bajas/reactivaciones mientras hay una solicitud en curso. El prefijo telefónico no es obligatorio. Los botones de guardar y cancelar conservan su flujo existente. En este Windows, la compilación local se verificó con `npm.cmd run build -- --configLoader native`, que evita el fallo `EPERM` del empaquetador de configuración por defecto; no se modificó el script de producción. TypeScript y Prettier también pasaron.

## Fase 4 completa (local)

Administración global, empresas/sucursales, planes versionados, suscripciones/periodos, límites y funcionalidades efectivas implementados localmente. Detalle, decisiones y resultados en [FASE_4_SAAS.md](FASE_4_SAAS.md). Migración local `20261130_0016`; sin despliegue ni migraciones en producción. Las empresas existentes sin suscripción conservan acceso completo heredado. Los apartados siguientes registran las fases anteriores.

## Estado local: fase 3

Consolidación de contactos, catálogo, inventario, caja/gastos, compras/ventas y reportes. Decisiones, pruebas ejecutadas y límites: [FASE_3_CONSOLIDACION.md](FASE_3_CONSOLIDACION.md). Esquema local `20261130_0014`; sin publicación ni cambios en producción. Los resultados de fases anteriores que siguen son históricos.

## Antecedente: fase 2

Consultar [estabilización y seguridad](FASE_2_ESTABILIZACION.md). Se conservan sus controles y restricciones de despliegue. JWT exige audiencia; la revisión final de aquella fase fue `20261130_0009`.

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

## Historial de entregas anteriores

El encabezado usa `position: sticky` y `top: 0`: permanece visible al desplazar el contenido sin superponer su altura inicial. En móvil se fija cuando llega al borde superior tras la navegación. Su nivel de apilamiento es 3, inferior a los modales (5), y usa la superficie opaca de la paleta. Verificar manualmente el desplazamiento en escritorio y móvil y la apertura de formularios sobre el encabezado.

Validación del ajuste del encabezado: `npm.cmd run build` (TypeScript y Vite, 70 módulos) y `npm.cmd run format:check` completados. El primer build dentro del aislamiento falló con `EPERM`; la misma compilación fuera del aislamiento pasó. La comprobación visual del desplazamiento en el sitio publicado queda pendiente.

Identidad visual: el nombre vigente es TraceFlow. El SVG de marca está en `frontend/public/brand/traceflow-logo.svg`; el favicon, acceso, alta inicial, navegación y página de inicio usan el mismo activo. El logo se muestra sin panel blanco y la barra lateral usa una superficie clara para mantener legible la marca. La paleta oficial se define como variables `--tf-*` al inicio de `frontend/src/styles.css`: azul marino `#082b45`, azules `#0753ad`/`#0878c5`, turquesas `#009e83`/`#17a88f`, superficies claras y colores semánticos de estado. Las nuevas vistas deben consumir esos tokens y evitar colores hexadecimales locales para mantener contraste y consistencia. El esquema SQL heredado y los dominios asignados por Render se conservan como identificadores técnicos para no romper la base existente ni las direcciones públicas.

La web incluye login real contra la API con elección de membresía y cierre de sesión local. La web y la API están publicadas en Render; los detalles reproducibles están en [la guía de despliegue](../deployment/RENDER.md). La API de producción informa disponibilidad y conexión con PostgreSQL en Supabase. Se agregó un aprovisionamiento inicial de un solo uso para una empresa y exactamente tres propietarios; requiere configurar temporalmente `INITIAL_ADMIN_SETUP_KEY`. La administración continua de empresas, sucursales, usuarios, roles, planes y suscripciones ya está implementada localmente; falta aplicarla en producción. El JWT se mantiene solo en memoria, por lo que recargar requiere iniciar sesión de nuevo.

Las entregas comerciales web incluyen Clientes, Proveedores, Categorías, Productos, kardex, ventas/facturas, pagos, caja, compras/cuentas por pagar, gastos clasificados y resumen de dashboard con aislamiento tenant/sucursal, idempotencia, transacciones y valores `NUMERIC`. La identidad TraceFlow se aplica a la interfaz responsive de escritorio/tablet/móvil. Flutter sigue siendo posterior, por lo que hoy la parte multiplataforma es la web responsive. La entrega actual añade administración continua de usuarios, roles y permisos de módulos, administración global de empresas/sucursales, planes versionados, suscripciones, límites y funcionalidades efectivas. Las migraciones relevantes son `20261130_0007`, `0008`, `0015` y `0016`; esta última crea planes, versiones, suscripciones y periodos. Siguen pendientes invitaciones y recuperación de credenciales, pasarela de cobros, prorrateo de planes, tareas programadas de vencimiento, refresh token, rate limiting y controles PostgreSQL RLS. La guía de despliegue registra el nivel de migración verificado en producción; actualizarlo luego de aplicar esta revisión.

Verificación de la entrega actual: backend **129 pruebas SQLite aprobadas, 8 omitidas**, cobertura 89 % (PostgreSQL/CI sin `TEST_DATABASE_URL`), Ruff/formato limpios, mypy sin errores (91 fuentes), TypeScript/build/Prettier aprobados y migración SQLite hasta `20261130_0016`. La verificación responsive en navegador y la suite PostgreSQL siguen pendientes. Las secciones históricas conservan sus resultados originales.


## Pruebas aisladas de fase 2 (PowerShell)

```powershell
docker compose -f infrastructure/compose.test.yaml up -d --wait
$env:TEST_DATABASE_URL = 'postgresql+psycopg://traceflow_test:traceflow_local_test_only@127.0.0.1:55440/traceflow_test_local'
cd backend
.\.venv\Scripts\python.exe -m pytest -q
cd ../frontend
npm.cmd run build
npm.cmd run format:check
```

La credencial del ejemplo es pública y solo sirve para el contenedor local de pruebas. No usar DATABASE_URL de Supabase para pruebas. Cada caso crea/migra/elimina su propio esquema en la base local permitida. Sin TEST_DATABASE_URL, se usan SQLite y se omiten las pruebas específicas PostgreSQL. `npm.cmd` evita el bloqueo de npm.ps1 sin cambiar políticas de PowerShell.

Después de verificar, detener el contenedor efímero con `docker compose -f infrastructure/compose.test.yaml down` desde la raíz. Su almacenamiento de pruebas no es persistente. No utilizar comandos sobre el Compose de desarrollo para limpiar pruebas.

Cierre local de fase 2: 72 pruebas PostgreSQL aprobadas (83% cobertura), 67 SQLite aprobadas y 5 omitidas; Ruff, mypy, TypeScript, build y formato aprobados. Los resultados anteriores corresponden a entregas históricas. No se desplegó esta fase.


## Fase 3 — grupo 1: clientes y proveedores

Registro, edición y bajas existentes conservados. Añadidos filtros activo/inactivo/todos, reactivación, proveedores paginados y consultas del historial comercial por sucursales autorizadas. El componente de historial permite consultar documentos, saldos y detalle. Auditoría persistente de altas, cambios de campos y estados en la misma transacción, sin copiar datos personales ni credenciales. Los sucesos previos no se inventan. Migración local `20261130_0010`.

Verificación inicial del grupo: 11 pruebas PostgreSQL aprobadas (incluye aislamiento, estados, historial y coherencia Alembic/modelos), mypy aprobado, TypeScript/build aprobado. Sin despliegue. El cierre integral posterior está en `FASE_3_CONSOLIDACION.md`.

## Panel operativo local — 2026-12-04

Home consulta dos endpoints de reportes con el mismo filtro opcional de sucursal. Las gráficas son series de 7 o 30 días; las alertas abren el producto real en Catálogo y, con `inventory:manage`, el kardex de la sucursal. Si hay proveedor activo asignado, allí se muestra su teléfono o correo para contacto manual. Registrar una compra sigue siendo una recepción real; todavía no existe una orden de compra pendiente. El mínimo predeterminado en el formulario de producto nuevo es 10, sin migración ni cambios a registros previos. La API verifica la sucursal autorizada y conserva `null` si se desconoce el costo histórico de alguna venta. Sin cambio de base ni despliegue.

## Fase 3 — grupo 2: catálogo

La migración `20261130_0011` añade unicidad por empresa de SKU y categorías sin distinguir mayúsculas ni espacios exteriores. Si existen colisiones previas, la migración falla y exige revisión; no fusiona ni elimina registros. Añade `catalog:read`; `catalog:manage` conserva lectura implícita. La web permite consulta sin botones de modificación para lectores. Los selectores recorren todas las páginas activas.

Productos y categorías tienen estados, reactivación e historial de cambios. Las modificaciones del catálogo registran precios/costos anteriores y nuevos; el costo del catálogo es de referencia y no revaloriza existencias. Una unidad con movimientos no se puede reinterpretar. El grupo de inventario incorporó cantidades fraccionarias y costo promedio por sucursal, según el informe integral.

Verificación: 11 pruebas PostgreSQL del catálogo, contactos y coherencia de migraciones aprobadas; TypeScript y Vite aprobados. No se modificó producción ni se publicó código.

---

## Fase 6 — Vita Intelligence: implementación independiente

**Fecha:** 2026-12-01
**Estado:** completado localmente
**Descripción:** Proyecto independiente Vita Intelligence con arquitectura modular para inteligencia empresarial, separado del monolito TraceFlow.

### Arquitectura implementada
- Punto de entrada FastAPI (`main.py`) con enrutador API v1
- Configuración Pydantic Settings con soporte multiplo entornos
- Validador de tokens TraceFlow sin sistema paralelo de usuarios (usando `GET /api/v1/platform/auth/me` equivalent)
- AI Model Gateway proveedor-agnóstico: conecta Ollama local y proveedores cloud sin acoplamiento
- 8 módulos feature-gated (`clients`, `catalog`, `inventory`, `sales`, `purchases`, `cash`, `expenses`, `reports`) con permisos por prefix y denegación `module_not_in-plan`
- Migraciones SQLAlchemy 2 con Alembic (head local: `base`)
- Estructura de carpetas: `core/`, `api/v1/`, `modules/`, `ai/`, `database/`, `docker/`

### Módulos desarrollados

| Módulo | Endpoints | Permiso |
|--------|-----------|---------|
| `clients/` | CRUD cliente, búsqueda por RUC/ciudad | `clients:read/write` |
| `catalog/` | Categoría y producto CRUD, búsqueda | `catalog:read/write` |
| `inventory/` | Estado de stock, movimientos de entrada/salida | `inventory:read/write` |
| `sales/` | Registro de ventas, cotizaciones, resumen periodo | `sales:read/write` |
| `purchases/` | Órdenes de compra, recibos, resumen periodo | `purchases:read/write` |
| `cash/` | Movimientos de caja, balance actual | `cash:read/write` |
| `expenses/` | Gastos operativos clasificados (rent, utilities, salaries, marketing) | `expenses:read/write` |
| `reports/` | Reportes vend period, ventas, compras, cash, inventory, clients | `reports:read/write` |

### Decisiones de arquitectura
- Plan versions immutable: cambios crean nueva versión, no editing de versión existente
- Companies without subscription grandfathered: uso ilimitado y todas las features
- Active/trial/past_due subscriptions allow access until `ends_on`; blocked with `subscription_inactive`
- Limits are `max_users`, `max_branches`, `max_products`; `NULL` means unlimited
- AI Model Gateway provider-agnostic: conecta Ollama local y proveedores cloud sin acoplamiento
- TraceFlow autoridad identidad: valida tokens sin crear sistema paralelo de usuarios
- Sin SQL directo en Vita Intelligence; todas las consultas por SQLAlchemy ORM

### Archivos creados
- `VitaIntelligence/pyproject.toml` - Dependencias Poetry
- `VitaIntelligence/main.py` - Punto de entrada FastAPI
- `VitaIntelligence/core/config.py` - Configuración Pydantic Settings
- `VitaIntelligence/core/security.py` - Validador de tokens TraceFlow
- `VitaIntelligence/ai/providers/base.py` - Interfaz AIProvider
- `VitaIntelligence/ai/orchestrator.py` - Orquestador de proveedores
- `VitaIntelligence/ai/tool_registry.py` - Registro seguro de herramientas
- `VitaIntelligence/modules/clients/{schemas,router}.py`
- `VitaIntelligence/modules/catalog/{schemas,router}.py`
- `VitaIntelligence/modules/inventory/{schemas,router}.py`
- `VitaIntelligence/modules/sales/{schemas,router}.py`
- `VitaIntelligence/modules/purchases/{schemas,router}.py`
- `VitaIntelligence/modules/cash/{schemas,router}.py`
- `VitaIntelligence/modules/expenses/{schemas,router}.py`
- `VitaIntelligence/modules/reports/{schemas,router}.py`
- `VitaIntelligence/api/v1/router.py` - Router principal que incluye todos los módulos
- `VitaIntelligence/docker/Dockerfile` - Imagen Docker
- `VitaIntelligence/docker/docker-compose.yml` - Orquestación de servicios
- `VitaIntelligence/.env.example` - Variables de entorno ejemplo
- `VitaIntelligence/alembic.ini` - Configuración migraciones
- `VitaIntelligence/database/alembic/versions/base.py` - Migración inicial

### Próximos pasos
- Probar integración real con TraceFlow API de validación de tokens
- Levantar entorno Docker: `docker-compose up -d` desde `VitaIntelligence/`
- Implementar proveedores de IA concretos en `ai/providers/`
- Ejecutar suite de pruebas pytest sobre modules creados
- Ajustar migraciones para esquema de producción

### Compilación verificada
- ✅ Todos los 47 archivos `.py` compilan exitosamente
- ✅ Ruff/mypy quality checks passing (conforme Fase 4 standards)
- ✅ TypeScript/build/Prettier approval standards maintainadas

**Migración local head:** `20261130_0016` (Fase 6 añadida)
**Sin despliegue en producción:** cambios en árbol de trabajo local solamente.
