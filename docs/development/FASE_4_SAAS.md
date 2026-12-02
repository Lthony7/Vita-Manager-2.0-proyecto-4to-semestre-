# Fase 4 — administración SaaS y experiencia (local)

Plan autorizado: (1) acceso global, (2) empresas/sucursales y accesos del comercio, (3) planes versionados, (4) suscripciones y periodos, (5) límites efectivos, (6) experiencia de usuario y (7) verificación integral. Se preserva el ERP existente. Sin pasarelas de pago, Flutter, IA ni cambios en producción.

Estado: **grupos 1 a 7 implementados y verificados localmente**. La migración local llega a `20261130_0016`. No se aplicaron migraciones ni se publicaron cambios en producción.

## Grupo 1 — acceso global

Implementado: `platform_access`, `platform_audit_events`, migración `0015`, API `/platform`, sesiones globales independientes, roles `administrator` y `auditor`, panel global con resumen real, empresas paginadas/buscables, accesos y auditoría. El auditor consulta; solo el administrador puede habilitar o modificar accesos. No hay elevación automática de propietarios de comercios.

JWT global con audiencia derivada `JWT_AUDIENCE:platform`, scope y versión de acceso; no contiene membresía comercial. El backend vuelve a comprobar identidad, rol, estado y versión en cada solicitud. Cambiar acceso o cerrar sesión revoca las sesiones globales previas. No se modifican las membresías ni sesiones comerciales. Cinco contraseñas incorrectas bloquean el login global de la cuenta por 15 minutos; no hay MFA ni rate limit distribuido por IP en esta entrega.

Los cambios globales se serializan mediante un bloqueo transaccional PostgreSQL y vuelven a validar al actor después de obtenerlo. Se impide cambiar el acceso propio desde el panel y eliminar el último administrador activo. La auditoría guarda actor, fuente, motivo y valores de rol/estado, sin tokens, contraseñas ni contenido comercial. No hay borrado de accesos/historial.

### Habilitación explícita de cuentas globales

La migración no crea cuentas ni credenciales. Después de aplicar migraciones en el entorno elegido, un operador autorizado puede ejecutar desde `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.commands.platform_admin --email administrador@ejemplo.com --role administrator --reason "Alta autorizada del equipo propietario"
```

El correo es un ejemplo, no una cuenta creada. El comando exige terminal interactiva, confirmación del entorno y contraseña oculta si la identidad es nueva (mínimo 12 caracteres). Si la cuenta ya existe, conserva su contraseña y membresías. No recibe contraseñas por argumentos, no modifica el código y no crea una empresa. Puede repetirse para cada integrante real del equipo; el panel permite habilitar identidades existentes y administrar sus accesos. Usar primero un `administrator`; `auditor` es de solo lectura.

Acceso web: `/plataforma/iniciar-sesion`. Las sesiones permanecen solo en memoria; recargar requiere autenticarse. Cerrar sesión global revoca todas las sesiones globales de esa cuenta. El token global no permite operar ventas, caja ni datos de un comercio. Nunca ejecutar el comando con una base no revisada.

## Grupo 2 — empresas, sucursales y accesos del comercio

Implementado en `/api/v1/platform/companies`:

- Alta de empresa con propietario existente o cuenta nueva, sucursal inicial, RUC opcional único y estado activo/suspendido.
- Edición de empresa, alta/edición de sucursales y asignación de membresías con roles y sucursales de la misma empresa.
- Suspensión conserva documentos y bloquea el contexto comercial; no hay borrado físico.
- Toda modificación exige administrador, motivo, bloqueo transaccional y auditoría con valores antes/después.
- La empresa se deriva de la membresía autenticada en las rutas comerciales; el cliente no puede enviar `company_id` como autorización.

## Grupo 3 — planes versionados

Migración `20261130_0016`:

- `plans`: catálogo global con código único, nombre, descripción y estado.
- `plan_versions`: versiones inmutables con precio mensual `NUMERIC(12,2)`, periodicidad de 1, 3, 6 o 12 meses, límites y funcionalidades.
- Al cambiar precio, límites o funcionalidades se crea una versión nueva. Una versión asignada no se reescribe.
- Límites: usuarios activos, sucursales activas y productos activos. `NULL` significa sin límite.
- Funcionalidades: clientes/proveedores, catálogo, inventario, ventas/devoluciones, compras, caja, gastos y reportes. Se validan dependencias (`ventas` exige catálogo y clientes; compras e inventario exigen catálogo).
- El plan puede desactivarse sin alterar suscripciones existentes; una versión no disponible no puede asignarse a nuevas suscripciones.
- No se crean planes, cuentas ni suscripciones automáticamente.

API: `GET/POST /platform/plans`, `PUT /platform/plans/{id}`, `GET /platform/plans/{id}`, `POST /platform/plans/{id}/versions` y `GET /platform/plans/versions/available`. El auditor solo lee.

## Grupo 4 — suscripciones y periodos

