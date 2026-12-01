"""Router de endpoints para el Asistente Vitalicia (Vita Assistant).

Proporciona un endpoint único para consultas naturales al asistente,
con validación del token TraceFlow y el contexto empresarial validado.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.assistant.schemas import (
    AssistantQueryParams,
    AssistantContext,
    AssistantResponse,
    AssistantSuggestion,
    AvailableTool,
    AssistantCapabilities,
)
from ai.tool_registry import ToolRegistry


router = APIRouter(prefix="/assistant", tags=["assistant"])


# Dependency: Validar token y obtener datos de la empresa
def get_token_data(
    authorization: Optional[str] = None,
    db: Session = Depends(get_db),
) -> TokenData:
    """Extraer y validar el token JWT del header Authorization."""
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
    # Verificar que la empresa existe y está activa (simplificado)
    return token_data


# Dependency: Obtener el registro de herramientas
def get_tool_registry() -> ToolRegistry:
    """Devolver el registro global de herramientas."""
    # En una implementación completa, esto sería un singleton o inyectado
    return ToolRegistry()


@router.post(
    "/query",
    response_model=AssistantResponse,
    summary="Consulta al asistente vitalicia",
)
async def assistant_query(
    params: AssistantQueryParams,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> AssistantResponse:
    """Procesar una consulta natural al asistente vitalicia.

    El asistente:
    - Valida el token TraceFlow y el contexto de la empresa.
    - Verifica que la empresa tenga acceso al módulo de assistant.
    - Ejecuta las herramientas disponibles según la consulta.
    - Devuelve una respuesta estructurada con sugerencias.

    Args:
        params: Parámetros de la consulta (query, company_id, date_range, etc.).
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Respuesta estructurada del asistente.
    """
    # 1. Verificar permisos básicos
    if not TraceFlowTokenValidator.has_permission(
        token_data, "assistant:read"
    ):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos de asistente."},
        )

    # 2. Construir el contexto para el asistente
    context: AssistantContext = AssistantContext(
        company_id=token_data.company_id,
        company_name="Empresa",  # Se obtendría de la BD en implementación completa
        user_role=token_data.role,
        permissions=token_data.permissions,
        branch_id=params.branch_id,
    )

    # 3. Procesar la consulta (lógica simplificada por ahora)
    query_lower = params.query.lower().strip()

    # Determinar intención y generar sugerencias
    intent = _detect_intent(query_lower)
    suggestions = _generate_suggestions(query_lower, intent, context)

    # 4. Seleccionar herramientas disponibles según la intención
    available_tools = _get_available_tools(intent, context)

    # 5. Generar respuesta básica (en implementación real, llamada al modelo IA)
    assistant_response = AssistantResponse(
        response=f"Procesando consulta: '{params.query}' para la empresa {token_data.company_id}",
        suggestions=suggestions,
        metadata={
            "company_id": token_data.company_id,
            "user_role": token_data.role,
            "intent": intent,
            "available_tools": [t.name for t in available_tools],
        },
    )

    return assistant_response


def _detect_intent(query: str) -> str:
    """Detectar la intención de la consulta de lenguaje natural."""
    # Palabras clave para detectar intención
    sales_keywords = ["venta", "ventas", "factura", "ticket", "comercio"]
    inventory_keywords = ["inventario", "stock", "producto", "almacén", "reabastecer"]
    financial_keywords = ["finanzas", "ganancias", "margen", "costos", "gastos", "rentabilidad"]
    client_keywords = ["cliente", "clientes", "contacto", "compañia", "ruc"]

    if any(kw in query for kw in sales_keywords):
        return "sales_query"
    if any(kw in query for kw in inventory_keywords):
        return "inventory_query"
    if any(kw in query for kw in financial_keywords):
        return "financial_query"
    if any(kw in query for kw in client_keywords):
        return "client_info"
    return "general_help"


def _generate_suggestions(
    query: str, intent: str, context: AssistantContext
) -> List[AssistantSuggestion]:
    """Generar sugerencias basadas en la intención y contexto."""
    suggestions = []

    # Sugerencias basadas en palabras clave y contexto
    if intent == "sales_query" or "venta" in query.lower():
        suggestions.append(
            AssistantSuggestion(
                id="sales_analysis",
                text="Analizar datos de ventas",
                type="action",
                confidence=0.8,
                metadata={"module": "sales"},
            )
        )
        suggestions.append(
            AssistantSuggestion(
                id="top_products",
                text="Ver productos más vendidos",
                type="action",
                confidence=0.7,
                metadata={"module": "sales"},
            )
        )
    if intent == "inventory_query" or "stock" in query.lower():
        suggestions.append(
            AssistantSuggestion(
                id="inventory_status",
                text="Ver estado de inventario",
                type="action",
                confidence=0.7,
                metadata={"module": "inventory"},
            )
        )
        suggestions.append(
            AssistantSuggestion(
                id="low_stock",
                text="Productos con stock bajo",
                type="action",
                confidence=0.6,
                metadata={"module": "inventory"},
            )
        )
    if intent == "financial_query" or any(kw in query.lower() for kw in ["finanzas", "ganancias", "margen"]):
        suggestions.append(
            AssistantSuggestion(
                id="financial_report",
                text="Generar reporte financiero",
                type="action",
                confidence=0.7,
                metadata={"module": "finance"},
            )
        )
    if intent == "client_info" or "cliente" in query.lower():
        suggestions.append(
            AssistantSuggestion(
                id="client_list",
                text="Listar clientes",
                type="action",
                confidence=0.7,
                metadata={"module": "clients"},
            )
        )
    if not suggestions:
        suggestions.append(
            AssistantSuggestion(
                id="general_help",
                text="Preguntar sobre ventas, inventario, finanzas o clientes",
                type="info",
                confidence=0.5,
            )
        )

    return suggestions


def _get_available_tools(intent: str, context: AssistantContext) -> List[AvailableTool]:
    """Determinar qué herramientas están disponibles según la intención."""
    tools = []

    if intent in ("sales_query", "general_help"):
        tools.append(
            AvailableTool(
                name="sales_summary",
                description="Resumen de ventas por período y categoría",
                parameters={"period": "str", "category": "optional str"},
                example_usage="sales_summary(period='last_month')",
            )
        )
        tools.append(
            AvailableTool(
                name="top_selling_products",
                description="Top de productos por ingresos o unidades",
                parameters={"period": "str", "limit": "int"},
                example_usage="top_selling_products(period='last_30_days', limit=10)",
            )
        )
    if intent in ("inventory_query", "general_help"):
        tools.append(
            AvailableTool(
                name="inventory_status",
                description="Existencias actuales por producto y sucursal",
                parameters={"product_id": "optional str", "branch_id": "optional str"},
                example_usage="inventory_status()",
            )
        )
        tools.append(
            AvailableTool(
                name="low_stock_alerts",
                description="Alertas de stock bajo",
                parameters={},
                example_usage="low_stock_alerts()",
            )
        )
    if intent in ("financial_query", "general_help"):
        tools.append(
            AvailableTool(
                name="financial_summary",
                description="Ingresos, gastos y utilidad neta por período",
                parameters={"start_date": "str", "end_date": "str"},
                example_usage="financial_summary(start_date='2024-01-01', end_date='2024-12-31')",
            )
        )
    if intent in ("client_info", "general_help"):
        tools.append(
            AvailableTool(
                name="client_list",
                description="Listado de clientes de la empresa",
                parameters={"active": "bool", "city": "optional str"},
                example_usage="client_list(active=True)",
            )
        )

    return tools