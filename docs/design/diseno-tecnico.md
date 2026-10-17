# Diseño técnico de Athena

> Documento de apoyo para la memoria del TFG (parte técnica). Estado: **implementado** salvo lo marcado como *planificado* · Actualizado: 2026-10-17 · Migración head: `f0885fb99347`

Este documento reúne los diagramas de diseño del proyecto y explica las decisiones que hay detrás, sobre todo las que no se deducen solo mirando los diagramas. El detalle de cada tabla (columnas, restricciones, reglas de borrado) está en [`docs/domain/entity-plan.md`](../domain/entity-plan.md). El plan del módulo de IA está en [`docs/rag/entities-plan.md`](../rag/entities-plan.md).

## Índice de diagramas

Todos los diagramas son ficheros de draw.io editables en `docs/design/`. Están exportados a PNG (para documentos de texto) y a PDF vectorial (para LaTeX) en `docs/design/img/`.

| # | Diagrama | Fuente | Imagen |
|---|---|---|---|
| 1 | Diseño relacional: tablas y asociaciones | `01-relacional-tablas-asociaciones.drawio` | `img/01-relacional-tablas-asociaciones.{png,pdf}` |
| 2 | Diseño relacional: detalle de las tablas | `02-relacional-detalle-tablas.drawio` | `img/02-relacional-detalle-tablas.{png,pdf}` |
| 3 | Diagrama de clases principales | `03-clases-principales.drawio` | `img/03-clases-principales.{png,pdf}` |
| 4 | Arquitectura del sistema (componentes y despliegue) | `04-arquitectura-sistema.drawio` | `img/04-arquitectura-sistema.{png,pdf}` |
| 5 | Arquitectura de domain-api en 3 capas y clases clave | `05-arquitectura-domain-api-capas.drawio` | `img/05-arquitectura-domain-api-capas.{png,pdf}` |
| 6 | Secuencia de una petición: crear una tarea | `06-secuencia-crear-tarea.drawio` | `img/06-secuencia-crear-tarea.{png,pdf}` |

---

## 1. Diseño relacional de la base de datos

### 1.1 Diagrama de tablas y asociaciones

![Tablas y asociaciones](img/01-relacional-tablas-asociaciones.png)

Vista de alto nivel: las 14 tablas del schema `core` con sus claves primarias y foráneas, y todas las asociaciones. Cada asociación indica su cardinalidad (notación *pata de gallo*) y su comportamiento al borrar (`ON DELETE`). En rojo, las que **bloquean** el borrado del padre.

### 1.2 Diagrama detallado de las tablas

![Detalle de las tablas](img/02-relacional-detalle-tablas.png)

Las mismas tablas con todas sus columnas, tipos, valores por defecto, valores permitidos de los enumerados y restricciones únicas compuestas.

### 1.3 Decisiones de diseño

| Tema | Decisión | Motivo |
|---|---|---|
| SGBD | PostgreSQL 18 (con la extensión pgvector) | Integridad referencial completa, `CHECK`, índices parciales y de expresión, JSONB y `uuidv7()` nativo. pgvector permite que el módulo de IA guarde sus vectores en la misma base de datos. |
| Organización física | Un schema por servicio: `core` (domain-api) y `rag` (rag-api, planificado) | Cada servicio tiene sus propias migraciones sin pisarse, y a la vez se pueden declarar FKs reales entre ambos. |
| Claves primarias | `UUID` generado por la BD con `uuidv7()`; el nombre de la columna incluye la entidad (`task_id`) | No se pueden adivinar ni enumerar (a diferencia de un autoincremental) y no revelan volumen de negocio. La versión 7 es ordenable por tiempo, así que el índice B-tree crece por el final como con un entero. |
| Multi-tenant | Base de datos y schema compartidos; cada tabla lleva `organization_id` | Ver 1.4. |
| Enumerados | `VARCHAR(20)` + `CHECK`, no enums nativos de PostgreSQL | Añadir un valor es un `ALTER … CHECK` trivial. Un enum nativo no permite quitar valores y complica las migraciones. |
| Borrado | Físico, con `CASCADE` / `RESTRICT` / `SET NULL` declarados en la BD | Las reglas de borrado viven en un solo sitio y se cumplen aunque alguien escriba en la BD sin pasar por la API. Los usuarios no se borran: se desactivan (`disabled`). |
| Auditoría | `created_by` / `updated_by` / `added_by` → `users` con `RESTRICT` | Apuntan al usuario y no a su membresía, para que la autoría sobreviva a que la persona deje la organización. |
| Fechas | `TIMESTAMPTZ` con valor por defecto `CURRENT_TIMESTAMP` | Instantes absolutos, independientes de la zona horaria del servidor y del cliente. |
| Unicidad de nombres | Índices únicos de expresión sobre `lower(name)` | Evita duplicados como «Backend» y «backend» sin cambiar lo que escribió el usuario. |
| Historial | `task_events` solo de inserción, con `data JSONB` | Un evento guarda una *instantánea* (nombres, no ids), así el historial se sigue leyendo bien aunque luego se renombre o borre el estado o el usuario. JSONB evita una tabla por tipo de cambio. |
| Numeración de tareas | Contador `projects.task_counter` y `UNIQUE (project_id, number)` | Identificadores legibles por proyecto (ATH-12) que nunca se reutilizan. El contador se incrementa con un `UPDATE … RETURNING` atómico (ver 3.3). |

