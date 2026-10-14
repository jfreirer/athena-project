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
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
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
    CONSTRAINT ck_memberships_role CHECK (role IN ('admin', 'member')),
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
    -- Audit (NULL = unknown). RESTRICT: authors cannot be deleted
    created_by UUID CONSTRAINT fk_projects_created_by REFERENCES core.users (user_id) ON DELETE RESTRICT,
    updated_by UUID CONSTRAINT fk_projects_updated_by REFERENCES core.users (user_id) ON DELETE RESTRICT, -- last editor
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_projects_key_format CHECK (key ~ '^[A-Z][A-Z0-9]{1,9}$'),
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
