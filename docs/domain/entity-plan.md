# Entity Plan: modelo de datos de domain-api

> Estado: **implementado** · Servicio: `apps/backend/domain-api` · Schema: `core` · Migración head: `f0885fb99347` · Actualizado: 2026-10-17

Documento de consulta con el estado actual de las tablas que gestiona domain-api: entidades, columnas, relaciones, restricciones, reglas de borrado y reglas de negocio que se apoyan en la base de datos. La fuente de verdad son los modelos (`app/modules/*/models.py`) y las migraciones (`alembic/versions/`). Si cambian, este documento debe actualizarse en el mismo cambio.

## Resumen

| # | Tabla | Modelo | Módulo | Tenant (`organization_id`) | Descripción |
|---|---|---|---|---|---|
| 1 | `core.organizations` | `Organization` | `organizations` | Es la raíz | Organización (tenant) |
| 2 | `core.users` | `User` | `users` | No (global) | Persona; identificada por email |
| 3 | `core.memberships` | `Membership` | `memberships` | Sí | Usuario dentro de una organización, con rol |
| 4 | `core.teams` | `Team` | `teams` | Sí | Grupo de usuarios de una organización |
| 5 | `core.team_members` | `TeamMember` | `teams` | Sí | Usuario dentro de un equipo |
| 6 | `core.projects` | `Project` | `projects` | Sí | Proyecto; su `key` numera las tareas |
| 7 | `core.project_members` | `ProjectMember` | `projects` | Sí | Usuario dentro de un proyecto, con rol |
| 8 | `core.workflow_statuses` | `WorkflowStatus` | `workflows` | Sí | Estado del flujo de trabajo de un proyecto |
| 9 | `core.workflow_transitions` | `WorkflowTransition` | `workflows` | Sí | Cambio de estado permitido |
| 10 | `core.tasks` | `Task` | `tasks` | Sí | Elemento de trabajo: epic, task, bug o subtask |
| 11 | `core.bug_details` | `BugDetails` | `tasks` | Sí | Datos específicos de un bug (1:1) |
| 12 | `core.time_entries` | `TimeEntry` | `time_entries` | Sí | Tiempo imputado a una tarea |
| 13 | `core.comments` | `Comment` | `comments` | Sí | Comentario de un proyecto o de una tarea |
| 14 | `core.task_events` | `TaskEvent` | `activity` | Sí | Historial (solo inserción) de una tarea |

Todas las tablas se registran para Alembic en `app/models.py`.

## Infraestructura

- **Motor:** PostgreSQL 18 (imagen `pgvector/pgvector:pg18`, `infra/docker/docker-compose.yml`, puerto local `54320`). Se necesita PG 18 por la función nativa `uuidv7()`.
- **Acceso:** SQLAlchemy 2 asíncrono con `asyncpg` (`app/core/database.py`). `Base(DeclarativeBase)` es la base de todos los modelos.
- **Migraciones:** Alembic asíncrono (`alembic/env.py`) con `include_schemas=True`. La tabla `alembic_version` está en el schema por defecto (`public`).
- **Script SQL de referencia:** `scripts/database/schema_db.sql` (espejo manual del schema `core`) y datos de ejemplo en `scripts/database/sample_data*.sql`.
- **Diagramas:** en `docs/design/` (ver `docs/design/diseno-tecnico.md`). `01-relacional-tablas-asociaciones.drawio` muestra las 14 tablas con sus claves y asociaciones; `02-relacional-detalle-tablas.drawio`, además, todas las columnas, tipos y restricciones únicas. Las relaciones llevan su `ON DELETE`. Están al día con `f0885fb99347`. La sección **Modelo relacional** de este documento muestra la misma información de forma resumida.

## Convenciones

