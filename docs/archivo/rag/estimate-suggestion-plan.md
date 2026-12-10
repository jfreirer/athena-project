# Plan: sugerencia de estimación de una tarea

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Depende de: [entities-plan.md](./entities-plan.md) (entidades, sincronización de tareas y vectores funcionando) y [rag-api-access-plan.md](./rag-api-access-plan.md) · Afecta a: `rag-api`, `domain-api`, `main-app`

## Objetivo
Cuando una persona rellena el campo "Estimación" de una tarea, un botón **"Sugerir"** le propone un valor basado en tareas parecidas ya terminadas y en las horas que realmente costaron.

## Alcance
- Aparece junto al campo "Estimación":
  - al crear la tarea (`apps/frontend/main-app/src/pages/tasks/task-form-sheet.tsx`, campo `estimate`);
  - al editarla en el detalle (`apps/frontend/main-app/src/pages/tasks/task-detail-page.tsx`, propiedad "Estimación").
- Solo en **tareas y bugs**: las épicas suman la estimación de sus tareas, las subtareas no tienen estimación propia y los proyectos no tienen ese campo (`core.projects` no tiene `estimate`).
- La sugerencia **nunca se aplica sola**: el usuario pulsa "Usar" para rellenar el campo.

## Decisiones
| Tema | Decisión |
|---|---|
| Qué se indexa | Nada nuevo. Se usan los fragmentos `source_type='task'` del índice unificado (`rag.chunks`) |
| Dato de referencia | **Horas reales** (`time_entries` de la tarea más las de sus subtareas). La estimación original se muestra solo como contexto |
| Tareas válidas como referencia | Terminadas (`workflow_statuses.category = 'done'`), con horas registradas y del mismo tipo (tarea o bug) |
| Ámbito | Toda la organización, limitado a los proyectos que el usuario puede ver, con **más peso para las del mismo proyecto** |
| Cálculo | **Determinista, sin LLM**: mediana ponderada y rango. Rápido, barato, explicable y reproducible |
| Recorrido | Frontend → **rag-api** (permisos, búsqueda y cálculo) → `domain-api` interno (horas reales y estado). Ver [rag-api-access-plan.md](./rag-api-access-plan.md) |
| Reutilización | La búsqueda (`SimilarTaskSearch`) y el cálculo (`EstimateCalculator`) son servicios internos de `rag-api`, reutilizados por la [planificación de proyectos](./project-planning-plan.md) y la [resolución de bugs](./bug-resolution-plan.md) |
| Sin datos suficientes | Se dice explícitamente; no se inventa una cifra |

## Recorrido de la petición
1. **Frontend → rag-api** `POST /projects/{project_id}/estimate-suggestions`, con:
   - `type` (`task | bug`), `title`, `description?`
   - `steps_to_reproduce?`, `environment?` (bugs)
   - `task_id?` (solo al editar, para excluir la propia tarea)
2. **rag-api** comprueba permisos (`ProjectContributor` del proyecto) y obtiene los proyectos visibles para el usuario (`accessible_project_ids`).
3. **Búsqueda (`SimilarTaskSearch`)**:
   - Construye el texto del borrador con **la misma plantilla** que las tareas indexadas (`renderers.py`: `· tipo · título\n\ndescripción\n\nPasos para reproducir: …`), sin la clave `ATH-123` porque aún no existe.
   - Genera el vector con `RETRIEVAL_QUERY` (`gemini-embedding-001@768`). Acepta varios borradores a la vez y los envía en un solo lote (lo usa la planificación de proyectos).
   - Busca en `rag.chunk_embeddings` con `source_type='task'`, `organization_id`, `project_id = ANY(:project_ids)`, `task_id <> :exclude_task_id` y `embedding_model` actual.
   - Agrupa por `task_id` quedándose con el mejor parecido de cada tarea (≈20 candidatas).
4. **rag-api → domain-api** `POST /internal/tasks/effort` (`X-Internal-Token`) con `organization_id`, `project_ids` autorizados y los `task_ids` candidatos. `domain-api` devuelve, **solo para tareas dentro de esa organización y esos proyectos**:
   - `type`, categoría del estado, `estimate_minutes`;
   - `actual_minutes` = suma de `time_entries.minutes` de la tarea y de sus subtareas;
   - clave (`project.key-number`), título, `project_id` y nombre del proyecto.
