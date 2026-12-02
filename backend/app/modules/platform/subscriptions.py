"""Asignación, renovación y cancelación administrativa de suscripciones."""

from datetime import date, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import Field, field_validator
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.core.schemas import InputModel
from app.db.models import Company, PlanVersion, Subscription, SubscriptionPeriod
from app.db.session import get_db
from app.modules.platform.context import PlatformContext, get_platform_context
from app.modules.platform.service import authorize_change, record_platform_event
from app.modules.subscriptions.service import (
    effective_status,
    load_subscription,
    money,
    new_period,
    now_utc,
    period_end,
    subscription_summary,
)

router = APIRouter(prefix="/platform", tags=["Suscripciones de plataforma"])

SubscriptionState = Literal["all", "active", "trial", "past_due", "canceled", "expired"]


class SubscriptionReason(InputModel):
    reason: str = Field(min_length=5, max_length=240)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        normalized = value.strip()
        if len(normalized) < 5:
            raise ValueError("Explica el motivo del cambio")
        return normalized


class SubscriptionAssign(SubscriptionReason):
    plan_version_id: UUID
    starts_on: date
    auto_renew: bool = True
    status: Literal["active", "trial", "past_due"] = "active"

    @field_validator("starts_on")
    @classmethod
    def not_future(cls, value: date) -> date:
        if value > date.today():
            raise ValueError("La suscripción no puede iniciar en el futuro")
        return value


class SubscriptionRenew(SubscriptionReason):
    pass


class SubscriptionCancel(SubscriptionReason):
    immediate: bool = False


def company_or_404(db: Session, company_id: UUID) -> Company:
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(
            404, detail={"code": "company_not_found", "message": "No se encontró la empresa."}
        )
    return company


def subscription_or_404(db: Session, company_id: UUID) -> Subscription:
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.company_id == company_id)
        .options(joinedload(Subscription.plan_version).joinedload(PlanVersion.plan))
        .with_for_update(of=Subscription)
    )
    if subscription is None:
        raise HTTPException(
            404,
            detail={
                "code": "subscription_not_found",
                "message": "La empresa no tiene una suscripción registrada.",
            },
        )
    return subscription


def current_period(db: Session, subscription_id: UUID) -> SubscriptionPeriod | None:
    return db.scalar(
        select(SubscriptionPeriod)
        .where(
            SubscriptionPeriod.subscription_id == subscription_id,
            SubscriptionPeriod.status == "current",
        )
        .order_by(SubscriptionPeriod.starts_on.desc())
        .limit(1)
    )


def ensure_period(
    db: Session,
    subscription: Subscription,
    start: date,
    months: int,
    price: Decimal,
) -> SubscriptionPeriod:
    existing = db.scalar(
        select(SubscriptionPeriod).where(
            SubscriptionPeriod.subscription_id == subscription.id,
            SubscriptionPeriod.starts_on == start,
        )
    )
    if existing is not None:
        if existing.status not in {"canceled", "closed"}:
            raise HTTPException(
                409,
                detail={
                    "code": "period_exists",
                    "message": "El periodo indicado ya existe y no puede reutilizarse.",
                },
            )
        existing.ends_on = period_end(start, months)
        existing.amount = price * months
        existing.status = "current"
        return existing
    period = new_period(subscription, start, months, price)
    db.add(period)
    return period


