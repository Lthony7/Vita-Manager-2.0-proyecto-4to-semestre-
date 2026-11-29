# Modelo de datos

Este inventario se obtiene de las clases SQLAlchemy nuevas. El DDL efectivo debe verificarse en las migraciones versionadas. El modelo histórico en `sql/` pertenece al sistema Tkinter y no es el esquema de la API.

<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-11-28T22:43:31-05:00** · Fuente: clases declarativas SQLAlchemy de `backend/app/db/models/`.

| Clase | Tabla | Columnas mapeadas | Relaciones ORM declaradas | Archivo |
|---|---|---|---|---|
| `Company` | `companies` | `id PK`, `legal_name`, `trade_name`, `tax_id`, `status`, `created_at` | `branches → Branch`, `memberships → Membership`, `roles → Role` | `backend/app/db/models/identity.py` |
| `Branch` | `branches` | `id PK`, `company_id FK`, `code`, `name`, `status`, `created_at` | `membership_links → MembershipBranch` | `backend/app/db/models/identity.py` |
| `User` | `users` | `id PK`, `email`, `full_name`, `password_hash`, `is_active`, `created_at` | `memberships → Membership` | `backend/app/db/models/identity.py` |
| `Membership` | `memberships` | `id PK`, `company_id FK`, `user_id FK`, `status`, `created_at` | `branch_links → MembershipBranch`, `role_links → MembershipRole` | `backend/app/db/models/identity.py` |
| `Role` | `roles` | `id PK`, `company_id FK`, `code`, `name`, `description` | `membership_links → MembershipRole`, `permission_links → RolePermission` | `backend/app/db/models/identity.py` |
| `Permission` | `permissions` | `id PK`, `code`, `name`, `description` | `role_links → RolePermission` | `backend/app/db/models/identity.py` |
| `MembershipRole` | `membership_roles` | `membership_id PK`, `role_id PK`, `company_id` | — | `backend/app/db/models/identity.py` |
| `RolePermission` | `role_permissions` | `role_id PK FK`, `permission_id PK FK` | — | `backend/app/db/models/identity.py` |
| `MembershipBranch` | `membership_branches` | `membership_id PK`, `branch_id PK`, `company_id` | — | `backend/app/db/models/identity.py` |

```mermaid
erDiagram
  COMPANIES {
    uuid id PK
    string legal_name
    string trade_name
    string tax_id
    string status
    datetime created_at
  }
  BRANCHES {
    uuid id PK
    uuid company_id FK
    string code
    string name
    string status
    datetime created_at
  }
  USERS {
    uuid id PK
    string email
    string full_name
    string password_hash
    boolean is_active
    datetime created_at
  }
  MEMBERSHIPS {
    uuid id PK
    uuid company_id FK
    uuid user_id FK
    string status
    datetime created_at
  }
  ROLES {
    uuid id PK
    uuid company_id FK
    string code
    string name
    string description
  }
  PERMISSIONS {
    uuid id PK
    string code
    string name
    string description
  }
  MEMBERSHIP_ROLES {
    uuid membership_id PK
    uuid role_id PK
    uuid company_id
  }
  ROLE_PERMISSIONS {
    uuid role_id PK
    uuid permission_id PK
  }
  MEMBERSHIP_BRANCHES {
    uuid membership_id PK
    uuid branch_id PK
    uuid company_id
  }
  COMPANIES ||--o{ BRANCHES : branches
  COMPANIES ||--o{ MEMBERSHIPS : memberships
  COMPANIES ||--o{ ROLES : roles
  BRANCHES ||--o{ MEMBERSHIP_BRANCHES : membership_links
  USERS ||--o{ MEMBERSHIPS : memberships
  MEMBERSHIPS ||--o{ MEMBERSHIP_BRANCHES : branch_links
  MEMBERSHIPS ||--o{ MEMBERSHIP_ROLES : role_links
  ROLES ||--o{ MEMBERSHIP_ROLES : membership_links
  ROLES ||--o{ ROLE_PERMISSIONS : permission_links
  PERMISSIONS ||--o{ ROLE_PERMISSIONS : role_links
```

El diagrama obtiene columnas y relaciones ORM declaradas en el código; no enumera todas las restricciones de base. La cardinalidad se representa de forma orientativa a partir de relaciones de colección y debe contrastarse con la migración.
<!-- END GENERATED CONTENT -->

## Aislamiento

La migración inicial contiene empresas, sucursales, usuarios globales, membresías, roles por empresa, permisos de catálogo y tablas de asignación. Las claves compuestas en asignaciones de rol/sucursal vinculan una membresía y recurso a la misma empresa. Las tablas de operaciones comerciales aún no existen.
