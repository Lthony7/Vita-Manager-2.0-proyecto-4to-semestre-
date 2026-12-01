"""Motor de análisis financiero determinista para Vita Finance AI.

Proporciona análisis de ingresos, gastos, márgenes, rentabilidad,
cuentas por cobrar/pagar, comparaciones y detección de variaciones.
Todos los cálculos son deterministas y no dependen exclusivamente
del modelo IA, cumpliendo la regla de que los resultados financieros
deben calcularse con lógica determinista.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime
from decimal import Decimal, getcontext

from modules.finance.schemas import (
    FinanceSummaryRequest,
    FinanceAnalysisParams,
    FinanceLine,
    FinanceSummary,
    CashFlowEntry,
    FinanceResponse,
    FinanceCapabilities,
    APEntry,
    AREntry,
    FinanceComparison,
    FinanceVariation,
)

# Configuración de precisión decimal
getcontext().prec = 28


def calculate_gross_margin(
    total_income: Decimal,
    total_costs: Decimal,
) -> Decimal:
    """Calcular margen bruto.

    Margen Bruto = (Ingresos - Costos Directos) / Ingresos

    Args:
        total_income: Ingresos totales.
        total_costs: Costos directos (COGS).

    Returns:
        Margen bruto como Decimal entre 0 y 1.
    """
    if total_income <= 0:
        return Decimal("0")
    margin = (total_income - total_costs) / total_income
    return max(Decimal("0"), min(margin, Decimal("1")))


def calculate_net_profit(
    total_income: Decimal,
    total_expenses: Decimal,
) -> Decimal:
    """Calcular utilidad neta.

    Utilidad Neta = Ingresos - Gastos Totales

    Args:
        total_income: Ingresos totales.
        total_expenses: Gastos totales (operativos + no operativos).

    Returns:
        Utilidad neta como valor Decimal.
    """
    return total_income - total_expenses


def calculate_profit_margin(
    net_profit: Decimal,
    total_income: Decimal,
) -> Decimal:
    """Calcular margen de utilidad.

    Margen de Utilidad = Utilidad Neta / Ingresos

    Args:
        net_profit: Utilidad neta.
        total_income: Ingresos totales.

    Returns:
        Margen de utilidad como Decimal entre 0 y 1.
    """
    if total_income <= 0:
        return Decimal("0")
    return (net_profit / total_income).quantize(Decimal("0.0001"))


def summarize_financial_period(
    income_entries: List[FinanceLine],
    expense_entries: List[FinanceLine],
) -> FinanceSummary:
    """Resumen financiero para un período dado listas de líneas.

    Args:
        income_entries: Lista de líneas de ingreso.
        expense_entries: Lista de líneas de gasto.

    Returns:
        FinanceSummary con totales calculados deterministically.
    """
    # Calcular totales
    total_income = sum((entry.amount for entry in income_entries if entry.type == "income"), Decimal("0"))
    total_expenses = sum((entry.amount for entry in expense_entries if entry.type == "expense"), Decimal("0"))

    # Calcular margen bruto (usando costos como la diferencia entre ingresos y utilidad neta simplificada)
    # En una implementación real, los costos directos vendrían de un campo separado
    # Aquí usamos una estimación: gastos operativos como proxy de costos
    gross_margin = calculate_gross_margin(total_income, total_expenses)

    # Utilidad neta
    net_income = calculate_net_profit(total_income, total_expenses)

    # Margen de utilidad
    profit_margin = calculate_profit_margin(net_income, total_income)

    return FinanceSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_income=net_income,
        gross_margin=gross_margin,
        period_start=income_entries[0].date if income_entries else date.today(),
        period_end=income_entries[-1].date if income_entries else date.today(),
        currency=income_entries[0].currency if income_entries else "USD",
    )


def detect_financial_variations(
    current_period: FinanceSummary,
    previous_period: FinanceSummary,
) -> List[FinanceVariation]:
    """Detectar variaciones inusuales entre dos periodos financieros.

    Compara ingresos, gastos y márgenes entre dos periodos e identifica
    desviaciones significativas.

    Args:
        current_period: Resumen financiero del período actual.
        previous_period: Resumen financiero del período anterior.

    Returns:
        Lista de FinanceVariation con variaciones detectadas.
    """
    variations = []

    # Variación de ingresos
    if previous_period.total_income > 0:
        income_variation = ((current_period.total_income - previous_period.total_income) / previous_period.total_income) * Decimal("100")
    else:
        income_variation = Decimal("0") if current_period.total_income == 0 else Decimal("100")

    if abs(income_variation) > Decimal("10"):  # Más del 10% de variación
        severity = "high" if abs(income_variation) > Decimal("25") else "medium"
        variations.append(FinanceVariation(
            variation_id=f"income_{current_period.period_start}",
            metric="income",
            description=f"Ingresos {'aumentaron' if income_variation > 0 else 'disminuyeron'} {abs(income_variation):.1f}% respecto al período anterior",
            current_value=current_period.total_income,
            expected_range=None,  # En implementación real habría un rango histórico
            actual_deviation=income_variation,
            severity=severity,
            recommendation="Revisar fuentes de ingresos y mercado" if severity == "high" else "Monitorear tendencia de ingresos",
        ))

    # Variación de gastos
    if previous_period.total_expenses > 0:
        expense_variation = ((current_period.total_expenses - previous_period.total_expenses) / previous_period.total_expenses) * Decimal("100")
    else:
        expense_variation = Decimal("0") if current_period.total_expenses == 0 else Decimal("100")

    if abs(expense_variation) > Decimal("10"):
        severity = "high" if abs(expense_variation) > Decimal("25") else "medium"
        variations.append(FinanceVariation(
            variation_id=f"expenses_{current_period.period_start}",
            metric="expenses",
            description=f"Gastos {'aumentaron' if expense_variation > 0 else 'disminuyeron'} {abs(expense_variation):.1f}% respecto al período anterior",
            current_value=current_period.total_expenses,
            actual_deviation=expense_variation,
            severity=severity,
            recommendation="Revisar estructura de costos" if severity == "high" else "Monitorear tendencia de gastos",
        ))

    # Variación de margen bruto
    if previous_period.gross_margin is not None and previous_period.gross_margin > 0:
        margin_variation = ((current_period.gross_margin - previous_period.gross_margin) / previous_period.gross_margin) * Decimal("100")
    else:
        margin_variation = Decimal("0")

    if abs(margin_variation) > Decimal("10"):
        severity = "high" if abs(margin_variation) > Decimal("25") else "medium"
        variations.append(FinanceVariation(
            variation_id=f"margin_{current_period.period_start}",
            metric="margin",
           description=f"Margen bruto {'mejoró' if margin_variation > 0 else 'empeoró'} {abs(margin_variation):.1f}% respecto al período anterior",
            current_value=current_period.gross_margin,
            actual_deviation=margin_variation,
            severity=severity,
            recommendation="Analizar estructura de costos y precios" if severity == "high" else "Monitorear evolución del margen",
        ))

    # Variación de utilidad neta
    if previous_period.net_income is not None and previous_period.net_income != 0:
        net_variation = ((current_period.net_income - previous_period.net_income) / abs(previous_period.net_income)) * Decimal("100")
    else:
        net_variation = Decimal("0")

    if abs(net_variation) > Decimal("10"):
        severity = "high" if abs(net_variation) > Decimal("25") else "medium"
        variations.append(FinanceVariation(
            variation_id=f"net_income_{current_period.period_start}",
            metric="net_income",
           description=f"Utilidad neta {'aumentó' if net_variation > 0 else 'disminuyó'} {abs(net_variation):.1f}% respecto al período anterior",
            current_value=current_period.net_income,
            actual_deviation=net_variation,
            severity=severity,
            recommendation="Revisar todos los factores afectando utilidad" if severity == "high" else "Monitorear tendencia de utilidad",
        ))

    return variations


def aging_analysis(ar_entries: List[AREntry]) -> Dict[str, int]:
    """Análisis de envejecimiento de cuentas por cobrar.

    Clasifica las cuentas por cobrar por vencimiento.

    Args:
        ar_entries: Lista de entradas de cuentas por cobrar.

    Returns:
        Diccionario con conteos por categoría de vencimiento.
    """
    categories = {
        "current": 0,       # Vencimiento en 30 días o menos
        "31-60 days": 0,    # Vencido entre 31 y 60 días
        "61-90 days": 0,    # Vencido entre 61 y 90 días
        "over_90 days": 0,  # Vencido hace más de 90 días
    }

    today = date.today()

    for entry in ar_entries:
        days_overdue = (today - entry.due_date).days
        if days_overdue <= 30:
            categories["current"] += 1
        elif days_overdue <= 60:
            categories["31-60 days"] += 1
        elif days_overdue <= 90:
            categories["61-90 days"] += 1
        else:
            categories["over_90 days"] += 1

    return categories


def aging_analysis_ap(ap_entries: List[APEntry]) -> Dict[str, int]:
    """Análisis de envejecimiento de cuentas por pagar.

    Clasifica las cuentas por pagar por vencimiento.

    Args:
        ap_entries: Lista de entradas de cuentas por pagar.

    Returns:
        Diccionario con conteos por categoría de vencimiento.
    """
    categories = {
        "current": 0,       # Vencimiento en 30 días o menos
        "31-60 days": 0,    # Vencido entre 31 y 60 días
        "61-90 days": 0,    # Vencido entre 61 y 90 días
        "over_90 days": 0,  # Vencido hace más de 90 días
    }

    today = date.today()

    for entry in ap_entries:
        days_overdue = (today - entry.due_date).days
        if days_overdue <= 30:
            categories["current"] += 1
        elif days_overdue <= 60:
            categories["31-60 days"] += 1
        elif days_overdue <= 90:
            categories["61-90 days"] += 1
        else:
            categories["over_90 days"] += 1

    return categories


def detect_cash_flow_variations(
    current_cf: List[CashFlowEntry],
    previous_cf: List[CashFlowEntry],
) -> List[FinanceVariation]:
    """Detectar variaciones en el flujo de efectivo entre dos períodos.

    Args:
        current_cf: Lista de entradas de flujo de efectivo del período actual.
        previous_cf: Lista de entradas de flujo de efectivo del período anterior.

    Returns:
        Lista de FinanceVariation con variaciones detectadas.
    """
    variations = []

    # Comparar flos de efectivo totales
    current_total = sum((entry.net_change for entry in current_cf), Decimal("0"))
    previous_total = sum((entry.net_change for entry in previous_cf), Decimal("0"))

    if previous_total != 0:
        variation = ((current_total - previous_total) / abs(previous_total)) * Decimal("100")
    else:
        variation = Decimal("100") if current_total != 0 else Decimal("0")

    if abs(variation) > Decimal("10"):
        severity = "high" if abs(variation) > Decimal("25") else "medium"
        variations.append(FinanceVariation(
            variation_id="cash_flow",
            metric="cash_flow",
           description=f"Flujo de efectivo {'mejoró' if variation > 0 else 'empeoró'} {abs(variation):.1f}% respecto al período anterior",
            current_value=current_total,
            actual_deviation=variation,
            severity=severity,
            recommendation="Analizar fuentes y usos de efectivo" if severity == "high" else "Monitorear flujo de efectivo",
        ))

    return variations


def FinanceSummary.from_lines(
    income_lines: List[FinanceLine],
    expense_lines: List[FinanceLine],
) -> FinanceSummary:
    """Método de conveniencia para crear un FinanceSummary desde listas de líneas.

    Args:
        income_lines: Líneas de ingreso.
        expense_lines: Líneas de gasto.

    Returns:
        FinanceSummary con cálculos deterministas.
    """
    total_income = sum(
        (entry.amount for entry in income_lines if entry.type == "income"), Decimal("0")
    )
    total_expenses = sum(
        (entry.amount for entry in expense_lines if entry.type == "expense"), Decimal("0")
    )

    return FinanceSummary(
        total_income=total_income,
        total_expenses=total_expenses,
        net_income=calculate_net_profit(total_income, total_expenses),
        gross_margin=calculate_gross_margin(total_income, total_expenses),
        period_start=min(entry.date for entry in income_lines + expense_lines),
        period_end=max(entry.date for entry in income_lines + expense_lines),
        currency=income_lines[0].currency if income_lines else "USD",
    )