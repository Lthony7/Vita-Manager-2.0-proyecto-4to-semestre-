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
- Con el pooler de Supabase (sesión `5432` o transacción `6543`), el proceso persistente de Render reutiliza hasta 2 conexiones en reposo y permite 2 adicionales bajo carga, con `pool_pre_ping` y reciclaje. En modo transacción Psycopg desactiva las sentencias preparadas. Alembic sigue usando una conexión corta independiente; conserva la contraseña solo en su configuración interna y no la registra en logs. No es necesario cambiar `DATABASE_URL` para este ajuste.
- Solo para una instalación sin usuarios, el alta única de tres administradores globales requiere `INITIAL_ADMIN_SETUP_KEY` (secreto aleatorio de al menos 32 caracteres). Después de crear las cuentas, retirar esta variable y volver a desplegar. El endpoint se cierra automáticamente cuando ya existe cualquier usuario; en instalaciones existentes se usa la CLI de plataforma para conceder acceso global explícito y auditado.
- La API debe mantener sus otras variables requeridas (por ejemplo, entorno y clave de firma JWT) definidas en el panel de Render. No documentar aquí los valores secretos.

## Cambios y verificación

El registro global de Negocios está habilitado con autenticación independiente; las secciones de planes, suscripciones y auditoría permanecen fuera de la navegación por ahora. La API global conserva sus permisos. El 2026-12-04 Render desplegó el commit `19afdbf` en la API y la web. Los registros de la API confirman la migración `20261204_0017` → `20261204_0018`, que separa permisos de consulta y modificación de clientes e inventario. El endpoint de readiness respondió `ready`, `database=connected` y `schema=current`, y la ruta directa `/iniciar-sesion` cargó en la web. Los pasos históricos de la revisión `0016` se conservan como referencia, no como estado remoto vigente.

El mismo día se separó la plataforma del negocio heredado en Supabase: tres administradores globales activos, roles comerciales en el minimarket y negocio TraceFlow suspendido sin borrar sus datos. Render publicó la corrección `cd5d272` en la API y readiness respondió `ready`, `database=connected`, `schema=current`. Al iniciar sesión comercial, las cuentas fundadoras deben ver únicamente los negocios activos; `/plataforma/iniciar-sesion` abre el registro de negocios con una sesión global independiente. El acceso autenticado de cada fundador requiere comprobación manual con su contraseña individual.

Los servicios están conectados a la rama `main`. Al publicar un cambio de código en esa rama, Render puede construir y desplegar los servicios según la configuración del servicio. Tras cualquier cambio de variables de entorno, confirmar que el nuevo despliegue haya finalizado correctamente.

El servicio API ejecuta `alembic upgrade head` antes de iniciar FastAPI. La revisión desplegada es `20261204_0018`; al publicar revisiones futuras, confirmar nuevamente el head y el health check. Desde un entorno con las dependencias del backend se puede comprobar con:

```powershell
cd backend
alembic upgrade head
alembic current
```

Antes de nuevas migraciones de esquema, revisar la revisión y preparar un respaldo. El SQL optativo del minimarket demo no forma parte de Alembic; su aplicación y verificación se documentan en [database/demo/README.md](../../database/demo/README.md).

Comprobar:

1. Abrir <https://vita-manager-web.onrender.com/> y confirmar que muestra el acceso.
2. Abrir <https://vita-manager-web.onrender.com/iniciar-sesion> directamente para verificar la reescritura SPA.
3. Abrir <https://vita-manager-2-0.onrender.com/api/v1/system/health/live> para revisar liveness.
4. Abrir <https://vita-manager-2-0.onrender.com/api/v1/system/health/ready> para revisar readiness y conectividad PostgreSQL.

La web y la API están publicadas. Las funciones comerciales usan la revisión actual. Siguen pendientes invitaciones por correo, pasarela de cobros y tareas programadas de vencimiento.

### Configurar una instalación vacía

1. Generar una clave de alta aleatoria de al menos 32 caracteres y configurarla como `INITIAL_ADMIN_SETUP_KEY` en las variables del servicio de API en Render; no usar ni guardar una contraseña de usuario como esta clave.
2. Desplegar esta versión de la aplicación y abrir <https://vita-manager-web.onrender.com/configurar-plataforma>.
3. Ingresar la clave temporal y los nombres, correos únicos y contraseñas individuales de los tres administradores de plataforma.
4. Cuando se confirme el alta, retirar `INITIAL_ADMIN_SETUP_KEY` en Render y desplegar de nuevo. El endpoint deja de admitir altas después del primer usuario creado.
5. Los tres pueden entrar en <https://vita-manager-web.onrender.com/plataforma/iniciar-sesion> y crear cada negocio con su propietario y sucursal. El propietario comercial entra por `/iniciar-sesion` y asigna usuarios y roles a su negocio.

Si ya existe alguna fila de usuario en `users`, la configuración inicial se mantiene cerrada; no editar la base para eludir esa protección. Para conceder acceso global a cuentas existentes, usar la CLI interactiva documentada en [FASE_4_SAAS.md](../development/FASE_4_SAAS.md). No otorgar acceso global a todos los propietarios comerciales por el mero hecho de ser propietarios.
