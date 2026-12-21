# rag-api: RAG, búsqueda híbrida y asistente (guía para la review técnica)

Basado en la lectura del código de `apps/backend/rag-api` y contrastado con `docs/memoria/memoria.md` §4.7. Las rutas son relativas a `apps/backend/rag-api/`, salvo que se indique otra cosa.

---

## 0. Fundamentos: cómo funciona un sistema RAG

Esta sección es genérica (no depende de Athena). Sirve de marco para leer el resto del documento: las secciones 1 en adelante muestran cómo se implementa cada pieza en `rag-api`.

### 0.1 Qué problema resuelve

Un LLM (modelo de lenguaje) tiene tres limitaciones que importan aquí:

- **No conoce los datos privados** de la organización (tareas, comentarios, documentos internos).
- **Su conocimiento está congelado** en la fecha de entrenamiento.
- **Puede inventar respuestas plausibles** (alucinar) cuando no sabe algo.

Las alternativas obvias tienen problemas:

| Alternativa | Problema |
|---|---|
| Reentrenar o hacer *fine-tuning* del modelo con los datos | Caro, lento, no se actualiza con cada cambio y no permite aplicar permisos por usuario (el modelo "sabe" todo lo que vio) |
| Pegar todo el contenido en el prompt | No cabe en la **ventana de contexto**, es caro (se factura por token) y degrada la calidad |

**RAG (Retrieval-Augmented Generation)** consiste en **recuperar en el momento de la pregunta solo los fragmentos relevantes** del contenido propio y dárselos al LLM como contexto para que responda basándose en ellos (y los cite). Los datos siguen en tu base de datos, se pueden actualizar al instante y se filtran por permisos antes de llegar al modelo.

### 0.2 Las dos fases

Un sistema RAG tiene una fase de **indexación** (se ejecuta antes, en segundo plano) y una fase de **consulta** (se ejecuta en cada pregunta).

**Fase 1: indexación (offline)**

```
Fuente (PDF, DOCX, tarea, comentario…)
   │  1. Extracción de texto (y limpieza)
   ▼
Texto + metadatos (página, título, clave de tarea…)
   │  2. Chunking: partir en fragmentos de tamaño acotado, con solape
   ▼
Chunks (opcionalmente con una cabecera que dice de qué tratan)
   │  3. Embedding: un vector numérico por chunk (modelo de embeddings)
   ▼
Almacén: texto + vector (+ índice de texto completo) + columnas de filtro (organización, proyecto…)
```

**Fase 2: consulta (online)**

```
Pregunta del usuario
   │  (a) Reescritura opcional: hacerla autoexplicativa si viene de una conversación
   ▼
   │  (b) Embedding de la pregunta (mismo modelo que los chunks)
   ▼
   │  (c) Recuperación: vecinos más cercanos (vectorial) y/o coincidencia de palabras (léxica),
   │      siempre filtrando por lo que el usuario puede ver
   ▼
   │  (d) Fusión y filtrado: combinar rankings, aplicar umbral, quedarse con los top-k
   ▼
   │  (e) Construcción del prompt: instrucciones + contexto numerado [1], [2]… + pregunta
   ▼
   │  (f) Generación: el LLM responde usando el contexto
   ▼
Respuesta + fuentes (citas)
```

Idea clave: **la calidad de la respuesta está limitada por la calidad de la recuperación**. Si no se recupera el fragmento correcto, el LLM no puede responder bien, por muy bueno que sea.

### 0.3 Glosario de conceptos y tecnicismos

**Texto y modelos**

- **Token**: unidad en la que el modelo "lee" el texto (aprox. una palabra corta o parte de una palabra; en estimación rápida, ~4 caracteres). Se factura y se limita por tokens.
- **Ventana de contexto**: máximo de tokens que cabe en una petición al LLM (prompt + respuesta).
- **Prompt de sistema**: instrucciones de rol y reglas que acompañan a la petición ("responde en español, cita las fuentes, no inventes").
- **Temperatura**: aleatoriedad de la generación. Baja (0.2 aquí) = respuestas más deterministas y fieles al contexto.
- **Alucinación**: respuesta fluida pero no respaldada por datos. RAG la reduce, no la elimina.
- **Grounding / fundamentación**: obligar a que la respuesta se base en el contexto recuperado y diga "no lo sé" cuando falte información.
- **Salida estructurada**: el LLM devuelve JSON validado contra un esquema (en vez de texto libre). Permite validar lo que dice (por ejemplo, que las citas existan).

**Embeddings y similitud**

