# Plan: asistente conversacional con historial

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Depende de: [entities-plan.md](./entities-plan.md), [rag-api-access-plan.md](./rag-api-access-plan.md) y [estimate-suggestion-plan.md](./estimate-suggestion-plan.md) (servicio de búsqueda semántica) · Afecta a: `rag-api`, `main-app`

## Objetivo
Dar a cada usuario un chat persistido en el que pueda preguntar sobre documentos y datos indexados de su organización, con respuestas en lenguaje natural y fuentes recuperadas del índice vectorial.

## Alcance
- Pantalla `/assistant` en `main-app`, con listado paginado de conversaciones, detalle de mensajes, renombrado, borrado y envío de preguntas.
- Respuesta síncrona (`POST /assistant/conversations/{id}/messages`): devuelve en la misma petición el mensaje del usuario y la respuesta del asistente.
- Alcance opcional por proyecto en cada pregunta (`project_id`), sin perder el contenido de organización (`project_id IS NULL`).
- Fuera de alcance: streaming (SSE), herramientas agénticas de lectura/escritura sobre `domain-api`, ejecución de acciones, validación estricta de citas.

## Decisiones
| Tema | Decisión |
|---|---|
| Persistencia | Conversaciones y mensajes en `rag.assistant_conversations` y `rag.assistant_messages` |
| Privacidad | Aislamiento por usuario: todas las operaciones filtran por `(organization_id, requested_by)` |
| Recuperación | RAG sobre `rag.chunks`/`rag.chunk_embeddings` con `vector_search` y filtro de permisos |
| Alcance de búsqueda | Si llega `project_id`, se limita a ese proyecto; si no, usa `conversation.project_id`; en ambos casos también incluye contenido de organización |
| Orquestación | Flujo secuencial propio en `rag-api` (sin `LangGraph`) |
| LLM | `GeminiLLM.chat` (`google-genai`), modelo configurable (`assistant_llm_model`) |
| Historial en prompt | Últimos `assistant_history_messages` mensajes (por defecto 10) |

## Endpoints públicos (`rag-api`)
| Método | Ruta | Permiso | Respuesta |
|---|---|---|---|
| POST | `/assistant/conversations` | `CurrentTenant` | 201 conversación |
| GET | `/assistant/conversations` | `CurrentTenant` | 200 página (`items`, `total`, `page`, `page_size`, `pages`) |
| GET | `/assistant/conversations/{conversation_id}` | `CurrentTenant` | 200 conversación + mensajes |
| PATCH | `/assistant/conversations/{conversation_id}` | `CurrentTenant` | 200 conversación renombrada |
| DELETE | `/assistant/conversations/{conversation_id}` | `CurrentTenant` | 204 |
| POST | `/assistant/conversations/{conversation_id}/messages` | `CurrentTenant` | 201 `{user_message, assistant_message}` |

Errores funcionales:
- 404 `Conversation not found`
- 404 `Project not found`
- 503 `The assistant is temporarily unavailable`

Errores de validación/auth estándar:
- 422 payload inválido
- 400/401/403 por organización o autenticación

## Entidades

### `rag.assistant_conversations`
- `assistant_conversation_id` (uuidv7), `organization_id`, `requested_by`, `project_id?`, `title?`, `created_at`, `updated_at`.
- FKs:
  - `organization_id` -> `core.organizations` (`RESTRICT`)
  - `requested_by` -> `core.users` (`RESTRICT`)
  - `(project_id, organization_id)` -> `core.projects` (`SET NULL (project_id)`)
- Restricciones:
  - `uq_assistant_conversations_conversation_organization`
  - `ck_assistant_conversations_title` (`title IS NULL OR length(title) BETWEEN 1 AND 255`)
- Índices:
  - `ix_rag_assistant_conversations_owner_updated` (`organization_id`, `requested_by`, `updated_at`)
  - `ix_rag_assistant_conversations_project_id` (`project_id`)

### `rag.assistant_messages`
- `assistant_message_id` (uuidv7), `organization_id`, `assistant_conversation_id`, `role` (`user|assistant`), `content`, `sources` JSONB, `model?`, `input_tokens?`, `output_tokens?`, `created_at`.
- FKs:
  - `(assistant_conversation_id, organization_id)` -> `rag.assistant_conversations` (`CASCADE`)
  - `organization_id` -> `core.organizations` (`RESTRICT`)