### 1.4 Multi-tenant: por qué un schema compartido

Se valoraron tres modelos:

1. **Una BD por organización:** aislamiento máximo, pero cada alta crea una BD y cada migración hay que aplicarla N veces.
2. **Un schema por organización:** mismo problema de migraciones y peor rendimiento del catálogo con muchas organizaciones.
3. **Schema compartido con `organization_id` (elegido):** una sola migración y un solo pool de conexiones. Las organizaciones pueden compartir usuarios (un usuario es global y entra en cada organización con una membresía).

El riesgo de este modelo es mezclar datos de distintas organizaciones por un error de código. Se mitiga en dos niveles:

- **En la BD:** las FKs entre tablas de una organización son **compuestas** e incluyen `organization_id` o `project_id`. Por ejemplo, `project_members (user_id, organization_id) → memberships (user_id, organization_id)` impide añadir a un proyecto a alguien que no pertenece a su organización, aunque el código lo intente. Por eso hay restricciones únicas aparentemente redundantes con la PK (`uq_projects_project_organization`): son el destino de esas FKs.
- **En la aplicación:** toda consulta filtra por la organización o el proyecto que vienen del contexto de seguridad (ver 3.2), nunca del cuerpo de la petición.

No se ha usado Row Level Security de PostgreSQL. Habría que fijar la organización en cada conexión del pool, y las FKs compuestas ya cubren la integridad.

### 1.5 Detalles no evidentes del modelo

- **Herencia de tareas en una sola tabla.** Epic, task, bug y subtask comparten `core.tasks` con la columna discriminadora `type`, porque tienen casi todos los atributos en común y comparten numeración. Lo exclusivo de los bugs va en `bug_details` (1:1). Ver 2.2.
- **Restringir una FK según el tipo de la fila referenciada.** `bug_details` tiene una columna `task_type` que solo puede valer `'bug'` (`CHECK`) y forma parte de la FK `(task_id, task_type, organization_id) → tasks (task_id, type, organization_id)`. Así la BD rechaza detalles de bug en una tarea de otro tipo. `time_entries` usa el mismo mecanismo con `CHECK task_type IN ('task','bug','subtask')` para impedir imputar horas a un epic. Funciona porque el tipo de una tarea es inmutable.
- **`ON DELETE SET NULL (assignee_id)`** (PostgreSQL 15+). La FK del asignado es compuesta `(project_id, assignee_id) → project_members`. Un `SET NULL` normal pondría a nulo también `project_id`, que es obligatorio. Con la lista de columnas solo se limpia el asignado cuando el usuario sale del proyecto.
- **`NO ACTION` en el estado de una tarea** (y no `RESTRICT`). Se comprueba al final de la sentencia. Así no se puede borrar un estado que usan tareas, pero al borrar el proyecto entero la cascada borra a la vez tareas y estados sin conflicto.
- **Un único estado inicial por proyecto:** índice único parcial `(project_id) WHERE is_initial`. La BD garantiza que haya como mucho uno; el servicio garantiza que haya al menos uno.
- **Comentarios de proyecto o de tarea:** `comments.task_id` admite nulos. Con `MATCH SIMPLE` (el valor por defecto) la FK compuesta `(task_id, project_id)` no se comprueba cuando `task_id` es nulo, así que la misma tabla sirve para los dos casos.