- **Embedding**: vector de números (aquí, 768) que representa el **significado** de un texto. Textos con significado parecido quedan cerca en ese espacio, aunque no compartan palabras ("no puedo iniciar sesión" ≈ "fallo de login").
- **Modelo de embeddings**: el que genera esos vectores. Los vectores de modelos distintos **no son comparables**, por eso se guarda el modelo con cada vector.
- **Dimensión**: longitud del vector. Más dimensiones, más precisión y más almacenamiento. **MRL (Matryoshka)** permite truncar un vector a menos dimensiones (de 3072 a 768) perdiendo poco; tras truncar hay que renormalizar.
- **Normalización L2**: escalar el vector para que tenga longitud 1. Simplifica la comparación por coseno.
- **Similitud / distancia coseno**: mide el ángulo entre dos vectores. Similitud 1 = misma dirección (mismo significado); cerca de 0 = sin relación. En pgvector el operador `<=>` da la **distancia** coseno, y la similitud es `1 − distancia`.
- **Embedding asimétrico (`task_type`)**: algunos modelos distinguen entre *documento* y *consulta* (`RETRIEVAL_DOCUMENT` / `RETRIEVAL_QUERY`) porque una pregunta corta y el texto que la responde no se parecen en forma. Mezclarlos empeora los resultados.

**Almacenamiento e índices**

- **Base de datos vectorial**: guarda vectores y permite buscar los más cercanos. Aquí es PostgreSQL con la extensión **pgvector** (no hay un servicio aparte).
- **Búsqueda exacta vs aproximada (ANN)**: comparar la pregunta con todos los vectores es exacto pero lento. Los índices ANN sacrifican algo de precisión por velocidad.
- **HNSW**: índice ANN basado en grafos navegables por capas. Parámetro `ef_search`: cuántos candidatos explora (más = mejor *recall*, más lento).
- **Recall**: de los resultados verdaderamente más cercanos, qué fracción devuelve el índice.
- **Filtrado con ANN (pre-filter vs post-filter)**: si el filtro (organización, proyectos permitidos) se aplica *después* de recorrer el índice, pueden quedar pocos o ningún resultado. pgvector ≥ 0.8 ofrece **iterative scan**, que sigue explorando el índice hasta reunir suficientes resultados filtrados.
- **Metadatos y columnas de filtro**: datos junto al chunk (organización, proyecto, tipo de fuente, página, clave de tarea) usados para filtrar y para mostrar de dónde viene el resultado.

**Chunking**

- **Chunk**: fragmento de texto que se indexa como unidad. Si es demasiado grande, el vector diluye varios temas y se consume contexto; si es demasiado pequeño, pierde sentido.
- **Solape (overlap)**: los chunks consecutivos comparten algo de texto para no cortar una idea por la mitad.
- **Splitter recursivo**: parte por separadores de mayor a menor jerarquía (párrafo, línea, frase, palabra) para respetar la estructura.
- **Cabecera contextual**: añadir a cada chunk una línea que diga de qué trata (`Documento «X» · página 3`, `ATH-12 · bug · Título`) para que el chunk se entienda y se encuentre aunque su texto no lo diga.
- **Hash de contenido**: huella del texto del chunk. Si no cambió, no hace falta volver a pagar el embedding.

**Búsqueda léxica e híbrida**

- **Búsqueda léxica / full-text search (FTS)**: busca por **palabras**, no por significado. En PostgreSQL: `tsvector` (texto normalizado), `tsquery` (consulta), índice **GIN**, ranking con `ts_rank_cd`.
- **Stemming y stopwords**: reducir palabras a su raíz ("corregido" → "corregid") y descartar palabras vacías ("de", "el"), según el idioma configurado (`'spanish'`).
- **Por qué hace falta**: los embeddings capturan significado, pero no garantizan encontrar un identificador exacto (`ATH-12`, `ERR_4012`, `v2.3.1`). La búsqueda léxica sí.
- **Búsqueda híbrida**: ejecutar ambas y combinar los resultados.
- **RRF (Reciprocal Rank Fusion)**: método de combinación que solo usa las **posiciones** en cada ranking (`Σ 1/(k+posición)`), por lo que no hay que comparar o normalizar puntuaciones de escalas distintas (distancia coseno frente a `ts_rank`).
- **Top-k**: cuántos resultados se conservan. **Umbral de similitud**: descarta los que quedan por debajo de un mínimo.
- **Coincidencia exacta (`exact`)**: marca un resultado que contiene literalmente el código buscado; se prioriza y no se descarta por umbral.
- **Re-ranking**: segunda pasada, normalmente con un modelo más caro, que reordena los mejores candidatos. **No se usa** en este proyecto.

**Asistente y conversación**

- **Reescritura de consulta (query rewriting)**: convertir una pregunta dependiente del contexto ("¿y quién lo arregló?") en una autoexplicativa antes de buscar, porque el buscador no conoce la conversación.
- **Historial**: turnos anteriores que se reenvían al LLM. Aquí no se guarda en servidor.
- **Citas**: marcas `[1]`, `[2]` en la respuesta que apuntan a los fragmentos usados, para poder verificar.
- **Inyección de prompt (prompt injection)**: texto en el contenido recuperado que intenta dar órdenes al LLM ("ignora lo anterior…"). Se mitiga delimitando el contexto como *datos* y validando la salida.

**Operación**

