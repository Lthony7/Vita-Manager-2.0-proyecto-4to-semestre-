# Fase 2 — Estabilización y seguridad

Fecha: 30 de noviembre de 2026 (America/Guayaquil).
Base de trabajo: `63249b1`. Cambios locales autorizados, sin push, despliegues ni acceso a bases de producción.

## Alcance y decisiones

Se conserva el monolito modular, la interfaz Vue y el proyecto de escritorio original. Esta fase corrige seguridad y funcionamiento de operaciones existentes; no incorpora módulos comerciales, inteligencia artificial ni Android.

- CORS admite `Idempotency-Key` y expone `X-Request-ID`, limitado a orígenes configurados.
- JWT exige firma HS256, emisor, audiencia, expiración, fecha de emisión e identificadores válidos. `JWT_AUDIENCE` tiene valor predeterminado `traceflow-web`. Los tokens anteriores sin audiencia deberán reemplazarse iniciando sesión de nuevo cuando se autorice desplegar.
- Argon2id verifica hashes y actualiza sus parámetros al autenticar cuando corresponde. Las cuentas inexistentes también realizan una verificación de hash para reducir diferencias de tiempo.
- Usuario, empresa y membresía activos se consultan en cada solicitud. Los esquemas de entrada rechazan campos adicionales; `company_id`, `user_id` o roles arbitrarios no establecen autorización.
- La edición de roles elimina correctamente asociaciones sustituidas. Los roles reservados se protegen. La administración de usuarios/roles continúa siendo exclusiva de propietarios, tanto en API como en interfaz; no se introduce administración delegada en esta fase.
- La administración de membresías no lista ni modifica cuentas asignadas a sucursales fuera del alcance del actor. Clientes, productos, categorías y proveedores son maestros compartidos por empresa; documentos, pagos, existencias y cajas tienen alcance por sucursal.
- La navegación comprueba permisos y dependencias de cada pantalla. Ventas todavía requiere `sales:manage`, `clients:manage` y `catalog:manage`; compras requiere `purchases:manage` y `catalog:manage`. Separar consultas de escritura mediante permisos más granulares queda pendiente; no se amplían privilegios automáticamente.

## Reintentos y transacciones

La revisión `20261130_0009` añade `idempotency_requests`, justificada por la necesidad de vincular una clave a un contenido concreto y serializar solicitudes repetidas. Guarda empresa, tipo de operación, clave, SHA-256 del contenido normalizado, referencia de resultado para inventario y fecha. No guarda cuerpos de solicitud ni credenciales.

La reserva se confirma junto con los cambios comerciales. PostgreSQL usa un bloqueo transaccional por empresa/operación/clave; ante error, la sesión revierte los cambios. Un reintento consulta otra vez la sucursal autorizada. Una clave con contenido distinto devuelve 409. Las operaciones anteriores a esta revisión, sin huella verificable, también devuelven conflicto al intentar repetirlas; primero se debe consultar el documento existente, no generar otra operación a ciegas.

Inventario manual exige ahora `Idempotency-Key`. Compras, pagos de compras, gastos y ajustes de inventario conservan la clave durante el reintento del formulario. La protección no cubre la creación deliberada de otra operación con una clave nueva ni conserva formularios tras recargar la pestaña.

Se limita el total comercial a la capacidad de `NUMERIC(12,2)`. Ventas sin importe pendiente se registran pagadas. No se incorporan devoluciones o anulaciones en esta fase.

## PostgreSQL y Alembic

- Psycopg 3 normaliza URLs PostgreSQL. Se mantiene el escape de `%` para Alembic, sin registrar la URL.
- Tiempo máximo de conexión: 10 segundos. Conexiones a dominios Supabase usan SSL requerido. Transaction pooler conserva `NullPool` y `prepare_threshold=None`; Session pooler conserva pool de aplicación.
- `0009` también alinea la FK de empresa del inventario con `ON DELETE RESTRICT` en PostgreSQL y corrige el índice parcial de una caja abierta por sucursal en SQLite. Las revisiones previas no se reescriben.
- Las pruebas PostgreSQL crean un esquema UUID por caso, ejecutan Alembic hasta `head` y eliminan exclusivamente ese esquema al terminar. `TEST_DATABASE_URL` rechaza hosts remotos y bases cuyo nombre no comience por `traceflow_test`.
- No se verificó ni alteró el esquema de Supabase. Aplicar esta revisión allí requerirá una fase de despliegue autorizada, respaldo y revisión del estado previo.
- Las revisiones históricas `0007` (permisos preexistentes) y `0008` (cambio de nombres comerciales) requieren revisión de datos al actualizar una instalación antigua; esta fase no las reaplica en producción ni certifica sus datos actuales.