5. **Cálculo (`EstimateCalculator`, en rag-api)**:
   - Se descartan las tareas que no estén en `done`, sean de otro tipo o tengan `actual_minutes = 0`, y las que estén por debajo de `estimate_min_similarity`.
   - Peso = `similarity × estimate_same_project_boost` (p. ej. 1,25) si es del mismo proyecto, o `similarity` si no.
   - Se toman las 5–8 de mayor peso (`estimate_max_references`).
   - **Sugerencia** = mediana ponderada de `actual_minutes`, redondeada a 30 minutos (mínimo 30).
   - **Rango** = percentiles 25 y 75 ponderados, redondeados igual.
   - **Confianza**: `high | medium | low` según número de referencias y parecido medio (umbrales configurables).
   - Si hay menos de `estimate_min_references` (3) referencias válidas → `suggested_minutes: null` y `reason: "not_enough_references"`.
6. **Respuesta**:
   ```json
   {
     "suggested_minutes": 540,
     "range": { "min": 360, "max": 720 },
     "confidence": "medium",
     "reason": null,
     "references": [
       {
         "task_id": "…",
         "key": "ATH-123",
         "title": "Exportar a CSV",
         "project_id": "…",
         "project_name": "Athena",
         "type": "task",
         "estimate_minutes": 360,
         "actual_minutes": 540,
         "similarity": 0.83
       }
     ]
   }
   ```
7. **Interfaz**: popover con la sugerencia, el rango, la confianza y las referencias enlazadas (`ATH-123 · Exportar a CSV: estimadas 6h, reales 9h`). Botón "Usar" para rellenar el campo.
   - El botón "Sugerir" se habilita cuando hay título.
   - Si `rag-api` falla o tarda más de ~3 s, se muestra "No se pudo calcular una sugerencia" y el campo sigue editable. El formulario no depende de `rag-api` para guardar.
   - Sin datos suficientes: "No hay suficientes tareas parecidas terminadas para sugerir una estimación".

## Cambios necesarios

### rag-api
- Endpoint público `POST /projects/{project_id}/estimate-suggestions` (`app/modules/estimates/`: `schemas.py`, `service.py`, `router.py`).
- Servicios internos `SimilarTaskSearch` (por lotes) y `EstimateCalculator`.
- Cliente de `domain-api` para `/internal/tasks/effort`.
- Guardar `task_type` en `rag.chunks.metadata` para los fragmentos `task`.
- Reutilizar la plantilla de texto de tareas de `renderers.py` para el borrador.
- Opcional: caché en memoria del vector del borrador por `content_hash`.
- Configuración: `estimate_same_project_boost`, `estimate_min_similarity`, `estimate_min_references`, `estimate_max_references`.
- Tests: mediana ponderada y percentiles, sin referencias suficientes, exclusión de la propia tarea, permisos (no aparecen proyectos que el usuario no ve), `domain-api` caído o lento (cliente simulado).

### domain-api
- Endpoint interno `POST /internal/tasks/effort` (router `/internal`, ver [rag-api-access-plan.md](./rag-api-access-plan.md)), con un repositorio que calcula horas reales (tarea + subtareas) y la categoría del estado. Filtra siempre por `organization_id` y `project_ids` recibidos.
- Tests: horas de subtareas incluidas, tareas fuera de los proyectos indicados no se devuelven, token interno obligatorio.

### main-app
- `src/services/estimates/` con `suggestEstimate` y sus tipos/mappers, usando `rag-api.client.ts`.
- `src/hooks/queries/estimates/`: hook (mutación bajo demanda, no consulta automática).
- Componente `EstimateSuggestionButton` con popover, usado en `task-form-sheet.tsx` y `task-detail-page.tsx`, solo para `task` y `bug`.

