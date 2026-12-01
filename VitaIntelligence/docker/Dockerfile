FROM python:3.12-slim

WORKDIR /app

# Instalar dependencias del sistema
RUN apt-get update && apt-get install -y \
    gcc \
    git \
    && rm -rf /var/lib/apt/lists/*

# Copiar requisitos e instalar
COPY pyproject.toml poetry.lock* ./
RUN pip install --no-cache-dir poetry
RUN poetry install --no-interaction --no-ansi

# Copiar código fuente
COPY . .

# Variables de entorno por defecto
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Puerto de la API
EXPOSE 8000

# Comando de entrada
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]