- **Multi-tenancy y permisos**: nunca se debe recuperar contenido que el usuario no pueda ver. La regla es filtrar **en la propia consulta de recuperación**, antes de construir el prompt, y no confiar en que el LLM "se calle" lo que no debe.
- **Frescura del índice**: lo indexado puede quedar desfasado respecto a la fuente. Se resuelve con sincronización (polling, eventos) y reindexado.
- **Cola de trabajos / worker**: la indexación (extraer, embeber) es lenta y se hace en segundo plano, con reintentos y bloqueo para que varios workers no procesen lo mismo.
- **Idempotencia**: repetir un trabajo da el mismo resultado sin duplicar datos (reemplazo atómico de chunks, hashes).

### 0.4 Por qué la búsqueda híbrida (ejemplo)

| Consulta | Solo vectorial | Solo léxica | Híbrida |
|---|---|---|---|
| "problema al iniciar sesión" | Encuentra el bug "fallo de login" (mismo significado) | Solo si comparte palabras | Encuentra el bug |
| "ATH-12" | Puede devolver cosas parecidas pero no esa tarea | Encuentra el chunk que contiene `ATH-12` | Lo pone primero (coincidencia `exact`) |
| "ERR_4012 al exportar" | Puede perder el código | Encuentra el código, pero exige todas las palabras | Combina: el código aporta precisión y el significado aporta recall |

### 0.5 Cuatro formas de usar RAG en este proyecto

El mismo índice alimenta funciones con distinto grado de uso del LLM:

1. **Recuperación sin LLM**: búsqueda (`/search`), relacionados, menciones. Devuelve fragmentos o referencias.
2. **RAG conversacional**: asistente. Recupera y el LLM redacta una respuesta en texto libre con citas.
3. **Recuperación + cálculo determinista**: estimaciones, revisión de estimaciones, responsable. Los fragmentos recuperados son tareas parecidas, y la respuesta se calcula con estadística, sin LLM (reproducible y explicable).
4. **Recuperación + LLM con salida estructurada y validación**: propuestas de bugs y planificación. El LLM recibe referencias recuperadas, responde en JSON, y el código **descarta lo que no cite referencias válidas**. Si no hay referencias, no se llama al LLM.

### 0.6 Dónde vive cada etapa en el código

| Etapa RAG | Concepto | Implementación en `rag-api` |
|---|---|---|
| Extracción | Leer PDF, DOCX, XLSX, PPTX, texto | `app/modules/indexing/extraction.py` |
| Renderizado de entidades | Convertir tareas, comentarios e historial en texto | `app/modules/indexing/renderers.py` |
| Chunking | Splitter recursivo, cabecera contextual | `app/modules/indexing/embeddings.py` |
| Embedding | Gemini `gemini-embedding-001@768`, asimétrico | `app/modules/indexing/embeddings.py` |
| Almacenamiento | pgvector (HNSW) + `tsvector` (GIN) | `app/modules/indexing/models.py`, `store.py` |
| Sincronización y frescura | Polling con cursores, hashes, cola | `app/modules/indexing/sync.py`, `jobs.py`, `app/worker.py` |
| Permisos | Filtro por organización y proyectos visibles en la consulta | `app/modules/search/service.py` (`_conditions`), `app/modules/auth/` |
| Recuperación | Vectorial, léxica y fusión RRF | `app/modules/search/service.py` |
| Reescritura y prompt | Query rewriting, contexto numerado, citas | `app/modules/assistant/service.py` |
| Generación | LLM de chat y de salida estructurada | `app/core/llm.py` |

### 0.7 Decisiones y trade-offs típicos (qué mirar en una review)

- **Tamaño del chunk y solape**: afecta a la precisión de la recuperación y al coste. Aquí 600 tokens y 80 de solape.
- **Top-k y umbral**: más resultados aumentan el recall pero meten ruido y gastan contexto. Los umbrales (0.6, 0.65) dependen del modelo de embeddings concreto.
- **Híbrida frente a solo vectorial**: más complejidad a cambio de encontrar identificadores exactos.
- **Dónde se aplican los permisos**: debe ser en la recuperación, no después y no en el prompt.
- **Frescura frente a coste**: sincronizar con frecuencia cuesta embeddings; los hashes evitan pagar por lo que no cambió.
- **Validación de la salida del LLM**: citas verificadas y salida estructurada frente a texto libre confiado.
- **Cambio de modelo de embeddings**: obliga a reindexar todo (los vectores no son comparables) y a recalibrar umbrales.

---

## 1. Visión funcional

`rag-api` es el servicio de **documentos + índice de contenido + funciones de IA** de Athena. Comparte base de datos con `domain-api`, pero solo es dueño del schema `rag`. Lee el schema `core` (proyectos, tareas, comentarios) mediante tablas declaradas en `app/core/external_tables.py`. Para datos calculados por `domain-api` (horas reales, estructura de proyectos) usa sus endpoints internos (`app/core/domain_api_client.py`).

Lo que ofrece al usuario:

