# Plan: asistente conversacional (consulta sin guardar historial)

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Depende de: [entities-plan.md](./entities-plan.md), [rag-api-access-plan.md](./rag-api-access-plan.md) y [estimate-suggestion-plan.md](./estimate-suggestion-plan.md) (servicio de búsqueda semántica) · Afecta a: `rag-api`, `main-app`

## Objetivo
Dar a cada usuario un chat en el que pueda preguntar sobre documentos y datos indexados de su organización, con respuestas en lenguaje natural y fuentes recuperadas del índice vectorial. Es una **consulta**: el servidor no guarda las conversaciones.

## Alcance
- Barra lateral derecha plegable «Athena» en `main-app` (no es un modal: ocupa su sitio junto al contenido, que se estrecha), que se muestra y se oculta con el logo de la cabecera o con Ctrl+J (Cmd+J en Mac), atajo que indica el tooltip del logo. En móvil se abre como panel superpuesto. El hilo vive solo en el navegador y se pierde al recargar o al reiniciar la conversación.
- Respuesta síncrona (`POST /assistant/query`): el cliente envía la pregunta y los turnos anteriores (`history`) y recibe la respuesta con sus fuentes.
- Alcance opcional por proyecto en cada pregunta (`project_id`), sin perder el contenido de organización (`project_id IS NULL`).
- Fuera de alcance: persistencia de conversaciones, streaming (SSE), herramientas agénticas de lectura/escritura sobre `domain-api`, ejecución de acciones, validación estricta de citas.

> Historia: la primera versión guardaba conversaciones (`rag.assistant_conversations`, `rag.assistant_messages`, migración `3b7f5f2c9e11`) y tenía una pantalla `/assistant` con listado, renombrado y borrado. Se retiró con la migración `8c41d7a9b5e2`, que elimina ambas tablas.

## Decisiones
| Tema | Decisión |
|---|---|
| Persistencia | Ninguna. El historial lo guarda el cliente y viaja en cada petición |
| Privacidad | No hay datos propios del asistente en el servidor. La búsqueda se limita a los proyectos que el usuario puede ver |
| Recuperación | RAG sobre `rag.chunks`/`rag.chunk_embeddings` con `vector_search` y filtro de permisos |
| Alcance de búsqueda | Si llega `project_id` (con acceso de lectura), se limita a ese proyecto; si no, a todos los visibles; en ambos casos también incluye contenido de organización |
| Orquestación | Flujo secuencial propio en `rag-api` (sin `LangGraph`) |
| LLM | `GeminiLLM.chat` (`google-genai`), modelo configurable (`assistant_llm_model`) |
| Historial en prompt | Últimos `assistant_history_messages` mensajes del `history` recibido (por defecto 10) |

## Endpoint público (`rag-api`)
| Método | Ruta | Permiso | Respuesta |
|---|---|---|---|
| POST | `/assistant/query` | `CurrentTenant` | 200 `{content, sources, model, input_tokens, output_tokens}` |

Cuerpo: `{query (1–4000), project_id?, history: [{role: user|assistant, content}] (máx. 50)}`.

Errores funcionales:
- 404 `Project not found`
- 503 `The assistant is temporarily unavailable`

Errores de validación/auth estándar:
- 422 payload inválido
- 400/401/403 por organización o autenticación

## Recorrido técnico de `POST /assistant/query`
1. Si la petición trae `project_id`, valida acceso de lectura (`can_read`); sin acceso, 404 `Project not found`.
2. Calcula el alcance: `[project_id]` si lo hay; si no, los proyectos visibles. Siempre mantiene contenido de organización (`project_id IS NULL`).
3. Genera embedding de la pregunta (`embed_query`, `RETRIEVAL_QUERY`).
4. Busca candidatos con `vector_search` y `limit = assistant_max_references * 3` (mínimo `assistant_max_references`).
5. Filtra por `assistant_min_similarity` y recorta a `assistant_max_references`.
6. Construye `sources` con tipo, similitud (4 decimales), contenido, metadata y referencias (`project_id`, `task_id`, `task_key`, `comment_id`, `document_id`).
7. Toma los últimos `assistant_history_messages` del `history` y construye los mensajes para `LLM.chat`:
   - `system`: instrucciones generales en español;
   - último mensaje `user`: pregunta + contexto recuperado + reglas de citación (`[n]`).
8. Llama al LLM y devuelve la respuesta con las fuentes y la trazabilidad (`model`, `input_tokens`, `output_tokens`). No escribe en la base de datos.

Si falla el proveedor de embeddings o el LLM, se devuelve 503.

## Configuración
Variables en `app/core/config.py`:
- `assistant_llm_model` (defecto `gemini-3.8-flash`)
- `assistant_history_messages` (defecto `10`)
- `assistant_max_references` (defecto `6`)
- `assistant_min_similarity` (defecto `0.6`)

## Integración en frontend
- Barra: `apps/frontend/main-app/src/components/assistant-sidebar.tsx` (`AssistantSidebar` y el botón `AssistantTrigger` de la cabecera), montada en `AppLayout`. Usa el componente `Sidebar` con `side="right"` y su propio `SidebarProvider`, controlado desde `AppLayout` y colocado fuera del de la navegación para que `useSidebar()` de la cabecera siga siendo el de la barra izquierda. El `SidebarProvider` admite ahora `cookieName` y `shortcut` (el asistente no usa ni cookie ni atajo) y, si es controlado, también controla su panel móvil.
- Respuestas en Markdown: `src/components/markdown.tsx`. Fuentes enlazadas: `src/components/assistant-source-ref.tsx`.
- Servicio: `src/services/assistant/assistant.service.ts`. Hook: `src/hooks/queries/assistant/use-assistant.ts` (`useQueryAssistant`).

Comportamiento de UI:
- La conversación vive en el estado del componente y se envía como `history` en cada pregunta. Se reinicia con el botón de reiniciar o al cambiar de organización.
- Permite limitar la consulta a un proyecto visible (menú junto al botón de enviar).
- Muestra fuentes enlazadas (tarea/proyecto/documento).
- Permite regenerar la última respuesta repitiendo la última pregunta.

## Limitaciones actuales
- Sin streaming (SSE).
- Sin validación estricta server-side de citas (`[n]`): se guía por prompt.
- El endpoint síncrono mantiene la transacción de la petición abierta durante llamadas externas (embeddings/LLM).
- Sin herramientas agénticas para consultas estructuradas o acciones en `core`.
- El historial no se conserva: se pierde al recargar la página.

## Verificación
- `tests/test_assistant.py` cubre:
  - recuperación de fuentes visibles y envío del historial al modelo;
  - recorte del historial a `assistant_history_messages`;
  - que no se guarda nada (sin endpoints de conversaciones y sin tablas `assistant_*`);
  - respuesta 503 al fallar embedder o LLM;
  - alcance opcional por proyecto y 404 en proyecto no visible.

## Estado de la implementación
- Migraciones: `3b7f5f2c9e11` creó las tablas de conversaciones y `8c41d7a9b5e2` las elimina.
- Backend (`app/modules/assistant/`): `schemas.py`, `service.py` y `router.py`.
- Frontend: `components/assistant-sidebar.tsx`, `components/markdown.tsx`, `components/assistant-source-ref.tsx`, `services/assistant/*` y `hooks/queries/assistant/*`.
