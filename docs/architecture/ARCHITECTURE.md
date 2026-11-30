# Arquitectura inicial de TraceFlow (antes Vita Manager 2.0)

## Objetivo y límites

Monolito modular: Vue web consume FastAPI; FastAPI es el único cliente de PostgreSQL. El repositorio heredado de Tkinter queda en la raíz sin reescritura. Flutter es posterior. No se integra VITA INTELLIGENCE ni ningún servicio de IA. Esta entrega no contiene módulos comerciales.

## Componentes

- `frontend/`: Vue 3, TypeScript, Vue Router, Pinia, servicios HTTP mediante `fetch`, proxy local `/api` y shell responsive.
- `backend/app/api/`: composición de routers REST versionados.
- `backend/app/core/`: variables de entorno, seguridad, errores y logging.
- `backend/app/db/`: Base declarativa, sesión/engine, modelos y migraciones Alembic.
- `backend/app/modules/identity/`: usuario, membresía, contexto de empresa/sucursal, roles, permisos y autenticación base.
- `backend/app/modules/system/`: liveness y readiness.
- `database/`: documentación/diagrama del esquema objetivo; no contiene otra fuente ejecutable de DDL.
- `infrastructure/`: único contenedor requerido en esta fase: PostgreSQL para desarrollo local.

## Flujo de autenticación y tenancy

```mermaid
sequenceDiagram
    participant Browser as Navegador
    participant API as FastAPI
    participant DB as PostgreSQL
    Browser->>API: POST /auth/token (email, password, membership_id opcional)
    API->>DB: Busca usuario activo y membresías activas
    DB-->>API: Usuario/membresía perteneciente al usuario
    API-->>Browser: JWT firmado con sub + mid
    Browser->>API: Bearer JWT + solicitud
    API->>DB: Recarga membresía activa por mid y sub
    DB-->>API: Empresa, sucursales, roles y permisos
    API-->>Browser: Contexto autorizado del servidor
```

Si una cuenta pertenece a varias empresas, el backend devuelve opciones solo tras validar la contraseña. El navegador puede seleccionar `membership_id`; el servidor verifica conjuntamente usuario y membresía y emite un JWT ligado a ambas. En solicitudes posteriores el backend vuelve a cargar la membresía. Un `X-Company-ID` o `empresa_id` enviado por el cliente no determina el tenant.

La lista de sucursales proviene de `membership_branches`. Las asignaciones de sucursal y rol están protegidas por claves foráneas compuestas que exigen coincidencia de `company_id` en ambos lados.

## Decisiones

- Sesiones SQLAlchemy síncronas y rutas síncronas: adecuadas para psycopg y CRUD inicial; reevaluar solo con evidencia de necesidad async.
- Psycopg 3 como driver nuevo; no afecta al controlador `psycopg2` del legado.
- UUID en identidad y tenant para IDs no secuenciales; códigos comerciales quedan para dominios posteriores.
- JWT access token bearer con expiración configurable de 15 minutos; no se implementan refresh tokens ni cookies. La web ya ofrece login y mantiene el token solo en memoria.
- Roles son específicos de una empresa. `permissions` es un catálogo global y la asignación efectiva está en `role_permissions`.
- Engine, conexión y configuración son dependencias lazy. `/live` no necesita base; `/ready` prueba `SELECT 1`.
- Errores HTTP/validación usan envoltura `{error: ...}`; errores inesperados se registran sin enviar trazas al cliente.
- La web no guarda tokens ni credenciales en almacenamiento persistente en esta fase; el formulario de acceso ya existe y consulta la API.
- Docker Compose contiene solamente PostgreSQL. Sin Redis/cola/servicios externos hasta que exista necesidad concreta.

## Aislamiento tenant futuro

La API deriva el contexto de un token firmado y una membresía activa consultada en PostgreSQL. Las futuras tablas comerciales deben tener `company_id NOT NULL`; agregar `branch_id` cuando el dato sea de sucursal. Repositorios/servicios exigirán un `TenantContext` y no aceptarán el tenant como filtro de autorización enviado por el navegador. Antes de producción, comparar este control de aplicación con PostgreSQL Row-Level Security y exigir pruebas contra acceso cruzado en cada módulo.

## Diagramas

El modelo de identidad está en [`database/identity-model.mmd`](../../database/identity-model.mmd). Los fundamentos se muestran a continuación:

```mermaid
flowchart LR
  Browser[Web Vue 3 + TypeScript] -->|HTTPS / REST| API[FastAPI]
  subgraph Modular[Monolito modular]
    API --> Auth[Identidad y permisos]
    API --> System[Salud y diagnósticos]
    API --> Services[Servicios de dominio futuros]
    Auth --> Models[Modelos SQLAlchemy 2]
    System --> Session[Sesiones SQLAlchemy]
    Services --> Models
  end
  Models --> DB[(PostgreSQL)]
  Alembic[Alembic] -.versiona esquema.-> DB
  Flutter[Flutter - fase futura] -.consumirá la misma API.-> API
```

## Decisiones pendientes

Estrategia definitiva de tenant (filtros de aplicación/RLS), política de roles administrables, refresh/revocación de tokens, onboarding, verificación de correo, controles de abuso, trazabilidad de auditoría y despliegue público se decidirán antes de producción.
