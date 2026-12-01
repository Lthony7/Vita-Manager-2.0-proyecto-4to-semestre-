"""Router de endpoints para el módulo de Clientes.

Proporciona endpoints para gestionar información de clientes,
búsquedas y operaciones básicas del módulo comercial.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.clients.schemas import (
    ClientCreate,
    ClientUpdate,
    ClientResponse,
    ClientSearchParams,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/clients", tags=["clients"])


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
    "/",
    response_model=ClientResponse,
    summary="Crear nuevo cliente",
)
async def create_client(
    client: ClientCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ClientResponse:
    """Crear un nuevo cliente.

    Args:
        client: Datos del cliente a crear.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Cliente creado con su ID y datos.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "clients:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para crear clientes."},
        )

    # 2. En implementación completa, guardar en BD
    # Por ahora, devolver los datos con un ID simulado
    from datetime import date

    return ClientResponse(
        id="client-" + client.ruc,
        name=client.name,
        ruc=client.ruc,
        company_name=client.company_name,
        email=client.email,
        phone=client.phone,
        address=client.address,
        city=client.city,
        state=client.state,
        postal_code=client.postal_code,
        country=client.country,
        active=client.active,
        created_at=date.today(),
    )


@router.get(
    "/",
    summary="Listar clientes",
)
async def list_clients(
    name: Optional[str] = None,
    city: Optional[str] = None,
    active: Optional[bool] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar clientes con filtros opcionales.

    Args:
        name: Filtrar por nombre (parcial).
        city: Filtrar por ciudad.
        active: Filtrar por estado activo.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de clientes coincidentes.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "clients:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver clientes."},
        )

    # 2. En implementación real, consultar BD con filtros
    # Por ahora, devolver lista simulada
    _ = name, city, active, tools

    sample_clients = [
        {
            "id": "client-001",
            "name": "Cliente Ejemplo S.A.",
            "ruc": "0990000123456",
            "company_name": "Empresa Ejemplo",
            "email": "contacto@ejemplo.com",
            "phone": "0999999999",
            "address": "Av. Principal y Calle Secundaria",
            "city": "Quito",
            "state": "Pichincha",
            "postal_code": "170123",
            "country": "Ecuador",
            "active": True,
        },
        {
            "id": "client-002",
            "name": "Distribuidor Los Andes",
            "ruc": "0990000654321",
            "company_name": "Los Andes Distribuidoras",
            "email": "ventas@losandes.com",
            "phone": "0988888888",
            "address": "Calle Industrial 123",
            "city": "Guayaquil",
            "state": "Guayas",
            "postal_code": "090321",
            "country": "Ecuador",
            "active": True,
        },
    ]

    return {"clients": sample_clients, "total": len(sample_clients)}


@router.get(
    "/{client_id}",
    response_model=ClientResponse,
    summary="Obtener cliente por ID",
)
async def get_client(
    client_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ClientResponse:
    """Obtener un cliente por su ID.

    Args:
        client_id: ID del cliente.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Datos del cliente especificado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "clients:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver este cliente."},
        )

    # 2. En implementación real, consultar BD por ID
    # Por ahora, devolver un cliente simulado
    return ClientResponse(
        id=client_id,
        name="Cliente Simulado",
        ruc="0990000000001",
        company_name="Empresa Simulada",
        email="simulado@ejemplo.com",
        phone="0999999900",
        address="Av. Simulación 123",
        city="Quito",
        state="Pichincha",
        postal_code="170123",
        country="Ecuador",
        active=True,
        created_at=date.today(),
    )


@router.put(
    "/{client_id}",
    response_model=ClientResponse,
    summary="Actualizar cliente",
)
async def update_client(
    client_id: str,
    client: ClientUpdate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ClientResponse:
    """Actualizar datos de un cliente.

    Args:
        client_id: ID del cliente a actualizar.
        client: Datos actualizados.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Cliente actualizado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "clients:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para actualizar clientes."},
        )

    # 2. En implementación completa, actualizar en BD
    return ClientResponse(
        id=client_id,
        name=client.name or "Cliente Simulado",
        ruc=client_id,
        company_name=client.company_name,
        email=client.email,
        phone=client.phone,
        address=client.address,
        city=client.city,
        state=client.state,
        postal_code=client.postal_code,
        country=client.country or "Ecuador",
        active=client.active if client.active is not None else True,
        created_at=date.today(),
    )


@router.get(
    "/{client_id}/capabilities",
    summary="Capacidades del módulo de clientes",
)
async def client_capabilities(
    token_data: TokenData = Depends(get_token_data),
) -> dict[str, Any]:
    """Devolver las capacidades del módulo de clientes.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Diccionario con capacidades del módulo.
    """
    _ = token_data  # Validación ya realizada en otros endpoints
    return {
        "track_clients": True,
        "track_contacts": True,
        "ruc_validation": True,
        "search_by_city": True,
        "audit_logging": True,
    }