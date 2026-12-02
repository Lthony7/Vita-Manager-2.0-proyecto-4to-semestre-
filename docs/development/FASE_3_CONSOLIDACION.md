# Fase 3 — consolidación incremental (local)

## Grupo 1: clientes y proveedores

Estados y reactivación, historial comercial con ámbito de sucursal, consulta de documentos, auditoría de altas/cambios de campos/bajas. Proveedores paginados. Migración `0010`. Verificación inicial: 11 pruebas PostgreSQL aprobadas. Se mantienen los registros históricos.

## Grupo 2: catálogo

Duplicados normalizados por empresa, estados/reactivación, historial de precios y costos de referencia, unidad protegida cuando tiene kardex. `catalog:read` separado de escritura y botones condicionados por permisos. Selectores recorren todas las páginas. Migración `0011`: colisiones existentes requieren revisión antes de migrar; no se fusionan productos automáticamente. 11 pruebas PostgreSQL aprobadas y build web aprobado.

## Grupo 3: inventario

- Cantidades `NUMERIC(18,3)` y política explícita por producto; unidades enteras rechazan fracciones en inventario, compras, ventas y mínimos. La política y unidad quedan protegidas después del primer movimiento.
- Existencias derivadas del kardex por empresa/sucursal; mínimos específicos con fallback al catálogo. Dashboard cuenta productos con stock bajo en alguna sucursal autorizada.
- Costo promedio ponderado `NUMERIC(18,6)` por sucursal, actualizado en la transacción y con el bloqueo del producto. Compras y entradas documentadas aportan costo; salidas conservan el promedio. Cada nueva línea de venta guarda el costo de salida.
- Las existencias anteriores sin costo no reciben el precio actual como costo inventado. Su valoración permanece desconocida hasta agotarlas y registrar nuevas entradas documentadas. Cambiar el costo de referencia del catálogo no revaloriza existencias.
- Auditoría transaccional de movimientos, origen, actor y cantidades; kardex paginado de 50 registros con filtros de sucursal/fechas. Vista de stock/valoración/mínimos por sucursal.
- Migración `0012` no ofrece downgrade que trunque fracciones. Respaldar y probar restauración antes de un despliegue futuro. La aplicación de producción no fue alterada.

Verificación local: 47 pruebas de valoración/aislamiento/estabilización aprobadas; luego 15 pruebas de inventario, concurrencia fraccionaria, ventas/caja y migración SQLite aprobadas. TypeScript/Vite: 74 módulos compilados. Advertencias: Starlette/httpx y reflexión de índices de expresiones en SQLite; la migración recrea el índice afectado por la reconstrucción SQLite. La comparación real de modelos/migraciones PostgreSQL pasó. Validación visual y prueba de carga de producción pendientes.

## Grupo 4: caja y gastos

Historial paginado de sesiones, arqueo con explicación obligatoria cuando hay diferencia, auditoría de apertura/cierre y registro financiero. Compensación de movimientos manuales y anulación de gastos, ambos idempotentes. La compensación se registra en una caja abierta de la misma sucursal; no altera importes del cierre original. Los pagos solo se corrigen mediante su documento de origen. Los egresos en efectivo se rechazan si exceden el efectivo disponible; transferencias/tarjetas no alteran el efectivo. Gastos conservados con estado, filtros y paginación. Migración `0013`.

11 pruebas PostgreSQL del grupo, integración comercial y migraciones aprobadas; TypeScript/Vite aprobado (76 módulos). Falta validación visual. No se modificó producción.

## Grupos 5 y 6: compras y ventas

Se conservan registros, líneas y pagos originales. Se añaden vencimientos opcionales, historial financiero paginado, devoluciones parciales, anulación de cantidades restantes, reembolsos parciales y saldo a favor explícito. Compras devueltas requieren existencias disponibles; ventas devueltas reingresan al costo histórico de su línea, desconocido si no existe evidencia. Los pagos se limitan al saldo neto después de devoluciones; los reembolsos al saldo a favor y requieren caja abierta en la sucursal original.

La devolución reduce la deuda antes de generar saldo a favor. No registra dinero ficticio: el operador debe registrar el reembolso realmente entregado/recibido por separado. Las salidas a proveedores usan el costo promedio del inventario; el crédito comercial usa el importe proporcional del documento original. No hay emisión tributaria SRI ni integración con pasarela bancaria en esta fase.

Motor transaccional compartido, modelos con relaciones de empresa, bloqueo del documento/productos y claves idempotentes. Migración `0014`. Interfaz reutilizable en Compras/Ventas, filtros y paginación de documentos. Verificación: 10 pruebas PostgreSQL de devoluciones e historial aprobadas (incluye concurrencia, saldos, reembolsos y rollback al faltar stock); build web aprobado (78 módulos). No se modificó producción.

## Grupo 7: reportes y dashboard

Nueve reportes: ventas, compras, inventario actual, gastos, márgenes brutos, cuentas por cobrar, cuentas por pagar, arqueos de caja y resultados por sucursal. Filtros por fechas/sucursal, paginación de 50, totales del conjunto completo y exportación CSV con protección frente a fórmulas en texto. Interfaz bajo permiso `reports:read`; no se añaden servicios ni tablas de reportes.

