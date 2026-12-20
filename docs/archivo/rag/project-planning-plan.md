# Plan: planificación de un proyecto nuevo a partir de su descripción

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Depende de: [entities-plan.md](./entities-plan.md), [rag-api-access-plan.md](./rag-api-access-plan.md) y [estimate-suggestion-plan.md](./estimate-suggestion-plan.md) · Afecta a: `rag-api`, `domain-api`, `main-app`

## Objetivo
Al crear un proyecto, el usuario escribe en qué consiste. Un agente busca proyectos anteriores parecidos y propone una **planificación en épicas y tareas**, con estimaciones basadas en horas reales y citando en qué proyectos y tareas se ha basado. El usuario la revisa, la edita y, al confirmar, se crean el proyecto y sus tareas de una vez.

## Alcance
- Se ofrece al **crear** un proyecto (`apps/frontend/main-app/src/pages/projects/project-form-sheet.tsx`). Crear proyectos ya está limitado a admins de la organización (`AdminTenant` en `projects/router.py:97`); el caso de uso hereda ese permiso.
- La propuesta incluye **épicas y tareas** (tipo `task`), cada una con título, descripción, orden, estimación sugerida y referencias. **No** incluye subtareas, bugs, responsables ni fechas.
- El agente **solo propone**: no escribe en `core`. Las tareas se crean cuando el usuario confirma, en una sola transacción de `domain-api`.
- Fuera de alcance por ahora: aplicar una planificación a un proyecto ya existente, regenerar solo una épica, subtareas.

## Decisiones
| Tema | Decisión |
|---|---|
| Aplicación | **Revisar y confirmar**. El usuario puede quitar, renombrar, mover y cambiar estimaciones antes de crear nada |
| Nivel de detalle | Épicas + tareas con estimación |
| LLM | **Gemini Flash** (Gemini API, plan de pago), con salida estructurada validada con Pydantic. Modelo configurable |
| Estimaciones | **No las inventa el LLM**. Se calculan con el algoritmo determinista de [estimate-suggestion-plan.md](./estimate-suggestion-plan.md) (horas reales de tareas parecidas). Sin referencias suficientes, la tarea queda sin estimación y se indica el motivo |
| Referencias | Solo proyectos que el usuario puede ver. Cada épica y tarea propuesta cita las tareas o proyectos de referencia; las citas que no estén en el contexto dado al LLM se descartan |
| Ejecución | **Asíncrona**: se crea un borrador y un worker de `rag-api` lo genera; el frontend consulta su estado. Evita peticiones HTTP de 10–30 s |
| Persistencia | **Borradores guardados** en `rag.project_plan_drafts`: se pueden recuperar si se cierra la pantalla, auditar y medir cuántos se aplican |
| Recorrido | Generación: frontend → **rag-api** (permisos, borrador y agente) → `domain-api` interno (estructura y horas de los proyectos de referencia). Aplicación: frontend → **domain-api** (escribe en `core`). `domain-api` nunca llama a `rag-api`. Ver [rag-api-access-plan.md](./rag-api-access-plan.md) |
| Clave y nombre | Se validan **al aplicar** (409 si ya existen). La pantalla de revisión permite cambiarlos sin perder la propuesta |

## Flujo para el usuario
1. En "Nuevo proyecto" rellena clave, nombre y descripción (máx. 2000 caracteres, el límite actual de `projects.description`).
2. Pulsa **"Proponer planificación"** (habilitado si la descripción tiene un mínimo, p. ej. 50 caracteres). Se abre una pantalla dedicada de revisión, porque la hoja lateral se queda pequeña.
3. Mientras se genera, ve el progreso por etapas: "Buscando proyectos parecidos" → "Analizando sus tareas" → "Proponiendo planificación" → "Calculando estimaciones".
4. Ve:
   - **Proyectos de referencia**, con su grado de parecido, enlace y totales (tareas, horas estimadas y reales).
   - **Planificación**: épicas con sus tareas, cada una con descripción, estimación (con rango y confianza) y sus referencias (`ATH-123 · Exportar a CSV: reales 9h`).
   - **Total estimado** del proyecto (suma de las estimaciones, con el número de tareas sin estimación).
5. Edita: quitar/añadir/renombrar épicas y tareas, moverlas entre épicas, cambiar estimaciones.
6. Pulsa **"Crear proyecto con esta planificación"** o **"Crear solo el proyecto"**. También puede descartar el borrador.

