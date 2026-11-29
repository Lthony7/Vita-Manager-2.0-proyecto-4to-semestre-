# Despliegue y configuración

## Estado

La migración inicial `20261128_0001` está aplicada y verificada en Supabase producción. El servicio Render `Vita-Manager-2.0` ya está enlazado al repositorio correcto, rama `main`. Su primer deploy falló porque el build instaló el `requirements.txt` heredado y el comando `uvicorn` no quedó disponible. La configuración del servicio no se ha cambiado; falta publicar el backend web y configurar `DATABASE_URL` en Render.

La publicación local `7744059` no llegó a GitHub: la revisión automática rechazó el push porque el cambio amplio puede contener credenciales heredadas. No repetir el push sin resolver ese riesgo.

## Variables de entorno

Copiar `.env.example` a `.env` local y definir `DATABASE_URL`, una clave `JWT_SECRET_KEY` aleatoria de al menos 32 caracteres y los orígenes `CORS_ORIGINS` adecuados. Nunca incluir valores secretos en Git, imágenes, manuales ni capturas.

## Configuración prevista para el Web Service de Render

Usar estos valores en el servicio existente. El archivo [`backend/.python-version`](../../backend/.python-version) fija Python 3.12.

| Campo | Valor |
|---|---|
| Root Directory | `backend` |
| Build Command | `pip install .` |
| Start Command | `uvicorn app.main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/api/v1/system/health/live` |

Variables requeridas en el entorno del servicio:

- `APP_ENVIRONMENT=production`
- `DATABASE_URL`: cadena de conexión PostgreSQL de Supabase; guardar como secreto en Render.
- `JWT_SECRET_KEY`: valor aleatorio único de al menos 32 caracteres; guardar como secreto en Render y no reutilizar el secreto local.
- `JWT_ALGORITHM=HS256`
- `JWT_ISSUER=vita-manager-api`
- `ACCESS_TOKEN_EXPIRE_MINUTES=15`
- `CORS_ORIGINS`: arreglo JSON con el origen exacto de la web desplegada, por ejemplo `["https://<sitio>.onrender.com"]`.

La revisión de base ya está aplicada, por lo que el primer arranque no requiere ejecutar migraciones. Para futuras revisiones, ejecutar `alembic upgrade head` como pre-deploy command cuando el plan lo permita; Render ejecuta el pre-deploy antes de iniciar la nueva versión.

## Secuencia previa a un despliegue futuro

1. Definir infraestructura, dominio, proxy TLS, copias y observabilidad.
2. Rotar/revocar cualquier credencial heredada expuesta y crear credenciales dedicadas.
3. Configurar `DATABASE_URL`, `JWT_SECRET_KEY` y `CORS_ORIGINS` en Render y restringir red/privilegios de PostgreSQL.
4. Aplicar migraciones revisadas y respaldar/validar restauración.
5. Ejecutar pruebas, build, pruebas de seguridad y verificación de tenant.
6. Definir procedimiento de reversión y monitoreo.

La tabla anterior es la configuración preparada; no constituye evidencia de despliegue hasta que Render complete una publicación saludable.