Saldos incluyen devoluciones y reembolsos. Márgenes usan costos de salida históricos; los costos/márgenes desconocidos propagan `null`. Los informes documentales seleccionan por fecha de emisión y muestran el saldo vigente. Inventario es una consulta actual, sin reconstrucción de valoración por fecha. Los resultados por sucursal no incluyen impuestos, depreciación ni diferencias contables por devolución al proveedor. El dashboard descuenta devoluciones en la fecha de registro. Los límites del día se calculan en UTC−5 y se convierten a UTC para consultar tanto PostgreSQL como SQLite.

Revisión de integración: botones de historial/reactivación conectados en Clientes; el catálogo permite conservar relaciones desactivadas existentes, pero rechaza asignarlas a productos nuevos o cruzarlas entre empresas. La documentación de API/esquema/arquitectura refleja estas reglas.

La revisión final conectó los filtros de fecha de Compras a su consulta real. Los listados de documentos, caja, gastos y kardex normalizan instantes a UTC, rechazan fechas sin zona e intervalos invertidos. Se añadieron regresiones específicas para el límite de día ecuatoriano y estos filtros; la limpieza SQLite cierra su base en memoria sin desactivar claves foráneas.

## Roles y permisos

Los propietarios pueden crear, consultar y editar roles personalizados asignando permisos existentes del catálogo. También pueden eliminar roles personalizados que no estén asignados a ninguna membresía; los roles asignados deben reasignarse primero y los roles del sistema no se pueden editar ni eliminar. Los cambios se aplican desde la API dentro del comercio autenticado.

## Verificación integral

Resultados finales del 30 de noviembre de 2026, registrados en `docs/_generated/verification.json` y `docs/09_PRUEBAS/PRUEBAS.md`:

| Comprobación ejecutada | Resultado |
|---|---|
| Pytest completo con PostgreSQL 18 temporal local | **111 passed**, 3 advertencias, 200,57 s |
| Cobertura del backend | **88 %** (2932 sentencias, 342 sin cubrir) |
| Pytest completo con SQLite en memoria | **104 passed, 7 skipped**, 3 advertencias; los 7 casos requieren PostgreSQL y sí pasan allí |
| Ruff y formato Python | Aprobados |
| mypy | Aprobado, 74 archivos fuente |
| TypeScript y Vite | Aprobados, 80 módulos compilados |
| Prettier | Aprobado |

Se usa un esquema PostgreSQL único por prueba; ninguna prueba hereda credenciales de `.env`. La ruta SQLite usa una base efímera por prueba con claves foráneas activas, eliminada al cerrar su pool. Se verificaron migraciones hasta `20261130_0014`, correspondencia con modelos, concurrencia, rollback, aislamiento y reintentos. Las advertencias son la deprecación de TestClient/httpx de Starlette y la reflexión limitada de índices de expresiones en SQLite; no se omitieron esos índices del esquema PostgreSQL.

Durante el cierre se corrigieron el desfase UTC del dashboard, la limpieza de SQLite con movimientos autorreferenciados y una prueba que asumía orden temporal entre eventos SQLite creados en el mismo segundo. La prueba ahora identifica la acción de actualización y verifica sus valores, sin depender del orden UUID.

## Límites y comprobaciones antes de producción

- Validación visual de escritorio/tablet/móvil y recorridos completos con usuarios de prueba; la compilación TypeScript no sustituye esta validación.
- Prueba de carga, exportaciones grandes, respaldo/restauración y ensayo de migración sobre copia controlada de los datos reales. No se verificó Docker en este equipo porque no está disponible.
- Revisar colisiones de catálogo antes de `0011`; conservar respaldo. `0012`–`0014` impiden downgrade destructivo. No ejecutar migraciones con los comandos de pruebas sobre producción.
- La información histórica sin costo permanece desconocida. No hay importación automática del legado ni alteración de sus datos.
- Administración SaaS central, planes/suscripciones, emisión electrónica SRI, conciliación bancaria automática, Flutter e IA no forman parte de esta fase. La conciliación implementada es el arqueo de efectivo con diferencia y explicación.
- Se mantiene el riesgo histórico de credenciales señalado en fase 2; requiere rotación si aún estuvieran vigentes. No se copiaron ni publicaron valores secretos.

Los cambios permanecen locales. No se publicaron commits, no se hizo push/despliegue y no se ejecutaron migraciones en producción.

## Recorrido de aceptación visual pendiente

En un entorno local de pruebas, no con datos reales: iniciar sesión con propietario y con un rol limitado; comprobar acceso al catálogo y rechazo de acciones no autorizadas. Registrar cliente/proveedor/producto, comprar existencias fraccionarias, abrir caja, vender, abonar, devolver parcialmente y registrar el reembolso real de prueba. Verificar kardex, saldo neto, efectivo y auditoría; cerrar caja con diferencia explicada, abrir otra y compensar un gasto sin modificar el cierre anterior. Consultar los nueve reportes, filtrar sucursal/fecha y abrir el CSV. Repetir navegación, formularios y header fijo en escritorio, tablet y móvil. Este recorrido de navegador no se ha ejecutado como parte de las pruebas automatizadas.
