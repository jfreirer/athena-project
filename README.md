# Athena

Plataforma web multiorganización para la gestión de proyectos de software con asistencia de inteligencia artificial basada en el histórico de la organización.

Athena permite gestionar proyectos, épicas, tareas, bugs y subtareas, registrar el tiempo dedicado y analizar el estado de cada proyecto. Además, un servicio de IA (RAG) indexa los documentos y el histórico de la organización para sugerir estimaciones, proponer resoluciones de bugs y ayudar a planificar proyectos nuevos.


## Arquitectura

| Componente | Ruta | Tecnología | Puerto local |
|---|---|---|---|
| `main-app` | [`apps/frontend/main-app`](./apps/frontend/main-app) | React 19, Vite, TanStack Router/Query, Tailwind 4, shadcn/ui | 5173 |
| `domain-api` | [`apps/backend/domain-api`](./apps/backend/domain-api) | FastAPI, SQLAlchemy asíncrono, Alembic (schema `core`) | 8000 |
| `rag-api` | [`apps/backend/rag-api`](./apps/backend/rag-api) | FastAPI, pgvector, Gemini API, worker de ingesta (schema `rag`) | 8001 |
| PostgreSQL + pgvector | [`infra/docker`](./infra/docker) | `pgvector/pgvector:pg18` | 54320 |
| Garage (S3) | [`infra/docker`](./infra/docker) | `dxflrs/garage` | 3900 (API), 3909 (web UI) |

## Estructura del repositorio

```text
apps/backend/domain-api   API de gestión (proyectos, tareas, usuarios, permisos)
apps/backend/rag-api      API de documentos, búsqueda semántica y funciones de IA
apps/frontend/main-app    Aplicación web (SPA)
infra/docker              Docker Compose para desarrollo local
infra/deploy              Despliegue en Azure y datos de ejemplo
data/                     Datos persistentes de los contenedores locales
```

## Configuración en local

### Requisitos

- [Docker](https://www.docker.com/) con Compose
- [uv](https://docs.astral.sh/uv/) y Python 3.14 o superior
- [Node.js](https://nodejs.org/) y [pnpm](https://pnpm.io/)
- Una clave de la [Gemini API](https://ai.google.dev/) de un plan de pago (`GOOGLE_API_KEY`), solo para las funciones de IA

### 1. Servicios de infraestructura

Desde la raíz del repositorio:

```bash
docker compose -f infra/docker/docker-compose.yml up -d
```

Levanta PostgreSQL (`localhost:54320`) y Garage (S3 en `localhost:3900`, con el bucket `athena-documents` creado al arrancar). La interfaz web de Garage está en <http://localhost:3909>. Los datos se guardan en `data/docker-postgres` y `data/docker-garage`.

### 2. Variables de entorno

Copia los ficheros de ejemplo. Sus valores ya apuntan a los servicios locales:

```bash
cp apps/backend/domain-api/.env.example apps/backend/domain-api/.env
cp apps/backend/rag-api/.env.example apps/backend/rag-api/.env
cp apps/frontend/main-app/.env.example apps/frontend/main-app/.env
```

Ten en cuenta que:

- `JWT_SECRET_KEY`, `JWT_ALGORITHM` e `INTERNAL_API_TOKEN` deben tener **el mismo valor** en `domain-api` y `rag-api`. Genera valores propios con `openssl rand -hex 32`.
- En `apps/backend/rag-api/.env`, rellena `GOOGLE_API_KEY` para generar embeddings y propuestas de IA.

### 3. Base de datos

Elige una de las dos opciones.

**Opción A: base vacía con migraciones.** Las migraciones de `rag` dependen de `core`, así que se aplican primero las de `domain-api`:

```bash
cd apps/backend/domain-api && uv sync && uv run alembic upgrade head
cd ../rag-api && uv sync && uv run alembic upgrade head
```

Después crea el primer usuario (superadministrador):

```bash
cd apps/backend/domain-api
uv run python -m app.scripts.create_user --email tu@correo.com --full-name "Tu Nombre" --superadmin
```

**Opción B: base con datos de ejemplo** (3 organizaciones, 36 usuarios, 27 proyectos). El esquema ya incluye las revisiones de Alembic, así que no hay que ejecutar las migraciones:

```bash
docker exec -i docker-athena-postgres-1 psql -U athenauser -d athenadb < infra/deploy/database/01_schema.sql
docker exec -i docker-athena-postgres-1 psql -U athenauser -d athenadb < infra/deploy/database/02_sample_data.sql
```

Todos los usuarios de ejemplo tienen la contraseña `tfguocjuliofr` y correos `@athenatfg.dev`. Opcionalmente, carga documentos de demo en Garage (requiere `uv sync` previo en `rag-api`):

```bash
uv run --project apps/backend/rag-api python infra/docker/seed_documents.py
```

### 4. Arrancar los servicios

En terminales distintas:

```bash
# domain-api (http://127.0.0.1:8000)
cd apps/backend/domain-api
uv run python -m app.run

# rag-api (http://127.0.0.1:8001)
cd apps/backend/rag-api
uv run python -m app.run

# worker de rag-api: ingesta de documentos, sincronización del índice y propuestas de IA
cd apps/backend/rag-api
uv run python -m app.worker

# frontend (http://localhost:5173)
cd apps/frontend/main-app
pnpm install
pnpm dev
```

Abre <http://localhost:5173> e inicia sesión.

### Tests y calidad

```bash
cd apps/backend/domain-api && uv run pytest
cd apps/backend/rag-api && uv run pytest     # requiere domain-api con `uv sync` hecho
cd apps/frontend/main-app && pnpm lint && pnpm build
```

Los tests del backend crean y borran una base de datos temporal. Los de rag-api sobre S3 se omiten si Garage no está levantado.

## shadcn/ui

Preset de shadcn usado en el frontend:

```bash
cd apps/frontend/main-app
pnpm dlx shadcn@latest apply --preset b2CiUuvGS
```
