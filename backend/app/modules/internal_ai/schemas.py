from datetime import date, datetime
from decimal import Decimal
from typing import Optional, List, Dict, Any, Union

from pydantic import BaseModel, Field, validator


# --- Peticiones ---

class InternalAISalesSummaryParams(BaseModel):
    start_date: Optional[date] = Field(default=None, description="Fecha inicio inclusiva (YYYY-MM-DD)")
    end_date: Optional[date] = Field(default=None, description="Fecha fin inclusiva (YYYY-MM-DD)")
    branch_id: Optional[str] = Field(default=None, description="ID de sucursal filtrado")
    product_id: Optional[str] = Field(default=None, description="ID de producto filtrado")

    @validator("end_date")
    def end_after_start(cls, v: Optional[date], values: dict[str, Any]) -> Optional[date]:
        start = values.get("start_date") if values else None
        if v and start and v < start:
            raise ValueError("end_date must be >= start_date")
        return v


class InternalAIInventoryStatusParams(BaseModel):
    branch_id: Optional[str] = Field(default=None, description="ID de sucursal filtrado")


class InternalAIMovementsParams(BaseModel):
    start_date: Optional[date] = Field(default=None, description="Fecha inicio inclusiva (YYYY-MM-DD)")
    end_date: Optional[date] = Field(default=None, description="Fecha fin inclusiva (YYYY-MM-DD)")
    branch_id: Optional[str] = Field(default=None, description="ID de sucursal filtrado")
    product_id: Optional[str] = Field(default=None, description="ID de producto filtrado")
    type_: Optional[str] = Field(default=None, description="Tipo: 'entrada' o 'salida'")

    @validator("type_")
    def valid_type(cls, v: Optional[str]) -> Optional[str]:
        if v and v.lower() not in {"entrada", "salida", "in", "out"}:
            raise ValueError("type_ must be 'entrada' or 'salida'")
        return v


class InternalAIFinanceSummaryParams(BaseModel):
    start_date: Optional[date] = Field(default=None, description="Fecha inicio inclusiva (YYYY-MM-DD)")
    end_date: Optional[date] = Field(default=None, description="Fecha fin inclusiva (YYYY-MM-DD)")

    @validator("end_date")
    def end_after_start_finance(cls, v: Optional[date], values: dict[str, Any]) -> Optional[date]:
        start = values.get("start_date") if values else None
        if v and start and v < start:
            raise ValueError("end_date must be >= start_date")
        return v


class InternalAIProductsPerformanceParams(BaseModel):
    start_date: Optional[date] = Field(default=None, description="Fecha inicio inclusiva (YYYY-MM-DD)")
    end_date: Optional[date] = Field(default=None, description="Fecha fin inclusiva (YYYY-MM-DD)")
    branch_id: Optional[str] = Field(default=None, description="ID de sucursal filtrado")


class InternalAIBranchesPerformanceParams(BaseModel):
    start_date: Optional[date] = Field(default=None, description="Fecha inicio inclusiva (YYYY-MM-DD)")
    end_date: Optional[date] = Field(default=None, description="Fecha fin inclusiva (YYYY-MM-DD)")

    @validator("end_date")
    def end_after_start_branches(cls, v: Optional[date], values: dict[str, Any]) -> Optional[date]:
        start = values.get("start_date") if values else None
        if v and start and v < start:
            raise ValueError("end_date must be >= start_date")
        return v


# --- Respuestas (structures) ---

class InternalAIProductSales(BaseModel):
    product_id: str
    product_name: str
    total_ventas: Decimal = Field(default=Decimal("0.00"), description="Monto en USD")
    unidades_vendidas: int = Field(default=0, description="Cantidad de unidades")
    utilidad: Optional[Decimal] = Field(default=None, description="Utilidad atribuida (puede ser None)")


class InternalAISalesSummaryResponse(BaseModel):
    total_ventas: Decimal = Field(default=Decimal("0.00"))
    ventas_por_producto: List[InternalAIProductSales] = Field(default_factory=list)
    ventas_por_sucursal: List[Dict[str, Any]] = Field(default_factory=list)
    periodo_inicio: Optional[str] = None
    periodo_fin: Optional[str] = None


class InternalAIInventoryProduct(BaseModel):
    product_id: str
    product_name: str
    sku: Optional[str] = None
    stock_actual: int = Field(default=0)
    stock_minimo: int = Field(default=1)
    bajo_stock: bool = Field(description="True si stock_actual < stock_minimo")


class InternalAIINventoryStatusResponse(BaseModel):
    productos: List[InternalAIInventoryProduct]
    total_productos: int
    productos_bajo_stock: int


class InternalAIMovement(BaseModel):
    date: str  # YYYY-MM-DD
    product_name: str
    branch_name: str
    type_: str  # 'entrada' o 'salida'
    quantity: int
    unit_cost: Decimal = Field(default=Decimal("0.00"))
    total: Decimal = Field(default=Decimal("0.00"))
    reason: str


class InternalAIMovementsSummary(BaseModel):
    entrada: int = 0
    salida: int = 0


class InternalAIMovementsResponse(BaseModel):
    movimientos: List[InternalAIMovement]
    total_movements: int
    summary: InternalAIMovementsSummary


class InternalAIFinanceSummaryResponse(BaseModel):
    ingresos: Decimal = Field(default=Decimal("0.00"))
    gastos: Decimal = Field(default=Decimal("0.00"))
    utilidad_neta: Decimal = Field(default=Decimal("0.00"))
    margen_bruto: Decimal = Field(default=Decimal("0.00"))
    periodo_inicio: Optional[str] = None
    periodo_fin: Optional[str] = None


class InternalAIProductPerformance(BaseModel):
    product_id: str
    product_name: str
    total_vendido: Decimal = Field(default=Decimal("0.00"))
    unidades_vendidas: int = Field(default=0)
    utilidad: Decimal = Field(default=Decimal("0.00"))


class InternalAIProductsPerformanceResponse(BaseModel):
    top_productos: List[InternalAIProductPerformance]
    peores_productos: List[InternalAIProductPerformance]


class InternalAIBranchPerformance(BaseModel):
    branch_id: str
    branch_name: str
    ventas: Decimal = Field(default=Decimal("0.00"))
    compras: Decimal = Field(default=Decimal("0.00"))
    utilidad: Decimal = Field(default=Decimal("0.00"))
    margen: Decimal = Field(default=Decimal("0.00"))


class InternalAIBranchesPerformanceResponse(BaseModel):
    sedes: List[InternalAIBranchPerformance]


# --- Parámetros de respuesta meta ---

class InternalAIMeta(BaseModel):
    version: str = "1.0"
    fuente: str = "TraceFlow SQLite local"
    generado_en: datetime = Field(default_factory=datetime.now)


# --- Schemas de error ---

class InternalAIError(BaseModel):
    code: str
    message: str


class InternalAIAPIError(BaseModel):
    detail: InternalAIError
    headers: Optional[Dict[str, str]] = None