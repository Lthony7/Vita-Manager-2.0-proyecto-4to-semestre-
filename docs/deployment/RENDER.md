# Despliegue en Render

## Servicios publicados

| Servicio | URL | Tipo |
| --- | --- | --- |
| Web | <https://vita-manager-web.onrender.com> | Render Static Site |
| API | <https://vita-manager-2-0.onrender.com> | Render Web Service (FastAPI) |

La aplicación web utiliza la API mediante `/api/v1`. El endpoint `/api/v1/system/health/ready` confirma la disponibilidad de la aplicación y la conexión de base de datos.

## Sitio estático (frontend)

- Repositorio: `Lthony7/Vita-Manager-2.0-proyecto-4to-semestre-`
- Rama: `main`
- Directorio raíz: `frontend`
- Comando de compilación: `npm ci && npm run build`
- Directorio publicado: `dist`
- Variable de compilación: `VITE_API_BASE_URL=https://vita-manager-2-0.onrender.com/api/v1`
- Reescritura SPA: `/*` → `/index.html` (acción `Rewrite`), para que las rutas del cliente como `/iniciar-sesion` funcionen al abrirse directamente.

## API (backend)

- Variable CORS: `CORS_ORIGINS=["https://vita-manager-web.onrender.com"]`.
- `DATABASE_URL` debe ser la URI PostgreSQL completa de Supabase, copiada desde **Connect** y guardada como secreto únicamente en el servicio API de Render. Se aceptan los esquemas `postgres://` y `postgresql://`; ambos se normalizan a Psycopg 3. Para el pooler compartido, el usuario lleva la referencia del proyecto (`postgres.<project-ref>`); reemplaza solo el marcador de contraseña y codifica los caracteres reservados de URL. Nunca publiques la URI.
- Si se usa el Transaction pooler (puerto `6543`), el backend selecciona `NullPool` y Psycopg desactiva las sentencias preparadas. Alembic conserva la contraseña al renderizar la URL en su configuración interna; no la registra en logs.
- Para habilitar temporalmente el alta única de tres propietarios, definir `INITIAL_ADMIN_SETUP_KEY` en Render con un secreto aleatorio de al menos 32 caracteres. Tras el alta exitosa de los tres usuarios, retirar esta variable y volver a desplegar. El endpoint se cierra también automáticamente cuando ya existe cualquier usuario.
- La API debe mantener sus otras variables requeridas (por ejemplo, entorno y clave de firma JWT) definidas en el panel de Render. No documentar aquí los valores secretos.

## Cambios y verificación

La entrega web actual oculta la administración global: el login comercial ya no enlaza a ella y las rutas `/plataforma` redirigen al acceso comercial. La API global conserva sus permisos y el código podrá retomarse en una fase posterior. La revisión Alembic nueva `20261204_0017` añade el tipo de identificación de clientes; verificar que el servicio API aplique `alembic upgrade head` y que readiness responda antes de probar los formularios actualizados. No se deben interpretar los pasos históricos de la revisión `0016` como confirmación del estado remoto actual.

Los servicios están conectados a la rama `main`. Al publicar un cambio de código en esa rama, Render puede construir y desplegar los servicios según la configuración del servicio. Tras cualquier cambio de variables de entorno, confirmar que el nuevo despliegue haya finalizado correctamente.

El último intento antes de la corrección de conexión falló antes de iniciar FastAPI al ejecutar Alembic. La revisión actual preserva la contraseña al configurar Alembic; verificar en el nuevo despliegue que las migraciones terminen antes de declarar sincronizada la API.

Los módulos comerciales y de administración SaaS requieren aplicar las revisiones Alembic `20261130_0002` a `20261130_0016` usando el mismo `DATABASE_URL` de la API, desde un entorno que tenga instaladas las dependencias del backend. Hacerlo antes de abrir las rutas nuevas; el proceso es aditivo y conserva las tablas existentes:

```powershell
cd backend
alembic upgrade head
alembic current
```

No abrir los módulos nuevos ni el panel de planes/suscripciones en producción hasta confirmar que `alembic current` informa `20261130_0016`. Antes de aplicar, crear un respaldo revisado y comprobar que las empresas existentes quedarán sin suscripción y con acceso completo heredado hasta que se les asigne un plan.

Comprobar:

1. Abrir <https://vita-manager-web.onrender.com/> y confirmar que muestra el acceso.
2. Abrir <https://vita-manager-web.onrender.com/iniciar-sesion> directamente para verificar la reescritura SPA.
3. Abrir <https://vita-manager-2-0.onrender.com/api/v1/system/health/live> para revisar liveness.
4. Abrir <https://vita-manager-2-0.onrender.com/api/v1/system/health/ready> para revisar readiness y conectividad PostgreSQL.

El acceso visual y readiness se verificaron previamente. Esta entrega local añade operaciones comerciales, administración global, planes y suscripciones; hace falta aplicar la migración hasta `20261130_0016` y publicar el código en Render antes de que estén disponibles en producción. La administración de usuarios/roles y empresas/sucursales, los reportes ampliados, las anulaciones y las suscripciones ya están implementados localmente; faltan invitaciones por correo, pasarela de cobros, tareas de vencimiento y verificación PostgreSQL/CI.

### Crear el primer comercio y sus tres propietarios

1. Generar una clave de alta aleatoria de al menos 32 caracteres y configurarla como `INITIAL_ADMIN_SETUP_KEY` en las variables del servicio de API en Render; no usar ni guardar una contraseña de usuario como esta clave.
2. Desplegar esta versión de la aplicación y abrir <https://vita-manager-web.onrender.com/configurar-propietarios>.
3. Ingresar la clave temporal, el nombre del comercio y sucursal, y los nombres, correos únicos y contraseñas individuales de los tres propietarios.
4. Cuando se confirme el alta, retirar `INITIAL_ADMIN_SETUP_KEY` en Render y desplegar de nuevo. El endpoint deja de admitir altas después del primer usuario creado.
5. Los tres pueden entrar en <https://vita-manager-web.onrender.com/iniciar-sesion> usando su correo y contraseña individual.

Si ya existe alguna fila de usuario en `users`, la configuración inicial se mantiene cerrada; no editar la base para eludir esa protección. En ese caso hace falta un procedimiento de invitación/administración autenticada.
