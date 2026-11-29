# Changelog

Los cambios relevantes se registran por fecha. No implica que el sistema heredado cumpla los requisitos objetivo.

## [Unreleased]

### Plataforma

- Añadido el aprovisionamiento inicial protegido y de un solo uso para crear el comercio/sucursal y tres cuentas propietarias con contraseñas individuales protegidas por Argon2.
- Añadida la pantalla `/configurar-propietarios`, disponible solo cuando el backend habilita el alta y la base todavía no contiene usuarios.
- Publicada la aplicación Vue en Render y conectada con la API FastAPI desplegada; verificada la ruta de acceso directa y la readiness con PostgreSQL conectado.
- Configurado CORS de producción para el dominio web y documentado el despliegue sin incluir secretos.
- Añadidos los fundamentos backend FastAPI, SQLAlchemy 2, Alembic, JWT/Argon2 y contexto multiempresa.
- Añadida la shell web Vue 3/TypeScript con Router, Pinia y estado de conectividad de API.
- Añadida configuración inicial PostgreSQL local, pruebas y documentación de arquitectura/API/seguridad/desarrollo.
- Aplicada y verificada en Supabase producción la revisión Alembic inicial `20261128_0001` (nueve tablas de identidad multiempresa). La conexión runtime de FastAPI queda pendiente de `DATABASE_URL` local/de despliegue.
- Preparada guía de despliegue Render para el backend FastAPI y fijada la versión Python 3.12; el Dashboard aún no fue modificado porque requiere iniciar sesión.
- Añadido inicio de sesión web conectado a la API, selección de membresía, perfil tenant y cierre de sesión local.
- Ajustado el manejador 422 para serializar errores de validación y afinadas relaciones ORM multiempresa.
- Protegidas las rutas privadas del frontend y añadido feedback visible para errores/espera del acceso.
- Añadido generador de inventario técnico, estructura, módulos, rutas, modelo de datos, migraciones y resultados verificables.
- Incorporada documentación técnica/académica organizada, metodología incremental, manuales, guía de exposición y estado real del alcance.

### Documentación

- Registradas instrucciones permanentes en `AGENTS.md`.
- Añadidos README y documentos iniciales de arquitectura, requisitos, plan, progreso, base de datos, API y seguridad.
- Registrados hallazgos preliminares de la auditoría técnica del legado.
