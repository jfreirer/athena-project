# Plan: propuestas de resolución de un bug a partir de bugs parecidos

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Depende de: [entities-plan.md](./entities-plan.md), [rag-api-access-plan.md](./rag-api-access-plan.md) y [estimate-suggestion-plan.md](./estimate-suggestion-plan.md) (servicio `SimilarTaskSearch`) · Afecta a: `rag-api`, `domain-api` (incluye cambios en `core`), `main-app`

## Objetivo
En el detalle de un bug sin resolver, el usuario pide **propuestas de resolución**. Un agente busca bugs parecidos ya resueltos, lee cómo se resolvieron y redacta de 1 a 3 propuestas (causa probable y pasos a seguir), cada una citando los bugs en los que se basa. Las propuestas se guardan en `rag` y el usuario puede valorarlas.

## Punto de partida
Hoy **no se guarda cómo se resolvió un bug**. `core.bug_details` solo tiene `severity`, `steps_to_reproduce`, `environment` y `affected_version` (`domain-api/app/modules/tasks/models.py:198`). La solución solo aparece, si acaso, en comentarios, subtareas y en el paso del estado a la categoría `done`. Por eso este caso de uso incluye **campos de resolución nuevos en `core`**.

## Alcance
- Botón **"Proponer resolución"** en el detalle de un bug (`apps/frontend/main-app/src/pages/tasks/task-detail-page.tsx`) cuyo estado **no** sea de categoría `done`.
- Permiso: `ProjectContributor` (miembro o admin del proyecto; no los viewers), porque cada petición tiene coste.
- El agente **solo propone**: no cambia el bug ni escribe nada en `core`.
- **Las propuestas no se publican como comentarios del bug.** Solo se guardan en `rag.bug_resolution_suggestions` y se consultan desde el panel de propuestas. Así nunca acaban en el índice ni en el contexto de futuras propuestas como si fueran soluciones reales.
- Fuera de alcance: guardar propuestas como comentarios, proponer cambios de código, enlazar commits o PRs, resolver el bug automáticamente.

## Decisiones
| Tema | Decisión |
|---|---|
| De dónde sale "cómo se resolvió" | **Campos nuevos en `core.bug_details`** (causa raíz, solución, tipo de resolución, versión corregida), más **comentarios y subtareas** como apoyo, sobre todo para bugs antiguos sin esos campos |
| Qué devuelve | **1–3 propuestas redactadas** por Gemini Flash (causa probable, pasos, confianza), cada una con citas a bugs de referencia, más la lista de bugs parecidos resueltos |
| Sin referencias | Si no hay bugs parecidos resueltos por encima del umbral, **no se llama al LLM**: se responde "no hay bugs parecidos resueltos". Evita propuestas genéricas inventadas |
| Ámbito | Bugs de todos los proyectos que el usuario puede ver, con **más peso para los del mismo proyecto** |
| Persistencia | **Solo en `rag`**: tabla `rag.bug_resolution_suggestions` con las propuestas y tabla `rag.bug_resolution_feedback` con la **valoración** (útil / no útil). **No se crean comentarios** en `core` |
| Retroalimentación | Las propuestas viven fuera de `core`, así que no se indexan ni se leen como evidencia de resolución. No hace falta marcar comentarios generados con IA |
| Ejecución | **Asíncrona**, con la tabla haciendo de cola (como `project_plan_drafts`). El frontend consulta el estado |
| Recorrido | Frontend → **rag-api** (permisos, sugerencias, valoraciones y agente) → `domain-api` interno (datos del bug y contexto de resolución). `domain-api` nunca llama a `rag-api`. Ver [rag-api-access-plan.md](./rag-api-access-plan.md) |

## Cambios en `core` (domain-api)

### `core.bug_details`: campos de resolución
| Columna | Tipo | Descripción |
|---|---|---|
| `resolution` | VARCHAR(20) NULL + CHECK `ck_bug_details_resolution` | `fixed \| duplicate \| cannot_reproduce \| wont_fix \| works_as_designed` |
| `root_cause` | Text NULL | Causa raíz identificada |
| `resolution_summary` | Text NULL | Qué se hizo para resolverlo |
| `fixed_in_version` | VARCHAR(50) NULL | Versión en la que se corrigió (simétrico a `affected_version`) |

