# Fase 4 — administración SaaS y experiencia (local)

Plan autorizado: (1) acceso global, (2) empresas/sucursales y accesos del comercio, (3) planes versionados, (4) suscripciones y periodos, (5) límites efectivos, (6) experiencia de usuario y (7) verificación integral. Se preserva el ERP existente. Sin pasarelas, Flutter, IA ni cambios en producción.

## Grupo 1 — acceso global

Implementado: `platform_access`, `platform_audit_events`, migración `0015`, API `/platform`, sesiones globales independientes, roles `administrator` y `auditor`, panel global con resumen real, empresas paginadas/buscables, accesos y auditoría. El auditor consulta; solo el administrador puede habilitar o modificar accesos. No hay elevación automática de propietarios de comercios.

JWT global con audiencia derivada `JWT_AUDIENCE:platform`, scope y versión de acceso; no contiene membresía comercial. El backend vuelve a comprobar identidad, rol, estado y versión en cada solicitud. Cambiar acceso o cerrar sesión revoca las sesiones globales previas. No se modifican las membresías ni sesiones comerciales. Cinco contraseñas incorrectas bloquean el login global de la cuenta por 15 minutos; no hay MFA ni rate limit distribuido por IP en esta entrega.

Los cambios globales se serializan mediante un bloqueo transaccional PostgreSQL y vuelven a validar al actor después de obtenerlo. Se impide cambiar el acceso propio desde el panel y eliminar el último administrador activo. La auditoría guarda actor, fuente, motivo y valores de rol/estado, sin tokens, contraseñas ni contenido comercial. No hay borrado de accesos/historial.

Verificación del grupo: **17 pruebas PostgreSQL/migraciones aprobadas**, incluidos cruces de sesión, revocación, bloqueo, auditor de lectura, paginación y degradaciones concurrentes. Regresión completa posterior: **126 pruebas PostgreSQL aprobadas, 88 % de cobertura**, Ruff/formato, mypy (83 fuentes), TypeScript/Vite (88 módulos) y Prettier aprobados. Tres advertencias: deprecación TestClient/httpx y dos limitaciones de reflexión de índices de expresión en SQLite. Estos resultados no sustituyen el cierre integral de la fase.

Comprobación manual en navegador local: inicio de administrador, resumen con consultas reales, directorio, formulario de acceso, cierre de sesión, inicio de auditor, ausencia de acciones de modificación y registro de sesiones en historial. Solo se usaron identidades fixture en un esquema PostgreSQL temporal, eliminado al terminar. No se verificaron todos los tamaños de pantalla ni se ejecutó el aprovisionamiento contra datos reales. No se aplicaron migraciones ni se crearon cuentas en producción.

### Habilitación explícita de cuentas globales

La migración no crea cuentas ni credenciales. Después de aplicar migraciones en el entorno elegido, un operador autorizado puede ejecutar desde `backend/`:

```powershell
.\.venv\Scripts\python.exe -m app.commands.platform_admin --email administrador@ejemplo.com --role administrator --reason "Alta autorizada del equipo propietario"
```

El correo es un ejemplo, no una cuenta creada. El comando exige terminal interactiva, confirmación del entorno y contraseña oculta si la identidad es nueva (mínimo 12 caracteres). Si la cuenta ya existe, conserva su contraseña y membresías. No recibe contraseñas por argumentos, no modifica el código y no crea una empresa. Puede repetirse para cada integrante real del equipo; el panel permite habilitar identidades existentes y administrar sus accesos. Usar primero un `administrator`; `auditor` es de solo lectura.

Acceso web: `/plataforma/iniciar-sesion`. Las sesiones permanecen solo en memoria; recargar requiere autenticarse. Cerrar sesión global revoca todas las sesiones globales de esa cuenta. El token global no permite operar ventas, caja ni datos de un comercio. Nunca ejecutar el comando con una base no revisada.

## Estado de los grupos siguientes

Pendientes de implementación: empresas/sucursales y accesos comerciales (grupo 2), planes versionados (3), suscripciones/periodos/renovaciones/cancelaciones (4), límites y funcionalidades efectivas (5), mejora integral de experiencia (6) y verificación final de fase (7). Esta entrega cierra únicamente el grupo 1. La existencia del panel global no implica que las suscripciones o sus límites estén implementados.
