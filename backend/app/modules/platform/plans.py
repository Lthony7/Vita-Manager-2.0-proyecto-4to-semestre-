"""Catálogo global de planes y versiones inmutables."""

from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.core.schemas import InputModel
from app.db.models import Plan, PlanVersion, Subscription
from app.db.session import get_db
from app.modules.platform.context import PlatformContext, get_platform_context
from app.modules.platform.service import authorize_change, record_platform_event
from app.modules.subscriptions.service import FEATURE_CODES, money, plan_payload

router = APIRouter(prefix="/platform", tags=["Planes de plataforma"])


class PlanReason(InputModel):
    reason: str = Field(min_length=5, max_length=240)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 5:
            raise ValueError("Explica el motivo del cambio")
        return normalized


class PlanVersionInput(PlanReason):
    price_monthly: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    billing_months: Literal[1, 3, 6, 12] = 1
    max_users: int | None = Field(default=None, ge=1)
    max_branches: int | None = Field(default=None, ge=1)
    max_products: int | None = Field(default=None, ge=1)
    features: list[str] = Field(default_factory=lambda: list(FEATURE_CODES))

    @field_validator("features")
    @classmethod
    def valid_features(cls, value: list[str]) -> list[str]:
        normalized = list(dict.fromkeys(value))
        unknown = sorted(set(normalized) - set(FEATURE_CODES))
        if unknown:
            raise ValueError(f"Funcionalidades desconocidas: {', '.join(unknown)}")
        dependencies = {
            "inventory": ("catalog",),
            "purchases": ("catalog",),
            "sales": ("catalog", "clients"),
        }
        missing = sorted(
            {
                dependency
                for feature in normalized
                for dependency in dependencies.get(feature, ())
                if dependency not in normalized
            }
        )
        if missing:
            raise ValueError("Las funcionalidades seleccionadas requieren: " + ", ".join(missing))
        return normalized


class PlanCreate(PlanVersionInput):
    code: str = Field(min_length=2, max_length=60, pattern=r"^[a-z0-9][a-z0-9_-]*$")
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=255)

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        return value.strip().lower()

    @field_validator("name", "description")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return value.strip() if value else None


class PlanUpdate(PlanReason):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = Field(default=None, max_length=255)
    status: Literal["active", "inactive"]

    @field_validator("name", "description")
    @classmethod
    def clean_text(cls, value: str | None) -> str | None:
        return value.strip() if value else None


def plan_data(plan: Plan, versions: list[PlanVersion] | None = None) -> dict[str, object]:
    ordered = versions if versions is not None else list(plan.versions)
    ordered = sorted(ordered, key=lambda item: item.version, reverse=True)
    return {
        "id": plan.id,
        "code": plan.code,
        "name": plan.name,
        "description": plan.description,
        "status": plan.status,
        "created_at": plan.created_at,
        "versions_count": len(ordered),
        "latest_version": plan_payload(ordered[0]) if ordered else None,
    }


def plan_or_404(db: Session, plan_id: UUID) -> Plan:
    plan = db.scalar(select(Plan).where(Plan.id == plan_id).options(selectinload(Plan.versions)))
    if plan is None:
        raise HTTPException(
            404, detail={"code": "plan_not_found", "message": "No se encontró el plan."}
        )
    return plan


def new_version(db: Session, plan: Plan, payload: PlanVersionInput) -> PlanVersion:
    current = db.scalar(select(func.max(PlanVersion.version)).where(PlanVersion.plan_id == plan.id))
    version = PlanVersion(
        plan_id=plan.id,
        version=(current or 0) + 1,
        price_monthly=payload.price_monthly,
        billing_months=payload.billing_months,
        max_users=payload.max_users,
        max_branches=payload.max_branches,
        max_products=payload.max_products,
        features=payload.features,
    )
    db.add(version)
    return version


def version_details(payload: PlanVersionInput) -> dict[str, object]:
    return {
        "price_monthly": money(payload.price_monthly),
        "billing_months": payload.billing_months,
        "max_users": payload.max_users,
        "max_branches": payload.max_branches,
        "max_products": payload.max_products,
        "features": payload.features,
    }