- Todos opcionales, para no romper los bugs existentes ni bloquear el flujo de trabajo.
- Longitud de los textos limitada en la API (p. ej. 10 000 caracteres, como los comentarios).
- Al mover un bug a un estado de categoría `done`, el frontend abre un diálogo **opcional** para rellenarlos ("¿Cómo se resolvió?"). Se pueden editar después en el detalle.
- Cambios registrados en `task_events` como `bug_changed`, igual que el resto de campos del bug (los textos largos sin valores, solo que cambiaron).
- No se añade `resolved_at`: la fecha de resolución se obtiene del evento de cambio de estado a `done`.
- Más adelante se podría hacer obligatorio `resolution` al cerrar un bug; se deja configurable por organización si se pide.

### Migración
Una migración de `domain-api` con los campos nuevos de `bug_details`. No se modifica `core.comments`.

## Qué se indexa y qué no
- **El vector del bug sigue representando sus síntomas**: título, descripción, pasos para reproducir y entorno, como ya indica [entities-plan.md](./entities-plan.md). **La resolución no entra en el vector**: mezclarla diluiría el parecido entre síntomas, que es lo que se busca.
- La resolución, los comentarios y las subtareas de los bugs de referencia se leen de `core` en el momento de la petición (siempre actualizados).
- Las propuestas generadas (`rag.bug_resolution_suggestions`) **nunca se indexan** ni se pasan como contexto a otras propuestas.
- No hace falta guardar el estado ni la resolución en `metadata` de los fragmentos: ese filtro lo hace `domain-api` al leer el contexto, con datos siempre actualizados.

## Recorrido técnico

### Petición
1. **Frontend → rag-api** `POST /projects/{project_id}/tasks/{number}/resolution-suggestions` (`force?` para "Regenerar").
   - `ProjectContributor` del proyecto y límite por usuario y hora (`bug_suggestion_max_per_hour`).
   - Obtiene los proyectos visibles para el usuario (`accessible_project_ids`).
2. **rag-api → domain-api** `POST /internal/bugs/snapshot` (`X-Internal-Token`) con `organization_id`, `project_id` y `number`. `domain-api` devuelve:
   - `task_id`, tipo y categoría del estado;
   - la **foto de la entrada**: título, descripción, pasos, entorno, versión afectada, severidad y los últimos comentarios del propio bug (máx. `bug_context_max_comments`, recortados).
   
   `rag-api` responde **404** si no existe en ese proyecto y **409** si no es un bug o ya está en un estado `done`.
3. **rag-api** calcula `input_hash` de la foto.
   - **Caché**: si existe una sugerencia `ready` del mismo bug con el mismo `input_hash` de las últimas `bug_suggestion_cache_hours` horas y no se pide `force`, la devuelve (**200**).
   - Si no, crea la fila con `status='pending'` y responde **202** con su id.
4. **Frontend** consulta `GET /projects/{project_id}/tasks/{number}/resolution-suggestions/{id}` en `rag-api` cada 1–2 s hasta `ready`, `no_references` o `failed`. También puede listar las anteriores del bug (`GET …/resolution-suggestions`), que quedan como historial de propuestas. Ambos con `ProjectViewer`.

### Generación (worker de rag-api, flujo secuencial en `app/modules/bug_resolution/`)
1. **Buscar bugs parecidos**: reutiliza `SimilarTaskSearch` con `type='bug'`, el texto de síntomas del bug (misma plantilla que el índice, `RETRIEVAL_QUERY`), `allowed_project_ids`, excluyendo el propio bug y `limit≈20`.
2. **Leer el contexto de resolución**: **rag-api → domain-api** `POST /internal/bugs/resolution-context` (`X-Internal-Token`) con `organization_id`, `allowed_project_ids` y los candidatos. Devuelve solo los que:
   - están en un estado de categoría `done`;
   - tienen `resolution = 'fixed'` **o** `resolution IS NULL` (bugs antiguos; se marcan como "resolución no documentada").
   
   Para cada uno: clave, título, proyecto, síntomas recortados, `root_cause`, `resolution_summary`, `fixed_in_version`, fecha de cierre, títulos de sus subtareas y sus últimos comentarios (recortados, máx. `bug_context_max_comments`).
