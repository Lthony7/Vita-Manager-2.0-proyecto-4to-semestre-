# API inicial

Prefijo: `/api/v1`. FastAPI publica OpenAPI/Swagger en `/docs` y ReDoc en `/redoc`.

| Método y ruta | Acceso | Resultado |
|---|---|---|
| `GET /` | Público | Nombre API y enlace OpenAPI |
| `GET /api/v1/system/health/live` | Público | Proceso activo, sin consultar DB |
| `GET /api/v1/system/health/ready` | Público | `SELECT 1` para probar sesión/conectividad DB; 503 cuando falta conexión/configuración |
| `POST /api/v1/auth/token` | Público | Valida correo/contraseña Argon2 y emite token para membresía propia; si hay varias, devuelve opciones para selección |
| `GET /api/v1/auth/me` | Bearer JWT y membresía activa | Perfil y contexto empresa/sucursales/roles/permisos calculado en backend |

La aplicación web ofrece el formulario `/iniciar-sesion`, selección del comercio y salida local. El token permanece en memoria de la pestaña; al recargar se solicita autenticarse de nuevo. El `POST /auth/token` recibe email y password, y opcionalmente `membership_id` al escoger comercio.

El aprovisionamiento inicial está disponible una sola vez mediante `GET /auth/initial-setup` y `POST /auth/initial-setup`. Requiere `INITIAL_ADMIN_SETUP_KEY` (secreto de al menos 32 caracteres), y crea la empresa, sucursal y exactamente tres cuentas propietarias con claves individuales. Solo se habilita mientras no haya usuarios en la base y una vez completado queda cerrado. El secreto debe retirarse del entorno tras el alta. Esto no reemplaza la futura administración de usuarios/empresas desde el panel.

## Selección tenant en login

```json
{
  "email": "usuario@ejemplo.com",
  "password": "contraseña",
  "membership_id": "uuid-opcional-de-una-membresia-del-usuario"
}
```

`membership_id` es una selección, no prueba de autorización: el backend comprueba contraseña, usuario, membresía activa y pertenencia. Para más de una membresía activa, sin `membership_id` devuelve una lista de membresías propias. El JWT incluye `sub` (user UUID) y `mid` (membership UUID); en cada endpoint futuro se consultará el estado vigente. No hay parámetro `company_id` para seleccionar el tenant.

## Errores

Formato base `{ "error": { "code": "...", "message": "..." } }`. Se manejan validaciones (422), HTTP errors, errores inesperados (500 genérico) y errores de conexión/readiness. No se envían stack traces ni valores secretos al cliente.

No existen rutas CRUD de comercio, productos, ventas u otras funciones comerciales en esta base.
