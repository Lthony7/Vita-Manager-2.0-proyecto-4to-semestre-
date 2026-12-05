# Changelog

## Separación de la plataforma aplicada — 2026-12-04

- Con autorización expresa, se suspendió el comercio heredado llamado TraceFlow; sus datos permanecen guardados y deja de figurar entre los comercios activos.
- Se otorgó acceso global auditado a las tres cuentas fundadoras y se prepararon los roles Propietario, Administrador, Vendedor y Bodega en el minimarket.
- Se eliminó de la plantilla Administrador el permiso `company:read`, inexistente en las migraciones. Una prueba compara todos los permisos de las plantillas con el catálogo migrado.

## Permisos comerciales y conexión — 2026-12-04

- El administrador de cada negocio puede gestionar usuarios y roles con acceso comercial completo; su rol protegido es asignable por el propietario o administrador.
- Vendedor consulta clientes, productos e inventario y gestiona ventas; Bodega consulta productos y gestiona movimientos de inventario. Se separaron los permisos `clients:read` e `inventory:read` en la revisión Alembic `20261204_0018`.
- Roles y permisos ahora muestra capacidades agrupadas por módulo y permite adaptar Vendedor/Bodega o crear roles específicos del negocio. Usuarios permite reasignar roles y sucursales de empleados existentes. El backend exige las dependencias necesarias y reserva permisos de administración de personal.
- La API reutiliza un grupo pequeño de conexiones al pooler de Supabase, manteniendo comprobación de conexiones y el modo de sentencias preparadas compatible con el puerto 6543.

## Separación de TraceFlow y negocios — 2026-12-04

- El alta inicial protegida de una instalación vacía crea tres administradores de la plataforma, sin crear una empresa TraceFlow.
- Se habilitó el acceso al registro de Negocios con sesión global independiente; cada negocio nuevo recibe propietario, sucursal y roles iniciales de administrador, vendedor y bodega.
- Los propietarios de negocios conservan una sesión comercial limitada a sus membresías, sucursales y permisos; el acceso global se otorga explícitamente y queda auditado.
- No se incluye migración de esquema ni se eliminan datos del tenant heredado.
- Se añadió un comando de conversión con condiciones estrictas y ejecución reversible por defecto; su ensayo en Supabase con rollback pasó. La aplicación persistente quedó pendiente de autorización y no se publicó esta entrega.

## Minimarket de demostración — 2026-12-04

- Se preparó un SQL optativo y transaccional para una empresa ficticia, una sucursal, 5 proveedores, 20 clientes y 80 productos con costos, precios y existencias iniciales trazadas en kardex. Requiere vincular un usuario activo existente; no crea contraseñas ni datos financieros históricos.
- Los precios son orientativos y las identidades de clientes y proveedores no representan personas o empresas reales.
- Validación en PostgreSQL 18 local temporal: migraciones hasta `0017`, primera y segunda ejecución del seed, 80 productos y 72 entradas de kardex; la segunda carga no duplicó registros. Entorno temporal eliminado.
- Supabase confirmó que Alembic estaba en `20261204_0017`. La versión del seed con acceso para los tres propietarios se probó con rollback y luego se aplicó el 2026-12-04; se verificaron sus 80 productos y 72 entradas de kardex sin modificar la empresa anterior.

## Navegación del comercio — 2026-12-04

- Se ocultó el enlace a la administración global en el acceso y las rutas `/plataforma` redirigen al inicio del comercio. Su implementación se conserva para una fase posterior; la API administrativa mantiene sus controles de autenticación y permisos.

## Panel operativo — 2026-12-04 (local)

- Home muestra indicadores reales, gráficas de ventas netas y margen bruto de 7/30 días, y conteos/alertas de stock verde, amarillo y rojo por sucursal autorizada. Las alertas abren el producto, el kardex cuando hay permiso y el contacto del proveedor asignado.
- El mínimo inicial del formulario para productos nuevos es 10; no se alteraron mínimos ya guardados. `GET /dashboard/overview` y el filtro de sucursal en `GET /dashboard/summary` derivan el comercio y validan la sucursal desde la membresía.
- El margen sin costo histórico se indica como desconocido. No se registran compras ni mensajes automáticos desde Home. Sin migraciones ni despliegue.

## Inicio informativo — 2026-12-04 (local)

- Se retiró de Home el catálogo de enlaces «Tu espacio de trabajo» y su texto de entrega. La navegación permanece en el menú lateral.
- El inicio muestra el estado de servicios, la suscripción y los indicadores autorizados; la comprobación de salud se consulta automáticamente al abrirlo.
- Verificación local: typecheck, build Vite y Prettier aprobados. Sin despliegue.

