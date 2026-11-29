# Modelo inicial de base de datos

## Alcance de la revisión inicial Alembic

La migración `20261128_0001_identity_tenant_foundation` crea únicamente el fundamento de identidad SaaS. No cambia ni importa el esquema `vita_manager_bd` del proyecto heredado.

| Tabla | Propósito | Clave de aislamiento |
|---|---|---|
| `companies` | Comercio/tenant | PK UUID; `tax_id` único cuando está definido |
| `branches` | Sucursales | FK `company_id`; código único por empresa |
| `users` | Identidad global de acceso | correo único; solo hash Argon2 |
| `memberships` | Relación usuario-comercio | unique por empresa/usuario; `company_id` explícito |
| `roles` | Roles definidos por comercio | unique por empresa/código |
| `permissions` | Catálogo técnico de capacidades | código global único |
| `membership_roles` | Roles asignados a membresía | FKs compuestas alinean rol y membresía con misma empresa |
| `role_permissions` | Permisos de cada rol | PK compuesta evita duplicar asignación |
| `membership_branches` | Sucursales asignadas a membresía | FKs compuestas alinean sucursal/membresía con empresa |

Ver [diagrama de relaciones](../../database/identity-model.mmd).

## Reglas

- IDs de identidad/tenant son UUID.
- Estado se restringe por `CHECK` en empresa, sucursal y membresía.
- Cada rol pertenece a una empresa; el catálogo de permisos no está ligado a datos de una empresa.
- Una cuenta puede tener membresías en varias empresas, pero cada solicitud utiliza una membresía validada concreta.
- No se crean entidades comerciales todavía. Cuando se creen, cada una tendrá `company_id NOT NULL`; `branch_id` será obligatorio para operaciones/recursos que pertenezcan a una sucursal. La granularidad de sucursal se decide por dominio.
- No hay `ON DELETE CASCADE` para evitar borrar accidentalmente usuarios, roles o empresas con trazabilidad. Se definirán baja lógica y retención por dominio.
- Alembic es la fuente versionada; modelos se cargan en `Base.metadata` para generar revisiones y comprobar drift.

## Uso

Desde `backend/`, con `DATABASE_URL` configurada:

```powershell
alembic upgrade head
alembic current
alembic revision --autogenerate -m "describe cambio"
```

Revisar cada migración generada manualmente. La primera revisión está escrita explícitamente y es reversible. No ejecutar contra base heredada. La conexión de FastAPI mediante `DATABASE_URL` aún no se ha probado.

## Sincronización con Supabase

- Proyecto Supabase enlazado: `qtmgztvzczenzzwfdyge` (`vita_manager 2.0`, producción).
- El 28-11-2026 se aplicó la revisión `20261128_0001` al esquema `public` y se verificó que las nueve tablas y `alembic_version` existen.
- Alembic sigue siendo la fuente de verdad. La revisión quedó registrada en `public.alembic_version`; las siguientes migraciones deben agregarse en `backend/app/db/migrations/versions/` y aplicarse en orden.
- La CLI de Supabase no reemplaza la variable `DATABASE_URL` de FastAPI. La contraseña de PostgreSQL no se almacena en este repositorio ni se copió a `backend/.env`.
- El archivo raíz `.env` es local e ignorado por Git. Para que FastAPI opere contra Supabase, completar `DATABASE_URL` con la cadena PostgreSQL del proyecto. La conexión de FastAPI desde el entorno local aún no se ha probado.
- No hay Edge Functions que necesiten secretos propios; no se configuraron secretos de funciones.

## Pendientes antes de datos comerciales/producción

- Decidir/validar aislamiento por filtros de API, Row-Level Security u otra estrategia.
- Reglas de tenant/branch por entidad, índices compuestos, claves únicas tenant-aware e integridad de relaciones.
- Pruebas de downgrade/upgrade desde Alembic con `DATABASE_URL` directo y estrategia de backup/restore.
- Auditoría/retención, transacciones, bloqueo/idempotencia, timezone, tipos monetarios y semillas controladas.
