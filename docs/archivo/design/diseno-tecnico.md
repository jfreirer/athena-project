# Diseño técnico de Athena

> Documento de apoyo para la memoria del TFG (parte técnica) · Actualizado: 2026-10-25
> Estado: **implementado** salvo funcionalidades marcadas como *parciales* o *pendientes* · Migraciones head: `core` = `3f2dc72ed65e` (domain-api) · `rag` = `3b7f5f2c9e11` (rag-api)

Este documento reúne los diagramas de diseño de Athena y explica las decisiones que hay detrás, sobre todo las que no se deducen solo mirando los diagramas. Está pensado para trasladarse a la memoria; los apartados siguen el orden habitual de un capítulo de diseño: visión general, tecnologías, datos, clases, arquitectura, funciones de IA, API, pruebas, despliegue, alternativas y limitaciones.

**Documentos relacionados**

| Documento | Contenido |
|---|---|
| [`docs/domain/entity-plan.md`](../domain/entity-plan.md) | Referencia completa de las 14 tablas de `core`: columnas, restricciones, índices, reglas de borrado, migraciones y dependencias con rag-api |
| [`docs/rag/entities-plan.md`](../rag/entities-plan.md) | Diseño y estado del schema `rag` (entidades, cola, sincronización) |
| [`docs/rag/rag-api-access-plan.md`](../rag/rag-api-access-plan.md) | Autenticación de rag-api y comunicación entre servicios |
| [`docs/rag/storage-plan.md`](../rag/storage-plan.md) | Almacenamiento de documentos (Garage / S3, disco) |
| [`docs/rag/indexing-admin-plan.md`](../rag/indexing-admin-plan.md) | Pantalla «Indexación»: qué está indexado y exclusiones |
| [`docs/rag/assistant-plan.md`](../rag/assistant-plan.md), [`estimate-suggestion-plan.md`](../rag/estimate-suggestion-plan.md), [`bug-resolution-plan.md`](../rag/bug-resolution-plan.md), [`project-planning-plan.md`](../rag/project-planning-plan.md) | Diseño de cada función de IA |

---

## Índice de diagramas

Todos son ficheros de draw.io editables en `docs/design/`, exportados a PNG (para documentos de texto) y a PDF vectorial (para LaTeX) en `docs/design/img/`.

