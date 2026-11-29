# Requisitos funcionales y no funcionales

## Estado de trazabilidad

Los requisitos se agrupan por alcance objetivo y contrastan con el estado del código nuevo. El inventario generado de módulos y rutas muestra únicamente lo presente en `backend/app/modules/`; los módulos comerciales se mantienen como planificados.

| ID | Requisito funcional | Estado verificable |
|---|---|---|
| RF-01 | Autenticar una cuenta con credenciales protegidas y emitir un token de acceso. | Parcial: API y formulario web; requiere identidad previamente provisionada. |
| RF-02 | Seleccionar una membresía propia cuando la cuenta pertenece a más de una empresa. | Implementado en API/UI y probado en API. |
| RF-03 | Derivar empresa, sucursales, roles y permisos desde la membresía validada. | Base implementada y pruebas API; no existe administración UI. |
| RF-04 | Gestionar empresas y sucursales. | Planificado, no implementado. |
| RF-05 | Gestionar usuarios, membresías, roles y permisos. | Modelo base; CRUD/panel y provisión inicial pendientes. |
| RF-06 | Gestionar clientes y proveedores. | Planificado, no implementado. |
| RF-07 | Gestionar productos, categorías, inventario y movimientos de kardex. | Planificado, no implementado. |
| RF-08 | Registrar compras, ventas, facturas, pagos y movimientos de caja con transacciones. | Planificado, no implementado. |
| RF-09 | Gestionar gastos y cuentas por cobrar/pagar. | Planificado, no implementado. |
| RF-10 | Consultar dashboard y reportes basados en operaciones persistidas. | Planificado, no implementado. |
| RF-11 | Administrar planes, límites y suscripciones sin pasarela de pago. | Planificado, no implementado. |

## Requisitos no funcionales

- **RNF-01 Seguridad:** Argon2id para contraseñas; JWT de vida corta; autorización backend y tenant derivado del contexto autenticado.
- **RNF-02 Aislamiento:** claves foráneas compuestas en la asignación de membresías con roles/sucursales de la misma empresa; cada módulo futuro deberá filtrar por tenant.
- **RNF-03 Integridad:** `NUMERIC`/Decimal para dinero y transacciones para documentos financieros e inventario (requisito de diseño aún no implementado en módulos comerciales).
- **RNF-04 Mantenibilidad:** módulos Python, esquemas validados, migraciones Alembic versionadas y componentes Vue/TypeScript.
- **RNF-05 Verificabilidad:** Pytest, análisis estático, chequeo de tipos y build frontend; los resultados se registran con comando y fecha.
- **RNF-06 Accesibilidad adaptable:** UI ajustable a escritorio, tablet y móvil; se requiere revisión manual con tecnologías de asistencia antes de aceptar.
- **RNF-07 Operación:** variables de entorno, logs sin credenciales y comprobaciones de salud.

## Aceptación

Una funcionalidad solo se declara terminada cuando su flujo API/UI es real, autorizado por backend, persiste datos, valida errores y límites, tiene pruebas ejecutadas y documentación actualizada. Un archivo o pantalla aislada no basta.