## Identificación de clientes — 2026-12-04 (local)

- Se añadió el tipo Cédula, RUC, Pasaporte u Otro documento al modelo, API y formulario de Clientes. El número y el tipo se informan juntos; cédula y RUC tienen validación básica de longitud y dígitos.
- La migración aditiva `20261204_0017` conserva los números existentes con tipo nulo, mostrados como «Sin clasificar» hasta su edición. No se ejecutó en producción.
- Verificación: 10 pruebas de esquema aprobadas; migración SQLite hasta `0017`, incluido un cliente anterior, conservó los datos; Ruff/formato/mypy de los archivos afectados y build web aprobados. Las pruebas HTTP de clientes quedaron detenidas en `TestClient` en Windows y requieren repetición en CI/Linux. Los chequeos completos de Ruff/mypy encuentran errores en `backend/app/modules/internal_ai/`, una carpeta no versionada ajena a este cambio.

## Formularios web — 2026-12-04 (local)

- Formularios modales compartidos ampliados hasta 920 px, con controles legibles, foco visible, acciones persistentes y adaptación móvil. Las columnas se usan donde los campos tienen una relación clara.
- Formulario de clientes alineado con la referencia visual: nombre, correo y dirección a todo el ancho; identificación y teléfono en dos columnas. El nombre sigue siendo el único campo obligatorio según la API. El cierre, guardado, reactivación y baja conservan sus acciones reales, con protección frente a operaciones repetidas.
- Se retiró de este archivo una contraseña literal presente en el árbol local. Si esa credencial sigue vigente, debe rotarse; quitarla del archivo no elimina posibles copias del historial.
- Verificación web: TypeScript, Prettier y compilación Vite con `--configLoader native` aprobados. Sin despliegue.

## Fase 4 — acceso global (local, 2026-11-30)

- Sesión y permisos de plataforma separados de las membresías comerciales; administrador y auditor.
- Panel global con empresas, accesos e historial reales; CLI interactiva para aprovisionamiento explícito.
- Revocación por versión, bloqueo temporal de login, protección transaccional del último administrador; migración `0015` sin altas automáticas.
- 17 pruebas específicas y regresión completa de 126 pruebas PostgreSQL aprobadas, cobertura 88 %; análisis, formato y compilación web aprobados. Comprobación local en navegador de administrador, auditor y registro de sesiones. Grupo 1 cerrado; grupos 2–7 pendientes, sin publicación.

## Fase 3 — reportes y consolidación (local, 2026-11-30)

- Nueve reportes comerciales con sucursal/fechas, totales completos, paginación y CSV; permiso `reports:read` y protección frente a fórmulas en textos exportados.
- Cuentas pendientes y márgenes ajustados por devoluciones/reembolsos, costos históricos desconocidos explícitos y límites del día de Ecuador normalizados a UTC.
- Historial/reactivación de clientes conectado en la web; conservación validada de asociaciones inactivas existentes al editar un producto.
- Esquema local `20261130_0014`; documentación técnica actualizada. Resultados integrales y límites en `docs/development/FASE_3_CONSOLIDACION.md`. Sin cambios en producción.
- Validación final: 111 pruebas PostgreSQL aprobadas, cobertura 88 %; SQLite 104 aprobadas y 7 omitidas exclusivas de PostgreSQL; Ruff/formato/mypy, TypeScript/Vite y Prettier aprobados.

## Fase 3 — compras y ventas trazables (local, 2026-11-30)

- Vencimientos, devoluciones parciales, anulaciones compensatorias y reembolsos contra saldo a favor.
- Documentos y pagos originales conservados; saldos actuales coherentes con devoluciones y reembolsos. Migración `0014`.
- 10 pruebas PostgreSQL de devoluciones/historial aprobadas, incluida concurrencia; TypeScript/Vite aprobado. Sin despliegue.

## Fase 3 — trazabilidad de caja y gastos (local, 2026-11-30)

- Arqueos explicados, historial de cierres y movimientos compensatorios idempotentes.
- Anulación trazable de gastos; los cierres originales permanecen inalterados.
- Control de efectivo disponible para egresos. Migración `0013`; 11 pruebas de caja/comercio/migraciones aprobadas y build web aprobado. Sin despliegue.

## Fase 3 — inventario por sucursal (local, 2026-11-30)