def assign_subscription(db: Session, company_id: UUID, payload: SubscriptionAssign) -> Subscription:
    company_or_404(db, company_id)
    version = db.scalar(
        select(PlanVersion)
        .where(PlanVersion.id == payload.plan_version_id)
        .options(joinedload(PlanVersion.plan))
    )
    if version is None or not version.is_available or version.plan.status != "active":
        raise HTTPException(
            409,
            detail={
                "code": "plan_unavailable",
                "message": "La versión del plan no está disponible para nuevas suscripciones.",
            },
        )
    subscription = db.scalar(
        select(Subscription)
        .where(Subscription.company_id == company_id)
        .options(joinedload(Subscription.plan_version).joinedload(PlanVersion.plan))
        .with_for_update(of=Subscription)
    )
    if subscription is not None:
        period = current_period(db, subscription.id)
        boundary = period.starts_on if period is not None else subscription.starts_on
        if payload.starts_on < boundary:
            raise HTTPException(
                409,
                detail={
                    "code": "period_overlap",
                    "message": "El nuevo periodo no puede iniciar antes del periodo vigente.",
                },
            )
        if (
            period is not None
            and subscription.plan_version_id == version.id
            and payload.starts_on == period.starts_on
        ):
            subscription.status = payload.status
            subscription.auto_renew = payload.auto_renew
            subscription.cancel_at_period_end = False
            subscription.canceled_at = None
            return subscription
        if period is not None and payload.starts_on == period.starts_on:
            subscription.plan_version = version
            subscription.plan_version_id = version.id
            subscription.status = payload.status
            subscription.ends_on = period_end(payload.starts_on, version.billing_months)
            subscription.auto_renew = payload.auto_renew
            subscription.cancel_at_period_end = False
            subscription.canceled_at = None
            period.ends_on = subscription.ends_on
            period.amount = version.price_monthly * version.billing_months
            return subscription
        if period is not None:
            period.ends_on = min(period.ends_on, payload.starts_on - timedelta(days=1))
            period.status = "closed"
        subscription.plan_version = version
        subscription.plan_version_id = version.id
        subscription.status = payload.status
        subscription.ends_on = period_end(payload.starts_on, version.billing_months)
        subscription.auto_renew = payload.auto_renew
        subscription.cancel_at_period_end = False
        subscription.canceled_at = None
    else:
        subscription = Subscription(
            company_id=company_id,
            plan_version_id=version.id,
            status=payload.status,
            starts_on=payload.starts_on,
            ends_on=period_end(payload.starts_on, version.billing_months),
            auto_renew=payload.auto_renew,
        )
        db.add(subscription)
        db.flush()
    ensure_period(
        db,
        subscription,
        payload.starts_on,
        version.billing_months,
        version.price_monthly,
    )
    return subscription


