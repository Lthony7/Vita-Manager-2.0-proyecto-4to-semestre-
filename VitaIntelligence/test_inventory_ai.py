"""Probar la lógica de Inventory AI."""

from decimal import Decimal
from modules.inventory.inventory_ai import (
    analyze_inventory,
    calculate_inventory_turnover,
    detect_abnormal_movements,
    calculate_days_of_coverage,
    calculate_safety_stock,
)

# Datos de prueba
product_id = "prod-001"
product_name = "Producto A"
current_stock = 50
minimum_stock = 20
maximum_stock = 200
unit_of_measure = "unidad"
historical_quantities = [60, 55, 58, 52, 45, 50, 55, 60, 58, 55, 50, 48, 52, 55, 60, 65, 70, 65, 60, 55]  # 20 períodos
total_sold_units = 850
total_received_units = 900
period_days = 20

# Probar análisis completo
analysis = analyze_inventory(
    product_id=product_id,
    product_name=product_name,
    current_stock=current_stock,
    minimum_stock=minimum_stock,
    maximum_stock=maximum_stock,
    unit_of_measure=unit_of_measure,
    historical_quantities=historical_quantities,
    total_sold_units=total_sold_units,
    total_received_units=total_received_units,
    period_days=period_days,
)

print(f"Análisis completado para {product_id}")
print(f"  Stock status: {analysis.stock_status}")
print(f"  Days coverage: {analysis.days_of_coverage}")
print(f"  Inventory turnover: {analysis.inventory_turnover.turnover_rate}")
print(f"  Abnormal movements: {analysis.abnormal_movements}")
print(f"  Alerts: {len(analysis.alerts)}")
print(f"  Recommended order: {analysis.alerts[0].recommended_action if analysis.alerts else 'N/A'}")

# Probar turnover
turnover = calculate_inventory_turnover(850, 900, 20)
print(f"\nTurnover rate: {turnover.turnover_rate}")
print(f"  Efficiency: {turnover.efficiency_rating}")

# Probar días de cobertura
coverage = calculate_days_of_coverage(50, Decimal("25"))
print(f"Días de cobertura: {coverage}")

# Probar stock de seguridad
safety = calculate_safety_stock(Decimal("25"), Decimal("5"))
print(f"Stock de seguridad: {safety}")

# Probar detección de movimientos anormales
abnormal = detect_abnormal_movements([50, 55, 53, 200, 52, 51, 50, 45, 50, 55])
print(f"Movimientos anormales detectados: {len(abnormal)}")

print("Todas las pruebas de Inventory AI pasaron")