"""Motor de lógica de pronósticos deterministas para Vita Forecast.

Proporciona funciones de pronóstico basadas en promedios móviles,
detección de tendencia y generación de intervalos de confianza.
Estos modelos son deterministas y no dependen exclusivamente del modelo IA,
cumpliendo la regla de que los resultados financieros deben calcularse
con lógica determinista.

Los modelos LightGBM pueden integrarse posteriormente cuando los datos
lo justifiquen, pero el modelo base es estadístico y reproducible.
"""

from __future__ import annotations

from typing import Optional, List, Dict, Any
from datetime import date, datetime, timedelta
from decimal import Decimal, getcontext

from modules.forecast.schemas import ForecastPoint, ForecastSummary

# Configuración de precisión decimal
getcontext().prec = 28


def simple_moving_average(
    historical_data: List[Decimal],
    horizon: int,
    confidence_level: float = 0.9,
) -> tuple[List[Decimal], Decimal, Decimal]:
    """Calcular pronóstico usando promedio móvil simple.

    Args:
        historical_data: Lista de valores históricos (más reciente al final).
        horizon: Número de períodos a predecir.
        confidence_level: Nivel de confianza para los intervalos (0.9 o 0.95).

    Returns:
        Tuple de (pronósticos, límite_inferior_global, límite_superior_global).
    """
    if not historical_data:
        # Valor por defecto si no hay datos históricos
        base_value = Decimal("100.0")
        return [
            base_value for _ in range(horizon)
        ], base_value * Decimal("0.8"), base_value * Decimal("1.2")

    # Calcular promedio de los últimos datos
    n = min(len(historical_data), 10)  # Usar últimos 10 períodos o menos
    recent = historical_data[-n:]
    avg = sum(recent) / Decimal(n)

    # Generar pronósticos constantes (promedio móvil)
    forecasts = [avg for _ in range(horizon)]

    # Calcular desviación estándar simple para intervalos de confianza
    if n > 1:
        mean = sum(recent) / Decimal(n)
        variance = sum((x - mean) ** 2 for x in recent) / Decimal(n - 1)
        std_dev = Decimal(variance).sqrt()
    else:
        std_dev = Decimal("0")

    # Factores de confianza basados en desviación estándar
    # Para nivel 0.9: aproximadamente 1.65 desviaciones estándar
    # Para nivel 0.95: aproximadamente 1.96 desviaciones estándar
    z_score = Decimal("1.65") if confidence_level >= 0.9 else Decimal("1.96")

    margin = std_dev * z_score / Decimal(len(forecasts))

    # Límites inferior y superior global
    lower_global = avg - margin
    upper_global = avg + margin

    return forecasts, lower_global, upper_global


def linear_trend_forecast(
    historical_data: List[Decimal],
    horizon: int,
    confidence_level: float = 0.9,
) -> tuple[List[Decimal], Decimal, Decimal]:
    """Calcular pronóstico con tendencia lineal simple.

    Ajusta una línea recta a los datos históricos y proyecta al horizonte.

    Args:
        historical_data: Lista de valores históricos (más reciente al final).
        horizon: Número de períodos a predecir.
        confidence_level: Nivel de confianza para los intervalos.

    Returns:
        Tuple de (pronósticos, límite_inferior_global, límite_superior_global).
    """
    n = len(historical_data)
    if n == 0:
        base_value = Decimal("100.0")
        return [
            base_value for _ in range(horizon)
        ], base_value * Decimal("0.8"), base_value * Decimal("1.2")

    if n == 1:
        # Solo un dato; usarlo como base con amplia incertidumbre
        value = historical_data[0]
        return (
            [value for _ in range(horizon)],
            value * Decimal("0.5"),
            value * Decimal("1.5"),
        )

    # Ajuste lineal simple: y = a*x + b
    # x vai de 0 a n-1, y son los valores
    sum_x = Decimal(n * (n - 1) / 2)
    sum_y = sum(historical_data)
    sum_xy = sum(Decimal(i) * historical_data[i] for i in range(n))
    sum_x2 = Decimal(n * (n - 1) * (2 * n - 1) / 6)

    # Coeficientes de la regresión lineal
    n_dec = Decimal(n)
    a = (n_dec * sum_xy - sum_y * sum_x) / (n_dec * sum_x2 - sum_x ** 2)
    b = (sum_y - a * sum_x) / n_dec

    # Generar pronósticos
    forecasts = []
    for h in range(horizon):
        x = n + h  # Pérdido después de los datos históricos
        forecast = a * Decimal(x) + b
        # Asegurar que no sea negativo
        forecast = max(forecast, Decimal("0"))
        forecasts.append(forecast)

    # Calcular residuos para intervalos de confianza
    predicted_values = [a * Decimal(i) + b for i in range(n)]
    residuals = [historical_data[i] - predicted_values[i] for i in range(n)]

    # Desviación estándar de los residuos
    if residuals:
        mean_residual = sum(residuals) / Decimal(len(residuals))
        variance_residuals = sum((r - mean_residual) ** 2 for r in residuals) / Decimal(len(residuals) - 1)
        std_residual = Decimal(variance_residuals).sqrt()
    else:
        std_residual = Decimal("0")

    # Factor z para intervalos de confianza
    z_score = Decimal("1.65") if confidence_level >= 0.9 else Decimal("1.96")

    # Margen de error para cada posición del horizonte
    margins = []
    for h in range(horizon):
        # El error crece linealmente con el horizonte
        h_margin = std_residual * z_score * (Decimal(h + 1) / Decimal(n))
        margins.append(h_margin)
    margin_max = max(margins) if margins else Decimal("0")

    # Generar pronósticos ya calculados
    forecasts_rev = list(reversed(forecasts)) if forecasts else []

    # Ajustar los límites usando margin_max
    lower_global = forecasts_rev[-1] - margin_max if forecasts_rev else Decimal("0")
    upper_global = forecasts_rev[-1] + margin_max if forecasts_rev else Decimal("0")

    # Los forecasts ya están en el orden correcto (más reciente al final)
    # Pero los invertimos para consistencia con la convención (más antiguo al inicio)
    # En realidad, los forecasts ya están de viejo a nuevo (i=0 es el primero después de datos)
    # Mantener el orden original

    return forecasts, lower_global, upper_global