- Cantidades fraccionarias con política de producto, costo promedio ponderado por sucursal y costo de salida conservado en ventas nuevas.
- Kardex paginado/filtrado, mínimos por sucursal, valoración explícitamente desconocida cuando falta historial de costos; auditoría transaccional.
- Migración `0012`; verificación en PostgreSQL incluye concurrencia. Build web aprobado. Detalle en `docs/development/FASE_3_CONSOLIDACION.md`. Sin publicación.

## Fase 3 — catálogo (local, 2026-11-30)

- Unicidad normalizada de SKU/categorías, reactivación e historial de cambios.
- Lectura de catálogo independiente de escritura; selectores recorren todas las páginas.
- Unidad protegida cuando existe kardex. Migración `0011` falla ante duplicados previos sin alterar esos registros.
- 11 pruebas PostgreSQL del grupo aprobadas; TypeScript/Vite aprobados. Sin despliegue.

Los cambios relevantes se registran por fecha. No implica que el sistema heredado cumpla los requisitos objetivo.

## [Unreleased]

### Fase 2 — estabilización y seguridad (30 de noviembre de 2026)

- Corregidos CORS, edición de roles, aislamiento de sucursales en reintentos y alcance de administración de membresías.
- JWT con audiencia obligatoria, validación de configuración de producción, Argon2 con actualización de parámetros y entradas que rechazan campos adicionales.
- Reserva transaccional con huella de solicitudes y migración `20261130_0009`; protección de inventario manual y claves estables en formularios de reintento.
- Logs correlacionados sin cuerpos ni excepciones sensibles; health check de conexión y revisión Alembic; sesión web gestionada ante 401.
- Pruebas PostgreSQL sobre esquemas desechables, concurrencia, comparación de modelos/migraciones y CI con PostgreSQL; Compose de pruebas aislado.
- Implementación y verificación locales. Sin push ni despliegue; alcance y límites en `docs/development/FASE_2_ESTABILIZACION.md`.

### Plataforma

- Encabezado persistente al desplazar las páginas, con fondo opaco y prioridad inferior a los formularios emergentes.
- Reemplazadas las marcas visibles y referencias documentales por TraceFlow, renombrados los paquetes de aplicación y retirados los logos antiguos del frontend; la migración Alembic `20261130_0008` actualiza el comercio inicial sin RUC.
- El inicio, la barra superior, el acceso, clientes, la aplicación de escritorio heredada y los comprobantes usan TraceFlow; los nombres de dominios Render y el esquema PostgreSQL heredado se conservan para no romper enlaces ni datos.
- Eliminados el fondo blanco, borde y sombra del contenedor del logo TraceFlow para integrarlo con las superficies; la barra lateral ahora usa un fondo claro para conservar el contraste del logotipo transparente.
- Renovada la identidad web como TraceFlow: logotipo SVG aportado, nombre en acceso, alta, navegación, inicio, título y favicon; paleta azul marino/azul/turquesa centralizada en tokens `--tf-*` y documentada para futuras vistas.

- Añadida la migración Alembic `20261130_0007` con catálogo de permisos para módulos, asignación automática a propietarios existentes y alta inicial.
- Añadida administración tenant scoped de usuarios y roles, asignación validada de roles/sucursales, contraseñas Argon2 y protección de membresías propietarias.
- Aplicación de permisos por módulo a las rutas de clientes, catálogo, inventario, ventas, caja, compras, gastos y dashboard.
- Añadidas vistas web de Usuarios y Roles y permisos, con navegación y guardia de acceso según el perfil autenticado.
- Validación entrega 3: Ruff, mypy, formato Python, TypeScript, Prettier y migraciones Alembic sobre SQLite pasan; pruebas HTTP/build de producción requieren repetirse en CI/Linux por bloqueos EPERM/TestClient de este entorno Windows.

- Recuperada la paleta heredada menta/celeste con acento turquesa; el logo se muestra centrado y con mayor escala en acceso y navegación, usando el isotipo oficial sobre una superficie blanca para asegurar contraste.
- Corregida la URL de Alembic: `str(SQLAlchemy URL)` ocultaba la contraseña como `***`, por lo que las migraciones fallaban aunque `DATABASE_URL` de Render tuviera la clave vigente. Se conserva la credencial solo en la configuración en memoria; para el Transaction pooler se desactivan prepared statements y el pool cliente.
- Añadidos módulos web de Ventas/Facturas, pagos, caja y Compras/Cuentas por pagar. Las operaciones son tenant/sucursal scoped, monetarias `NUMERIC`, con idempotencia y actualización transaccional del kardex/caja.
- Añadidas revisiones Alembic `20261130_0004` (ventas/caja) y `20261130_0005` (compras/pagos a proveedor); SQL offline comprobado hasta `head`, pendientes de aplicar en Supabase/Render.
- Añadidas pantallas de ventas y caja; la pantalla de compras registra recepción, kardex y pagos a proveedor usando el catálogo real.
- Añadido registro clasificado de gastos con comprobante opcional ligado a caja y endpoint de resumen real del dashboard; revisión Alembic `20261130_0006`.
- Añadidas pantallas de compras y gastos; el inicio muestra ventas reales, cuentas pendientes, alertas de stock y clientes.
- Pruebas locales: 26 passed, 1 skipped (PostgreSQL de integración requiere `TEST_DATABASE_URL`); Ruff, mypy, TypeScript, formato, build y generación SQL de migraciones pasan.

