-- ============================================================
-- ATHENA - creacion de la base de datos desde cero
--
-- Este script recrea TODA la base de datos de la aplicacion con
-- su estado actual: el schema `core` (domain-api, 14 tablas) y el
-- schema `rag` (rag-api, 11 tablas), con sus constraints, indices
-- parciales y triggers.
--
-- Generado a partir de las migraciones Alembic aplicadas hasta los
-- heads actuales: core = c1a9b7e2d4f6, rag = e4b8c2f1a7d3
-- (ver apps/backend/*/alembic/versions). Si aniades una migracion
-- nueva, regenera este script (pg_dump --schema-only -n <schema>)
-- o actualizalo a mano junto con la migracion.
--
-- Requiere PostgreSQL 18 (uuidv7() es built-in) y la extension
-- pgvector (para la columna vector de rag.chunk_embeddings).
--
-- Probado sobre: pgvector/pgvector:pg18 (la imagen de dev).
--
-- Uso:
--   psql -h <host> -U athenauser -d athenadb -f scripts/database/schema_db.sql
-- (la base de datos `athenadb` debe existir; las migraciones de
-- Alembic NO son necesarias despues de este script: la BD queda en
-- los mismos heads, que se anotan al final del fichero)
-- ============================================================

-- Extension de pgvector para los embeddings de rag-api
CREATE EXTENSION IF NOT EXISTS vector;

-- Schemas de la aplicacion: core (dominio, domain-api) y rag (IA, rag-api).
-- rag-api es dueno de `rag` y solo LEE de core (sus FKs referencian a core).
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS rag;

------------------------------------------------------------
-- 1. SCHEMA core (domain-api): tablas
------------------------------------------------------------

-- (orden: el dump ya respeta las dependencias de FKs via ALTER TABLE
-- aparte, asi que las tablas pueden crearse en cualquier orden)

-- Name: bug_details; Type: TABLE; Schema: core

CREATE TABLE core.bug_details (
    task_id uuid NOT NULL,
    task_type character varying(20) DEFAULT 'bug'::character varying NOT NULL,
    severity character varying(20) NOT NULL,
    steps_to_reproduce text,
    environment character varying(255),
    affected_version character varying(50),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    resolution character varying(20),
    root_cause text,
    resolution_summary text,
    fixed_in_version character varying(50),
    CONSTRAINT ck_bug_details_resolution CHECK (((resolution)::text = ANY ((ARRAY['fixed'::character varying, 'duplicate'::character varying, 'cannot_reproduce'::character varying, 'wont_fix'::character varying, 'works_as_designed'::character varying])::text[]))),
    CONSTRAINT ck_bug_details_severity CHECK (((severity)::text = ANY ((ARRAY['blocker'::character varying, 'critical'::character varying, 'major'::character varying, 'minor'::character varying, 'trivial'::character varying])::text[]))),
    CONSTRAINT ck_bug_details_task_type CHECK (((task_type)::text = 'bug'::text))
);



--
-- Name: comments; Type: TABLE; Schema: core

CREATE TABLE core.comments (
    comment_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    task_id uuid,
    author_id uuid NOT NULL,
    body text NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    edited_at timestamp with time zone,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_comments_body CHECK (((length(body) >= 1) AND (length(body) <= 10000)))
);



--
-- Name: memberships; Type: TABLE; Schema: core

CREATE TABLE core.memberships (
    membership_id uuid DEFAULT uuidv7() NOT NULL,
    user_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    role character varying(20) NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_memberships_role CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'member'::character varying, 'contributor'::character varying])::text[])))
);



--
-- Name: organizations; Type: TABLE; Schema: core

CREATE TABLE core.organizations (
    organization_id uuid DEFAULT uuidv7() CONSTRAINT organizations_id_not_null NOT NULL,
    name character varying(255) NOT NULL,
    domain character varying(255),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL
);



--
-- Name: project_members; Type: TABLE; Schema: core

CREATE TABLE core.project_members (
    project_member_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    user_id uuid NOT NULL,
    role character varying(20) NOT NULL,
    added_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_project_members_role CHECK (((role)::text = ANY ((ARRAY['admin'::character varying, 'member'::character varying, 'viewer'::character varying])::text[])))
);



--
-- Name: projects; Type: TABLE; Schema: core

CREATE TABLE core.projects (
    project_id uuid DEFAULT uuidv7() NOT NULL,
    key character varying(10) NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(2000),
    created_by uuid,
    updated_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    task_counter integer DEFAULT 0 NOT NULL,
    CONSTRAINT ck_projects_key_format CHECK (((key)::text ~ '^[A-Z][A-Z0-9]{1,9}$'::text)),
    CONSTRAINT ck_projects_task_counter CHECK ((task_counter >= 0))
);



--
-- Name: task_events; Type: TABLE; Schema: core

CREATE TABLE core.task_events (
    event_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    task_id uuid NOT NULL,
    actor_id uuid NOT NULL,
    kind character varying(20) NOT NULL,
    data jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_task_events_kind CHECK (((kind)::text = ANY ((ARRAY['created'::character varying, 'field_changed'::character varying, 'bug_changed'::character varying])::text[])))
);



--
-- Name: tasks; Type: TABLE; Schema: core

CREATE TABLE core.tasks (
    task_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    number integer NOT NULL,
    type character varying(20) NOT NULL,
    parent_id uuid,
    title character varying(255) NOT NULL,
    description text,
    priority character varying(20) DEFAULT 'medium'::character varying NOT NULL,
    assignee_id uuid,
    due_date date,
    created_by uuid,
    updated_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    status_id uuid NOT NULL,
    estimate_minutes integer,
    CONSTRAINT ck_tasks_estimate CHECK (((estimate_minutes IS NULL) OR ((estimate_minutes > 0) AND ((type)::text = ANY ((ARRAY['task'::character varying, 'bug'::character varying])::text[]))))),
    CONSTRAINT ck_tasks_not_own_parent CHECK ((parent_id <> task_id)),
    CONSTRAINT ck_tasks_number CHECK ((number > 0)),
    CONSTRAINT ck_tasks_parent CHECK (((((type)::text = 'epic'::text) AND (parent_id IS NULL)) OR ((type)::text = ANY ((ARRAY['task'::character varying, 'bug'::character varying])::text[])) OR (((type)::text = 'subtask'::text) AND (parent_id IS NOT NULL)))),
    CONSTRAINT ck_tasks_priority CHECK (((priority)::text = ANY ((ARRAY['low'::character varying, 'medium'::character varying, 'high'::character varying, 'urgent'::character varying])::text[]))),
    CONSTRAINT ck_tasks_type CHECK (((type)::text = ANY ((ARRAY['epic'::character varying, 'task'::character varying, 'bug'::character varying, 'subtask'::character varying])::text[])))
);



--
-- Name: team_members; Type: TABLE; Schema: core

CREATE TABLE core.team_members (
    team_member_id uuid DEFAULT uuidv7() NOT NULL,
    team_id uuid NOT NULL,
    user_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    added_by uuid
);



--
-- Name: teams; Type: TABLE; Schema: core

CREATE TABLE core.teams (
    team_id uuid DEFAULT uuidv7() NOT NULL,
    name character varying(100) NOT NULL,
    description character varying(500),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    created_by uuid,
    updated_by uuid
);



--
-- Name: time_entries; Type: TABLE; Schema: core

CREATE TABLE core.time_entries (
    time_entry_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    task_id uuid NOT NULL,
    task_type character varying(20) NOT NULL,
    user_id uuid NOT NULL,
    work_date date NOT NULL,
    minutes integer NOT NULL,
    comment character varying(500),
    created_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_time_entries_minutes CHECK (((minutes > 0) AND (minutes <= 1440))),
    CONSTRAINT ck_time_entries_task_type CHECK (((task_type)::text = ANY ((ARRAY['task'::character varying, 'bug'::character varying, 'subtask'::character varying])::text[])))
);



--
-- Name: users; Type: TABLE; Schema: core

CREATE TABLE core.users (
    user_id uuid DEFAULT uuidv7() NOT NULL,
    email character varying(255) NOT NULL,
    full_name character varying(255),
    hashed_password character varying(255) NOT NULL,
    disabled boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    is_superadmin boolean DEFAULT false NOT NULL
);



--
-- Name: workflow_statuses; Type: TABLE; Schema: core

CREATE TABLE core.workflow_statuses (
    status_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    name character varying(50) NOT NULL,
    category character varying(20) NOT NULL,
    "position" integer NOT NULL,
    is_initial boolean DEFAULT false NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_workflow_statuses_category CHECK (((category)::text = ANY ((ARRAY['todo'::character varying, 'in_progress'::character varying, 'done'::character varying])::text[]))),
    CONSTRAINT ck_workflow_statuses_position CHECK (("position" >= 0))
);



--
-- Name: workflow_transitions; Type: TABLE; Schema: core

CREATE TABLE core.workflow_transitions (
    transition_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid NOT NULL,
    from_status_id uuid NOT NULL,
    to_status_id uuid NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_workflow_transitions_not_same CHECK ((from_status_id <> to_status_id))
);



--

------------------------------------------------------------
-- 2. SCHEMA rag (rag-api): tablas (algunas con FKs a core)
------------------------------------------------------------

-- Name: app_settings; Type: TABLE; Schema: rag

CREATE TABLE rag.app_settings (
    singleton boolean DEFAULT true NOT NULL,
    google_api_key_encrypted text,
    auto_indexing boolean DEFAULT false NOT NULL,
    updated_by uuid,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_app_settings_singleton CHECK (singleton)
);



--
-- Name: bug_resolution_feedback; Type: TABLE; Schema: rag

CREATE TABLE rag.bug_resolution_feedback (
    bug_resolution_feedback_id uuid DEFAULT uuidv7() NOT NULL,
    bug_resolution_suggestion_id uuid NOT NULL,
    user_id uuid NOT NULL,
    rating character varying(20) NOT NULL,
    proposal_index smallint,
    comment character varying(1000),
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_bug_resolution_feedback_proposal_index CHECK (((proposal_index IS NULL) OR (proposal_index >= 0))),
    CONSTRAINT ck_bug_resolution_feedback_rating CHECK (((rating)::text = ANY ((ARRAY['useful'::character varying, 'not_useful'::character varying])::text[])))
);



--
-- Name: bug_resolution_suggestions; Type: TABLE; Schema: rag

CREATE TABLE rag.bug_resolution_suggestions (
    bug_resolution_suggestion_id uuid DEFAULT uuidv7() CONSTRAINT bug_resolution_suggestions_bug_resolution_suggestion_i_not_null NOT NULL,
    project_id uuid NOT NULL,
    task_id uuid NOT NULL,
    requested_by uuid NOT NULL,
    input_snapshot jsonb NOT NULL,
    input_hash character(64) NOT NULL,
    allowed_project_ids uuid[] NOT NULL,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    stage character varying(20),
    similar_bugs jsonb DEFAULT '[]'::jsonb NOT NULL,
    proposals jsonb DEFAULT '[]'::jsonb NOT NULL,
    llm_model character varying(100),
    embedding_model character varying(100),
    prompt_version character varying(20),
    input_tokens integer,
    output_tokens integer,
    attempts smallint DEFAULT 0 NOT NULL,
    max_attempts smallint DEFAULT 3 NOT NULL,
    run_after timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    locked_at timestamp with time zone,
    locked_by character varying(100),
    started_at timestamp with time zone,
    finished_at timestamp with time zone,
    last_error text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_bug_resolution_suggestions_attempts CHECK (((attempts >= 0) AND (max_attempts > 0) AND (attempts <= max_attempts))),
    CONSTRAINT ck_bug_resolution_suggestions_input_hash CHECK ((input_hash ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_bug_resolution_suggestions_stage CHECK (((stage)::text = ANY ((ARRAY['searching'::character varying, 'reading'::character varying, 'drafting'::character varying])::text[]))),
    CONSTRAINT ck_bug_resolution_suggestions_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'generating'::character varying, 'ready'::character varying, 'no_references'::character varying, 'failed'::character varying])::text[])))
);



--
-- Name: chunk_embeddings; Type: TABLE; Schema: rag

CREATE TABLE rag.chunk_embeddings (
    embedding_id uuid DEFAULT uuidv7() NOT NULL,
    chunk_id uuid NOT NULL,
    source_type character varying(20) NOT NULL,
    project_id uuid,
    task_id uuid,
    document_id uuid,
    comment_id uuid,
    embedding_model character varying(100) NOT NULL,
    embedding public.vector(768) NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_chunk_embeddings_source_type CHECK (((source_type)::text = ANY ((ARRAY['document'::character varying, 'project'::character varying, 'task'::character varying, 'comment'::character varying, 'task_history'::character varying])::text[])))
);



--
-- Name: chunks; Type: TABLE; Schema: rag

CREATE TABLE rag.chunks (
    chunk_id uuid DEFAULT uuidv7() NOT NULL,
    source_type character varying(20) NOT NULL,
    document_id uuid,
    document_version_id uuid,
    project_id uuid,
    task_id uuid,
    comment_id uuid,
    source_key uuid GENERATED ALWAYS AS (
CASE source_type
    WHEN 'document'::text THEN document_version_id
    WHEN 'project'::text THEN project_id
    WHEN 'task'::text THEN task_id
    WHEN 'task_history'::text THEN task_id
    WHEN 'comment'::text THEN comment_id
    ELSE NULL::uuid
END) STORED,
    chunk_index integer NOT NULL,
    content text NOT NULL,
    token_count integer NOT NULL,
    content_hash character(64) NOT NULL,
    metadata jsonb DEFAULT '{}'::jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    content_tsv tsvector GENERATED ALWAYS AS (to_tsvector('spanish'::regconfig, content)) STORED,
    CONSTRAINT ck_chunks_content CHECK ((length(content) > 0)),
    CONSTRAINT ck_chunks_content_hash CHECK ((content_hash ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_chunks_index CHECK ((chunk_index >= 0)),
    CONSTRAINT ck_chunks_source_references CHECK (((((source_type)::text = 'document'::text) AND (document_id IS NOT NULL) AND (document_version_id IS NOT NULL) AND (comment_id IS NULL) AND ((task_id IS NULL) OR (project_id IS NOT NULL))) OR (((source_type)::text = 'project'::text) AND (project_id IS NOT NULL) AND (task_id IS NULL) AND (comment_id IS NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)) OR (((source_type)::text = ANY ((ARRAY['task'::character varying, 'task_history'::character varying])::text[])) AND (project_id IS NOT NULL) AND (task_id IS NOT NULL) AND (comment_id IS NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)) OR (((source_type)::text = 'comment'::text) AND (project_id IS NOT NULL) AND (comment_id IS NOT NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)))),
    CONSTRAINT ck_chunks_source_type CHECK (((source_type)::text = ANY ((ARRAY['document'::character varying, 'project'::character varying, 'task'::character varying, 'comment'::character varying, 'task_history'::character varying])::text[]))),
    CONSTRAINT ck_chunks_token_count CHECK ((token_count >= 0))
);



--
-- Name: document_versions; Type: TABLE; Schema: rag

CREATE TABLE rag.document_versions (
    document_version_id uuid DEFAULT uuidv7() NOT NULL,
    document_id uuid NOT NULL,
    version_number integer NOT NULL,
    storage_key character varying(1024) NOT NULL,
    original_filename character varying(255) NOT NULL,
    mime_type character varying(255) NOT NULL,
    size_bytes bigint NOT NULL,
    checksum_sha256 character(64) NOT NULL,
    status character varying(20) DEFAULT 'not_indexed'::character varying NOT NULL,
    processing_config jsonb DEFAULT '{}'::jsonb NOT NULL,
    indexed_at timestamp with time zone,
    created_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_document_versions_checksum CHECK ((checksum_sha256 ~ '^[0-9a-f]{64}$'::text)),
    CONSTRAINT ck_document_versions_number CHECK ((version_number > 0)),
    CONSTRAINT ck_document_versions_size CHECK ((size_bytes >= 0)),
    CONSTRAINT ck_document_versions_status CHECK (((status)::text = ANY ((ARRAY['not_indexed'::character varying, 'pending'::character varying, 'processing'::character varying, 'indexed'::character varying, 'failed'::character varying])::text[])))
);



--
-- Name: documents; Type: TABLE; Schema: rag

CREATE TABLE rag.documents (
    document_id uuid DEFAULT uuidv7() NOT NULL,
    scope character varying(20) NOT NULL,
    project_id uuid,
    task_id uuid,
    folder_id uuid,
    title character varying(255) NOT NULL,
    description text,
    current_version_id uuid,
    indexed_version_id uuid,
    created_by uuid,
    updated_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_documents_scope CHECK (((scope)::text = ANY ((ARRAY['organization'::character varying, 'project'::character varying, 'task'::character varying])::text[]))),
    CONSTRAINT ck_documents_scope_references CHECK (((((scope)::text = 'organization'::text) AND (project_id IS NULL) AND (task_id IS NULL)) OR (((scope)::text = 'project'::text) AND (project_id IS NOT NULL) AND (task_id IS NULL)) OR (((scope)::text = 'task'::text) AND (project_id IS NOT NULL) AND (task_id IS NOT NULL)))),
    CONSTRAINT ck_documents_task_folder CHECK ((((scope)::text <> 'task'::text) OR (folder_id IS NULL))),
    CONSTRAINT ck_documents_title CHECK (((length((title)::text) >= 1) AND (length((title)::text) <= 255)))
);



--
-- Name: folders; Type: TABLE; Schema: rag

CREATE TABLE rag.folders (
    folder_id uuid DEFAULT uuidv7() NOT NULL,
    project_id uuid,
    parent_id uuid,
    name character varying(255) NOT NULL,
    created_by uuid,
    updated_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_folders_name CHECK (((length((name)::text) >= 1) AND (length((name)::text) <= 255))),
    CONSTRAINT ck_folders_not_own_parent CHECK ((parent_id <> folder_id))
);



--
-- Name: index_exclusions; Type: TABLE; Schema: rag

CREATE TABLE rag.index_exclusions (
    exclusion_id uuid DEFAULT uuidv7() NOT NULL,
    scope character varying(20) NOT NULL,
    source_id uuid NOT NULL,
    created_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_index_exclusions_scope CHECK (((scope)::text = ANY ((ARRAY['project'::character varying, 'task'::character varying, 'comment'::character varying, 'document'::character varying])::text[])))
);



--
-- Name: ingestion_jobs; Type: TABLE; Schema: rag

CREATE TABLE rag.ingestion_jobs (
    ingestion_job_id uuid DEFAULT uuidv7() NOT NULL,
    source_type character varying(20) NOT NULL,
    kind character varying(20) NOT NULL,
    document_id uuid,
    document_version_id uuid,
    project_id uuid,
    task_id uuid,
    comment_id uuid,
    source_key uuid GENERATED ALWAYS AS (
CASE source_type
    WHEN 'document'::text THEN document_version_id
    WHEN 'project'::text THEN project_id
    WHEN 'task'::text THEN task_id
    WHEN 'task_history'::text THEN task_id
    WHEN 'comment'::text THEN comment_id
    ELSE NULL::uuid
END) STORED,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    stage character varying(20),
    attempts smallint DEFAULT 0 NOT NULL,
    max_attempts smallint DEFAULT 3 NOT NULL,
    run_after timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    locked_at timestamp with time zone,
    locked_by character varying(100),
    started_at timestamp with time zone,
    finished_at timestamp with time zone,
    last_error text,
    created_by uuid,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_ingestion_jobs_attempts CHECK (((attempts >= 0) AND (max_attempts > 0) AND (attempts <= max_attempts))),
    CONSTRAINT ck_ingestion_jobs_kind CHECK (((kind)::text = ANY ((ARRAY['ingest'::character varying, 'reembed'::character varying, 'sync'::character varying])::text[]))),
    CONSTRAINT ck_ingestion_jobs_source_references CHECK (((((source_type)::text = 'document'::text) AND (document_id IS NOT NULL) AND (document_version_id IS NOT NULL) AND (comment_id IS NULL) AND ((task_id IS NULL) OR (project_id IS NOT NULL))) OR (((source_type)::text = 'project'::text) AND (project_id IS NOT NULL) AND (task_id IS NULL) AND (comment_id IS NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)) OR (((source_type)::text = ANY ((ARRAY['task'::character varying, 'task_history'::character varying])::text[])) AND (project_id IS NOT NULL) AND (task_id IS NOT NULL) AND (comment_id IS NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)) OR (((source_type)::text = 'comment'::text) AND (project_id IS NOT NULL) AND (comment_id IS NOT NULL) AND (document_id IS NULL) AND (document_version_id IS NULL)))),
    CONSTRAINT ck_ingestion_jobs_source_type CHECK (((source_type)::text = ANY ((ARRAY['document'::character varying, 'project'::character varying, 'task'::character varying, 'comment'::character varying, 'task_history'::character varying])::text[]))),
    CONSTRAINT ck_ingestion_jobs_stage CHECK (((stage)::text = ANY ((ARRAY['extracting'::character varying, 'chunking'::character varying, 'embedding'::character varying])::text[]))),
    CONSTRAINT ck_ingestion_jobs_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'processing'::character varying, 'succeeded'::character varying, 'failed'::character varying, 'cancelled'::character varying])::text[])))
);



--
-- Name: project_plan_drafts; Type: TABLE; Schema: rag

CREATE TABLE rag.project_plan_drafts (
    project_plan_draft_id uuid DEFAULT uuidv7() NOT NULL,
    requested_by uuid NOT NULL,
    project_key character varying(10) NOT NULL,
    project_name character varying(100) NOT NULL,
    description text NOT NULL,
    allowed_project_ids uuid[] NOT NULL,
    status character varying(20) DEFAULT 'pending'::character varying NOT NULL,
    stage character varying(20),
    "references" jsonb DEFAULT '[]'::jsonb NOT NULL,
    proposal jsonb,
    applied_plan jsonb,
    project_id uuid,
    llm_model character varying(100),
    embedding_model character varying(100),
    prompt_version character varying(20),
    input_tokens integer,
    output_tokens integer,
    attempts smallint DEFAULT 0 NOT NULL,
    max_attempts smallint DEFAULT 3 NOT NULL,
    run_after timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    locked_at timestamp with time zone,
    locked_by character varying(100),
    started_at timestamp with time zone,
    finished_at timestamp with time zone,
    last_error text,
    created_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    organization_id uuid NOT NULL,
    CONSTRAINT ck_project_plan_drafts_applied CHECK ((((status)::text <> 'applied'::text) OR (applied_plan IS NOT NULL))),
    CONSTRAINT ck_project_plan_drafts_attempts CHECK (((attempts >= 0) AND (max_attempts > 0) AND (attempts <= max_attempts))),
    CONSTRAINT ck_project_plan_drafts_description CHECK (((length(description) >= 1) AND (length(description) <= 2000))),
    CONSTRAINT ck_project_plan_drafts_stage CHECK (((stage)::text = ANY ((ARRAY['searching'::character varying, 'reading'::character varying, 'planning'::character varying, 'estimating'::character varying])::text[]))),
    CONSTRAINT ck_project_plan_drafts_status CHECK (((status)::text = ANY ((ARRAY['pending'::character varying, 'generating'::character varying, 'ready'::character varying, 'failed'::character varying, 'applied'::character varying, 'discarded'::character varying])::text[])))
);



--
-- Name: sync_cursors; Type: TABLE; Schema: rag

CREATE TABLE rag.sync_cursors (
    source_type character varying(20) NOT NULL,
    last_seen_at timestamp with time zone,
    last_seen_id uuid,
    updated_at timestamp with time zone DEFAULT CURRENT_TIMESTAMP NOT NULL,
    CONSTRAINT ck_sync_cursors_source_type CHECK (((source_type)::text = ANY ((ARRAY['project'::character varying, 'task'::character varying, 'comment'::character varying, 'task_history'::character varying])::text[])))
);



--



--
-- Name: app_settings app_settings_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.app_settings
    ADD CONSTRAINT app_settings_pkey PRIMARY KEY (singleton);


--
-- Name: bug_resolution_feedback bug_resolution_feedback_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_feedback
    ADD CONSTRAINT bug_resolution_feedback_pkey PRIMARY KEY (bug_resolution_feedback_id);


--
-- Name: bug_resolution_suggestions bug_resolution_suggestions_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_suggestions
    ADD CONSTRAINT bug_resolution_suggestions_pkey PRIMARY KEY (bug_resolution_suggestion_id);


--
-- Name: chunk_embeddings chunk_embeddings_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT chunk_embeddings_pkey PRIMARY KEY (embedding_id);


--
-- Name: chunks chunks_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT chunks_pkey PRIMARY KEY (chunk_id);


--
-- Name: document_versions document_versions_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT document_versions_pkey PRIMARY KEY (document_version_id);


--
-- Name: documents documents_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT documents_pkey PRIMARY KEY (document_id);


--
-- Name: folders folders_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT folders_pkey PRIMARY KEY (folder_id);


--
-- Name: index_exclusions index_exclusions_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.index_exclusions
    ADD CONSTRAINT index_exclusions_pkey PRIMARY KEY (exclusion_id);


--
-- Name: ingestion_jobs ingestion_jobs_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_pkey PRIMARY KEY (ingestion_job_id);


--
-- Name: project_plan_drafts project_plan_drafts_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.project_plan_drafts
    ADD CONSTRAINT project_plan_drafts_pkey PRIMARY KEY (project_plan_draft_id);


--
-- Name: sync_cursors sync_cursors_pkey; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.sync_cursors
    ADD CONSTRAINT sync_cursors_pkey PRIMARY KEY (source_type);


--
-- Name: bug_resolution_feedback uq_bug_resolution_feedback_suggestion_user; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_feedback
    ADD CONSTRAINT uq_bug_resolution_feedback_suggestion_user UNIQUE (bug_resolution_suggestion_id, user_id);


--
-- Name: bug_resolution_suggestions uq_bug_resolution_suggestions_suggestion_organization; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_suggestions
    ADD CONSTRAINT uq_bug_resolution_suggestions_suggestion_organization UNIQUE (bug_resolution_suggestion_id, organization_id);


--
-- Name: chunk_embeddings uq_chunk_embeddings_chunk_model; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT uq_chunk_embeddings_chunk_model UNIQUE (chunk_id, embedding_model);


--
-- Name: chunks uq_chunks_chunk_organization; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT uq_chunks_chunk_organization UNIQUE (chunk_id, organization_id);


--
-- Name: chunks uq_chunks_source_index; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT uq_chunks_source_index UNIQUE (source_type, source_key, chunk_index);


--
-- Name: document_versions uq_document_versions_document_number; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT uq_document_versions_document_number UNIQUE (document_id, version_number);


--
-- Name: document_versions uq_document_versions_storage_key; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT uq_document_versions_storage_key UNIQUE (storage_key);


--
-- Name: document_versions uq_document_versions_version_document; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT uq_document_versions_version_document UNIQUE (document_version_id, document_id);


--
-- Name: document_versions uq_document_versions_version_organization; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT uq_document_versions_version_organization UNIQUE (document_version_id, organization_id);


--
-- Name: documents uq_documents_document_organization; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT uq_documents_document_organization UNIQUE (document_id, organization_id);


--
-- Name: folders uq_folders_folder_organization; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT uq_folders_folder_organization UNIQUE (folder_id, organization_id);


--
-- Name: index_exclusions uq_index_exclusions_scope_source; Type: CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.index_exclusions
    ADD CONSTRAINT uq_index_exclusions_scope_source UNIQUE (scope, source_id);


--
-- Name: ix_rag_app_settings_updated_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_app_settings_updated_by ON rag.app_settings USING btree (updated_by);


--
-- Name: ix_rag_bug_resolution_feedback_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_feedback_organization_id ON rag.bug_resolution_feedback USING btree (organization_id);


--
-- Name: ix_rag_bug_resolution_feedback_user_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_feedback_user_id ON rag.bug_resolution_feedback USING btree (user_id);


--
-- Name: ix_rag_bug_resolution_suggestions_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_suggestions_organization_id ON rag.bug_resolution_suggestions USING btree (organization_id);


--
-- Name: ix_rag_bug_resolution_suggestions_pending_run_after; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_suggestions_pending_run_after ON rag.bug_resolution_suggestions USING btree (run_after) WHERE ((status)::text = 'pending'::text);


--
-- Name: ix_rag_bug_resolution_suggestions_requester_created; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_suggestions_requester_created ON rag.bug_resolution_suggestions USING btree (organization_id, requested_by, created_at);


--
-- Name: ix_rag_bug_resolution_suggestions_task_created; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_suggestions_task_created ON rag.bug_resolution_suggestions USING btree (task_id, created_at);


--
-- Name: ix_rag_bug_resolution_suggestions_task_input; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_bug_resolution_suggestions_task_input ON rag.bug_resolution_suggestions USING btree (task_id, input_hash);


--
-- Name: ix_rag_chunk_embeddings_embedding_hnsw; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunk_embeddings_embedding_hnsw ON rag.chunk_embeddings USING hnsw (embedding public.vector_cosine_ops);


--
-- Name: ix_rag_chunk_embeddings_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunk_embeddings_organization_id ON rag.chunk_embeddings USING btree (organization_id);


--
-- Name: ix_rag_chunk_embeddings_organization_project; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunk_embeddings_organization_project ON rag.chunk_embeddings USING btree (organization_id, project_id);


--
-- Name: ix_rag_chunk_embeddings_organization_source; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunk_embeddings_organization_source ON rag.chunk_embeddings USING btree (organization_id, source_type);


--
-- Name: ix_rag_chunks_comment_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_comment_id ON rag.chunks USING btree (comment_id);


--
-- Name: ix_rag_chunks_content_tsv; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_content_tsv ON rag.chunks USING gin (content_tsv);


--
-- Name: ix_rag_chunks_document_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_document_id ON rag.chunks USING btree (document_id);


--
-- Name: ix_rag_chunks_document_version_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_document_version_id ON rag.chunks USING btree (document_version_id);


--
-- Name: ix_rag_chunks_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_organization_id ON rag.chunks USING btree (organization_id);


--
-- Name: ix_rag_chunks_organization_project; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_organization_project ON rag.chunks USING btree (organization_id, project_id);


--
-- Name: ix_rag_chunks_project_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_project_id ON rag.chunks USING btree (project_id);


--
-- Name: ix_rag_chunks_task_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_chunks_task_id ON rag.chunks USING btree (task_id);


--
-- Name: ix_rag_document_versions_created_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_document_versions_created_by ON rag.document_versions USING btree (created_by);


--
-- Name: ix_rag_document_versions_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_document_versions_organization_id ON rag.document_versions USING btree (organization_id);


--
-- Name: ix_rag_documents_created_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_created_by ON rag.documents USING btree (created_by);


--
-- Name: ix_rag_documents_folder_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_folder_id ON rag.documents USING btree (folder_id);


--
-- Name: ix_rag_documents_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_organization_id ON rag.documents USING btree (organization_id);


--
-- Name: ix_rag_documents_organization_scope; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_organization_scope ON rag.documents USING btree (organization_id, scope);


--
-- Name: ix_rag_documents_project_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_project_id ON rag.documents USING btree (project_id);


--
-- Name: ix_rag_documents_task_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_task_id ON rag.documents USING btree (task_id);


--
-- Name: ix_rag_documents_updated_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_documents_updated_by ON rag.documents USING btree (updated_by);


--
-- Name: ix_rag_folders_created_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_folders_created_by ON rag.folders USING btree (created_by);


--
-- Name: ix_rag_folders_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_folders_organization_id ON rag.folders USING btree (organization_id);


--
-- Name: ix_rag_folders_parent_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_folders_parent_id ON rag.folders USING btree (parent_id);


--
-- Name: ix_rag_folders_project_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_folders_project_id ON rag.folders USING btree (project_id);


--
-- Name: ix_rag_folders_updated_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_folders_updated_by ON rag.folders USING btree (updated_by);


--
-- Name: ix_rag_index_exclusions_created_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_index_exclusions_created_by ON rag.index_exclusions USING btree (created_by);


--
-- Name: ix_rag_index_exclusions_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_index_exclusions_organization_id ON rag.index_exclusions USING btree (organization_id);


--
-- Name: ix_rag_ingestion_jobs_comment_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_comment_id ON rag.ingestion_jobs USING btree (comment_id);


--
-- Name: ix_rag_ingestion_jobs_created_by; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_created_by ON rag.ingestion_jobs USING btree (created_by);


--
-- Name: ix_rag_ingestion_jobs_document_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_document_id ON rag.ingestion_jobs USING btree (document_id);


--
-- Name: ix_rag_ingestion_jobs_document_version_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_document_version_id ON rag.ingestion_jobs USING btree (document_version_id);


--
-- Name: ix_rag_ingestion_jobs_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_organization_id ON rag.ingestion_jobs USING btree (organization_id);


--
-- Name: ix_rag_ingestion_jobs_pending_run_after; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_pending_run_after ON rag.ingestion_jobs USING btree (run_after) WHERE ((status)::text = 'pending'::text);


--
-- Name: ix_rag_ingestion_jobs_project_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_project_id ON rag.ingestion_jobs USING btree (project_id);


--
-- Name: ix_rag_ingestion_jobs_task_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_ingestion_jobs_task_id ON rag.ingestion_jobs USING btree (task_id);


--
-- Name: ix_rag_project_plan_drafts_organization_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_project_plan_drafts_organization_id ON rag.project_plan_drafts USING btree (organization_id);


--
-- Name: ix_rag_project_plan_drafts_pending_run_after; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_project_plan_drafts_pending_run_after ON rag.project_plan_drafts USING btree (run_after) WHERE ((status)::text = 'pending'::text);


--
-- Name: ix_rag_project_plan_drafts_project_id; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_project_plan_drafts_project_id ON rag.project_plan_drafts USING btree (project_id);


--
-- Name: ix_rag_project_plan_drafts_requester_created; Type: INDEX; Schema: rag

CREATE INDEX ix_rag_project_plan_drafts_requester_created ON rag.project_plan_drafts USING btree (organization_id, requested_by, created_at);


--
-- Name: uq_folders_parent_name; Type: INDEX; Schema: rag

CREATE UNIQUE INDEX uq_folders_parent_name ON rag.folders USING btree (organization_id, project_id, parent_id, lower((name)::text)) NULLS NOT DISTINCT;


--
-- Name: uq_ingestion_jobs_active_source; Type: INDEX; Schema: rag

CREATE UNIQUE INDEX uq_ingestion_jobs_active_source ON rag.ingestion_jobs USING btree (source_type, source_key, kind) WHERE ((status)::text = ANY ((ARRAY['pending'::character varying, 'processing'::character varying])::text[]));


--



-- Tablas de versiones de Alembic (una por schema): el script las crea vacias y
-- anota los heads al final para sincronizar el historial de migraciones.
CREATE TABLE core.alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

CREATE TABLE rag.alembic_version (
    version_num VARCHAR(32) NOT NULL,
    CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num)
);

------------------------------------------------------------
-- 3. FKs de core
------------------------------------------------------------

-- Name: bug_details bug_details_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.bug_details
    ADD CONSTRAINT bug_details_pkey PRIMARY KEY (task_id);


--
-- Name: comments comments_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT comments_pkey PRIMARY KEY (comment_id);


--
-- Name: memberships memberships_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.memberships
    ADD CONSTRAINT memberships_pkey PRIMARY KEY (membership_id);


--
-- Name: organizations organizations_domain_key; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.organizations
    ADD CONSTRAINT organizations_domain_key UNIQUE (domain);


--
-- Name: organizations organizations_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (organization_id);


--
-- Name: project_members project_members_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT project_members_pkey PRIMARY KEY (project_member_id);


--
-- Name: projects projects_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT projects_pkey PRIMARY KEY (project_id);


--
-- Name: task_events task_events_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.task_events
    ADD CONSTRAINT task_events_pkey PRIMARY KEY (event_id);


--
-- Name: tasks tasks_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT tasks_pkey PRIMARY KEY (task_id);


--
-- Name: team_members team_members_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT team_members_pkey PRIMARY KEY (team_member_id);


--
-- Name: teams teams_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.teams
    ADD CONSTRAINT teams_pkey PRIMARY KEY (team_id);


--
-- Name: time_entries time_entries_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT time_entries_pkey PRIMARY KEY (time_entry_id);


--
-- Name: comments uq_comments_comment_organization; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT uq_comments_comment_organization UNIQUE (comment_id, organization_id);


--
-- Name: memberships uq_memberships_user_organization; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.memberships
    ADD CONSTRAINT uq_memberships_user_organization UNIQUE (user_id, organization_id);


--
-- Name: project_members uq_project_members_project_user; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT uq_project_members_project_user UNIQUE (project_id, user_id);


--
-- Name: projects uq_projects_organization_key; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT uq_projects_organization_key UNIQUE (organization_id, key);


--
-- Name: projects uq_projects_project_organization; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT uq_projects_project_organization UNIQUE (project_id, organization_id);


--
-- Name: tasks uq_tasks_project_number; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT uq_tasks_project_number UNIQUE (project_id, number);


--
-- Name: tasks uq_tasks_task_project; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT uq_tasks_task_project UNIQUE (task_id, project_id);


--
-- Name: tasks uq_tasks_task_type_organization; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT uq_tasks_task_type_organization UNIQUE (task_id, type, organization_id);


--
-- Name: team_members uq_team_members_team_user; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT uq_team_members_team_user UNIQUE (team_id, user_id);


--
-- Name: teams uq_teams_team_organization; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.teams
    ADD CONSTRAINT uq_teams_team_organization UNIQUE (team_id, organization_id);


--
-- Name: workflow_statuses uq_workflow_statuses_status_project; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_statuses
    ADD CONSTRAINT uq_workflow_statuses_status_project UNIQUE (status_id, project_id);


--
-- Name: workflow_transitions uq_workflow_transitions_from_to; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT uq_workflow_transitions_from_to UNIQUE (from_status_id, to_status_id);


--
-- Name: users users_email_key; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.users
    ADD CONSTRAINT users_email_key UNIQUE (email);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (user_id);


--
-- Name: workflow_statuses workflow_statuses_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_statuses
    ADD CONSTRAINT workflow_statuses_pkey PRIMARY KEY (status_id);


--
-- Name: workflow_transitions workflow_transitions_pkey; Type: CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT workflow_transitions_pkey PRIMARY KEY (transition_id);


--

------------------------------------------------------------
-- 4. FKs de rag (nota: las FKs de rag a core llevan ON DELETE igual
-- que en las migraciones, ver docs/rag/entities-plan.md)
------------------------------------------------------------



------------------------------------------------------------
-- 5. Indices, triggers y vistas de core
------------------------------------------------------------

-- Name: ix_core_bug_details_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_bug_details_organization_id ON core.bug_details USING btree (organization_id);


--
-- Name: ix_core_comments_author_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_comments_author_id ON core.comments USING btree (author_id);


--
-- Name: ix_core_comments_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_comments_organization_id ON core.comments USING btree (organization_id);


--
-- Name: ix_core_comments_project_created; Type: INDEX; Schema: core

CREATE INDEX ix_core_comments_project_created ON core.comments USING btree (project_id, created_at);


--
-- Name: ix_core_comments_task_created; Type: INDEX; Schema: core

CREATE INDEX ix_core_comments_task_created ON core.comments USING btree (task_id, created_at);


--
-- Name: ix_core_memberships_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_memberships_organization_id ON core.memberships USING btree (organization_id);


--
-- Name: ix_core_project_members_added_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_project_members_added_by ON core.project_members USING btree (added_by);


--
-- Name: ix_core_project_members_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_project_members_organization_id ON core.project_members USING btree (organization_id);


--
-- Name: ix_core_project_members_user_organization; Type: INDEX; Schema: core

CREATE INDEX ix_core_project_members_user_organization ON core.project_members USING btree (user_id, organization_id);


--
-- Name: ix_core_projects_created_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_projects_created_by ON core.projects USING btree (created_by);


--
-- Name: ix_core_projects_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_projects_organization_id ON core.projects USING btree (organization_id);


--
-- Name: ix_core_projects_updated_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_projects_updated_by ON core.projects USING btree (updated_by);


--
-- Name: ix_core_task_events_actor_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_task_events_actor_id ON core.task_events USING btree (actor_id);


--
-- Name: ix_core_task_events_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_task_events_organization_id ON core.task_events USING btree (organization_id);


--
-- Name: ix_core_task_events_project_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_task_events_project_id ON core.task_events USING btree (project_id);


--
-- Name: ix_core_task_events_task_created; Type: INDEX; Schema: core

CREATE INDEX ix_core_task_events_task_created ON core.task_events USING btree (task_id, created_at);


--
-- Name: ix_core_tasks_created_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_created_by ON core.tasks USING btree (created_by);


--
-- Name: ix_core_tasks_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_organization_id ON core.tasks USING btree (organization_id);


--
-- Name: ix_core_tasks_parent_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_parent_id ON core.tasks USING btree (parent_id);


--
-- Name: ix_core_tasks_project_assignee; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_project_assignee ON core.tasks USING btree (project_id, assignee_id);


--
-- Name: ix_core_tasks_status_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_status_id ON core.tasks USING btree (status_id);


--
-- Name: ix_core_tasks_updated_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_tasks_updated_by ON core.tasks USING btree (updated_by);


--
-- Name: ix_core_team_members_added_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_team_members_added_by ON core.team_members USING btree (added_by);


--
-- Name: ix_core_team_members_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_team_members_organization_id ON core.team_members USING btree (organization_id);


--
-- Name: ix_core_team_members_user_organization; Type: INDEX; Schema: core

CREATE INDEX ix_core_team_members_user_organization ON core.team_members USING btree (user_id, organization_id);


--
-- Name: ix_core_teams_created_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_teams_created_by ON core.teams USING btree (created_by);


--
-- Name: ix_core_teams_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_teams_organization_id ON core.teams USING btree (organization_id);


--
-- Name: ix_core_teams_updated_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_teams_updated_by ON core.teams USING btree (updated_by);


--
-- Name: ix_core_time_entries_created_by; Type: INDEX; Schema: core

CREATE INDEX ix_core_time_entries_created_by ON core.time_entries USING btree (created_by);


--
-- Name: ix_core_time_entries_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_time_entries_organization_id ON core.time_entries USING btree (organization_id);


--
-- Name: ix_core_time_entries_project_date; Type: INDEX; Schema: core

CREATE INDEX ix_core_time_entries_project_date ON core.time_entries USING btree (project_id, work_date);


--
-- Name: ix_core_time_entries_task_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_time_entries_task_id ON core.time_entries USING btree (task_id);


--
-- Name: ix_core_time_entries_user_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_time_entries_user_id ON core.time_entries USING btree (user_id);


--
-- Name: ix_core_workflow_statuses_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_workflow_statuses_organization_id ON core.workflow_statuses USING btree (organization_id);


--
-- Name: ix_core_workflow_statuses_project_position; Type: INDEX; Schema: core

CREATE INDEX ix_core_workflow_statuses_project_position ON core.workflow_statuses USING btree (project_id, "position");


--
-- Name: ix_core_workflow_transitions_organization_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_workflow_transitions_organization_id ON core.workflow_transitions USING btree (organization_id);


--
-- Name: ix_core_workflow_transitions_project_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_workflow_transitions_project_id ON core.workflow_transitions USING btree (project_id);


--
-- Name: ix_core_workflow_transitions_to_status_id; Type: INDEX; Schema: core

CREATE INDEX ix_core_workflow_transitions_to_status_id ON core.workflow_transitions USING btree (to_status_id);


--
-- Name: uq_projects_organization_name; Type: INDEX; Schema: core

CREATE UNIQUE INDEX uq_projects_organization_name ON core.projects USING btree (organization_id, lower((name)::text));


--
-- Name: uq_teams_organization_name; Type: INDEX; Schema: core

CREATE UNIQUE INDEX uq_teams_organization_name ON core.teams USING btree (organization_id, lower((name)::text));


--
-- Name: uq_workflow_statuses_project_initial; Type: INDEX; Schema: core

CREATE UNIQUE INDEX uq_workflow_statuses_project_initial ON core.workflow_statuses USING btree (project_id) WHERE is_initial;


--
-- Name: uq_workflow_statuses_project_name; Type: INDEX; Schema: core

CREATE UNIQUE INDEX uq_workflow_statuses_project_name ON core.workflow_statuses USING btree (project_id, lower((name)::text));


--
-- Name: bug_details bug_details_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.bug_details
    ADD CONSTRAINT bug_details_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: comments comments_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT comments_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: bug_details fk_bug_details_task; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.bug_details
    ADD CONSTRAINT fk_bug_details_task FOREIGN KEY (task_id, task_type, organization_id) REFERENCES core.tasks(task_id, type, organization_id) ON DELETE CASCADE;


--
-- Name: comments fk_comments_author; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT fk_comments_author FOREIGN KEY (author_id) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: comments fk_comments_project_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT fk_comments_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: comments fk_comments_task_project; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.comments
    ADD CONSTRAINT fk_comments_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: project_members fk_project_members_added_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT fk_project_members_added_by FOREIGN KEY (added_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: project_members fk_project_members_membership; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT fk_project_members_membership FOREIGN KEY (user_id, organization_id) REFERENCES core.memberships(user_id, organization_id) ON DELETE CASCADE;


--
-- Name: project_members fk_project_members_project_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT fk_project_members_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: projects fk_projects_created_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT fk_projects_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: projects fk_projects_updated_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT fk_projects_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: task_events fk_task_events_actor; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.task_events
    ADD CONSTRAINT fk_task_events_actor FOREIGN KEY (actor_id) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: task_events fk_task_events_task_project; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.task_events
    ADD CONSTRAINT fk_task_events_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: tasks fk_tasks_assignee_project_member; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_assignee_project_member FOREIGN KEY (project_id, assignee_id) REFERENCES core.project_members(project_id, user_id) ON DELETE SET NULL (assignee_id);


--
-- Name: tasks fk_tasks_created_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: tasks fk_tasks_parent_project; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_parent_project FOREIGN KEY (parent_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: tasks fk_tasks_project_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: tasks fk_tasks_status_project; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_status_project FOREIGN KEY (status_id, project_id) REFERENCES core.workflow_statuses(status_id, project_id);


--
-- Name: tasks fk_tasks_updated_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT fk_tasks_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: team_members fk_team_members_added_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT fk_team_members_added_by FOREIGN KEY (added_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: team_members fk_team_members_membership; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT fk_team_members_membership FOREIGN KEY (user_id, organization_id) REFERENCES core.memberships(user_id, organization_id) ON DELETE CASCADE;


--
-- Name: team_members fk_team_members_team_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT fk_team_members_team_organization FOREIGN KEY (team_id, organization_id) REFERENCES core.teams(team_id, organization_id) ON DELETE CASCADE;


--
-- Name: teams fk_teams_created_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.teams
    ADD CONSTRAINT fk_teams_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: teams fk_teams_updated_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.teams
    ADD CONSTRAINT fk_teams_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: time_entries fk_time_entries_created_by; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT fk_time_entries_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: time_entries fk_time_entries_task_project; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT fk_time_entries_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: time_entries fk_time_entries_task_type; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT fk_time_entries_task_type FOREIGN KEY (task_id, task_type, organization_id) REFERENCES core.tasks(task_id, type, organization_id) ON DELETE CASCADE;


--
-- Name: time_entries fk_time_entries_user; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT fk_time_entries_user FOREIGN KEY (user_id) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: workflow_statuses fk_workflow_statuses_project_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_statuses
    ADD CONSTRAINT fk_workflow_statuses_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: workflow_transitions fk_workflow_transitions_from_status; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT fk_workflow_transitions_from_status FOREIGN KEY (from_status_id, project_id) REFERENCES core.workflow_statuses(status_id, project_id) ON DELETE CASCADE;


--
-- Name: workflow_transitions fk_workflow_transitions_project_organization; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT fk_workflow_transitions_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: workflow_transitions fk_workflow_transitions_to_status; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT fk_workflow_transitions_to_status FOREIGN KEY (to_status_id, project_id) REFERENCES core.workflow_statuses(status_id, project_id) ON DELETE CASCADE;


--
-- Name: memberships memberships_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.memberships
    ADD CONSTRAINT memberships_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: memberships memberships_user_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.memberships
    ADD CONSTRAINT memberships_user_id_fkey FOREIGN KEY (user_id) REFERENCES core.users(user_id) ON DELETE CASCADE;


--
-- Name: project_members project_members_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.project_members
    ADD CONSTRAINT project_members_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: projects projects_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.projects
    ADD CONSTRAINT projects_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: task_events task_events_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.task_events
    ADD CONSTRAINT task_events_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: tasks tasks_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.tasks
    ADD CONSTRAINT tasks_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: team_members team_members_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.team_members
    ADD CONSTRAINT team_members_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: teams teams_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.teams
    ADD CONSTRAINT teams_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: time_entries time_entries_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.time_entries
    ADD CONSTRAINT time_entries_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: workflow_statuses workflow_statuses_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_statuses
    ADD CONSTRAINT workflow_statuses_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: workflow_transitions workflow_transitions_organization_id_fkey; Type: FK CONSTRAINT; Schema: core

ALTER TABLE ONLY core.workflow_transitions
    ADD CONSTRAINT workflow_transitions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

------------------------------------------------------------
-- 6. Indices, triggers y vistas de rag
------------------------------------------------------------

-- Name: ix_rag_app_settings_updated_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_feedback_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_feedback_user_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_suggestions_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_suggestions_pending_run_after; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_suggestions_requester_created; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_suggestions_task_created; Type: INDEX; Schema: rag



--
-- Name: ix_rag_bug_resolution_suggestions_task_input; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunk_embeddings_embedding_hnsw; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunk_embeddings_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunk_embeddings_organization_project; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunk_embeddings_organization_source; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_comment_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_content_tsv; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_document_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_document_version_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_organization_project; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_project_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_chunks_task_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_document_versions_created_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_document_versions_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_created_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_folder_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_organization_scope; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_project_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_task_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_documents_updated_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_folders_created_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_folders_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_folders_parent_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_folders_project_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_folders_updated_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_index_exclusions_created_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_index_exclusions_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_comment_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_created_by; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_document_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_document_version_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_pending_run_after; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_project_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_ingestion_jobs_task_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_project_plan_drafts_organization_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_project_plan_drafts_pending_run_after; Type: INDEX; Schema: rag



--
-- Name: ix_rag_project_plan_drafts_project_id; Type: INDEX; Schema: rag



--
-- Name: ix_rag_project_plan_drafts_requester_created; Type: INDEX; Schema: rag



--
-- Name: uq_folders_parent_name; Type: INDEX; Schema: rag



--
-- Name: uq_ingestion_jobs_active_source; Type: INDEX; Schema: rag



--
-- Name: bug_resolution_feedback bug_resolution_feedback_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_feedback
    ADD CONSTRAINT bug_resolution_feedback_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: bug_resolution_suggestions bug_resolution_suggestions_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_suggestions
    ADD CONSTRAINT bug_resolution_suggestions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: chunk_embeddings chunk_embeddings_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT chunk_embeddings_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: chunks chunks_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT chunks_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: document_versions document_versions_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT document_versions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: documents documents_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT documents_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: app_settings fk_app_settings_updated_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.app_settings
    ADD CONSTRAINT fk_app_settings_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: bug_resolution_feedback fk_bug_resolution_feedback_suggestion_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_feedback
    ADD CONSTRAINT fk_bug_resolution_feedback_suggestion_organization FOREIGN KEY (bug_resolution_suggestion_id, organization_id) REFERENCES rag.bug_resolution_suggestions(bug_resolution_suggestion_id, organization_id) ON DELETE CASCADE;


--
-- Name: bug_resolution_feedback fk_bug_resolution_feedback_user; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_feedback
    ADD CONSTRAINT fk_bug_resolution_feedback_user FOREIGN KEY (user_id) REFERENCES core.users(user_id) ON DELETE CASCADE;


--
-- Name: bug_resolution_suggestions fk_bug_resolution_suggestions_requested_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_suggestions
    ADD CONSTRAINT fk_bug_resolution_suggestions_requested_by FOREIGN KEY (requested_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: bug_resolution_suggestions fk_bug_resolution_suggestions_task_project; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.bug_resolution_suggestions
    ADD CONSTRAINT fk_bug_resolution_suggestions_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: chunk_embeddings fk_chunk_embeddings_chunk_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunk_embeddings
    ADD CONSTRAINT fk_chunk_embeddings_chunk_organization FOREIGN KEY (chunk_id, organization_id) REFERENCES rag.chunks(chunk_id, organization_id) ON DELETE CASCADE;


--
-- Name: chunks fk_chunks_comment_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_comment_organization FOREIGN KEY (comment_id, organization_id) REFERENCES core.comments(comment_id, organization_id) ON DELETE CASCADE;


--
-- Name: chunks fk_chunks_document_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_document_organization FOREIGN KEY (document_id, organization_id) REFERENCES rag.documents(document_id, organization_id) ON DELETE CASCADE;


--
-- Name: chunks fk_chunks_document_version; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_document_version FOREIGN KEY (document_version_id, document_id) REFERENCES rag.document_versions(document_version_id, document_id) ON DELETE CASCADE;


--
-- Name: chunks fk_chunks_project_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: chunks fk_chunks_task_project; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.chunks
    ADD CONSTRAINT fk_chunks_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: document_versions fk_document_versions_created_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT fk_document_versions_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: document_versions fk_document_versions_document_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.document_versions
    ADD CONSTRAINT fk_document_versions_document_organization FOREIGN KEY (document_id, organization_id) REFERENCES rag.documents(document_id, organization_id) ON DELETE CASCADE;


--
-- Name: documents fk_documents_created_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: documents fk_documents_current_version; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_current_version FOREIGN KEY (current_version_id, document_id) REFERENCES rag.document_versions(document_version_id, document_id) ON DELETE SET NULL (current_version_id);


--
-- Name: documents fk_documents_folder_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_folder_organization FOREIGN KEY (folder_id, organization_id) REFERENCES rag.folders(folder_id, organization_id);


--
-- Name: documents fk_documents_indexed_version; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_indexed_version FOREIGN KEY (indexed_version_id, document_id) REFERENCES rag.document_versions(document_version_id, document_id) ON DELETE SET NULL (indexed_version_id);


--
-- Name: documents fk_documents_project_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: documents fk_documents_task_project; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: documents fk_documents_updated_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.documents
    ADD CONSTRAINT fk_documents_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: folders fk_folders_created_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT fk_folders_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: folders fk_folders_parent_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT fk_folders_parent_organization FOREIGN KEY (parent_id, organization_id) REFERENCES rag.folders(folder_id, organization_id);


--
-- Name: folders fk_folders_project_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT fk_folders_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: folders fk_folders_updated_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT fk_folders_updated_by FOREIGN KEY (updated_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: index_exclusions fk_index_exclusions_created_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.index_exclusions
    ADD CONSTRAINT fk_index_exclusions_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: ingestion_jobs fk_ingestion_jobs_comment_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_comment_organization FOREIGN KEY (comment_id, organization_id) REFERENCES core.comments(comment_id, organization_id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs fk_ingestion_jobs_created_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_created_by FOREIGN KEY (created_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: ingestion_jobs fk_ingestion_jobs_document_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_document_organization FOREIGN KEY (document_id, organization_id) REFERENCES rag.documents(document_id, organization_id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs fk_ingestion_jobs_document_version; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_document_version FOREIGN KEY (document_version_id, document_id) REFERENCES rag.document_versions(document_version_id, document_id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs fk_ingestion_jobs_project_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE CASCADE;


--
-- Name: ingestion_jobs fk_ingestion_jobs_task_project; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT fk_ingestion_jobs_task_project FOREIGN KEY (task_id, project_id) REFERENCES core.tasks(task_id, project_id) ON DELETE CASCADE;


--
-- Name: project_plan_drafts fk_project_plan_drafts_project_organization; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.project_plan_drafts
    ADD CONSTRAINT fk_project_plan_drafts_project_organization FOREIGN KEY (project_id, organization_id) REFERENCES core.projects(project_id, organization_id) ON DELETE SET NULL (project_id);


--
-- Name: project_plan_drafts fk_project_plan_drafts_requested_by; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.project_plan_drafts
    ADD CONSTRAINT fk_project_plan_drafts_requested_by FOREIGN KEY (requested_by) REFERENCES core.users(user_id) ON DELETE RESTRICT;


--
-- Name: folders folders_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.folders
    ADD CONSTRAINT folders_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: index_exclusions index_exclusions_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.index_exclusions
    ADD CONSTRAINT index_exclusions_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: ingestion_jobs ingestion_jobs_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.ingestion_jobs
    ADD CONSTRAINT ingestion_jobs_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- Name: project_plan_drafts project_plan_drafts_organization_id_fkey; Type: FK CONSTRAINT; Schema: rag

ALTER TABLE ONLY rag.project_plan_drafts
    ADD CONSTRAINT project_plan_drafts_organization_id_fkey FOREIGN KEY (organization_id) REFERENCES core.organizations(organization_id) ON DELETE RESTRICT;


--
-- PostgreSQL database dump complete
--

-- ============================================================
-- METADATOS DE MIGRACIONES: la base creada por este script
-- equivale a los heads de Alembic. Se anotan para que las
-- herramientas de migracion no intenten volver a aplicarlas.
-- ============================================================
INSERT INTO core.alembic_version (version_num) VALUES ('c1a9b7e2d4f6');
INSERT INTO rag.alembic_version (version_num) VALUES ('e4b8c2f1a7d3');

-- ============================================================
-- FIN del script de creacion desde cero
-- ============================================================
