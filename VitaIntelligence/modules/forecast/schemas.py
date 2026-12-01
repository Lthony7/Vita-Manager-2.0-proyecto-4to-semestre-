"""Esquemas Pydantic para el Motor de Pronósticos Vita Forecast.

Definen las peticiones y respuestas para solicitudes de pronóstico de demanda,
análisis por producto/sucursal, promedios móviles y modelos estadísticos.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field, validator


# --- Parámetros de petición ---

class ForecastRequest(BaseModel):
    """Solicitud de pronóstico de demanda.

    Permite solicitar pronósticos de demanda para productos o categorías
    en rangos de fecha específicos, con validación de contexto empresarial.
    """

    product_id: Optional[str] = Field(
        default=None, description="ID del producto (opcional; si no se provee, se usa categoría)"
    )
    category_id: Optional[str] = Field(
        default=None, description="ID de la categoría (opcional)"
    )
    horizon: int = Field(
        default=30, ge=1, le=365, description="Horizonte de pronóstico en días"
    )
    frequency: Optional[str] = Field(
        default="daily",
        description="Frecuencia del pronóstico: daily, weekly, monthly",
    )
    historical_start: Optional[date] = Field(
        default=None, description="Fecha de inicio de los datos históricos (YYYY-MM-DD)"
    )
    company_id: str = Field(..., description="ID de la empresa autenticada")

    @validator("horizon")
    def horizon_positive(cls, v: int) -> int:
        if v < 1 or v > 365:
            raise ValueError("horizon debe estar entre 1 y 365 días")
        return v

    @validator("frequency")
    def frequency_validator(cls, v: str) -> str:
        valid = {"daily", "weekly", "monthly"}
        if v not in valid:
            raise ValueError(f"frequency must be one of: {', '.join(valid)}")
        return v

    @validator("historical_start")
    def start_not_future(cls, v: date, values) -> date:
        # En implementación real compararía con la fecha actual de la empresa
        return v


class ForecastParams(BaseModel):
    """Parámetros adicionales para el pronóstico."""

    include_confidence_interval: bool = Field(
        default=True, description="Incluir intervalo de confianza en la respuesta"
    )
    seasonal_adjustment: bool = Field(
        default=True, description="Ajustar estacionalidad"
    )
    include_trend: bool = Field(default=True, description="Incluir tendencia a largo plazo")


# --- Elementos del pronóstico ---

class ForecastPoint(BaseModel):
    """Un punto individual del pronóstico.

    Representa una predicción para una fecha específica dentro del horizonte.
    """

    date: date
    predicted_demand: Decimal
    lower_bound: Optional[Decimal] = None  # Límite inferior del intervalo de confianza
    upper_bound: Optional[Decimal] = None  # Límite superior del intervalo de confianza
    confidence: float = Field(
        default=0.9, ge=0.0, le=1.0, description="Nivel de confianza (0.0 a 1.0)"
    )


class ForecastSummary(BaseModel):
    """Resumen estadístico del pronóstico."""

    total_predicted: Decimal
    average_daily: Decimal
    min_predicted: Decimal
    max_predicted: Decimal
    trend: Literal["increasing", "decreasing", "stable"]
    seasonality_strength: Decimal = Field(
        ge=0.0, le=1.0, description="Fuerza de estacionalidad (0.0 a 1.0)"
    )


class ForecastResponse(BaseModel):
    """Respuesta completa del pronóstico de demanda."""

    product_id: Optional[str] = None
    category_id: Optional[str] = None
    horizon_days: int
    frequency: str
    points: List[ForecastPoint]
    summary: ForecastSummary
    generated_at: datetime
    model_used: str
    confidence_score: float = Field(
        ge=0.0, le=1.0, description="Puntuación de confianza general (0.0 a 1.0)"
    )


# --- Capacidades del módulo ---

class ModuleCapabilities(BaseModel):
    """Capacidades del módulo de pronóstico Vita Forecast."""

    supported_horizons: List[int] = Field(
        default_factory=lambda: [7, 14, 30, 60, 90]
    )
    supported_frequencies: List[str] = Field(
        default_factory=lambda: ["daily", "weekly", "monthly"]
    )
    supported_products: bool = True
    supported_categories: bool = True
    include_confidence: bool = True


# --- Tipos auxiliares ---

from typing import Literal