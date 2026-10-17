# Plan: entidades del módulo RAG

> Estado: **aprobado, pendiente de implementar** · Servicio: `apps/backend/rag-api` · Schema: `rag`

## Objetivo
Dar a un agente de IA, disponible en cualquier pantalla, acceso al conocimiento de cada organización para responder preguntas y ejecutar funciones agénticas. Ese conocimiento viene de dos fuentes:
1. **Documentos subidos**, que pertenecen solo a una organización (y opcionalmente a un proyecto o tarea).
2. **Datos de dominio del schema `core`**: proyectos, tareas, bugs, comentarios e historial.

## Cómo accede el agente a cada tipo de información
| Tipo de pregunta | Ejemplo | Mecanismo |
|---|---|---|
| Estructurada: filtros, recuentos, estado, fechas, horas | "¿Cuántos bugs urgentes tiene abiertos Ana?" | **Herramientas** que llaman a `domain-api` con el token del usuario y reutilizan sus permisos |
| Semántica sobre texto libre | "¿Hemos tenido algún bug parecido a este?", "¿Qué dice la política de vacaciones?" | **RAG**: búsqueda vectorial en el índice unificado `rag.chunks` |
| Acciones | "Crea una subtarea y asígnamela" | **Herramientas** de escritura que llaman a `domain-api` |

No se usará Text-to-SQL sobre `core`: no hay RLS y una consulta generada podría leer datos de otra organización.

