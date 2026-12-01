"""Esquemas Pydantic para el módulo de Compras.

Gestión de proveedores, órdenes de compra, recibos y registro de transacciones de adquisición.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


class PurchaseCreate(BaseModel):
    """Solicitud para registrar una nueva compra."""

    supplier_id: str = Field(..., description="ID del proveedor")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal (opcional)"
    )
    items: List[Dict[str, Any]] = Field(
        ...,
        description="Lista de artículos comprados",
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
        default=0.12, ge=0, le=1, description="Tasa de IVA"
    )

    @validator("payment_method")
    def payment_method_must_be_valid(cls, v: str) -> str:
        valid_methods = {"efectivo", "transferencia", "tarjeta", "credito"}
        if v not in valid_methods:
            raise ValueError(
                f"Método de pago inválido. Use: {', '.join(valid_methods)}"
            )
        return v


class PurchaseItem(BaseModel):
    """Artículo individual dentro de una compra."""

    product_id: str = Field(..., description="ID del producto")
    product_name: str = Field(..., description="Nombre del producto")
    quantity: int = Field(..., ge=1, description="Cantidad comprada")
    unit_price: float = Field(..., ge=0, description="Precio unitario")
    discount_percentage: float = Field(
        default=0.0, ge=0, le=100, description="Descuento por artículo en %"
    )
    total_price: float = Field(..., description="Precio total del ítem")


class PurchaseUpdate(BaseModel):
    """Solicitud para actualizar una compra (solo campos opcionales)."""

    observations: Optional[str] = Field(
        default=None, description="Observaciones actualizadas"
    )
    payment_method: Optional[str] = Field(
        default=None, description="Método de pago actualizado"
    )


class PurchaseResponse(BaseModel):
    """Respuesta con detalles de una compra."""

    id: str
    supplier_id: str
    branch_id: Optional[str]
    items: List[PurchaseItem]
    observations: Optional[str]
    payment_method: str
    discount_percentage: float
    tax_rate: float
    subtotal: Decimal
    discount_amount: Decimal
    tax_amount: Decimal
    total: Decimal
    status: str  # e.g., "pending", "received", "cancelled"
    purchase_date: date
    created_at: date

    class Config:
        from_attributes = True


class PurchaseQueryParams(BaseModel):
    """Parámetros para consultar compras."""

    start_date: Optional[date] = Field(
        default=None, description="Fecha inicio (YYYY-MM-DD)"
    )
    end_date: Optional[date] = Field(
        default=None, description="Fecha fin (YYYY-MM-DD)"
    )
    supplier_id: Optional[str] = Field(
        default=None, description="Filtrar por proveedor"
    )
    min_total: Optional[float] = Field(
        default=None, ge=0, description="Monto mínimo total"
    )
    max_total: Optional[float] = Field(
        default=None, ge=0, description="Monto máximo total"
    )


class PurchaseSummary(BaseModel):
    """Resumen de compras para un período."""

    total_purchases: int
    total_cost: Decimal
    total_discounts: Decimal
    total_tax: Decimal
    average_ticket: Decimal