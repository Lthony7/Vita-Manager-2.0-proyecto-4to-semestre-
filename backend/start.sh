#!/bin/sh
# Script de inicio para Render
# Ejecuta migraciones (si fallan, continúa) y luego inicia uvicorn

set -e

echo "=== Iniciando backend TraceFlow ==="

# Ejecutir migraciones de Alembic (no fallar si hay error de revisión)
echo "Ejecutiendo migraciones de base de datos..."
alembic upgrade head 2>&1 || echo "Advertencia: Algunas migraciones no se aplicaron, continuando..."

# Iniciar el servidor uvicorn
echo "Iniciando servidor en puerto ${PORT:-8000}..."
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
