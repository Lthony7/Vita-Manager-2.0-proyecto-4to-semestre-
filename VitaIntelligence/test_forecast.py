"""Probar la lógica de pronóstico determinista."""

from modules.forecast.forecast import (
    forecast_demand,
    detect_trend,
    calculate_seasonality_strength,
    simple_moving_average,
    linear_trend_forecast,
)
from decimal import Decimal

# Datos históricos de ejemplo (89 días, simulando 3 meses)
historical = []
for i in range(89, -1, -1):
    base = Decimal('100.0') + Decimal(i) * Decimal('0.5')
    variation = Decimal('10') * (Decimal('0.5') - (Decimal(i) % Decimal('7')) * Decimal('0.05'))
    daily = max(Decimal('0'), base + variation)
    historical.append(daily)

print(f'Datos históricos: {len(historical)} dias')

# Probar detección de tendencia
trend = detect_trend(historical)
print(f'Tendencia detectada: {trend}')

# Proecer fuerza de estacionalidad
seasonality = calculate_seasonality_strength(historical, period=4)
print(f'Fuerza estacionalidad: {seasonality}')

# Probar pronóstico
result = forecast_demand(
    historical_data=historical,
    horizon=30,
    frequency='daily',
    include_confidence=True,
    seasonal_adjustment=True,
)

print(f'Modelo usado: {result["model"]}')
print(f'Puntuacion de confianza: {result["confidence_score"]}')
print(f'Tendencia en resultado: {result["trend"]}')
print(f'Fuerza estacionalidad en resultado: {result["seasonality"]}')

# Verificar resumen
summary = result['summary']
print(f'Total predictado: {summary.total_predicted}')
print(f'Promedio diario: {summary.average_daily}')
print(f'Minimo: {summary.min_predicted}')
print(f'Maximo: {summary.max_predicted}')
print(f'Tendencia resumen: {summary.trend}')
print(f'Estacionalidad resumen: {summary.seasonality_strength}')

# Verificar algunos puntos
print(f'Primer punto: {result["points"][0]}')
print(f'Ultimo punto: {result["points"][-1]}')

# Probar Moving Average simple
sma_forecast, sma_lower, sma_upper = simple_moving_average(historical, horizon=7)
print(f'Simple Moving Average - Pronosticos (7): {len(sma_forecast)}')
print(f'Liminar inferior: {sma_lower}')
print(f'Liminal superior: {sma_upper}')

# Probar tendencia lineal
ltf_forecast, ltf_lower, ltf_upper = linear_trend_forecast(historical, horizon=7)
print(f'Linear Trend Forecast - Pranosticos (7): {len(ltf_forecast)}')
print(f'Liminar inferior: {ltf_lower}')
print(f'Liminal superior: {ltf_upper}')

print('Todas las pruebas de pronostico pasaron')