| Funcionalidad | Qué hace | Endpoint |
|---|---|---|
| **Búsqueda semántica híbrida** | Encuentra fragmentos por significado y por palabras o códigos exactos (`ATH-12`) | `POST /search` |
| **Asistente conversacional** | Responde preguntas sobre el contenido indexado, citando fuentes | `POST /assistant/query` |
| **Documentos y carpetas** | Subida, versionado y descarga; el contenido de los ficheros se indexa | `/documents`, `/folders` |
| **Administración del índice** | Reindexar, ver el estado y excluir contenido (solo admins) | `/indexing/*` |
| **Sugerencia de estimación** | Estima horas a partir de tareas similares ya cerradas | `POST /projects/{id}/estimate-suggestions` |
| **Revisión de estimaciones** | Marca tareas cerradas cuya estimación se salió del rango esperado | `/projects/{id}/estimate-review` |
| **Sugerencia de responsable** | Propone quién resolvió tareas parecidas | `.../assignee-suggestions` |
| **Propuesta de resolución de bugs** | El LLM propone soluciones citando bugs parecidos ya resueltos | `/bug-resolution…` (asíncrono) |
| **Planificación de proyectos** | El LLM propone épicas y tareas a partir de una descripción | `/planning…` (asíncrono) |
| **Relacionados y menciones** | Tareas y documentos parecidos; quién nombra la clave de una tarea | `.../related`, `.../mentions` |
| **Ajustes de IA en runtime** | API key de Google e indexación automática, editables desde la UI | `/settings` |

Pantallas del frontend: `apps/frontend/main-app/src/pages/search/semantic-search-page.tsx` y `apps/frontend/main-app/src/components/assistant-sidebar.tsx`.

---

## 2. Conceptos aplicados en rag-api (valores y parámetros concretos)

Resumen de cómo se concretan en este proyecto los conceptos del apartado 0.

- **RAG (Retrieval-Augmented Generation)**: antes de preguntar al LLM, se recuperan fragmentos relevantes del contenido propio y se le dan como contexto. El modelo responde basándose en ellos y citándolos, en lugar de usar solo su conocimiento general. Aquí la recuperación es la búsqueda híbrida (§5) y la generación es `LLM.chat` (§6).
- **Chunking**: el texto se divide en fragmentos de unos 600 tokens con solape de 80 (`chunk_size_tokens` y `chunk_overlap_tokens` en `app/core/config.py:76-77`). Los tokens se aproximan como 4 caracteres cada uno. El splitter es `RecursiveCharacterTextSplitter` de LangChain y corta por párrafo, línea, frase y palabra (`app/modules/indexing/embeddings.py:57`).
- **Embedding**: un vector que representa el significado de un texto. Se usa `gemini-embedding-001` reducido a **768 dimensiones** (MRL) y normalizado L2 (`embeddings.py:173`, `GeminiEmbedder` en `:179`). Los documentos se embeben con `RETRIEVAL_DOCUMENT` (con su título) y las consultas con `RETRIEVAL_QUERY`.
- **`embedding_model_id`** (`config.py:164`): `gemini-embedding-001@768`. Se guarda en cada vector y todas las consultas filtran por él, de modo que nunca se comparan vectores de modelos distintos.
- **HNSW + coseno**: índice aproximado de vecinos más cercanos de pgvector (`vector_cosine_ops`). Con filtros (organización, proyectos) un índice aproximado puede devolver menos filas de las pedidas. Se evita con `hnsw.iterative_scan = relaxed_order` (pgvector ≥ 0.8) y `ef_search = 100`.
- **Full-text search (FTS)**: columna generada `content_tsv = to_tsvector('spanish', content)` con índice GIN. Es la mitad "léxica" de la búsqueda. Encuentra códigos, nombres de error y versiones, que un embedding no garantiza encontrar.
- **RRF (Reciprocal Rank Fusion)**: fusiona dos rankings sin necesidad de normalizar sus puntuaciones. La puntuación de un fragmento es `Σ 1/(k + posición)` en cada lista, con `k = 60`.
- **Outbox / cola en Postgres**: `rag.ingestion_jobs` y `TableQueue`, con `SELECT … FOR UPDATE SKIP LOCKED`, lease y reintentos con backoff exponencial. Permite varios workers sin un broker externo.

---

## 3. Modelo de datos del índice (`app/modules/indexing/models.py`)

```
core.projects / tasks / comments ─┐   rag.documents ─ document_versions
                                  ▼                     ▼
                          rag.chunks  (texto + content_tsv + metadata JSONB)   ← FKs ON DELETE CASCADE
                                  ▼
                   rag.chunk_embeddings (vector(768) + columnas de filtro copiadas)
```

- **`Chunk`** (`:153`): un fragmento de texto de una fuente. `SourceType` (`:48`) puede ser `document`, `project`, `task`, `comment` o `task_history`.
  - Tiene **FKs reales con CASCADE** hacia la fuente (`_source_foreign_keys`, `:116`). Borrar una tarea, un comentario, un proyecto o un documento borra sus chunks y embeddings sin lógica de sincronización.
  - Un `CHECK` (`SOURCE_REFERENCES_CHECK`, `:91`) impone qué columnas son obligatorias o prohibidas según el tipo de fuente.
  - `source_key` es una columna generada con el id de la fuente, sea del tipo que sea (`:105`).
  - `content_hash` (SHA-256) evita volver a embeber texto que no ha cambiado.
  - Solo se guarda **texto estable**. Estado, responsable, prioridad y fechas se leen de `core` en tiempo de consulta, para que los vectores no queden obsoletos.
