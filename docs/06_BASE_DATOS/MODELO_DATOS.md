# Modelo de datos

Este inventario se obtiene de las clases SQLAlchemy nuevas. El DDL efectivo debe verificarse en las migraciones versionadas. El modelo histórico en `sql/` pertenece al sistema Tkinter y no es el esquema de la API.

<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-12-01T08:42:45-05:00** · Fuente: clases declarativas SQLAlchemy de `backend/app/db/models/`.

| Clase | Tabla | Columnas mapeadas | Relaciones ORM declaradas | Archivo |
|---|---|---|---|---|
| `AuditEvent` | `audit_events` | `id PK`, `company_id FK`, `user_id FK`, `entity_type`, `action`, `details`, `created_at` | — | `backend/app/db/models/audit.py` |
| `ProductCategory` | `product_categories` | `id PK`, `company_id FK`, `name`, `is_active`, `created_at` | — | `backend/app/db/models/catalog.py` |
| `Supplier` | `suppliers` | `id PK`, `company_id FK`, `tax_id`, `name`, `email`, `phone`, `address`, `is_active`, `created_at` | — | `backend/app/db/models/catalog.py` |
| `Product` | `products` | `id PK`, `company_id FK`, `category_id`, `supplier_id`, `sku`, `name`, `allow_fractional`, `unit`, `sale_price`, `cost_price`, `minimum_stock`, `is_active`, `created_at` | — | `backend/app/db/models/catalog.py` |
| `InventoryMovement` | `inventory_movements` | `id PK`, `company_id FK`, `branch_id`, `product_id`, `user_id`, `movement_type`, `quantity_delta`, `unit_cost`, `reason`, `source_type`, `source_id`, `reversal_of_id FK`, `created_at` | — | `backend/app/db/models/catalog.py` |
| `Client` | `clients` | `id PK`, `company_id FK`, `document_number`, `full_name`, `email`, `phone`, `address`, `is_active`, `created_at`, `updated_at` | — | `backend/app/db/models/client.py` |
| `IdempotencyRequest` | `idempotency_requests` | `company_id PK FK`, `operation PK`, `key PK`, `request_hash`, `created_at` | — | `backend/app/db/models/idempotency.py` |
| `Company` | `companies` | `id PK`, `legal_name`, `trade_name`, `tax_id`, `status`, `created_at` | `branches → Branch`, `memberships → Membership`, `roles → Role` | `backend/app/db/models/identity.py` |
| `Branch` | `branches` | `id PK`, `company_id FK`, `code`, `name`, `status`, `created_at` | `membership_links → MembershipBranch` | `backend/app/db/models/identity.py` |
| `User` | `users` | `id PK`, `email`, `full_name`, `password_hash`, `is_active`, `created_at` | `memberships → Membership` | `backend/app/db/models/identity.py` |
| `Membership` | `memberships` | `id PK`, `company_id FK`, `user_id FK`, `status`, `created_at` | `branch_links → MembershipBranch`, `role_links → MembershipRole` | `backend/app/db/models/identity.py` |
| `Role` | `roles` | `id PK`, `company_id FK`, `code`, `name`, `description` | `membership_links → MembershipRole`, `permission_links → RolePermission` | `backend/app/db/models/identity.py` |
| `Permission` | `permissions` | `id PK`, `code`, `name`, `description` | `role_links → RolePermission` | `backend/app/db/models/identity.py` |
| `MembershipRole` | `membership_roles` | `membership_id PK`, `role_id PK`, `company_id` | — | `backend/app/db/models/identity.py` |
| `RolePermission` | `role_permissions` | `role_id PK FK`, `permission_id PK FK` | — | `backend/app/db/models/identity.py` |
| `MembershipBranch` | `membership_branches` | `membership_id PK`, `branch_id PK`, `company_id` | — | `backend/app/db/models/identity.py` |
| `InventoryPosition` | `inventory_positions` | `company_id PK`, `branch_id PK`, `product_id PK`, `minimum_stock`, `average_cost` | — | `backend/app/db/models/inventory.py` |
| `PlatformAccess` | `platform_access` | `user_id PK FK`, `role`, `is_active`, `token_version`, `failed_attempts`, `blocked_until`, `created_at` | — | `backend/app/db/models/platform.py` |
| `PlatformAuditEvent` | `platform_audit_events` | `id PK`, `actor_user_id FK`, `source`, `action`, `entity_type`, `entity_id`, `reason`, `details`, `created_at` | — | `backend/app/db/models/platform.py` |
| `CommercialReturn` | `commercial_returns` | `id PK`, `company_id`, `branch_id`, `user_id`, `sale_id`, `purchase_id`, `reason`, `is_cancellation`, `amount`, `created_at` | — | `backend/app/db/models/returns.py` |
| `CommercialReturnLine` | `commercial_return_lines` | `id PK`, `company_id`, `return_id`, `product_id`, `sale_line_id`, `purchase_line_id`, `quantity`, `unit_cost`, `amount` | — | `backend/app/db/models/returns.py` |
| `DocumentRefund` | `document_refunds` | `id PK`, `company_id`, `branch_id`, `user_id`, `sale_id`, `purchase_id`, `cash_movement_id`, `amount`, `method`, `created_at` | — | `backend/app/db/models/returns.py` |
| `Plan` | `plans` | `id PK`, `code`, `name`, `description`, `status`, `created_at`, `updated_at` | `versions → PlanVersion` | `backend/app/db/models/subscription.py` |
| `PlanVersion` | `plan_versions` | `id PK`, `plan_id FK`, `version`, `price_monthly`, `billing_months`, `max_users`, `max_branches`, `max_products`, `features`, `is_available`, `created_at` | — | `backend/app/db/models/subscription.py` |
| `Subscription` | `subscriptions` | `id PK`, `company_id FK`, `plan_version_id FK`, `status`, `starts_on`, `ends_on`, `auto_renew`, `cancel_at_period_end`, `canceled_at`, `created_at`, `updated_at` | `periods → SubscriptionPeriod` | `backend/app/db/models/subscription.py` |
| `SubscriptionPeriod` | `subscription_periods` | `id PK`, `subscription_id FK`, `starts_on`, `ends_on`, `amount`, `currency`, `status`, `created_at` | — | `backend/app/db/models/subscription.py` |
| `SaleInvoice` | `sale_invoices` | `id PK`, `company_id FK`, `branch_id`, `client_id`, `user_id`, `code`, `idempotency_key`, `due_date`, `subtotal`, `tax_total`, `total`, `status`, `notes`, `created_at`, `updated_at` | — | `backend/app/db/models/transactions.py` |
| `SaleLine` | `sale_lines` | `id PK`, `company_id`, `invoice_id`, `product_id`, `product_name`, `quantity`, `unit_cost`, `unit_price`, `line_total` | — | `backend/app/db/models/transactions.py` |
| `CashSession` | `cash_sessions` | `id PK`, `company_id FK`, `branch_id`, `opened_by`, `closed_by`, `closing_note`, `opening_cash`, `counted_cash`, `expected_cash`, `status`, `opened_at`, `closed_at` | — | `backend/app/db/models/transactions.py` |
| `CashMovement` | `cash_movements` | `id PK`, `company_id FK`, `session_id`, `branch_id`, `user_id`, `movement_type`, `amount`, `method`, `affects_cash`, `description`, `reversal_of_id`, `source_type`, `source_id`, `idempotency_key`, `created_at` | — | `backend/app/db/models/transactions.py` |
| `SalePayment` | `sale_payments` | `id PK`, `company_id FK`, `invoice_id`, `branch_id`, `user_id`, `cash_movement_id`, `amount`, `method`, `idempotency_key`, `created_at` | — | `backend/app/db/models/transactions.py` |
| `Purchase` | `purchases` | `id PK`, `company_id FK`, `branch_id`, `supplier_id`, `user_id`, `code`, `idempotency_key`, `due_date`, `subtotal`, `total`, `status`, `notes`, `created_at` | — | `backend/app/db/models/transactions.py` |
| `PurchaseLine` | `purchase_lines` | `id PK`, `company_id`, `purchase_id`, `product_id`, `product_name`, `quantity`, `unit_cost`, `line_total` | — | `backend/app/db/models/transactions.py` |
| `PurchasePayment` | `purchase_payments` | `id PK`, `company_id FK`, `purchase_id`, `branch_id`, `user_id`, `cash_movement_id`, `amount`, `method`, `idempotency_key`, `created_at` | — | `backend/app/db/models/transactions.py` |
| `Expense` | `expenses` | `id PK`, `company_id FK`, `branch_id`, `session_id`, `user_id`, `cash_movement_id`, `status`, `category`, `description`, `amount`, `payment_method`, `receipt_reference`, `idempotency_key`, `created_at` | — | `backend/app/db/models/transactions.py` |

