# Arquitectura de TraceFlow

## Objetivo y límites

Monolito modular: Vue web consume FastAPI; FastAPI es el único cliente de PostgreSQL. El repositorio heredado de Tkinter queda en la raíz sin reescritura. Flutter e inteligencia artificial quedan fuera del alcance. La fase 3 consolida los módulos comerciales existentes; no sustituye el monolito por servicios adicionales.

## Componentes

- `frontend/`: Vue 3, TypeScript, Vue Router, Pinia, servicios HTTP mediante `fetch`, proxy local `/api` y shell responsive.
- `backend/app/api/`: composición de routers REST versionados.
- `backend/app/core/`: variables de entorno, seguridad, errores y logging.
- `backend/app/db/`: Base declarativa, sesión/engine, modelos y migraciones Alembic.
- `backend/app/modules/identity/`: usuario, membresía, contexto de empresa/sucursal, roles, permisos y autenticación base.
- `backend/app/modules/system/`: liveness y readiness.
- `backend/app/modules/clients/`: contactos, estados e historial autorizado.
- `backend/app/modules/catalog/`: catálogo, kardex, mínimos y costo promedio por sucursal.
- `backend/app/modules/transactions/`: documentos, pagos, caja, gastos, devoluciones, reembolsos y reservas idempotentes.
- `backend/app/modules/reports/`: dashboard y consultas/exportaciones con aislamiento por empresa y sucursal.
- `backend/app/modules/platform/`: autenticación y accesos globales, empresas/sucursales, planes versionados, suscripciones, periodos y auditoría de plataforma. Independiente del contexto comercial.
- `backend/app/modules/subscriptions/`: estado efectivo, límites, funcionalidades y resumen de suscripción para el comercio autenticado.
- `backend/app/commands/platform_admin.py`: alta explícita de accesos globales por operador autorizado, sin seed de credenciales.
- `database/`: documentación/diagrama del esquema objetivo; no contiene otra fuente ejecutable de DDL.
- `infrastructure/`: único contenedor requerido en esta fase: PostgreSQL para desarrollo local.

## Flujo de autenticación y tenancy

El panel `/plataforma` usa otro store Pinia en memoria y audiencia JWT derivada `JWT_AUDIENCE:platform`; los tokens globales y comerciales no son intercambiables. El servidor vuelve a consultar el acceso global en cada petición. La identidad `users` se comparte, pero `platform_access` no concede membresías ni acceso a documentos comerciales.

TraceFlow representa el operador de la plataforma, no un registro en `companies`. En una instalación vacía, el alta protegida crea tres administradores globales sin un tenant. El módulo Negocios crea cada empresa, su sucursal inicial, una membresía propietaria y roles propios de la empresa (propietario, administrador, vendedor y bodega). La cuenta propietaria administra después usuarios y roles desde el ERP de su empresa. Los permisos comerciales siempre se resuelven en la membresía autenticada, y el JWT global no sirve para operar como comercio.

Propietario y administrador comercial tienen acceso completo a los módulos del negocio y administran empleados y roles, dentro de las sucursales autorizadas y los límites de su plan. Esos dos roles de acceso total no son editables; el administrador sí puede asignar el suyo a otra cuenta. Los roles Vendedor y Bodega son plantillas editables por empresa. Vendedor puede gestionar ventas y consultar clientes, catálogo e inventario; Bodega consulta el catálogo y gestiona existencias. Los roles personalizados se crean con permisos por módulo; la API rechaza combinaciones que dejarían Ventas, Compras o Inventario sin sus lecturas necesarias y reserva la gestión de usuarios/roles a propietario y administrador. `inventory:read` habilita consultar kardex, mientras que `inventory:manage` permite movimientos.

```mermaid
flowchart LR
    Operator[Operador autorizado] --> CLI[CLI interactiva]
    CLI --> Access[Acceso global y auditoría]
    Panel[Vue: panel global] --> Global[API platform: JWT global]
    Global --> Access
    Global --> Directory[Metadatos de empresas]
    ERP[Vue: comercio] --> Tenant[API comercial: JWT con membresía]
    Tenant --> Data[Datos de empresa y sucursal]
```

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
- Engine, conexión y configuración son dependencias lazy. `/live` no necesita base; `/ready` prueba conexión y revisión Alembic vigente.
- Errores HTTP/validación usan envoltura `{error: ...}`; errores inesperados se registran sin enviar trazas al cliente.
- La web no guarda tokens ni credenciales en almacenamiento persistente en esta fase; el formulario de acceso ya existe y consulta la API.
- Docker Compose contiene solamente PostgreSQL. Sin Redis/cola/servicios externos hasta que exista necesidad concreta.

## Transacciones comerciales y aislamiento

La API deriva el contexto de un token firmado y una membresía activa consultada en PostgreSQL. Las tablas comerciales tienen empresa y las operaciones por local tienen sucursal. El backend aplica `TenantContext`, permisos y comprobación de relaciones; no acepta empresa ni operador del navegador. Las pruebas cubren cruces de empresa/sucursal y reintentos después de revocar el acceso. No se han implementado políticas RLS.

```mermaid
flowchart LR
    UI[Formulario Vue] --> AUTH[JWT y membresía vigente]
    AUTH --> ACCESS[Permiso y sucursal autorizada]
    ACCESS --> KEY[Reserva idempotente con huella]
    KEY --> LOCK[Bloqueo documento y productos]
    LOCK --> RULE[Saldo / cantidad / efectivo]
    RULE --> TX[Documento + kardex + caja + auditoría]
    TX --> COMMIT[Commit único]
    RULE -->|Falla| ROLLBACK[Rollback de toda la operación]
```

Se comparte el motor de devoluciones entre compras y ventas y el cálculo de saldos entre API, historial y reportes. Las devoluciones compensan inventario y deuda; los reembolsos registran dinero real por separado. Los cierres permanecen inmutables y una compensación posterior se registra en otra sesión abierta. El costo promedio por sucursal se actualiza con el bloqueo del producto, y los costos de salida se conservan para márgenes. No se reconstruye evidencia de costos ausente a partir del catálogo actual.

Los reportes son consultas del mismo monolito, sin almacén ni servicio adicional. La exportación CSV usa una consulta con cursor y el alcance autorizado; neutraliza fórmulas en textos. Los reportes documentales usan fecha de emisión y saldos vigentes; el dashboard registra devoluciones en su fecha efectiva. El resultado operativo es orientativo, no un estado financiero fiscal. El huso comercial actual es Ecuador continental (UTC−5); otros husos por empresa son una ampliación pendiente.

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


## Decisión de fase 2

Se conserva el monolito modular. La idempotencia se centraliza en un servicio compartido con reserva persistente en la misma transacción comercial; no se introduce caché ni servicio externo. Las reglas de aislamiento permanecen en backend. El catálogo de permisos conserva administración de identidades exclusiva de propietarios. Consultar [decisiones y límites](../development/FASE_2_ESTABILIZACION.md); las descripciones de fases anteriores son históricas.