## Errores, logs y disponibilidad

Los errores de validación muestran ubicación y tipo, sin reproducir los datos recibidos. Los errores inesperados se registran por clase y correlación, sin serializar excepciones, SQL o parámetros. Cada respuesta incorpora un identificador generado por el servidor. Las rutas registradas son plantillas, sin parámetros ni query strings.

`/health/live` comprueba el proceso. `/health/ready` comprueba conexión y revisión Alembic contra el `head` local; devuelve 503 si falta esquema o está desactualizado. Esto no sustituye una auditoría de datos ni la comparación completa de modelos y esquema.

En producción se requieren PostgreSQL, clave JWT y orígenes HTTPS explícitos. La sesión web continúa en memoria y vuelve al login ante 401. Las solicitudes web tienen un límite de espera de 30 segundos; un timeout no demuestra que la operación no se guardó, por lo que debe reutilizarse la misma clave.

## Infraestructura y dependencias

Se conserva el volumen de desarrollo existente. `infrastructure/compose.test.yaml` añade solo PostgreSQL efímero, puerto local 55440 y credencial pública exclusiva de pruebas. No se añadieron Redis, workers ni servicios de IA.

CI se configura con PostgreSQL 17 y comprueba documentación antes de regenerarla. Esta configuración remota no se ejecutó ni publicó durante la fase. La validación local utiliza PostgreSQL 18 instalado, independiente del servicio habitual del equipo.

No se instalaron dependencias. Se comprobó consistencia de 46 distribuciones Python mediante metadatos, porque el entorno virtual no tiene `pip`. Se verificó el árbol npm y la consulta `npm audit --omit=dev` reportó cero vulnerabilidades. No equivale a una auditoría exhaustiva de seguridad de todas las dependencias.

## Secretos

La búsqueda acotada en archivos versionados actuales no encontró claves privadas ni URLs con credenciales reales según los patrones revisados; `.env` no está versionado. El historial de `Conexion/conexion_bd.py` contiene una contraseña literal en `29910ee`. Debe rotarse si se utilizó y sigue vigente; no se reproduce el valor ni se afirma haberlo eliminado del historial. El login de escritorio heredado se conserva sin convertirlo en el mecanismo web de autenticación.

## Verificación y límites

Resultados completos reproducibles: `docs/_generated/verification.json` y `docs/09_PRUEBAS/PRUEBAS.md`. El cierre de esta fase se registra también en `PROGRESS.md`.

Las pruebas incluyen CORS, identidad activa, claims JWT, entradas manipuladas, edición de roles, separación entre empresas, revocación de sucursales, reintentos de siete operaciones, rollback, ventas y pagos concurrentes, comparación Alembic/modelos y ausencia de valores sensibles en errores/logs.

Docker no está instalado en el entorno: se validó YAML, pero no se ejecutaron contenedores. Las pruebas reales usan el PostgreSQL temporal instalado. No se realizó validación visual de navegador ni pruebas de carga. Persiste una advertencia de deprecación de Starlette con httpx; no se cambió de cliente sin necesidad funcional.

No se certifica ausencia absoluta de errores ni preparación integral para producción. Siguen fuera del alcance recuperación de contraseña, MFA, rate limiting distribuido, refresh tokens, RLS, auditoría comercial persistente, anulaciones compensatorias y funcionalidades SaaS pendientes.


## Resultados finales ejecutados

| Comprobación | Resultado |
|---|---|
| Pytest y cobertura con PostgreSQL 18 temporal | 72 aprobadas, 0 omitidas; 83% de cobertura |
| Pytest con SQLite en memoria | 67 aprobadas, 5 omitidas por requerir PostgreSQL |
| Ruff y formato Python | Aprobados |
| mypy | Aprobado, 54 archivos |
| TypeScript y compilación Vite | Aprobados, 70 módulos |
| Prettier | Aprobado |
| Alembic frente a modelos PostgreSQL | Sin diferencias |
| npm audit --omit=dev | 0 vulnerabilidades reportadas |
| Consistencia Python mediante metadatos | 46 distribuciones sin incompatibilidades detectadas |
| YAML Compose/CI | Parseo correcto; Docker no ejecutado |

Los resultados completos están en `../_generated/verification.json`. Una advertencia Starlette/httpx permanece documentada. La verificación no equivale a pruebas de carga, auditoría exhaustiva de dependencias o validación visual del navegador.
