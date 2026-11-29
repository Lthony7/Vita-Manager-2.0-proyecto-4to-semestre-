# Seguridad y protección de datos

## Controles implementados

- Contraseñas verificadas con Argon2id y JWT HS256 de duración breve.
- Contexto de empresa/sucursal/roles/permisos reconstruido desde membresía activa en base de datos en cada solicitud protegida.
- Rechazo de membresía que no corresponde a usuario autenticado; permisos evaluados en backend.
- Claves foráneas compuestas para asignar roles y sucursales dentro de la empresa correspondiente.
- Configuración de secretos mediante entorno, errores internos genéricos y logs sin credenciales.

## Límites actuales

La UI guarda el token solo en memoria; la salida limpia el estado local, pero no revoca inmediatamente un JWT ya emitido. No hay refresh tokens, cookies HttpOnly, MFA, limitación de intentos, recuperación de cuenta, registro web de usuarios, auditoría persistente, RLS, TLS configurado ni revisión de penetración. Las credenciales históricas del proyecto de escritorio deben rotarse; el historial remoto no queda saneado al añadir nuevos archivos.

La API nueva todavía no gestiona datos comerciales y no debe exponerse con datos reales hasta completar aprovisionamiento, threat model y controles pendientes.
