"""Router de endpoints para el módulo de Catálogo.

Proporciona endpoints para gestionar categorías y productos,
búsquedas y operaciones básicas del catálogo comercial.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from core.security import TraceFlowTokenValidator, TokenData
from core.config import settings
from db.session import get_db
from modules.catalog.schemas import (
    CategoryCreate,
    CategoryUpdate,
    CategoryResponse,
    ProductCreate,
    ProductUpdate,
    ProductResponse,
    ProductSearchParams,
)

from ai.tool_registry import ToolRegistry

router = APIRouter(prefix="/catalog", tags=["catalog"])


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
    "/categories",
    response_model=CategoryResponse,
    summary="Crear nueva categoría",
)
async def create_category(
    category: CategoryCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> CategoryResponse:
    """Crear una nueva categoría.

    Args:
        category: Datos de la categoría a crear.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Categoría creada con su ID.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para crear categorías."},
        )

    # 2. En implementación completa, guardar en BD
    from datetime import date

    return CategoryResponse(
        id="cat-" + category.name.lower().replace(" ", "-"),
        name=category.name,
        description=category.description,
        code=category.code,
        parent_id=category.parent_id,
        active=category.active,
        created_at=date.today(),
        level=0,
    )


@router.get(
    "/categories",
    summary="Listar categorías",
)
async def list_categories(
    active: Optional[bool] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar categorías con filtros opcionales.

    Args:
        active: Filtrar por estado activo.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de categorías.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver categorías."},
        )

    # 2. En implementación real, consultar BD
    _ = active, tools

    sample_categories = [
        {
            "id": "cat-001",
            "name": "Productos de Limpieza",
            "description": "Artículos de limpieza y mantenimiento",
            "code": "CLN",
            "parent_id": None,
            "active": True,
            "level": 0,
        },
        {
            "id": "cat-002",
            "name": "Productos de Oficina",
            "description": "Suministros de oficina y papelería",
            "code": "OFF",
            "parent_id": None,
            "active": True,
            "level": 0,
        },
    ]

    return {"categories": sample_categories, "total": len(sample_categories)}


@router.get(
    "/categories/{category_id}",
    response_model=CategoryResponse,
    summary="Obtener categoría por ID",
)
async def get_category(
    category_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> CategoryResponse:
    """Obtener una categoría por su ID.

    Args:
        category_id: ID de la categoría.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Datos de la categoría especificada.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver esta categoría."},
        )

    # 2. En implementación real, consultar BD por ID
    return CategoryResponse(
        id=category_id,
        name="Categoría Simulada",
        description="Descripción de la categoría",
        code="SIM",
        parent_id=None,
        active=True,
        created_at=date.today(),
        level=0,
    )


@router.post(
    "/products",
    response_model=ProductResponse,
    summary="Crear nuevo producto",
)
async def create_product(
    product: ProductCreate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ProductResponse:
    """Crear un nuevo producto.

    Args:
        product: Datos del producto a crear.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Producto creado con su ID y datos.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para crear productos."},
        )

    # 2. En implementación completa, guardar en BD
    from datetime import date

    return ProductResponse(
        id="prod-" + product.sku,
        name=product.name,
        sku=product.sku,
        description=product.description,
        category_id=product.category_id,
        category_name="Categoría Default",
        unit_of_measure=product.unit_of_measure,
        cost_price=product.cost_price,
        sale_price=product.sale_price,
        stock_current=0,
        stock_minimum=product.stock_minimum,
        stock_maximum=product.stock_maximum,
        active=product.active,
        created_at=date.today(),
    )