## Recorrido técnico

### Generación
1. **Frontend → rag-api** `POST /project-plan-drafts` con `key`, `name`, `description`.
   - `rag-api` valida permisos (`AdminTenant`) y el límite por usuario y hora (`plan_max_drafts_per_hour`).
   - Obtiene los proyectos visibles para el usuario (`accessible_project_ids`; como admin de la organización, todos).
   - Guarda el borrador con `status='pending'` y `allowed_project_ids`, y responde **202** con su id.
   - No comprueba si `key` o `name` están libres: eso lo hace `domain-api` al aplicar.
2. **Frontend** consulta `GET /project-plan-drafts/{id}` en `rag-api` cada 1–2 s (solo devuelve borradores del propio usuario y organización) hasta `ready` o `failed`.
3. **Worker de rag-api** toma el borrador (`SELECT … FOR UPDATE SKIP LOCKED`, como `ingestion_jobs`) y ejecuta un flujo secuencial de generación:
   1. **Buscar proyectos parecidos**
      - Vector de la descripción con `RETRIEVAL_QUERY`.
      - Búsqueda en `rag.chunk_embeddings` restringida a `allowed_project_ids`:
        - `source_type='project'` (nombre y descripción del proyecto);
        - `source_type='task'`, agrupando por proyecto (media de las 5 tareas más parecidas), porque muchos proyectos tienen una descripción pobre y su contenido está en las tareas.
      - Puntuación del proyecto = combinación configurable de ambas (p. ej. `0,4 × proyecto + 0,6 × tareas`).
      - Se quedan los 3–5 mejores por encima de un umbral. Si no hay ninguno, la propuesta se genera solo con la descripción y se avisa de que **no hay proyectos de referencia** (las estimaciones saldrán vacías salvo que haya tareas parecidas sueltas).
   2. **Leer su estructura**: **rag-api → domain-api** `POST /internal/projects/structure` (`X-Internal-Token`) con `organization_id` y los ids elegidos (siempre dentro de `allowed_project_ids`). Devuelve por proyecto sus épicas y tareas con clave, título, descripción recortada, categoría del estado, estimación y horas reales (tarea + subtareas). Comparte la consulta de horas reales con `/internal/tasks/effort`.
   3. **Proponer la planificación** (Gemini Flash, salida estructurada):
      - Entrada: descripción del proyecto nuevo y la estructura de los proyectos de referencia, compactada para no superar el presupuesto de tokens (`plan_max_context_tokens`): primero épicas y tareas terminadas, descripciones recortadas.
      - Salida (Pydantic): `epics[{title, description, rationale, reference_keys[], tasks[{title, description, reference_keys[]}]}]`.
      - Límites: `plan_max_epics` (p. ej. 10) y `plan_max_tasks` (p. ej. 60); títulos ≤ 255 caracteres.
      - Validación: se descartan las `reference_keys` que no estén en el contexto; si la salida no valida, se reintenta una vez con el error; si vuelve a fallar, `failed`.
   4. **Estimar**, dentro de `rag-api` y sin llamadas HTTP propias: `SimilarTaskSearch` con todas las tareas propuestas en un solo lote de embeddings, `/internal/tasks/effort` de `domain-api` para las candidatas, y `EstimateCalculator` sin bonus de mismo proyecto (el proyecto aún no existe). Ver [estimate-suggestion-plan.md](./estimate-suggestion-plan.md).
   5. **Guardar**: `proposal`, `references`, uso de tokens y `status='ready'`.
4. Errores de la API de Gemini (429/5xx) o de `domain-api` → reintento con espera creciente (`attempts`, `run_after`), igual que en la ingesta.

### Aplicación
1. **Frontend → domain-api** `POST /projects/from-plan` con:
   - `project`: `key`, `name`, `description`;
   - `epics[{title, description, tasks[{title, description, estimate_minutes?}]}]` (la versión editada por el usuario).
2. `domain-api` (`AdminTenant`), **en una transacción**:
   - crea el proyecto con `ProjectService.create_project` (estados por defecto del flujo, creador como admin del proyecto);
   - crea las épicas y después sus tareas con `parent_number`, en el orden recibido, en el estado inicial y prioridad `medium`;
   - registra los eventos `created` habituales (`task_events`).
   Valida los mismos límites (`plan_max_epics`, `plan_max_tasks`) y los mismos esquemas que `TaskCreate`. Si `key` o `name` ya existen → **409** con los mismos errores que `POST /projects`; la pantalla de revisión marca el campo y permite cambiarlo y reintentar.
