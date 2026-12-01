"""Router de endpoints para el módulo de Finanzas.

Proporciona endpoints para análisis financiero, reporte de ingresos/gastos,
cálculo de márgenes y flujo de efectivo.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from decimal import Decimal

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.finance.schemas import (
    FinanceSummaryRequest,
    FinanceAnalysisParams,
    FinanceSummary,
    FinanceLine,
    FinanceResponse,
    CashFlowEntry,
    FinanceCapabilities,
)
from ai.tool_registry import ToolRegistry


router = APIRouter(prefix="/finance", tags=["finance"])


# Dependency: Validar token
def get_token_data(
    authorization: Optional[str] = None,
    db: Session = Depends(get_db),
) -> Optional[TokenData]:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_token", "message": "Token de autorización inválido."},
        )
    token = authorization[len("Bearer "):].strip()
    token_data = TraceFlowTokenValidator.decode_token(token)
    if token_data is None:
        raise HTTPException(
            status_code=401,
            detail={"code": "invalid_token", "message": "No se pudo decodificar el token."},
        )
    return token_data


# Dependency: Obtener registro de herramientas
def get_tool_registry() -> ToolRegistry:
    return ToolRegistry()


@router.post(
    "/summary",
    response_model=FinanceResponse,
    summary="Resumen financiero periodo",
)
async def finance_summary(
    request: FinanceSummaryRequest,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> FinanceResponse:
    """Obtener resumen financiero para un periodo específico.

    Proporciona ingresos, gastos, utilidad neta y flujo de efectivo
    para el periodo especificado.

    Args:
        request: Parámetros del reporte financiero.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Resumen financiero completo.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "finance:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Su plan no incluye el módulo de finanzas."},
        )

    # 2. Construir fechas
    start_date = request.start_date
    end_date = request.end_date

    # 3. Datos simulados por ahora (en implementación real, consultar BD)
    from datetime import date as dt_date
    from decimal import Decimal

    # Generar líneas de ingreso y gasto simuladas
    income_lines = []
    expense_lines = []

    # Simular 10 días de datos
    for i in range(10):
        d = start_date + __import__("datetime").timedelta(days=i)
        income = Decimal("1000 + 50 * i")  # Ingreso que crece
        expense = Decimal("400 + 25 * i")  # Gasto que crece
        income_lines.append(
            FinanceLine(
                date=d,
                description=f"Ingreso día {i + 1}",
                amount=income,
                category="ventas",
                type="income",
            )
        )
        expense_lines.append(
            FinanceLine(
                date=d,
                description=f"Gasto día {i + 1}",
                amount=expense,
                category="operaciones",
                type="expense",
            )
        )

    # 4. Calcular resumen
    total_income = sum(l.amount for l in income_lines)
    total_expenses = sum(l.amount for l in expense_lines)
    net_income = total_income - total_expenses
    # Margen bruto simplificado (ingresos - costos directos, aquí usamos gastos operativos)
    gross_margin = total_income - total_expenses if total_income > total_expenses else Decimal("0")

    summary = FinanceSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_income=net_income,
        gross_margin=gross_margin,
        period_start=request.start_date,
        period_end=request.end_date,
        currency=request.currency,
    )

    # 5. Flujo de efectivo simulado
    cash_flow = None
    if request.include_cash_flow:
        cash_flow_entries = []
        opening = Decimal("5000")
        closing = opening + total_income - total_expenses
        for i in range(7):
            d = start_date + __import__("datetime").timedelta(days=i)
            cash_in = Decimal("0")
            cash_out = Decimal("0")
            # Simular algún cash in/out
            if i == 0:
                cash_in = Decimal("2000")
            if i == 3:
                cash_out = Decimal("1500")
            net_change = cash_in - cash_out
            closing = closing - cash_out + cash_in  # simplificado
            cash_flow_entries.append(
                CashFlowEntry(
                    date=d,
                    opening_balance=opening if i == 0 else previous_closing,
                    closing_balance=closing,
                    cash_in=cash_in,
                    cash_out=cash_out,
                    net_change=net_change,
                )
            )
            previous_closing = closing

    # 6. Devolver respuesta
    return FinanceResponse(
        summary=summary,
        income_breakdown=income_lines,
        expense_breakdown=expense_lines,
        cash_flow=cash_flow,
        generated_at=datetime.now(),
        model_used="statistical_aggregation",
        confidence_score=0.9,
    )


@router.post(
    "/analysis",
    summary="Análisis financiero detallado",
)
async def finance_analysis(
    request: FinanceSummaryRequest,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Análisis financiero detallado con indicadores adicionales.

    Proporciona métricas adicionales como márgenes por categoría,
    razón de liquidez, rentabilidad, etc.

    Args:
        request: Parámetros del reporte.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Diccionario con análisis financiero detallado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "finance:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Su plan no incluye el módulo de finanzas."},
        )

    # 2. En implementación real, consultaríamos datos detallados
    # y calcularíamos indicadores adicionales
    return {
        "message": "Análisis financiero solicitado",
        "requested_period": f"{request.start_date} a {request.end_date}",
        "indicators": {
            "profit_margin": "pending_calculation",
            "current_ratio": "pending_calculation",
            "debt_to_equity": "pending_calculation",
        },
        "recommendations": [
            "Revisar cuentas por cobrar",
            "Optimizar niveles de inventario",
            "Controlar gastos operativos",
        ],
    )


@router.get(
    "/capabilities",
    response_model=FinanceCapabilities,
    summary="Capacidades del módulo de finanzas",
)
async def finance_capabilities(
    token_data: TokenData = Depends(get_token_data),
) -> FinanceCapabilities:
    """Devolver las capacidades del módulo de finanzas."""
    _ = token_data  # Validación ya realizada en otros endpoints
    return FinanceCapabilities()