# API inicial

Prefijo: `/api/v1`. FastAPI publica OpenAPI/Swagger en `/docs` y ReDoc en `/redoc`.

| Método y ruta | Acceso | Resultado |
|---|---|---|
| `GET /` | Público | Nombre API y enlace OpenAPI |
| `GET /api/v1/system/health/live` | Público | Proceso activo, sin consultar DB |
| `GET /api/v1/system/health/ready` | Público | `SELECT 1` para probar sesión/conectividad DB; 503 cuando falta conexión/configuración |
| `POST /api/v1/auth/token` | Público | Valida correo/contraseña Argon2 y emite token para membresía propia; si hay varias, devuelve opciones para selección |
| `GET /api/v1/auth/me` | Bearer JWT y membresía activa | Perfil y contexto empresa/sucursales/roles/permisos calculado en backend |
| `GET /api/v1/clients` | Propietario autenticado | Lista paginada, búsqueda por nombre/identificación/correo |
| `POST /api/v1/clients` | Propietario autenticado | Crea cliente dentro de la empresa de la membresía |
| `GET /api/v1/clients/{id}` | Propietario autenticado | Consulta cliente de la empresa actual |
| `PUT /api/v1/clients/{id}` | Propietario autenticado | Actualiza datos del cliente |
| `DELETE /api/v1/clients/{id}` | Propietario autenticado | Baja lógica, conserva historial |
| `GET /api/v1/categories` / `POST /api/v1/categories` | Propietario autenticado | Consulta y crea categorías por comercio |
| `PUT /api/v1/categories/{id}` / `DELETE /api/v1/categories/{id}` | Propietario autenticado | Actualiza o desactiva categoría |
| `GET /api/v1/suppliers` / `POST /api/v1/suppliers` | Propietario autenticado | Consulta y crea proveedores por comercio |
| `PUT /api/v1/suppliers/{id}` / `DELETE /api/v1/suppliers/{id}` | Propietario autenticado | Actualiza o da de baja proveedor |
| `GET /api/v1/products` / `POST /api/v1/products` | Propietario autenticado | Consulta y crea productos con precios `NUMERIC` |
| `PUT /api/v1/products/{id}` / `DELETE /api/v1/products/{id}` | Propietario autenticado | Actualiza o da de baja producto |
| `POST /api/v1/products/{id}/movements` | Propietario con sucursal asignada | Registra entrada/salida/ajuste en transacción |
| `GET /api/v1/products/{id}/movements` | Propietario autenticado | Consulta kardex en sucursales autorizadas |
| `GET /api/v1/sales` / `POST /api/v1/sales` | Propietario autenticado | Consulta ventas y registra venta idempotente con salida de inventario atómica |
| `GET /api/v1/sales/{id}` / `POST /api/v1/sales/{id}/payments` | Propietario autenticado | Detalle de factura, saldo y abonos con ingreso de caja |
| `/api/v1/cash-sessions` | Propietario autenticado | Apertura, consulta de sesión actual, movimientos y cierre con arqueo |
| `GET /api/v1/purchases` / `POST /api/v1/purchases` | Propietario autenticado | Consulta y registra compra idempotente; entrada a inventario y kardex en transacción |
| `GET /api/v1/purchases/{id}` / `POST /api/v1/purchases/{id}/payments` | Propietario autenticado | Detalle, saldo por pagar y abonos enlazados a egreso de caja |
| `GET /api/v1/expenses` / `POST /api/v1/expenses` | Propietario autenticado | Consulta y registra gastos clasificados con comprobante opcional, idempotencia y movimiento de caja |
| `GET /api/v1/dashboard/summary` | Propietario autenticado | Ventas, cuentas pendientes, productos con stock bajo y clientes para las sucursales asignadas |

La aplicación web ofrece el formulario `/iniciar-sesion`, selección del comercio y salida local. El token permanece en memoria de la pestaña; al recargar se solicita autenticarse de nuevo. El `POST /auth/token` recibe email y password, y opcionalmente `membership_id` al escoger comercio.

El aprovisionamiento inicial está disponible una sola vez mediante `GET /auth/initial-setup` y `POST /auth/initial-setup`. Requiere `INITIAL_ADMIN_SETUP_KEY` (secreto de al menos 32 caracteres), y crea la empresa, sucursal y exactamente tres cuentas propietarias con claves individuales. Solo se habilita mientras no haya usuarios en la base y una vez completado queda cerrado. El secreto debe retirarse del entorno tras el alta. Esto no reemplaza la futura administración de usuarios/empresas desde el panel.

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

Inventario se calcula desde los movimientos del kardex autorizados para la membresía. Los movimientos se guardan con usuario, sucursal, tipo, cantidad firmada y motivo; una salida que dejaría existencias negativas se rechaza. Ventas y compras registran sus movimientos dentro de la misma transacción que el documento y usan claves de idempotencia. Los pagos requieren una caja abierta para la sucursal y crean movimientos de ingreso/egreso; solo pagos en efectivo alteran el efectivo contado.

Las rutas y la lógica comercial inicial de ventas, facturas, compras, pagos y caja están disponibles. Quedan pendientes anulación compensatoria de documentos, gastos como módulo con clasificación propia, administración continua de usuarios/roles, dashboard/reportes y planes/suscripciones.
