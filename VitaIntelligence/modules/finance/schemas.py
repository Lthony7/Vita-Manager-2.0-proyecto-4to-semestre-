"""Esquemas Pydantic para el módulo de Finanzas.

Permite solicitar análisis financiero, reporte de ingresos/gastos,
cálculo de márgenes y otros indicadores financieros.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field, validator


# --- Parámetros de petición ---

class FinanceSummaryRequest(BaseModel):
    """Solicitud de resumen financiero."""
    company_id: str = Field(..., description="ID de la empresa autenticada")
    start_date: date = Field(..., description="Fecha inicio (YYYY-MM-DD)")
    end_date: date = Field(..., description="Fecha fin (YYYY-MM-DD)")
    include_details: bool = Field(
        default=False, description="Incluir detalles por categoría"
    )
    currency: str = Field(default="USD", description="Moneda de reporte")

    @validator("end_date")
    def end_after_start(cls, v: date, values) -> date:
        # start_date puede venir en values.data o values.initial
        start_val = None
        if hasattr(values, "data") and values.data and "start_date" in values.data:
            start_val = values.data["start_date"]
        if isinstance(start_val, str):
            from datetime import datetime
            start_val = datetime.strptime(start_val, "%Y-%m-%d").date()
        if start_val is not None and v < start_val:
            raise ValueError("end_date must be >= start_date")
        return v


class FinanceAnalysisParams(BaseModel):
    """Parámetros adicionales para análisis financiero."""
    include_cash_flow: bool = Field(default=True, description="Incluir flujo de efectivo")
    include_working_capital: bool = Field(
        default=True, description="Incluir capital de trabajo"
    )


# --- Respuestas ---

class FinanceLine(BaseModel):
    """Línea individual de un reporte financiero."""
    date: date
    description: str
    amount: Decimal
    category: str
    type: str  # "income", "expense", "asset", "liability"


class FinanceSummary(BaseModel):
    """Resumen financiero aggregated."""
    total_income: Decimal
    total_expenses: Decimal
    net_income: Decimal
    gross_margin: Optional[Decimal] = None
    period_start: date
    period_end: date
    currency: str


class CashFlowEntry(BaseModel):
    """Entrada de flujo de efectivo."""
    date: date
    opening_balance: Decimal
    closing_balance: Decimal
    cash_in: Decimal
    cash_out: Decimal
    net_change: Decimal


class FinanceResponse(BaseModel):
    """Respuesta completa de análisis financiero."""
    summary: FinanceSummary
    income_breakdown: List[FinanceLine]
    expense_breakdown: List[FinanceLine]
    cash_flow: Optional[List[CashFlowEntry]] = None
    generated_at: datetime
    model_used: str


# --- Capabilidades ---

class FinanceCapabilities(BaseModel):
    """Capacidades del módulo de finanzas."""
    income_tracking: bool = True
    expense_tracking: bool = True
    profit_analysis: bool = True
    cash_flow_analysis: bool = True
    margin_calculation: bool = True
    multi_currency: bool = True


# --- Finanzas Avanzadas (Motor 4) ---

class APEntry(BaseModel):
    """Cuenta por pagar entry.

    Representa un acreedor y el monto pendiente.
    """

    vendor_id: str
    vendor_name: str
    outstanding_amount: Decimal
    due_date: date
    invoice_number: str
    description: str
    is_overdue: bool


class AREntry(BaseModel):
    """Cuenta por cobrar entry.

    Representa un cliente y el monto pendiente por cobrar.
    """

    customer_id: str
    customer_name: str
    outstanding_amount: Decimal
    due_date: date
    invoice_number: str
    description: str
    is_overdue: bool


class FinanceComparison(BaseModel):
    """Comparación financiera entre periodos o sucursales.

    Permite comparar indicadores financieros entre dos periodos
    o entre diferentes sucursales de la misma empresa.
    """

    comparison_type: str  # "period_to_period" o "branch_to_branch"
    period1_start: date
    period1_end: date
    period2_start: date
    period2_end: date
    branch1_id: Optional[str] = None
    branch2_id: Optional[str] = None

    # Indicadores comparados
    income_variation: Decimal  # Variación porcentual en ingresos
    expense_variation: Decimal  # Variación porcentual en gastos
    net_income_variation: Decimal  # Variación en utilidad neta
    margin_variation: Decimal  # Variación en margen bruto

    # Flags de alerta
    significant_income_change: bool = False
    significant_expense_change: bool = False
    significant_margin_change: bool = False


class FinanceVariation(BaseModel):
    """Detección de variaciones financieras inusuales.

    Identifica desviaciones significativas respecto a tendencias
    esperadas o promedios históricos.
    """

    variation_id: str
    metric: str  # "income", "expenses", "net_income", "margin"
    description: str
    current_value: Decimal
    expected_range: Decimal  # Límite superior/inferior esperado
    actual_deviation: Decimal  # Desviación real en porcentaje o monto
    severity: str  # "low", "medium", "high", "critical"
    recommendation: str