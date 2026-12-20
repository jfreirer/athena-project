# Plan: autenticación de rag-api y comunicación entre servicios

> Estado: **implementado** (ver [Estado de la implementación](#estado-de-la-implementación)) · Afecta a: `rag-api`, `domain-api`, `main-app` · Requisito previo de: [storage-plan.md](./storage-plan.md), [estimate-suggestion-plan.md](./estimate-suggestion-plan.md), [project-planning-plan.md](./project-planning-plan.md), [bug-resolution-plan.md](./bug-resolution-plan.md)

## Objetivo
Que el frontend llame **directamente a `rag-api`** para todas las funcionalidades de documentos e IA, con la misma autenticación y las mismas reglas de permisos que `domain-api`, y fijar en qué sentido se comunican los dos servicios.

## Arquitectura de llamadas
| Llamada | Para qué |
|---|---|
| **Frontend → rag-api** | Todo lo relacionado con documentos e IA: subir, listar y descargar documentos; sugerencia de estimación; borradores de planificación; propuestas de resolución de bugs; valoraciones; búsqueda y asistente conversacional |
| **Frontend → domain-api** | Todo lo que **escribe en `core`** (incluido `POST /projects/from-plan`) y el resto de la aplicación |
| **rag-api → domain-api** (`/internal/*`) | Leer **datos de negocio calculados** de `core`: horas reales, estructura de proyectos, datos de bugs. Así la lógica de negocio no se duplica |
| **rag-api → domain-api** (API pública, con el JWT del usuario) | **No se usa en la implementación actual.** Queda reservada para una capa agéntica futura (herramientas de lectura/escritura), aún sin diseñar |
| **rag-api → BD `core`** (solo lectura) | **Solo para autenticación y permisos** (usuarios, membresías, miembros de proyecto, proyectos) y para la sincronización del índice ([entities-plan.md](./entities-plan.md)) |
| ~~domain-api → rag-api~~ | **No existe.** `domain-api` nunca llama a `rag-api`. Esto elimina la dependencia circular que había en la planificación de proyectos y hace que `domain-api` no dependa de que `rag-api` esté disponible |

### Endpoints por caso de uso
| Caso de uso | Frontend → rag-api | rag-api → domain-api (interno) | Frontend → domain-api |
|---|---|---|---|
| [Documentos](./storage-plan.md) | Subir, listar, versiones, descargar, carpetas, borrar | — | — |
| [Sugerencia de estimación](./estimate-suggestion-plan.md) | `POST /projects/{project_id}/estimate-suggestions` | `POST /internal/tasks/effort` | — |
| [Planificación de proyecto](./project-planning-plan.md) | `POST /project-plan-drafts`, `GET /project-plan-drafts/{id}`, `POST …/{id}/discard`, `POST …/{id}/applied` | `POST /internal/projects/structure`, `POST /internal/tasks/effort` | `POST /projects/from-plan` |
| [Resolución de bugs](./bug-resolution-plan.md) | `POST/GET /projects/{project_id}/tasks/{number}/resolution-suggestions`, `GET …/{id}`, `PUT …/{id}/feedback` | `POST /internal/bugs/snapshot`, `POST /internal/bugs/resolution-context` | Campos de resolución del bug (endpoints de tareas existentes) |
| [Asistente conversacional](./assistant-plan.md) | `POST /assistant/query` | — | — |

La búsqueda de tareas parecidas deja de ser un endpoint HTTP (`/internal/similar-tasks`) y pasa a ser un **servicio interno de `rag-api`** (`SimilarTaskSearch`), reutilizado por los tres casos de uso. Lo mismo ocurre con el cálculo de la estimación, que ahora vive en `rag-api`.

## Autenticación de usuarios en rag-api
`rag-api` valida **el mismo JWT** que emite `domain-api` (`domain-api/app/core/security.py`). El login y la renovación del token siguen siendo solo de `domain-api`.

- **Token**: cabecera `Authorization: Bearer …`. Se verifica con `JWT_SECRET_KEY` y `JWT_ALGORITHM` compartidos, exigiendo `exp`, `iat` y `sub` (igual que `decode_jwt`). `sub` es el `user_id`.
- **Usuario**: se lee `core.users` y se rechaza si no existe (401) o está deshabilitado (`disabled`, 400 "Inactive user", como `get_current_active_user`).
- **Organización activa**: cabecera `X-Organization-Id`, obligatoria (400 si falta o no es un UUID).
- **Permisos**: se replican las reglas de `domain-api/app/modules/memberships/dependencies.py` y `projects/dependencies.py`, leyendo en solo lectura `core.memberships`, `core.project_members` y `core.projects`:
  - superadmin (`users.is_superadmin`): todo, en cualquier organización (404 si la organización no existe);
  - admin de organización: todo dentro de su organización, incluidos todos sus proyectos;
  - `member` («Project Manager»): ve todos los proyectos de la organización, con acceso de visor donde no tiene rol; escribe solo donde lo tiene;
  - `contributor` («Miembro»): solo los proyectos en los que tiene rol (`viewer`, `member`, `admin`);
  - no miembro: 403 en la organización; proyecto no visible: 404 (sin enumeración).
- **Dependencias de FastAPI** en `rag-api` (`app/modules/auth/`), con los mismos nombres que en `domain-api`: `CurrentUser`, `CurrentTenant`, `AdminTenant`, `ProjectViewer`, `ProjectContributor`, `ProjectAdmin`.
- **Proyectos accesibles**: `accessible_project_ids(tenant)` devuelve todos los proyectos de la organización para admins, superadmins y Project Managers, o los de `core.project_members` del usuario (rol `contributor`). Es la base del filtro de todas las búsquedas vectoriales.
- **Tablas de `core` leídas**: se declaran en `app/core/external_tables.py` (ya previsto para las FKs), añadiendo las columnas necesarias para permisos (`users.disabled`, `users.is_superadmin`, `memberships.role`, `project_members.role`). Nunca se escriben.

### Permisos por funcionalidad
| Funcionalidad | Permiso |
|---|---|
| Ver y buscar documentos | Heredado del alcance: organización → cualquier miembro; proyecto o tarea → `ProjectViewer` |
| Subir, versionar, mover y borrar documentos; gestionar carpetas | Organización → `AdminTenant`; proyecto o tarea → `ProjectContributor` (implementado en `app/modules/auth/access.py`) |
| Sugerencia de estimación | `ProjectContributor` del proyecto de la tarea |
| Planificación de proyecto | `ProjectCreator` (los mismos que pueden crear proyectos: rol `member` o superior) |
| Búsqueda y asistente | `CurrentTenant`: cualquier miembro. Reciben el contenido de la organización y el de los proyectos visibles (`accessible_project_ids`): todos para administradores y Project Managers; solo aquellos con rol para el «Miembro» |
| Documentos de la organización | Los lee cualquier miembro, «Miembro» incluido; solo los escribe un administrador |
| Propuestas de resolución de bugs | Pedir: `ProjectContributor` del proyecto del bug. Consultar el historial y valorar: `ProjectViewer` |
| Asistente conversacional | `CurrentTenant` (miembro de organización). No se guardan conversaciones; la búsqueda se limita a los proyectos que el usuario puede ver |

### Paridad con domain-api
Las reglas quedan duplicadas en dos servicios. Para evitar que se separen:
- Tests de `rag-api` con los mismos casos que los de permisos de `domain-api` (superadmin sin membresía, admin sin rol de proyecto, viewer, no miembro, organización inexistente, usuario deshabilitado).
- Un comentario en las dependencias de `domain-api` que indique que cualquier cambio en las reglas debe replicarse en `rag-api`.

## Autenticación entre servicios (rag-api → domain-api)
- Endpoints internos de `domain-api` bajo el prefijo `/internal`, en un router separado y **excluidos del esquema OpenAPI público**.
- Cabecera `X-Internal-Token`, comparada en tiempo constante (`hmac.compare_digest`) con `internal_api_token`. Sin token válido: 401.
- **No se reenvía el JWT del usuario**: los workers (planificación, resolución de bugs) se ejecutan después de la petición, cuando el token puede haber caducado. En su lugar, `rag-api` envía siempre `organization_id` y la lista de `project_ids` ya autorizados, y `domain-api` **filtra por ellos** (nunca devuelve datos fuera de esa organización y esos proyectos).
- En producción, `/internal/*` solo debe ser accesible desde la red interna (proxy o reglas de red), además del token.
- Cliente HTTP en `rag-api` (`app/core/domain_api_client.py`, `httpx.AsyncClient`) con timeout corto (`domain_api_timeout_seconds`) y reintento único ante errores de red.

## Frontend
- Cliente nuevo `src/lib/http/clients/rag-api.client.ts`, igual que `domain-api.client.ts`: mismo `getToken`, cabecera `X-Organization-Id` de la organización activa y `notifyUnauthorized` ante 401.
- Variable `VITE_RAG_API_URL` (en `.env` y `.env.example` de `main-app`).
- CORS: `rag-api` ya tiene `CORS_ORIGINS` configurable; se mantiene con los mismos orígenes que `domain-api`.

## Configuración
- **rag-api**: `jwt_secret_key` (SecretStr), `jwt_algorithm`, `domain_api_url`, `internal_api_token`, `domain_api_timeout_seconds`.
- **domain-api**: `internal_api_token`.
- `JWT_SECRET_KEY` y `INTERNAL_API_TOKEN` deben coincidir en ambos servicios; documentarlo en los dos `.env.example`.

## Limpieza previa
- **Eliminar la ruta de prueba `GET /organizations` de `rag-api/app/main.py`**: hoy devuelve todas las organizaciones **sin autenticación**. También `GET /config`, que no aporta nada.
- Corregir el import roto de `rag-api/app/core/database.py` (ya previsto en el paso 2 de [entities-plan.md](./entities-plan.md)).

## Verificación
- Un token emitido por `domain-api` funciona en `rag-api`; uno caducado, mal firmado o de un usuario deshabilitado no.
- Sin `X-Organization-Id` → 400; organización ajena → 403; proyecto no visible → 404.
- Un miembro solo obtiene resultados de búsqueda de los proyectos en los que tiene rol; un admin de organización, de todos.
- Los endpoints `/internal/*` de `domain-api` rechazan peticiones sin token o con token incorrecto y no aparecen en `/docs`.
- `domain-api` funciona con `rag-api` parado (no depende de él).

## Riesgos
- **Reglas de permisos duplicadas**: mitigado con tests de paridad. Si en el futuro cambian a menudo, valorar un endpoint interno de `domain-api` que resuelva los permisos (a costa de una llamada más por petición).
- **Secreto JWT compartido**: cualquiera de los dos servicios puede emitir tokens. Aceptable porque ambos son de confianza; si se separan en el futuro, pasar a firma asimétrica (RS256/EdDSA) con la clave privada solo en `domain-api`.
- **Acoplamiento al esquema de `core`**: `rag-api` lee tablas de `core`. Un cambio en esas columnas puede romper `rag-api`. Mitigado con `external_tables.py` como único punto de declaración y tests que se ejecutan contra la BD migrada.

## Estado de la implementación
- **rag-api:**
  - `app/main.py`: eliminadas `GET /organizations` (sin autenticación) y `GET /config`; solo queda `GET /health`.
  - `app/core/security.py` (`decode_jwt`), `app/core/dependencies.py` (`DBSession`).
  - `app/modules/auth/`: `roles.py` (copia de los roles y niveles de domain-api), `repository.py` (lecturas de `core`) y `dependencies.py` (`CurrentUser`, `CurrentTenant`, `AdminTenant`, `ProjectViewer`, `ProjectContributor`, `ProjectAdmin`, `accessible_project_ids` y la dependencia `AccessibleProjectIds`). `ProjectContext` guarda `project_id` (no la fila del proyecto).
  - `app/core/domain_api_client.py`: `DomainApiClient` (async, `X-Internal-Token`, un reintento ante errores de red; `DomainApiUnavailable` para red/timeout/5xx y `DomainApiError` para 4xx).
  - Tests: `tests/test_auth.py` (paridad de permisos con domain-api: tokens, usuario deshabilitado, cabecera de organización, superadmin, roles de proyecto, proyectos accesibles) y `tests/test_domain_api_client.py`.
- **domain-api:** `internal_api_token` opcional (sin él se rechaza toda petición interna); `app/modules/internal/` con `require_internal_service` y el router `/internal` (fuera de OpenAPI) con `GET /internal/ping`; tests en `tests/test_internal.py`; comentario de paridad en las dependencias de permisos.
- **main-app:** `src/lib/http/clients/rag-api.client.ts` y `VITE_RAG_API_URL` (`.env`, `.env.example`, `vite-env.d.ts`). Ya lo usan documentos, búsqueda, sugerencia de estimación, propuestas de bug, planificación y asistente (panel «Athena»).
- **Configuración:** `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `DOMAIN_API_URL`, `INTERNAL_API_TOKEN` y `DOMAIN_API_TIMEOUT_SECONDS` en `rag-api`; `INTERNAL_API_TOKEN` en domain-api. Los `.env` locales de ambos servicios ya tienen los mismos valores.

## Orden de implementación
Después de los pasos 1–4 de [entities-plan.md](./entities-plan.md) y antes de cualquier endpoint público de `rag-api`:
1. `rag-api`: limpieza de `main.py`; configuración; validación del JWT; dependencias de tenant y proyecto; `accessible_project_ids`; tests de paridad.
2. `domain-api`: `internal_api_token`, dependencia `InternalService` y router `/internal` (vacío al principio; cada caso de uso añade sus endpoints).
3. `rag-api`: cliente de `domain-api`.
4. `main-app`: `rag-api.client.ts` y `VITE_RAG_API_URL`.