- Restricciones:
  - `ck_assistant_messages_role`
  - `ck_assistant_messages_content` (`length(content) BETWEEN 1 AND 4000`)
  - `sources` no nulo con valor por defecto `[]`
- Índice:
  - `ix_rag_assistant_messages_conversation_created` (`assistant_conversation_id`, `created_at`)

## Recorrido técnico de `POST /assistant/conversations/{id}/messages`
1. Carga conversación por `conversation_id`, `organization_id` y `requested_by` (404 si no existe para ese usuario).
2. Si la petición trae `project_id`, valida acceso de lectura (`can_read`); sin acceso, 404 `Project not found`.
3. Calcula alcance efectivo:
   - `scope_project_id = request.project_id or conversation.project_id`
   - si hay `scope_project_id`, limita proyectos visibles a `[scope_project_id]`;
   - siempre mantiene contenido de organización (`project_id IS NULL`).
4. Genera embedding de la pregunta (`embed_query`, `RETRIEVAL_QUERY`).
5. Busca candidatos con `vector_search` y `limit = assistant_max_references * 3` (mínimo `assistant_max_references`).
6. Filtra por `assistant_min_similarity` y recorta a `assistant_max_references`.
7. Construye `sources` con tipo, similitud (4 decimales), contenido, metadata y referencias (`project_id`, `task_id`, `task_key`, `comment_id`, `document_id`).
8. Si la conversación no tiene título, autogenera uno con vista previa de la pregunta (`preview`, 160 caracteres).
9. Recupera el historial reciente (`assistant_history_messages`) y construye los mensajes para `LLM.chat`:
   - `system`: instrucciones generales en español;
   - último mensaje `user`: pregunta + contexto recuperado + reglas de citación (`[n]`).
10. Llama al LLM.
11. Persiste dos mensajes:
   - `user`: pregunta original
   - `assistant`: respuesta, fuentes y trazabilidad (`model`, `input_tokens`, `output_tokens`)
12. Actualiza `conversation.updated_at` y devuelve `AskResponse`.

Si falla el proveedor de embeddings o el LLM, se devuelve 503.

## Configuración
Variables en `app/core/config.py`:
- `assistant_llm_model` (defecto `gemini-3.8-flash`)
- `assistant_history_messages` (defecto `10`)
- `assistant_max_references` (defecto `6`)
- `assistant_min_similarity` (defecto `0.6`)

## Integración en frontend
- Ruta: `apps/frontend/main-app/src/routes/_authenticated/assistant/index.tsx`
- Página: `apps/frontend/main-app/src/pages/assistant/assistant-page.tsx`
- Servicio: `apps/frontend/main-app/src/services/assistant/assistant.service.ts`
- Hooks: `apps/frontend/main-app/src/hooks/queries/assistant/use-assistant.ts`

Comportamiento de UI:
- Crea conversación al pulsar "Nueva conversación" o automáticamente al enviar el primer mensaje sin conversación seleccionada.
- Permite limitar una pregunta a un proyecto visible.
- Muestra fuentes enlazadas (tarea/proyecto/documento).
- Permite "Regenerar última respuesta" repitiendo la última pregunta del usuario.

## Limitaciones actuales
- Sin streaming (SSE).
- Sin validación estricta server-side de citas (`[n]`): se guía por prompt.
- El endpoint síncrono mantiene la transacción de la petición abierta durante llamadas externas (embeddings/LLM).
- Sin herramientas agénticas para consultas estructuradas o acciones en `core`.

## Verificación
- `tests/test_assistant.py` cubre:
  - CRUD de conversaciones;
  - aislamiento por visibilidad de proyecto;
  - recuperación de fuentes visibles;
  - persistencia de mensajes `user` y `assistant`;
  - respuesta 503 al fallar embedder o LLM;
  - alcance opcional por proyecto y 404 en proyecto no visible.

## Estado de la implementación
- Migración `3b7f5f2c9e11`: crea `rag.assistant_conversations` y `rag.assistant_messages`.
- Backend:
  - `app/modules/assistant/models.py`
  - `app/modules/assistant/schemas.py`
  - `app/modules/assistant/service.py`
  - `app/modules/assistant/router.py`
- Frontend:
  - `src/pages/assistant/assistant-page.tsx`
  - `src/services/assistant/*`
  - `src/hooks/queries/assistant/*`
