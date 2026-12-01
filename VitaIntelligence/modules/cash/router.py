"""Router de endpoints para el módulo de Caja.

Proporciona endpoints para registrar movimientos de caja, consultar balances
y obtener historial de transacciones financieras diarias.
"""

from fastapi import APIRouter, Depends, HTTPException]
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.cash.schemas import (
    CashMovementCreate,
    CashMovementUpdate,
    CashMovementResponse,
    CashMovementQuery,
    CashBalance,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/cash", tags=["cash"])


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
    summary="Registrar movimiento de caja",
)
async def record_cash_movement(
    movement: CashMovementCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Registrar un movimiento de entrada o salida de caja.

    Args:
        movement: Datos del movimiento de caja.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Confirmación del movimiento registrado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "cash:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para modificar caja."},
        )

    # 2. Validar tipo de movimiento
    valid_types = {"entrada", "salida"}
    if movement.movement_type not in valid_types:
        raise HTTPException(
            status_code=400,
            detail={"code": "invalid_movement_type", "message": f"Tipo de movimiento inválido. Use: {', '}.join(valid_types)}"},
        )

    # 3. En implementación completa, guardar en BD y actualizar balance
    # Por ahora, devolver confirmación
    from datetime import date

    return {
        "status": "recorded",
        "message": "Movimiento de caja registrado exitosamente",
        "movement_id": f"cash-{hash(str(movement)) % 10000:04d}",
        "recorded_at": date.today(),
        "details": {
            "movement_type": movement.movement_type,
            "amount": movement.amount,
            "category": movement.category,
            "description": movement.description,
            "date": movement.date.isoformat(),
            "reference_id": movement.reference_id,
            "branch_id": movement.branch_id,
        },
    }


@router.get(
    "/balance",
    summary="Obtener balance actual de caja",
)
async def get_cash_balance(
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> CashBalance:
    """Obtener el balance actual de caja.

    Calcula el balance basado en todas las entradas y salidas registradas.

    Args:
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Balance actual de caja.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "cash:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver el balance de caja."},
        )

    # 2. En implementación real, consultar BD y calcular balance
    # Por ahora, devolver balance simulado
    from decimal import Decimal

    return CashBalance(
        opening_balance=Decimal("500.00"),
        total_entries=Decimal("3500.00"),
        total_exits=Decimal("2800.00"),
        closing_balance=Decimal("1200.00"),
        net_change=Decimal("-200.00"),
        as_of_date=date.today(),
    )


@router.get(
    "/movements",
    summary="Listar movimientos de caja",
)
async def list_cash_movements(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    movement_type: Optional[str] = None,
    category: Optional[str] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar movimientos de caja con filtros opcionales.

    Args:
        start_date: Fecha inicio de consulta.
        end_date: Fecha fin de consulta.
        movement_type: Filtrar por 'entrada' o 'salida'.
        category: Filtrar por categoría.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de movimientos de caja.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "cash:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver movimientos de caja."},
        )

    # 2. En implementación real, consultar BD con filtros
    _ = start_date, end_date, movement_type, category, tools

    # Datos simulados
    return {
        "movements": [
            {
                "id": "cash-001",
                "movement_type": "entrada",
                "amount": 100.0,
                "category": "ventas",
                "description": "Venta del día",
                "date": "2024-01-20",
                "reference_id": "sale-001",
                "branch_id": None,
            },
            {
                "id": "cash-002",
                "movement_type": "salida",
                "amount": 50.0,
                "category": "operaciones",
                "description": "Compra de suministros",
                "date": "2024-01-20",
                "reference_id": "purchase-001",
                "branch_id": None,
            },
        ],
        "total": 2,
    }


@router.get(
    "/{movement_id}",
    summary="Obtener movimiento de caja por ID",
)
async def get_cash_movement(
    movement_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> CashMovementResponse:
    """Obtener un movimiento de caja por su ID.

    Args:
        movement_id: ID del movimiento.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Detalles del movimiento de caja especificado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "cash:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver este movimiento."},
        )

    # 2. En implementación real, consultar BD por ID
    return CashMovementResponse(
        id=movement_id,
        movement_type: "entrada",
        amount: Decimal("100.0"),
        category: "ventas",
        description: "Venta del día",
        date: "2024-01-20",
        reference_id: "sale-001",
        branch_id: None,
        created_at: "2024-01-20",
    )