3. Tras la respuesta correcta, **frontend → rag-api** `POST /project-plan-drafts/{id}/applied` con `project_id` y la planificación aplicada. `rag-api` comprueba que el borrador es del usuario y que el proyecto existe en la organización (lectura de `core.projects`). Si esta llamada falla, solo se registra: el proyecto ya está creado y el borrador acabará borrado por la retención.
4. "Crear solo el proyecto": `POST /projects` actual en `domain-api` y después `POST /project-plan-drafts/{id}/discard` en `rag-api`.

## Entidad nueva: `rag.project_plan_drafts`
Se añade a la migración de `rag-api` (o en una migración posterior si las entidades ya están creadas). Sigue las convenciones de [entities-plan.md](./entities-plan.md).

- `project_plan_draft_id` (uuidv7), `organization_id`, `requested_by` → `core.users` (RESTRICT)
- Entrada: `project_key` VARCHAR(10), `project_name` VARCHAR(100), `description` Text
- `allowed_project_ids` UUID[]: proyectos visibles para el usuario al pedirlo (foto de los permisos; el worker no busca fuera de ellos)
- `status` (`pending | generating | ready | failed | applied | discarded`), `stage?` (`searching | reading | planning | estimating`)
- `references` JSONB: proyectos usados con su puntuación y totales
- `proposal` JSONB: planificación generada (épicas, tareas, estimaciones, referencias)
- `applied_plan` JSONB?: planificación finalmente aplicada (para medir cuánto se edita la propuesta)
- `project_id?`: proyecto creado al aplicar. FK `(project_id, organization_id)` → `core.projects` con `ON DELETE SET NULL (project_id)`
- Trazabilidad: `llm_model` (p. ej. `gemini-3.8-flash`), `embedding_model`, `prompt_version`, `input_tokens?`, `output_tokens?`
- Cola: `attempts`, `max_attempts` (3), `run_after`, `locked_at?`, `locked_by?`, `started_at?`, `finished_at?`, `last_error?` Text
- `created_at`, `updated_at`
- CHECKs:
  - `ck_project_plan_drafts_description`: longitud 1–2000.
  - `ck_project_plan_drafts_applied`: `status <> 'applied' OR applied_plan IS NOT NULL`. No se exige `project_id`, porque pasa a NULL si luego se borra el proyecto.
  - `ck_project_plan_drafts_attempts`: `attempts <= max_attempts`.
- Índices: `(organization_id, requested_by, created_at)`, parcial `(run_after) WHERE status = 'pending'`
- Retención: los borradores no aplicados se borran pasados `plan_draft_retention_days` (p. ej. 30) con una limpieza periódica del worker.

## Cambios necesarios

### rag-api
- Modelo y migración de `rag.project_plan_drafts`.
- Endpoints públicos (`app/modules/planning/router.py`): `POST /project-plan-drafts`, `GET /project-plan-drafts/{id}`, `POST /project-plan-drafts/{id}/discard`, `POST /project-plan-drafts/{id}/applied`. Todos con `AdminTenant` y filtrando por `organization_id` y `requested_by`.
- Flujo secuencial en `app/modules/planning/` con pasos buscar → leer → planificar → estimar → guardar; prompt versionado (`prompt_version`).
- Reutiliza `SimilarTaskSearch` (por lotes) y `EstimateCalculator` de la sugerencia de estimación.
- Cliente de `domain-api` para `/internal/projects/structure` y `/internal/tasks/effort`.
- Cliente de Gemini para salida estructurada (`app/core/llm.py`, `GeminiLLM.generate` con esquema Pydantic).
- Configuración: `planning_llm_model`, `plan_max_epics`, `plan_max_tasks`, `plan_max_reference_projects`, `plan_min_project_similarity`, `plan_project_weight`, `plan_tasks_weight`, `plan_max_context_tokens`, `plan_max_drafts_per_hour`, `plan_draft_retention_days`.
- Tests: permisos (un no admin recibe 403), un usuario no ve borradores de otro, límite por hora, referencias fuera de `allowed_project_ids` descartadas, `applied` con un proyecto de otra organización rechazado.

