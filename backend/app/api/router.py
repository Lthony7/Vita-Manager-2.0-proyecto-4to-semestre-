from fastapi import APIRouter

from app.modules.catalog.router import router as catalog_router
from app.modules.catalog.stock import router as stock_router
from app.modules.clients.history import router as partner_history_router
from app.modules.clients.router import router as clients_router
from app.modules.identity.management_router import router as identity_management_router
from app.modules.identity.router import router as identity_router
from app.modules.platform.plans import router as platform_plans_router
from app.modules.platform.router import router as platform_router
from app.modules.platform.subscriptions import router as platform_subscriptions_router
from app.modules.platform.tenants import router as platform_tenants_router
from app.modules.reports.commercial import router as commercial_reports_router
from app.modules.reports.router import router as dashboard_router
from app.modules.subscriptions.router import router as subscription_router
from app.modules.system.router import router as system_router
from app.modules.transactions.cash_history import router as cash_history_router
from app.modules.transactions.returns import router as returns_router
from app.modules.transactions.router import (
    cash_router,
    expenses_router,
    purchases_router,
    sales_router,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(system_router)
api_router.include_router(identity_router)
api_router.include_router(platform_router)
api_router.include_router(platform_plans_router)
api_router.include_router(platform_subscriptions_router)
api_router.include_router(platform_tenants_router)
api_router.include_router(identity_management_router)
api_router.include_router(clients_router)
api_router.include_router(catalog_router)
api_router.include_router(stock_router)
api_router.include_router(sales_router)
api_router.include_router(cash_router)
api_router.include_router(cash_history_router)
api_router.include_router(purchases_router)
api_router.include_router(expenses_router)
api_router.include_router(dashboard_router)
api_router.include_router(commercial_reports_router)
api_router.include_router(returns_router)
api_router.include_router(partner_history_router)
api_router.include_router(subscription_router)