---

## 2. Diagrama de clases principales

![Diagrama de clases](img/03-clases-principales.png)

### 2.1 Qué representa

Las clases persistentes del dominio (paquete `app/modules/*/models.py`, SQLAlchemy 2 declarativo), sus atributos principales, los enumerados y las relaciones:

- **Asociación** (línea simple): relación entre objetos independientes, por ejemplo un `User` es autor de varios `Comment`.
- **Composición** (rombo relleno): la parte no existe sin el todo y se borra con él (`ON DELETE CASCADE`), por ejemplo `Project ◆— WorkflowStatus`.
- **Agregación** (rombo hueco): un `Epic` agrupa `Task`s y `Bug`s, pero al borrarlo sus hijos sobreviven (el servicio los desvincula).
- **Generalización** (triángulo hueco): `WorkItem` y sus cuatro subtipos.
- **Atributos derivados** (`/total_estimate`, `/logged_minutes`, `/key`): no se guardan; se calculan en las consultas.

Por legibilidad no aparecen `created_at` / `updated_at` ni las columnas de auditoría, que tienen todas las clases.

### 2.2 Decisiones

- **Jerarquía `WorkItem` → Epic / Task / Bug / Subtask `{complete, disjoint}`.** Es la herencia conceptual del dominio, y la estrategia de persistencia elegida es **tabla única** (*single table inheritance*): una sola clase ORM `Task` con discriminador `type`, más una tabla de extensión 1:1 (`BugDetails`) para los atributos exclusivos de los bugs. Se descartó una tabla por subtipo porque los cuatro comparten casi todo, comparten numeración y se listan juntos en el tablero: con tabla única, un listado es una sola consulta sin `UNION` ni joins por tipo.
- **Reglas de la jerarquía** (`PARENT_TYPES` en `tasks/models.py`): un epic no tiene padre, una task o un bug pueden colgar de un epic y una subtask cuelga siempre de una task o un bug. Las comprueba en parte la BD (`ck_tasks_parent`) y en parte el servicio (el tipo del padre).
- **`Membership` como clase asociación** entre `User` y `Organization`, con atributo `role`. `TeamMember` y `ProjectMember` dependen de la membresía, no del usuario: quitar a alguien de la organización lo quita en cascada de sus equipos y proyectos.
- **Herencia técnica.** Todas las clases heredan de `Base` (`DeclarativeBase`). Las marcadas «tenant» heredan además de `OrganizationScopedMixin`, que añade `organization_id` con su FK e índice. Así ninguna tabla de una organización puede olvidar la columna.
- **Entidades sin navegación ORM.** Los modelos no declaran `relationship()`. En SQLAlchemy asíncrono, acceder a una relación no cargada lanza un error (no hay carga perezosa implícita). Además, ocultaría consultas N+1. Los repositorios traen lo necesario con joins explícitos (ver 3.3).
- **Modelo de dominio «anémico» + capa de servicios.** Las entidades solo tienen datos. Las reglas de negocio están en los servicios (`TaskService`, `WorkflowService`…). Así el modelo ORM es un reflejo fiel de la tabla, las reglas que necesitan consultar otras tablas (permisos, transiciones del workflow) están juntas, y todo se puede probar contra la BD real. Los enumerados de rol sí tienen comportamiento: `MembershipRole` y `ProjectRole` exponen `level` y `at_least()` para comparar jerarquías de permisos.

---

## 3. Arquitectura

### 3.1 Arquitectura del sistema

![Arquitectura del sistema](img/04-arquitectura-sistema.png)

**Componentes:**

| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Cliente (SPA) | React 19, TypeScript 6, Vite 8, TanStack Router 1, TanStack Query 5, shadcn/ui (Base UI) + Tailwind CSS 4, react-hook-form + zod | Interfaz de usuario. Se ejecuta entera en el navegador |
| domain-api | Python 3.14, FastAPI 0.139, Uvicorn, Pydantic 2, SQLAlchemy 2.0 (asyncio) + asyncpg, Alembic 1.18, PyJWT, pwdlib (Argon2id) | API REST del dominio de gestión: organizaciones, usuarios, equipos, proyectos, workflows, tareas, imputaciones, comentarios e historial |
| rag-api (*planificado*) | FastAPI, LangGraph, LangChain, Gemini / Ollama, pgvector | Agente de IA con documentos de la organización (RAG). Hoy es un esqueleto |
| Base de datos | PostgreSQL 18 + pgvector (Docker `pgvector/pgvector:pg18`) | Persistencia. Schema `core` (domain-api) y `rag` (rag-api) |

**Decisiones:**

- **SPA + API REST desacopladas.** El front solo conoce el contrato HTTP/JSON (documentado automáticamente con OpenAPI por FastAPI). Front y back se pueden desarrollar, probar y desplegar por separado.
- **Dos servicios backend que comparten la base de datos.** La IA tiene otro ciclo de vida, otras dependencias pesadas (LangChain, modelos) y otra carga (ingesta en segundo plano), así que va en su propio servicio. Compartir la BD, con un schema cada uno, permite FKs reales y borrados en cascada entre ambos sin sincronizar datos.
- **Organización activa en una cabecera (`X-Organization-Id`), no en el token.** Un usuario puede pertenecer a varias organizaciones. Cambiar de organización en la interfaz no obliga a pedir un token nuevo; la API valida en cada petición que el usuario pertenece a la organización indicada.
- **Autenticación sin estado con JWT.** Login OAuth2 *password flow* (`POST /auth/token`), token HS256 de 30 minutos con el id del usuario en `sub`. La API no guarda sesiones. No hay *refresh token* (decisión de simplicidad): el front cierra la sesión cuando el token expira.
- **Contraseñas con Argon2id** (pwdlib). Si un hash usa parámetros antiguos, se recalcula al iniciar sesión. Si el email no existe, se verifica igualmente un hash ficticio, para que el tiempo de respuesta no revele qué emails están registrados.
- **Todo asíncrono.** FastAPI + asyncpg: mientras una petición espera a la BD, el proceso atiende otras. La verificación Argon2, que consume CPU, se ejecuta en un hilo aparte para no bloquear el bucle de eventos.

**Capas del front** (de arriba abajo en el diagrama):

1. **Rutas:** guardas de sesión y permisos (`beforeLoad`) y validación de los parámetros de la URL.
2. **Páginas y componentes.**
3. **Hooks de datos:** TanStack Query; la clave de caché incluye la organización, así que al cambiar de organización no se mezclan datos.
4. **Servicios y mappers:** traducen los DTO de la API (snake_case) a modelos de la UI (camelCase).
5. **Cliente HTTP:** añade el token y la organización a cada petición y, ante un 401, cierra la sesión.

Los permisos del front (`lib/permissions.ts`) solo deciden qué se muestra. La API vuelve a validarlo todo.

### 3.2 domain-api: arquitectura en tres capas

![Arquitectura en capas de domain-api](img/05-arquitectura-domain-api-capas.png)

El código se organiza **por módulo funcional** (`app/modules/tasks`, `projects`, …). Dentro de cada módulo, **por capa**:

| Capa | Ficheros | Responsabilidad | Clases clave |
|---|---|---|---|
| Presentación | `router.py`, `schemas.py`, `dependencies.py` | Rutas HTTP, validación de entrada y salida, autenticación y autorización, traducción de errores a códigos HTTP, **commit** de la transacción | `APIRouter`, esquemas Pydantic (`TaskCreate`, `TaskRead`, `Page[T]`), `TenantContext`, `ProjectContext` |
| Negocio | `service.py`, `exceptions.py`, `activity/recorder.py` | Reglas del dominio, coordinación entre repositorios, SAVEPOINTs, historial | `TaskService`, `WorkflowService`, `ProjectService`, `MembershipService`, `AuthService`, `ActivityRecorder` |
| Acceso a datos | `repository.py`, `models.py` | Construir y ejecutar las consultas. Mapeo objeto-relacional | `TaskRepository`, `ProjectRepository`, …, modelos ORM |
| Transversal | `app/core` | Configuración, motor y sesión de BD, seguridad, paginación y búsqueda | `Settings`, `AsyncSessionLocal`, `get_db`, `encode_jwt`, `contains`, `order_by` |