- **Schema:** todas las tablas están en `core`.
- **Clave primaria:** UUID con el nombre de la entidad (`project_id`, `task_id`…), generado con `server_default uuidv7()` (ordenable por tiempo). Excepciones: `bug_details` usa `task_id` como PK (1:1) y `task_events` usa `event_id`, `workflow_statuses` usa `status_id` y `workflow_transitions` usa `transition_id`.
- **Multi-tenant:** toda tabla de un tenant usa `OrganizationScopedMixin` (`app/core/models.py`), que añade `organization_id UUID NOT NULL` → `core.organizations` con **`ON DELETE RESTRICT`** y un índice `ix_core_<tabla>_organization_id`.
- **FKs compuestas tenant-safe:** las relaciones entre tablas de un tenant incluyen `organization_id` o `project_id` en la FK (p. ej. `(project_id, organization_id)` → `projects`). Así la BD impide relacionar filas de organizaciones o proyectos distintos. Por eso existen restricciones únicas "redundantes" con la PK, como `uq_projects_project_organization`, que sirven como destino de esas FKs.
- **Enums:** se guardan como `VARCHAR(20)` + CHECK (`native_enum=False`, `create_constraint=True`), con `StrEnum` en Python. Añadir un valor solo requiere cambiar el CHECK en una migración.
- **Auditoría:** `audit_user_column()` crea columnas `created_by` / `updated_by` / `added_by` → `core.users` con **`ON DELETE RESTRICT`** e índice. Apuntan a `users` (no a `memberships`) para que el registro sobreviva a la salida del autor de la organización. Son nullable solo por las filas anteriores a la auditoría; el servicio siempre las rellena.
- **Timestamps:** `created_at` / `updated_at` son `TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP`; `updated_at` usa `onupdate=func.now()` en el ORM. Se cumple en todas las tablas, incluida `organizations` desde `f0885fb99347`. Las tablas solo de inserción (`workflow_transitions`, `task_events`) tienen solo `created_at`. Los servicios no actualizan `updated_at` / `updated_by` si un PATCH no cambia ningún valor.
- **Unicidad sin distinguir mayúsculas:** índices únicos de expresión sobre `lower(name)` (`uq_projects_organization_name`, `uq_teams_organization_name`, `uq_workflow_statuses_project_name`). Los textos se guardan sin espacios al principio ni al final (stripped).
- **Nombres de restricciones:** `fk_<tabla>_*`, `uq_<tabla>_*`, `ck_<tabla>_*`, `ix_core_<tabla>_*`. Las FKs simples que vienen del mixin y las primeras tablas usan el nombre por defecto de Postgres (`<tabla>_<columna>_fkey`, `<tabla>_<columna>_key`).
- **Sin borrado lógico:** los borrados son físicos y se apoyan en `CASCADE` / `RESTRICT` / `SET NULL`. Los usuarios se desactivan (`disabled`) en lugar de borrarse.

## Modelo relacional

