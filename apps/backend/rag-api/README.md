# rag-api

Servicio de documentos, búsqueda semántica (RAG) y funcionalidades de IA de Athena. Diseño e implementación documentados en [`docs/memoria/memoria.md`](../../../docs/memoria/memoria.md) (apartado 4.7).

## Base de datos

rag-api comparte la base de datos con domain-api, pero solo es dueño del schema **`rag`**:

- Tiene su **propia cadena de migraciones** (Alembic), con la tabla de versiones en `rag.alembic_version`.
- Sus tablas tienen FKs reales a `core` (organizaciones, usuarios, proyectos, tareas, comentarios). Las tablas de `core` que usa están declaradas, sin migrarse, en `app/core/external_tables.py`.
- Necesita la extensión **pgvector** (la imagen `pgvector/pgvector:pg18` de `infra/docker` ya la incluye; la migración la crea si no existe).

### Orden de las migraciones

Las migraciones de `rag` dependen de `core`: **primero domain-api, después rag-api**.

```bash
docker compose -f infra/docker/docker-compose.yml up -d

cd apps/backend/domain-api && uv run alembic upgrade head
cd ../rag-api && uv run alembic upgrade head
```

Para bajar `core` por debajo de la migración `f4dfa08be1ff` de domain-api, hay que bajar antes las de rag-api (`uv run alembic downgrade base`).

## Almacenamiento de ficheros

En desarrollo los documentos se guardan en **Garage** (S3 compatible), que arranca con el `docker-compose.yml` de `infra/docker` y crea solo la clave y el bucket `athena-documents`. Las credenciales de desarrollo están en `.env.example` (`S3_*`). Con `STORAGE_BACKEND=local` se usa el disco (`STORAGE_LOCAL_PATH`).

## Worker

Procesa la cola de ingesta (documentos subidos), sincroniza el índice con `core` por polling y borra los ficheros huérfanos:

```bash
uv run python -m app.worker            # hasta Ctrl+C
uv run python -m app.worker --once     # una sola pasada
uv run python -m app.worker --backfill # vuelve a leer todo core (p. ej. tras cambiar las plantillas)
```

Necesita `GOOGLE_API_KEY` (Gemini API, plan de pago) para generar los vectores y las propuestas de resolución de bugs (que también genera el worker). Se pueden ejecutar varios a la vez.

## Autenticación

rag-api no tiene login: valida los JWT que emite domain-api y aplica sus mismas reglas de permisos (`app/modules/auth/`). Por eso `JWT_SECRET_KEY` y `JWT_ALGORITHM` deben coincidir con los de domain-api, igual que `INTERNAL_API_TOKEN` (endpoints internos `/internal/*` de domain-api).

## Tests

```bash
uv sync
uv run pytest
```

Crean una base de datos temporal (`<DATABASE_URL>_rag_test`), la migran con las migraciones de domain-api (que debe estar en `../domain-api` con `uv sync` hecho) y después con las de rag-api, y la borran al terminar. Los tests de almacenamiento sobre S3 usan el Garage de `infra/docker` y se omiten si no está levantado.
