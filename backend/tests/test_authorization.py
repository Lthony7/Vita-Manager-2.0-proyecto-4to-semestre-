from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError

from app.db.models import MembershipRole, Role
from app.modules.identity.context import TenantContext, require_permission


def test_permission_dependency_allows_granted_capability() -> None:
    context = TenantContext(
        user_id=uuid4(),
        membership_id=uuid4(),
        company_id=uuid4(),
        company_name="Comercio",
        branch_ids=frozenset(),
        role_codes=frozenset({"owner"}),
        permissions=frozenset({"company:read"}),
    )
    assert require_permission("company:read")(context) == context


def test_owner_can_use_legacy_permissions_without_explicit_assignment() -> None:
    context = TenantContext(
        user_id=uuid4(),
        membership_id=uuid4(),
        company_id=uuid4(),
        company_name="Comercio",
        branch_ids=frozenset(),
        role_codes=frozenset({"owner"}),
        permissions=frozenset(),
    )
    assert require_permission("clients:manage")(context) == context


def test_permission_dependency_denies_missing_capability() -> None:
    context = TenantContext(
        user_id=uuid4(),
        membership_id=uuid4(),
        company_id=uuid4(),
        company_name="Comercio",
        branch_ids=frozenset(),
        role_codes=frozenset(),
        permissions=frozenset(),
    )
    with pytest.raises(HTTPException) as error:
        require_permission("company:delete")(context)
    assert error.value.status_code == 403
    assert error.value.detail["code"] == "permission_denied"


def test_database_rejects_assigning_role_from_another_company(db_factory, identity_data) -> None:
    with db_factory() as db:
        foreign_role = Role(company_id=identity_data["company_b"], code="foreign", name="Foreign")
        db.add(foreign_role)
        db.commit()
        db.add(
            MembershipRole(
                membership_id=identity_data["membership_a"],
                role_id=foreign_role.id,
                company_id=identity_data["company_a"],
            )
        )
        with pytest.raises(IntegrityError):
            db.commit()
