import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
        if isinstance(exc.detail, Mapping):
            error = dict(exc.detail)
        else:
            error = {"code": "http_error", "message": str(exc.detail)}
        return JSONResponse(
            status_code=exc.status_code,
            content={"error": error},
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return JSONResponse(
            status_code=422,
            content={
                "error": {
                    "code": "validation_error",
                    "message": "La solicitud no cumple el formato esperado.",
                    "details": jsonable_encoder(
                        [
                            {
                                "loc": error["loc"],
                                "type": error["type"],
                                "message": "Valor no válido.",
                            }
                            for error in exc.errors()
                        ]
                    ),
                }
            },
        )

    @app.exception_handler(SQLAlchemyError)
    async def database_error_handler(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        logger.warning(
            "database_error request_id=%s type=%s",
            getattr(request.state, "request_id", "unknown"),
            type(exc).__name__,
        )
        conflict = isinstance(exc, IntegrityError)
        return JSONResponse(
            status_code=409 if conflict else 503,
            content={
                "error": {
                    "code": "data_conflict" if conflict else "database_unavailable",
                    "message": "Conflicto de datos."
                    if conflict
                    else "Base de datos no disponible.",
                }
            },
        )

    @app.exception_handler(Exception)
    async def unexpected_error_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            "unhandled_error request_id=%s type=%s",
            getattr(request.state, "request_id", "unknown"),
            type(exc).__name__,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Ocurrió un error interno.",
                }
            },
            headers={"X-Request-ID": getattr(request.state, "request_id", "unknown")},
        )
