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
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Membership: user <-> organization relation with the user's role in it.
CREATE TABLE core.memberships (
    membership_id UUID PRIMARY KEY DEFAULT uuidv7(),
    user_id UUID NOT NULL REFERENCES core.users (user_id) ON DELETE CASCADE,
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    role VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT ck_memberships_role CHECK (role IN ('owner', 'admin', 'member', 'guest')),
    CONSTRAINT uq_memberships_user_organization UNIQUE (user_id, organization_id)
);

CREATE INDEX ix_core_memberships_organization_id ON core.memberships (organization_id);
