"""Esquemas Pydantic para el módulo de Gastos.

Gestión de gastos operativos, clasificación de egresos y seguimiento
de costos por categoría para el comercio.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


class ExpenseCategory(BaseModel):
    """Categoría de gasto para clasificación."""

    id: str
    name: str
    description: Optional[str] = None
    is_active: bool = True


class ExpenseCreate(BaseModel):
    """Solicitud para registrar un nuevo gasto."""

    name: str = Field(..., description="Nombre del gasto (ej. 'Renta', 'Servicios')")
    category: str = Field(
        ...,
        description="Categoría del gasto: 'rent', 'utilities', 'salaries', 'marketing', 'others'"
    )
    amount: float = Field(..., ge=0, description="Monto del gasto")
    date: date = Field(..., description="Fecha del gasto (YYYY-MM-DD)")
    description: Optional[str] = Field(
        default=None, description="Descripción adicional"
    )
    reference_id: Optional[str] = Field(
        default=None, description="ID de referencia (compra, venta, etc.)"
    )
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal (opcional)"
    )

    @validator("category")
    def category_must_be_valid(cls, v: str) -> str:
        valid_categories = {"rent", "utilities", "salaries", "marketing", "others"}
        if v not in valid_categories:
            raise ValueError(
                f"Categoría inválida. Use: {', '.join(valid_categories)}"
            )
        return v


class ExpenseUpdate(BaseModel):
    """Solicitud para actualizar un gasto."""

    name: Optional[str] = Field(default=None, description="Nombre actualizado")
    amount: Optional[float] = Field(
        default=None, ge=0, description="Monto actualizado"
    )
    description: Optional[str] = Field(
        default=None, description="Descripción actualizada"
    )


class ExpenseResponse(BaseModel):
    """Respuesta con detalles de un gasto."""

    id: str
    name: str
    category: str
    amount: Decimal
    date: date
    description: Optional[str]
    reference_id: Optional[str]
    branch_id: Optional[str]
    created_at: date

    class Config:
        from_attributes = True


class ExpenseQuery(BaseModel):
    """Parámetros para consultar gastos."""

    start_date: Optional[date] = Field(
        default=None, description="Fecha inicio (YYYY-MM-DD)"
    )
    end_date: Optional[date] = Field(
        default=None, description="Fecha fin (YYYY-MM-DD)"
    )
    category: Optional[str] = Field(
        default=None, description="Filtrar por categoría"
    )


class ExpenseSummary(BaseModel):
    """Resumen de gastos para un período."""

    total_expenses: Decimal
    by_category: Dict[str, Decimal]
    by_day: List[Dict[str, Any]]
    number_of_expenses: int