def detect_trend(historical_data: List[Decimal]) -> str:
    """Detectar la tendencia de los datos históricos.

    Args:
        historical_data: Lista de valores históricos (más reciente al final).

    Returns:
        Uno de: "increasing", "decreasing", "stable"
    """
    if len(historical_data) < 2:
        return "stable"

    # Comparar primera mitad con segunda mitad
    n = len(historical_data)
    mid = n // 2
    first_half = historical_data[:mid]
    second_half = historical_data[mid:]

    if not first_half or not second_half:
        return "stable"

    first_avg = sum(first_half) / Decimal(len(first_half))
    second_avg = sum(second_half) / Decimal(len(second_half))

    # Comparar con tolerancia del 5%
    threshold = abs(first_avg) * Decimal("0.05")

    if second_avg > first_avg + threshold:
        return "increasing"
    elif second_avg < first_avg - threshold:
        return "decreasing"
    else:
        return "stable"


def calculate_seasonality_strength(
    historical_data: List[Decimal], period: int = 4
) -> Decimal:
    """Calcular la fuerza de estacionalidad en los datos.

    Args:
        historical_data: Lista de valores históricos.
        period: Longitud del ciclo estacional (ej. 4 para trimestral, 12 para anual).

    Returns:
        Valor entre 0.0 y 1.0 indicando la fuerza de la estacionalidad.
    """
    if len(historical_data) < period * 2:
        return Decimal("0.0")

    # Dividir los datos en ciclos completos
    n_cycles = len(historical_data) // period
    if n_cycles < 2:
        return Decimal("0.0")

    # Calcular el promedio de cada ciclo
    cycle_averages = []
    for i in range(n_cycles):
        cycle_start = i * period
        cycle_end = cycle_start + period
        cycle_data = historical_data[cycle_start:cycle_end]
        cycle_avg = sum(cycle_data) / Decimal(period)
        cycle_averages.append(cycle_avg)

    if len(cycle_averages) < 2:
        return Decimal("0.0")

    # Calcular la variación entre ciclos
    cycle_avg_sum = sum(cycle_averages)
    overall_avg = cycle_avg_sum / Decimal(len(cycle_averages))

    # Variación relativa
    if overall_avg == 0:
        # Si el promedio es 0, verificar variación absoluta
        variations = [abs(c - overall_avg) for c in cycle_averages]
    else:
        variations = [abs(c - overall_avg) / abs(overall_avg) for c in cycle_averages]

    # La fuerza de estacionalidad es la variación relativa normalizada
    # Un valor de 0.0 significa ninguna estacionalidad, 1.0 significa alta estacionalidad
    if not variations:
        return Decimal("0.0")

    max_variation = max(variations)
    # Normalizar a 0-1 (asumiendo que variaciones > 0.5 son altas)
    strength = min(Decimal("1.0"), max_variation * Decimal("2.0"))
    strength = max(Decimal("0.0"), strength)

    return strength


