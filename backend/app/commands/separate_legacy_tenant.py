"""One-time, guarded data correction for the original TraceFlow installation."""

import argparse
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Company,
    InventoryMovement,
    Membership,
    MembershipRole,
    PlatformAccess,
    Purchase,
    Role,
    SaleInvoice,
    User,
)
from app.db.session import get_session_factory
from app.modules.platform.schemas import AccessUpdate
from app.modules.platform.service import record_platform_event, set_access
from app.modules.platform.tenants import create_business_roles


def owners(db: Session, company_id: UUID) -> set[UUID]:
    return set(
        db.scalars(
            select(User.id)
            .join(Membership, Membership.user_id == User.id)
            .join(MembershipRole, MembershipRole.membership_id == Membership.id)
            .join(Role, Role.id == MembershipRole.role_id)
            .where(
                Membership.company_id == company_id,
                Membership.status == "active",
                Role.code == "owner",
                User.is_active.is_(True),
            )
        )
    )


def separate(db: Session, legacy_id: UUID, business_id: UUID) -> None:
    legacy = db.scalar(select(Company).where(Company.id == legacy_id).with_for_update())
    business = db.get(Company, business_id)
    if (
        legacy is None
        or legacy.legal_name != "TraceFlow"
        or legacy.status != "active"
        or business is None
        or business.status != "active"
        or business.id == legacy.id
    ):
        raise ValueError("Las empresas no cumplen las condiciones de separación")
    legacy_owners = owners(db, legacy_id)
    if len(legacy_owners) != 3 or owners(db, business_id) != legacy_owners:
        raise ValueError("Las tres cuentas fundadoras no coinciden en ambos negocios")
    if db.scalar(select(func.count()).select_from(PlatformAccess)) != 0:
        raise ValueError("Ya existe acceso global; se requiere revisión manual")
    for model in (SaleInvoice, Purchase, InventoryMovement):
        if db.scalar(select(func.count()).select_from(model).where(model.company_id == legacy_id)):
            raise ValueError("El comercio heredado tiene operaciones; se requiere revisión manual")

    reason = "Separación de administradores globales y comercio inicial heredado"
    for user_id in sorted(legacy_owners):
        set_access(
            db,
            user_id,
            AccessUpdate(role="administrator", is_active=True, reason=reason),
            actor=None,
        )
    create_business_roles(db, business_id)
    record_platform_event(
        db,
        None,
        "business_roles_initialized",
        business_id,
        reason,
        {"roles": ["owner", "manager", "seller", "warehouse"]},
        entity_type="company",
    )
    # Preserve the original contacts and products, while excluding this old tenant from login.
    legacy.status = "suspended"
    record_platform_event(
        db,
        None,
        "company_suspended",
        legacy_id,
        reason,
        {"status": "suspended", "records_preserved": True},
        entity_type="company",
    )
    db.flush()


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--legacy-id", type=UUID, required=True)
    parser.add_argument("--business-id", type=UUID, required=True)
    parser.add_argument("--apply", action="store_true", help="Confirma la transacción")
    args = parser.parse_args()
    try:
        with get_session_factory()() as db:
            separate(db, args.legacy_id, args.business_id)
            if args.apply:
                db.commit()
                print("Separación confirmada: 3 accesos globales; comercio inicial suspendido.")
            else:
                db.rollback()
                print("Verificación correcta; transacción revertida. Usa --apply para confirmarla.")
    except (ValueError, RuntimeError):
        print("No se aplicaron cambios: falló una condición de seguridad.")
        return 2
    except Exception:
        print("No se aplicaron cambios: error de conexión o base de datos.")
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
