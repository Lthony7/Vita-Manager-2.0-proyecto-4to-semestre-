# Arquitectura del sistema

## Estilo

Monolito modular con frontend web independiente. Vue consume REST; FastAPI aplica validaciones, autenticación/autorización y reglas; SQLAlchemy accede a PostgreSQL. Alembic versiona el esquema. El sistema separa identidad/membresía y contexto de empresa. Flutter y servicios de IA quedan fuera del alcance.

```mermaid
flowchart LR
  Browser[Vue 3 + TypeScript<br/>Router, Pinia] -->|HTTPS / JSON REST| API[FastAPI<br/>módulos, esquemas y servicios]
  API --> Auth[JWT + Argon2<br/>tenant desde membresía]
  API --> ORM[SQLAlchemy 2]
  ORM --> DB[(PostgreSQL)]
  Migrations[Alembic] --> DB
```

## Estructura

El inventario actual está generado en `docs/_generated/ESTRUCTURA.md`. Código nuevo vive en `backend/` y `frontend/`; los módulos de API realmente presentes se listan en `docs/_generated/MODULOS.md`. El código Tkinter permanece en la raíz como legado y no se importa a la web.

## Flujo multiempresa

El usuario se autentica. El backend emite JWT asociado a usuario y membresía. Cada endpoint protegido vuelve a verificar vigencia y carga empresa, sucursales, roles y permisos. El cliente no decide el tenant enviando un identificador de empresa. Las operaciones comerciales futuras deberán agregar `company_id` (y sucursal cuando corresponda), restricciones de tenant, pruebas negativas y autorización.

## Límites actuales

Se han implementado identidad básica y chequeos de sistema. No hay aún CRUD de comercio, datos comerciales, RLS ni despliegue productivo. PostgreSQL real y contenedores no se validaron en la última ejecución documentada.
