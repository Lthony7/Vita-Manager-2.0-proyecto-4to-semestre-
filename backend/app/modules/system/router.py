import logging
from pathlib import Path

from alembic.config import Config
from alembic.script import ScriptDirectory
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
        config = Config()
        config.set_main_option(
            "script_location", str(Path(__file__).resolve().parents[2] / "db" / "migrations")
        )
        expected = ScriptDirectory.from_config(config).get_current_head()
        actual = set(db.execute(text("SELECT version_num FROM alembic_version")).scalars())
        if actual != {expected}:
            raise HTTPException(
                status_code=503,
                detail={
                    "code": "schema_outdated",
                    "message": "El esquema requiere actualización.",
                },
            )
    except (SQLAlchemyError, RuntimeError) as exc:
        driver_error = getattr(exc, "orig", exc)
        sqlstate = getattr(driver_error, "sqlstate", None) or "unavailable"
        message = str(driver_error).casefold()
        if sqlstate == "28P01" or "password authentication failed" in message:
            failure_reason = "authentication_rejected"
        elif sqlstate == "3D000" or "database does not exist" in message:
            failure_reason = "database_not_found"
        elif any(
            phrase in message
            for phrase in (
                "could not translate host name",
                "name or service not known",
                "temporary failure in name resolution",
            )
        ):
            failure_reason = "dns_resolution_failed"
        elif any(phrase in message for phrase in ("timed out", "timeout expired")):
            failure_reason = "connection_timed_out"
        elif any(phrase in message for phrase in ("connection refused", "actively refused")):
            failure_reason = "connection_refused"
        elif "network is unreachable" in message or "no route to host" in message:
            failure_reason = "network_unreachable"
        else:
            failure_reason = "connection_failed"
        logger.warning(
            "Database readiness check failed: driver_error=%s sqlstate=%s reason=%s",
            type(driver_error).__name__,
            sqlstate,
            failure_reason,
        )
        raise HTTPException(
            status_code=503,
            detail={"code": "database_unavailable", "message": "Base de datos no disponible."},
        ) from exc
    return {"status": "ready", "database": "connected", "schema": "current"}