**Reglas:**

- **Las dependencias solo apuntan hacia abajo:** router → service → repository → models. `app/core` no importa ningún módulo de dominio (por eso la FK del mixin se declara por nombre, como texto).
- **La capa de negocio no conoce HTTP.** Lanza excepciones de dominio (`TaskNotFound`, `TransitionNotAllowed`…) y el router decide el código de respuesta (404, 409, 422…). Así los servicios se pueden reutilizar desde los scripts de línea de comandos (`create_user`, `set_superadmin`).
- **La autorización se declara en la firma del endpoint** con la inyección de dependencias de FastAPI:
  - `CurrentUser` valida el JWT y que el usuario esté activo.
  - `CurrentTenant` lee `X-Organization-Id` y comprueba la membresía (un superadmin pasa siempre). Construye `TenantContext`.
  - `ProjectViewer`, `ProjectContributor` y `ProjectAdmin` cargan el proyecto dentro de esa organización y comprueban el rol. Construyen `ProjectContext`. Un administrador de la organización tiene todos los roles en todos sus proyectos.
  - Si la petición no está autorizada, termina antes de entrar en la función del endpoint.
- **No revelar qué existe:** un proyecto de otra organización, o uno que el usuario no puede ver, devuelve 404 igual que uno inexistente. Pedir una organización a la que no se pertenece devuelve 403 tanto si existe como si no.

### 3.3 Cómo se hacen las consultas

En un proyecto Java con Hibernate habría que indicar si se usa `HibernateTemplate`, la API Criteria, JPQL, etc. El equivalente en Athena es **SQLAlchemy 2.0 en estilo 2.0 y asíncrono**: cada repositorio construye la sentencia con el constructor de consultas (`select()`, `update()`, `delete()`, `join`, subconsultas) y la ejecuta con `await session.execute(...)`. No se escribe SQL como texto en el código de la aplicación (solo en las migraciones de datos), así que todos los valores van como parámetros y no hay riesgo de inyección SQL.

Ejemplo: numerar una tarea nueva de forma atómica (`tasks/repository.py`):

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

Ejemplo: un listado trae en **una sola consulta** la tarea, su estado, su padre, el asignado, los detalles de bug y varios contadores, con joins y subconsultas escalares (`TaskRepository._rows`). Así se evita el problema N+1:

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

**Criterios:**

| Aspecto | Solución |
|---|---|
| Sesión | Una `AsyncSession` por petición (`get_db`, inyectada con `Depends`), con `expire_on_commit=False` para poder leer los objetos después del commit sin otra consulta |
| Relaciones | Sin `relationship()` ni carga perezosa. Joins explícitos y alias (`aliased(Task)` para el padre) |
| Filtros, orden y paginación | Objetos de consulta (`TaskFilters`, `Sorting`, `PaginationParams`) que el repositorio traduce a `WHERE` / `ORDER BY` / `LIMIT … OFFSET`. El total se obtiene con un `COUNT` aparte. Siempre hay un criterio de desempate para que las páginas sean estables |
| Búsqueda de texto | `contains()`: `ILIKE '%…%'` escapando los comodines del término |
| Aislamiento | Toda consulta filtra por `organization_id` / `project_id` del contexto de seguridad |
| Concurrencia | `UPDATE … RETURNING` (numeración), `SELECT … FOR UPDATE` (no dejar una organización sin administradores) y restricciones únicas + SAVEPOINT (duplicados por carrera) |

**Transacciones (unidad de trabajo por petición):**

1. `get_db()` abre la sesión. La primera consulta inicia la transacción.
2. Los repositorios **nunca** hacen commit: añaden objetos y hacen `flush` para obtener los ids y valores por defecto.
3. Los servicios envuelven en un **SAVEPOINT** (`async with db.begin_nested()`) las escrituras que pueden chocar con otra petición concurrente. Si salta un `IntegrityError`, solo se deshace el SAVEPOINT y se traduce a una excepción de dominio con un mensaje claro (por ejemplo, «el asignado ya no es miembro del proyecto»).
4. El router hace `await db.commit()` al final. Si algo falla antes, la sesión se cierra sin commit y PostgreSQL deshace todo.