### domain-api
- `POST /projects/from-plan`: creación del proyecto con épicas y tareas en una transacción, reutilizando `ProjectService` y el servicio de tareas.
- Interno (`X-Internal-Token`): `POST /internal/projects/structure` (además de `/internal/tasks/effort`, de la sugerencia de estimación). Filtra siempre por `organization_id` y los ids recibidos.
- Configuración: `plan_max_epics` y `plan_max_tasks` para validar al aplicar.
- Tests: creación transaccional (si falla una tarea no queda nada creado), límites, permisos (un no admin recibe 403), `key`/`name` duplicados (409), estructura limitada a la organización indicada.

### main-app
- Botón "Proponer planificación" en `project-form-sheet.tsx` (solo al crear).
- Pantalla de revisión (ruta nueva bajo `src/routes/_authenticated/…`) con proyectos de referencia, árbol editable de épicas y tareas, estimaciones con su rango y referencias enlazadas, y total.
- `src/services/project-plans/` y `src/hooks/queries/project-plans/`: crear borrador, consultar su estado (polling hasta `ready`/`failed`), descartar y marcar como aplicado (con `rag-api.client.ts`); aplicar la planificación (con `domain-api.client.ts`).
- Clave y nombre editables en la pantalla de revisión, con el error 409 de `domain-api` mostrado en el campo.
- Recuperar borradores pendientes del usuario si se vuelve a abrir "Nuevo proyecto" (opcional, primera versión puede omitirlo).

## Verificación
- Con datos de ejemplo indexados: una descripción parecida a un proyecto existente devuelve ese proyecto entre las referencias y una planificación coherente con sus épicas.
- Todas las `reference_keys` de la propuesta existen y pertenecen a proyectos de `allowed_project_ids`.
- Una organización sin proyectos parecidos recibe una propuesta sin referencias y con el aviso correspondiente.
- Aplicar crea el proyecto, las épicas y las tareas con sus estimaciones, numeradas en orden; si algo falla, no se crea nada.
- El borrador queda `applied` con `project_id`; si se borra el proyecto, `project_id` pasa a NULL y el borrador se conserva.
- Gemini caído: el borrador acaba en `failed` tras los reintentos y la pantalla permite "Crear solo el proyecto".
- `rag-api` parado: el formulario de "Nuevo proyecto" sigue funcionando sin el botón de propuesta.

## Riesgos
- **Calidad de la propuesta:** depende de que existan proyectos parecidos con tareas bien descritas. Sin ellos, la planificación es genérica; se indica claramente en la interfaz.
- **Inyección de instrucciones:** las descripciones de tareas y proyectos de referencia entran en el prompt y podrían contener instrucciones. Mitigación: se marcan como datos (delimitadores), el agente no tiene herramientas de escritura y el resultado siempre lo revisa una persona.
- **Coste y latencia:** una llamada a Gemini Flash por borrador, más un lote de embeddings. Se registran tokens por borrador para vigilarlo. Limitar borradores por usuario y hora (`plan_max_drafts_per_hour`).
- **Permisos desactualizados:** `allowed_project_ids` es una foto del momento de la petición. Como solo lo usan admins de la organización (que ven todo) y la generación dura segundos, el riesgo es bajo.
- **Privacidad:** se envían a Gemini descripciones de proyectos y tareas de la organización; requiere el plan de pago (ver [entities-plan.md](./entities-plan.md)).
- **Clave o nombre ocupados al aplicar:** como no se comprueban al crear el borrador, el usuario puede descubrirlo al final. Se mitiga mostrando el error en el campo y permitiendo cambiarlo sin regenerar la propuesta.
- **Borrador sin marcar como aplicado:** si el usuario cierra el navegador justo después de crear el proyecto, el borrador queda `ready`. Solo afecta a las métricas; la retención lo borra.
- **Tamaño del contexto:** proyectos de referencia muy grandes se recortan; se priorizan épicas y tareas terminadas con horas.

