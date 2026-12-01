"""Esquemas Pydantic para el módulo de Reportes.

Proporciona esquemas para solicitar diversos reportes comerciales,
financieros y operativos, con formátos estandarizados y filtros
por período y empresa.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


class ReportRequest(BaseModel):
    """Solicitud genérica de reporte."""

    report_type: str = Field(
        ...,
        description="Tipo de reporte: 'sales', 'purchases', 'cash', 'inventory', 'clients', 'suppliers'",
    )
    start_date: date = Field(..., description="Fecha inicio (YYYY-MM-DD)")
    end_date: date = Field(..., description="Fecha fin (YYYY-MM-DD)")
    company_id: str = Field(..., description="ID de la empresa")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal (opcional)"
    )
    format: str = Field(
        default="json",
        description="Formato de salida: 'json', 'csv', 'excel'",
    )
    include_charts: bool = Field(
        default=False, description="Incluir datos para gráficos"
    )


class ReportSummary(BaseModel):
    """Resumen ejecutivo de un reporte."""

    total_records: int
    period_start: date
    period_end: date
    company_id: str
    generated_at: date


class SalesReportData(BaseModel):
    """Datos para un reporte de ventas."""

    total_sales: int
    total_revenue: Decimal
    total_discounts: Decimal
    total_tax: Decimal
    average_ticket: Decimal
    items_sold: int
    by_product: List[Dict[str, Any]]
    by_day: List[Dict[str, Any]]


class PurchasesReportData(BaseModel):
    """Datos para un reporte de compras."""

    total_purchases: int
    total_cost: Decimal
    total_discounts: Decimal
    total_tax: Decimal
    average_ticket: Decimal


class CashReportData(BaseModel):
    """Datos para un reporte de caja."""

    opening_balance: Decimal
    total_entries: Decimal
    total_exits: Decimal
    closing_balance: Decimal
    net_change: Decimal


class InventoryReportData(BaseModel):
    """Datos para un reporte de inventario."""

    total_products: int
    low_stock_products: int
    out_of_stock_products: int
    total_value: Decimal
    by_category: List[Dict[str, Any]]


class ClientReportData(BaseModel):
    """Datos para un reporte de clientes."""

    total_clients: int
    active_clients: int
    new_clients_period: int
    by_city: List[Dict[str, Any]]


class ReportResponse(BaseModel):
    """Respuesta estándar de un reporte."""

    report_id: str
    report_type: str
    summary: ReportSummary
    data: Dict[str, Any]
    format: str
    generated_at: date
    download_url: Optional[str] = None