@router.get("/subscriptions")
def list_subscriptions(
    search: str = Query("", max_length=180),
    state: SubscriptionState = "all",
    plan_id: UUID | None = None,
    page: int = Query(1, ge=1),
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    today = date.today()
    query = (
        select(Subscription)
        .join(Company)
        .join(PlanVersion, PlanVersion.id == Subscription.plan_version_id)
        .options(joinedload(Subscription.plan_version).joinedload(PlanVersion.plan))
    )
    if search.strip():
        query = query.where(
            or_(
                Company.legal_name.icontains(search.strip(), autoescape=True),
                Company.trade_name.icontains(search.strip(), autoescape=True),
            )
        )
    if plan_id is not None:
        query = query.where(PlanVersion.plan_id == plan_id)
    if state == "canceled":
        query = query.where(Subscription.status == "canceled")
    elif state == "expired":
        query = query.where(
            Subscription.status != "canceled",
            or_(Subscription.status == "expired", Subscription.ends_on < today),
        )
    elif state != "all":
        query = query.where(Subscription.status == state, Subscription.ends_on >= today)
    total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
    subscriptions = list(
        db.scalars(
            query.order_by(Subscription.ends_on, Company.legal_name)
            .offset((page - 1) * 20)
            .limit(20)
        ).unique()
    )
    companies = {
        company.id: company
        for company in db.scalars(
            select(Company).where(Company.id.in_([item.company_id for item in subscriptions]))
        )
    }
    return {
        "items": [
            {
                "id": item.id,
                "company_id": item.company_id,
                "company_name": companies[item.company_id].legal_name,
                "plan_code": item.plan_version.plan.code,
                "plan_name": item.plan_version.plan.name,
                "plan_version": item.plan_version.version,
                "status": effective_status(item, today),
                "starts_on": item.starts_on,
                "ends_on": item.ends_on,
                "auto_renew": item.auto_renew,
                "cancel_at_period_end": item.cancel_at_period_end,
                "price_monthly": money(item.plan_version.price_monthly),
            }
            for item in subscriptions
        ],
        "total": total,
        "page": page,
        "page_size": 20,
    }


@router.get("/companies/{company_id}/subscription")
def company_subscription(
    company_id: UUID,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    company_or_404(db, company_id)
    return subscription_summary(db, company_id)


@router.put("/companies/{company_id}/subscription")
def assign_company_subscription(
    company_id: UUID,
    payload: SubscriptionAssign,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    previous = load_subscription(db, company_id)
    previous_reference = (
        {
            "code": previous.plan_version.plan.code,
            "name": previous.plan_version.plan.name,
            "version": previous.plan_version.version,
        }
        if previous is not None
        else None
    )
    subscription = assign_subscription(db, company_id, payload)
    db.flush()
    record_platform_event(
        db,
        actor,
        "subscription_assigned",
        subscription.id,
        payload.reason,
        {
            "company_id": str(company_id),
            "plan_version_id": str(payload.plan_version_id),
            "starts_on": str(payload.starts_on),
            "status": payload.status,
            "auto_renew": payload.auto_renew,
            "before": previous_reference,
        },
        entity_type="subscription",
    )
    db.commit()
    return subscription_summary(db, company_id)


@router.post("/companies/{company_id}/subscription/renew")
def renew_company_subscription(
    company_id: UUID,
    payload: SubscriptionRenew,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    company_or_404(db, company_id)
    subscription = subscription_or_404(db, company_id)
    today = date.today()
    start = subscription.ends_on + timedelta(days=1) if subscription.ends_on >= today else today
    version = subscription.plan_version
    current = current_period(db, subscription.id)
    if current is not None:
        current.status = "closed"
    subscription.status = "active"
    subscription.ends_on = period_end(start, version.billing_months)
    subscription.cancel_at_period_end = False
    subscription.canceled_at = None
    ensure_period(
        db,
        subscription,
        start,
        version.billing_months,
        version.price_monthly,
    )
    db.flush()
    record_platform_event(
        db,
        actor,
        "subscription_renewed",
        subscription.id,
        payload.reason,
        {
            "company_id": str(company_id),
            "starts_on": str(start),
            "ends_on": str(subscription.ends_on),
        },
        entity_type="subscription",
    )
    db.commit()
    return subscription_summary(db, company_id)


@router.post("/companies/{company_id}/subscription/cancel")
def cancel_company_subscription(
    company_id: UUID,
    payload: SubscriptionCancel,
    context: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    actor = authorize_change(db, context)
    company_or_404(db, company_id)
    subscription = subscription_or_404(db, company_id)
    if subscription.status == "canceled":
        raise HTTPException(
            409,
            detail={
                "code": "subscription_already_canceled",
                "message": "La suscripción ya está cancelada.",
            },
        )
    today = date.today()
    subscription.canceled_at = now_utc()
    subscription.auto_renew = False
    if payload.immediate:
        subscription.status = "canceled"
        subscription.cancel_at_period_end = False
        subscription.ends_on = min(subscription.ends_on, today)
        period = current_period(db, subscription.id)
        if period is not None:
            period.ends_on = max(period.starts_on, min(period.ends_on, today))
            period.status = "canceled"
    else:
        subscription.cancel_at_period_end = True
    db.flush()
    record_platform_event(
        db,
        actor,
        "subscription_canceled",
        subscription.id,
        payload.reason,
        {
            "company_id": str(company_id),
            "immediate": payload.immediate,
            "ends_on": str(subscription.ends_on),
        },
        entity_type="subscription",
    )
    db.commit()
    return subscription_summary(db, company_id)