```mermaid
erDiagram
    organizations ||--o{ memberships : "RESTRICT"
    users ||--o{ memberships : "CASCADE"
    organizations ||--o{ teams : "RESTRICT"
    teams ||--o{ team_members : "CASCADE"
    memberships ||--o{ team_members : "CASCADE (user_id, organization_id)"
    organizations ||--o{ projects : "RESTRICT"
    projects ||--o{ project_members : "CASCADE"
    memberships ||--o{ project_members : "CASCADE (user_id, organization_id)"
    projects ||--o{ workflow_statuses : "CASCADE"
    projects ||--o{ workflow_transitions : "CASCADE"
    workflow_statuses ||--o{ workflow_transitions : "from / to, CASCADE"
    projects ||--o{ tasks : "CASCADE"
    tasks |o--o{ tasks : "parent_id, CASCADE"
    workflow_statuses ||--o{ tasks : "status_id, NO ACTION"
    project_members |o--o{ tasks : "assignee_id, SET NULL"
    tasks ||--o| bug_details : "solo type=bug, CASCADE"
    tasks ||--o{ time_entries : "no epics, CASCADE"
    users ||--o{ time_entries : "user_id, RESTRICT"
    projects ||--o{ comments : "CASCADE"
    tasks |o--o{ comments : "task_id opcional, CASCADE"
    users ||--o{ comments : "author_id, RESTRICT"
    tasks ||--o{ task_events : "CASCADE"
    users ||--o{ task_events : "actor_id, RESTRICT"

    organizations {
        uuid organization_id PK
        varchar name
        varchar domain UK
    }
    users {
        uuid user_id PK
        varchar email UK
        varchar full_name
        varchar hashed_password
        bool disabled
        bool is_superadmin
    }
    memberships {
        uuid membership_id PK
        uuid user_id FK
        uuid organization_id FK
        varchar role
    }
    teams {
        uuid team_id PK
        uuid organization_id FK
        varchar name
        varchar description
    }
    team_members {
        uuid team_member_id PK
        uuid team_id FK
        uuid user_id FK
        uuid organization_id FK
    }
    projects {
        uuid project_id PK
        uuid organization_id FK
        varchar key
        varchar name
        int task_counter
    }
    project_members {
        uuid project_member_id PK
        uuid project_id FK
        uuid user_id FK
        uuid organization_id FK
        varchar role
    }
    workflow_statuses {
        uuid status_id PK
        uuid project_id FK
        varchar name
        varchar category
        int position
        bool is_initial
    }
    workflow_transitions {
        uuid transition_id PK
        uuid project_id FK
        uuid from_status_id FK
        uuid to_status_id FK
    }
    tasks {
        uuid task_id PK
        uuid project_id FK
        int number
        varchar type
        uuid parent_id FK
        uuid status_id FK
        uuid assignee_id FK
        varchar priority
    }
    bug_details {
        uuid task_id PK
        varchar task_type
        varchar severity
    }
    time_entries {
        uuid time_entry_id PK
        uuid task_id FK
        varchar task_type
        uuid user_id FK
        date work_date
        int minutes
    }
    comments {
        uuid comment_id PK
        uuid project_id FK
        uuid task_id FK
        uuid author_id FK
        text body
    }
    task_events {
        uuid event_id PK
        uuid task_id FK
        uuid actor_id FK
        varchar kind
        jsonb data
    }
```

Por claridad, el diagrama omite `organization_id` en la mayoría de tablas y las columnas de auditoría (`created_by`, `updated_by`, `added_by` → `users`, todas RESTRICT).

## Entidades

Notación: `?` = nullable. Todas las tablas de tenant tienen además `organization_id` (mixin), salvo que se indique lo contrario.

### 1. `core.organizations`: Organization
Raíz del tenant. `app/modules/organizations/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `organization_id` | UUID PK | `uuidv7()` |
| `name` | VARCHAR(255) NOT NULL | |
| `domain?` | VARCHAR(255) | Único (`organizations_domain_key`) |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | Desde `f0885fb99347` (antes admitían nulos) |

- Solo se pueden borrar organizaciones vacías: todas las tablas de tenant la referencian con `RESTRICT` (`OrganizationService.delete` → `OrganizationNotEmpty`).
- La restricción NOT NULL de la PK se llama `organizations_id_not_null` en las BDs creadas con Alembic, porque PG 18 le puso nombre antes de renombrar `id` → `organization_id`. En `schema_db.sql` se llama `organizations_organization_id_not_null`. No tiene efecto funcional.

### 2. `core.users`: User
Persona global (no pertenece a un tenant). `app/modules/users/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `user_id` | UUID PK | `uuidv7()` |
| `email` | VARCHAR(255) NOT NULL | Único (`users_email_key`). Se guarda normalizado (sin espacios, en minúsculas). Es el identificador de login |
| `full_name?` | VARCHAR(255) | |
| `hashed_password` | VARCHAR(255) NOT NULL | |
| `disabled` | BOOLEAN NOT NULL | Por defecto `false`. Sustituye al borrado |
| `is_superadmin` | BOOLEAN NOT NULL | Por defecto `false`. Control total sobre todas las organizaciones sin membresía. Solo se concede por CLI (`app.scripts.set_superadmin`, `create_user --superadmin`) |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- En la práctica un usuario no se puede borrar si aparece como autor (auditoría, comentarios, eventos, imputaciones): todas esas FKs son `RESTRICT`.

