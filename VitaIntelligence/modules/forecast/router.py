"""Router de endpoints para el Motor de Pronósticos Vita Forecast.

Proporciona endpoints para solicitar pronósticos de demanda basados en
datos históricos y modelos estadísticos deterministas."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.forecast.schemas import (
    ForecastRequest,
    ForecastParams,
    ForecastResponse,
    ForecastPoint,
    ForecastSummary,
    ModuleCapabilities,
)
from modules.forecast.forecast import (
    forecast_demand,
    detect_trend,
    calculate_seasonality_strength,
)
from ai.tool_registry import ToolRegistry


router = APIRouter(prefix="/forecast", tags=["forecast"])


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
    "/demand",
    response_model=ForecastResponse,
    summary="Pronóstico de demanda de producto",
)
async def forecast_demand_endpoint(
    request: ForecastRequest,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ForecastResponse:
    """Solicitar un pronóstico de demanda para un producto o categoría.

    El pronóstico utiliza:
    - Datos históricos de ventas (si están disponibles).
    - Estacionalidad y tendencia.
    - Modelo estadístico determinista (promedio móvil, tendencia lineal).

    Args:
        request: Parámetros del pronóstico (producto, horizonte, frecuencia).
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Pronóstico de demanda con puntos de predicción y resumen estadístico.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "forecast:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "Su plan no incluye el módulo de pronóstico."},
        )

    # 2. Determinar los datos históricos a usar
    # En implementación real, consultaríamos la base de datos de Vita Intelligence
    # por el product_id, category_id y company_id proporcionados
    # Por ahora, usar datos simulados basados en los parámetros

    product_id = request.product_id or "default"
    category_id = request.category_id
    horizon = request.horizon
    frequency = request.frequency or "daily"
    company_id = request.company_id

    # Datos históricos simulados (en implementación real, venirían de la BD)
    # Generamos datos de ejemplo basados en el producto/ categoría y empresa
    _ = product_id, category_id, company_id  # Evitar advertencia de variables sin uso

    # Generar datos históricos simulados: 90 días anteriores
    # En implementación real, estos vendrían de módulos sales/inventory
    historical_data = []
    for i in range(89, -1, -1):
        # Datos con tendencia ligera y algo de estacionalidad
        day = i
        base_demand = Decimal("100.0") + Decimal(day) * Decimal("0.5")
        # Variación simple
        variation = Decimal("10") * (Decimal("0.5") - (day % 7) * Decimal("0.05"))
        daily_demand = max(Decimal("0"), base_demand + variation)
        historical_data.append(daily_demand)

    # 3. Ejecutar modelo de pronóstico determinista
    result = forecast_demand(
        historical_data=historical_data,
        horizon=horizon,
        frequency=frequency,
        include_confidence=True,
        seasonal_adjustment=True,
    )

    # 4. Formatear respuesta
    points = result["points"]
    summary = result["summary"]

    # Ajustar los puntos para incluir la fecha de inicio correcta
    # En implementación real, la fecha de inicio sería del dato histórico más antiguo
    from datetime import date, timedelta

    # Si no hay datos históricos reales, usar fecha de hoy como referencia
    if not historical_data:
        start_reference = date.today()
    else:
        # Usar la fecha del primer dato histórico (simulada)
        start_reference = date.today() - timedelta(days=len(historical_data))

    formatted_points = []
    for i, point in enumerate(points):
        current_date = start_reference + timedelta(days=i)
        formatted_point = ForecastPoint(
            date=current_date,
            predicted_demand=point.predicted_demand,
            lower_bound=point.lower_bound,
            upper_bound=point.upper_bound,
            confidence=point.confidence,
        )
        formatted_points.append(formatted_point)

    # 5. Devolver respuesta completa
    return ForecastResponse(
        product_id=request.product_id,
        category_id=request.category_id,
        horizon_days=horizon,
        frequency=frequency,
        points=formatted_points,
        summary=summary,
        generated_at=datetime.now(),
        model_used=result["model"],
        confidence_score=result["confidence_score"],
    )


@router.get(
    "/capabilities",
    response_model=ModuleCapabilities,
    summary="Capacidades del módulo de pronóstico",
)
async def forecast_capabilities(
    token_data: TokenData = Depends(get_token_data),
) -> ModuleCapabilities:
    """Devolver las capacidades del módulo de pronóstico.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Capacidades del módulo de pronóstico.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "forecast:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para el módulo de pronóstico."},
        )

    return ModuleCapabilities()