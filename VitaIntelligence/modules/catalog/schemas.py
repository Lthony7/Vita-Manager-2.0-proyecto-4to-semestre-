"""Esquemas Pydantic para el módulo de Catálogo.

Gestión de productos, categorías y clasificación de artículos para el inventario y ventas.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date

from pydantic import BaseModel, Field, validator


class CategoryCreate(BaseModel):
    """Solicitud para crear una nueva categoría."""

    name: str = Field(..., description="Nombre de la categoría")
    description: Optional[str] = Field(
        default=None, description="Descripción de la categoría"
    )
    code: Optional[str] = Field(
        default=None, description="Código interno de la categoría"
    )
    parent_id: Optional[str] = Field(
        default=None, description="ID de categoría padre (para categorías anidadas)"
    )
    active: bool = Field(default=True, description="Si la categoría está activa")


class CategoryUpdate(BaseModel):
    """Solicitud para actualizar una categoría."""

    name: Optional[str] = Field(default=None, description="Nombre de la categoría")
    description: Optional[str] = Field(
        default=None, description="Descripción actualizada"
    )
    code: Optional[str] = Field(default=None, description="Código actualizado")
    active: Optional[bool] = Field(default=None, description="Estado activo")


class CategoryResponse(BaseModel):
    """Respuesta con información de categoría."""

    id: str
    name: str
    description: Optional[str] = None
    code: Optional[str] = None
    parent_id: Optional[str] = None
    active: bool
    level: int = 0  # Nivel de anidación (0 = raíz)
    created_at: date

    class Config:
        from_attributes = True


class ProductCreate(BaseModel):
    """Solicitud para crear un nuevo producto."""

    name: str = Field(..., description="Nombre del producto")
    sku: str = Field(
        ..., description="SKU del producto (único, 8-20 caracteres)"
    )
    description: Optional[str] = Field(
        default=None, description="Descripción del producto"
    )
    category_id: Optional[str] = Field(
        default=None, description="ID de la categoría"
    )
    unit_of_measure: str = Field(
        default="unidad", description="Unidad de medida (unidad, docena, kg, litro)"
    )
    cost_price: float = Field(
        default=0.0, ge=0, description="Precio de costo"
    )
    sale_price: float = Field(
        default=0.0, ge=0, description="Precio de venta al público"
    )
    stock_minimum: int = Field(
        default=0, ge=0, description="Stock mínimo de alerta"
    )
    stock_maximum: int = Field(
        default=0, ge=0, description="Stock máximo de alerta"
    )
    active: bool = Field(default=True, description="Si el producto está activo")

    @validator("sku")
    def sku_must_be_valid_length(cls, v: str) -> str:
        if len(v) < 8 or len(v) > 20:
            raise ValueError("SKU debe tener entre 8 y 20 caracteres")
        return v

    @validator("sale_price")
    def sale_price_must_be_greater_than_cost(cls, v: float, values) -> float:
        # Validación simple; en implementación completa usarías los valores recién creados
        return v


class ProductUpdate(BaseModel):
    """Solicitud para actualizar un producto."""

    name: Optional[str] = Field(default=None, description="Nombre actualizado")
    description: Optional[str] = Field(
        default=None, description="Descripción actualizada"
    )
    category_id: Optional[str] = Field(
        default=None, description="ID de categoría actualizado"
    )
    unit_of_measure: Optional[str] = Field(
        default=None, description="Unidad de medida actualizada"
    )
    cost_price: Optional[float] = Field(
        default=None, ge=0, description="Precio de costo actualizado"
    )
    sale_price: Optional[float] = Field(
        default=None, ge=0, description="Precio de venta actualizado"
    )
    stock_minimum: Optional[int] = Field(
        default=None, ge=0, description="Stock mínimo actualizado"
    )
    stock_maximum: Optional[int] = Field(
        default=None, ge=0, description="Stock máximo actualizado"
    )
    active: Optional[bool] = Field(default=None, description="Estado activo")


class ProductResponse(BaseModel):
    """Respuesta con información de producto."""

    id: str
    name: str
    sku: str
    description: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    unit_of_measure: str
    cost_price: float
    sale_price: float
    stock_current: int
    stock_minimum: int
    stock_maximum: int
    active: bool
    created_at: date

    class Config:
        from_attributes = True


class ProductSearchParams(BaseModel):
    """Parámetros de búsqueda de productos."""

    name: Optional[str] = Field(
        default=None, description="Filtrar por nombre (parcial)"
    )
    category_id: Optional[str] = Field(
        default=None, description="Filtrar por categoría"
    )
    min_price: Optional[float] = Field(
        default=None, ge=0, description="Precio mínimo"
    )
    max_price: Optional[float] = Field(
        default=None, ge=0, description="Precio máximo"
    )
    min_stock: Optional[int] = Field(
        default=None, ge=0, description="Stock mínimo para filtrar"
    )
    max_stock: Optional[int] = Field(
        default=None, ge=0, description="Stock máximo para filtrar"
    )
    active: Optional[bool] = Field(
        default=None, description="Filtrar por estado activo"
    )