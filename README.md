# TraceFlow

TraceFlow es una plataforma SaaS de gestión comercial. El sistema de escritorio heredado se conserva como referencia; la aplicación web usa el logotipo SVG oficial y una paleta centralizada en `frontend/src/styles.css`.

Fundamentos de una plataforma SaaS para pequeños comercios. El legado Tkinter permanece en la raíz; el trabajo nuevo vive en `backend/`, `frontend/`, `database/`, `docs/`, `scripts/` e `infrastructure/`.

## Stack

- Backend: Python 3.12+, FastAPI, SQLAlchemy 2, Alembic y Pydantic.
- Persistencia: PostgreSQL mediante Psycopg 3.
- Seguridad base: JWT bearer, Argon2 y permisos vinculados a membresías.
- Web: Vue 3, TypeScript, Vite, Vue Router y Pinia.
- Calidad: Pytest, Ruff y mypy; vue-tsc y Prettier.
- Flutter queda para una fase posterior.

## Estado actual

La fase 3 consolida clientes/proveedores, catálogo, inventario por sucursal, ventas/compras con devoluciones y reembolsos, caja, gastos y nueve reportes exportables. Conserva las operaciones existentes y añade trazabilidad, saldos netos, vencimientos y valoración basada en costos documentados. Consulta el [informe de consolidación](docs/development/FASE_3_CONSOLIDACION.md) para pruebas, límites y pendientes antes de producción.

La fase 4 comienza con administración global independiente: acceso de administrador/auditor, directorio de empresas, gestión de accesos globales e historial. Consulta la [primera entrega y los grupos pendientes](docs/development/FASE_4_SAAS.md). Planes, suscripciones y límites todavía no están implementados.

La revisión desplegada en Supabase es `20261204_0018`. El negocio heredado llamado TraceFlow está suspendido y las tres cuentas fundadoras tienen acceso global auditado; el minimarket permanece activo. Flutter e inteligencia artificial permanecen fuera del alcance actual.

## Despliegue público

- Aplicación web: [Abrir TraceFlow](https://vita-manager-web.onrender.com)
- API: [vita-manager-2-0.onrender.com](https://vita-manager-2-0.onrender.com)
- Verificación de API y base de datos: [/api/v1/system/health/ready](https://vita-manager-2-0.onrender.com/api/v1/system/health/ready)
- Configuración, variables y publicación: [Guía de despliegue Render](docs/deployment/RENDER.md).

TraceFlow es la plataforma, no una empresa comercial. El alta inicial de una instalación vacía crea tres administradores globales, sin generar un comercio. Estos ingresan a `/plataforma/iniciar-sesion` y registran cada negocio con su propietario y sucursal en el módulo Negocios. El propietario entra por `/iniciar-sesion` y administra los usuarios y roles de su propio comercio. En instalaciones existentes, el acceso global se concede de forma explícita y auditada mediante la [CLI de plataforma](docs/development/FASE_4_SAAS.md); ser propietario comercial no lo concede automáticamente. Consulta [los pasos de Render](docs/deployment/RENDER.md).

Cada negocio dispone de roles iniciales de propietario y administrador con acceso comercial completo, vendedor con ventas y consulta de clientes/productos/inventario, y bodega con gestión de existencias. El administrador puede asignar estos roles a sus empleados y adaptar Vendedor/Bodega o crear roles para su actividad. Los permisos se verifican en la API y el módulo Roles y permisos muestra los niveles disponibles por módulo.

## Inicio rápido

1. Crear entorno e instalar backend:

   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ".[dev]"
   ```

2. Copiar `.env.example` a `.env`, sustituir el secreto y configurar la conexión. Los valores de ejemplo solo sirven localmente.

3. Iniciar PostgreSQL opcional vía Docker Compose desde la raíz:

   ```powershell
   docker compose --env-file .env -f infrastructure/compose.yaml up -d db
   ```

4. Aplicar migraciones e iniciar API:

   ```powershell
   cd backend
   alembic upgrade head
   uvicorn app.main:app --reload
   ```

   OpenAPI: `http://127.0.0.1:8000/docs`. Salud: `/api/v1/system/health/live` y `/api/v1/system/health/ready`.

5. Iniciar web en otra terminal: `cd frontend`, `npm ci`, `npm run dev`.

6. Backend: `pytest`, `ruff check .`, `ruff format --check .`, `mypy app`. Frontend: `npm run build`, `npm run format:check`.

## Seguridad y documentación

La API obtiene el tenant desde la membresía autenticada; no autoriza por `empresa_id` del navegador. No versionar `.env`. Las credenciales heredadas expuestas en el historial público deben rotarse antes de conectar datos reales.

- [Arquitectura](docs/architecture/ARCHITECTURE.md)
- [Base de datos](docs/database/DATABASE.md)
- [API](docs/api/API.md)
- [Seguridad](docs/security/SECURITY.md)
- [Desarrollo y progreso](docs/development/DEVELOPMENT.md)
- [Auditoría heredada](docs/auditoria/INFORME_AUDITORIA.md)
- [Instrucciones permanentes](AGENTS.md)
- [Índice académico/técnico](docs/00_INDICE.md)

## Documentación automática

Desde la raíz, genere inventario de dependencias, rutas, modelos, estructura y estado documental:

```powershell
python scripts/generate_docs.py
```

Para ejecutar además pruebas con cobertura, Ruff, mypy y build/formato web, y registrar los resultados ejecutados:

```powershell
python scripts/generate_docs.py --run-checks
```

El generador actualiza solo secciones entre marcadores `BEGIN/END GENERATED CONTENT`; el texto manual fuera de ellas se conserva. La salida de verificaciones queda en `docs/_generated/verification.json`. Revise los cambios generados antes de incorporarlos a Git.

El workflow `.github/workflows/quality-docs.yml` ejecuta las mismas verificaciones en push a `main` y en solicitudes de extracción, regenera y después valida que los bloques generados estén sincronizados. Para regenerar documentación localmente tras cambios importantes, use `python scripts/generate_docs.py` y confirme los archivos de salida.

Los scripts de `sql/` pertenecen al legado; no ejecutarlos contra bases reales como parte de esta base nueva.
