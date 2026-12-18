import logging
import time
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import register_error_handlers
from app.core.logging import configure_logging

configure_logging()
logger = logging.getLogger(__name__)
settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    description="API multiempresa para TraceFlow, plataforma de gestión y trazabilidad comercial.",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)
# CORS must be added BEFORE including routers so error responses also get CORS headers.
allowed_origins = settings.cors_origins or [
    "https://vita-manager-web.onrender.com",
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-Request-ID", "Idempotency-Key"],
    expose_headers=["X-Request-ID"],
)

register_error_handlers(app)
app.include_router(api_router)


@app.middleware("http")
async def log_request(request: Request, call_next: RequestResponseEndpoint) -> Response:
    started = time.perf_counter()
    request.state.request_id = uuid4().hex
    try:
        response = await call_next(request)
    except Exception as exc:
        # Do not let server exception logging serialize SQL parameters or submitted secrets.
        logger.error(
            "unhandled_error request_id=%s type=%s", request.state.request_id, type(exc).__name__
        )
        response = JSONResponse(
            status_code=500,
            content={
                "error": {
                    "code": "internal_error",
                    "message": "Ocurrió un error interno.",
                }
            },
        )
    elapsed_ms = (time.perf_counter() - started) * 1000
    logger.info(
        "http_request method=%s path=%s status=%s duration_ms=%.1f request_id=%s",
        request.method,
        getattr(request.scope.get("route"), "path", "unmatched"),
        response.status_code,
        elapsed_ms,
        request.state.request_id,
    )
    response.headers["X-Request-ID"] = request.state.request_id
    return response


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/", include_in_schema=False)
def root() -> dict[str, str]:
    return {"name": get_settings().app_name, "docs": "/docs"}
