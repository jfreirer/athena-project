# rag-api para Athena en producción. Mismo patrón que domain-api (multi-stage con
# uv); esta única imagen sirve tanto para la API (uvicorn app.main:app) como para
# el worker (python -m app.worker, command override en la Container App).
#
# El contexto de build son las fuentes de rag-api (desde la raíz del repo):
#   docker buildx build -f infra/deploy/rag-api/Dockerfile apps/backend/rag-api
ARG TARGET_ARCH=linux/amd64

FROM --platform=$TARGET_ARCH python:3.14-slim AS build

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

COPY pyproject.toml uv.lock ./

RUN uv sync --frozen --no-dev --no-install-project

COPY alembic.ini ./
COPY alembic ./alembic
COPY app ./app

ENV PATH="/app/.venv/bin:$PATH"

# --- Imagen final -------------------------------------------------------------

FROM --platform=$TARGET_ARCH python:3.14-slim

WORKDIR /app

COPY --from=build /app /app

ENV PATH="/app/.venv/bin:$PATH"

RUN useradd -m athena
USER athena

EXPOSE 8001

# La API de rag-api; el worker arranca con otro command (python -m app.worker)
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