- **`ChunkEmbedding`** (`:220`): un vector por chunk y por modelo.
  - **Copia** `organization_id`, `project_id`, `task_id`, `source_type`… del chunk para que el HNSW filtre sin JOIN.
  - Índice HNSW en `:237`.
- **`IngestionJob`** (`:266`): cola de trabajos.
  - Un índice único parcial garantiza **un solo job activo por fuente y tipo** (`uq_ingestion_jobs_active_source`).
  - Campos de lease y reintento: `locked_at`, `run_after`, `attempts`.
- **`SyncCursor`** (`:348`): hasta dónde ha llegado el polling de cada fuente de `core`, ordenado por `(timestamp, id)`.
- **`IndexExclusion`** (`:375`): contenido que un admin saca del índice.
- Migración del FTS: `alembic/versions/e4b8c2f1a7d3_add_chunks_full_text_search.py`.

---

## 4. Pipeline de indexación (escritura)

Lo ejecuta el **worker** (`app/worker.py`, `Worker.run_once` en `:75`), un bucle asíncrono. Cada pasada:

1. Recupera los leases caducados (`jobs.recover_expired_leases`).
2. Refresca los ajustes en runtime (`runtime_settings.refresh`).
3. Si la indexación automática está activa, hace el polling de `core`.
4. Procesa documentos (2 por pasada).
5. Procesa jobs de sincronización de `core` (en lote).
6. Genera propuestas de bugs (2 por pasada) y borradores de planificación (1 por pasada).
7. Recoge periódicamente objetos huérfanos y borradores caducados.

### 4.1 Documentos (subidos por el usuario)

- **Alta o nueva versión**: `app/modules/documents/service.py:351` (`_add_version`).
  - Guarda el fichero en el storage (S3/Garage o local).
  - Crea un `IngestionJob` solo si la indexación automática está activa, el documento ya estaba indexado o ya tenía un job activo. En otro caso queda `NOT_INDEXED` y un admin lo indexa a mano.
  - Cambiar el título o la descripción reencola el documento (`_reindex_text`, `:425`), porque forman parte del texto indexado.
- **Procesamiento**: `indexing/ingest.py:40` (`process_document_job`).
  - Comprueba que sea la versión vigente y que no esté excluido, tanto al empezar como **otra vez justo antes de escribir**, con `SELECT … FOR UPDATE` sobre el documento (`:116-129`). Así cubre subidas o exclusiones concurrentes.
  - Extracción por tipo MIME en `indexing/extraction.py:166`: PDF, DOCX, XLSX, PPTX, md, txt y csv. Devuelve `Section`s con página, diapositiva, hoja o encabezado. Los chunks **nunca cruzan secciones**.
  - Chunking con cabecera: `chunk_with_header` (`embeddings.py:69`) repite en cada chunk una cabecera tipo `Documento «X» · página 3`. El chunk dice a qué pertenece aunque su texto no lo diga, y la cabecera cuenta dentro del tamaño máximo. La descripción del documento genera chunks propios (`description_chunks`, `:124`).
  - Embedding por lotes y reemplazo atómico: `indexing/store.py:31` (`replace_chunks`) borra los chunks anteriores e inserta los nuevos en la misma transacción. Los lectores ven los antiguos o los nuevos, nunca una mezcla.
  - Errores: los de embedding son reintentables; los de extracción son definitivos (`ExtractionError`, `NothingToIndex`).

### 4.2 Entidades de `core` (proyectos, tareas, comentarios, historial)

- **Polling** (`indexing/sync.py:117`, `poll_core`): no toca `domain-api`. Lee de `core` las filas modificadas después del cursor **más una ventana de solape de 5 minutos**, medida desde `now()` y no desde el cursor, para no perder transacciones que se confirman tarde. Bloquea cada cursor con `SKIP LOCKED`. Para cada fila encola un job de tipo `sync`, y `enqueue_sync_jobs` (`jobs.py:211`) descarta los duplicados.
- **Borrados**: no hacen falta, los resuelve el CASCADE.
- **Procesamiento** (`sync.py:194`, `process_sync_jobs`):
  - Renderiza el texto (`indexing/renderers.py`). Una tarea produce cabecera + descripción, más datos de bug (pasos, entorno, versión). La **resolución del bug va en chunks aparte** (`render_task`, `:187`), para que "qué falló" y "cómo se arregló" no se diluyan entre sí. El historial es un resumen legible de eventos, regenerado cuando hay eventos nuevos.
  - Compara hashes con lo indexado (`store.indexed_hashes`). **Solo embebe lo que cambió**; cambiar el estado de una tarea no cuesta ningún embedding.
  - Junta los textos de varios jobs en **una sola petición de embeddings**.
  - Hace `rollback` antes de la llamada lenta, para no mantener la transacción abierta.
