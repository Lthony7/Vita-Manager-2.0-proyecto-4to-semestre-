<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-11-30T19:11:53-05:00** · Versiones de aplicación: API `0.1.0`, web `0.1.0`. Fuente: manifiestos, migración Alembic y `CHANGELOG.md`.

Migraciones detectadas: `20261128_0001` (Crea el fundamento de identidad y aislamiento por empresa.; anterior `None`; archivo `20261128_0001_identity_tenant_foundation.py`); `20261130_0002` (Añade clientes asociados al comercio.; anterior `20261128_0001`; archivo `20261130_0002_clients.py`); `20261130_0003` (Añade proveedores, catálogo de productos y kardex por sucursal.; anterior `20261130_0002`; archivo `20261130_0003_catalog_inventory.py`); `20261130_0004` (Añade ventas, facturas, pagos y caja.; anterior `20261130_0003`; archivo `20261130_0004_sales_cash.py`); `20261130_0005` (Añade compras y pagos a proveedores.; anterior `20261130_0004`; archivo `20261130_0005_purchases.py`); `20261130_0006` (Añade registro clasificado de gastos.; anterior `20261130_0005`; archivo `20261130_0006_expenses.py`); `20261130_0007` (Catálogo de permisos para módulos y administración inicial.; anterior `20261130_0006`; archivo `20261130_0007_rbac_management.py`); `20261130_0008` (Actualizar a TraceFlow el nombre comercial inicial de la plataforma.; anterior `20261130_0007`; archivo `20261130_0008_traceflow_brand.py`).

Cambios recientes declarados:
- Reemplazadas las marcas visibles y referencias documentales por TraceFlow, renombrados los paquetes de aplicación y retirados los logos antiguos del frontend; la migración Alembic `20261130_0008` actualiza el comercio inicial sin RUC.
- El inicio, la barra superior, el acceso, clientes, la aplicación de escritorio heredada y los comprobantes usan TraceFlow; los nombres de dominios Render y el esquema PostgreSQL heredado se conservan para no romper enlaces ni datos.
- Eliminados el fondo blanco, borde y sombra del contenedor del logo TraceFlow para integrarlo con las superficies; la barra lateral ahora usa un fondo claro para conservar el contraste del logotipo transparente.
- Renovada la identidad web como TraceFlow: logotipo SVG aportado, nombre en acceso, alta, navegación, inicio, título y favicon; paleta azul marino/azul/turquesa centralizada en tokens `--tf-*` y documentada para futuras vistas.
- Añadida la migración Alembic `20261130_0007` con catálogo de permisos para módulos, asignación automática a propietarios existentes y alta inicial.
- Añadida administración tenant scoped de usuarios y roles, asignación validada de roles/sucursales, contraseñas Argon2 y protección de membresías propietarias.
- Aplicación de permisos por módulo a las rutas de clientes, catálogo, inventario, ventas, caja, compras, gastos y dashboard.
- Añadidas vistas web de Usuarios y Roles y permisos, con navegación y guardia de acceso según el perfil autenticado.
<!-- END GENERATED CONTENT -->