## Verificación
- Con datos de ejemplo (`scripts/database/sample_data_bulk.sql`) indexados: crear una tarea con título parecido a otras terminadas y comprobar que la sugerencia y las referencias tienen sentido.
- Al editar, la propia tarea no aparece entre las referencias.
- Un usuario miembro de un solo proyecto no recibe referencias de proyectos ajenos.
- Con `rag-api` parado, el formulario sigue funcionando y muestra el error.
- Proyecto sin tareas terminadas con horas: respuesta `not_enough_references`.

## Riesgos
- **Calidad de los datos:** depende de que el equipo registre horas. Las tareas terminadas sin horas no cuentan.
- **Retraso de la sincronización:** una tarea recién terminada tarda en servir de referencia lo que tarde el polling.
- **Calidad del parecido:** si comparar un borrador (`RETRIEVAL_QUERY`) con tareas indexadas como documento (`RETRIEVAL_DOCUMENT`) da malos resultados, se añaden vectores `SEMANTIC_SIMILARITY` para las tareas con otro `embedding_model` (p. ej. `gemini-embedding-001@768:similarity`). El esquema ya lo permite (`uq (chunk_id, embedding_model)`).
- **Coste:** una llamada de embeddings por clic. Mitigado con la caché por `content_hash`.
- **Tareas muy distintas en tamaño:** la mediana ponderada amortigua valores extremos, pero tareas con muchas subtareas pueden inflar el rango. Se puede revisar más adelante si hace falta separar por número de subtareas.

## Estado de la implementación
- **domain-api:** `POST /internal/tasks/effort` (`app/modules/internal/`), que reutiliza `logged_minutes_of` (tarea + subtareas) y devuelve también `project_key`. Tests en `tests/test_internal.py` (horas de subtareas, proyectos no pedidos y otra organización excluidos).
- **rag-api:**
  - `app/modules/search/service.py`: `vector_search` (filtro de permisos obligatorio; `hnsw.iterative_scan = relaxed_order` de pgvector 0.8 para que los filtros no recorten resultados) y `similar_tasks` (mejor fragmento por tarea, filtro por `task_type` del `metadata`).
  - `app/modules/estimates/`: `calculator.py` (mediana y cuartiles ponderados, redondeo a 30 min, confianza: alta con ≥5 referencias y parecido medio ≥0,8, media con ≥3 y ≥0,7), `effort.py` (cliente de `/internal/tasks/effort`, sustituible en tests), `service.py` (`suggest_estimates`, por lotes: ya sirve para la planificación) y `router.py`.
  - El borrador se escribe con las mismas funciones que las tareas indexadas (`task_header` / `task_body` de `renderers.py`) y se convierte en vector con `RETRIEVAL_QUERY` (`embed_queries`, un lote para varios borradores).
  - Umbral de parecido por defecto **0,65** (`ESTIMATE_MIN_SIMILARITY`), elegido a partir de las similitudes observadas con Gemini (0,7–0,76 para textos relacionados, 0,55–0,6 para no relacionados).
  - Errores de Gemini o de domain-api → **503**.
  - Tests en `tests/test_estimates.py` (cálculo, filtros de referencias, propia tarea excluida, bugs solo con bugs, admin con todos los proyectos pero más peso al mismo proyecto, permisos, 503, validación).
- **main-app:** `src/services/estimates/`, `src/hooks/queries/estimates/use-estimate-suggestion.ts` y `src/pages/tasks/estimate-suggestion-button.tsx` (popover con sugerencia, rango, confianza y referencias «estimado → real» enlazadas), en `task-form-sheet.tsx` y en el detalle (`task-detail-page.tsx`, solo si la tarea es editable). La petición se corta a los 10 s.
- **Prueba real:** con domain-api y rag-api arrancados, la sugerencia recorre todo el camino (rag-api → Gemini → índice → `/internal/tasks/effort`). Con los datos de desarrollo responde `not_enough_references` porque aún no hay tareas terminadas con horas registradas.

## Orden de implementación
Después de [entities-plan.md](./entities-plan.md) (pasos 1–13) y de [rag-api-access-plan.md](./rag-api-access-plan.md):
1. `domain-api`: `/internal/tasks/effort`, con tests.
2. `rag-api`: `SimilarTaskSearch`, `EstimateCalculator` y endpoint público, con tests.
3. `main-app`: servicio, hook y componente en el formulario y el detalle.