@router.get(
    "/products",
    summary="Listar productos",
)
async def list_products(
    name: Optional[str] = None,
    category_id: Optional[str] = None,
    min_price: Optional[float] = None,
    max_price: Optional[float] = None,
    min_stock: Optional[int] = None,
    max_stock: Optional[int] = None,
    active: Optional[bool] = None,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> dict[str, Any]:
    """Listar productos con filtros opcionales.

    Args:
        name: Filtrar por nombre (parcial).
        category_id: Filtrar por categoría.
        min_price: Filtrar por precio mínimo.
        max_price: Filtrar por precio máximo.
        min_stock: Filtrar por stock mínimo.
        max_stock: Filtrar por stock máximo.
        active: Filtrar por estado activo.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Lista de productos coincidentes.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver productos."},
        )

    # 2. En implementación real, consultar BD con filtros
    _ = name, category_id, min_price, max_price, min_stock, max_stock, active, tools

    sample_products = [
        {
            "id": "prod-001",
            "name": "Detergente Líquido 1L",
            "sku": "CLN-001",
            "description": "Detergente líquido concentrado",
            "category_id": "cat-001",
            "category_name": "Productos de Limpieza",
            "unit_of_measure": "unidad",
            "cost_price": 1.5,
            "sale_price": 3.5,
            "stock_current": 50,
            "stock_minimum": 10,
            "stock_maximum": 200,
            "active": True,
        },
        {
            "id": "prod-002",
            "name": "Papel A4 Carta",
            "sku": "OFF-001",
            "description": "Papel para impresora formato carta",
            "category_id": "cat-002",
            "category_name": "Productos de Oficina",
            "unit_of_measure": "paquete",
            "cost_price": 2.0,
            "sale_price": 5.0,
            "stock_current": 100,
            "stock_minimum": 20,
            "stock_maximum": 500,
            "active": True,
        },
    ]

    return {"products": sample_products, "total": len(sample_products)}


@router.get(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Obtener producto por ID",
)
async def get_product(
    product_id: str,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ProductResponse:
    """Obtener un producto por su ID.

    Args:
        product_id: ID del producto.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Datos del producto especificado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:read"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para ver este producto."},
        )

    # 2. En implementación real, consultar BD por ID
    return ProductResponse(
        id=product_id,
        name="Producto Simulado",
        sku="SIM-001",
        description="Producto de prueba",
        category_id="cat-001",
        category_name="Productos de Limpieza",
        unit_of_measure: "unidad",
        cost_price: 1.0,
        sale_price: 2.5,
        stock_current: 25,
        stock_minimum: 5,
        stock_maximum: 100,
        active: True,
        created_at=date.today(),
    )


@router.put(
    "/products/{product_id}",
    response_model=ProductResponse,
    summary="Actualizar producto",
)
async def update_product(
    product_id: str,
    product: ProductUpdate,
    token_data: TokenData = Depends(get_token_data),
    db: Session = Depends(get_db),
    tools: ToolRegistry = Depends(get_tool_registry),
) -> ProductResponse:
    """Actualizar datos de un producto.

    Args:
        product_id: ID del producto a actualizar.
        product: Datos actualizados.
        token_data: Datos validados del token JWT.
        db: Sesión de base de datos.
        tools: Registro de herramientas disponibles.

    Returns:
        Producto actualizado.
    """
    # 1. Verificar permisos
    if not TraceFlowTokenValidator.has_permission(token_data, "catalog:write"):
        raise HTTPException(
            status_code=403,
            detail={"code": "forbidden_module", "message": "No tiene permisos para actualizar productos."},
        )

    # 2. En implementación completa, actualizar en BD
    return ProductResponse(
        id=product_id,
        name=product.name or "Producto Simulado",
        sku=product_id,
        description=product.description,
        category_id=product.category_id,
        category_name="Categoría Default",
        unit_of_measure=product.unit_of_measure or "unidad",
        cost_price=product.cost_price or 1.0,
        sale_price=product.sale_price or 2.5,
        stock_current: 25,
        stock_minimum=product.stock_minimum or 5,
        stock_maximum=product.stock_maximum or 100,
        active=product.active if product.active is not None else True,
        created_at=date.today(),
    )


@router.get(
    "/{product_id}/capabilities",
    summary="Capacidades del módulo catálogo",
)
async def catalog_capabilities(
    token_data: TokenData = Depends(get_token_data),
) -> dict[str, Any]:
    """Devolver las capacidades del módulo catálogo.

    Args:
        token_data: Datos validados del token JWT.

    Returns:
        Diccionario con capacidades del módulo.
    """
    _ = token_data  # Validación ya realizada en otros endpoints
    return {
        "track_products": True,
        "track_categories": True,
        "sku_validation": True,
        "price_tracking": True,
        "stock_management": True,
        "search_by_name": True,
    }