3. **Puntuar y seleccionar**: peso = parecido × `bug_same_project_boost` si es del mismo proyecto, × `bug_documented_boost` si tiene `root_cause` o `resolution_summary`. Se quedan los 3–6 mejores por encima de `bug_min_similarity`.
   - Si no queda ninguno → `status='no_references'`, sin llamar al LLM.
4. **Redactar propuestas** (Gemini Flash, salida estructurada validada con Pydantic):
   - Entrada: el bug abierto (síntomas y sus comentarios) y los bugs de referencia con su resolución, delimitados como datos.
   - Salida: `proposals[{title, probable_cause, steps[], confidence (high|medium|low), reference_keys[]}]`, de 1 a 3, ordenadas por confianza.
   - Cada propuesta debe citar al menos un bug de referencia; se descartan las `reference_keys` que no estén en el contexto y las propuestas que se queden sin citas. Si la salida no valida, se reintenta una vez; si vuelve a fallar → `failed` (la lista de bugs parecidos se guarda igualmente y se muestra).
5. **Guardar**: `similar_bugs`, `proposals`, tokens y `status='ready'`.
6. Errores de Gemini (429/5xx) o de `domain-api` → reintentos con espera creciente (`attempts`, `run_after`).

### Interfaz
- Panel o pestaña "Propuestas de resolución" en el detalle del bug, con progreso por etapas ("Buscando bugs parecidos" → "Leyendo cómo se resolvieron" → "Redactando propuestas").
- Cada propuesta: título, causa probable, pasos, confianza y referencias enlazadas (`ATH-87 · Error al exportar CSV con tildes · resuelto en 2.3.1`).
- Debajo, **bugs parecidos resueltos** con su parecido, su resolución (o "resolución no documentada") y enlace.
- Acciones por propuesta: **"Útil" / "No útil"** (valoración, con comentario opcional). No hay opción de publicarla como comentario del bug.
- Historial: las propuestas anteriores del bug se pueden volver a consultar en el mismo panel.
- Aviso visible: "Propuestas generadas con IA a partir de bugs anteriores. Revísalas antes de aplicarlas."
- Sin referencias: "No hay bugs parecidos resueltos todavía".

### Valoración
- **Frontend → rag-api** `PUT /projects/{project_id}/tasks/{number}/resolution-suggestions/{id}/feedback` con `rating` (`useful | not_useful`), `proposal_index?` y `comment?`. `ProjectViewer` del proyecto. Una valoración por usuario y sugerencia; se puede cambiar.

## Entidad nueva: `rag.bug_resolution_suggestions`
Sigue las convenciones de [entities-plan.md](./entities-plan.md).

- `bug_resolution_suggestion_id` (uuidv7), `organization_id`, `project_id`, `task_id`, `requested_by` → `core.users` (RESTRICT)
- FK `(task_id, project_id)` → `core.tasks`, CASCADE (si se borra el bug, se borran sus sugerencias)
- Entrada: `input_snapshot` JSONB (foto de la entrada), `input_hash` CHAR(64), `allowed_project_ids` UUID[]
- `status` (`pending | generating | ready | no_references | failed`), `stage?` (`searching | reading | drafting`)
- Resultado: `similar_bugs` JSONB (referencias con parecido, peso y resumen de su resolución), `proposals` JSONB
- Trazabilidad: `llm_model`, `embedding_model`, `prompt_version`, `input_tokens?`, `output_tokens?`
- Cola: `attempts`, `max_attempts` (3), `run_after`, `locked_at?`, `locked_by?`, `started_at?`, `finished_at?`, `last_error?` Text
- `created_at`, `updated_at`
- `uq (bug_resolution_suggestion_id, organization_id)` (destino de la FK de las valoraciones)
- CHECK `ck_bug_resolution_suggestions_attempts`: `attempts <= max_attempts`
- Índices: `(task_id, created_at)`, `(task_id, input_hash)` para la caché, parcial `(run_after) WHERE status = 'pending'`, `(organization_id, requested_by, created_at)` para el límite por hora.

### `rag.bug_resolution_feedback`
Valoraciones separadas para permitir una por usuario y medir calidad.

- `bug_resolution_feedback_id` (uuidv7), `organization_id`, `bug_resolution_suggestion_id`, `user_id` → `core.users` (CASCADE)
- FK `(bug_resolution_suggestion_id, organization_id)` → `rag.bug_resolution_suggestions`, CASCADE
- `rating` (`useful | not_useful`), `proposal_index?` SMALLINT, `comment?` VARCHAR(1000)
- `created_at`, `updated_at`
- `uq (bug_resolution_suggestion_id, user_id)`

