"""Esquemas Pydantic para el módulo de Caja.

Gestión de entradas, salidas y balances de caja, así como registro de transacciones financieras
de uso diario en el comercio.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


class CashMovementCreate(BaseModel):
    """Solicitud para crear un movimiento de caja."""

    movement_type: str = Field(
        ...,
        description="Tipo de movimiento: 'entrada', 'salida'",
    )
    amount: float = Field(
        ..., ge=0, description="Monto del movimiento"
    )
    category: str = Field(
        ...,
        description="Categoría: 'ventas', 'proveedores', 'operaciones', 'nómina', 'otros'",
    )
    description: str = Field(
        ..., min_length=1, description="Descripción del movimiento"
    )
    date: date = Field(
        ..., description="Fecha del movimiento (YYYY-MM-DD)"
    )
    reference_id: Optional[str] = Field(
        default=None, description="ID de referencia (venta, compra, etc.)"
    )
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal (opcional)"
    )


class CashMovementUpdate(BaseModel):
    """Solicitud para actualizar un movimiento de caja."""

    amount: Optional[float] = Field(
        default=None, ge=0, description="Monto actualizado"
    )
    description: Optional[str] = Field(
        default=None, description="Descripción actualizada"
    )


class CashMovementResponse(BaseModel):
    """Respuesta con detalles de un movimiento de caja."""

    id: str
    movement_type: str
    amount: Decimal
    category: str
    description: str
    date: date
    reference_id: Optional[str]
    branch_id: Optional[str]
    created_at: date

    class Config:
        from_attributes = True


class CashMovementQuery(BaseModel):
    """Parámetros para consultar movimientos de caja."""

    start_date: Optional[date] = Field(
        default=None, description="Fecha inicio (YYYY-MM-DD)"
    )
    end_date: Optional[date] = Field(
        default=None, description="Fecha fin (YYYY-MM-DD)"
    )
    movement_type: Optional[str] = Field(
        default=None, description="Filtrar por tipo: entrada/salida"
    )
    category: Optional[str] = Field(
        default=None, description="Filtrar por categoría"
    )


class CashBalance(BaseModel):
    """Resumen del balance de caja."""

    opening_balance: Decimal
    total_entries: Decimal
    total_exits: Decimal
    closing_balance: Decimal
    net_change: Decimal
    as_of_date: date