# API de TraceFlow

Prefijo: `/api/v1`. FastAPI publica OpenAPI/Swagger en `/docs` y ReDoc en `/redoc`.

## Administración global — grupo 1 de fase 4

Todas las siguientes rutas usan `/api/v1/platform`. El JWT global tiene audiencia propia y versión de acceso; no sustituye al JWT con membresía del comercio.

| Método y ruta relativa | Acceso | Resultado |
|---|---|---|
| `POST /auth/token` | Correo/contraseña; acceso global habilitado | Token global, máximo 15 minutos; error genérico y bloqueo de 15 minutos tras cinco contraseñas incorrectas |
| `GET /auth/me` | Global activo | Identidad y rol consultados en backend |
| `POST /auth/logout` | Global activo | Revoca todas las sesiones globales de esa cuenta |
| `GET /overview` | Administrador o auditor | Conteos reales de empresas, sucursales y accesos |
| `GET /companies` | Administrador o auditor | Directorio de metadatos; `search`, `state` y `page`, páginas de 20 |
| `GET /administrators` | Administrador o auditor | Cuentas con acceso global; `page` |
| `POST /administrators` | Administrador | Habilita identidad existente mediante `email`, `role`, `is_active`, `reason` |
| `PUT /administrators/{user_id}` | Administrador | Cambia rol/estado con motivo; protege acceso propio y último administrador |
| `GET /audit` | Administrador o auditor | Historial paginado por `page`, filtrado por `action` |

Las mutaciones de acceso se auditan y revocan tokens anteriores cuando cambia el rol/estado. No se aceptan roles enviados por el cliente como autorización; se vuelve a validar al actor tras el bloqueo transaccional. No hay rutas de planes/suscripciones en esta entrega. Aprovisionamiento inicial: [guía de fase 4](../development/FASE_4_SAAS.md).

## API comercial y sistema

| Método y ruta | Acceso | Resultado |
|---|---|---|
| `GET /` | Público | Nombre API y enlace OpenAPI |
| `GET /api/v1/system/health/live` | Público | Proceso activo, sin consultar DB |
| `GET /api/v1/system/health/ready` | Público | Conexión y revisión Alembic vigente; 503 ante fallo o esquema desactualizado |
| `POST /api/v1/auth/token` | Público | Valida correo/contraseña Argon2 y emite token para membresía propia; si hay varias, devuelve opciones para selección |
| `GET /api/v1/auth/me` | Bearer JWT y membresía activa | Perfil y contexto empresa/sucursales/roles/permisos calculado en backend |
| `GET /api/v1/clients` | `clients:manage` | Lista paginada, búsqueda por nombre/identificación/correo |
| `POST /api/v1/clients` | `clients:manage` | Crea cliente dentro de la empresa de la membresía |
| `GET /api/v1/clients/{id}` | `clients:manage` | Consulta cliente de la empresa actual |
| `PUT /api/v1/clients/{id}` | `clients:manage` | Actualiza datos del cliente |
| `DELETE /api/v1/clients/{id}` | `clients:manage` | Baja lógica, conserva historial |
| `GET /api/v1/categories` / `POST /api/v1/categories` | `catalog:read` (GET), `catalog:manage` (escritura) | Consulta y crea categorías por comercio |
| `PUT /api/v1/categories/{id}` / `DELETE /api/v1/categories/{id}` | `catalog:read` (GET), `catalog:manage` (escritura) | Actualiza o desactiva categoría |
| `GET /api/v1/suppliers` / `POST /api/v1/suppliers` | `catalog:read` (GET), `catalog:manage` (escritura) | Consulta y crea proveedores por comercio |
| `PUT /api/v1/suppliers/{id}` / `DELETE /api/v1/suppliers/{id}` | `catalog:read` (GET), `catalog:manage` (escritura) | Actualiza o da de baja proveedor |
| `GET /api/v1/products` / `POST /api/v1/products` | `catalog:read` (GET), `catalog:manage` (escritura) | Consulta y crea productos con precios `NUMERIC` |
| `PUT /api/v1/products/{id}` / `DELETE /api/v1/products/{id}` | `catalog:read` (GET), `catalog:manage` (escritura) | Actualiza o da de baja producto |
| `POST /api/v1/products/{id}/movements` | `inventory:manage` | Registra entrada/salida/ajuste en transacción |
| `GET /api/v1/products/{id}/movements` | `inventory:manage` | Consulta kardex en sucursales autorizadas |
| `GET /api/v1/sales` / `POST /api/v1/sales` | `sales:manage` | Consulta ventas y registra venta idempotente con salida de inventario atómica |
| `GET /api/v1/sales/{id}` / `POST /api/v1/sales/{id}/payments` | `sales:manage` | Detalle de factura, saldo y abonos con ingreso de caja |
| `/api/v1/cash-sessions` | `cash:manage` | Apertura, consulta de sesión actual, movimientos y cierre con arqueo |
| `GET /api/v1/purchases` / `POST /api/v1/purchases` | `purchases:manage` | Consulta y registra compra idempotente; entrada a inventario y kardex en transacción |
| `GET /api/v1/purchases/{id}` / `POST /api/v1/purchases/{id}/payments` | `purchases:manage` | Detalle, saldo por pagar y abonos enlazados a egreso de caja |
| `GET /api/v1/expenses` / `POST /api/v1/expenses` | `expenses:manage` | Consulta y registra gastos clasificados con comprobante opcional, idempotencia y movimiento de caja |
| `GET /api/v1/dashboard/summary` | `reports:read` | Ventas, cuentas pendientes, productos con stock bajo y clientes para las sucursales asignadas |
| `GET /api/v1/dashboard/overview` | `reports:read` | Series de ventas/margen y alertas de inventario por sucursal autorizada |

