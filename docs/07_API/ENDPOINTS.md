# Endpoints y contratos REST

La tabla se obtiene de decoradores FastAPI. Los modelos de entrada/salida y dependencias son la fuente del contrato completo; FastAPI expone OpenAPI en `/docs` al iniciar el backend.

<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-11-28T22:43:31-05:00** · Fuente: routers FastAPI bajo `backend/app/` (lectura AST).

| Método | Ruta | Módulo/etiqueta | Handler |
|---|---|---|---|
| `GET` | `/` | app | `root` |
| `GET` | `/api/v1/auth/me` | identity | `get_profile` |
| `POST` | `/api/v1/auth/token` | identity | `create_token` |
| `GET` | `/api/v1/system/health/live` | system | `liveness` |
| `GET` | `/api/v1/system/health/ready` | system | `readiness` |
<!-- END GENERATED CONTENT -->

## Alcance actual

Solo se documentan las rutas presentes en código. No se generan filas ficticias para módulos comerciales planeados. Respuestas y esquemas detallados pueden consultarse en OpenAPI cuando la API esté ejecutándose.
