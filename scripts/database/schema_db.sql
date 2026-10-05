-- Habilitamos las extensiones necesarias
CREATE EXTENSION IF NOT EXISTS vector;

-- ==========================================
-- 1. ESTRUCTURA MULTI-TENANT (ORGANIZACIONES Y USUARIOS)
-- ==========================================

CREATE SCHEMA IF NOT EXISTS core;

CREATE TABLE core.organizations (
    organization_id UUID PRIMARY KEY DEFAULT uuidv7(),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) UNIQUE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE core.users (
    user_id UUID PRIMARY KEY DEFAULT uuidv7(),
    organization_id UUID NOT NULL REFERENCES core.organizations (organization_id) ON DELETE RESTRICT,
    email VARCHAR(255) NOT NULL UNIQUE, -- always stored lowercase; used as login identifier
    full_name VARCHAR(255),
    hashed_password VARCHAR(255) NOT NULL, -- argon2id (pwdlib)
    disabled BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX ix_core_users_organization_id ON core.users (organization_id);
