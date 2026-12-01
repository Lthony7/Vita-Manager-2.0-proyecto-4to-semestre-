# Evolución y funcionalidades pendientes

## Orden funcional comprometido

1. Autenticación y gestión de usuarios.
2. Empresas y sucursales.
3. Roles y permisos.
4. Clientes y proveedores.
5. Productos y categorías.
6. Inventario y kardex.
7. Compras y detalles de compra.
8. Ventas y detalles de venta.
9. Facturas y pagos.
10. Caja y movimientos.
11. Gastos.
12. Cuentas por cobrar y pagar.
13. Dashboard y reportes.
14. Planes y suscripciones.

Los módulos se desarrollan por entregas con modelo, migración, esquema, regla, endpoint autorizado, UI, pruebas y documentación. No hay datos simulados como reemplazo de operaciones reales. Ventas, pagos, caja e inventario requieren transacciones, trazabilidad, importes Decimal/NUMERIC y movimientos compensatorios ante anulaciones.

## Pendientes transversales

- Provisión inicial segura de empresa, sucursal, usuario administrador, roles y permisos.
- Administración de cuentas, recuperación, sesiones y endurecimiento de seguridad.
- Aislamiento tenant probado para cada módulo y decisión sobre RLS.
- Prueba con PostgreSQL real, estrategia de backup/restore y despliegue.
- Interfaz adaptable validada en dispositivos y accesibilidad.
- Actualización desde datos heredados con conciliación, sin alterar su base original.

## Fuera de alcance presente

inteligencia artificial, motores predictivos, API de inteligencia artificial, aplicación Android/Flutter y pasarelas/cobros automáticos no se implementan en esta etapa. Las suscripciones iniciales no deberán procesar pagos automáticos.
