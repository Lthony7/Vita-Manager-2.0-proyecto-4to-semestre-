# Changelog

Los cambios relevantes se registran por fecha. No implica que el sistema heredado cumpla los requisitos objetivo.

## [Unreleased]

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