La aplicación web ofrece el formulario `/iniciar-sesion`, selección del comercio y salida local. El token permanece en memoria de la pestaña; al recargar se solicita autenticarse de nuevo. El `POST /auth/token` recibe email y password, y opcionalmente `membership_id` al escoger comercio.

El aprovisionamiento inicial está disponible una sola vez mediante `GET /auth/initial-setup` y `POST /auth/initial-setup`. Requiere `INITIAL_ADMIN_SETUP_KEY` (secreto de al menos 32 caracteres) y crea exactamente tres identidades con acceso global de administrador; no crea una empresa, sucursal ni membresía comercial. Solo se habilita mientras no haya usuarios en la base y una vez completado queda cerrado. El secreto debe retirarse del entorno tras el alta. Los administradores globales usan `/platform/auth/token` y registran negocios mediante `/platform/companies`; cada propietario comercial usa `/auth/token` y administra sus usuarios y roles dentro de su propio negocio.

Los permisos comerciales son específicos de cada empresa. `clients:read` permite consultar clientes sin modificarlos; `inventory:read` permite consultar kardex sin registrar movimientos. Los permisos `*:manage` también habilitan la lectura correspondiente. Los roles personalizados no admiten `users:manage` ni `roles:manage`: esas operaciones quedan reservadas al propietario y al administrador comercial. Ventas necesita lectura de clientes y catálogo; Compras e Inventario necesitan lectura de catálogo. La autorización se verifica en el backend en cada solicitud.

## Selección tenant en login

```json
{
  "email": "usuario@ejemplo.com",
  "password": "contraseña",
  "membership_id": "uuid-opcional-de-una-membresia-del-usuario"
}
```

`membership_id` es una selección, no prueba de autorización: el backend comprueba contraseña, usuario, membresía activa y pertenencia. Para más de una membresía activa, sin `membership_id` devuelve una lista de membresías propias. El JWT incluye `sub` (user UUID) y `mid` (membership UUID); en cada endpoint futuro se consultará el estado vigente. No hay parámetro `company_id` para seleccionar el tenant.