## Estado de la implementación
- **domain-api** (`app/modules/planning/` y `app/modules/internal/`):
  - `POST /projects/from-plan` (`ProjectCreator`): crea el proyecto con `ProjectService.create_project` y las épicas y tareas con `TaskService.create_task`, en orden, en una sola transacción (si falla una tarea no queda nada). Límites: 20 épicas y 150 tareas (constantes en `planning/schemas.py`, algo más holgados que los de la propuesta para que el usuario pueda añadir). 409 con los mismos mensajes que `POST /projects`.
  - `POST /internal/projects/structure`: por proyecto, épicas con sus tareas y bugs, tareas fuera de épicas (sin subtareas: cuentan en el tiempo de su padre), estimación, horas reales, categoría del estado y totales; textos recortados; máximo 300 elementos por proyecto.
  - Tests en `tests/test_planning.py` (orden y jerarquía, permisos, 409, transacción, límites) y `tests/test_internal.py`.
- **rag-api** (`app/modules/planning/`):
  - Migración `d5cd1b5fa064` (incluida en el head actual `3b7f5f2c9e11`): `rag.project_plan_drafts`.
  - `generation.py` sin LangGraph (pasos secuenciales, como en la resolución de bugs): buscar (fragmento del proyecto `0,4` + media de sus 5 tareas más parecidas `0,6`, umbral 0,6, máximo 4 proyectos) → leer estructura → planificar (prompt `project-plan-v1`, contexto compacto con presupuesto de ~12 000 tokens, tareas terminadas primero) → estimar con `suggest_estimates` (sin bonus de proyecto). Modelo `gemini-3.8-flash`.
  - `app/core/table_queue.py`: cola genérica sobre tablas (también la usan las propuestas de bugs). Las actualizaciones del worker solo se aplican mientras la fila sigue en curso: **descartar un borrador mientras se genera** hace que se ignore el resultado.
  - Endpoints `POST /project-plan-drafts`, `GET /{id}`, `POST /{id}/discard`, `POST /{id}/applied` (`AdminTenant`, solo el autor). Descripción mínima de 50 caracteres. El worker genera 1 borrador por pasada y borra los no aplicados de más de 30 días.
  - `DomainApiEffort` parte las peticiones de esfuerzo en lotes de 500 ids (una planificación puede pedir más).
  - Tests en `tests/test_planning.py`.
- **main-app:**
  - Botón **"Proponer planificación"** en "Nuevo proyecto" (`project-form-sheet.tsx`), habilitado con 50 caracteres de descripción; si rag-api falla se muestra el error y se puede crear el proyecto igualmente.
  - Ruta `/projects/plan/$draftId` (`project-plan-page.tsx`, solo admins): progreso por etapas mientras se genera; proyectos de referencia; épicas y tareas editables (título, descripción, estimación, mover de épica, añadir y quitar) con la estimación sugerida, su rango y las tareas en que se basa; total estimado; clave, nombre y descripción editables con el 409 marcado en el campo; "Crear proyecto con esta planificación", "Crear solo el proyecto" y "Descartar". Si la generación falla, se puede crear el proyecto sin planificación.
- **Prueba real** (Gemini, datos de desarrollo): una descripción de un CRM con organizaciones, proyectos, tareas, roles y landing encontró ATH (0,65) y WEB (0,68) y propuso 5 épicas y 10 tareas citando ATH-1, ATH-2, ATH-3, ATH-8 y WEB, en ~13 s. Las tareas quedaron sin estimación porque los datos de desarrollo no tienen suficientes tareas terminadas con horas. Aplicarla creó el proyecto con 15 elementos y marcó el borrador como aplicado; al borrar el proyecto, el borrador conservó su estado con `project_id` a NULL.
- **Recuperar propuestas pendientes:** `GET /project-plan-drafts` (rag-api) devuelve los borradores abiertos del usuario (en cola, generándose, listos o fallidos; los 10 más recientes). "Nuevo proyecto" los muestra arriba con su estado y un enlace para retomarlos; si rag-api no responde, simplemente no aparecen.

## Orden de implementación
Después de [entities-plan.md](./entities-plan.md) (pasos 1–13), [rag-api-access-plan.md](./rag-api-access-plan.md) y [estimate-suggestion-plan.md](./estimate-suggestion-plan.md):
1. `rag-api`: entidad `project_plan_drafts` y su migración.
2. `domain-api`: `/internal/projects/structure` y `POST /projects/from-plan`, con tests.
3. `rag-api`: flujo de generación secuencial, worker y endpoints públicos de borradores.
4. `main-app`: botón, pantalla de revisión y aplicación.