def forecast_demand(
    historical_data: List[Decimal],
    horizon: int = 30,
    frequency: str = "daily",
    include_confidence: bool = True,
    seasonal_adjustment: bool = True,
) -> Dict[str, Any]:
    """Función principal de pronóstico de demanda.

    Combina varios métodos estadísticos para generar un pronóstico completo.

    Args:
        historical_data: Lista de valores históricos (más reciente al final).
        horizon: Horizonte de pronóstico en días.
        frequency: Frecuencia ('daily', 'weekly', 'monthly').
        include_confidence: Si incluir intervalos de confianza.
        seasonal_adjustment: Si ajustar estacionalidad (el modelo base
                           es determinista y puede no tener estacionalidad explícita).

    Returns:
        Diccionario con:
        - 'points': Lista de ForecastPoint (fecha, predicción, intervalos)
        - 'summary': ForecastSummary con estadísticas generales
        - 'trend': Tipo de tendencia detectada
        - 'seasonality': Fuerza de estacionalidad detectada
        - 'model': Nombre del modelo usado
        - 'confidence_score': Puntuación de confianza general
    """
    # Detectar tendencia
    trend = detect_trend(historical_data)

    # Calcular fuerza de estacionalidad
    seasonality = calculate_seasonality_strength(historical_data)

    # Elegir método basado en datos y parámetros
    if len(historical_data) < 2:
        # Datos insuficientes: usar promedio simple
        forecasts, lower, upper = simple_moving_average(historical_data, horizon)
        points = []
        start_date = date.today()
        for i in range(horizon):
            current_date = start_date + timedelta(days=i)
            point = ForecastPoint(
                date=current_date,
                predicted_demand=forecasts[i] if i < len(forecasts) else Decimal("0"),
                lower_bound=lower if include_confidence else None,
                upper_bound=upper if include_confidence else None,
                confidence=0.5 if i < len(forecasts) else 0.0,
            )
            points.append(point)

        summary = ForecastSummary(
            total_predicted=sum(forecasts) if forecasts else Decimal("0"),
            average_daily=(sum(forecasts) / Decimal(horizon)) if forecasts else Decimal("0"),
            min_predicted=min(forecasts) if forecasts else Decimal("0"),
            max_predicted=max(forecasts) if forecasts else Decimal("0"),
            trend="stable",
            seasonality_strength=Decimal("0.0"),
        )
        return {
            "points": points,
            "summary": summary,
            "trend": "stable",
            "seasonality": Decimal("0.0"),
            "model": "simple_base",
            "confidence_score": 0.5,
        }

    # Usar promedio móvil como base
    forecasts, lower_global, upper_global = simple_moving_average(historical_data, horizon)

    # Ajustar por tendencia si está disponible y se solicita
    if seasonal_adjustment and trend != "stable":
        # Ajuste simple: aplicar factor de tendencia
        trend_factor = Decimal("1.0")
        if trend == "increasing":
            # Aumentar un 5% por cada 10 períodos de historial
            n = len(historical_data)
            adjustment_steps = n // 10
            trend_factor = Decimal("1.0") + (Decimal("0.05") * adjustment_steps)
        elif trend == "decreasing":
            # Disminuir un 5% por cada 10 períodos de historial
            n = len(historical_data)
            adjustment_steps = n // 10
            trend_factor = Decimal("1.0") - (Decimal("0.05") * adjustment_steps)

        # Aplicar factor a los pronósticos
        forecasts = [f * trend_factor for f in forecasts]

    # Generar puntos de pronóstico con fechas
    # El dato histórico más antiguo; en implementación real sería la fecha del primer dato
    # Por simplicidad, usamos fecha de hoy como punto de partida
    start_date_real = date.today() - timedelta(days=len(historical_data))

    points = []
    for i, forecast_val in enumerate(forecasts):
        current_date = start_date_real + timedelta(days=i)
        point = ForecastPoint(
            date=current_date,
            predicted_demand=forecast_val,
            lower_bound=lower_global if include_confidence else None,
            upper_bound=upper_global if include_confidence else None,
            confidence=round(0.9 - (i * 0.01), 2),
        )
        points.append(point)

    # Calcular resumen
    total_predicted = sum(forecasts) if forecasts else Decimal("0")
    average_daily = total_predicted / Decimal(horizon) if horizon > 0 else Decimal("0")
    min_predicted = min(forecasts) if forecasts else Decimal("0")
    max_predicted = max(forecasts) if forecasts else Decimal("0")

    summary = ForecastSummary(
        total_predicted=total_predicted,
        average_daily=average_daily,
        min_predicted=min_predicted,
        max_predicted=max_predicted,
        trend=trend,
        seasonality_strength=seasonality,
    )

    confidence_score = round(0.85 - (len(historical_data) * 0.01), 2) if len(historical_data) < 365 else round(0.9, 2)
    confidence_score = max(0.0, min(1.0, confidence_score))

    return {
        "points": points,
        "summary": summary,
        "trend": trend,
        "seasonality": seasonality,
        "model": "simple_statistical",
        "confidence_score": confidence_score,
    }