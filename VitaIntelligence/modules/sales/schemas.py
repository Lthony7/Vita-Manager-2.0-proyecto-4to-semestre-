"""Esquemas Pydantic para el módulo de Ventas.

Gestión de cotizaciones, órdenes de venta, facturación y registro de transacciones de ventas.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


class SaleCreate(BaseModel):
    """Solicitud para registrar una venta."""

    client_id: str = Field(..., description="ID del cliente")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal (opcional)"
    )
    items: List[Dict[str, Any]] = Field(
        ...,
        description="Lista de artículos vendidos",
    )
    observations: Optional[str] = Field(
        default=None, description="Observaciones adicionales"
    )
    payment_method: str = Field(
        ...,
        description="Método de pago: 'efectivo', 'transferencia', 'tarjeta', 'credito'",
    )
    discount_percentage: float = Field(
        default=0.0, ge=0, le=100, description="Descuento en porcentaje"
    )
    tax_rate: float = Field(
        default=0.12, ge=0, le=1, description="Tasa de IVA (12% por defecto en Ecuador)"
    )

    @validator("payment_method")
    def payment_method_must_be_valid(cls, v: str) -> str:
        valid_methods = {"efectivo", "transferencia", "tarjeta", "credito"}
        if v not in valid_methods:
            raise ValueError(
                f"Método de pago inválido. Use: {', '.join(valid_methods)}"
            )
        return v


class SaleItem(BaseModel):
    """Artículo individual dentro de una venta."""

    product_id: str = Field(..., description="ID del producto")
    product_name: str = Field(..., description="Nombre del producto")
    quantity: int = Field(..., ge=1, description="Cantidad vendida")
    unit_price: float = Field(..., ge=0, description="Precio unitario")
    discount_percentage: float = Field(
        default=0.0, ge=0, le=100, description="Descuento por artículo en %"
    )
    total_price: float = Field(..., description="Precio total del ítem")


class SaleUpdate(BaseModel):
    """Solicitud para actualizar una venta (solo campos opcionales)."""

    observations: Optional[str] = Field(
        default=None, description "Observaciones actualizadas"
    )
    payment_method: Optional[str] = Field(
        default=None, description="Método de pago actualizado"
    )


class SaleResponse(BaseModel):
    """Respuesta con detalles de una venta."""

    id: str
    client_id: str
    branch_id: Optional[str]
    items: List[SaleItem]
    observations: Optional[str]
    payment_method: str
    discount_percentage: float
    tax_rate: float
    subtotal: Decimal
    tax_amount: Decimal
    total: Decimal
    status: str  # e.g., "pending", "paid", "cancelled"
    sale_date: date
    created_at: date

    class Config:
        from_attributes = True


class SaleQueryParams(BaseModel):
    """Parámetros para consultar ventas."""

    start_date: Optional[date] = Field(
        default=None, description="Fecha inicio (YYYY-MM-DD)"
    )
    end_date: Optional[date] = Field(
        default=None, description="Fecha fin (YYYY-MM-DD)"
    )
    client_id: Optional[str] = Field(
        default=None, description="Filtrar por cliente"
    )
    branch_id: Optional[str] = Field(
        default=None, description="Filtrar por sucursal"
    )
    min_total: Optional[float] = Field(
        default=None, ge=0, description="Monto mínimo total"
    )
    max_total: Optional[float] = Field(
        default=None, ge=0, description="Monto máximo total"
    )
    status: Optional[str] = Field(
        default=None, description="Filtrar por estado"
    )


class SaleSummary(BaseModel):
    """Resumen de ventas para un período."""

    total_sales: int
    total_revenue: Decimal
    total_discounts: Decimal
    total_tax: Decimal
    average_ticket: Decimal
    items_sold: int