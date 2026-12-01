"""Router de endpoints para el módulo de Gastos.

Proporciona endpoints para registrar gastos operativos, consultar resúmenes
por categoría y obtener historial de egresos comerciales.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.expenses.schemas import (
    ExpenseCreate,
    ExpenseUpdate,
    ExpenseResponse,
    ExpenseQuery,
    ExpenseSummary,
    ExpenseCategory,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/expenses", tags=["expenses"])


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
    summary="Registrar nuevo gasto",
)
async def record_expense(
    expense: ExpenseCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Registrar un nuevo gasto operativo.

    Args:
        expense: Datos del gasto a registrar.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Confirmación del gasto registrado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "expenses:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para registrar gastos."},
        )

    # 2. Validar categoría (validación adicional en el schema ya existe)
    _ = expense.category

    # 3. En implementación completa, guardar en BD
    from datetime import date

    return {
        "status": "recorded",
        "message": "Gasto registrado exitosamente",
        "expense_id": f"exp-{hash(str(expense)) % 10000:04d}",
        "recorded_at": date.today().isoformat(),
        "details": {
            "name": expense.name,
            "category": expense.category,
            "amount": expense.amount,
            "date": expense.date.isoformat(),
            "description": expense.description,
            "reference_id": expense.reference_id,
            "branch_id": expense.branch_id,
        },
    }


@router.get(
    "/summary",
    response_model=ExpenseSummary,
    summary="Resumen de gastos periodo",
)
async def expenses_summary(
    start_date: date,
    end_date: date,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ExpenseSummary:
    """Obtener resumen de gastos para un período.

    Args:
        start_date: Fecha inicio del período.
        end_date: Fecha fin del período.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Resumen estadístico de gastos.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "expenses:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver resumen de gastos."},
        )

    # 2. En implementación real, consultar BD y calcular sumas
    _ = start_date, end_date, tools

    # Datos simulados
    from decimal import Decimal

    return ExpenseSummary(
        total_expenses=Decimal("325.50"),
        by_category={
            "rent": Decimal("150.00"),
            "utilities": Decimal("45.50"),
            "salaries": Decimal("100.00"),
            "marketing": Decimal("30.0"),
        },
        by_day=[
            {"date": "2024-01-15", "expenses": Decimal("50.0"), "count": 1},
            {"date": "2024-01-16", "expenses": Decimal("75.50"), "count": 2},
        ],
        number_of_expenses=4,
    )


@router.get(
    "/movements",
    summary="Listar movimientos de gastos",
)
async def list_expenses(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    category: Optional[str] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar gastos con filtros opcionales.

    Args:
        start_date: Fecha inicio de consulta.
        end_date: Fecha fin de consulta.
        category: Filtrar por categoría.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de movimientos de gastos.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "expenses:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver gastos."},
        )

    # 2. En implementación real, consultar BD con filtros
    _ = start_date, end_date, category, tools

    # Datos simulados
    return {
        "movements": [
            {
                "id": "exp-001",
                "name": "Renta mensual",
                "category": "rent",
                "amount": 150.0,
                "date": "2024-01-15",
                "description": "Renta de local comercial",
                "reference_id": None,
                "branch_id": None,
            },
            {
                "id": "exp-002",
                "name": "Servicios eléctricos",
                "category": "utilities",
                "amount": 45.5,
                "date": "2024-01-16",
                "description": "Factura de luz y agua",
                "reference_id": None,
                "branch_id": None,
            },
        ],
        "total": 2,
    }


@router.get(
    "/{expense_id}",
    summary="Obtener gasto por ID",
)
async def get_expense(
    expense_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ExpenseResponse:
    """Obtener un gasto por su ID.

    Args:
        expense_id: ID del gasto.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Detalles del gasto especificado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "expenses:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver este gasto."},
        )

    # 2. En implementación real, consultar BD por ID
    return ExpenseResponse(
        id=expense_id,
        name="Renta mensual",
        category: "rent",
        amount: Decimal("150.0"),
        date: "2024-01-15",
        description: "Renta de local comercial",
        reference_id: None,
        branch_id: None,
        created_at: "2024-01-15",
    )