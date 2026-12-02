# Endpoints y contratos REST

La tabla se obtiene de decoradores FastAPI. Los modelos de entrada/salida y dependencias son la fuente del contrato completo; FastAPI expone OpenAPI en `/docs` al iniciar el backend.

<!-- BEGIN GENERATED CONTENT -->
Generado: **2026-12-01T21:50:20-05:00** · Fuente: routers FastAPI bajo `backend/app/` (lectura AST).

| Método | Ruta | Módulo/etiqueta | Handler |
|---|---|---|---|
| `GET` | `/` | app | `root` |
| `GET` | `/api/v1/administration/branches` | identity | `get_branches` |
| `GET` | `/api/v1/administration/permissions` | identity | `get_permissions` |
| `GET` | `/api/v1/administration/roles` | identity | `get_roles` |
| `POST` | `/api/v1/administration/roles` | identity | `post_role` |
| `DELETE` | `/api/v1/administration/roles/{role_id}` | identity | `delete_role_route` |
| `PUT` | `/api/v1/administration/roles/{role_id}` | identity | `put_role` |
| `GET` | `/api/v1/administration/users` | identity | `get_users` |
| `POST` | `/api/v1/administration/users` | identity | `post_user` |
| `PATCH` | `/api/v1/administration/users/{membership_id}` | identity | `patch_user` |
| `GET` | `/api/v1/auth/initial-setup` | identity | `get_initial_setup_status` |
| `POST` | `/api/v1/auth/initial-setup` | identity | `create_initial_setup` |
| `GET` | `/api/v1/auth/me` | identity | `get_profile` |
| `POST` | `/api/v1/auth/token` | identity | `create_token` |
| `POST` | `/api/v1/cash-movements/{movement_id}/reverse` | transactions | `reverse_manual` |
| `POST` | `/api/v1/cash-sessions/` | transactions | `open_cash_session` |
| `GET` | `/api/v1/cash-sessions/current` | transactions | `current_cash_session` |
| `GET` | `/api/v1/cash-sessions/history` | transactions | `cash_history` |
| `POST` | `/api/v1/cash-sessions/{session_id}/close` | transactions | `close_cash_session` |
| `GET` | `/api/v1/cash-sessions/{session_id}/movements` | transactions | `list_cash_movements` |
| `POST` | `/api/v1/cash-sessions/{session_id}/movements` | transactions | `create_cash_movement` |
| `GET` | `/api/v1/categories` | catalog | `list_categories` |
| `POST` | `/api/v1/categories` | catalog | `create_category` |
| `DELETE` | `/api/v1/categories/{category_id}` | catalog | `deactivate_category` |
| `PUT` | `/api/v1/categories/{category_id}` | catalog | `update_category` |
| `GET` | `/api/v1/clients/` | clients | `list_clients` |
| `POST` | `/api/v1/clients/` | clients | `create_client` |
| `DELETE` | `/api/v1/clients/{client_id}` | clients | `deactivate_client` |
| `GET` | `/api/v1/clients/{client_id}` | clients | `get_client` |
| `PUT` | `/api/v1/clients/{client_id}` | clients | `update_client` |
| `GET` | `/api/v1/dashboard/summary` | reports | `dashboard_summary` |
| `GET` | `/api/v1/expenses/` | transactions | `list_expenses` |
| `POST` | `/api/v1/expenses/` | transactions | `create_expense` |
| `POST` | `/api/v1/expenses/{expense_id}/void` | transactions | `void_expense` |
| `GET` | `/api/v1/platform/administrators` | platform | `administrators` |
| `POST` | `/api/v1/platform/administrators` | platform | `grant` |
| `PUT` | `/api/v1/platform/administrators/{user_id}` | platform | `update_access` |
| `GET` | `/api/v1/platform/audit` | platform | `audit` |
| `POST` | `/api/v1/platform/auth/logout` | platform | `logout` |
| `GET` | `/api/v1/platform/auth/me` | platform | `profile` |
| `POST` | `/api/v1/platform/auth/token` | platform | `token` |
| `GET` | `/api/v1/platform/companies` | platform | `companies` |
| `POST` | `/api/v1/platform/companies/` | platform | `create_company` |
| `GET` | `/api/v1/platform/companies/{company_id}` | platform | `detail` |
| `PUT` | `/api/v1/platform/companies/{company_id}` | platform | `update_company` |
| `POST` | `/api/v1/platform/companies/{company_id}/branches` | platform | `create_branch` |
| `PUT` | `/api/v1/platform/companies/{company_id}/branches/{branch_id}` | platform | `update_branch` |
| `PUT` | `/api/v1/platform/companies/{company_id}/memberships` | platform | `save_member` |
| `GET` | `/api/v1/platform/companies/{company_id}/subscription` | platform | `company_subscription` |
| `PUT` | `/api/v1/platform/companies/{company_id}/subscription` | platform | `assign_company_subscription` |
| `POST` | `/api/v1/platform/companies/{company_id}/subscription/cancel` | platform | `cancel_company_subscription` |
| `POST` | `/api/v1/platform/companies/{company_id}/subscription/renew` | platform | `renew_company_subscription` |
| `GET` | `/api/v1/platform/overview` | platform | `overview` |
| `GET` | `/api/v1/platform/plans` | platform | `list_plans` |
| `POST` | `/api/v1/platform/plans` | platform | `create_plan` |
| `GET` | `/api/v1/platform/plans/versions/available` | platform | `available_plan_versions` |
| `GET` | `/api/v1/platform/plans/{plan_id}` | platform | `plan_detail` |
| `PUT` | `/api/v1/platform/plans/{plan_id}` | platform | `update_plan` |
| `GET` | `/api/v1/platform/plans/{plan_id}/subscriptions` | platform | `plan_subscriptions` |
| `POST` | `/api/v1/platform/plans/{plan_id}/versions` | platform | `create_plan_version` |
| `GET` | `/api/v1/platform/subscriptions` | platform | `list_subscriptions` |
| `GET` | `/api/v1/products` | catalog | `list_products` |
| `POST` | `/api/v1/products` | catalog | `create_product` |
| `DELETE` | `/api/v1/products/{product_id}` | catalog | `deactivate_product` |
| `PUT` | `/api/v1/products/{product_id}` | catalog | `update_product` |
| `GET` | `/api/v1/products/{product_id}/movements` | catalog | `list_inventory_movements` |
| `POST` | `/api/v1/products/{product_id}/movements` | catalog | `create_inventory_movement` |
| `GET` | `/api/v1/products/{product_id}/stock` | catalog | `branch_stock` |
| `PATCH` | `/api/v1/products/{product_id}/stock/{branch_id}` | catalog | `update_minimum` |
| `GET` | `/api/v1/purchases/` | transactions | `list_purchases` |
| `POST` | `/api/v1/purchases/` | transactions | `create_purchase` |
| `GET` | `/api/v1/purchases/{purchase_id}` | transactions | `get_purchase` |
| `POST` | `/api/v1/purchases/{purchase_id}/payments` | transactions | `create_purchase_payment` |
| `GET` | `/api/v1/reports/{report}` | reports | `commercial_report` |
| `GET` | `/api/v1/sales/` | transactions | `list_sales` |
| `POST` | `/api/v1/sales/` | transactions | `create_sale` |
| `GET` | `/api/v1/sales/{invoice_id}` | transactions | `get_sale` |
| `GET` | `/api/v1/sales/{invoice_id}/payments` | transactions | `list_sale_payments` |
| `POST` | `/api/v1/sales/{invoice_id}/payments` | transactions | `create_sale_payment` |
| `GET` | `/api/v1/subscription` | subscriptions | `current_subscription` |
| `GET` | `/api/v1/suppliers` | catalog | `list_suppliers` |
| `POST` | `/api/v1/suppliers` | catalog | `create_supplier` |
| `DELETE` | `/api/v1/suppliers/{supplier_id}` | catalog | `deactivate_supplier` |
| `PUT` | `/api/v1/suppliers/{supplier_id}` | catalog | `update_supplier` |
| `GET` | `/api/v1/system/health/live` | system | `liveness` |
| `GET` | `/api/v1/system/health/ready` | system | `readiness` |
| `POST` | `/api/v1/{kind}/{document_id}/refunds` | transactions | `create_refund` |
| `GET` | `/api/v1/{kind}/{document_id}/returns` | transactions | `list_returns` |
| `POST` | `/api/v1/{kind}/{document_id}/returns` | transactions | `create_return` |
| `GET` | `/api/v1/{kind}/{document_id}/settlements` | transactions | `settlements` |
| `GET` | `/api/v1/{kind}/{entity_id}/audit` | clients | `audit_history` |
| `GET` | `/api/v1/{kind}/{entity_id}/history` | clients | `commercial_history` |
| `PATCH` | `/api/v1/{kind}/{entity_id}/state` | clients | `change_state` |
<!-- END GENERATED CONTENT -->

## Alcance actual

Solo se documentan las rutas presentes en código. No se generan filas ficticias para módulos comerciales planeados. Respuestas y esquemas detallados pueden consultarse en OpenAPI cuando la API esté ejecutándose.
