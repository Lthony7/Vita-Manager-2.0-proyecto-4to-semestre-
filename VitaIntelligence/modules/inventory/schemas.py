"""Esquemas Pydantic para el módulo de Gestión de Inventario.

Permite consultar el estado de existencias, registrar movimientos y
configurar niveles de stock mínimo para productos y sucursales.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date

from pydantic import BaseModel, Field, validator


# --- Parámetros de petición ---

class InventoryStatusRequest(BaseModel):
    """Solicitud para consultar el estado de inventario."""
    company_id: str = Field(..., description="ID de la empresa autenticada")
    branch_id: Optional[str] = Field(
        default=None, description="ID de sucursal opcional"
    )
    product_id: Optional[str] = Field(
        default=None, description="ID de producto opcional"
    )
    include_low_stock_only: bool = Field(
        default=False, description="Solo mostrar productos con stock bajo"
    )


class InventoryMovementCreate(BaseModel):
    """Parámetros para crear un movimiento de inventario."""
    product_id: str = Field(..., description="ID del producto")
    branch_id: str = Field(..., description="ID de la sucursal")
    movement_type: str = Field(
        ..., description="Tipo de movimiento: 'entrada', 'salida', 'ajuste'"
    )
    quantity: int = Field(..., ge=1, description="Cantidad movida")
    unit_cost: Optional[float] = Field(
        default=None, description="Costo unitario (opcional)"
    )
    reason: str = Field(..., min_length=1, description="Motivo del movimiento")
    date: Optional[str] = Field(
        default=None, description="Fecha del movimiento (YYYY-MM-DD)"
    )


class InventorySearchParams(BaseModel):
    """Parámetros de búsqueda de inventario."""
    sku: Optional[str] = Field(default=None, description="SKU del producto")
    min_stock: Optional[int] = Field(
        default=None, description="Stock mínimo para filtrar"
    )
    max_stock: Optional[int] = Field(
        default=None, description="Stock máximo para filtrar"
    )


# --- Respuestas ---

class InventoryProduct(BaseModel):
    """Producto con información de inventario."""
    product_id: str
    product_name: str
    sku: Optional[str] = None
    category: Optional[str] = None
    current_stock: int
    minimum_stock: int
    unit_of_measure: str = "unidad"
    last_movement_date: Optional[date] = None
    status: str  # e.g., "ok", "low_stock", "out_of_stock"


class InventoryMovement(BaseModel):
    """Registro de un movimiento de inventario."""
    id: str
    date: date
    product_name: str
    branch_name: str
    movement_type: str
    quantity: int
    unit_cost: Optional[float]
    total_cost: Optional[float]
    reason: str


class InventoryStatusResponse(BaseModel):
    """Respuesta del estado de inventario."""
    company_id: str
    branch_id: Optional[str]
    products: List[InventoryProduct]
    total_products: int
    low_stock_count: int
    out_of_stock_count: int
    generated_at: datetime


# --- Capabilidades ---

class InventoryCapabilities(BaseModel):
    """Capacidades del módulo de inventario."""
    track_stock_by_product: bool = True
    track_stock_by_branch: bool = True
    low_stock_alerts: bool = True
    movement_history: bool = True
    adjustment_support: bool = True


# --- Alertas e inventario AI ---

class InventoryAlert(BaseModel):
    """Alerta de inventario detectada.

    Representa un hallazgo importante en el análisis de inventario.
    """

    alert_id: str
    product_id: str
    product_name: str
    alert_type: str  # e.g., "low_stock", "obsolete", "abnormal_movement"
    severity: str  # e.g., "critical", "warning", "info"
    current_stock: int
    minimum_stock: int
    days_without_movement: Optional[int] = None
    message: str
    recommended_action: str


class StockAnalysis(BaseModel):
    """Análisis completo de stock de un producto.

    Incluye rotación, cobertura, estado de alertas y recomendaciones.
    """

    product_id: str
    product_name: str
    current_stock: int
    minimum_stock: int
    maximum_stock: int
    unit_of_measure: str
    days_since_last_movement: int
    inventory_turnover: Decimal  # Veces que se renovó el stock en el período
    days_of_coverage: int  # Días que el stock actual durará
    stock_status: str  # e.g., "ok", "low_stock", "out_of_stock", "obsolete"
    abnormal_movements: int  # Número de movimientos anormales detectados
    alerts: List[InventoryAlert]
    last_analysis: datetime


class ReplenishmentRecommendation(BaseModel):
    """Recomendación de reposición de stock.

    Basada en el modelo EOQ (Cantidad Económica de Pedido) y
    niveles de stock de seguridad.
    """

    product_id: str
    product_name: str
    current_stock: int
    minimum_stock: int
    recommended_order_quantity: int  # Cantidad Económica de Pedido
    order_frequency: str  # e.g., "weekly", "monthly", "biweekly"
    days_of_safety_stock: int  # Días de stock de seguridad
    estimated_lead_time: int  # Días esperados para la reposición
    total_estimated_cost: Decimal
    justification: str  # Razón de la recomendación


class InventoryTurnover(BaseModel):
    """Métricas de rotación de inventario para un producto."""

    product_id: str
    product_name: str
    turnover_rate: Decimal  # Veces por período
    period_days: int  # Longitud del período en días
    average_daily_sales: Decimal
    total_sold_units: int
    total_received_units: int
    stock_coverage_days: int
    efficiency_rating: str  # e.g., "high", "medium", "low"


class AbnormalMovement(BaseModel):
    """Movimiento anormal detectado en el inventario.

    Identifica picos inusuales, caídas repentinas o variaciones
    estadísticamente significativas.
    """

    movement_id: str
    product_id: str
    product_name: str
    branch_id: Optional[str]
    movement_date: date
    movement_type: str  # e.g., "spike", "drop", "anomalous_variation"
    original_quantity: int
    observed_quantity: int
    expected_range: tuple[int, int]  # (mínimo, máximo) esperados
    deviation_percentage: Decimal
    severity: str  # e.g., "critical", "warning", "info"
    recommended_action: str