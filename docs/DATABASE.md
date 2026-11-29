# Base de datos

## Esquema heredado observado

El DDL principal está en `sql/01_crear_tablas.sql`; declara el esquema PostgreSQL `vita_manager_bd` y tablas de usuario, cliente, producto, factura, venta, abono, inventario, caja, movimiento de caja y auditoría. Usa claves `SERIAL`, relaciones FK y varias restricciones `CHECK`. Los montos principales del DDL usan `DECIMAL`, mientras los TypedDicts de `Modulo/models.py` describen varios montos/precios como `float`.

Hay scripts SQL adicionales de creación, migración y datos demo en `sql/`. Se debe clasificar cada script y revisar su efecto antes de ejecutarlo; no ejecutar automáticamente scripts que contengan `DELETE`, `TRUNCATE`, cambios de esquema u otros efectos persistentes.

## Hallazgos y trabajo pendiente

- `Modulo/models.py` no es una capa ORM; declara TypedDicts de documentación.
- No se identificó Alembic ni un historial de migraciones versionadas en la inspección inicial.
- Inspeccionar unicidad, índices, borrado/cascadas, precisión monetaria, zonas horarias, integridad transaccional, locking e idempotencia.
- Diseñar el destino para empresa, sucursal, bodega, Kardex, auditoría y conservación de documentos sin asumir compatibilidad automática con el legado.
- Planear respaldo, restauración y migración con datos de prueba separados de los reales.

## Objetivo

PostgreSQL con SQLAlchemy 2, esquemas versionados vía Alembic, columnas monetarias `NUMERIC` representadas por `Decimal` en Python, claves/restricciones explícitas e historial trazable de operaciones comerciales. La API será el único punto de acceso para los clientes.