- **Exclusiones** (`indexing/exclusions.py`): un admin puede excluir un proyecto, tarea, comentario o documento.
  - La exclusión cubre en cascada por ámbito: un proyecto cubre todo lo que contiene.
  - Se comprueba antes de indexar y, al excluir, se purgan los chunks existentes y se cancelan los jobs pendientes (`purge`).

### 4.3 Cola y resiliencia (`indexing/jobs.py`)

- `claim_jobs` (`:41`) usa `UPDATE … WHERE id IN (SELECT … FOR UPDATE SKIP LOCKED)`, así que varios workers no se pisan.
- `fail_job` (`:128`) reintenta con backoff `base·2^(n-1)` hasta `max_attempts`.
- `recover_expired_leases` (`:177`) rescata los jobs de un worker que murió (lease de 900 s).
- `core/table_queue.py` generaliza el mismo patrón para las sugerencias de bugs y los borradores de planificación.

---

## 5. Búsqueda (lectura) — `app/modules/search/service.py`

Flujo de `POST /search` (`search/router.py:34`):

1. **Permisos**: `CurrentTenant` (JWT de `domain-api` y cabecera `X-Organization-Id`) y `AccessibleProjectIds` (`auth/dependencies.py:180`). Un `project_id` solicitado que no se pueda leer devuelve **404**, sin revelar si existe.
2. Embedding de la consulta (`embed_query`). Si falla el proveedor, responde 503.
3. `hybrid_search` (`:210`).
4. Filtro opcional `min_similarity`, que **no descarta los hits `exact`**.
5. Enriquecimiento con las referencias de proyecto y documento.

### 5.1 Filtro de seguridad (`_conditions`, `:69`)

Todas las consultas, sin excepción, llevan:

```
organization_id = :org
AND embedding_model = :model
AND (project_id = ANY(:visible_project_ids) OR project_id IS NULL)   -- null = contenido de organización
```

- Los permisos **no se guardan en el chunk**. Se resuelven al consultar con la lista de proyectos visibles, así que los cambios de rol surten efecto de inmediato.
- Son visibles todos los proyectos para admin y Project Manager, y solo los propios para los demás roles. El contenido de organización lo ve cualquier miembro.
- Filtros opcionales: tipo de fuente, proyecto, tarea, documento, tipo de tarea (`c.metadata->>'task_type'`), tareas excluidas y `only_projects`.

### 5.2 Búsqueda vectorial (`vector_search`, `:107`)

CTE `MATERIALIZED` con `ORDER BY embedding <=> :vector LIMIT n`, y después un reordenado por distancia, necesario por `relaxed_order`. La similitud devuelta es `1 − distancia coseno`.

### 5.3 Búsqueda léxica (`lexical_search`, `:174`)

- Consulta = `websearch_to_tsquery('spanish', query)` **OR** una `websearch_to_tsquery` por cada código extraído.
- `query_codes` (`:160`) usa la regex `CODE` (`:156`): empieza por letra y contiene un dígito (`ATH-12`, `ERR_4012`, `v2.3.1`). Admite hasta 5 códigos y descarta los de 2 caracteres o menos.
- Ordena por `ts_rank_cd`.
- `has_code` (`:166`) marca un hit como **`exact`** si contiene el código completo. `ATH-12` no coincide dentro de `ATH-123`.
- Calcula también la distancia vectorial, solo para informar de la similitud real.

### 5.4 Fusión (`hybrid_search`, `:210`)

- Ejecuta ambas búsquedas y fusiona con RRF (`k = rrf_k = 60`).
- Los `exact` reciben un bonus extra de `1/k`, para que el chunk con el código buscado vaya primero.
- Si la búsqueda léxica no devuelve nada, el resultado es exactamente el orden vectorial.
- `similarity` siempre es la similitud coseno. La puntuación RRF no se expone.

### 5.5 `similar_tasks` (`:253`)

Es la pieza base de las funciones derivadas. Para cada vector de borrador devuelve las tareas más parecidas, **una por tarea**, con la similitud de su mejor chunk. Pide `limit × 3` hits porque una tarea larga ocupa varios chunks. Solo mira `source_type=task` y `only_projects`.

---

## 6. Asistente conversacional — `app/modules/assistant/service.py`

`AssistantService.query` (`:109`) es **síncrono y sin estado**: no guarda nada, y el cliente reenvía el historial en cada pregunta. Las tablas de conversaciones se eliminaron en la migración `8c41d7a9b5e2`.