- Recuperados el logo y el icono del legado y añadidos a la web en cabecera/inicio de sesión; el inicio ahora presenta el comercio y los módulos realmente disponibles.
- Implementado el primer módulo comercial web: Clientes, con búsqueda, alta, edición, baja lógica, validación Pydantic, aislamiento por membresía y unicidad de identificación por comercio.
- Añadida revisión Alembic aditiva `20261130_0002` para la tabla `clients` y los endpoints REST protegidos; pendiente aplicar esta migración a las bases desplegadas.
- Añadidos Proveedores, Categorías, Productos y kardex multiempresa/multisucursal, con precios `NUMERIC`, unicidad tenant-aware, controles de stock negativo y registro de operador/motivo.
- Añadida revisión Alembic `20261201_0003` para catálogo y movimientos de inventario; pruebas de API para las rutas de catálogo e inventario.
- Añadido el aprovisionamiento inicial protegido y de un solo uso para crear el comercio/sucursal y tres cuentas propietarias con contraseñas individuales protegidas por Argon2.
- Añadida la pantalla `/configurar-propietarios`, disponible solo cuando el backend habilita el alta y la base todavía no contiene usuarios.
- Publicada la aplicación Vue en Render y conectada con la API FastAPI desplegada; verificada la ruta de acceso directa y la readiness con PostgreSQL conectado.
- Configurado CORS de producción para el dominio web y documentado el despliegue sin incluir secretos.
- Añadidos los fundamentos backend FastAPI, SQLAlchemy 2, Alembic, JWT/Argon2 y contexto multiempresa.
- Añadida la shell web Vue 3/TypeScript con Router, Pinia y estado de conectividad de API.
- Añadida configuración inicial PostgreSQL local, pruebas y documentación de arquitectura/API/seguridad/desarrollo.
- Aplicada y verificada en Supabase producción la revisión Alembic inicial `20261128_0001` (nueve tablas de identidad multiempresa). La conexión runtime de FastAPI queda pendiente de `DATABASE_URL` local/de despliegue.
- Preparada guía de despliegue Render para el backend FastAPI y fijada la versión Python 3.12; el Dashboard aún no fue modificado porque requiere iniciar sesión.
- Añadido inicio de sesión web conectado a la API, selección de membresía, perfil tenant y cierre de sesión local.
- Ajustado el manejador 422 para serializar errores de validación y afinadas relaciones ORM multiempresa.
- Protegidas las rutas privadas del frontend y añadido feedback visible para errores/espera del acceso.
- Añadido generador de inventario técnico, estructura, módulos, rutas, modelo de datos, migraciones y resultados verificables.
- Incorporada documentación técnica/académica organizada, metodología incremental, manuales, guía de exposición y estado real del alcance.

### Documentación

- Registradas instrucciones permanentes en `AGENTS.md`.
- Añadidos README y documentos iniciales de arquitectura, requisitos, plan, progreso, base de datos, API y seguridad.
- Registrados hallazgos preliminares de la auditoría técnica del legado.


## Fase 3 — grupo 1: clientes y proveedores

Registro, edición y bajas existentes conservados. Añadidos filtros activo/inactivo/todos, reactivación, proveedores paginados y consultas del historial comercial por sucursales autorizadas. El componente de historial permite consultar documentos, saldos y detalle. Auditoría persistente de altas, cambios de campos y estados en la misma transacción, sin copiar datos personales ni credenciales. Los sucesos previos no se inventan. Migración local `20261130_0010`.

Verificación del grupo: 11 pruebas PostgreSQL aprobadas (incluye aislamiento, estados, historial y coherencia Alembic/modelos), mypy aprobado, TypeScript/build aprobado. La validación visual de navegador sigue pendiente. Sin despliegue. Los demás grupos de fase 3 continúan pendientes hasta su entrega específica.