## Decisiones
| Tema | Decisión |
|---|---|
| Ubicación | `rag-api`, con su propio Alembic, en el schema `rag` (misma BD que `core`) |
| Integridad | FKs reales entre schemas hacia `core.organizations/projects/tasks/comments/users` |
| Alcances de documento | `organization` \| `project` \| `task` (no cambia una vez creado; se copia a fragmentos y vectores) |
| Permisos | Heredados del alcance. Contenido de organización: todos los miembros. De proyecto o tarea: miembros del proyecto y admins de la organización. No hay tabla de permisos (ACL) |
| Filtro en búsqueda | `organization_id = :org AND (project_id IS NULL OR project_id = ANY(:proyectos_accesibles))` |
| Índice | **Unificado**: documentos y entidades de `core` comparten `rag.chunks` y `rag.chunk_embeddings`, distinguidos por `source_type` |
| Qué se indexa de `core` | Proyectos (nombre y descripción), tareas (título y descripción) con datos de bug (`steps_to_reproduce`, `environment`, `affected_version`), comentarios e historial (`task_events`) |
| Historial | **Un fragmento por tarea**: texto legible generado a partir de sus eventos y regenerado cuando llegan eventos nuevos. Las preguntas concretas las responde la herramienta `get_task_history` |
| Sincronización con `core` | **Polling** desde `rag-api` por `updated_at` / `event_id`, más `content_hash`. Los borrados se resuelven por FK CASCADE. Consistencia eventual; `domain-api` no necesita cambios |
| Modelo de embeddings | `gemini-embedding-001`, recortado a 768 dimensiones (`output_dimensionality=768`) y normalizado antes de guardarlo. Ver sección [Embeddings](#embeddings-gemini-embedding-001) |
| Proveedor | Gemini API (AI Studio) con **plan de pago**. No se usa Ollama |
| Vectores | Tabla aparte, `vector(768)`, con columna `embedding_model` (`gemini-embedding-001@768`) |
| Ficheros | La BD solo guarda la referencia (`storage_key`, checksum, mime, tamaño). Almacenamiento compatible con S3: **Garage** en desarrollo, **servicio gestionado** en producción, disco local en tests. Subida a través de `rag-api`. Ver [storage-plan.md](./storage-plan.md) |
| Acceso | El frontend llama **directamente a `rag-api`**, que valida el mismo JWT que `domain-api` y replica sus permisos. `rag-api` lee datos de negocio de `domain-api` por endpoints internos; `domain-api` nunca llama a `rag-api`. Ver [rag-api-access-plan.md](./rag-api-access-plan.md) |
| Carpetas | Jerárquicas por organización, solo para documentos de organización o proyecto |
| Reindexado de documentos | Al indexar una versión nueva se **borran los fragmentos y vectores de la anterior**. El historial de versiones y sus ficheros se conservan |
| Búsqueda híbrida | **Aplazada**. `search_vector tsvector` + GIN se añadirá en una migración posterior |
| Cola de trabajos | En Postgres (`SELECT … FOR UPDATE SKIP LOCKED`); no hay broker |

## Convenciones (las mismas que en domain-api)
- La clave primaria lleva el nombre de la entidad (`document_id`) y se genera con `uuidv7()`.
- Los enums se guardan como `VARCHAR(20)` + CHECK (`native_enum=False`), con `StrEnum` en Python.
- Nombres de restricciones e índices: `fk_<tabla>_*`, `uq_<tabla>_*`, `ck_<tabla>_*`, `ix_rag_<tabla>_*`.
- Las FKs compuestas incluyen `organization_id` para que la BD impida mezclar datos de distintas organizaciones.
- No hay borrado lógico. Los borrados físicos se apoyan en CASCADE/RESTRICT.
- `created_at` / `updated_at` son `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP`. Las tablas en las que solo se inserta tienen únicamente `created_at`.
- Columnas de auditoría `created_by` / `updated_by` → `core.users`, con `ON DELETE RESTRICT`.

## Entidades

### 1. `rag.folders`: Folder
- `folder_id`, `organization_id`, `project_id?`, `parent_id?`, `name` VARCHAR(255), `created_by`, `updated_by`, timestamps
- FK `(project_id, organization_id)` → `core.projects`, CASCADE
- FK `(parent_id, organization_id)` → `rag.folders`, RESTRICT
- `uq (folder_id, organization_id)` (destino de otras FKs)
- Índice único `(organization_id, project_id, parent_id, lower(name)) NULLS NOT DISTINCT`
- `ck_folders_not_own_parent`: `parent_id <> folder_id`

### 2. `rag.documents`: Document
- `document_id`, `organization_id`, `scope`, `project_id?`, `task_id?`, `folder_id?`, `title` VARCHAR(255), `description?` Text, `current_version_id?`, `indexed_version_id?`, `created_by`, `updated_by`, timestamps
- `ck_documents_scope`:
  - `organization`: `project_id` y `task_id` NULL
  - `project`: `project_id` NOT NULL y `task_id` NULL
  - `task`: `project_id` y `task_id` NOT NULL
- `ck_documents_task_folder`: si el alcance es `task`, `folder_id` es NULL
- FKs:
  - `(project_id, organization_id)` → `core.projects`, CASCADE
  - `(task_id, project_id)` → `core.tasks` (`uq_tasks_task_project`), CASCADE
  - `(folder_id, organization_id)` → `rag.folders`, RESTRICT
  - `(current_version_id, document_id)` y `(indexed_version_id, document_id)` → `rag.document_versions` (`use_alter`, porque las dos tablas se referencian entre sí)
- `uq (document_id, organization_id)`
- Índices: `(organization_id, scope)`, `(project_id)`, `(task_id)`, `(folder_id)`
- El servicio comprueba que el `project_id` de la carpeta coincida con el del documento (una FK compuesta no puede comprobarlo cuando hay columnas nulas).

### 3. `rag.document_versions`: DocumentVersion
- `document_version_id`, `organization_id`, `document_id`, `version_number` (>0), `storage_key` VARCHAR(1024), `original_filename` VARCHAR(255), `mime_type` VARCHAR(255), `size_bytes` BIGINT (≥0), `checksum_sha256` CHAR(64), `status` (`pending|processing|indexed|failed`), `processing_config` JSONB (tamaño de fragmento, solapamiento, modelo, parser), `indexed_at?`, `created_by`, timestamps
- FK `(document_id, organization_id)` → `rag.documents`, CASCADE
- `uq (document_id, version_number)`, `uq (document_version_id, document_id)`, `uq (document_version_id, organization_id)`
- Ciclo de vida: cuando una versión nueva se indexa bien, en la misma transacción se borran los fragmentos de la versión anterior y se actualiza `documents.indexed_version_id`.

### 4. `rag.chunks`: Chunk (índice unificado)
Fragmento de texto de cualquier origen: documento subido o entidad de `core`.

- `chunk_id`, `organization_id`, `source_type` (`document | project | task | comment | task_history`)
- Referencias al origen (todas opcionales; el CHECK fija cuáles van rellenas):
  - `document_id?`, `document_version_id?`
  - `project_id?`, `task_id?`, `comment_id?`
- `source_key` UUID: **columna generada** con el id del origen (`COALESCE(document_version_id, comment_id, task_id, project_id)` según `source_type`)
- `chunk_index` (≥0), `content` Text, `token_count` (≥0), `content_hash` CHAR(64), `metadata` JSONB (página, encabezados, offsets, clave de tarea `ATH-123`, tipo de tarea…), `created_at`
- `ck_chunks_source`, columnas obligatorias por origen:
  - `document`: `document_id` y `document_version_id`; `project_id`/`task_id` copiados del alcance del documento; `comment_id` NULL
  - `project`: `project_id`; sin `task_id`, `comment_id` ni documento
  - `task` y `task_history`: `project_id` y `task_id`; sin `comment_id` ni documento
  - `comment`: `project_id` y `comment_id` (`task_id` opcional, copiado del comentario); sin documento
- `ck_chunks_content`: `length(content) > 0` (no se guardan fragmentos vacíos)
- FKs (todas CASCADE):
  - `(document_version_id, document_id)` → `rag.document_versions`
  - `(project_id, organization_id)` → `core.projects`
  - `(task_id, project_id)` → `core.tasks` (`uq_tasks_task_project`)
  - `(comment_id, organization_id)` → `core.comments` (**requiere añadir** `uq_comments_comment_organization` en domain-api; hoy no existe)
- `uq (source_type, source_key, chunk_index)`, `uq (chunk_id, organization_id)`
- Índices: `(organization_id, project_id)`, `(document_id)`, `(task_id)`, `(comment_id)`
- El alcance efectivo para permisos se deduce de `project_id` (NULL = contenido de organización). Las entidades de `core` siempre tienen proyecto.

### 5. `rag.chunk_embeddings`: Embedding
- `embedding_id`, `chunk_id`, `organization_id`, `source_type`, `project_id?`, `task_id?`, `document_id?`, `comment_id?` (copiados del fragmento para filtrar dentro del mismo escaneo del índice HNSW), `embedding_model` VARCHAR(100), `embedding` `vector(768)`, `created_at`
- FK `(chunk_id, organization_id)` → `rag.chunks`, CASCADE
- `uq (chunk_id, embedding_model)`: permite volver a generar los vectores con otro modelo sin tocar los fragmentos
- Índice HNSW `vector_cosine_ops`, más B-tree `(organization_id, project_id)` y `(organization_id, source_type)`
- Si llegan a convivir dos modelos: índices HNSW parciales `WHERE embedding_model = '…'`
- Permite filtrar por tipo de origen, por ejemplo "solo documentos" o "solo bugs" (con `metadata` del fragmento).

### 6. `rag.ingestion_jobs`: IngestionJob
- `ingestion_job_id`, `organization_id`, `source_type`, `kind` (`ingest|reembed|sync`)
- Referencias al origen: `document_id?`, `document_version_id?`, `project_id?`, `task_id?`, `comment_id?`, más `source_key` generada (igual que en `rag.chunks`)
- `status` (`pending|processing|succeeded|failed|cancelled`), `stage?` (`extracting|chunking|embedding`), `attempts` (≥0), `max_attempts` (por defecto 3), `run_after` (reintentos con espera creciente), `locked_at?`, `locked_by?`, `started_at?`, `finished_at?`, `last_error?` Text, `created_by?`, timestamps
- `ck_ingestion_jobs_source`: mismo criterio que `ck_chunks_source`
- FKs CASCADE equivalentes a las de `rag.chunks` (si el origen se borra, sus trabajos desaparecen)
- `ck_ingestion_jobs_attempts`: `attempts <= max_attempts`
- Índice parcial único `(source_type, source_key, kind) WHERE status IN ('pending','processing')`: solo un trabajo activo por origen
- Índice parcial `(run_after) WHERE status = 'pending'`: para que el worker encuentre los trabajos pendientes rápido

### 7. `rag.sync_cursors`: SyncCursor
- `source_type` (PK: `project | task | comment | task_history`), `last_seen_at` TIMESTAMPTZ, `last_seen_id` UUID, `updated_at`
- Sin `organization_id`: un único worker recorre todas las organizaciones.

## Sincronización con `core`
- **Detección de cambios** (polling periódico, ordenado por `(timestamp, id)` usando el cursor):
  - Proyectos: `projects.updated_at`.
  - Tareas: `GREATEST(tasks.updated_at, bug_details.updated_at)`.
  - Comentarios: `comments.updated_at` (cubre las ediciones, `edited_at`).
  - Historial: eventos con `event_id > last_seen_id` (uuidv7 es ordenable), agrupados por tarea para regenerar cada tarea afectada una sola vez.
- **Ventana de solapamiento:** en cada pasada se vuelven a revisar los últimos N minutos para recoger transacciones que confirmaron tarde con un timestamp anterior. El `content_hash` evita repetir embeddings.
- **Texto que se convierte en vector:** solo contenido estable. Ejemplos:
  - Tarea: `ATH-123 · bug · título\n\ndescripción\n\nPasos para reproducir: …\nEntorno: …`
  - Comentario: `Comentario en ATH-123 (título de la tarea)\n\ncuerpo`
  - Historial: `Historial de ATH-123: creada el …; estado cambiado de "Por hacer" a "En curso" el …; …`
  - Estado, responsable, prioridad y fechas no van en el vector: se obtienen de `core` al consultar, para que no se queden desactualizados.
- **Solo se vuelve a generar el vector si cambia el texto:** se compara el `content_hash` del texto generado con el guardado. Cambiar el estado de una tarea no cuesta embeddings (salvo el fragmento de historial).
- **Borrados:** los resuelve el CASCADE de las FKs, sin lógica de sincronización.
- **Texto vacío:** si una tarea, comentario o proyecto queda sin texto útil, se borran sus fragmentos.
- **Carga inicial (backfill):** un trabajo por organización que recorre `core` con los cursores a cero.

## Embeddings: `gemini-embedding-001`
- **Proveedor:** Gemini API (AI Studio) con API key (`GOOGLE_API_KEY`) y **plan de pago**. En el plan gratuito Google puede usar los datos enviados, que aquí son documentos de las organizaciones y datos de `core`.
- **Dimensión:** el modelo genera 3072 dimensiones y permite recortarlas (MRL). Se usa `output_dimensionality=768`: se pierde muy poca calidad y el índice HNSW ocupa menos. La columna sigue siendo `vector(768)`.
- **Normalización:** al recortar a 768 los vectores no vienen normalizados. Se dividen por su longitud (norma L2) antes de guardarlos. El índice usa `vector_cosine_ops`.
- **Tipo de tarea (`task_type`):**
  - Fragmentos que se indexan: `RETRIEVAL_DOCUMENT`, con `title` (título del documento, o `ATH-123 · título` en tareas, comentarios e historial; nombre en proyectos).
  - Preguntas del usuario: `RETRIEVAL_QUERY`. El retriever debe usarlo siempre; mezclar tipos empeora los resultados.
- **Identificador guardado en `embedding_model`:** `gemini-embedding-001@768`. Incluye todo lo que cambia el vector, para que un cambio de modelo o de dimensión dé otro valor y nunca se comparen vectores incompatibles.
- **Tamaño de los fragmentos:** el modelo admite como mucho unos 2048 tokens por texto. Fragmentos de unos 500–800 tokens con solapamiento. `processing_config` registra modelo, dimensión, `task_type` y parámetros de troceado.
- **Lotes y reintentos:** el worker envía los textos en lotes. Ante 429 o 5xx se reintenta con espera creciente (`run_after` y `attempts` de `ingestion_jobs`). El tamaño del lote es configurable porque los límites dependen del plan contratado.
- **Por confirmar en la documentación de Google antes de implementar:** límite exacto de textos por lote y de tokens por texto. No se dejan fijos en el código.

## Herramientas del agente (se diseñarán en un plan aparte)
- Consulta: `search_knowledge` (RAG sobre `rag.chunks`), `search_tasks`, `get_task`, `get_task_history`, `list_projects`, `time_summary`.
- Acciones: las que se definan más adelante, siempre a través de `domain-api`.
- Todas se ejecutan con el token del usuario y el `X-Organization-Id` activo.

## Planes relacionados
- [Autenticación de rag-api y comunicación entre servicios](./rag-api-access-plan.md): requisito previo de cualquier endpoint público de `rag-api`.
- [Almacenamiento de documentos](./storage-plan.md): Garage en desarrollo, S3 gestionado en producción, subida y descarga a través de `rag-api`.

## Casos de uso que dependen de este plan
- [Sugerencia de estimación de una tarea](./estimate-suggestion-plan.md): botón "Sugerir" en el campo "Estimación" que propone un valor a partir de tareas parecidas terminadas y sus horas reales. Usa los fragmentos de tareas de `rag.chunks` (con `task_type` en `metadata`). El frontend llama a `rag-api`, que obtiene las horas reales de `domain-api` por un endpoint interno.
- [Planificación de un proyecto nuevo](./project-planning-plan.md): al crear un proyecto, un agente busca proyectos parecidos a partir de su descripción y propone épicas y tareas con estimaciones y referencias, que el usuario revisa antes de crearlas. Añade la entidad `rag.project_plan_drafts`.
- [Propuestas de resolución de un bug](./bug-resolution-plan.md): en un bug sin resolver, un agente busca bugs parecidos ya resueltos y redacta propuestas de resolución con citas, que se guardan en `rag` y se pueden valorar. Las propuestas **no se publican como comentarios** del bug, para que nunca entren en el índice ni en el contexto de futuras propuestas. Añade campos de resolución en `core.bug_details` y las entidades `rag.bug_resolution_suggestions` y `rag.bug_resolution_feedback`.

## Pasos de implementación (`apps/backend/rag-api`, salvo que se indique)
1. `pyproject.toml`:
   - Añadir `asyncpg` y `pgvector` como dependencias directas, y `pytest`, `pytest-asyncio` y `httpx` como dependencias de desarrollo.
   - Quitar `langchain-ollama`.
   - Comprobar que la versión de `langchain-google-genai` permite indicar `task_type`, `titles` y `output_dimensionality`. Si no, llamar directamente al SDK `google-genai`.
2. `app/core/database.py`: corregir el import (`from config` → `from app.core.config`) y añadir `Base(DeclarativeBase)`.
3. `app/core/models.py`: `OrganizationScopedMixin` y `audit_user_column`, igual que en domain-api.
4. `app/core/external_tables.py`: definiciones mínimas de `Table` para `core.organizations/projects/tasks/comments/users/memberships/project_members`, solo con las columnas que usan las FKs y la autenticación (no forman parte de las migraciones).
5. **domain-api:** migración que añade `uq_comments_comment_organization (comment_id, organization_id)` en `core.comments`, destino de la FK compuesta desde `rag.chunks`.
6. Modelos:
   - `app/modules/documents/models.py`: Folder, Document, DocumentVersion
   - `app/modules/indexing/models.py`: Chunk, ChunkEmbedding, IngestionJob, SyncCursor
   - `app/models.py`: registro de todos los modelos para Alembic
7. Alembic: `alembic.ini`, `alembic/script.py.mako` y `alembic/env.py` (asíncrono) con:
   - `version_table_schema="rag"`, para no chocar con `alembic_version` de domain-api
   - `include_schemas=True` + `include_name`/`include_object`, para procesar solo el schema `rag`
8. Primera migración: `CREATE EXTENSION IF NOT EXISTS vector`, `CREATE SCHEMA IF NOT EXISTS rag`, las 7 tablas con sus índices y CHECKs de origen, un `downgrade` completo y un docstring explicativo. **Requisito:** `core` debe estar migrado hasta la migración del paso 5.
9. Config (`config.py` y `.env.example`): `google_api_key`, `embedding_model="gemini-embedding-001"`, `embedding_dimensions=768` (al arrancar se comprueba que coincide con la columna), `embedding_batch_size`, `embedding_max_input_tokens`, `sync_interval_seconds`, `sync_overlap_minutes`. La configuración de almacenamiento está en [storage-plan.md](./storage-plan.md) y la de autenticación en [rag-api-access-plan.md](./rag-api-access-plan.md).
10. Autenticación de `rag-api` y endpoints internos de `domain-api`: ver [rag-api-access-plan.md](./rag-api-access-plan.md).
11. Almacenamiento (Garage en Docker, `StorageBackend`, subida y descarga): ver [storage-plan.md](./storage-plan.md).
12. Plantillas de texto por tipo de origen: `app/modules/indexing/renderers.py`.
13. Worker de polling y de ingesta (fase posterior a las entidades).
14. Opcional: añadir el schema `rag` a `scripts/database/schema_db.sql` y a los diagramas de `docs/design/` (relacional y arquitectura; `docs/er_diagram.drawio` ya no existe).

## Verificación
- `uv run alembic upgrade head`, luego `downgrade base` y otra vez `upgrade head`, contra la BD de Docker (`infra/docker/docker-compose.yml`).
- `uv run alembic check` no debe detectar diferencias (y no debe tocar `core`).
- Comprobaciones manuales:
  - Los CHECK de alcance y de origen rechazan combinaciones inválidas.
  - Borrar una tarea, comentario o proyecto desde domain-api borra sus documentos, fragmentos y vectores en cascada.
  - Borrar una organización con documentos queda bloqueado (RESTRICT).
  - `EXPLAIN` de una consulta k-NN filtrada usa el índice HNSW.

## Riesgos y pendientes
- **Ficheros huérfanos:** el CASCADE desde `core` borra las filas pero no los ficheros. Los elimina el recolector descrito en [storage-plan.md](./storage-plan.md).
- **langchain-postgres:** su `PGVector` crea tablas `langchain_pg_*` propias y no encaja con este modelo. Se usará un retriever propio (SQL sobre `rag.chunk_embeddings`), envuelto como `BaseRetriever`.
- **`updated_at` solo lo actualiza el ORM** (`onupdate=func.now()`). Un `UPDATE` con SQL directo o un script de datos no lo cambia y ese registro no se reindexaría. Opciones: trigger `set_updated_at` en `core` (desde las migraciones de domain-api) o un reindexado completo periódico.
- **Tareas que cambian de proyecto:** la FK `(task_id, project_id)` lo bloquearía. Si se permite, habrá que usar `ON UPDATE CASCADE` y sincronizar las columnas copiadas en fragmentos, vectores y trabajos.
- **Coste de la carga inicial:** estimar cuántas tareas y comentarios hay por organización antes de activarla.
- **Autenticación en rag-api:** resuelta en [rag-api-access-plan.md](./rag-api-access-plan.md). Mientras no esté implementada, `rag-api` no debe exponer endpoints públicos (hoy expone `GET /organizations` sin autenticación; se elimina).
- **Privacidad de Gemini:** el despliegue debe usar la Gemini API con plan de pago; con el gratuito, Google puede usar los datos enviados.
- **Cuotas de Gemini:** la carga inicial puede chocar con los límites de peticiones por minuto. El tamaño de lote y los reintentos deben poder ajustarse sin desplegar código.
- **Cambio de modelo o dimensión:** obliga a regenerar todos los vectores (trabajos `reembed`). Si la dimensión cambia, además hace falta una migración de la columna.
- **Búsqueda híbrida:** aplazada (`search_vector` + GIN en `rag.chunks`).
- **Orden de migraciones:** las de `rag` dependen de `core`. Hay que documentarlo en `apps/backend/rag-api/README.md` y en el arranque de dev y CI.