### 3. `core.memberships`: Membership
Relación usuario ↔ organización con rol. `app/modules/memberships/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `membership_id` | UUID PK | |
| `user_id` | UUID NOT NULL | FK → `users`, **CASCADE** |
| `organization_id` | UUID NOT NULL | FK → `organizations`, RESTRICT |
| `role` | VARCHAR(20) NOT NULL | `ck_memberships_role`: `admin` \| `member` |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `uq_memberships_user_organization (user_id, organization_id)`: una membresía por usuario y organización. También es el destino de las FKs compuestas de `team_members` y `project_members`.
- Jerarquía de roles: `member` (10) < `admin` (20).
- El servicio impide quitar o degradar al último admin de la organización (`_ensure_not_last_admin`).
- Borrar una membresía elimina en cascada al usuario de los equipos y proyectos de esa organización, y sus tareas quedan sin asignar (vía `project_members`).

### 4. `core.teams`: Team
`app/modules/teams/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `team_id` | UUID PK | |
| `name` | VARCHAR(100) NOT NULL | Único por organización sin distinguir mayúsculas (`uq_teams_organization_name` sobre `(organization_id, lower(name))`) |
| `description?` | VARCHAR(500) | |
| `created_by?`, `updated_by?` | UUID | Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `uq_teams_team_organization (team_id, organization_id)`: destino de la FK compuesta desde `team_members`.

### 5. `core.team_members`: TeamMember
Pertenencia simple, sin rol. `app/modules/teams/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `team_member_id` | UUID PK | |
| `team_id` | UUID NOT NULL | |
| `user_id` | UUID NOT NULL | |
| `added_by?` | UUID | Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `fk_team_members_team_organization (team_id, organization_id)` → `teams`, CASCADE.
- `fk_team_members_membership (user_id, organization_id)` → `memberships`, CASCADE: solo pueden entrar miembros de la organización.
- `uq_team_members_team_user (team_id, user_id)`.
- Índice `ix_core_team_members_user_organization (user_id, organization_id)`.

### 6. `core.projects`: Project
`app/modules/projects/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `project_id` | UUID PK | |
| `key` | VARCHAR(10) NOT NULL | `ck_projects_key_format`: `^[A-Z][A-Z0-9]{1,9}$`. **Inmutable** (prefijo de `ATH-12`) |
| `name` | VARCHAR(100) NOT NULL | Único por organización sin distinguir mayúsculas (`uq_projects_organization_name`) |
| `description?` | VARCHAR(2000) | |
| `task_counter` | INTEGER NOT NULL | Por defecto `0`. `ck_projects_task_counter >= 0`. Último número de tarea asignado |
| `created_by?`, `updated_by?` | UUID | Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `uq_projects_project_organization (project_id, organization_id)`: destino de las FKs compuestas.
- `uq_projects_organization_key (organization_id, key)`.
- `task_counter` se incrementa con un `UPDATE … RETURNING` atómico. Los números no se reutilizan al borrar tareas.
- Al crear un proyecto, el servicio crea en la misma transacción el workflow por defecto y, si corresponde, añade al creador como `admin` del proyecto.
- Borrar un proyecto borra en cascada sus miembros, estados, transiciones, tareas (y con ellas bug_details, time_entries, comments y task_events).

### 7. `core.project_members`: ProjectMember
`app/modules/projects/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `project_member_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `user_id` | UUID NOT NULL | |
| `role` | VARCHAR(20) NOT NULL | `ck_project_members_role`: `admin` \| `member` \| `viewer` |
| `added_by?` | UUID | Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `fk_project_members_project_organization (project_id, organization_id)` → `projects`, CASCADE.
- `fk_project_members_membership (user_id, organization_id)` → `memberships`, CASCADE.
- `uq_project_members_project_user (project_id, user_id)`: también es el destino de la FK del asignado en `tasks`.
- Índice `ix_core_project_members_user_organization (user_id, organization_id)`.
- Jerarquía: `viewer` (10) < `member` (20) < `admin` (30). Los admins de la organización y los superadmins tienen control total sobre todos los proyectos sin necesitar rol de proyecto.