- Una suscripción por empresa, con versión de plan, estado, inicio, fin, renovación automática y cancelación al vencimiento.
- `subscription_periods` registra cada periodo con inicio, fin, importe (`precio mensual × meses`) y estado. No hay pasarela ni cobro real: el importe es administrativo y auditable.
- Estados persistidos: `active`, `trial`, `past_due`, `canceled`, `expired`. La asignación permite iniciar en `active`, `trial` o `past_due`; los tres permiten acceso hasta el fin. El estado efectivo se calcula con la fecha: una suscripción vencida o cancelada deja de permitir acceso comercial.
- Renovación: genera el siguiente periodo desde el fin vigente o desde hoy si ya venció; reactiva una suscripción cancelada/vencida. Es una acción administrativa: no hay cobro ni renovación automática. `auto_renew` queda como preferencia visible para una integración futura.
- Cancelación: al vencimiento conserva acceso hasta el fin; inmediata bloquea el acceso comercial.
- Cambio de plan: cierra el periodo vigente y abre uno nuevo, salvo que el cambio ocurra el mismo día de inicio, en cuyo caso actualiza el periodo aún abierto. Se rechazan solapamientos.
- Reactivación el mismo día tras una cancelación inmediata: reutiliza el periodo cancelado/cerrado de esa fecha en lugar de duplicarlo; renovar también reutiliza un periodo futuro cancelado si coincide con la fecha de inicio.
- Bloqueo transaccional y auditoría (`subscription_assigned`, `subscription_renewed`, `subscription_canceled`).
- Una empresa sin suscripción conserva acceso completo heredado (decisión para no romper comercios existentes). El panel permite asignarle un plan; el estado se muestra como `unsubscribed`.

API: `GET /platform/subscriptions`, `GET/PUT /platform/companies/{id}/subscription`, `POST /platform/companies/{id}/subscription/renew`, `POST /platform/companies/{id}/subscription/cancel` y `GET /subscription` para el comercio autenticado.

## Grupo 5 — límites y funcionalidades efectivas

- Límites efectivos desde la versión del plan. El uso cuenta solo registros activos: membresías activas, sucursales activas y productos activos.
- Validación al crear/reactivar sucursales, crear productos y crear/reactivar membresías. Al alcanzar el límite se responde `409` con código `plan_limit_reached` y mensaje en español.
- Disminuir un límite no borra datos existentes: las operaciones nuevas quedan bloqueadas hasta ampliar el plan o desactivar recursos.
- Funcionalidades: el backend rechaza permisos de módulos no incluidos con `403 module_not_in_plan`; la web oculta esos módulos y el acceso directo se redirige al inicio.
- Suscripción vencida o cancelada: el contexto comercial responde `403 subscription_inactive`; la web muestra el mensaje de la API.
- El perfil autenticado expone `subscription_status` y `features` para que la navegación refleje el plan efectivo.
- El propietario conserva su bypass de permisos, pero **no** evita los límites ni las funcionalidades del plan.

## Grupo 6 — experiencia de usuario

- Nuevas vistas globales `/plataforma/planes` y `/plataforma/suscripciones`.
- Planes: alta, edición, versiones, límites, funcionalidades y precios reales.
- Suscripciones: filtros por empresa/estado/plan, detalle de uso, funcionalidades, periodos y acciones de asignar, renovar y cancelar.
- La ficha de empresa muestra plan, estado y vencimiento; el enlace a la suscripción ya no apunta a una ruta inexistente.
- El inicio del comercio muestra plan, estado y uso de límites.
- Estilos de estado y detalle reutilizan la identidad visual; sin datos simulados ni botones sin función.
- El resumen global añade suscripciones activas, vencimientos en 30 días, empresas sin suscripción e ingreso recurrente mensual.

## Grupo 7 — verificación integral

Ejecutado localmente:

- `pytest -q`: **129 aprobadas, 8 omitidas**, cobertura 89 % en SQLite. Las omitidas son comprobaciones específicas PostgreSQL (concurrencia, valoración, conexión real) por no existir `TEST_DATABASE_URL` ni Docker en este entorno.
- `ruff check app tests`: aprobado.
- `ruff format --check app tests`: aprobado.
- `mypy app`: aprobado (91 fuentes).
- `npm run typecheck`, `npm run build` y `npm run format:check`: aprobados.
- Migración completa sobre SQLite temporal hasta `20261130_0016`: aprobada.
- Pruebas nuevas de planes, versiones, asignación, renovación, cancelación, vencimiento, límites, funcionalidades, auditoría, aislamiento y perfil.

Pendiente antes de producción:

- Ejecutar la suite PostgreSQL/CI con `TEST_DATABASE_URL`.
- Verificar en navegador local los flujos de planes, suscripciones, empresa y comercio en escritorio/tablet/móvil.
- Confirmar `alembic current` en producción y aplicar `0016` con respaldo previo.
- Revisar la suscripción de los comercios existentes antes de aplicar límites; hoy quedan sin suscripción y con acceso completo.

## Riesgos y decisiones registradas

- No hay pasarela de pago: renovar no cobra. El importe del periodo es un registro administrativo; una integración de cobros queda fuera de alcance.
- No hay tarea programada que persista `expired`: el estado efectivo se calcula en cada consulta y el acceso se bloquea igualmente.
- No hay prorrateo al cambiar de plan; se cierra el periodo y se registra el nuevo importe.
- No se eliminan planes, versiones, suscripciones, periodos ni auditoría.
- Fechas de suscripción en calendario local del servidor; no se usan marcas horarias para el corte de vigencia.
- La moneda queda fijada en USD para esta fase.
- Los límites no reservan cupo entre transacciones concurrentes de comercio: el bloqueo transaccional cubre cambios de plataforma; las altas comerciales se validan contra el uso actual. La suite PostgreSQL debe confirmar el comportamiento concurrente antes de producción.
