<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-11-30T13:45:20-05:00** · Versiones de aplicación: API `0.1.0`, web `0.1.0`. Fuente: manifiestos, migración Alembic y `CHANGELOG.md`.

Migraciones detectadas: `20261128_0001` (Crea el fundamento de identidad y aislamiento por empresa.; anterior `None`; archivo `20261128_0001_identity_tenant_foundation.py`); `20261130_0002` (Añade clientes asociados al comercio.; anterior `20261128_0001`; archivo `20261130_0002_clients.py`); `20261130_0003` (Añade proveedores, catálogo de productos y kardex por sucursal.; anterior `20261130_0002`; archivo `20261130_0003_catalog_inventory.py`); `20261130_0004` (Añade ventas, facturas, pagos y caja.; anterior `20261130_0003`; archivo `20261130_0004_sales_cash.py`); `20261130_0005` (Añade compras y pagos a proveedores.; anterior `20261130_0004`; archivo `20261130_0005_purchases.py`); `20261130_0006` (Añade registro clasificado de gastos.; anterior `20261130_0005`; archivo `20261130_0006_expenses.py`).

Cambios recientes declarados:
- Corregida la URL de Alembic: `str(SQLAlchemy URL)` ocultaba la contraseña como `***`, por lo que las migraciones fallaban aunque `DATABASE_URL` de Render tuviera la clave vigente. Se conserva la credencial solo en la configuración en memoria; para el Transaction pooler se desactivan prepared statements y el pool cliente.
- Añadidos módulos web de Ventas/Facturas, pagos, caja y Compras/Cuentas por pagar. Las operaciones son tenant/sucursal scoped, monetarias `NUMERIC`, con idempotencia y actualización transaccional del kardex/caja.
- Añadidas revisiones Alembic `20261130_0004` (ventas/caja) y `20261130_0005` (compras/pagos a proveedor); SQL offline comprobado hasta `head`, pendientes de aplicar en Supabase/Render.
- Añadidas pantallas de ventas y caja; la pantalla de compras registra recepción, kardex y pagos a proveedor usando el catálogo real.
- Añadido registro clasificado de gastos con comprobante opcional ligado a caja y endpoint de resumen real del dashboard; revisión Alembic `20261130_0006`.
- Añadidas pantallas de compras y gastos; el inicio muestra ventas reales, cuentas pendientes, alertas de stock y clientes.
- Pruebas locales: 26 passed, 1 skipped (PostgreSQL de integración requiere `TEST_DATABASE_URL`); Ruff, mypy, TypeScript, formato, build y generación SQL de migraciones pasan.
- Recuperados el logo y el icono del legado y añadidos a la web en cabecera/inicio de sesión; el inicio ahora presenta el comercio y los módulos realmente disponibles.
<!-- END GENERATED CONTENT -->
