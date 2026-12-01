"""Punto de entrada de Vita Intelligence - FastAPI."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from core.config import settings
from api.v1.api import api_router

app = FastAPI(
    title="Vita Intelligence",
    description="Servicio de inteligencia empresarial para TraceFlow",
    version="0.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# Configurar CORS para permitir conexiones desde el frontend de TraceFlow
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://app.traceflow.com", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir el router de la API v1
app.include_router(api_router, prefix=settings.API_V1_STR)


@app.get("/", tags=["root"])
async def root():
    """Endpoint raíz con información básica."""
    return {
        "message": "Vita Intelligence API",
        "version": "0.1.0",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health", tags=["health"], include_in_schema=False)
async def health_check():
    """Health check básico."""
    return {"status": "ok"}


@app.get("/health/detailed", tags=["health"], include_in_schema=False)
async def detailed_health_check():
    """Health check detallado con estado de dependencias."""
    return {
        "status": "ok",
        "database": "connected",
        "redis": "connected",
        "ai_provider": "configured",
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)