Es el equivalente a un `@Transactional` a nivel de petición en Spring, pero explícito.

**Equivalencias con el ecosistema Java/Spring** (por si ayudan en la memoria):

| Java / Spring + Hibernate | Athena (domain-api) |
|---|---|
| `Session` / `EntityManager` | `AsyncSession` (SQLAlchemy) |
| `HibernateTemplate` / Criteria / JPQL | Constructor de consultas de SQLAlchemy 2.0 (`select()`, `update()`…) en los repositorios |
| DAO / `@Repository` | Clases `*Repository` |
| `@Service` + `@Transactional` | Clases `*Service` + commit en el router y `begin_nested()` para SAVEPOINTs |
| `@RestController` | `APIRouter` |
| DTO + Bean Validation | Esquemas Pydantic |
| Filtro de Spring Security / `@PreAuthorize` | Dependencias `CurrentUser`, `CurrentTenant`, `ProjectContributor`… |
| `@ControllerAdvice` | Traducción de excepciones de dominio en cada router |
| Flyway / Liquibase | Alembic |
| `@MappedSuperclass` | `OrganizationScopedMixin` |
| `@Inheritance(strategy = SINGLE_TABLE)` | Tabla `tasks` con discriminador `type` |

### 3.4 Secuencia de una petición: crear una tarea

![Secuencia crear tarea](img/06-secuencia-crear-tarea.png)

El diagrama sigue `POST /projects/{id}/tasks` por todas las capas, con las sentencias SQL que se envían a PostgreSQL. Muestra en un caso real lo explicado en 3.2 y 3.3:

1. **Autenticación y autorización en las dependencias:** se valida el JWT, se comprueba la membresía en la organización de la cabecera y el rol en el proyecto. Si falla, se responde 401, 403 o 404 sin ejecutar el endpoint.
2. **Lógica de negocio:**
   - validaciones (padre, asignado, estado);
   - estado inicial del workflow;
   - SAVEPOINT;
   - número de tarea con `UPDATE … RETURNING`, que bloquea la fila del proyecto hasta el commit, así que dos altas simultáneas nunca obtienen el mismo número;
   - `INSERT` de la tarea, de su evento de historial y, si es un bug, de sus detalles.
3. **Respuesta:** una consulta con joins devuelve la tarea completa, el router hace `COMMIT` y responde `201`. El front invalida su caché para que los listados se refresquen.

---

## 4. Alternativas descartadas

| Alternativa | Por qué no |
|---|---|
| Una base de datos o un schema por organización | Migraciones N veces, más conexiones y más coste de alta. Las FKs compuestas dan el aislamiento necesario |
| Row Level Security de PostgreSQL | Obliga a fijar la organización en cada conexión del pool. Se podría añadir como segunda barrera más adelante |
| Enums nativos de PostgreSQL | No se pueden quitar valores, y cambiarlos complica las migraciones |
| Una tabla por tipo de tarea | Listados y tablero con `UNION` o muchos joins, y numeración compartida más difícil |
| `relationship()` con carga perezosa | Incompatible con el modo asíncrono y propensa a consultas N+1 |
| Borrado lógico (`deleted_at`) | Obliga a filtrar en todas las consultas y rompe la unicidad. Se usa la desactivación solo para usuarios |
| Organización dentro del JWT | Cambiar de organización obligaría a pedir un token nuevo |
| Refresh tokens | Más complejidad (almacenamiento, revocación) sin necesidad en el alcance actual |

---

## 5. Mantenimiento de los diagramas

- Los `.drawio` se editan con draw.io (aplicación de escritorio o web). Hay que mantenerlos al día con cada migración, igual que [`entity-plan.md`](../domain/entity-plan.md) y `scripts/database/schema_db.sql`.
- Para regenerar las imágenes con la aplicación de escritorio en macOS (desde `docs/design`):

  ```bash
  DRAWIO=/Applications/draw.io.app/Contents/MacOS/draw.io
  for f in *.drawio; do
    "$DRAWIO" -x -f png -s 2 -b 20 -o "img/${f%.drawio}.png" "$f"
    "$DRAWIO" -x -f pdf --crop -o "img/${f%.drawio}.pdf" "$f"
  done
  ```
