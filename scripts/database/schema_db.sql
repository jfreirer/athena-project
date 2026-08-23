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
