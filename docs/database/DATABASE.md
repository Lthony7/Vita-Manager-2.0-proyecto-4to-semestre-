# Modelo de base de datos

## Alcance de las revisiones Alembic

Las revisiones `20261128_0001` a `20261204_0017` crean identidad, clientes, catálogo, inventario, ventas, caja, compras, auditoría, devoluciones, acceso global, suscripciones y tipos de identificación de clientes. Ninguna altera ni importa el esquema `vita_manager_bd` del proyecto heredado. El 2026-12-04 se verificó que Supabase ya estaba en `20261204_0017`; el minimarket de demostración se cargó como datos optativos, no como revisión Alembic.

La revisión `0015` añade `platform_access` (PK/FK usuario, rol global, estado, versión de sesión y bloqueo temporal) y `platform_audit_events` (actor, fuente, motivo y cambio). Son tablas de control de la plataforma, independientes del tenant y de sus documentos financieros. No generan cuentas automáticamente. La revisión `0016` añade los planes y suscripciones. La reversión automática de `0015` se rechaza para conservar el historial.

La revisión `0017` añade `clients.document_type` nullable con valores Cédula, RUC, Pasaporte u Otro documento. Los clientes anteriores conservan su número y tipo nulo: no se adivina el tipo según longitud ni contenido. La restricción existente sigue impidiendo números duplicados dentro de la misma empresa. La revisión ya figura aplicada en Supabase junto con la API y el frontend actualizados.

La revisión local `20261204_0018` añade únicamente los permisos `clients:read` e `inventory:read` al catálogo global. No crea empresas ni concede permisos a membresías existentes. `*:manage` sigue permitiendo la lectura correspondiente. Esta revisión aún no se ha verificado aplicada en Supabase.

| Tabla | Propósito | Clave de aislamiento |
|---|---|---|
| `companies` | Comercio/tenant | PK UUID; `tax_id` único cuando está definido |
| `branches` | Sucursales | FK `company_id`; código único por empresa |
| `users` | Identidad global de acceso | correo único; solo hash Argon2 |
| `memberships` | Relación usuario-comercio | unique por empresa/usuario; `company_id` explícito |
| `roles` | Roles definidos por comercio | unique por empresa/código |
| `permissions` | Catálogo técnico de capacidades | código global único |
| `membership_roles` | Roles asignados a membresía | FKs compuestas alinean rol y membresía con misma empresa |
| `role_permissions` | Permisos de cada rol | PK compuesta evita duplicar asignación |
| `membership_branches` | Sucursales asignadas a membresía | FKs compuestas alinean sucursal/membresía con empresa |
| `clients` | Directorio de clientes del comercio | `company_id` obligatorio; tipo y número de identificación; número único por empresa; baja lógica |
| `product_categories` | Categorías del catálogo | Empresa; nombre único por empresa; baja lógica |
| `suppliers` | Proveedores del comercio | Empresa; RUC único por empresa cuando está definido |
| `products` | Catálogo de productos | Empresa; SKU único por empresa; precio/costo `NUMERIC(12,2)` |
| `inventory_movements` | Kardex inmutable por producto/sucursal | Claves foráneas compuestas validan empresa de producto y sucursal |
| `sale_invoices`, `sale_lines`, `sale_payments` | Ventas, líneas con precio snapshot y abonos | Empresa/sucursal y claves de idempotencia |
| `cash_sessions`, `cash_movements` | Apertura, arqueo y flujo de efectivo | Una sesión abierta por sucursal; enlace de empresa/sucursal |
| `purchases`, `purchase_lines`, `purchase_payments` | Compras, costo snapshot y pagos a proveedores | Empresa/sucursal/proveedor; pagos conectados con movimiento de caja |
| `expenses` | Gastos clasificados y comprobantes | Empresa/sucursal/caja; idempotencia y movimiento de caja relacionado |

Ver [diagrama de relaciones](../../database/identity-model.mmd) y [modelo de catálogo e inventario](../../database/catalog-model.mmd).
Las relaciones documentales para ventas, compras y caja se describen en [el modelo transaccional](../../database/transactions-model.mmd).

## Reglas

- IDs de identidad/tenant son UUID.
- Estado se restringe por `CHECK` en empresa, sucursal y membresía.
- Cada rol pertenece a una empresa; el catálogo de permisos no está ligado a datos de una empresa.
- Una cuenta puede tener membresías en varias empresas, pero cada solicitud utiliza una membresía validada concreta.
- Clientes y catálogo son compartidos por el comercio; ventas, compras, caja, gastos e inventario quedan asociados también a sucursal.
- Productos se comparten dentro del comercio y no guardan un contador de stock editable. La existencia es la suma de movimientos del kardex, limitada en la API a sucursales asignadas a la membresía.
- Cada movimiento es firmado y referencia empresa, producto, sucursal y operador. Ajustes, devoluciones y compensaciones agregan registros; no se borran movimientos desde API.
- No hay `ON DELETE CASCADE` para evitar borrar accidentalmente usuarios, roles o empresas con trazabilidad. Se definirán baja lógica y retención por dominio.
- Alembic es la fuente versionada; modelos se cargan en `Base.metadata` para generar revisiones y comprobar drift.