| # | Diagrama | Fichero (`.drawio`, `img/*.png`, `img/*.pdf`) | Apartado |
|---|---|---|---|
| 1 | Diseño relacional de `core`: tablas y asociaciones | `01-relacional-tablas-asociaciones` | [3.1](#31-schema-core-domain-api) |
| 2 | Diseño relacional de `core`: detalle de las tablas | `02-relacional-detalle-tablas` | [3.1](#31-schema-core-domain-api) |
| 3 | Diagrama de clases del dominio de gestión (domain-api) | `03-clases-principales` | [4.1](#41-dominio-de-gestión-domain-api) |
| 4 | Arquitectura del sistema (componentes y despliegue) | `04-arquitectura-sistema` | [5.1](#51-arquitectura-del-sistema) |
| 5 | domain-api: arquitectura en 3 capas y clases clave | `05-arquitectura-domain-api-capas` | [5.2](#52-domain-api-arquitectura-en-tres-capas) |
| 6 | Secuencia: crear una tarea (domain-api) | `06-secuencia-crear-tarea` | [5.4](#54-secuencia-de-una-petición-crear-una-tarea) |
| 7 | Diseño relacional de `rag`: tablas y asociaciones | `07-relacional-rag-tablas-asociaciones` | [3.2](#32-schema-rag-rag-api) |
| 8 | Diseño relacional de `rag`: detalle de las tablas | `08-relacional-rag-detalle-tablas` | [3.2](#32-schema-rag-rag-api) |
| 9 | Diagrama de clases de rag-api | `09-clases-rag` | [4.2](#42-documentos-índice-e-ia-rag-api) |
| 10 | rag-api: capas, worker e integraciones | `10-arquitectura-rag-api` | [5.5](#55-rag-api-capas-worker-e-integraciones) |
| 11 | Secuencia: propuesta de resolución de un bug | `11-secuencia-propuesta-resolucion-bug` | [6.5](#65-propuesta-de-resolución-de-un-bug) |
| 12 | Flujo de indexación (documentos y datos de `core`) | `12-flujo-indexacion` | [6.2](#62-indexación) |
| 13 | Diseño relacional de `rag` simplificado: detalle de tablas sin etiquetas de relación | `13-relacional-rag-detalle-tablas-simplificado` | [3.2](#32-schema-rag-rag-api) |
| 14 | Diseño relacional de `core` simplificado: detalle de tablas sin etiquetas de relación | `14-relacional-core-detalle-tablas-simplificado` | [3.1](#31-schema-core-domain-api) |
| 15 | Secuencia: asistente conversacional (pregunta y respuesta con contexto) | `15-secuencia-asistente-conversacional` | [6.8](#68-asistente-conversacional) |

---

## 1. Visión general

Athena es una aplicación web de **gestión de proyectos para varias organizaciones** (multi-tenant), con funciones de **inteligencia artificial** que se apoyan en el conocimiento acumulado de cada organización: sus proyectos, tareas, bugs resueltos, comentarios y documentación.

| Área | Funciones | Servicio |
|---|---|---|
| Organizaciones y usuarios | Inicio de sesión, perfil, organizaciones (un usuario puede pertenecer a varias), miembros y roles (`admin` / `member` / `contributor`, mostrados como «Administrador», «Project Manager» y «Miembro»), superadministrador de la plataforma | domain-api |
| Equipos | Equipos dentro de la organización y sus miembros | domain-api |
| Proyectos | Proyectos con clave (`ATH`), miembros con rol (`admin` / `member` / `viewer`), workflow de estados y transiciones configurable | domain-api |
| Trabajo | Épicas, tareas, bugs (con severidad y resolución) y subtareas numeradas por proyecto (`ATH-12`); tablero y backlog; estimaciones | domain-api |
| Seguimiento | Imputación de tiempo, informe de horas, comentarios e historial de cambios de cada tarea | domain-api |
| Documentación | Documentos de organización, proyecto o tarea, con carpetas, versiones y descarga | rag-api |
| IA | Búsqueda semántica; asistente conversacional (consulta sin guardar historial); sugerencia de estimación; propuestas de resolución de bugs a partir de bugs parecidos ya resueltos; planificación de un proyecto nuevo a partir de su descripción | rag-api |

El sistema se compone de una **SPA** (React) y **dos APIs REST** (Python, FastAPI) que comparten una base de datos PostgreSQL, cada una dueña de su schema (diagrama 4).

**Tamaño del código** (líneas, sin dependencias ni código generado):

| Parte | Aplicación | Tests | Migraciones |
|---|---|---|---|
| domain-api (Python) | 8.838 | 3.757 (240 casos) | 1.268 (15) |
| rag-api (Python) | 9.024 | 4.507 (221 casos) | 843 (4) |
| main-app (TypeScript/TSX) | 26.690 (de ellas 3.970 de componentes base de shadcn/ui) | — | — |

---

## 2. Tecnologías

| Capa | Tecnología (versión) | Uso |
|---|---|---|
| Front | React 19.2, TypeScript 6.0, Vite 8.1 | SPA |
| | TanStack Router 1.170 | Rutas por fichero, guardas, parámetros de búsqueda validados |
| | TanStack Query 5.101 | Caché de datos del servidor, mutaciones, sondeo |
| | shadcn/ui 4 sobre Base UI 1.6, Tailwind CSS 4.3, Phosphor Icons | Componentes e interfaz |
| | react-hook-form 7.89 + zod 4.6 | Formularios y validación |
| | Recharts 3.8, date-fns 4, react-day-picker 10 | Gráficas y fechas |
| | oxlint 1.71 | Análisis estático |
| Backend (ambas APIs) | Python 3.14, FastAPI 0.139.2 / 0.141.1, Uvicorn, Pydantic 2.13, pydantic-settings | API REST, validación, configuración |
| | SQLAlchemy 2.0.51 (asyncio) + asyncpg 0.31 | Acceso a datos asíncrono |
| | Alembic 1.18 | Migraciones (una cadena por servicio) |
| | PyJWT 2.15 | JWT HS256 (emitido por domain-api, validado por ambas) |
| | pytest 9 + pytest-asyncio + httpx | Pruebas |
| domain-api | pwdlib 0.3 (Argon2id) | Contraseñas |
| rag-api | pgvector 0.3 (cliente) | Tipo `vector` en SQLAlchemy |
| | google-genai 2.25 | LLM Gemini (chat y salida estructurada según el caso de uso) |
| | langchain-google-genai 4.4, langchain-text-splitters 1.1 | Vectores (embeddings) y troceado de texto |
| | pypdf 6.21, python-docx 1.2, openpyxl 3.1, python-pptx 1.0, filetype 1.2 | Extracción de texto y detección del tipo real de fichero |
| | aioboto3 15.5, httpx 0.28 | S3 asíncrono; llamadas a domain-api |
| Datos | PostgreSQL 18 + pgvector (imagen `pgvector/pgvector:pg18`) | Base de datos relacional y vectorial |
| Ficheros | Garage 2.4 (S3), o disco local | Almacenamiento de documentos |
| IA | Google Gemini: `gemini-embedding-001` (768 dimensiones) y `gemini-3.8-flash` | Vectores y generación |
| Herramientas | uv (Python), pnpm (Node), Docker Compose | Dependencias e infraestructura local |

**Por qué estas tecnologías:**
- **FastAPI + Pydantic:** validación declarativa, documentación OpenAPI automática e inyección de dependencias, que se usa para la autorización (apartado 5.2). Soporte nativo de `async`.
- **SQLAlchemy 2.0 asíncrono:** ORM maduro con un constructor de consultas tipado; permite escribir SQL complejo (subconsultas, `UPDATE … RETURNING`, `FOR UPDATE SKIP LOCKED`) sin escribir SQL como texto.
- **PostgreSQL + pgvector:** una sola base de datos para datos relacionales, JSON y vectores. Las búsquedas por similitud pueden filtrar por permisos en la misma consulta y los borrados en cascada llegan también a los vectores.
- **React + TanStack:** ecosistema estándar; TanStack Query resuelve caché, invalidación y sondeo sin un gestor de estado global.
- **Gemini:** un solo proveedor para vectores y generación, con salida JSON validada contra un esquema. Va detrás de una interfaz (`Embedder`, `LLM`), así que se puede cambiar.

---

## 3. Diseño relacional de la base de datos

Una sola base de datos PostgreSQL con dos schemas:

| Schema | Dueño | Tablas | Migraciones (`alembic_version`) |
|---|---|---|---|
| `core` | domain-api | 14 | 15, en `public.alembic_version` |
| `rag` | rag-api | 12 | 4, en `rag.alembic_version` |

### 3.1 Schema `core` (domain-api)

![Tablas y asociaciones de core](img/01-relacional-tablas-asociaciones.png)

*Diagrama 1. Vista de alto nivel: claves primarias y foráneas, cardinalidad (notación pata de gallo) y comportamiento al borrar (`ON DELETE`). En rojo, las relaciones que bloquean el borrado del padre.*

![Detalle de las tablas de core](img/02-relacional-detalle-tablas.png)

*Diagrama 2. Las mismas tablas con todas sus columnas, tipos, valores por defecto, valores de los enumerados y restricciones únicas compuestas.*

Versión simplificada del diagrama 2 (sin etiquetas en relaciones): `14-relacional-core-detalle-tablas-simplificado`.

#### Decisiones de diseño

| Tema | Decisión | Motivo |
|---|---|---|
| SGBD | PostgreSQL 18 con pgvector | Integridad referencial completa, `CHECK`, índices parciales y de expresión, JSONB, `uuidv7()` nativo y vectores en la misma base de datos |
| Claves primarias | `UUID` generado por la BD con `uuidv7()`; el nombre incluye la entidad (`task_id`) | No se pueden adivinar ni enumerar y no revelan volumen de negocio. La versión 7 es ordenable por tiempo, así que el índice B-tree crece por el final como con un entero |
| Multi-tenant | Base de datos y schema compartidos; cada tabla lleva `organization_id` | Ver «Multi-tenant» más abajo |
| Enumerados | `VARCHAR(20)` + `CHECK`, no enums nativos | Añadir un valor es un `ALTER … CHECK` trivial; un enum nativo no permite quitar valores |
| Borrado | Físico, con `CASCADE` / `RESTRICT` / `SET NULL` declarados en la BD | Las reglas de borrado viven en un solo sitio y se cumplen aunque se escriba sin pasar por la API. Los usuarios no se borran: se desactivan |
| Auditoría | `created_by` / `updated_by` / `added_by` → `users` con `RESTRICT` | Apuntan al usuario y no a su membresía, para que la autoría sobreviva a que la persona deje la organización |
| Fechas | `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP`; `updated_at` se actualiza en cada cambio real | Instantes absolutos. `updated_at` además es el cursor con el que rag-api detecta cambios (apartado 6.2) |
| Unicidad de nombres | Índices únicos sobre `lower(name)` | Evita «Backend» y «backend» sin cambiar lo que escribió el usuario |
| Historial | `task_events`, solo inserción, con `data JSONB` | Guarda instantáneas (nombres, no ids): el historial se sigue leyendo bien aunque luego se renombre o borre el estado o el usuario |
| Numeración de tareas | Contador `projects.task_counter` y `UNIQUE (project_id, number)` | Identificadores legibles (ATH-12) que nunca se reutilizan; el contador se incrementa con un `UPDATE … RETURNING` atómico |
| Resolución de bugs | Campos opcionales `resolution`, `root_cause`, `resolution_summary`, `fixed_in_version` en `bug_details` | Documentar cómo se arregló un bug alimenta las propuestas de resolución de bugs futuros. Son opcionales para no frenar el cierre |

#### Multi-tenant: por qué un schema compartido

Se valoraron tres modelos:

1. **Una BD por organización:** aislamiento máximo, pero cada alta crea una BD y cada migración hay que aplicarla N veces.
2. **Un schema por organización:** mismo problema de migraciones y peor rendimiento del catálogo con muchas organizaciones.
3. **Schema compartido con `organization_id` (elegido):** una sola migración y un solo pool de conexiones; un usuario es global y entra en cada organización con una membresía.

El riesgo de este modelo es mezclar datos de distintas organizaciones por un error de código. Se mitiga en dos niveles:

- **En la BD:** las FKs entre tablas de una organización son **compuestas** e incluyen `organization_id` o `project_id`. Por ejemplo, `project_members (user_id, organization_id) → memberships (user_id, organization_id)` impide añadir a un proyecto a alguien que no pertenece a su organización, aunque el código lo intente. Por eso hay restricciones únicas aparentemente redundantes con la PK (`uq_projects_project_organization`, `uq_comments_comment_organization`…): son el destino de esas FKs, incluidas las que llegan desde `rag`.
- **En la aplicación:** toda consulta filtra por la organización o el proyecto del contexto de seguridad (apartado 5.2), nunca por valores del cuerpo de la petición.

No se usa Row Level Security de PostgreSQL: habría que fijar la organización en cada conexión del pool y las FKs compuestas ya cubren la integridad.

#### Detalles no evidentes

- **Herencia de tareas en una sola tabla.** Épica, tarea, bug y subtarea comparten `core.tasks` con el discriminador `type`; lo exclusivo de los bugs va en `bug_details` (1:1). Ver 4.1.
- **Restringir una FK según el tipo de la fila referenciada.** `bug_details.task_type` solo puede valer `'bug'` (`CHECK`) y forma parte de la FK `(task_id, task_type, organization_id) → tasks (task_id, type, organization_id)`: la BD rechaza detalles de bug en una tarea de otro tipo. `time_entries` hace lo mismo para impedir imputar horas a una épica. Funciona porque el tipo es inmutable.
- **`ON DELETE SET NULL (assignee_id)`** (PostgreSQL 15+). La FK del asignado es compuesta `(project_id, assignee_id) → project_members`; con la lista de columnas solo se limpia el asignado, no `project_id`.
- **`NO ACTION` en el estado de una tarea** (y no `RESTRICT`): se comprueba al final de la sentencia, así que no se puede borrar un estado en uso, pero borrar el proyecto entero sí borra a la vez tareas y estados.
- **Un único estado inicial por proyecto:** índice único parcial `(project_id) WHERE is_initial`.
- **Comentarios de proyecto o de tarea** en la misma tabla: con `MATCH SIMPLE`, la FK `(task_id, project_id)` no se comprueba cuando `task_id` es nulo.

### 3.2 Schema `rag` (rag-api)

![Tablas y asociaciones de rag](img/07-relacional-rag-tablas-asociaciones.png)

*Diagrama 7. Tablas de `rag` y sus FKs hacia `core` (en gris, solo las claves que se usan).*

![Detalle de las tablas de rag](img/08-relacional-rag-detalle-tablas.png)

*Diagrama 8. Detalle de columnas de las tablas de `rag`, incluyendo documentos, indexación, colas de IA (el asistente ya no guarda conversaciones: el diagrama aún muestra `assistant_conversations` y `assistant_messages`, eliminadas por la migración `8c41d7a9b5e2`). Complementa el diagrama de clases (9) y [`docs/rag/assistant-plan.md`](../rag/assistant-plan.md).*

Versión simplificada del diagrama 8 (sin etiquetas en relaciones): `13-relacional-rag-detalle-tablas-simplificado`.

| Tabla | Contenido |
|---|---|
| `folders` | Carpetas jerárquicas de documentos, de la organización o de un proyecto |
| `documents` | Documento con alcance `organization` \| `project` \| `task`, título y versión actual e indexada |
| `document_versions` | Cada fichero subido: clave en el almacenamiento, nombre, tipo, tamaño, SHA-256, estado de indexación |
| `chunks` | Fragmentos de texto indexados, de cualquier fuente: documento, proyecto, tarea, comentario o historial de tarea; con sus lexemas en español (`content_tsv`, índice GIN) para la búsqueda por palabras |
| `chunk_embeddings` | Vector de 768 dimensiones de cada fragmento, por modelo, con índice HNSW |
| `ingestion_jobs` | Cola de indexación (subidas de documentos y cambios en `core`) |
| `sync_cursors` | Hasta dónde se ha leído cada fuente de `core` (un registro por tipo) |
| `bug_resolution_suggestions` | Petición de propuesta para un bug, su estado en la cola y el resultado |
| `bug_resolution_feedback` | Valoración (útil / no útil) de cada usuario a una propuesta |
| `project_plan_drafts` | Borrador de planificación de un proyecto nuevo, su estado en la cola, el resultado y el plan aplicado |

#### Decisiones de diseño

| Tema | Decisión | Motivo |
|---|---|---|
| Ubicación | Misma BD que `core`, schema propio y cadena de Alembic propia (`rag.alembic_version`); `alembic/env.py` de cada servicio solo mira su schema | Cada servicio evoluciona su modelo de forma independiente, pero se pueden declarar FKs reales entre schemas |
| Integridad entre servicios | FKs reales y compuestas hacia `core` (`(project_id, organization_id)`, `(task_id, project_id)`, `(comment_id, organization_id)`) con `CASCADE` | Si se borra un proyecto, tarea o comentario en domain-api, desaparecen también sus documentos, fragmentos, vectores y propuestas, sin código de sincronización. Las tablas de `core` se declaran en rag-api como «externas» (`external_tables.py`), solo para las FKs y lecturas |
| Índice único y polimórfico | Una sola tabla `chunks` para todas las fuentes, con `source_type` y una columna por tipo de fuente; un `CHECK` obliga a rellenar solo las del tipo; `source_key` es una columna generada con el id de la fuente | Una sola consulta k-NN busca en documentos, tareas y comentarios a la vez, filtrando por tipo si hace falta; y cada fragmento conserva su FK real, así que el borrado en cascada funciona |
| Vectores aparte | `chunk_embeddings` separada de `chunks`, con `embedding_model` y `UNIQUE (chunk_id, embedding_model)` | Permite volver a generar los vectores con otro modelo sin tocar el texto |
| Columnas copiadas | `organization_id`, `project_id`, `source_type`… se copian en `chunk_embeddings` | El filtro de permisos se aplica durante el recorrido del índice HNSW, sin un join previo |
| Índice vectorial | HNSW con distancia coseno; 768 dimensiones (`output_dimensionality` de Gemini) y vectores normalizados | HNSW no necesita entrenamiento previo (a diferencia de IVFFlat) y funciona bien con inserciones continuas. 768 dimensiones reduce a la cuarta parte el espacio respecto a 3072 con poca pérdida |
| Ficheros | La BD solo guarda la referencia (`storage_key`, tamaño, tipo, SHA-256) | Los ficheros van a un almacenamiento de objetos; la BD no crece con binarios y las descargas no pasan por la API |
| Versiones | `documents.current_version_id` e `indexed_version_id` apuntan a `document_versions` (FKs circulares creadas con `use_alter`, `ON DELETE SET NULL (columna)`) | Se puede subir una versión nueva mientras se sigue buscando sobre la anterior; al indexarla, se sustituyen todos los fragmentos de una vez |
| Colas en tabla | `ingestion_jobs`, `bug_resolution_suggestions` y `project_plan_drafts` tienen estado, etapa, intentos, `run_after` y lease (`locked_at`, `locked_by`) | La fila es a la vez el dato y su trabajo pendiente; sin broker de mensajes (apartado 5.5). Índices parciales `WHERE status = 'pending'` para que el worker encuentre el trabajo rápido, y un índice único parcial que impide dos trabajos activos para la misma fuente |
| Resultados de IA | En JSONB (`similar_bugs`, `proposals`, `references`, `proposal`) con su trazabilidad (`input_snapshot`, `llm_model`, `prompt_version`, tokens) | Son documentos de solo lectura con estructura variable que se muestran tal cual; se validan con Pydantic al escribirlos. La trazabilidad permite auditar y comparar versiones del prompt |
| Permisos congelados | `allowed_project_ids UUID[]` guardado al pedir una propuesta o un borrador | El worker trabaja en segundo plano sin el token del usuario; nunca busca fuera de lo que el usuario podía ver al pedirlo |
| Nombres de carpeta | Índice único `(organization_id, project_id, parent_id, lower(name)) NULLS NOT DISTINCT` (PostgreSQL 15+) | Sin `NULLS NOT DISTINCT`, dos carpetas raíz (`parent_id` nulo) con el mismo nombre no chocarían |

### 3.3 Reglas entre schemas

- **Orden de migraciones:** primero `core` y después `rag`. La primera migración de `rag` necesita `core` en `f4dfa08be1ff` (restricción única de comentarios) y la de propuestas, en `3f2dc72ed65e` (campos de resolución). Para bajar `core` por debajo de `f4dfa08be1ff` hay que deshacer antes las de `rag`.
- **Borrar una organización** sigue bloqueado mientras tenga filas en cualquiera de los dos schemas (`RESTRICT`).
- **Ficheros:** el `CASCADE` borra las filas, no los ficheros. El worker ejecuta cada 24 h un recolector que borra del almacenamiento los objetos sin fila en `document_versions` (con 24 h de margen).
- La tabla completa de FKs entre schemas está en [`entity-plan.md` › Dependencias externas](../domain/entity-plan.md#dependencias-externas).

---

## 4. Diagramas de clases

### 4.1 Dominio de gestión (domain-api)

![Diagrama de clases de domain-api](img/03-clases-principales.png)

*Diagrama 3. Clases persistentes de `app/modules/*/models.py`, enumerados y relaciones. No se muestran `created_at` / `updated_at` ni las columnas de auditoría.*

Notación:
- **Asociación** (línea simple): objetos independientes, por ejemplo un `User` autor de varios `Comment`.
- **Composición** (rombo relleno): la parte no existe sin el todo y se borra con él (`ON DELETE CASCADE`), por ejemplo `Project ◆— WorkflowStatus`.
- **Agregación** (rombo hueco): un `Epic` agrupa `Task`s y `Bug`s, pero al borrarlo sus hijos sobreviven (el servicio los desvincula).
- **Generalización** (triángulo hueco): `WorkItem` y sus cuatro subtipos.
- **Atributo derivado** (`/total_estimate`, `/logged_minutes`, `/key`): se calcula en las consultas, no se guarda.

Decisiones:
- **Jerarquía `WorkItem` → Epic / Task / Bug / Subtask `{complete, disjoint}`** con persistencia en **tabla única** (*single table inheritance*): una clase ORM `Task` con discriminador `type`, más `BugDetails` (1:1) para lo exclusivo de los bugs, incluida su resolución (`BugResolution`). Se descartó una tabla por subtipo porque comparten casi todo, comparten numeración y se listan juntos en el tablero.
- **Reglas de la jerarquía** (`PARENT_TYPES`): una épica no tiene padre; una tarea o un bug pueden colgar de una épica; una subtarea cuelga siempre de una tarea o un bug. Parte la comprueba la BD (`ck_tasks_parent`) y parte el servicio.
- **`Membership` como clase asociación** entre `User` y `Organization`, con `role`. `TeamMember` y `ProjectMember` dependen de la membresía: quitar a alguien de la organización lo quita en cascada de sus equipos y proyectos.
- **Herencia técnica:** todas heredan de `Base` (`DeclarativeBase`); las «tenant», además, de `OrganizationScopedMixin`, que añade `organization_id` con su FK e índice.
- **Sin navegación ORM (`relationship()`):** en SQLAlchemy asíncrono, acceder a una relación no cargada falla, y la carga perezosa ocultaría consultas N+1. Los repositorios traen lo necesario con joins explícitos (5.3).
- **Modelo de dominio de datos + capa de servicios:** las entidades solo tienen datos y las reglas de negocio están en los servicios, porque casi todas necesitan consultar otras tablas (permisos, transiciones del workflow). Los enumerados de rol sí tienen comportamiento (`level`, `at_least()`).

### 4.2 Documentos, índice e IA (rag-api)

![Diagrama de clases de rag-api](img/09-clases-rag.png)

*Diagrama 9. Clases de `rag`, objetos de valor guardados en JSONB y su relación con las entidades de `core` («core»).*

Decisiones:
- **Asociación polimórfica con `{xor}`:** un `Chunk` (y un `IngestionJob`) pertenece a exactamente una fuente: una `DocumentVersion`, un `Project`, un `WorkItem` (la tarea o su historial) o un `Comment`. Se modela con una FK por tipo y un `CHECK`, en lugar de una FK genérica (`source_id` sin FK), para conservar la integridad referencial y el borrado en cascada.
- **«cola» y `TrabajoEnCola`:** `IngestionJob`, `BugResolutionSuggestion` y `ProjectPlanDraft` comparten los atributos y operaciones de un trabajo en cola. No hay una clase base en el código (cada tabla repite las columnas); la clase genérica `TableQueue[M]` implementa las operaciones (`claim`, `set_stage`, `finish`, `fail`, `recover_expired_leases`) para cualquier modelo con esas columnas. El diagrama lo muestra como una interfaz conceptual.
- **Objetos de valor en JSONB** (`SimilarBug`, `Proposal`, `ProposedEpic`, `ProposedTask`, `EstimateSuggestion`): no tienen identidad propia ni se consultan por separado; se guardan dentro de la entidad que los produce y se validan con esquemas Pydantic.
- **`SyncCursor`** no es «tenant»: es un registro global por tipo de fuente (`project`, `task`, `comment`, `task_history`).

---

## 5. Arquitectura

### 5.1 Arquitectura del sistema

![Arquitectura del sistema](img/04-arquitectura-sistema.png)

*Diagrama 4. Componentes, procesos, protocolos y almacenamiento.*

| Componente | Proceso / puerto (desarrollo) | Responsabilidad |
|---|---|---|
| main-app | Navegador (Vite :5173) | Interfaz de usuario |
| domain-api | Uvicorn :8000 | API de gestión; emite los JWT; dueño de `core` |
| rag-api (API) | Uvicorn :8001 | Documentos, búsqueda y funciones de IA; dueño de `rag` |
| rag-api (worker) | `python -m app.worker`, una o varias instancias | Indexación, sincronización con `core`, generación con IA y mantenimiento |
| PostgreSQL 18 + pgvector | Docker :54320 | Datos de ambos servicios |
| Garage | Docker :3900 (S3) | Ficheros de los documentos |
| Google Gemini | Servicio externo (HTTPS) | Vectores y generación de texto |

**Decisiones:**
- **SPA + APIs REST desacopladas.** El front solo conoce los contratos HTTP/JSON (documentados con OpenAPI). Tiene un cliente HTTP por API, con la misma sesión.
- **Dos servicios backend.** La IA tiene otro ciclo de vida, dependencias pesadas, trabajo en segundo plano y un coste por uso; separarla permite desplegarla, escalarla o desactivarla sin tocar la gestión. Si rag-api no responde, el resto de la aplicación sigue funcionando (el front trata sus errores como no bloqueantes).
- **Base de datos compartida, schemas separados.** Evita duplicar datos entre servicios y da integridad referencial real; a cambio, ambos servicios dependen del modelo de `core` (apartado 3.3).
- **Un solo inicio de sesión.** domain-api emite el JWT (HS256, 8 h, `sub` = id del usuario) y rag-api lo valida con el mismo secreto. No hay *refresh token* (decisión de simplicidad): el front cierra la sesión al expirar.
- **Organización activa en la cabecera `X-Organization-Id`**, no en el token: cambiar de organización no obliga a pedir otro token; ambas APIs comprueban la membresía en cada petición.
- **Trabajo pesado fuera de la petición (con una excepción actual).** Lo que tarda segundos o depende de servicios externos (indexar; LLM en propuestas de bug y planificación) se encola en PostgreSQL y lo hace el worker; la API responde `202 Accepted` y el front sondea. El asistente conversacional mantiene hoy un endpoint síncrono.
- **Todo asíncrono** (FastAPI + asyncpg): mientras una petición espera a la BD o a Gemini, el proceso atiende otras. Lo que consume CPU (Argon2, extracción de texto) se ejecuta en un hilo aparte.

### 5.2 domain-api: arquitectura en tres capas

![Arquitectura en capas de domain-api](img/05-arquitectura-domain-api-capas.png)

*Diagrama 5. Ejemplo con el módulo `tasks`; el resto de módulos siguen la misma estructura.*

El código se organiza **por módulo funcional** (`app/modules/<módulo>`) y, dentro de cada uno, **por capa**:

| Capa | Ficheros | Responsabilidad | Clases clave |
|---|---|---|---|
| Presentación | `router.py`, `schemas.py`, `dependencies.py` | Rutas HTTP, validación de entrada y salida, autenticación y autorización, traducción de errores a códigos HTTP, **commit** | `APIRouter`, esquemas Pydantic, `TenantContext`, `ProjectContext` |
| Negocio | `service.py`, `exceptions.py`, `activity/recorder.py` | Reglas del dominio, coordinación de repositorios, SAVEPOINTs, historial | `TaskService`, `ProjectService`, `WorkflowService`, `MembershipService`, `AuthService`, `ActivityRecorder` |
| Acceso a datos | `repository.py`, `models.py` | Construir y ejecutar las consultas; mapeo objeto-relacional | `TaskRepository`, `ProjectRepository`…, modelos ORM |
| Transversal | `app/core` | Configuración, motor y sesión de BD, seguridad, paginación y búsqueda | `Settings`, `AsyncSessionLocal`, `get_db`, `encode_jwt`, `contains`, `order_by` |

Módulos: `auth`, `users`, `organizations`, `memberships`, `teams`, `projects`, `workflows`, `tasks`, `time_entries`, `comments`, `activity`, `planning` y `internal`. Los dos últimos no tienen modelos propios:
- **`planning`** (`POST /projects/from-plan`) crea un proyecto con sus épicas y tareas en una transacción, reutilizando `ProjectService` y `TaskService` (las mismas validaciones que la creación manual).
- **`internal`** (`/internal/*`) expone a rag-api consultas de solo lectura (`InternalRepository`), autenticadas con un token de servicio y ocultas en OpenAPI.

**Reglas:**
- **Las dependencias solo apuntan hacia abajo:** router → service → repository → models. `app/core` no importa módulos de dominio.
- **La capa de negocio no conoce HTTP:** lanza excepciones de dominio (`TaskNotFound`, `TransitionNotAllowed`…) y el router decide el código (404, 409, 422…). Así se reutiliza desde los scripts de línea de comandos (`create_user`, `set_superadmin`).
- **La autorización se declara en la firma del endpoint** con la inyección de dependencias de FastAPI. Si falla, la petición termina antes de entrar en la función:

  | Dependencia | Comprueba | Resultado |
  |---|---|---|
  | `CurrentUser` | JWT válido y usuario activo | `User` (401 / 400) |
  | `CurrentTenant` | `X-Organization-Id` y membresía (un superadmin pasa siempre) | `TenantContext` (400 / 403) |
  | `AdminTenant` / `SuperAdmin` | rol `admin` en la organización / superadmin | 403 |
  | `ProjectViewer` · `ProjectContributor` · `ProjectAdmin` | el proyecto es de la organización y el usuario tiene un rol ≥ `viewer` · `member` · `admin` en él (un admin de la organización los tiene todos) | `ProjectContext` (404 / 403) |

- **No revelar qué existe:** un proyecto de otra organización, o uno que el usuario no puede ver, devuelve 404 como uno inexistente; una organización a la que no se pertenece devuelve 403 tanto si existe como si no.

### 5.3 Cómo se hacen las consultas

En un proyecto Java con Hibernate se indicaría si se usa `HibernateTemplate`, la API Criteria o JPQL. El equivalente en Athena es **SQLAlchemy 2.0, estilo 2.0 y asíncrono**: cada repositorio construye la sentencia con el constructor de consultas (`select()`, `update()`, `delete()`, `join`, subconsultas) y la ejecuta con `await session.execute(...)`. No se escribe SQL como texto en la aplicación (salvo la consulta vectorial de rag-api, con parámetros), así que todos los valores van como parámetros.

Numerar una tarea nueva de forma atómica (`tasks/repository.py`):

```python
async def next_number(self, project_id: uuid.UUID) -> int:
    result = await self.db.execute(
        update(Project)
        .where(Project.project_id == project_id)
        .values(task_counter=Project.task_counter + 1, updated_at=Project.updated_at)
        .returning(Project.task_counter)
    )
    return result.scalar_one()
```

Un listado trae en **una sola consulta** la tarea, su estado, su padre, el asignado, los detalles de bug y varios contadores (sin N+1):

```python
# Simplificado de TaskRepository._rows() y TaskRepository.list()
select(Task, Status, Parent, ParentStatus, User, BugDetails,
       children.scalar_subquery(), done_children.scalar_subquery(),
       _logged_minutes(), _total_estimate(), comments_count)
.join(Status, Status.status_id == Task.status_id)
.outerjoin(Parent, Parent.task_id == Task.parent_id)
.outerjoin(BugDetails, BugDetails.task_id == Task.task_id)
.where(*filters).order_by(*order).limit(limit).offset(offset)
```

La búsqueda por similitud de rag-api (`search/service.py`), con el filtro de permisos dentro del recorrido del índice HNSW:

```sql
SET LOCAL hnsw.iterative_scan = relaxed_order;  -- sigue buscando si el filtro descarta vecinos
SET LOCAL hnsw.ef_search = 100;
WITH nearest AS MATERIALIZED (
  SELECT c.chunk_id, c.content, …, e.embedding <=> CAST(:vector AS vector) AS distance
  FROM rag.chunk_embeddings e JOIN rag.chunks c ON c.chunk_id = e.chunk_id
  WHERE e.organization_id = :organization_id
    AND e.embedding_model = :embedding_model
    AND (e.project_id = ANY(:visible_project_ids) OR e.project_id IS NULL)
    [AND filtros opcionales: tipo de fuente, proyecto, tarea, documento, tipo de tarea]
  ORDER BY e.embedding <=> CAST(:vector AS vector) LIMIT :limit
) SELECT * FROM nearest ORDER BY distance
```

| Aspecto | Solución |
|---|---|
| Sesión | Una `AsyncSession` por petición (`get_db`, inyectada con `Depends`), con `expire_on_commit=False` |
| Relaciones | Sin `relationship()` ni carga perezosa; joins explícitos y alias (`aliased(Task)` para el padre) |
| Filtros, orden y paginación | Objetos de consulta (`TaskFilters`, `Sorting`, `PaginationParams`) traducidos a `WHERE` / `ORDER BY` / `LIMIT … OFFSET`; total con un `COUNT` aparte; siempre con desempate para que las páginas sean estables |
| Búsqueda de texto | `contains()`: `ILIKE '%…%'` escapando los comodines |
| Aislamiento | Toda consulta filtra por `organization_id` / `project_id` del contexto de seguridad |
| Concurrencia | `UPDATE … RETURNING` (numeración); `SELECT … FOR UPDATE` (no dejar una organización sin administradores); `FOR UPDATE SKIP LOCKED` (colas); restricciones únicas + SAVEPOINT (duplicados por carrera) |

**Transacciones (unidad de trabajo por petición):**
1. `get_db()` abre la sesión; la primera consulta inicia la transacción.
2. Los repositorios **nunca** hacen commit: añaden objetos y hacen `flush`.
3. Los servicios envuelven en un **SAVEPOINT** (`async with db.begin_nested()`) las escrituras que pueden chocar con otra petición. Un `IntegrityError` solo deshace el SAVEPOINT y se traduce a una excepción de dominio con un mensaje claro.
4. El router hace `await db.commit()` al final. Si algo falla antes, la sesión se cierra sin commit y PostgreSQL deshace todo.
5. En rag-api, el worker hace commit al final de cada etapa y evita esperar a Gemini o a domain-api con una transacción abierta. Excepción actual: el endpoint síncrono del asistente (`POST /assistant/query`) mantiene la transacción de la petición hasta el commit final, también durante las llamadas externas (limitación recogida en el apartado 11).

**Equivalencias con Java/Spring + Hibernate:**

| Java / Spring + Hibernate | Athena |
|---|---|
| `Session` / `EntityManager` | `AsyncSession` (SQLAlchemy) |
| `HibernateTemplate` / Criteria / JPQL | Constructor de consultas de SQLAlchemy 2.0 en los repositorios |
| DAO / `@Repository` | Clases `*Repository` |
| `@Service` + `@Transactional` | Clases `*Service` + commit en el router y `begin_nested()` para SAVEPOINTs |
| `@RestController` | `APIRouter` |
| DTO + Bean Validation | Esquemas Pydantic |
| Filtro de Spring Security / `@PreAuthorize` | Dependencias `CurrentUser`, `CurrentTenant`, `ProjectContributor`… |
| `@ControllerAdvice` | Traducción de excepciones de dominio en cada router |
| Flyway / Liquibase | Alembic |
| `@MappedSuperclass` | `OrganizationScopedMixin` |
| `@Inheritance(strategy = SINGLE_TABLE)` | Tabla `tasks` con discriminador `type` |
| Interfaz + `@Primary` / `@MockBean` | `Protocol` + `Depends` / `app.dependency_overrides` |
| Spring Batch / cola JMS | Tabla de trabajos + worker con `FOR UPDATE SKIP LOCKED` |

### 5.4 Secuencia de una petición: crear una tarea

![Secuencia crear tarea](img/06-secuencia-crear-tarea.png)

*Diagrama 6. `POST /projects/{id}/tasks` por todas las capas de domain-api, con las sentencias SQL que se envían.*

1. **Autenticación y autorización en las dependencias:** JWT, membresía en la organización de la cabecera y rol en el proyecto (401 / 403 / 404 sin ejecutar el endpoint).
2. **Negocio:** validaciones (padre, asignado, estado), estado inicial del workflow, SAVEPOINT, número con `UPDATE … RETURNING` (bloquea la fila del proyecto hasta el commit: dos altas simultáneas nunca obtienen el mismo número), `INSERT` de la tarea, su evento de historial y, si es un bug, sus detalles.
3. **Respuesta:** una consulta con joins devuelve la tarea completa, el router hace `COMMIT` y responde `201`; el front invalida su caché.

### 5.5 rag-api: capas, worker e integraciones

![Arquitectura de rag-api](img/10-arquitectura-rag-api.png)

*Diagrama 10. Un mismo paquete con dos puntos de entrada: la API y el worker.*

| Capa | Contenido |
|---|---|
| Presentación | Routers `documents`, `search`, `assistant`, `estimates`, `bug_resolution`, `planning` (y `/storage/local/*` con almacenamiento en disco); dependencias de autenticación; middleware de límite de subida (413 antes de leer el cuerpo) y CORS |
| Negocio | `DocumentService` / `FolderService`, `vector_search` / `similar_tasks`, `suggest_estimates`, `BugResolutionService` + `generate()`, `PlanningService` + `generate()`, indexación (`ingest`, `sync`) |
| Acceso a datos | Repositorios, consulta k-NN, `AccessRepository` (lee `core`), colas (`jobs.py`, `TableQueue[M]`), `store.replace_chunks` |
| Integraciones | Interfaces (`Protocol`) con su implementación: `StorageBackend` (`LocalStorage`, `S3Storage`), `Embedder` (`GeminiEmbedder`), `LLM` (`GeminiLLM`), `EffortSource` / `BugSource` / `StructureSource` (`DomainApiClient`) |

**Worker** (`app/worker.py`). Repite pasadas; en cada una:
1. recupera trabajos cuyo lease (15 min) ha caducado (un worker que murió a medias);
2. cada 60 s, sondea `core` en busca de cambios;
3. procesa hasta 2 documentos, 50 fuentes de `core`, 2 propuestas de bugs y 1 borrador de planificación;
4. cada 24 h, borra ficheros huérfanos y borradores caducados (30 días);
5. si no había trabajo, espera 2 s. Con `SIGINT` / `SIGTERM` termina la pasada en curso y sale.

**Cola en PostgreSQL.** Cada worker reclama trabajos así (simplificado de `indexing/jobs.py`; `TableQueue` hace lo mismo para las otras dos tablas):

```sql
UPDATE rag.ingestion_jobs
SET status = 'processing', attempts = attempts + 1, locked_at = now(), locked_by = :worker, …
WHERE ingestion_job_id IN (
  SELECT ingestion_job_id FROM rag.ingestion_jobs
  WHERE status = 'pending' AND run_after <= now() AND attempts < max_attempts
  ORDER BY run_after, ingestion_job_id LIMIT :limit
  FOR UPDATE SKIP LOCKED)
RETURNING ingestion_job_id
```

`SKIP LOCKED` hace que varios workers se repartan los trabajos sin esperarse ni repetir ninguno. Errores transitorios (Gemini o domain-api no responden) → vuelve a `pending` con espera exponencial (30 s · 2^(n−1), máximo 3 intentos); errores definitivos (fichero sin texto, 4xx de domain-api) → `failed` sin reintento.

**Patrones:**
- **Puertos y adaptadores (inyección de dependencias):** la lógica depende de interfaces. La API las inyecta con `Depends`; el worker las crea al arrancar; los tests usan versiones falsas (`tests/fakes.py`), así que ninguna prueba llama a Gemini ni a domain-api.
- **Tabla como cola** (*transactional outbox* simplificado): encolar es un `INSERT` en la misma transacción que el dato. Los documentos subidos no se encolan por defecto (la versión queda `not_indexed`): un administrador los encola desde «Indexación». Solo una versión nueva de un documento ya indexado o en cola se encola al subirla.
- **Idempotencia:** un único trabajo activo por fuente (índice único parcial con `ON CONFLICT DO NOTHING`); los resultados se escriben solo si la fila sigue en `generating` (si el usuario descartó un borrador mientras se generaba, el resultado se tira).

### 5.6 Comunicación y seguridad entre servicios

| Canal | Autenticación | Notas |
|---|---|---|
| Navegador → domain-api | `Authorization: Bearer <JWT>` + `X-Organization-Id` | Login OAuth2 *password flow* en `POST /auth/token` |
| Navegador → rag-api | El mismo JWT y la misma cabecera | rag-api valida el JWT con el secreto compartido y aplica las mismas reglas de acceso leyendo `core` (`users`, `memberships`, `projects`, `project_members`). Un conjunto de tests comprueba que responde igual que domain-api |
| rag-api → domain-api | `X-Internal-Token` (token de servicio, comparación en tiempo constante) | `/internal/*`, oculto en OpenAPI, solo lectura. No usa el JWT del usuario porque el worker llama en segundo plano, cuando el token puede haber caducado; por eso rag-api envía siempre la organización y los proyectos ya autorizados y domain-api filtra por ellos. En producción, `/internal/*` solo debe ser accesible desde la red interna |
| Navegador → almacenamiento | URL prefirmada (S3) o firmada con HMAC (disco), válida 5 min | Las descargas no pasan por la API |
| rag-api → Gemini | Clave de API | Timeout de 180 s en generación |

**Otras medidas de seguridad:**
- **Contraseñas** con Argon2id; si el email no existe se verifica un hash ficticio para que el tiempo de respuesta no revele qué emails existen; los hashes antiguos se recalculan al iniciar sesión.
- **Subidas:** límite de 50 MB comprobado antes de leer el cuerpo; el tipo se detecta por el contenido (no por la extensión) y solo se aceptan PDF, DOCX, XLSX, PPTX, Markdown, texto y CSV; el nombre del fichero nunca forma parte de la ruta de almacenamiento.
- **LLM:** en propuestas de bugs y planificación, los contextos se delimitan como datos y la salida se valida contra esquema, descartando citas fuera de contexto. En el asistente conversacional actual no hay validación estricta de citas ni separación formal con etiquetas `<datos>` en todos los fragmentos (limitación recogida en el apartado 11).
- **Coste:** límites por usuario y hora (20 propuestas de bug, 10 borradores de planificación) y caché de propuestas por hash de la entrada (24 h).

### 5.7 Front (main-app)

| Capa | Carpeta | Responsabilidad |
|---|---|---|
| Rutas | `src/routes` | Rutas por fichero (TanStack Router); `beforeLoad` con guardas de sesión y permisos; filtros, paginación y pestañas validados en la URL |
| Páginas y componentes | `src/pages/<área>`, `src/components` | Pantallas (proyectos, tablero, backlog, detalle de tarea, búsqueda semántica, documentos, planificación, equipos, miembros, perfil, administración) y componentes compartidos (entre ellos la barra lateral del asistente, `assistant-sidebar`) |
| Hooks de datos | `src/hooks/queries/<área>` | `useQuery` / `useMutation` con claves que incluyen la organización activa; invalidación tras cada mutación; sondeo (`refetchInterval`) mientras hay trabajos de IA o documentos indexándose |
| Servicios | `src/services/<área>` | Llamadas a las APIs y conversión DTO (snake_case) → modelo (camelCase) |
| Infraestructura | `src/lib/http`, `src/lib/auth`, `src/lib/organizations`, `src/lib/permissions.ts` | Clientes HTTP (`domainApiClient`, `ragApiClient`), sesión (JWT en `localStorage`, cierre al expirar), organización activa y matriz de permisos de la UI |

- Los permisos del front solo deciden qué se muestra; las APIs vuelven a validarlo todo.
- Las llamadas a rag-api se tratan como opcionales: la sugerencia de estimación tiene un timeout de 10 s y, si rag-api no responde, el resto de la pantalla funciona.
- Variables de entorno: `VITE_DOMAIN_API_URL`, `VITE_RAG_API_URL`. Interfaz en español (`Intl` con `es-ES`).

---

## 6. Funciones de inteligencia artificial

### 6.1 Resumen

| Función | Endpoint (rag-api) | Permiso | Modo | ¿LLM? | Persistencia |
|---|---|---|---|---|---|
| Documentación | `/documents`, `/folders` | lectura / escritura según el alcance | síncrono (+ indexación en cola) | No | `folders`, `documents`, `document_versions` + fichero |
| Búsqueda semántica | `POST /search` + pantalla `/search` | miembro de la organización | síncrono | No | — |
| Asistente conversacional | `/assistant/query` | miembro de la organización | síncrono | Sí | Ninguna (no guarda conversaciones) |
| Sugerencia de estimación | `POST /projects/{id}/estimate-suggestions` | `ProjectContributor` | síncrono | No | — |
| Propuesta de resolución de bug | `/projects/{id}/tasks/{n}/resolution-suggestions` | `ProjectContributor` (pedir), `ProjectViewer` (ver, valorar) | cola + sondeo | Sí | `bug_resolution_suggestions`, `bug_resolution_feedback` |
| Planificación de proyecto | `/project-plan-drafts` | miembro de la organización, «Project Manager» o admin (solo su autor) | cola + sondeo | Sí (estructura); las horas, sin LLM | `project_plan_drafts`; el proyecto se crea en domain-api |

Todas se basan en el mismo **índice semántico** y comparten la misma idea: **recuperar casos parecidos de la propia organización y razonar sobre ellos** (*retrieval-augmented generation*), en lugar de pedir al modelo que responda solo con su conocimiento general.

### 6.2 Indexación

![Flujo de indexación](img/12-flujo-indexacion.png)

*Diagrama 12. Cómo se construye y mantiene al día `rag.chunks` + `rag.chunk_embeddings`.*

- **Entrada A, documentos:** al subir un fichero (o una versión nueva) se guarda en el almacenamiento y, en una transacción, se crean la versión (`pending`) y su trabajo de indexación. El worker extrae el texto por secciones (página, encabezado, hoja, diapositiva), lo trocea (600 tokens con 80 de solape, sin cruzar secciones) y pone al principio de cada fragmento una cabecera con el documento y el lugar (`Documento «Manual» · página 3`), que cuenta dentro del tamaño del fragmento (nunca pasa del límite del modelo). La descripción del documento va en un fragmento propio (`Documento «Manual» · descripción`) que va el primero. Cambiar el título o la descripción de un documento ya indexado lo vuelve a procesar. Obtiene los vectores (`RETRIEVAL_DOCUMENT`, 768 dimensiones, normalizados) y, en una transacción, sustituye todos los fragmentos del documento y marca la versión como `indexed`. Si mientras tanto se subió otra versión, el trabajo se cancela.
- **Entrada B, datos de gestión:** cada 60 s el worker lee de `core` los proyectos, tareas (con sus detalles de bug), comentarios y eventos de historial cambiados desde su cursor (con 5 min de solape para no perder transacciones lentas) y encola un trabajo por fuente. Cada fuente se convierte en un texto legible en español con una cabecera (`ATH-12 · bug · Título`) que se repite en cada fragmento; si su hash coincide con lo ya indexado, no se llama a Gemini. Un bug resuelto añade un fragmento aparte (`ATH-12 · bug · Título · resolución`) con la resolución, la causa raíz, la solución aplicada y la versión corregida, para que los síntomas y la solución no se diluyan entre sí.
- **Por qué sondeo y no eventos:** domain-api no necesita saber que rag-api existe; si rag-api está parado, al volver recupera todo lo pendiente desde los cursores; y `--backfill` vuelve a leer todo `core` (solo se recalculan los vectores de lo que haya cambiado).

### 6.3 Búsqueda semántica

La búsqueda es **híbrida**. El texto buscado se convierte en vector (`RETRIEVAL_QUERY`) y se buscan los fragmentos más cercanos (similitud coseno) y, a la vez, los que dicen lo mismo con las mismas palabras (búsqueda de texto completo de PostgreSQL: todas las palabras de la consulta, o cualquiera de sus códigos como `ATH-12`, `ERR_4012` o `v2.3.1`). Las dos listas se fusionan por *reciprocal rank fusion* (puntuación = Σ 1 / (60 + posición)). Un fragmento que contiene un código de la consulta tal cual (`ATH-12` no está en `ATH-123`) se considera coincidencia exacta: va primero y no se descarta por similitud mínima. Sin coincidencias de texto, el orden es el del vector. En todos los casos, entre los fragmentos que el usuario puede ver: los de su organización, los generales (`project_id` nulo) y los de sus proyectos (todos, si es administrador). Se puede filtrar por tipo de fuente, proyecto, tarea o documento, y por similitud mínima. Devuelve el fragmento con su contexto (proyecto, clave de la tarea, título del documento).

### 6.4 Sugerencia de estimación

Sin LLM: el cálculo es estadístico y explicable.

1. El borrador de la tarea se escribe igual que las tareas indexadas y se busca entre las **tareas terminadas del mismo tipo** (tarea o bug) de los proyectos visibles, con similitud ≥ 0,65 (hasta 20 candidatas).
2. domain-api devuelve, para cada candidata, su estimación, el **tiempo realmente imputado** (incluidas sus subtareas) y si está terminada.
3. Se quedan hasta 8 referencias con tiempo real > 0. Peso = similitud (× 1,25 si es del mismo proyecto).
4. Con al menos 3 referencias: **sugerencia = mediana ponderada** del tiempo real; **rango = cuartiles 25 y 75 ponderados**; todo redondeado a 30 min. **Confianza:** alta con ≥ 5 referencias y similitud media ≥ 0,8; media con ≥ 3 y ≥ 0,7; baja en el resto.
5. Se devuelven también las referencias (tarea, estimación, tiempo real, similitud) para que el usuario vea en qué se basa.

Se usa el tiempo real y no la estimación original porque el objetivo es corregir la tendencia del equipo a subestimar o sobrestimar. La mediana es robusta frente a tareas atípicas.

### 6.5 Propuesta de resolución de un bug

![Secuencia propuesta de resolución](img/11-secuencia-propuesta-resolucion-bug.png)

*Diagrama 11. Patrón de las funciones largas: la API encola y responde 202, el worker genera y el cliente sondea.*

1. **Petición:** rag-api pide a domain-api el estado actual del bug (descripción, pasos, entorno, severidad, últimos comentarios). Solo se aceptan bugs abiertos (409 si no). Si ya hay una propuesta para exactamente esa entrada (mismo `input_hash`) en las últimas 24 h, se devuelve sin repetir el trabajo (200); si no, se encola (202).
2. **Buscar (`searching`):** bugs parecidos (similitud ≥ 0,65) en los proyectos que el usuario podía ver.
3. **Leer (`reading`):** domain-api devuelve los que están **resueltos** (terminados y con resolución `fixed` o sin documentar), con causa raíz, solución, versión, subtareas y comentarios. Peso = similitud × 1,25 (mismo proyecto) × 1,2 (resolución documentada); se quedan 6. Sin referencias → `no_references`, **sin llamar al LLM**.
4. **Redactar (`drafting`):** el LLM devuelve en JSON (esquema `ProposalsOutput`) de 1 a 3 propuestas con título, causa probable, pasos concretos, confianza y **las claves de los bugs en que se basa**. Las propuestas sin citas válidas se descartan; si no queda ninguna, se reintenta una vez indicando el error.
5. **Mostrar y valorar:** el usuario ve los bugs parecidos y las propuestas en la pestaña «Propuestas» del bug, y puede valorarlas (útil / no útil). Las propuestas nunca se escriben en el bug.

Al cerrar un bug, el front ofrece documentar la resolución (`resolution`, causa raíz, solución, versión): es lo que hace que las propuestas futuras mejoren.

### 6.6 Planificación de un proyecto

1. Al crear un proyecto, un administrador puede pedir una planificación a partir de su nombre y descripción (≥ 50 caracteres). Se crea un borrador privado y se encola.
2. **Buscar:** proyectos parecidos de la organización, combinando la similitud con la ficha del proyecto (40 %) y con sus 5 tareas más parecidas (60 %); se quedan hasta 4 con puntuación ≥ 0,6.
3. **Leer:** domain-api devuelve su estructura (épicas, tareas, estado, horas estimadas y reales).
4. **Planificar:** el LLM propone épicas y tareas (máximo 10 y 60), con su justificación y las claves de referencia que ha usado; **no estima horas**.
5. **Estimar:** las horas de cada tarea propuesta se calculan con el mismo método de 6.4 (sin LLM).
6. El usuario revisa y edita el plan; al aplicarlo, el front llama a `POST /projects/from-plan` de domain-api, que crea proyecto, épicas y tareas en una transacción, y marca el borrador como aplicado. Si la generación falla, puede crear el proyecto vacío.

Se separa la estructura (LLM) de las horas (estadística) porque los modelos de lenguaje no tienen datos del ritmo real del equipo, y las horas basadas en tareas parecidas son explicables.

### 6.7 Parámetros principales

Todos se configuran con variables de entorno (`apps/backend/rag-api/app/core/config.py`):

| Parámetro | Valor por defecto |
|---|---|
| Modelo de vectores / dimensiones | `gemini-embedding-001` / 768 |
| Modelo de generación | `gemini-3.8-flash` (temperatura 0,2; salida JSON en propuestas/planificación y chat libre en asistente) |
| Troceado | 600 tokens con la cabecera incluida (máximo 2048, el del modelo), solape 80 |
| Búsqueda híbrida | vector + texto completo, fusión RRF con k = 60 |
| Sincronización con `core` | cada 60 s, solape 5 min, lotes de 500 |
| Cola | lease 15 min, 3 intentos, espera base 30 s |
| Estimación | 20 candidatas, similitud ≥ 0,65, 3–8 referencias, ×1,25 mismo proyecto |
| Propuestas de bug | similitud ≥ 0,65, 6 referencias, caché 24 h, 20 por usuario y hora |
| Planificación | 4 proyectos de referencia (≥ 0,6), 10 épicas / 60 tareas, 10 borradores por hora, retención 30 días |
| Asistente | modelo `gemini-3.8-flash`, 10 mensajes de historial, 6 referencias, similitud mínima 0,6 |
| Documentos | 50 MB por fichero, URL de descarga válida 5 min, recolector cada 24 h |

### 6.8 Asistente conversacional

![Secuencia asistente conversacional](img/15-secuencia-asistente-conversacional.png)

*Diagrama 15. Flujo síncrono del asistente: validación de acceso, recuperación semántica, llamada a `LLM.chat` y respuesta. El diagrama aún incluye el paso de persistencia, eliminado en `POST /assistant/query`.*

1. El usuario abre el asistente desde el logo de la cabecera (barra lateral derecha «Athena»). La conversación vive solo en el navegador y no se guarda en el servidor.
2. Cada pregunta se envía a `POST /assistant/query` con `query`, el historial de turnos anteriores (`history`) y, opcionalmente, `project_id` para limitar el alcance.
3. Alcance efectivo: si la petición trae `project_id` (y el usuario puede leerlo), la búsqueda se limita a ese proyecto; si no, a todos los proyectos visibles. En ambos casos se incluye también contenido de organización (`project_id IS NULL`).
4. rag-api genera el embedding de la pregunta, recupera fragmentos visibles (`hybrid_search`) y construye el contexto.
5. Se llama a Gemini (`LLM.chat`) con los últimos mensajes del historial recibido (`assistant_history_messages`) y el contexto recuperado.
6. Se devuelve la respuesta con las fuentes recuperadas y metadatos de tokens/modelo. No se escribe nada en la base de datos.
7. La UI renderiza la respuesta como Markdown, enlaza las fuentes y permite regenerar la última respuesta, reiniciar la conversación y limitar la consulta a un proyecto.

Al no existir conversaciones guardadas, tampoco hay datos privados por usuario que proteger en el servidor: el acceso se limita a lo que el usuario ya puede ver (`AccessibleProjectIds`).

Limitaciones actuales: respuesta no streaming (sin SSE), citas no validadas de forma estricta y dependencia de prompt para indicar falta de contexto.

---

## 7. Catálogo de la API

Permisos: `público`; `usuario` (JWT válido); `org` (miembro de la organización de `X-Organization-Id`); `org admin`; `superadmin`; `proyecto ≥ viewer | member | admin` (un admin de la organización los cumple todos); `interno` (`X-Internal-Token`).

### 7.1 domain-api

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| POST | `/auth/token` | público | Inicio de sesión (OAuth2 password) → JWT |
| GET, PATCH | `/users/me` | usuario | Perfil propio |
| POST | `/users/me/password` | usuario | Cambiar contraseña |
| GET | `/organizations` | usuario | Mis organizaciones |
| GET | `/organizations/all` | superadmin | Todas las organizaciones (paginado) |
| POST | `/organizations` | superadmin | Crear organización |
| DELETE | `/organizations/{id}` | superadmin | Borrar organización vacía |
| GET | `/organizations/current` | org | Organización activa |
| PATCH | `/organizations/current` | org admin | Editar organización |
| GET | `/members`, `/members/stats`, `/members/{user_id}` | org (`member` o admin) | Miembros, estadísticas y detalle |
| POST, PATCH, DELETE | `/members`, `/members/{user_id}` | org admin | Añadir, editar nombre y rol, quitar. Crear (`is_superadmin`), editar o quitar una cuenta superadmin exige ser superadmin (403 si no) |
| GET | `/teams`, `/teams/stats`, `/teams/{id}`, `/teams/{id}/members` | org (`member` o admin) | Equipos y sus miembros |
| POST, PATCH, DELETE | `/teams`, `/teams/{id}`, `/teams/{id}/members[/{user_id}]` | org admin | Gestión de equipos |
| GET | `/projects` | org | Proyectos visibles (paginado, búsqueda, orden) |
| POST | `/projects` | org (`member` o admin) | Crear proyecto (con workflow por defecto); el creador queda como `admin` del proyecto («Propietario» en la interfaz) |
| POST | `/projects/from-plan` | org (`member` o admin) | Crear proyecto con épicas y tareas de un plan |
| GET | `/projects/{id}` | proyecto ≥ viewer | Detalle |
| PATCH | `/projects/{id}` | proyecto ≥ admin | Editar |
| DELETE | `/projects/{id}` | org admin | Borrar |
| GET | `/projects/{id}/members` | proyecto ≥ viewer | Miembros del proyecto |
| POST, PATCH, DELETE | `/projects/{id}/members[/{user_id}]` | proyecto ≥ admin | Gestión de miembros |
| GET | `/projects/{id}/workflow` | proyecto ≥ viewer | Estados y transiciones |
| POST, PATCH, DELETE, PUT | `/projects/{id}/workflow/statuses[/{status_id}\|/order]`, `/workflow/transitions` | proyecto ≥ admin | Configurar el workflow |
| GET | `/projects/{id}/tasks`, `/projects/{id}/tasks/{n}` | proyecto ≥ viewer | Listado con filtros y detalle |
| POST, PATCH | `/projects/{id}/tasks[/{n}]` | proyecto ≥ member | Crear y editar (incluye estado, bug y su resolución) |
| DELETE | `/projects/{id}/tasks/{n}` | proyecto ≥ admin | Borrar |
| GET | `/projects/{id}/tasks/{n}/time`, `/projects/{id}/time/report` | proyecto ≥ viewer | Imputaciones e informe |
| POST, PATCH, DELETE | `/projects/{id}/tasks/{n}/time`, `/projects/{id}/time/{entry_id}` | proyecto ≥ member | Imputar tiempo |
| GET | `/projects/{id}/comments` | proyecto ≥ viewer | Comentarios del proyecto |
| POST, PATCH, DELETE | `/projects/{id}/comments[/{comment_id}]`, `/projects/{id}/tasks/{n}/comments` | proyecto ≥ member | Comentar |
| GET | `/projects/{id}/tasks/{n}/activity` | proyecto ≥ viewer | Historial de la tarea |
| GET / POST | `/internal/ping`, `/internal/tasks/effort`, `/internal/bugs/snapshot`, `/internal/bugs/resolution-context`, `/internal/projects/structure` | interno | Solo para rag-api |

### 7.2 rag-api

| Método | Ruta | Permiso | Descripción |
|---|---|---|---|
| GET | `/documents` | org (+ lectura del contenedor) | Documentos (filtros, búsqueda, orden, paginado). `search` busca en título, descripción, nombre de fichero y código de proyecto o de tarea; `folder_id` con `subfolders=true` incluye las carpetas de debajo (un nodo del árbol lista todo lo que contiene); `scope` es repetible (`scope=project&scope=task`); sin él devuelve los de la organización, los de los proyectos y los de las tareas que el usuario puede ver; cada uno con `project_key` y `task_identifier`. Con `project_id` y `root_only` incluye los documentos de las tareas del proyecto, que no tienen carpeta |
| GET | `/documents/stats` | org (+ lectura del contenedor) | Cifras de los documentos visibles (`scope`, `project_id`): total, carpetas, tamaño, versiones, por estado de procesamiento, excluidos y altas de los últimos 30 días. Admite los mismos filtros de nodo (`project_id`, `folder_id`, `root_only`, `subfolders`) |
| GET | `/documents/counts` | org (+ lectura del contenedor) | Cuántos documentos ve el usuario: total, de la organización, por proyecto (con los de sus tareas) y por carpeta (solo lo directo), para los contadores del árbol |
| POST | `/documents` | org (+ escritura del contenedor) | Subir documento (multipart) → 201 |
| GET, PATCH, DELETE | `/documents/{id}` | lectura / escritura | Detalle, editar, borrar |
| GET, POST | `/documents/{id}/versions` | lectura / escritura | Historial de versiones, subir versión (409 si es el mismo fichero) |
| GET | `/documents/{id}/download`, `/documents/{id}/versions/{vid}/download` | lectura | URL de descarga temporal (o redirección 307) |
| GET, POST, PATCH, DELETE | `/folders[/{id}]` | lectura / escritura | Carpetas (borrar solo vacías) |
| POST | `/search` | org | Búsqueda semántica |
| POST | `/projects/{id}/estimate-suggestions` | proyecto ≥ member | Sugerencia de estimación |
| POST | `/projects/{id}/tasks/{n}/resolution-suggestions` | proyecto ≥ member | Pedir propuesta → 202 (200 en caché; 409, 429) |
| GET | `/projects/{id}/tasks/{n}/resolution-suggestions[/{sid}]` | proyecto ≥ viewer | Historial y detalle (sondeo) |
| PUT | `/projects/{id}/tasks/{n}/resolution-suggestions/{sid}/feedback` | proyecto ≥ viewer | Valorar |
| POST, GET | `/project-plan-drafts`, `/project-plan-drafts/{id}` | org (autor) | Pedir borrador → 202; borradores abiertos; detalle (sondeo) |
| POST | `/project-plan-drafts/{id}/discard`, `/project-plan-drafts/{id}/applied` | org (autor) | Descartar; marcar como aplicado |
| GET, PUT | `/settings` | superadmin | Configuración general: API key de Google (cifrada, nunca devuelta) e indexación automática |
| POST | `/assistant/query` | org | Enviar una pregunta (con el historial previo) y recibir la respuesta con fuentes; no se guarda nada |
| GET | `/indexing/overview`, `/indexing/items` | admin de org | Cobertura del índice por tipo de contenido y listado paginado de elementos con su estado, ordenable por tipo, título, ámbito, estado, fragmentos o última indexación (`sort`, `order`) |
| POST | `/indexing/reindex`, `/indexing/reindex-pending` | admin de org | Encolar la reindexación de un elemento o de todo lo pendiente |
| POST, DELETE | `/indexing/exclusions`, `/indexing/exclusions/{scope}/{id}` | admin de org | Excluir del índice un proyecto, tarea, comentario o documento (y volver a incluirlo) |

Lectura y escritura de documentos: los de organización los lee cualquier miembro y los escribe un admin; los de proyecto o tarea los lee quien tenga cualquier rol en el proyecto y los escribe un `member` o superior (un admin de la organización siempre puede). Sin permiso de lectura se responde 404.

---

## 8. Pruebas

| Servicio | Herramientas | Casos | Enfoque |
|---|---|---|---|
| domain-api | pytest, pytest-asyncio, httpx (`ASGITransport`) | 240 | Pruebas de integración de la API contra un **PostgreSQL real** (una BD de pruebas que se crea con las migraciones): permisos y aislamiento entre organizaciones, reglas de negocio (jerarquía de tareas, workflow, imputaciones, historial), listados, endpoints internos, creación desde un plan y migraciones de datos |
| rag-api | pytest, pytest-asyncio, httpx | 246 | Contra un PostgreSQL real con las migraciones de **ambos** servicios: restricciones del schema (incluido que la consulta k-NN filtrada use el índice HNSW), mismas respuestas de autorización que domain-api, almacenamiento en disco y en Garage S3, extracción de cada formato, indexación y sincronización, dos workers sin repetir trabajos (`SKIP LOCKED`), reintentos y leases, búsqueda, asistente conversacional, estimación, propuestas y planificación. Gemini y domain-api se sustituyen por implementaciones falsas deterministas |
| main-app | TypeScript (`tsc -b`), oxlint | — | Comprobación de tipos y análisis estático; no hay pruebas automáticas de interfaz |

Además, en ambos servicios `alembic check` debe confirmar que los modelos y las migraciones coinciden. rag-api prueba sus migraciones de ida y vuelta (`downgrade base` / `upgrade head`) y domain-api prueba la migración de datos de los roles (`d47e1efb466c`).

Comandos: `uv run pytest` en `apps/backend/domain-api` y en `apps/backend/rag-api` (requiere el PostgreSQL de Docker; las pruebas de S3 se omiten si Garage no está levantado).

---

## 9. Configuración y puesta en marcha

**Infraestructura** (`infra/docker/docker-compose.yml`): `athena-postgres` (`pgvector/pgvector:pg18`, puerto 54320) y `athena-garage` (`dxflrs/garage:v2.4.1`, nodo único con bucket `athena-documents`, puertos 3900 S3 y 3903 administración). Los datos se guardan en `data/` (ignorado por git).

**Arranque en desarrollo:**

```bash
docker compose -f infra/docker/docker-compose.yml up -d
# domain-api (primero: rag depende de core)
cd apps/backend/domain-api && uv sync && uv run alembic upgrade head && uv run python -m app.run
# rag-api: API y worker
cd apps/backend/rag-api && uv sync && uv run alembic upgrade head
uv run python -m app.run          # API en :8001
uv run python -m app.worker       # worker (--once: una pasada; --backfill: reindexar todo core)
# front
cd apps/frontend/main-app && pnpm install && pnpm dev
```

Usuarios iniciales: `uv run python -m app.scripts.create_user` (con `--superadmin` para el administrador de la plataforma).

**Variables de entorno principales** (cada servicio tiene un `.env.example`):

| Servicio | Variables |
|---|---|
| domain-api | `DATABASE_URL`, `CORS_ORIGINS`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`, `ACCESS_TOKEN_EXPIRE_MINUTES`, `INTERNAL_API_TOKEN` |
| rag-api | `DATABASE_URL`, `CORS_ORIGINS`, `JWT_SECRET_KEY` y `JWT_ALGORITHM` (**iguales** que en domain-api), `DOMAIN_API_URL`, `INTERNAL_API_TOKEN` (**igual** que en domain-api), `GOOGLE_API_KEY`, `STORAGE_BACKEND` (`s3` \| `local`), `S3_*`, parámetros de IA (apartado 6.7) |
| main-app | `VITE_DOMAIN_API_URL`, `VITE_RAG_API_URL` |

---

## 10. Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Una base de datos o un schema por organización | Migraciones N veces, más conexiones y más coste de alta; las FKs compuestas dan el aislamiento necesario |
| Row Level Security | Obliga a fijar la organización en cada conexión del pool; se podría añadir como segunda barrera |
| Enums nativos de PostgreSQL | No se pueden quitar valores y complican las migraciones |
| Una tabla por tipo de tarea | Listados y tablero con `UNION` o muchos joins; numeración compartida más difícil |
| `relationship()` con carga perezosa | Incompatible con el modo asíncrono y propensa a N+1 |
| Borrado lógico (`deleted_at`) | Obliga a filtrar en todas las consultas y rompe la unicidad; solo se desactivan usuarios |
| Organización dentro del JWT | Cambiar de organización obligaría a pedir otro token |
| Refresh tokens | Más complejidad (almacenamiento, revocación) sin necesidad en el alcance actual |
| Base de datos vectorial aparte (Qdrant, Pinecone…) | Otro sistema que desplegar y sincronizar; sin FKs ni borrado en cascada; los permisos habría que copiarlos. pgvector con HNSW basta para el volumen de una organización |
| `langchain-postgres` (`PGVector`) | Crea sus propias tablas sin FKs ni columnas de permisos; se usa una consulta SQL propia |
| Broker de mensajes (Redis, RabbitMQ, Celery) | Más infraestructura; la cola en PostgreSQL es transaccional con los datos y suficiente para este volumen |
| Avisar a rag-api desde domain-api (eventos, webhooks) | Acopla los servicios y se pierden cambios si rag-api está parado; el sondeo con cursores es más simple y se recupera solo |
| MinIO | El repositorio de la edición comunitaria quedó archivado y sin imágenes oficiales; se usa Garage (compatible con S3) |
| Guardar los ficheros en la BD (`bytea`) | Infla la base de datos y las copias de seguridad; las descargas pasarían por la API |
| Que el LLM estime las horas | No conoce el ritmo real del equipo y no es explicable; se usa la estadística de tareas parecidas |
| Respuestas del LLM en texto libre | Difíciles de validar y de mostrar; se pide JSON con esquema y se validan las citas |

---

## 11. Limitaciones y trabajo futuro

- **Asistente conversacional:** implementado en `rag-api` y `main-app`, pero sin streaming (SSE), sin validación estricta de citas y con una transacción de petición abierta durante la llamada al LLM en `POST /assistant/query`.
- **Orquestación agéntica (`LangGraph`):** descartada en el estado actual; el asistente usa flujo secuencial propio + SQL. Solo se reabrirá si se incorporan herramientas con bucles/estado (p. ej., acciones sobre tareas), donde también podría usarse function calling nativo de Gemini.
- **Búsqueda híbrida** (texto completo + vectores): aplazada; los listados de domain-api buscan con `ILIKE`, que no usa índices (con más volumen: `pg_trgm` o `tsvector`).
- **Cambio de modelo de vectores:** el diseño lo permite (`embedding_model` por vector), pero no hay un proceso automático de reindexado (`kind = 'reembed'` existe y nadie lo crea).
- **Sesión:** sin refresh token ni revocación de tokens; el token se guarda en `localStorage`.
- **Despliegue:** no hay `Dockerfile` de las aplicaciones ni integración continua; solo la infraestructura de desarrollo (PostgreSQL y Garage). En producción, `/internal/*` debería quedar en la red interna y los secretos fuera de los `.env.example`.
- **Pruebas del front:** no hay pruebas automáticas de la interfaz.
- **Reglas de acceso duplicadas:** rag-api replica las de domain-api (con tests que comprueban que coinciden); cualquier cambio hay que hacerlo en los dos.
- **Tareas que cambian de proyecto:** no soportado (las FKs compuestas lo impiden).
- **`updated_at` lo actualiza el ORM:** un `UPDATE` hecho con SQL directo en `core` no cambia `updated_at` y ese registro no se reindexaría. Solución posible: un trigger en `core` o un reindexado periódico.
- **Privacidad y cuotas de Gemini:** en producción debe usarse el plan de pago de la Gemini API (con el gratuito, Google puede usar los datos enviados); la carga inicial de una organización grande puede chocar con los límites por minuto (el tamaño de lote y los reintentos son configurables).
- `scripts/database/schema_db.sql` solo contiene el schema `core`.

---

## 12. Mantenimiento de los diagramas

- Los `.drawio` se editan con draw.io (escritorio o web). Hay que mantenerlos al día con cada migración, igual que [`entity-plan.md`](../domain/entity-plan.md) y `scripts/database/schema_db.sql`.
- Regenerar las imágenes con la aplicación de escritorio en macOS (desde `docs/design`):

  ```bash
  DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io
  for f in *.drawio; do
    "$DRAWIO" -x -f png -s 2 -b 20 -o "img/${f%.drawio}.png" "$f"
    "$DRAWIO" -x -f pdf --crop -o "img/${f%.drawio}.pdf" "$f"
  done
  ```
