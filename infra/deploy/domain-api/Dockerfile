# domain-api para Athena en producción. Multi-stage: el venv se construye en un
# stage intermedio con uv y la imagen final solo lleva el código y las dependencias
# (sin tests ni uv). Container Apps solo ejecuta linux/amd64 y el build por defecto
# en macOS Apple Silicon sería arm64: el ARG intermedio fija la plataforma y evita
# el warning FromPlatformFlagConstDisallowed.
#
# El contexto de build son las fuentes de domain-api (desde la raíz del repo):
#   docker buildx build -f infra/deploy/domain-api/Dockerfile apps/backend/domain-api
ARG TARGET_ARCH=linux/amd64

FROM --platform=$TARGET_ARCH python:3.14-slim AS build

# uv es el gestor de dependencias del proyecto (uv.lock)
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Primero el manifiesto y el lock para aprovechar la caché: si no cambian,
# las dependencias no vuelven a resolverse
COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev --no-install-project

# Después el resto de código (el paquete app/ y las migraciones)
COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

ENV PATH="/app/.venv/bin:$PATH"

# --- Imagen final -------------------------------------------------------------

FROM --platform=$TARGET_ARCH python:3.14-slim

WORKDIR /app

# Solo el código y el venv construido; nada de toolchain de build
COPY --from=build /app /app

ENV PATH="/app/.venv/bin:$PATH"

RUN useradd -m athena
USER athena

EXPOSE 8000

# Sin reload: run.py fuerza reload=True y no es la entrada de producción.
# El puerto viene de DOMAIN_API_PORT en el deploy, pero uvicorn escucha
# directamente en 8000 (el target port de la Container App es el que manda).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