```mermaid
erDiagram
  AUDIT_EVENTS {
    uuid id PK
    uuid company_id FK
    uuid user_id FK
    string entity_type
    string action
    dict details
    datetime created_at
  }
  PRODUCT_CATEGORIES {
    uuid id PK
    uuid company_id FK
    string name
    boolean is_active
    datetime created_at
  }
  SUPPLIERS {
    uuid id PK
    uuid company_id FK
    string tax_id
    string name
    string email
    string phone
    string address
    boolean is_active
    datetime created_at
  }
  PRODUCTS {
    uuid id PK
    uuid company_id FK
    uuid category_id
    uuid supplier_id
    string sku
    string name
    boolean allow_fractional
    string unit
    decimal sale_price
    decimal cost_price
    decimal minimum_stock
    boolean is_active
    datetime created_at
  }
  INVENTORY_MOVEMENTS {
    uuid id PK
    uuid company_id FK
    uuid branch_id
    uuid product_id
    uuid user_id
    string movement_type
    decimal quantity_delta
    decimal unit_cost
    string reason
    string source_type
    uuid source_id
    uuid reversal_of_id FK
    datetime created_at
  }
  CLIENTS {
    uuid id PK
    uuid company_id FK
    string document_number
    string full_name
    string email
    string phone
    string address
    boolean is_active
    datetime created_at
    datetime updated_at
  }
  IDEMPOTENCY_REQUESTS {
    uuid company_id PK
    string operation PK
    string key PK
    string request_hash
    datetime created_at
  }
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
  INVENTORY_POSITIONS {
    uuid company_id PK
    uuid branch_id PK
    uuid product_id PK
    decimal minimum_stock
    decimal average_cost
  }
  PLATFORM_ACCESS {
    uuid user_id PK
    string role
    boolean is_active
    int token_version
    int failed_attempts
    datetime blocked_until
    datetime created_at
  }
  PLATFORM_AUDIT_EVENTS {
    uuid id PK
    uuid actor_user_id FK
    string source
    string action
    string entity_type
    uuid entity_id
    string reason
    dict details
    datetime created_at
  }
  COMMERCIAL_RETURNS {
    uuid id PK
    uuid company_id
    uuid branch_id
    uuid user_id
    uuid sale_id
    uuid purchase_id
    string reason
    boolean is_cancellation
    decimal amount
    datetime created_at
  }
  COMMERCIAL_RETURN_LINES {
    uuid id PK
    uuid company_id
    uuid return_id
    uuid product_id
    uuid sale_line_id
    uuid purchase_line_id
    decimal quantity
    decimal unit_cost
    decimal amount
  }
  DOCUMENT_REFUNDS {
    uuid id PK
    uuid company_id
    uuid branch_id
    uuid user_id
    uuid sale_id
    uuid purchase_id
    uuid cash_movement_id
    decimal amount
    string method
    datetime created_at
  }
  PLANS {
    uuid id PK
    string code
    string name
    string description
    string status
    datetime created_at
    datetime updated_at
  }
  PLAN_VERSIONS {
    uuid id PK
    uuid plan_id FK
    int version
    decimal price_monthly
    int billing_months
    int max_users
    int max_branches
    int max_products
    string features
    boolean is_available
    datetime created_at
  }
  SUBSCRIPTIONS {
    uuid id PK
    uuid company_id FK
    uuid plan_version_id FK
    string status
    date starts_on
    date ends_on
    boolean auto_renew
    boolean cancel_at_period_end
    datetime canceled_at
    datetime created_at
    datetime updated_at
  }
  SUBSCRIPTION_PERIODS {
    uuid id PK
    uuid subscription_id FK
    date starts_on
    date ends_on
    decimal amount
    string currency
    string status
    datetime created_at
  }
  SALE_INVOICES {
    uuid id PK
    uuid company_id FK
    uuid branch_id
    uuid client_id
    uuid user_id
    string code
    string idempotency_key
    date due_date
    decimal subtotal
    decimal tax_total
    decimal total
    string status
    string notes
    datetime created_at
    datetime updated_at
  }
  SALE_LINES {
    uuid id PK
    uuid company_id
    uuid invoice_id
    uuid product_id
    string product_name
    decimal quantity
    decimal unit_cost
    decimal unit_price
    decimal line_total
  }
  CASH_SESSIONS {
    uuid id PK
    uuid company_id FK
    uuid branch_id
    uuid opened_by
    uuid closed_by
    string closing_note
    decimal opening_cash
    decimal counted_cash
    decimal expected_cash
    string status
    datetime opened_at
    datetime closed_at
  }
  CASH_MOVEMENTS {
    uuid id PK
    uuid company_id FK
    uuid session_id
    uuid branch_id
    uuid user_id
    string movement_type
    decimal amount
    string method
    boolean affects_cash
    string description
    uuid reversal_of_id
    string source_type
    uuid source_id
    string idempotency_key
    datetime created_at
  }
  SALE_PAYMENTS {
    uuid id PK
    uuid company_id FK
    uuid invoice_id
    uuid branch_id
    uuid user_id
    uuid cash_movement_id
    decimal amount
    string method
    string idempotency_key
    datetime created_at
  }
  PURCHASES {
    uuid id PK
    uuid company_id FK
    uuid branch_id
    uuid supplier_id
    uuid user_id
    string code
    string idempotency_key
    date due_date
    decimal subtotal
    decimal total
    string status
    string notes
    datetime created_at
  }
  PURCHASE_LINES {
    uuid id PK
    uuid company_id
    uuid purchase_id
    uuid product_id
    string product_name
    decimal quantity
    decimal unit_cost
    decimal line_total
  }
  PURCHASE_PAYMENTS {
    uuid id PK
    uuid company_id FK
    uuid purchase_id
    uuid branch_id
    uuid user_id
    uuid cash_movement_id
    decimal amount
    string method
    string idempotency_key
    datetime created_at
  }
  EXPENSES {
    uuid id PK
    uuid company_id FK
    uuid branch_id
    uuid session_id
    uuid user_id
    uuid cash_movement_id
    string status
    string category
    string description
    decimal amount
    string payment_method
    string receipt_reference
    string idempotency_key
    datetime created_at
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
  PLANS ||--o{ PLAN_VERSIONS : versions
  SUBSCRIPTIONS ||--o{ SUBSCRIPTION_PERIODS : periods
```

El diagrama obtiene columnas y relaciones ORM declaradas en el código; no enumera todas las restricciones de base. La cardinalidad se representa de forma orientativa a partir de relaciones de colección y debe contrastarse con la migración.
<!-- END GENERATED CONTENT -->

## Aislamiento

La migración inicial contiene empresas, sucursales, usuarios globales, membresías, roles por empresa, permisos de catálogo y tablas de asignación. Las claves compuestas en asignaciones de rol/sucursal vinculan una membresía y recurso a la misma empresa. Las tablas de operaciones comerciales aún no existen.
