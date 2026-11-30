from fastapi import APIRouter

from app.modules.catalog.router import router as catalog_router
from app.modules.clients.router import router as clients_router
from app.modules.identity.management_router import router as identity_management_router
from app.modules.identity.router import router as identity_router
from app.modules.reports.router import router as dashboard_router
from app.modules.system.router import router as system_router
from app.modules.transactions.router import (
    cash_router,
    expenses_router,
    purchases_router,
    sales_router,
)

api_router = APIRouter(prefix="/api/v1")
api_router.include_router(system_router)
api_router.include_router(identity_router)
api_router.include_router(identity_management_router)
api_router.include_router(clients_router)
api_router.include_router(catalog_router)
api_router.include_router(sales_router)
api_router.include_router(cash_router)
api_router.include_router(purchases_router)
api_router.include_router(expenses_router)
api_router.include_router(dashboard_router)