@router.get("/plans")
def list_plans(
    search: str = Query("", max_length=120),
    state: Literal["all", "active", "inactive"] = "all",
    page: int = Query(1, ge=1),
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    query = select(Plan).options(selectinload(Plan.versions))
    if search.strip():
        query = query.where(
            or_(
                Plan.name.icontains(search.strip(), autoescape=True),
                Plan.code.icontains(search.strip(), autoescape=True),
            )
        )
    if state != "all":
        query = query.where(Plan.status == state)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    plans = list(
        db.scalars(query.order_by(Plan.name, Plan.id).offset((page - 1) * 20).limit(20)).unique()
    )
    return {
        "items": [plan_data(plan) for plan in plans],
        "total": total,
        "page": page,
        "page_size": 20,
    }


@router.get("/plans/versions/available")
def available_plan_versions(
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    rows = db.execute(
        select(PlanVersion, Plan)
        .join(Plan, Plan.id == PlanVersion.plan_id)
        .where(PlanVersion.is_available.is_(True), Plan.status == "active")
        .order_by(Plan.name, PlanVersion.version.desc())
    ).all()
    return {
        "items": [
            {
                **plan_payload(version),
                "plan_id": plan.id,
                "plan_code": plan.code,
                "plan_name": plan.name,
            }
            for version, plan in rows
        ]
    }


@router.get("/plans/{plan_id}")
def plan_detail(
    plan_id: UUID,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    plan = plan_or_404(db, plan_id)
    return {
        **plan_data(plan),
        "versions": [
            plan_payload(version)
            for version in sorted(plan.versions, key=lambda item: item.version, reverse=True)
        ],
    }


@router.post("/plans", status_code=201)
def create_plan(
    payload: PlanCreate,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    if db.scalar(select(Plan.id).where(Plan.code == payload.code)):
        raise HTTPException(
            409,
            detail={"code": "duplicate_plan_code", "message": "Ya existe un plan con ese código."},
        )
    plan = Plan(
        code=payload.code,
        name=payload.name,
        description=payload.description,
        status="active",
    )
    db.add(plan)
    db.flush()
    version = new_version(db, plan, payload)
    db.flush()
    record_platform_event(
        db,
        actor,
        "plan_created",
        plan.id,
        payload.reason,
        {"plan": {"code": plan.code, "name": plan.name}, "version": version_details(payload)},
        entity_type="plan",
    )
    db.commit()
    return {**plan_data(plan, [version]), "versions": [plan_payload(version)]}


@router.put("/plans/{plan_id}")
def update_plan(
    plan_id: UUID,
    payload: PlanUpdate,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    plan = plan_or_404(db, plan_id)
    before = {"name": plan.name, "description": plan.description, "status": plan.status}
    plan.name = payload.name
    plan.description = payload.description
    plan.status = payload.status
    record_platform_event(
        db,
        actor,
        "plan_updated",
        plan.id,
        payload.reason,
        {
            "before": before,
            "after": {
                "name": plan.name,
                "description": plan.description,
                "status": plan.status,
            },
        },
        entity_type="plan",
    )
    db.commit()
    return plan_data(plan)


@router.post("/plans/{plan_id}/versions", status_code=201)
def create_plan_version(
    plan_id: UUID,
    payload: PlanVersionInput,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    plan = plan_or_404(db, plan_id)
    version = new_version(db, plan, payload)
    db.flush()
    record_platform_event(
        db,
        actor,
        "plan_version_created",
        version.id,
        payload.reason,
        {"plan_id": str(plan.id), "version": version_details(payload)},
        entity_type="plan_version",
    )
    db.commit()
    return {"plan_id": plan.id, "version": plan_payload(version)}


@router.get("/plans/{plan_id}/subscriptions")
def plan_subscriptions(
    plan_id: UUID,
    page: int = Query(1, ge=1),
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    plan_or_404(db, plan_id)
    total = (
        db.scalar(
            select(func.count())
            .select_from(Subscription)
            .join(PlanVersion)
            .where(PlanVersion.plan_id == plan_id)
        )
        or 0
    )
    rows = db.execute(
        select(Subscription.company_id, Subscription.status, Subscription.ends_on)
        .join(PlanVersion)
        .where(PlanVersion.plan_id == plan_id)
        .order_by(Subscription.ends_on)
        .offset((page - 1) * 20)
        .limit(20)
    ).all()
    return {
        "items": [
            {"company_id": company_id, "status": status, "ends_on": ends_on}
            for company_id, status, ends_on in rows
        ],
        "total": total,
        "page": page,
        "page_size": 20,
    }
