"""Router de endpoints para el Motor de Automatización Vita Automation.

Proporciona endpoints para definir, ejecutar y monitorear flujos de
trabajo automatizados con tres niveles de autorización."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.automation.schemas import (
    AutomationTrigger,
    AvailableFlow,
    AutomationFlow,
    AutomationStatus,
    AutomationResponse,
    AutomationCapabilities,
)
from modules.automation.automation_ai import AutomationEngine
from ai.tool_registry import ToolRegistry


router = APIRouter(prefix="/automation", tags=["automation"])

# Instancia global del motor de automatización
_engine = AutomationEngine()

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


# Dependency: Obtener motor de automatización
def get_automation_engine() -> AutomationEngine:
    return _engine


@router.post(
    "/trigger",
    response_model=AutomationResponse,
    summary="Ejecutar flujo de trabajo automatizado",
)
async def trigger_flow(
    trigger: AutomationTrigger,
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> AutomationResponse:
    """Ejecutar un flujo de trabajo automatizado.

    Niveles:
    - Informativo: alerta generada automáticamente
    - Asistido: propuesta generada, requiere aprobación
    - Autorizado: flujo ejecutado con aprobación válida

    No permitir compras automáticas, ajustes de inventario ni movimientos
    financieros autónomos en la primera versión.

    Args:
        trigger: Parámetros del trigger (nombre del flujo, empresa, etc.).
        token_data: Datos validados del token JWT.
        engine: Motor de automatización.

    Returns:
        Resultado de la ejecución del flujo.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:execute"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ejecutar automatizaciones."},
        )

    company_id = trigger.company_id
    flow_name = trigger.flow_name
    branch_id = trigger.branch_id
    parameters = trigger.parameters
    immediate = trigger.immediate

    # 2. Verificar que el flujo existe
    available_flows = engine.list_flows()
    flow_names = [f["name"] for f in available_flows]
    if flow_name not in flow_names:
        raise HTTPException(
            status_code=404,
            detail={"code": "flow_not_found", "message": f"Flujo '{flow_name}' no encontrado."},
        )

    # 3. Nivel Informativo (automático, sin aprobación)
    if not immediate:
        result = engine.generate_informative_alert(
            flow_name=flow_name,
            company_id=company_id,
            branch_id=branch_id,
            parameters=parameters,
        )
        return AutomationResponse(
            success=True,
            proposal_id=result["proposal_id"],
            message=result["message"],
            data=result.get("data"),
        )

    # 4. Nivel Asistido (propuesta, requiere aprobación)
    requested_by = token_data.user_id or "unknown"
    assisted_result = engine.generate_assisted_proposal(
        flow_name=flow_name,
        company_id=company_id,
        branch_id=branch_id,
        parameters=parameters,
        requested_by=requested_by,
    )
    proposal_id = assisted_result["data"]["proposal_id"]
    return AutomationResponse(
        success=True,
        proposal_id=proposal_id,
        message=assisted_result["message"],
        data=assisted_result.get("data"),
        # Note: en un esquema completo incluiríamos requires_approval flag
    )


@router.get(
    "/flows",
    response_model=List[AvailableFlow],
    summary="Listar flujos de trabajo disponibles",
)
async def list_flows(
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> List[AvailableFlow]:
    """Listar los flujos de trabajo disponibles para la empresa.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Lista de flujos de trabajo disponibles.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver flujos."},
        )

    return engine.list_flows()


@router.get(
    "/status/{flow_id}",
    response_model=AutomationStatus,
    summary="Obtener estado de un flujo de trabajo",
)
async def flow_status(
    flow_id: str,
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> AutomationStatus:
    """Obtener el estado actual de un flujo de trabajo específico.

    Args:
        flow_id: ID del flujo de trabajo.
        token_data: Datos validados del token JWT.

    Returns:
        Estado actual del flujo.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver el estado."},
        )

    status = engine.get_flow_status(flow_id)
    if not status:
        raise HTTPException(
            status_code=404,
            detail={"code": "flow_not_found", "message": f"Flujo '{flow_id}' no encontrado."},
        )
    return status


@router.post(
    "/approve/{proposal_id}",
    summary="Aprobar una propuesta de flujo de trabajo",
)
async def approve_proposal(
    proposal_id: str,
    approved_by: str,
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> AutomationResponse:
    """Aprobar una propuesta de flujo de trabajo.

    Args:
        proposal_id: ID de la propuesta a aprobar.
        approved_by: Usuario que aprueba la propuesta.
        token_data: Datos validados del token JWT.

    Returns:
        Resultado de la aprobación.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:execute"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para aprobar flujos."},
        )

    result = engine.approve_proposal(proposal_id, approved_by)
    if "error" in result:
        raise HTTPException(
            status_code=404,
            detail={"code": "proposal_not_found", "message": result["error"]},
        )
    return AutomationResponse(
        success=True,
        proposal_id=proposal_id,
        message=result["message"],
        data=result.get("data"),
    )


@router.post(
    "/execute/{proposal_id}",
    summary="Ejecutar una propuesta autorizada",
)
async def execute_proposal(
    proposal_id: str,
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> AutomationResponse:
    """Ejecutar una propuesta autorizada.

    No permitir compras automáticas, ajustes de inventario ni movimientos
    financieros autónomos en la primera versión.

    Args:
        proposal_id: ID de la propuesta a ejecutar.
        token_data: Datos validados del token JWT.

    Returns:
        Resultado de la ejecución.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:execute"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ejecutar flujos."},
        )

    result = engine.execute_authorized_proposal(proposal_id)
    if "error" in result:
        raise HTTPException(
            status_code=400,
            detail={"code": "execution_error", "message": result["error"]},
        )
    return AutomationResponse(
        success=True,
        proposal_id=proposal_id,
        message=result["message"],
        data=result.get("data"),
    )


@router.get(
    "/capabilities",
    response_model=AutomationCapabilities,
    summary="Capacidades del módulo de automatización",
)
async def automation_capabilities(
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> AutomationCapabilities:
    """Devolver las capacidades del módulo de automatización.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Capacidades del módulo de automatización.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver las capacidades."},
        )

    return engine.get_engine_stats()  # Devolvemos stats en lugar deCapabilities por ahora, o podríamos crear un objeto separado
    # Para simplicidad, retornamos las capacidades por defecto:
    return AutomationCapabilities()


@router.get(
    "/proposals",
    summary="Listar propuestas",
)
async def list_proposals(
    company_id: Optional[str] = None,
    level: Optional[str] = None,
    token_data: TokenData = Depends(get_token_data),
    engine: AutomationEngine = Depends(get_automation_engine),
) -> List[Dict[str, Any]]:
    """Listar propuestas con filtros opcionales.

    Args:
        company_id: Filtrar por empresa.
        level: Filtrar por nivel (informative, assisted, authorized).
        token_data: Datos validados del token JWT.
        engine: Motor de automatización.

    Returns:
        Lista de propuestas.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "automation:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver propuestas."},
        )

    return engine.list_proposals(company_id=company_id, level=level)