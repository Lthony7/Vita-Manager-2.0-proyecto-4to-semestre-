# Modelo inicial de base de datos

## Alcance de las revisiones Alembic

Las revisiones `20261128_0001` a `20261130_0008` crean identidad, clientes, catálogo, inventario, ventas, caja, compras y ajustes de identidad comercial. Ninguna altera ni importa el esquema `vita_manager_bd` del proyecto heredado.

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
| `clients` | Directorio de clientes del comercio | `company_id` obligatorio; identificación única por empresa; baja lógica |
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
- Los clientes son compartidos por el comercio y por eso se asocian a `company_id`; operaciones por sucursal se definirán cuando se migren ventas/compras/inventario.
- Productos se comparten dentro del comercio y no guardan un contador de stock editable. La existencia es la suma de movimientos del kardex, limitada en la API a sucursales asignadas a la membresía.
- Cada movimiento es firmado, referencia a empresa, producto, sucursal y operador. No se borran movimientos desde API; los ajustes y reversas futuras deben generar registros trazables.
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
- El 28-11-2026 se aplicó la revisión `20261128_0001` al esquema `public`. Las revisiones `20261130_0002` a `20261130_0005` están versionadas localmente; deben aplicarse en orden en despliegues existentes para habilitar operaciones comerciales.
- Alembic sigue siendo la fuente de verdad. La revisión quedó registrada en `public.alembic_version`; las siguientes migraciones deben agregarse en `backend/app/db/migrations/versions/` y aplicarse en orden.
- La CLI de Supabase no reemplaza la variable `DATABASE_URL` de FastAPI. La contraseña de PostgreSQL no se almacena en este repositorio ni se copió a `backend/.env`.
- El archivo raíz `.env` es local e ignorado por Git. Para que FastAPI opere contra Supabase, completar `DATABASE_URL` con la cadena PostgreSQL del proyecto. La conexión de FastAPI desde el entorno local aún no se ha probado.
- No hay Edge Functions que necesiten secretos propios; no se configuraron secretos de funciones.

## Pendientes antes de datos comerciales/producción

- Decidir/validar aislamiento por filtros de API, Row-Level Security u otra estrategia.
- Reglas de tenant/branch por entidad, índices compuestos, claves únicas tenant-aware e integridad de relaciones.
- Pruebas de downgrade/upgrade desde Alembic con `DATABASE_URL` directo y estrategia de backup/restore.
- Auditoría/retención, transacciones, bloqueo/idempotencia, timezone, tipos monetarios y semillas controladas.