### 8. `core.workflow_statuses`: WorkflowStatus
Cada proyecto tiene sus propios estados. `app/modules/workflows/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `status_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `name` | VARCHAR(50) NOT NULL | Único por proyecto sin distinguir mayúsculas (`uq_workflow_statuses_project_name`) |
| `category` | VARCHAR(20) NOT NULL | `ck_workflow_statuses_category`: `todo` \| `in_progress` \| `done` |
| `position` | INTEGER NOT NULL | `ck_workflow_statuses_position >= 0`. Orden de las columnas del tablero |
| `is_initial` | BOOLEAN NOT NULL | Por defecto `false` |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `fk_workflow_statuses_project_organization (project_id, organization_id)` → `projects`, CASCADE.
- `uq_workflow_statuses_status_project (status_id, project_id)`: destino de las FKs de `tasks` y `workflow_transitions`.
- `uq_workflow_statuses_project_initial` (índice único parcial `WHERE is_initial`): como mucho un estado inicial por proyecto. El servicio garantiza que haya al menos uno y no permite borrar el inicial.
- Índice `ix_core_workflow_statuses_project_position (project_id, position)`.
- `category` es lo que usa el resto de la aplicación: `done` cuenta como terminado en el progreso, y una tarea terminada nunca está vencida.
- Workflow por defecto (`DEFAULT_STATUSES`): `Por hacer` (todo, inicial), `En curso` (in_progress), `En revisión` (in_progress), `Hecho` (done), con transiciones de todos a todos.

### 9. `core.workflow_transitions`: WorkflowTransition
Solo inserción. `app/modules/workflows/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `transition_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `from_status_id` | UUID NOT NULL | |
| `to_status_id` | UUID NOT NULL | |
| `created_at` | TIMESTAMPTZ NOT NULL | |

- `fk_workflow_transitions_project_organization (project_id, organization_id)` → `projects`, CASCADE.
- `fk_workflow_transitions_from_status` / `fk_workflow_transitions_to_status` `(…_status_id, project_id)` → `workflow_statuses`, CASCADE: los dos estados son del mismo proyecto.
- `uq_workflow_transitions_from_to (from_status_id, to_status_id)`; `ck_workflow_transitions_not_same`: `from_status_id <> to_status_id`.
- Índices: `ix_core_workflow_transitions_to_status_id`, `ix_core_workflow_transitions_project_id`.
- El servicio reemplaza el conjunto completo de transiciones de un proyecto (`replace_transitions`).

### 10. `core.tasks`: Task
Elemento de trabajo, identificado como `<key>-<number>` (ATH-12). `app/modules/tasks/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `task_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `number` | INTEGER NOT NULL | `ck_tasks_number > 0`. Sale de `projects.task_counter`. **Inmutable** |
| `type` | VARCHAR(20) NOT NULL | `ck_tasks_type`: `epic` \| `task` \| `bug` \| `subtask`. **Inmutable** |
| `parent_id?` | UUID | Padre en el mismo proyecto |
| `title` | VARCHAR(255) NOT NULL | |
| `description?` | TEXT | Texto plano; la API limita la longitud |
| `status_id` | UUID NOT NULL | Estado del workflow del proyecto |
| `priority` | VARCHAR(20) NOT NULL | `ck_tasks_priority`: `low` \| `medium` \| `high` \| `urgent`. Por defecto `medium` |
| `assignee_id?` | UUID | Debe ser miembro del proyecto |
| `due_date?` | DATE | |
| `estimate_minutes?` | INTEGER | Solo `task` y `bug` |
| `created_by?` | UUID | Informador. Auditoría → `users`, RESTRICT |
| `updated_by?` | UUID | Último editor. Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

FKs:
- `fk_tasks_project_organization (project_id, organization_id)` → `projects`, CASCADE.
- `fk_tasks_parent_project (parent_id, project_id)` → `tasks (task_id, project_id)`, CASCADE: borrar una tarea o un bug borra sus subtareas.
- `fk_tasks_assignee_project_member (project_id, assignee_id)` → `project_members (project_id, user_id)`, **`ON DELETE SET NULL (assignee_id)`**: si el usuario sale del proyecto o de la organización, solo se limpia el asignado.
- `fk_tasks_status_project (status_id, project_id)` → `workflow_statuses`, **NO ACTION**: no se puede borrar un estado en uso. Se comprueba al final de la sentencia, así que borrar un proyecto sigue borrando en cascada sus tareas y estados.