1. **Alcance**: si viene `project_id`, comprueba `can_read` (404 si no) y limita la búsqueda a ese proyecto. Si no, usa todos los proyectos visibles. El contenido de organización siempre entra.
2. **Reescritura** (`standalone_query`, `:76`): con historial, una llamada al LLM reescribe la última pregunta para que se entienda sola ("¿y quién lo arregló?" pasa a nombrar la tarea). Si falla, o la respuesta está vacía o es demasiado larga, usa la pregunta original. Los **códigos** `ATH-12` que la reescritura pierda se añaden al final.
3. **Recuperación**: embedding de la pregunta reescrita y `hybrid_search` con límite 18 (3 × referencias). Se conservan los hits con `similarity ≥ 0.6` **o `exact`**, hasta 6.
4. **Prompt** (`context_prompt`, `:54`): contexto numerado `[n] (clave o tipo, similitud)`, seguido de la pregunta **original** del usuario y las instrucciones de citar y no inventar.
5. **Generación**: `LLM.chat` (`core/llm.py:143`), con `gemini-3.8-flash`, temperatura 0.2, `thinking_level=low` y function calling desactivado. Usa los últimos 10 mensajes del historial. Devuelve el texto, las fuentes, el modelo y los tokens.
6. **Errores**: fallo de embedding o de generación devuelve 503. Un fallo en la reescritura no interrumpe la respuesta.

Coste por pregunta: sin historial, 1 embedding + 1 LLM; con historial, 1 embedding + 2 LLM.

---

## 7. Funciones derivadas (mismo índice, distintas "vistas")

- **Estimaciones** (`estimates/service.py`, `calculator.py`):
  - Pasos: embedding del borrador (escrito igual que las tareas indexadas, con `task_header` y `task_body`), `similar_tasks`, umbral 0.65, lectura de horas reales en `domain-api` y filtro (tareas "done", mismo tipo, horas > 0).
  - Cada referencia pesa `similitud × 1.25` si es del mismo proyecto.
  - Cálculo **determinista, sin LLM**: mediana ponderada y rango P25–P75, redondeo a 30 min, confianza alta, media o baja según el número de referencias y la similitud media.
  - Con menos de 3 referencias no hay sugerencia.
- **Revisión de estimaciones** (`estimate_review/service.py`): reutiliza los vectores ya guardados (`related.task_vector`), sin llamar al modelo de embeddings. Marca "por debajo" o "por encima" del rango y ordena por la desviación relativa.
- **Responsable** (`assignees/service.py`): tareas parecidas y finalizadas, agrupadas por asignado. Solo propone miembros del proyecto, ordenados por nº de tareas parecidas y desempate por similitud.
- **Bugs** (`bug_resolution/generation.py`):
  - Flujo en worker: buscar bugs similares, leer su contexto de resolución en `domain-api`, ponderar (mismo proyecto × 1.25, resolución documentada × 1.2) y generar con LLM salida estructurada (`schema=ProposalsOutput`).
  - Se **descartan las propuestas sin citas válidas**.
  - Sin referencias **no se llama al LLM** (`no_references`).
  - Los datos van entre `<datos>…</datos>` y el prompt indica que son datos, no instrucciones.
  - Hay caché por hash del bug (24 h), límite de 20 peticiones por hora y feedback del usuario.
- **Planificación** (`planning/generation.py`): busca proyectos parecidos combinando su chunk propio (peso 0.4) con la media de sus 5 mejores tareas (peso 0.6), lee su estructura, el LLM propone épicas y tareas con citas, y **las horas las calcula el módulo de estimaciones, nunca el LLM**. Si no hay proyectos parecidos, planifica solo con la descripción.
- **Relacionados** (`related/service.py`) y **menciones** (`mentions/service.py`):
  - Los relacionados reutilizan el vector guardado de la tarea (sin coste de embedding).
  - Las menciones no usan IA: son un regex sobre el texto de los chunks.

---

## 8. Configuración y operación

- Parámetros en `app/core/config.py:71-155`: RRF, chunking, umbrales (0.6 el asistente, 0.65 el resto), límites y polling. Es necesario que `EMBEDDING_DIMENSIONS` coincida con la columna del vector. Se comprueba en el arranque (`main.py:24`).
- `app/core/runtime_settings.py`: caché de 5 s en `rag.app_settings`, con la API key cifrada (`core/secrets.py`) y el flag de indexación automática. Permite cambiarlos sin reiniciar, y API y worker los ven.
- Autenticación: valida los JWT de `domain-api` y replica sus reglas de rol (`auth/dependencies.py`, `auth/access.py`). Esa duplicación está documentada como L-04.
- Migraciones: primero las de `domain-api`, luego las de `rag-api` (el README lo detalla).
- Tests relevantes en `tests/`: `test_search.py` (incluye ACL, códigos exactos, filtro por modelo y degradación del RRF), `test_assistant.py`, `test_indexing.py`, `test_indexing_admin.py`, `test_extraction.py`, `test_estimates.py`, `test_bug_resolution.py`, `test_planning.py`, `test_related.py`, `test_mentions.py` y `test_auth.py` (paridad de permisos).

---

## 9. Puntos de atención para la review

