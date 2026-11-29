import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.db.session import get_db

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/system/health", tags=["Sistema"])


@router.get("/live")
def liveness() -> dict[str, str]:
    return {"status": "ok"}


@router.get("/ready")
def readiness(db: Session = Depends(get_db)) -> dict[str, str]:
    try:
        db.execute(text("SELECT 1"))
    except (SQLAlchemyError, RuntimeError) as exc:
        driver_error = getattr(exc, "orig", exc)
        sqlstate = getattr(driver_error, "sqlstate", None) or "unavailable"
        logger.warning(
            "Database readiness check failed: driver_error=%s sqlstate=%s",
            type(driver_error).__name__,
            sqlstate,
        )
        raise HTTPException(
            status_code=503,
            detail={"code": "database_unavailable", "message": "Base de datos no disponible."},
        ) from exc
    return {"status": "ready", "database": "connected"}