Restricciones únicas:
- `uq_tasks_task_project (task_id, project_id)`: destino de las FKs desde subtareas, `time_entries`, `comments` y `task_events`.
- `uq_tasks_task_type_organization (task_id, type, organization_id)`: destino de las FKs de `bug_details` y `time_entries`, que comprueban el tipo.
- `uq_tasks_project_number (project_id, number)`.

CHECK:
- `ck_tasks_parent`: un `epic` no tiene padre, una `subtask` siempre tiene padre, `task`/`bug` pueden tenerlo o no.
- `ck_tasks_not_own_parent`: `parent_id <> task_id`.
- `ck_tasks_estimate`: `estimate_minutes IS NULL OR (estimate_minutes > 0 AND type IN ('task','bug'))`.

Índices: `ix_core_tasks_parent_id`, `ix_core_tasks_project_assignee (project_id, assignee_id)`, `ix_core_tasks_status_id`, más los de `organization_id`, `created_by` y `updated_by`.

Jerarquía (`PARENT_TYPES`; el tipo del padre lo comprueba `TaskService`):

| Tipo | Padre permitido |
|---|---|
| `epic` | Ninguno |
| `task` | `epic` (opcional) |
| `bug` | `epic` (opcional) |
| `subtask` | `task` o `bug` (obligatorio) |

Reglas del servicio:
- Las tareas nuevas empiezan en el estado inicial, salvo que se indique otro estado del workflow.
- Un cambio de estado solo se permite si existe la transición `from → to`.
- Borrar un epic **no** borra sus tareas: el servicio las desvincula primero (`parent_id = NULL`) y lo registra en su historial con el motivo `epic_deleted`.
- Al borrar un estado con tareas, hay que indicar un estado destino (`move_tasks_to`); los cambios se registran en el historial con el motivo `status_deleted`.

