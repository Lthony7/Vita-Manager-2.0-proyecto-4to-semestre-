from uuid import UUID

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.identity.context import TenantContext, get_current_tenant_context
from app.modules.identity.management import (
    branch_response,
    create_membership,
    create_role,
    delete_role,
    list_accessible_branches,
    list_memberships,
    list_permissions,
    list_roles,
    membership_response,
    permission_response,
    role_response,
    update_membership,
    update_role,
)
from app.modules.identity.schemas import MembershipCreate, MembershipUpdate, RoleCreate, RoleUpdate

router = APIRouter(prefix="/administration", tags=["Usuarios y roles"])


@router.get("/users")
def get_users(
    context: TenantContext = Depends(get_current_tenant_context), db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    return [membership_response(item) for item in list_memberships(db, context)]


@router.post("/users", status_code=status.HTTP_201_CREATED)
def post_user(
    payload: MembershipCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return membership_response(create_membership(db, context, payload))


@router.patch("/users/{membership_id}")
def patch_user(
    membership_id: UUID,
    payload: MembershipUpdate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return membership_response(update_membership(db, context, membership_id, payload))


@router.get("/roles")
def get_roles(
    context: TenantContext = Depends(get_current_tenant_context), db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    return [role_response(item) for item in list_roles(db, context)]


@router.get("/permissions")
def get_permissions(
    context: TenantContext = Depends(get_current_tenant_context), db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    return [permission_response(item) for item in list_permissions(db, context)]


@router.get("/branches")
def get_branches(
    context: TenantContext = Depends(get_current_tenant_context), db: Session = Depends(get_db)
) -> list[dict[str, object]]:
    return [branch_response(item) for item in list_accessible_branches(db, context)]


@router.post("/roles", status_code=status.HTTP_201_CREATED)
def post_role(
    payload: RoleCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return role_response(create_role(db, context, payload))


@router.put("/roles/{role_id}")
def put_role(
    role_id: UUID,
    payload: RoleUpdate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return role_response(update_role(db, context, role_id, payload))


@router.delete("/roles/{role_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_role_route(
    role_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> None:
    delete_role(db, context, role_id)