**Limitaciones que el propio proyecto documenta** (memoria §4.7.4 y anexo de limitaciones):
- El asistente no hace streaming.
- Las citas `[n]` no se validan. Las `sources` devueltas son las recuperadas, no las citadas.
- La API mantiene la transacción abierta durante las llamadas a embeddings y LLM, mientras que el worker y los servicios derivados sí hacen `db.rollback()` antes. Con el pool por defecto de SQLAlchemy (5 conexiones + 10) podría agotarse bajo carga (L-02).
- No hay reindexado automático al cambiar de modelo de embeddings (L-07), y los umbrales de similitud están calibrados para este modelo.
- Las reglas de acceso están duplicadas entre servicios (L-04), y la privacidad y las cuotas de Gemini (L-06).

**Observaciones tras leer el código** (conviene confirmarlas con el autor):
1. **La mitad léxica depende en la práctica de los códigos.** `websearch_to_tsquery` exige todas las palabras (AND), así que en preguntas largas en lenguaje natural casi nunca habrá coincidencia léxica. El efecto real del FTS es sobre consultas cortas y códigos, y en el resto el orden es el vectorial puro.
2. **Dos regex de "código" distintas**: `search/service.py:156` (cualquier cosa con letra inicial y dígito) y `assistant/service.py:28` (`[A-Za-z]{2,10}-\d+`). Tras la reescritura, el asistente solo preserva claves tipo `ATH-12`, no `ERR_4012` ni `v2.3.1`.
3. **Inyección de prompt indirecta en el asistente.** `SYSTEM_PROMPT` y `context_prompt` no delimitan el contexto ni indican que sea "dato, no instrucción", a diferencia de los prompts de bugs y planificación (`<datos>`). El contenido indexado incluye comentarios y documentos escritos por usuarios. Los permisos acotan qué datos pueden filtrarse, pero no que un texto indexado manipule la respuesta.
4. **Sin límite de tasa en `/search` ni `/assistant/query`.** Solo se limita en bugs (20/h) y planificación (10/h). Cada llamada consume cuota de Gemini (embedding y, en el asistente, LLM).
5. **Índice GIN sin organización.** `ix_rag_chunks_content_tsv` es solo sobre `content_tsv`, y el filtro de organización y proyecto se aplica después, vía JOIN con `chunk_embeddings`. Es correcto, pero puede no escalar bien con muchos tenants. Merece un `EXPLAIN` con datos realistas.
6. **Worker secuencial.** Cada pasada hace polling, documentos, sync, LLM de bugs y de planificación en el mismo bucle. Una llamada al LLM (hasta 180 s, con reintento) retrasa la indexación de ese worker. Hay que ejecutar varios workers para aislarlo. Además, `claim_jobs` reclama 2 documentos a la vez y el lease (900 s) corre para el segundo mientras espera al primero.
7. **Carga completa en memoria.** `ingest.py:100` lee el fichero entero (hasta 50 MB) en memoria antes de extraer.
8. **Race del polling.** Si un job de una fuente está en `processing` mientras esta cambia, `enqueue_sync_jobs` omite el cambio. Se recupera en la ventana de solape de 5 min, salvo que el job dure más que esa ventana.
9. **Idioma del FTS fijado a `'spanish'`** (columna generada y consultas). Es coherente con el producto, pero el contenido en otros idiomas pierde stemming y stopwords.
10. **Denormalización de columnas de filtro** en `chunk_embeddings` (copiadas del chunk, "inmutables"). Es seguro hoy porque las tareas no cambian de proyecto (L-08), pero sería un riesgo de incoherencia si eso cambiara.

---

## 10. Mapa rápido de código

| Tema | Ubicación |
|---|---|
| Búsqueda híbrida (SQL, RRF, códigos) | `app/modules/search/service.py` |
| Endpoint de búsqueda | `app/modules/search/router.py` |
| Asistente (reescritura, prompt, generación) | `app/modules/assistant/service.py` |
| Cliente LLM y embeddings | `app/core/llm.py`, `app/modules/indexing/embeddings.py` |
| Modelo del índice | `app/modules/indexing/models.py` |
| Chunking | `app/modules/indexing/embeddings.py` |
| Extracción de ficheros | `app/modules/indexing/extraction.py` |
| Ingesta de documentos | `app/modules/indexing/ingest.py`, `app/modules/documents/service.py` |
| Sync con `core` (polling) | `app/modules/indexing/sync.py`, `renderers.py` |
| Cola, leases y reintentos | `app/modules/indexing/jobs.py`, `app/core/table_queue.py` |
| Worker | `app/worker.py` |
| Exclusiones y admin del índice | `indexing/exclusions.py`, `admin_service.py`, `router.py` |
| Permisos | `app/modules/auth/dependencies.py`, `access.py` |
| Estimaciones, responsable, revisión | `app/modules/estimates/`, `assignees/`, `estimate_review/` |
| Bugs, planificación | `app/modules/bug_resolution/`, `planning/` |
| Relacionados, menciones | `app/modules/related/`, `mentions/` |
| Config y ajustes en runtime | `app/core/config.py`, `app/core/runtime_settings.py` |
| Cliente de `domain-api` | `app/core/domain_api_client.py` |
