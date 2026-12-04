from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.db.models import User
from app.db.session import get_db
from app.modules.identity.context import TenantContext, get_current_tenant_context
from app.modules.identity.schemas import (
    InitialSetupRequest,
    InitialSetupResponse,
    InitialSetupStatus,
    MembershipOption,
    TenantProfile,
    TokenRequest,
    TokenResponse,
)
from app.modules.identity.service import (
    create_initial_owners,
    initial_setup_available,
    issue_user_token,
)

router = APIRouter(prefix="/auth", tags=["Autenticación base"])


@router.get("/initial-setup", response_model=InitialSetupStatus)
def get_initial_setup_status(
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InitialSetupStatus:
    return InitialSetupStatus(available=initial_setup_available(db, settings))


@router.post("/initial-setup", response_model=InitialSetupResponse, status_code=201)
def create_initial_setup(
    payload: InitialSetupRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> InitialSetupResponse:
    create_initial_owners(payload, db, settings)
    return InitialSetupResponse(message="Se crearon las tres cuentas administradoras de TraceFlow.")


@router.post("/token", response_model=TokenResponse | list[MembershipOption])
def create_token(
    payload: TokenRequest,
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TokenResponse | list[MembershipOption]:
    """Autentica usuario y emite token para una membresía validada."""
    return issue_user_token(payload, db, settings)


@router.get("/me", response_model=TenantProfile)
def get_profile(
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> TenantProfile:
    """Devuelve el tenant del contexto autenticado, nunca de un parámetro del cliente."""
    user = db.get(User, context.user_id)
    assert user is not None
    return TenantProfile(
        user_id=user.id,
        email=user.email,
        full_name=user.full_name,
        membership_id=context.membership_id,
        company_id=context.company_id,
        company_name=context.company_name,
        role_codes=sorted(context.role_codes),
        permissions=sorted(context.permissions),
        branch_ids=sorted(context.branch_ids),
        subscription_status=context.subscription_status,
        features=sorted(context.features) if context.features is not None else None,
    )
