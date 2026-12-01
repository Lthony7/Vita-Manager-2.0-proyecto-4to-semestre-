"""Motor de análisis de inventario para Vita Inventory AI.

Proporciona análisis deterministas de rotación, cobertura, bajo stock,
productos inmovilizados, movimientos anormales y recomendaciones de
reposición basadas en EOQ (Cantidad Económica de Pedido).
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from decimal import Decimal, getcontext

from modules.inventory.schemas import (
    InventoryAlert,
    StockAnalysis,
    ReplenishmentRecommendation,
    InventoryTurnover,
    AbnormalMovement,
    InventoryCapabilities,
)

# Configuración de precisión decimal
getcontext().prec = 28


def calculate_inventory_turnover(
    total_sold_units: int,
    total_received_units: int,
    period_days: int,
) -> InventoryTurnover:
    """Calcular métricas de rotación de inventario.

    Args:
        total_sold_units: Unidades vendidas en el período.
        total_received_units: Unidades recibidas (entradas) en el período.
        period_days: Longitud del período en días.

    Returns:
        InventoryTurnover con las métricas calculadas.
    """
    if period_days <= 0 or total_sold_units < 0:
        turnover_rate = Decimal("0")
    else:
        turnover_rate = Decimal(total_sold_units) / Decimal(period_days)

    average_daily_sales = Decimal(total_sold_units) / Decimal(period_days) if period_days > 0 else Decimal("0")

    # Capacidad de cobertura basada en stock actual (usaremos un valor simulado)
    stock_coverage_days = 30  # Valor por defecto; en implementación real vendría del stock actual

    # Clasificación de eficiencia
    if turnover_rate > Decimal("0.5"):
        efficiency_rating = "high"
    elif turnover_rate > Decimal("0.2"):
        efficiency_rating = "medium"
    else:
        efficiency_rating = "low"

    return InventoryTurnover(
        product_id="",
        product_name="",
        turnover_rate=turnover_rate,
        period_days=period_days,
        average_daily_sales=average_daily_sales,
        total_sold_units=total_sold_units,
        total_received_units=total_received_units,
        stock_coverage_days=stock_coverage_days,
        efficiency_rating=efficiency_rating,
    )


def detect_abnormal_movements(
    historical_quantities: List[int],
    threshold_std_multiplier: float = 2.0,
) -> List[AbnormalMovement]:
    """Detectar movimientos anormales en una serie histórica de cantidades.

    Usa el método de la desviación estándar para identificar picos y caídas
    inusuales.

    Args:
        historical_quantities: Lista de cantidades históricas (ordered por fecha).
        threshold_std_multiplier: Multiplicador de desviación estándar para
            considerar un movimiento como anormal.

    Returns:
        Lista de AbnormalMovement detectados.
    """
    if len(historical_quantities) < 3:
        return []

    # Calcular media y desviación estándar
    n = len(historical_quantities)
    mean = sum(historical_quantities) / n
    variance = sum((x - mean) ** 2 for x in historical_quantities) / n
    std_dev = Decimal(variance).sqrt()

    abnormal_movements = []

    for i, quantity in enumerate(historical_quantities):
        deviation = abs(Decimal(quantity) - mean)
        if std_dev > 0:
            deviation_pct = (deviation / std_dev) * Decimal("100")
        else:
            deviation_pct = Decimal("0")

        # Considerar anormal si la desviación supera el umbral
        if deviation_pct > Decimal(str(threshold_std_multiplier)) * Decimal("20"):
            # Determinar tipo de movimiento
            if i > 0:
                prev_quantity = historical_quantities[i - 1]
                change = Decimal(quantity) - Decimal(prev_quantity)
                pct_change = abs(change) / abs(prev_quantity) * Decimal("100") if prev_quantity != 0 else Decimal("0")

                if pct_change > Decimal("50"):
                    movement_type = "spike" if change > 0 else "drop"
                else:
                    movement_type = "anomalous_variation"
            else:
                movement_type = "anomalous_variation"

            # Fecha estimada (asumimos distribución uniforme)
            # En implementación real usaría la fecha real correspondiente
            movement_date = date.today()  # Placeholder

            abnormal_movement = AbnormalMovement(
                movement_id=f"abnormal_{i}",
                product_id="",
                product_name="",
                branch_id=None,
                movement_date=movement_date,
                movement_type=movement_type,
                original_quantity=historical_quantities[i],
                observed_quantity=historical_quantities[i],
                expected_range=(
                    max(0, historical_quantities[i] - 20),
                    historical_quantities[i] + 20,
                ),
                deviation_percentage=deviation_pct,
                severity="critical" if deviation_pct > Decimal("50") else "warning",
                recommended_action="Revisar causa del movimiento anormal y validar datos",
            )
            abnormal_movements.append(abnormal_movement)

    return abnormal_movements


def calculate_days_of_coverage(
    current_stock: int,
    average_daily_sales: Decimal,
) -> int:
    """Calcular los días de cobertura del stock actual.

    Args:
        current_stock: Cantidad actual en inventario.
        average_daily_sales: Promedio de ventas diarias.

    Returns:
        Número de días que el stock actual durará sin nuevas entradas.
    """
    if average_daily_sales <= 0:
        return 999  # Stock ilimitado efectivamente
    days = current_stock / Decimal(average_daily_sales)
    return max(int(days), 0)


def calculate_safety_stock(
    average_daily_sales: Decimal,
    std_dev_daily_sales: Decimal,
    service_level: float = 0.95,
    lead_time_days: int = 7,
) -> int:
    """Calcular la cantidad de stock de seguridad necesario.

    Usa la fórmula: SS = Z * σ_L * σ_D
    donde Z es el nivel de servicio, σ_L es la desviación estándar del lead time,
    y σ_D es la desviación estándar de la demanda diaria.

    Args:
        average_daily_sales: Ventas diarias promedio.
        std_dev_daily_sales: Desviación estándar de las ventas diarias.
        service_level: Nivel de servicio deseado (0.90, 0.95, 0.99).
        lead_time_days: Tiempo de lead time en días.

    Returns:
        Cantidad de stock de seguridad.
    """
    # Z-score para el nivel de servicio
    z_scores = {0.90: Decimal("1.28"), 0.95: Decimal("1.65"), 0.99: Decimal("2.33")}
    z = z_scores.get(service_level, Decimal("1.65"))

    # Stock de seguridad = Z * σ_D * sqrt(L)
    # Donde σ_D es la desviación estándar de la demanda diaria y L es el lead time
    safety_stock = (z * std_dev_daily_sales * Decimal(lead_time_days).sqrt()).to_integral_value()

    return max(safety_stock, 0)


def analyze_inventory(
    product_id: str,
    product_name: str,
    current_stock: int,
    minimum_stock: int,
    maximum_stock: int,
    unit_of_measure: str,
    historical_quantities: List[int],
    total_sold_units: int,
    total_received_units: int,
    period_days: int,
    lead_time_days: int = 7,
) -> StockAnalysis:
    """Análisis completo de inventario para un producto.

    Combina múltiples métricas para proporcionar una visión completa
    del estado del inventario y recomendaciones accionables.

    Args:
        product_id: ID del producto.
        product_name: Nombre del producto.
        current_stock: Cantidad actual en inventario.
        minimum_stock: Nivel de stock mínimo configurado.
        maximum_stock: Nivel de stock máximo configurado.
        unit_of_measure: Unidad de medida (unidad, docena, kg, litro).
        historical_quantities: Lista de cantidades históricas por período.
        total_sold_units: Unidades totales vendidas en el período.
        total_received_units: Unidades totales recibidas en el período.
        period_days: Longitud del período en días.
        lead_time_days: Tiempo de lead time en días (por defecto 7).

    Returns:
        StockAnalysis completo con todas las métricas y recomendaciones.
    """
    # 1. Calcular rotación
    turnover = calculate_inventory_turnover(total_sold_units, total_received_units, period_days)

    # 2. Calcular días de cobertura
    average_daily_sales = turnover.average_daily_sales
    days_coverage = calculate_days_of_coverage(current_stock, average_daily_sales)

    # 3. Detectar movimientos anormales
    abnormal_movements = detect_abnormal_movements(historical_quantities)

    # 4. Determinar estado de stock
    if current_stock <= 0:
        stock_status = "out_of_stock"
    elif current_stock <= minimum_stock:
        stock_status = "low_stock"
    elif current_stock >= maximum_stock:
        stock_status = "overstocked"
    else:
        stock_status = "ok"

    # 5. Calcular stock de seguridad
    safety_stock = calculate_safety_stock(
        average_daily_sales,
        std_dev_daily_sales=Decimal("10"),  # Valor por defecto; en implementación real
        service_level=0.95,
        lead_time_days=lead_time_days,
    )

    # 5. Generar alertas
    alerts = []

    # Alerta de bajo stock
    if current_stock <= minimum_stock:
        alerts.append(
            InventoryAlert(
                alert_id=f"low_stock_{product_id}",
                product_id=product_id,
                product_name=product_name,
                alert_type="low_stock",
                severity="critical" if current_stock == 0 else "warning",
                current_stock=current_stock,
                minimum_stock=minimum_stock,
                days_without_movement=0,
                message=f"Stock crítico: solo {current_stock} unidades disponibles",
                recommended_action="Realizar reposición de urgencia",
            )
        )

    # Alerta de producto inmovilizado (sin movimiento > 30 días)
    if historical_quantities and len(historical_quantities) > 0:
        # Última cantidad en la lista es la más reciente
        last_qty = historical_quantities[-1]
        # Si las cantidades han sido 0 o muy bajas por muchos períodos
        periods_no_movement = sum(1 for q in historical_quantities if q == 0)
        if periods_no_movement > 3:
            alerts.append(
                InventoryAlert(
                    alert_id=f"obsolete_{product_id}",
                    product_id=product_id,
                    product_name=product_name,
                    alert_type="obsolete",
                    severity="warning",
                    current_stock=current_stock,
                    minimum_stock=minimum_stock,
                    days_without_movement=periods_no_movement,
                    message=f"Producto sin movimientos recientes ({periods_no_movement} períodos)",
                    recommended_action="Revisar si el producto sigue siendo necesario",
                )
            )

    # 6. Generar recomendación de reposición
    # Usar EOQ simplificado: sqrt(2 * D * C / H)
    # Donde D = demanda anual, C = costo de pedido, H = costo de mantenimiento
    # Simplificamos usando los datos disponibles

    # Demanda diaria promedio
    if period_days > 0 and total_sold_units > 0:
        daily_demand = Decimal(total_sold_units) / Decimal(period_days)
    else:
        daily_demand = Decimal(current_stock) / Decimal("30")  # Suposición por defecto

    # Costo de pedido simplificado y costo de mantenimiento
    ordering_cost = Decimal("50.0")  # Costo fijo por pedido
    holding_cost_per_unit = Decimal("1.0")  # Costo por unidad y tiempo

    # EOQ = sqrt(2 * D * C / H)
    # D = demanda anual = daily_demand * 365
    annual_demand = daily_demand * Decimal("365")
    eoq = (Decimal("2") * annual_demand * ordering_cost / holding_cost_per_unit).sqrt()

    # Ajustar EOQ para que sea múltiplo de order quantity práctica y esté dentro de rango
    recommended_order_quantity = int(eoq)
    # Asegurar que el pedido rellene el stock hasta el mínimo como mínimo
    if current_stock < minimum_stock:
        recommended_order_quantity = max(recommended_order_quantity, minimum_stock - current_stock)
    # No exceder el máximo
    recommended_order_quantity = min(recommended_order_quantity, maximum_stock - current_stock)

    # Frecuencia basada en la demanda
    if daily_demand > Decimal("100"):
        order_frequency = "weekly"
    elif daily_demand > Decimal("20"):
        order_frequency = "biweekly"
    else:
        order_frequency = "monthly"

    # Costo estimado
    total_estimated_cost = recommended_order_quantity * Decimal("2.0")  # Precio unitario simplificado

    # Justificación
    justification_parts = []
    if current_stock <= minimum_stock:
        justification_parts.append("Stock por debajo del mínimo")
    if abnormal_movements:
        justification_parts.append(f"{len(abnormal_movements)} movimiento(s) anormal(es) detectado(s)")
    if days_coverage < 7:
        justification_parts.append("Cobertura de stock inferior a 1 semana")
    if eoq > current_stock:
        justification_parts.append(f"Reponer EOQ de {recommended_order_quantity} unidades")

    justification = ". ".join(justification_parts) or "Mantener nivel de stock actual"

    # Fecha de análisis
    last_analysis = datetime.now()

    return StockAnalysis(
        product_id=product_id,
        product_name=product_name,
        current_stock=current_stock,
        minimum_stock=minimum_stock,
        maximum_stock=maximum_stock,
        unit_of_measure=unit_of_measure,
        days_since_last_movement=0,  # Se calcularía con fecha real
        inventory_turnover=turnover.turnover_rate,
        days_of_coverage=days_coverage,
        stock_status=stock_status,
        abnormal_movements=len(abnormal_movements),
        alerts=alerts,
        last_analysis=last_analysis,
    )