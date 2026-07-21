-- Habilitamos las extensiones necesarias
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS vector;

-- ==========================================
-- 1. ESTRUCTURA MULTI-TENANT (ORGANIZACIONES Y USUARIOS)
-- ==========================================

CREATE TABLE organizations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    name VARCHAR(255) NOT NULL,
    domain VARCHAR(255) UNIQUE, -- Para registro/SSO corporativo simplificado
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    email VARCHAR(255) UNIQUE NOT NULL,
    full_name VARCHAR(255) NOT NULL,
    role VARCHAR(50) DEFAULT 'member', -- owner, admin, member, viewer
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 2. JERARQUÍA DE PLANIFICACIÓN (PROYECTOS Y ÉPICAS)
-- ==========================================

CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    name VARCHAR(255) NOT NULL,
    key VARCHAR(10) NOT NULL, -- Código corto para tickets (ej: "API", "FRONT")
    description TEXT,
    status VARCHAR(50) DEFAULT 'active', -- planning, active, archived
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(organization_id, key) -- Evita claves duplicadas en la misma organización
);

CREATE TABLE epics (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    title VARCHAR(255) NOT NULL,
    summary TEXT,
    status VARCHAR(50) DEFAULT 'to_do', -- to_do, in_progress, done
    start_date DATE,
    target_date DATE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- ==========================================
-- 3. TAREAS, SUBTAREAS Y GESTIÓN DE BUGS
-- ==========================================

CREATE TABLE tasks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    epic_id UUID REFERENCES epics(id) ON DELETE SET NULL, 
    parent_id UUID REFERENCES tasks(id) ON DELETE CASCADE, -- Si tiene padre, actúa como SUBTAREA
    
    -- Número secuencial por proyecto para que sea legible (ej: "API-42")
    ticket_number INT NOT NULL, 
    
    title VARCHAR(255) NOT NULL,
    description TEXT,
    
    -- Categorización del ciclo de vida
    type VARCHAR(50) NOT NULL DEFAULT 'task', -- 'task', 'subtask', 'bug', 'story'
    status VARCHAR(50) NOT NULL DEFAULT 'backlog', -- backlog, to_do, in_progress, QA, done
    priority VARCHAR(50) NOT NULL DEFAULT 'medium', -- low, medium, high, blocker
    
    reporter_id UUID REFERENCES users(id) ON DELETE SET NULL,
    assignee_id UUID REFERENCES users(id) ON DELETE SET NULL,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,

    UNIQUE(project_id, ticket_number)
);

-- Tabla de extensión para Bugs (Relación 1:1 con Tasks)
-- Almacena los campos específicos de error sin ensuciar la tabla genérica de tareas.
CREATE TABLE bug_details (
    task_id UUID PRIMARY KEY REFERENCES tasks(id) ON DELETE CASCADE,
    environment VARCHAR(100), -- production, staging, sandbox
    browser_or_os VARCHAR(255),
    steps_to_reproduce TEXT NOT NULL,
    expected_behavior TEXT,
    actual_behavior TEXT,
    severity VARCHAR(50) DEFAULT 'minor' -- minor, major, critical, blocker
);

-- ==========================================
-- 4. GESTIÓN DE DOCUMENTACIÓN MULTINIVEL (RAG)
-- ==========================================

CREATE TABLE documents (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    organization_id UUID NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    
    -- Ámbito jerárquico del documento para el RAG
    scope VARCHAR(50) NOT NULL, -- 'global' (transversal), 'project' (de proyecto), 'task' (asociado a ticket/bug)
    
    -- Llaves foráneas dinámicas según el scope elegido
    project_id UUID REFERENCES projects(id) ON DELETE CASCADE,
    task_id UUID REFERENCES tasks(id) ON DELETE CASCADE,
    
    title VARCHAR(255) NOT NULL,
    file_type VARCHAR(10) NOT NULL, -- 'pdf', 'md', 'txt', 'docx'
    storage_url TEXT NOT NULL, -- Endpoint del Object Storage (S3, GCS, etc.)
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    -- Garantía a nivel de base de datos de que las llaves foráneas corresponden con su scope
    CONSTRAINT check_document_scope_integrity CHECK (
        (scope = 'global' AND project_id IS NULL AND task_id IS NULL) OR
        (scope = 'project' AND project_id IS NOT NULL AND task_id IS NULL) OR
        (scope = 'task' AND project_id IS NOT NULL AND task_id IS NOT NULL)
    )
);

-- ==========================================
-- 5. FRAGMENTACIÓN VECTORIAL (EMBEDDINGS PARA RAG)
-- ==========================================

CREATE TABLE document_chunks (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    document_id UUID NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    
    content TEXT NOT NULL, -- Fragmento de texto legible
    
    -- Vector de dimensión estándar (1536 para OpenAI text-embedding-3-small, o 1024 para Cohere v3)
    embedding vector(1536), 
    
    page_number INT, -- Excelente UX para indicarle al usuario dónde leyó la IA dentro de un PDF
    chunk_index INT NOT NULL, -- Posición secuencial del bloque para mantener contexto vecino si se requiere
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Índice HNSW optimizado para búsquedas por similitud de coseno veloces a escala SaaS
CREATE INDEX ON document_chunks USING hnsw (embedding vector_cosine_ops);
