# Fundamentos de seguridad

## Controles incluidos

- JWT firmado HS256, emisor verificado, claims requeridos `sub`, `mid`, `iss`, `iat`, `exp`, expiración configurable (15 min base). Algoritmo limitado en configuración. La clave debe llegar por `JWT_SECRET_KEY` y tener al menos 32 caracteres.
- Las contraseñas se verifican con Argon2id por `argon2-cffi`; la API no las devuelve ni registra. No hay alta de usuarios ni importación de contraseñas desde el legado.
- `HTTPBearer` valida el token. Cada acceso vuelve a consultar usuario/membresía activa, roles y sucursales; revocación por suspensión de membresía surte efecto en solicitudes siguientes.
- Permisos se cargan del backend. `require_permission(code)` rechaza con 403 si la membresía no tiene el permiso.
- Tenant se obtiene de `membership_id` firmado y vinculado a `user_id`; el header/campo empresa enviado por cliente no interviene. Claves foráneas compuestas impiden asociar roles/sucursales de otra empresa.
- Secretos externos a Git, errores 500 sin detalles internos, logs de método/path/status/duración sin cuerpo ni headers de autenticación, parámetros SQL ocultos en logs de engine.
- CORS solo permite orígenes configurados en `CORS_ORIGINS`; el ejemplo lista loopback de desarrollo.

## Riesgo previo del repositorio

La aplicación heredada contiene credenciales de PostgreSQL y ejemplos de contraseñas en texto plano dentro de archivos/historial ya publicados. Rotar/revocar credenciales expuestas antes de conectar cualquier entorno real. El código nuevo no elimina esas copias históricas; la limpieza de historial requiere coordinarse aparte.

## No incluido; no declarar listo para producción

La salida web descarta el JWT solo en memoria del cliente. Se implementó un alta inicial de una sola vez protegida por clave de entorno para la empresa y sus tres propietarios; no hay alta general ni recuperación de contraseñas, administración web continua de usuarios/roles, revocación inmediata de JWT, rate limit/brute force, MFA, refresh tokens, cookies HttpOnly/CSRF, auditoría persistente, pruebas externas, hardening de PostgreSQL ni row-level security. Antes de usar datos reales se deben definir, implementar y probar los controles faltantes con threat model.