Métricas posibles: porcentaje de valoraciones útiles y (más adelante) si la `root_cause` final del bug coincide con alguna propuesta.

## Cambios necesarios

### domain-api
- Migración: campos de resolución en `bug_details`.
- `tasks`: esquemas (`BugDetailsInput`/`BugDetailsUpdate`) y servicio con los campos nuevos y sus eventos `bug_changed`.
- Internos (`X-Internal-Token`): `POST /internal/bugs/snapshot` y `POST /internal/bugs/resolution-context`. Filtran siempre por `organization_id` y los proyectos recibidos.
- Configuración: `bug_context_max_comments`.
- Tests: campos de resolución y sus eventos; `snapshot` de un bug de otro proyecto u organización no se devuelve; filtro de referencias (solo `done` y `fixed`/NULL); token interno obligatorio.

### rag-api
- Modelos y migración de `rag.bug_resolution_suggestions` y `rag.bug_resolution_feedback`.
- Endpoints públicos (`app/modules/bug_resolution/router.py`): crear (con caché por `input_hash`), listar, consultar y valorar.
- Flujo secuencial y worker (reutiliza el bucle de cola de `project_plan_drafts`).
- Cliente de `domain-api` para `/internal/bugs/snapshot` y `/internal/bugs/resolution-context`.
- Configuración: `bug_suggestion_llm_model`, `bug_min_similarity`, `bug_same_project_boost`, `bug_documented_boost`, `bug_max_references`, `bug_suggestion_cache_hours`, `bug_suggestion_max_per_hour`.
- Tests: solo bugs no resueltos (409), permisos (viewer → 403 al crear, sí puede consultar), límite por hora, caché y `force`, referencias fuera de los proyectos visibles descartadas, `domain-api` caído (error controlado).

### main-app
- Detalle del bug: campos de resolución (ver y editar) y diálogo opcional al moverlo a un estado `done`.
- Panel "Propuestas de resolución" con progreso, propuestas, bugs parecidos, historial y valoración.
- `src/services/bug-resolution/` y `src/hooks/queries/bug-resolution/`.

## Verificación
- Con datos de ejemplo: cerrar varios bugs con `root_cause` y `resolution_summary`, crear uno nuevo con síntomas parecidos y comprobar que las propuestas citan esos bugs y reflejan sus soluciones.
- Todas las `reference_keys` existen, son bugs resueltos y pertenecen a proyectos visibles para el usuario.
- Un bug en estado `done` no muestra el botón y la API responde 409.
- Sin bugs parecidos resueltos: `no_references` y ninguna llamada a Gemini (comprobable con el contador de tokens a cero).
- Pedir dos veces sin cambiar el bug devuelve la misma sugerencia (caché); "Regenerar" crea una nueva.
- Generar propuestas no crea comentarios ni cambia nada en `core`, y no aparecen filas nuevas en `rag.chunks`.
- Borrar el bug borra sus sugerencias y valoraciones.

## Riesgos
- **Pocos bugs documentados al principio:** hasta que el equipo rellene los campos de resolución, las propuestas se apoyan en comentarios y subtareas, con menos calidad. La interfaz distingue "resolución no documentada". El diálogo al cerrar un bug ayuda a mejorar los datos con el tiempo.
- **Propuestas incorrectas o inventadas:** mitigado con citas obligatorias, validación de referencias, sin LLM si no hay referencias, aviso visible y valoración del usuario.
- **Copia manual a `core`:** un usuario puede copiar a mano el texto de una propuesta en un comentario o en los campos de resolución. No se puede detectar; es aceptable porque una persona decide hacerlo, y en los campos de resolución solo debería escribirse lo que realmente se aplicó.
- **Inyección de instrucciones:** descripciones y comentarios de otros bugs entran en el prompt. Se delimitan como datos, el agente no tiene herramientas de escritura y una persona revisa siempre el resultado.
- **Datos sensibles:** los comentarios pueden contener datos de clientes, credenciales o trazas; se envían a Gemini (plan de pago obligatorio, ver [entities-plan.md](./entities-plan.md)). Valorar un filtro básico de secretos antes de enviar.
- **Coste:** una llamada a Gemini Flash por sugerencia; mitigado con la caché por `input_hash` y el límite por usuario y hora.
- **Bugs parecidos aún sin indexar:** un bug cerrado recientemente tarda en aparecer lo que tarde la sincronización.