## Uso

Desde `backend/`, con `DATABASE_URL` configurada:

```powershell
alembic upgrade head
alembic current
alembic revision --autogenerate -m "describe cambio"
```

Revisar cada migración generada manualmente. No ejecutar contra base heredada. La revisión de clientes es aditiva y conserva los datos existentes.

## Sincronización con Supabase

- Proyecto Supabase enlazado: `qtmgztvzczenzzwfdyge` (`TraceFlow`, producción).
- La primera revisión se aplicó el 28-11-2026; el 2026-12-04 se verificó `20261204_0017` en `public.alembic_version`. Las revisiones intermedias ya forman parte de ese historial remoto.
- Alembic sigue siendo la fuente de verdad del esquema. Las siguientes migraciones deben agregarse en `backend/app/db/migrations/versions/` y aplicarse en orden. El insert opcional del minimarket se documenta en [database/demo/README.md](../../database/demo/README.md) y no cambia el esquema.
- La CLI de Supabase no reemplaza la variable `DATABASE_URL` de FastAPI. La contraseña de PostgreSQL no se almacena en archivos versionados.
- El archivo raíz `.env` es local e ignorado por Git. El 2026-12-04 se verificó mediante una conexión de solo lectura desde este entorno que apuntaba al proyecto Supabase esperado, sin registrar la contraseña; después se probó y confirmó la carga del minimarket demo.
- No hay Edge Functions que necesiten secretos propios; no se configuraron secretos de funciones.

## Pendientes antes de producción

- Aislamiento de API y FKs compuestas probado localmente; no se han implementado políticas RLS. Revisar privilegios del usuario PostgreSQL antes del despliegue.
- Ensayar migración sobre una copia controlada del esquema remoto y restauración de respaldo; revisar colisiones normalizadas de catálogo antes de `0011`.
- Las revisiones `0012`–`0014` rechazan downgrade que pierda precisión o historial. Una recuperación de producción requiere un plan de restauración, no borrar devoluciones.
- Validar rendimiento con volúmenes representativos, retención y exportaciones prolongadas. Costos históricos ausentes permanecen desconocidos.

## Revisiones de fase 3

| Revisión | Cambio y justificación |
|---|---|
| `0010` | `audit_events`: actor, empresa/sucursal, entidad, acción y campos modificados. Se agrega en la misma transacción comercial; no almacena contraseñas ni cuerpos de autenticación |
| `0011` | Índices únicos de nombre de categoría/SKU normalizados por empresa y permiso `catalog:read`; impide duplicados por espacios o mayúsculas |
| `0012` | Cantidades `NUMERIC(18,3)`, política de fracciones y `inventory_positions` por empresa/sucursal/producto para mínimo y costo promedio `NUMERIC(18,6)`; costo snapshot en kardex/venta |
| `0013` | Nota de arqueo, estado de gasto y `cash_movements.reversal_of_id` único; conserva cierres y evita compensaciones duplicadas |
| `0014` | Vencimientos opcionales, `commercial_returns`, `commercial_return_lines` y `document_refunds`; conserva documento, cantidades y pagos originales |

`inventory_positions` no duplica el stock: las existencias siguen siendo la suma del kardex. Una entrada con costo conocido actualiza promedio ponderado; la ausencia de costo anterior no se rellena con el precio actual. Devoluciones de venta reingresan al costo histórico disponible. Devoluciones a proveedor salen al promedio vigente; su crédito comercial conserva el valor del documento, por lo que pueden existir diferencias de valoración. El reporte operativo no pretende sustituir un libro contable tributario.

Documentos, devoluciones, líneas, reembolsos y movimientos usan FKs compuestas de empresa. Las reglas de cantidad y saldo requieren además bloqueo transaccional del documento y producto. Las claves idempotentes se reservan por empresa/operación; una repetición con distinto contenido se rechaza. Las migraciones se comparan con los modelos en PostgreSQL real durante la suite.


## Estabilización 0009

Añade `idempotency_requests` para reservar claves por empresa y operación con huella de contenido y confirmación atómica. Alinea la FK de empresa del kardex con RESTRICT en PostgreSQL y el índice parcial de caja en SQLite. No modifica documentos financieros existentes ni importa el legado. Se valida mediante Alembic en esquemas PostgreSQL temporales y comparación con modelos. No aplicada a producción en esta fase. Un downgrade elimina las reservas y no debe usarse como recuperación de producción.
