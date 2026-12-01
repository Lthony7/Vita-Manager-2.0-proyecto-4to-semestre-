# Fundamentos de seguridad

## Controles incluidos

- JWT firmado HS256, emisor y audiencia verificados, claims requeridos `sub`, `mid`, `iss`, `aud`, `iat`, `exp`, expiración configurable (15 min base). Algoritmo limitado en configuración. La clave debe llegar por `JWT_SECRET_KEY` y tener al menos 32 caracteres.
- Las contraseñas se verifican con Argon2id por `argon2-cffi`; la API no las devuelve ni registra. El alta inicial y la administración de usuarios generan hashes; no se importan contraseñas del legado.
- `HTTPBearer` valida el token. Cada acceso vuelve a consultar usuario/membresía activa, roles y sucursales; revocación por suspensión de membresía surte efecto en solicitudes siguientes.
- Permisos se cargan del backend. `require_permission(code)` rechaza con 403 si la membresía no tiene el permiso.
- Tenant se obtiene de `membership_id` firmado y vinculado a `user_id`; el header/campo empresa enviado por cliente no interviene. Claves foráneas compuestas impiden asociar roles/sucursales de otra empresa.
- Secretos externos a Git, errores 500 sin detalles internos, logs de método/path/status/duración sin cuerpo ni headers de autenticación, parámetros SQL ocultos en logs de engine.
- CORS solo permite orígenes configurados en `CORS_ORIGINS`; el ejemplo lista loopback de desarrollo.

## Riesgo previo del repositorio

La aplicación heredada contiene credenciales de PostgreSQL y ejemplos de contraseñas en texto plano dentro de archivos/historial ya publicados. Rotar/revocar credenciales expuestas antes de conectar cualquier entorno real. El código nuevo no elimina esas copias históricas; la limpieza de historial requiere coordinarse aparte.

## Límites vigentes; no declarar listo para producción

La salida de la sesión comercial descarta el JWT en memoria; las solicitudes posteriores comprueban usuario, membresía, empresa, sucursales y permisos. Existe administración comercial de usuarios/roles y auditoría de operaciones. La sesión global de fase 4 añade revocación por versión y bloqueo temporal por cuenta. Siguen pendientes recuperación de contraseñas, rate limit distribuido por IP, MFA, refresh tokens, cookies HttpOnly/CSRF, pruebas externas, hardening de PostgreSQL y row-level security. La cobertura automatizada no acredita por sí sola preparación para producción.

## Acceso global — fase 4, grupo 1

Ser propietario de un comercio no habilita el panel global. El acceso se provisiona explícitamente por CLI y después puede administrarlo otro administrador global. Roles limitados a `administrator` y `auditor`; la audiencia global, scope, versión, identidad y estado se validan en backend. Los tokens no contienen `mid`, duran como máximo 15 minutos y no permiten operar datos comerciales. Las sesiones del frontend permanecen en memoria y sus errores 401 se procesan por separado.

Cinco contraseñas incorrectas bloquean el login global de la cuenta durante 15 minutos; los errores no revelan si existe acceso global. Los cambios de permisos y el cierre de sesión incrementan la versión, invalidando sesiones globales anteriores. Las modificaciones se serializan y vuelven a autorizar al actor dentro del bloqueo; no se permite cambiar el propio acceso desde el panel ni quitar el último administrador activo. El operador de CLI requiere acceso previo al servidor/base y no recibe contraseñas en argumentos. No se provisionaron cuentas reales durante esta entrega.

`platform_audit_events` registra cambios y sesiones sin secretos ni contenido financiero del comercio. El administrador/auditor consulta metadatos de empresas, sin acceso implícito a ventas, caja o reportes comerciales. Consultar [pruebas y limitaciones](../development/FASE_4_SAAS.md).


## Fase 2 vigente

Consultar [controles, pruebas y límites de estabilización](../development/FASE_2_ESTABILIZACION.md). Administración de usuarios/roles reservada a propietarios; las rutas comerciales validan permisos y sucursales en el servidor, incluso al repetir operaciones. La revisión del historial detectó una contraseña literal del legado en `29910ee`: solicitar rotación si sigue vigente; retirar del árbol actual no la elimina del historial.