## Errores

Formato base `{ "error": { "code": "...", "message": "..." } }`. Se manejan validaciones (422), HTTP errors, errores inesperados (500 genérico) y errores de conexión/readiness. No se envían stack traces ni valores secretos al cliente.

Las rutas de clientes filtran por la empresa derivada del token y no aceptan identificadores de empresa del navegador. La identificación es única por empresa; los registros dados de baja se excluyen de la consulta ordinaria y no se borran físicamente.

Clientes acepta `document_type` con valores `cedula`, `ruc`, `passport` u `other`, junto con `document_number`. Los dos pueden ser `null`; si se informa uno, se exige el otro. Cédula requiere 10 dígitos y RUC 13 como comprobación básica de formato. La respuesta incluye ambos campos. Los registros previos a la revisión `20261204_0017` conservan su número con `document_type: null` hasta que se editen; al actualizarlos con número se debe seleccionar el tipo.

Inventario se calcula desde los movimientos del kardex autorizados para la membresía. Los movimientos se guardan con usuario, sucursal, tipo, cantidad firmada y motivo; una salida que dejaría existencias negativas se rechaza. Ventas y compras registran sus movimientos dentro de la misma transacción que el documento y usan claves de idempotencia. Los pagos requieren una caja abierta para la sucursal y crean movimientos de ingreso/egreso; solo pagos en efectivo alteran el efectivo contado.

La fase 3 añade las operaciones siguientes. La fase 4 incorpora administración global de empresas/sucursales, planes versionados, suscripciones/periodos, límites y módulos efectivos; el propietario no evita esos controles. La emisión tributaria SRI y la pasarela de cobros siguen pendientes.

## Consolidación comercial — fase 3

Todas las rutas siguientes son relativas a `/api/v1`. Empresa y operador proceden del contexto autenticado; el servidor verifica sucursal y permisos también en los reintentos. `:manage` incluye la lectura de su módulo; `catalog:read` permite consultar el catálogo sin modificarlo ni ajustar inventario.

| Ruta | Permiso / comportamiento |
|---|---|
| `PATCH /{kind}/{id}/state` | `clients:manage` para clientes; `catalog:manage` para proveedores/productos/categorías; baja y reactivación auditadas |
| `GET /{kind}/{id}/audit` | Lectura correspondiente; auditoría paginada de 20 registros y limitada a sucursales autorizadas |
| `GET /clients/{id}/history`, `/suppliers/{id}/history` | Permiso del contacto y `sales:manage` o `purchases:manage`; documentos originales con saldos netos actuales |
| `GET /products/{id}/stock` | `inventory:manage`; existencias, costo promedio, valoración y mínimos por sucursal |
| `PATCH /products/{id}/stock/{branch_id}` | `inventory:manage`; `minimum_stock: null` hereda mínimo general |
| `GET /products/{id}/movements` | Kardex con filtros de sucursal/fecha y páginas de 50 |
| `GET /cash-sessions/history` | `cash:manage`; sesiones y cierres con filtros y páginas de 20 |
| `POST /cash-movements/{id}/reverse` | `cash:manage`; solo movimientos manuales, motivo obligatorio, compensación en caja abierta de la misma sucursal |
| `POST /expenses/{id}/void` | `expenses:manage`; conserva gasto, cambia estado y compensa su movimiento |
| `GET/POST /{kind}/{id}/returns` | `kind=sales/purchases`; permiso correspondiente; devolución parcial o anulación del saldo de cantidades |
| `POST /{kind}/{id}/refunds` | Permiso de ventas/compras; registra dinero realmente devuelto/recibido contra saldo a favor |
| `GET /{kind}/{id}/settlements` | Pagos y reembolsos paginados de 20; no modifica originales |
| `GET /reports/{report}` | `reports:read`; `sales`, `purchases`, `inventory`, `expenses`, `margins`, `receivables`, `payables`, `cash`, `branches` |

