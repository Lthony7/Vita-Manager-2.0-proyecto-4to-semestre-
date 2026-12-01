"""Router principal de la API v1.

Incluye todos los routers modulares de Vita Intelligence.
"""

from fastapi import APIRouter

api_router = APIRouter()

# Sub-routers de la API v1
from api.v1 import assistant, forecast, inventory, finance, automation
from api.v1 import clients, catalog, sales, purchases, cash, expenses, reports

api_router.include_router(assistant.router, prefix="/assistant", tags=["assistant"])
api_router.include_router(forecast.router, prefix="/forecast", tags=["forecast"])
api_router.include_router(inventory.router, prefix="/inventory", tags=["inventory"])
api_router.include_router(finance.router, prefix="/finance", tags=["finance"])
api_router.include_router(automation.router, prefix="/automation", tags=["automation"])
api_router.include_router(clients.router, prefix="/clients", tags=["clients"])
api_router.include_router(catalog.router, prefix="/catalog", tags=["catalog"])
api_router.include_router(sales.router, prefix="/sales", tags=["sales"])
api_router.include_router(purchases.router, prefix="/purchases", tags=["purchases"])
api_router.include_router(cash.router, prefix="/cash", tags=["cash"])
api_router.include_router(expenses.router, prefix="/expenses", tags=["expenses"])
api_router.include_router(reports.router, prefix="/reports", tags=["reports"])