### 11. `core.bug_details`: BugDetails
Relación 1:1 con `tasks`, solo para bugs. `app/modules/tasks/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `task_id` | UUID PK | |
| `task_type` | VARCHAR(20) NOT NULL | Por defecto `bug`. `ck_bug_details_task_type`: `= 'bug'` |
| `severity` | VARCHAR(20) NOT NULL | `ck_bug_details_severity`: `blocker` \| `critical` \| `major` \| `minor` \| `trivial` |
| `steps_to_reproduce?` | TEXT | |
| `environment?` | VARCHAR(255) | Navegador, SO, dispositivo, despliegue… |
| `affected_version?` | VARCHAR(50) | |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `fk_bug_details_task (task_id, task_type, organization_id)` → `tasks (task_id, type, organization_id)`, CASCADE. Como `task_type` solo puede ser `bug`, la BD rechaza detalles en tareas de otro tipo.
- El servicio crea la fila al crear un bug. Editar los detalles actualiza `tasks.updated_at` / `updated_by`.

### 12. `core.time_entries`: TimeEntry
Tiempo dedicado por un usuario a una tarea en un día. `app/modules/time_entries/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `time_entry_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `task_id` | UUID NOT NULL | |
| `task_type` | VARCHAR(20) NOT NULL | Copia del tipo de la tarea. `ck_time_entries_task_type`: `task` \| `bug` \| `subtask` |
| `user_id` | UUID NOT NULL | Quién hizo el trabajo. FK `fk_time_entries_user` → `users`, RESTRICT |
| `work_date` | DATE NOT NULL | No puede ser futura (lo valida la API) |
| `minutes` | INTEGER NOT NULL | `ck_time_entries_minutes`: `> 0 AND <= 1440` |
| `comment?` | VARCHAR(500) | |
| `created_by?` | UUID | Auditoría → `users`, RESTRICT |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |

- `fk_time_entries_task_project (task_id, project_id)` → `tasks`, CASCADE.
- `fk_time_entries_task_type (task_id, task_type, organization_id)` → `tasks`, CASCADE: con el CHECK, impide imputar a epics (un epic suma el tiempo de sus hijos).
- `user_id` apunta a `users` y no a `project_members`: las imputaciones se conservan como historial aunque el usuario salga del proyecto.
- Índices: `ix_core_time_entries_task_id`, `ix_core_time_entries_project_date (project_id, work_date)`, `ix_core_time_entries_user_id`.

### 13. `core.comments`: Comment
Comentario sobre un proyecto (`task_id` NULL) o sobre una de sus tareas. `app/modules/comments/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `comment_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `task_id?` | UUID | NULL: comentario del proyecto |
| `author_id` | UUID NOT NULL | FK `fk_comments_author` → `users`, RESTRICT |
| `body` | TEXT NOT NULL | Texto plano sin espacios al principio ni al final. `ck_comments_body`: `length(body) BETWEEN 1 AND 10000` |
| `created_at`, `updated_at` | TIMESTAMPTZ NOT NULL | |
| `edited_at?` | TIMESTAMPTZ | Última edición del texto (NULL: nunca) |

- `fk_comments_project_organization (project_id, organization_id)` → `projects`, CASCADE.
- `fk_comments_task_project (task_id, project_id)` → `tasks`, CASCADE (no se aplica cuando `task_id` es NULL, por `MATCH SIMPLE`).
- Índices: `ix_core_comments_task_created (task_id, created_at)`, `ix_core_comments_project_created (project_id, created_at)`, `ix_core_comments_author_id`.

### 14. `core.task_events`: TaskEvent
Historial de una tarea. Solo inserción: nunca se edita ni se borra, salvo junto con su tarea. `app/modules/activity/models.py`

| Columna | Tipo | Notas |
|---|---|---|
| `event_id` | UUID PK | |
| `project_id` | UUID NOT NULL | |
| `task_id` | UUID NOT NULL | |
| `actor_id` | UUID NOT NULL | FK `fk_task_events_actor` → `users`, RESTRICT |
| `kind` | VARCHAR(20) NOT NULL | `ck_task_events_kind`: `created` \| `field_changed` \| `bug_changed` |
| `data` | JSONB NOT NULL | Por defecto `'{}'` |
| `created_at` | TIMESTAMPTZ NOT NULL | |

- `fk_task_events_task_project (task_id, project_id)` → `tasks`, CASCADE.
- Índices: `ix_core_task_events_task_created (task_id, created_at)`, `ix_core_task_events_project_id`, `ix_core_task_events_actor_id`.
- Contenido de `data` según `kind`:
  - `created`: `{"type", "title"}`
  - `field_changed`: `{"field", "from", "to", "reason"?}`
  - `bug_changed`: `{"field", "from", "to"}`
- Los valores son instantáneas del momento (p. ej. el nombre del estado o del asignado), para que el historial siga siendo legible después de renombrados o borrados. Los textos largos (descripción, pasos para reproducir) solo registran que cambiaron.
- `reason` (`TaskEventReason`): `status_deleted` | `epic_deleted` | `member_left`.
- Los escribe `ActivityRecorder` (`app/modules/activity/recorder.py`) en la misma transacción que el cambio.

## Comportamiento al borrar

| Se borra… | Efecto |
|---|---|
| Organización | **Bloqueado** (RESTRICT) mientras tenga cualquier fila de tenant |
| Usuario | Borra sus `memberships` (CASCADE) → sus `team_members` y `project_members` → limpia `tasks.assignee_id`. **Bloqueado** si aparece en auditoría, `time_entries.user_id`, `comments.author_id` o `task_events.actor_id`. En la práctica se desactiva (`disabled`) |
| Membresía | Borra sus `team_members` y `project_members` de esa organización → limpia `tasks.assignee_id` |
| Equipo | Borra sus `team_members` |
| Proyecto | Borra `project_members`, `workflow_statuses`, `workflow_transitions`, `tasks`, `comments` y, a través de las tareas, `bug_details`, `time_entries` y `task_events` |
| Miembro de proyecto | Limpia `tasks.assignee_id` (SET NULL) |
| Estado del workflow | Borra sus transiciones. **Bloqueado** (NO ACTION) si alguna tarea lo usa; el servicio mueve antes las tareas a otro estado |
| Tarea / bug | Borra subtareas, `bug_details`, `time_entries`, `comments` y `task_events` |
| Epic | El servicio desvincula sus hijos antes; después se borran sus `comments` y `task_events` |

## Historial de migraciones

Cadena lineal (`alembic/versions/`), de la más antigua a la más reciente:

| # | Revisión | Descripción |
|---|---|---|
| 1 | `ab761b36f49c` | Crea el schema `core` y `organizations` (PK `id`) |
| 2 | `978901907419` | Renombra `organizations.id` → `organization_id` |
| 3 | `087ee885fd08` | Crea `users` (todavía con `organization_id`) |
| 4 | `dafb68e7a270` | Crea `memberships` (roles `owner/admin/member/guest`), migra los datos y hace a los usuarios globales (elimina `users.organization_id`) |
| 5 | `e4c175ab6089` | Crea `teams` y `team_members` |
| 6 | `a7a5064ee3bf` | Auditoría (`created_by`, `updated_by`, `added_by`) en equipos |
| 7 | `d47e1efb466c` | Añade `users.is_superadmin` y reduce los roles a `admin/member` (`owner` → `admin`, `guest` → `member`) |
| 8 | `2644fb3939b3` | Crea `projects` y `project_members` |
| 9 | `40e8714d147a` | Crea `tasks` y añade `projects.task_counter` |
| 10 | `bbf40b34fec3` | Crea `workflow_statuses`, `workflow_transitions` y `bug_details`; crea el workflow por defecto de los proyectos existentes y migra los estados de las tareas |
| 11 | `3c21a7cb073f` | Crea `time_entries` y añade `tasks.estimate_minutes` |
| 12 | `fa471edb70f1` | Crea `comments` y `task_events` |
| 13 | `f0885fb99347` | `organizations.created_at` / `updated_at` pasan a `NOT NULL` (rellena antes los nulos) (**head**) |

Comandos (desde `apps/backend/domain-api`): `uv run alembic upgrade head`, `uv run alembic check`. La migración de datos de `d47e1efb466c` está cubierta por `tests/test_migrations.py`.

## Dependencias externas

- **rag-api** (`docs/rag/entities-plan.md`, pendiente de implementar) creará el schema `rag` en la misma base de datos, con FKs reales hacia `core.organizations`, `core.projects`, `core.tasks` (`uq_tasks_task_project`) y `core.users`. Necesita `core` migrado al menos hasta `fa471edb70f1`. Por tanto, cambiar o eliminar esas restricciones únicas o columnas en `core` afecta a rag-api.

## Pendientes y observaciones

- **`alembic_version`** está en `public`. Cuando exista rag-api, este usará `version_table_schema="rag"` para no chocar.
- **`scripts/database/schema_db.sql`** y los **diagramas relacionales de `docs/design/`** se mantienen a mano: hay que actualizarlos con cada migración, igual que este documento. Están al día con `f0885fb99347`.
- **Entidades de rag-api** (`Document`, `DocumentChunk`…) no aparecen en el diagrama: son del schema `rag`, que aún no está implementado (ver `docs/rag/entities-plan.md`).
- **Tareas que cambian de proyecto:** no está soportado. Las FKs compuestas `(task_id, project_id)` lo impedirían sin `ON UPDATE CASCADE`.
- **Búsqueda de texto:** no hay índices de texto completo (`tsvector`) sobre tareas ni comentarios. Los listados buscan con `ILIKE '%…%'` (`contains()` en `app/core/listing.py`), que no usa índices B-tree; con volúmenes grandes hará falta `pg_trgm` o `tsvector`.

## Cómo mantener este documento

Al añadir o cambiar un modelo:
1. Actualiza la fila en **Resumen**, la sección de la entidad, el diagrama **Modelo relacional** y los diagramas `docs/design/01-*` y `02-*` (también el de clases `03-*` si cambia una entidad).
2. Si cambian FKs u `ondelete`, revisa **Comportamiento al borrar**.
3. Añade la revisión a **Historial de migraciones** y cambia la migración head y la fecha de la cabecera.
4. Si afecta a tablas que referencia rag-api, revisa **Dependencias externas**.