Los POST de compensación, devolución y reembolso requieren `Idempotency-Key`. La anulación recibe `{"reason":"Motivo documentado","is_cancellation":true,"lines":[]}`. Una devolución parcial recibe `lines: [{line_id, quantity}]`; el servidor valida pertenencia al documento, cantidad pendiente, política fraccionaria y disponibilidad de stock. La caja no se altera hasta registrar un reembolso real mediante `{amount, method}`. Los pagos y reembolsos tienen límites recalculados bajo bloqueo del documento.

Saldos monetarios (cadenas decimales de dos posiciones): `net_total = total - returned_amount`; `balance_due = max(net_total - amount_paid + refunded_amount, 0)`; `credit_balance = max(amount_paid - refunded_amount - net_total, 0)`. `due_date` es opcional en compras/ventas y no se inventa para documentos anteriores. El cierre de caja exige `closing_note` si difiere el efectivo contado del esperado.

Reportes aceptan `branch_id`, `date_from`, `date_to`, `page` y `export=true`. JSON incluye columnas, filas, totales del conjunto completo, sucursales autorizadas y explicación del cálculo. Exportación CSV usa consulta única y neutraliza fórmulas en textos. Fechas: Ecuador continental (UTC−5). Los reportes documentales filtran por emisión original y muestran el saldo vigente; inventario muestra existencias actuales, no una reconstrucción histórica por fecha. Márgenes/costos sin evidencia histórica se devuelven como `null`, nunca como cero. Dashboard descuenta devoluciones en la fecha de su registro; por eso puede diferir de un informe filtrado por fecha del documento original.

Los reportes usan fechas `YYYY-MM-DD`. En cambio, los listados de ventas, compras, gastos, sesiones y kardex reciben instantes ISO 8601 con zona horaria (`2026-11-30T00:00:00-05:00` o `2026-11-30T05:00:00Z`), normalizados a UTC. Rechazan fechas sin zona e intervalos invertidos con 422; las interfaces envían instantes completos.


## Contratos de estabilización

JWT requiere audiencia `traceflow-web` por defecto. Entradas adicionales se rechazan con 422; empresa/operador se derivan del contexto autenticado. `Idempotency-Key` es obligatorio también para movimientos manuales de inventario. Un reintento debe mantener clave y contenido; reutilización incompatible o documento antiguo sin huella devuelve 409. Las repeticiones vuelven a comprobar sucursal. Los errores no incluyen valores recibidos y las respuestas llevan `X-Request-ID`. Ver [fase 2](../development/FASE_2_ESTABILIZACION.md).

## Panel operativo

`GET /dashboard/overview?days=7|30&branch_id=<uuid opcional>` requiere `reports:read`. El servidor deriva la empresa desde la membresía y valida la sucursal. Devuelve la serie diaria, ventas netas, margen bruto, sucursales permitidas, conteos de estado de stock y hasta diez alertas ordenadas con agotados primero. `GET /dashboard/summary` también admite `branch_id` para sus importes y stock; los conteos de clientes y productos activos siguen siendo de la empresa completa.

La serie de `overview` agrupa ventas por fecha de factura y aplica devoluciones acumuladas al momento de consultar; el resumen de hoy/mes asigna devoluciones al día en que se registran. `gross_margin` y `gross_margin_total` son `null` si falta costo histórico, sin sustituirlo por el costo de catálogo. Cada conteo de stock representa un par producto-sucursal activo: rojo cuando cantidad ≤ 0, amarillo cuando 0 < cantidad ≤ mínimo efectivo, verde en otro caso. El mínimo efectivo toma la configuración de sucursal, si existe, o la del producto. El contacto con el proveedor es manual desde el catálogo; este endpoint no crea compras ni envía pedidos.