## Estado de la implementación
- **domain-api:**
  - Migración `3f2dc72ed65e`: `resolution` (VARCHAR + `ck_bug_details_resolution`), `root_cause`, `resolution_summary`, `fixed_in_version` en `core.bug_details` (también en `scripts/database/schema_db.sql`). Esquemas `BugDetailsRead/Input/Update`, eventos `bug_changed` (causa y solución sin valores). Un mismo `PATCH` puede cambiar el estado y documentar la resolución.
  - Internos: `POST /internal/bugs/snapshot` (bug y sus últimos comentarios) y `POST /internal/bugs/resolution-context` (solo bugs en `done` con `fixed` o sin resolución, con subtareas, comentarios y `closed_at` sacado del historial; textos largos recortados a 2000 caracteres).
  - Tests en `tests/test_comments_activity.py` y `tests/test_internal.py`.
- **rag-api:**
  - Migración `0cf726ca8b17`: `rag.bug_resolution_suggestions` y `rag.bug_resolution_feedback`.
  - `app/core/llm.py`: `GeminiLLM` con el SDK `google-genai` (salida estructurada con Pydantic, `thinking_level=low`, timeout configurable). Modelo por defecto **`gemini-3.8-flash`**: `gemini-2.5-flash` ya no está disponible para cuentas nuevas.
  - `app/modules/bug_resolution/`: `bugs.py` (cliente de domain-api), `queue.py` (cola con lease y reintentos), `generation.py` (buscar → leer → redactar; prompt `bug-resolution-v1` con los datos delimitados), `service.py` y `router.py`. El worker genera hasta 2 por pasada.
  - La caché devuelve también una sugerencia **en curso** del mismo bug sin cambios (evita duplicados al pulsar dos veces).
  - Tests en `tests/test_bug_resolution.py` (petición, 409/404/403, caché y `force`, límite por hora, referencias filtradas, sin LLM si no hay referencias, citas inválidas y reintento, errores del proveedor, worker, historial, valoraciones, borrado en cascada).
- **main-app:**
  - Resolución en la pestaña "Datos del bug" (ver, documentar, editar) y diálogo **"¿Cómo se resolvió?"** al mover un bug a un estado `done` desde el detalle (guardar y cerrar / cerrar sin documentar / cancelar). Etiquetas de los nuevos eventos en el historial.
  - Pestaña **"Propuestas"** en los bugs (`bug-resolution-panel.tsx`): pedir o regenerar, progreso por etapas (consulta cada 2 s mientras se genera), propuestas con confianza y referencias enlazadas, bugs parecidos, historial y valoración útil / no útil.
  - El diálogo aparece también al mover un bug a una columna o estado `done` desde el **tablero** (arrastrar o menú) y el **backlog** (`bug-closing.ts` decide cuándo).
- **Prueba real** (Gemini): con un bug resuelto y documentado parecido a ATH-8 (similitud 0,81), la propuesta citó ese bug y trasladó su solución (cookie `SameSite`/`Secure` y redirección tras la sesión). 617 tokens de entrada y 187 de salida. La latencia de `gemini-3.8-flash` fue de 50–60 s en las pruebas: por eso la generación es asíncrona.

## Orden de implementación
Después de [entities-plan.md](./entities-plan.md) (pasos 1–13), [rag-api-access-plan.md](./rag-api-access-plan.md) y del servicio `SimilarTaskSearch` de [estimate-suggestion-plan.md](./estimate-suggestion-plan.md):
1. `domain-api`: migración (resolución en `bug_details`), esquemas, servicio y eventos.
2. `main-app`: campos de resolución en el detalle del bug y diálogo al cerrarlo (se puede adelantar: mejora los datos aunque el agente aún no exista).
3. `rag-api`: entidades y migración de sugerencias y valoraciones.
4. `domain-api`: `/internal/bugs/snapshot` y `/internal/bugs/resolution-context`.
5. `rag-api`: flujo de generación secuencial, worker y endpoints públicos, con tests.
6. `main-app`: panel de propuestas, historial y valoración (con `rag-api.client.ts`).
