-- Enable vector extension to manage embeddings in PostgreSQL
CREATE EXTENSION IF NOT EXISTS vector;

-- ==========================================
-- 1. MULTI-TENANT STRUCTURE (ORGANIZATIONS AND USERS)
-- ==========================================

CREATE SCHEMA IF NOT EXISTS core;

-- Organization: tenant root. Every tenant-scoped table carries organization_id.
CREATE TABLE core.organizations (
    organization_id UUID PRIMARY KEY DEFAULT uuidv7(),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- User: a person. Global (not tenant-scoped); joins organizations through memberships.
CREATE TABLE core.users (
    user_id UUID PRIMARY KEY DEFAULT uuidv7(),
    email VARCHAR(255) NOT NULL UNIQUE, -- always stored lowercase; used as login identifier
    full_name VARCHAR(255),
    hashed_password VARCHAR(255) NOT NULL, -- argon2id (pwdlib)
    disabled BOOLEAN NOT NULL DEFAULT false, -- blocks login in every organization
    -- Platform role: full control over every organization, without memberships. Granted only from the CLI.
    is_superadmin BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Membership: user <-> organization relation with the user's role in it.
-- admin: full control over the organization. member: limited access.
CREATE TABLE core.memberships (
    membership_id UUID PRIMARY KEY DEFAULT uuidv7(),
    user_id UUID NOT NULL REFERENCES core.users (user_id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    role VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_memberships_role CHECK (role IN ('admin', 'member', 'contributor')),
    CONSTRAINT uq_memberships_user_organization UNIQUE (user_id, organization_id)
);

CREATE INDEX ix_core_memberships_organization_id ON core.memberships (organization_id);

-- Team: group of users of an organization, used for assignments.
CREATE TABLE core.teams (
    team_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    name VARCHAR(100) NOT NULL, -- stored stripped; unique per organization, case-insensitive
    description VARCHAR(500),
    -- Audit (NULL = unknown, rows created before auditing). RESTRICT: authors cannot be deleted
    created_by UUID CONSTRAINT fk_teams_created_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    updated_by UUID CONSTRAINT fk_teams_updated_by REFERENCES core.users (user_id) ON DELETE RESTRICT, -- last editor
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    -- Target of the composite FK from team_members (keeps members in the team's organization)
    CONSTRAINT uq_teams_team_organization UNIQUE (team_id, organization_id)
);

CREATE INDEX ix_core_teams_organization_id ON core.teams (organization_id);
CREATE UNIQUE INDEX uq_teams_organization_name ON core.teams (organization_id, lower(name));
CREATE INDEX ix_core_teams_created_by ON core.teams (created_by);
CREATE INDEX ix_core_teams_updated_by ON core.teams (updated_by);

-- Team member: user <-> team relation (plain membership, no role).
-- Composite FKs guarantee the team and the user's membership share the organization:
-- deleting the team or the user's membership in the organization removes the row.
CREATE TABLE core.team_members (
    team_member_id UUID PRIMARY KEY DEFAULT uuidv7(),
    team_id UUID NOT NULL,
    user_id UUID NOT NULL,
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    -- Audit: who added the member (NULL = unknown, rows created before auditing)
    added_by UUID CONSTRAINT fk_team_members_added_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_team_members_team_organization FOREIGN KEY (team_id, organization_id)
        REFERENCES core.teams (team_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT fk_team_members_membership FOREIGN KEY (user_id, organization_id)
        REFERENCES core.memberships (user_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT uq_team_members_team_user UNIQUE (team_id, user_id)
);

CREATE INDEX ix_core_team_members_organization_id ON core.team_members (organization_id);
CREATE INDEX ix_core_team_members_user_organization ON core.team_members (user_id, organization_id);
CREATE INDEX ix_core_team_members_added_by ON core.team_members (added_by);

-- ==========================================
-- 2. PROJECTS
-- ==========================================

-- Project: work container of an organization. Its key prefixes the identifiers of its tasks (ATH-1, ATH-2...).
CREATE TABLE core.projects (
    project_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    key VARCHAR(10) NOT NULL, -- uppercase letter + 1-9 uppercase letters/digits; unique per organization; immutable
    name VARCHAR(100) NOT NULL, -- stored stripped; unique per organization, case-insensitive
    description VARCHAR(2000),
    -- Last task number handed out (atomic UPDATE ... RETURNING). Numbers are never reused
    task_counter INTEGER NOT NULL DEFAULT 0,
    -- Audit (NULL = unknown). RESTRICT: authors cannot be deleted
    created_by UUID CONSTRAINT fk_projects_created_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    updated_by UUID CONSTRAINT fk_projects_updated_by REFERENCES core.users (user_id) ON DELETE RESTRICT, -- last editor
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_projects_key_format CHECK (key ~ '^[A-Z][A-Z0-9]{1,9}$'),
    CONSTRAINT ck_projects_task_counter CHECK (task_counter >= 0),
    CONSTRAINT uq_projects_organization_key UNIQUE (organization_id, key),
    -- Target of the composite FKs from project-scoped tables (keeps them in the project's organization)
    CONSTRAINT uq_projects_project_organization UNIQUE (project_id, organization_id)
);

CREATE INDEX ix_core_projects_organization_id ON core.projects (organization_id);
CREATE UNIQUE INDEX uq_projects_organization_name ON core.projects (organization_id, lower(name));
CREATE INDEX ix_core_projects_created_by ON core.projects (created_by);
CREATE INDEX ix_core_projects_updated_by ON core.projects (updated_by);

-- Project member: user <-> project relation with the user's role in it.
-- admin: manages the project and its members. member: works on the project. viewer: read-only.
-- Organization admins manage every project without needing a row here.
-- Composite FKs guarantee the project and the user's membership share the organization:
-- deleting the project or the user's membership in the organization removes the row.
CREATE TABLE core.project_members (
    project_member_id UUID PRIMARY KEY DEFAULT uuidv7(),
    project_id UUID NOT NULL,
    user_id UUID NOT NULL,
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    role VARCHAR(20) NOT NULL,
    -- Audit: who added the member (NULL = unknown)
    added_by UUID CONSTRAINT fk_project_members_added_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_project_members_role CHECK (role IN ('admin', 'member', 'viewer')),
    CONSTRAINT fk_project_members_project_organization FOREIGN KEY (project_id, organization_id)
        REFERENCES core.projects (project_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT fk_project_members_membership FOREIGN KEY (user_id, organization_id)
        REFERENCES core.memberships (user_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT uq_project_members_project_user UNIQUE (project_id, user_id)
);

CREATE INDEX ix_core_project_members_organization_id ON core.project_members (organization_id);
CREATE INDEX ix_core_project_members_user_organization ON core.project_members (user_id, organization_id);
CREATE INDEX ix_core_project_members_added_by ON core.project_members (added_by);

-- ==========================================
-- 3. WORKFLOWS
-- ==========================================

-- Workflow status: a status of one project. category gives it meaning for the app:
-- todo (not started), in_progress, done (counts as done in progress bars, never overdue).
-- Exactly one initial status per project (new tasks start there): at most one by the
-- partial unique index, at least one by the API. Default workflow of a new project:
-- Por hacer (initial), En curso, En revisión, Hecho, with every transition allowed.
CREATE TABLE core.workflow_statuses (
    status_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    name VARCHAR(50) NOT NULL, -- stored stripped; unique per project, case-insensitive
    category VARCHAR(20) NOT NULL,
    position INTEGER NOT NULL, -- board order (ties: creation order)
    is_initial BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_workflow_statuses_category CHECK (category IN ('todo', 'in_progress', 'done')),
    CONSTRAINT ck_workflow_statuses_position CHECK (position >= 0),
    -- Target of the composite FKs from tasks and transitions (same project)
    CONSTRAINT uq_workflow_statuses_status_project UNIQUE (status_id, project_id),
    CONSTRAINT fk_workflow_statuses_project_organization FOREIGN KEY (project_id, organization_id)
        REFERENCES core.projects (project_id, organization_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_workflow_statuses_organization_id ON core.workflow_statuses (organization_id);
CREATE INDEX ix_core_workflow_statuses_project_position ON core.workflow_statuses (project_id, position);
CREATE UNIQUE INDEX uq_workflow_statuses_project_name ON core.workflow_statuses (project_id, lower(name));
CREATE UNIQUE INDEX uq_workflow_statuses_project_initial ON core.workflow_statuses (project_id) WHERE is_initial;

-- Workflow transition: a task in from_status_id may move to to_status_id (same project).
-- Deleting a status removes its transitions.
CREATE TABLE core.workflow_transitions (
    transition_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    from_status_id UUID NOT NULL,
    to_status_id UUID NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_workflow_transitions_not_same CHECK (from_status_id <> to_status_id),
    CONSTRAINT uq_workflow_transitions_from_to UNIQUE (from_status_id, to_status_id),
    CONSTRAINT fk_workflow_transitions_project_organization FOREIGN KEY (project_id, organization_id)
        REFERENCES core.projects (project_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT fk_workflow_transitions_from_status FOREIGN KEY (from_status_id, project_id)
        REFERENCES core.workflow_statuses (status_id, project_id) ON DELETE CASCADE,
    CONSTRAINT fk_workflow_transitions_to_status FOREIGN KEY (to_status_id, project_id)
        REFERENCES core.workflow_statuses (status_id, project_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_workflow_transitions_organization_id ON core.workflow_transitions (organization_id);
CREATE INDEX ix_core_workflow_transitions_project_id ON core.workflow_transitions (project_id);
CREATE INDEX ix_core_workflow_transitions_to_status_id ON core.workflow_transitions (to_status_id);

-- ==========================================
-- 4. TASKS
-- ==========================================

-- Task: work item of a project, shown as <project key>-<number> (ATH-12).
-- type: epic (no parent) > task / bug (optionally in an epic) > subtask (always in a task or bug).
-- The parent's type is checked by the API (types never change).
-- Deleting a task deletes its subtasks; the API unlinks the tasks of an epic before deleting it.
-- Status changes must follow a workflow transition (checked by the API).
CREATE TABLE core.tasks (
    task_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    number INTEGER NOT NULL, -- from projects.task_counter; unique per project, immutable, never reused
    type VARCHAR(20) NOT NULL, -- immutable
    parent_id UUID, -- epic of a task / task of a subtask (same project)
    title VARCHAR(255) NOT NULL, -- stored stripped
    description TEXT,
    status_id UUID NOT NULL, -- a status of the project's workflow
    priority VARCHAR(20) NOT NULL DEFAULT 'medium',
    assignee_id UUID, -- a member of the project
    due_date DATE,
    estimate_minutes INTEGER, -- initial estimate (tasks and bugs only)
    -- Audit (NULL = unknown): created_by is the reporter. RESTRICT: authors cannot be deleted
    created_by UUID CONSTRAINT fk_tasks_created_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    updated_by UUID CONSTRAINT fk_tasks_updated_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_tasks_number CHECK (number > 0),
    CONSTRAINT ck_tasks_type CHECK (type IN ('epic', 'task', 'bug', 'subtask')),
    CONSTRAINT ck_tasks_priority CHECK (priority IN ('low', 'medium', 'high', 'urgent')),
    CONSTRAINT ck_tasks_parent CHECK (
        (type = 'epic' AND parent_id IS NULL)
        OR type IN ('task', 'bug')
        OR (type = 'subtask' AND parent_id IS NOT NULL)
    ),
    CONSTRAINT ck_tasks_not_own_parent CHECK (parent_id <> task_id),
    -- Epics add up their children's estimates; subtasks count in their parent's
    CONSTRAINT ck_tasks_estimate CHECK (
        estimate_minutes IS NULL OR (estimate_minutes > 0 AND type IN ('task', 'bug'))
    ),
    CONSTRAINT uq_tasks_project_number UNIQUE (project_id, number),
    -- Target of the composite FK from the children (keeps them in the parent's project)
    CONSTRAINT uq_tasks_task_project UNIQUE (task_id, project_id),
    -- Target of the FK from bug_details (only bugs have them)
    CONSTRAINT uq_tasks_task_type_organization UNIQUE (task_id, type, organization_id),
    -- NO ACTION (checked at end of statement): a status in use cannot be deleted, but
    -- deleting the project cascades to both its tasks and its statuses
    CONSTRAINT fk_tasks_status_project FOREIGN KEY (status_id, project_id)
        REFERENCES core.workflow_statuses (status_id, project_id),
    CONSTRAINT fk_tasks_project_organization FOREIGN KEY (project_id, organization_id)
        REFERENCES core.projects (project_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT fk_tasks_parent_project FOREIGN KEY (parent_id, project_id)
        REFERENCES core.tasks (task_id, project_id) ON DELETE CASCADE,
    -- Leaving the project (or the organization) unassigns the user: only assignee_id is cleared
    CONSTRAINT fk_tasks_assignee_project_member FOREIGN KEY (project_id, assignee_id)
        REFERENCES core.project_members (project_id, user_id) ON DELETE SET NULL (assignee_id)
);

CREATE INDEX ix_core_tasks_organization_id ON core.tasks (organization_id);
CREATE INDEX ix_core_tasks_parent_id ON core.tasks (parent_id);
CREATE INDEX ix_core_tasks_project_assignee ON core.tasks (project_id, assignee_id);
CREATE INDEX ix_core_tasks_created_by ON core.tasks (created_by);
CREATE INDEX ix_core_tasks_updated_by ON core.tasks (updated_by);
CREATE INDEX ix_core_tasks_status_id ON core.tasks (status_id);

-- Bug details: data specific to bugs, 1:1 with their task. task_type can only be 'bug' and is
-- part of the FK, so the database rejects details for other types. Deleting the bug deletes them.
CREATE TABLE core.bug_details (
    task_id UUID PRIMARY KEY,
    task_type VARCHAR(20) NOT NULL DEFAULT 'bug',
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    severity VARCHAR(20) NOT NULL, -- impact; independent of the task's priority
    steps_to_reproduce TEXT,
    environment VARCHAR(255), -- browser, OS, device, deployment...
    affected_version VARCHAR(50),
    -- How it was resolved (optional; references for the resolution proposals of rag-api)
    resolution VARCHAR(20),
    root_cause TEXT,
    resolution_summary TEXT,
    fixed_in_version VARCHAR(50),
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_bug_details_task_type CHECK (task_type = 'bug'),
    CONSTRAINT ck_bug_details_severity CHECK (severity IN ('blocker', 'critical', 'major', 'minor', 'trivial')),
    CONSTRAINT ck_bug_details_resolution CHECK (resolution IN ('fixed', 'duplicate', 'cannot_reproduce', 'wont_fix', 'works_as_designed')),
    CONSTRAINT fk_bug_details_task FOREIGN KEY (task_id, task_type, organization_id)
        REFERENCES core.tasks (task_id, type, organization_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_bug_details_organization_id ON core.bug_details (organization_id);

-- ==========================================
-- 5. TIME TRACKING
-- ==========================================

-- Time entry: time a user spent on a task, bug or subtask on a day. Epics take no entries
-- (they add up their children's): task_type is part of the FK and can never be 'epic'.
-- Deleting the task (or the project) deletes its entries. user_id points to the user, not to
-- the project membership, so the entries are kept when the user leaves the project.
-- Dates in the future are rejected by the API.
CREATE TABLE core.time_entries (
    time_entry_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    task_id UUID NOT NULL,
    task_type VARCHAR(20) NOT NULL, -- copy of the task's type (immutable)
    user_id UUID NOT NULL CONSTRAINT fk_time_entries_user REFERENCES core.users (user_id) ON DELETE RESTRICT,
    work_date DATE NOT NULL,
    minutes INTEGER NOT NULL,
    comment VARCHAR(500),
    -- Audit: who created the entry
    created_by UUID CONSTRAINT fk_time_entries_created_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_time_entries_task_type CHECK (task_type IN ('task', 'bug', 'subtask')),
    CONSTRAINT ck_time_entries_minutes CHECK (minutes > 0 AND minutes <= 1440), -- up to a day
    CONSTRAINT fk_time_entries_task_project FOREIGN KEY (task_id, project_id)
        REFERENCES core.tasks (task_id, project_id) ON DELETE CASCADE,
    CONSTRAINT fk_time_entries_task_type FOREIGN KEY (task_id, task_type, organization_id)
        REFERENCES core.tasks (task_id, type, organization_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_time_entries_organization_id ON core.time_entries (organization_id);
CREATE INDEX ix_core_time_entries_task_id ON core.time_entries (task_id);
CREATE INDEX ix_core_time_entries_project_date ON core.time_entries (project_id, work_date);
CREATE INDEX ix_core_time_entries_user_id ON core.time_entries (user_id);
CREATE INDEX ix_core_time_entries_created_by ON core.time_entries (created_by);

-- ==========================================
-- 6. COMMENTS AND ACTIVITY
-- ==========================================

-- Comment: plain text on a project (task_id NULL) or on one of its work items. No replies.
-- Deleting the task or the project deletes its comments; they survive the author leaving.
CREATE TABLE core.comments (
    comment_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    task_id UUID, -- NULL: comment on the project itself
    author_id UUID NOT NULL CONSTRAINT fk_comments_author REFERENCES core.users (user_id) ON DELETE RESTRICT,
    body TEXT NOT NULL, -- stored stripped
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    edited_at TIMESTAMP WITH TIME ZONE, -- last edit of the text (NULL: never)
    CONSTRAINT ck_comments_body CHECK (length(body) BETWEEN 1 AND 10000),
    -- Target of the composite FK from rag.chunks
    CONSTRAINT uq_comments_comment_organization UNIQUE (comment_id, organization_id),
    CONSTRAINT fk_comments_project_organization FOREIGN KEY (project_id, organization_id)
        REFERENCES core.projects (project_id, organization_id) ON DELETE CASCADE,
    CONSTRAINT fk_comments_task_project FOREIGN KEY (task_id, project_id)
        REFERENCES core.tasks (task_id, project_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_comments_organization_id ON core.comments (organization_id);
CREATE INDEX ix_core_comments_task_created ON core.comments (task_id, created_at);
CREATE INDEX ix_core_comments_project_created ON core.comments (project_id, created_at);
CREATE INDEX ix_core_comments_author_id ON core.comments (author_id);

-- Task event: append-only history of a work item, written by the API with each change.
-- kind: created {type, title} | field_changed / bug_changed {field, from, to, reason?}.
-- Values are snapshots (names, not ids) so the history reads right after renames and deletions;
-- long texts (description, steps to reproduce) store no values. Deleting the task deletes it.
CREATE TABLE core.task_events (
    event_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    project_id UUID NOT NULL,
    task_id UUID NOT NULL,
    actor_id UUID NOT NULL CONSTRAINT fk_task_events_actor REFERENCES core.users (user_id) ON DELETE RESTRICT,
    kind VARCHAR(20) NOT NULL,
    data JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_task_events_kind CHECK (kind IN ('created', 'field_changed', 'bug_changed')),
    CONSTRAINT fk_task_events_task_project FOREIGN KEY (task_id, project_id)
        REFERENCES core.tasks (task_id, project_id) ON DELETE CASCADE
);

CREATE INDEX ix_core_task_events_organization_id ON core.task_events (organization_id);
CREATE INDEX ix_core_task_events_task_created ON core.task_events (task_id, created_at);
CREATE INDEX ix_core_task_events_project_id ON core.task_events (project_id);
CREATE INDEX ix_core_task_events_actor_id ON core.task_events (actor_id);
