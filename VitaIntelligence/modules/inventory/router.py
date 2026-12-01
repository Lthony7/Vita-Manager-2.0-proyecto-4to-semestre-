"""Router de endpoints para el Motor de Análisis de Inventario (Vita Inventory AI).

Proporciona análisis completos de inventario, alertas, métricas de rotación
y recomendaciones de reposición."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.inventory.schemas import (
    InventoryAlert,
    StockAnalysis,
    ReplenishmentRecommendation,
    InventoryTurnover,
    AbnormalMovement,
    InventoryCapabilities,
)
from modules.inventory.inventory_ai import (
    analyze_inventory,
    calculate_inventory_turnover,
    detect_abnormal_movements,
    calculate_days_of_coverage,
    calculate_safety_stock,
)
from ai.tool_registry import ToolRegistry


router = APIRouter(prefix="/inventory", tags=["inventory"])


# Dependency: Validar token
def get_token_data(
    authorization: Optional[str] = None,
    db: Session = Depends(get_db),
) -> TokenData:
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
    "/analysis",
    response_model=StockAnalysis,
    summary="Análisis completo de inventario",
)
async def inventory_analysis(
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
    token_data: TokenData = Depends(get_token_data),
) -> StockAnalysis:
    """Ejecutar análisis completo de inventario para un producto.

    Args:
        product_id: ID del producto.
        product_name: Nombre del producto.
        current_stock: Cantidad actual en inventario.
        minimum_stock: Nivel de stock mínimo configurado.
        maximum_stock: Nivel de stock máximo configurado.
        unit_of_measure: Unidad de medida.
        historical_quantities: Lista de cantidades históricas por período.
        total_sold_units: Unidades totales vendidas en el período.
        total_received_units: Unidades totales recibidas en el período.
        period_days: Longitud del período en días.
        lead_time_days: Tiempo de lead time en días (por defecto 7).
        token_data: Datos validados del token JWT.

    Returns:
        StockAnalysis con todas las métricas y recomendaciones.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "inventory:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para el módulo de inventario."},
        )

    # 2. Ejecutar análisis determinista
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
        lead_time_days=lead_time_days,
    )

    return analysis


@router.get(
    "/alerts",
    response_model=List[InventoryAlert],
    summary="Alertas actuales de inventario",
)
async def inventory_alerts(
    product_id: Optional[str] = None,
    token_data: TokenData = Depends(get_token_data),
) -> List[InventoryAlert]:
    """Devolver alertas actuales de inventario para un producto o todos.

    Args:
        product_id: ID del producto opcional para filtrar alertas.
        token_data: Datos validados del token JWT.

    Returns:
        Lista de alertas de inventario activas.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "inventory:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver alertas de inventario."},
        )

    # En implementación real, consultaríamos la base de datos
    # Por ahora, retornar alertas vacías o simuladas
    _ = product_id, token_data

    # Ejemplo de alerta simulada
    return []


@router.get(
    "/turnover",
    response_model=InventoryTurnover,
    summary="Métricas de rotación de inventario",
)
async def inventory_turnover(
    product_id: str,
    total_sold_units: int,
    total_received_units: int,
    period_days: int,
    token_data: TokenData = Depends(get_token_data),
) -> InventoryTurnover:
    """Calcular métricas de rotación de inventario.

    Args:
        product_id: ID del producto.
        total_sold_units: Unidades vendidas en el período.
        total_received_units: Unidades recibidas en el período.
        period_days: Longitud del período en días.
        token_data: Datos validados del token JWT.

    Returns:
        InventoryTurnover con las métricas calculadas.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "inventory:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver rotación de inventario."},
        )

    # 2. Calcular métricas
    turnover = calculate_inventory_turnover(total_sold_units, total_received_units, period_days)

    return turnover


@router.get(
    "/capabilities",
    response_model=InventoryCapabilities,
    summary="Capacidades del módulo de inventario",
)
async def inventory_capabilities(
    token_data: TokenData = Depends(get_token_data),
) -> InventoryCapabilities:
    """Devolver las capacidades del módulo de inventario.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Capacidades del módulo de inventario.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "inventory:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para el módulo de inventario."},
        )

    return InventoryCapabilities()