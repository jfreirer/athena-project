"""Carga los documentos de demo en Garage y en rag.documents sin pasar por la API.

Los documentos de cada organización (infra/deploy/database/<organización>/) se registran con
alcance de organización; los de cada proyecto (carpeta <clave>/) con alcance de proyecto.
Se suben al bucket de Garage con la misma clave que usaría rag-api y se crea su registro
en la base de datos. No se indexan: quedan con estado not_indexed.

Requisitos: el Compose de infra/docker levantado (PostgreSQL y Garage), y 01_schema.sql y
02_sample_data.sql aplicados. La carga se niega si ya hay documentos en rag.

Uso (desde la raíz del repositorio):
    uv run --project apps/backend/rag-api python infra/docker/seed_documents.py
"""

import hashlib
import subprocess
import sys
import uuid
from pathlib import Path

import boto3
from botocore.config import Config
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "infra" / "deploy" / "database"

CONTAINER = "docker-athena-postgres-1"
DATABASE = "athenadb"
PSQL_USER = "athenauser"

S3_ENDPOINT = "http://localhost:3900"
S3_REGION = "garage"
S3_BUCKET = "athena-documents"
S3_ACCESS_KEY = "GK0d3f6c1a9b2e4f8a7c5d0e1f2a3b4c5d"
S3_SECRET_KEY = "9f1c2b7e4a6d8f0e3b5c7a9d1e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f"

ORG_NAMES = {
    "analytics": "Analytics",
    "plataforma-datos": "Plataforma de Datos",
    "ingenieria-software": "Ingeniería de Software",
    "infraestructura-cloud": "Infraestructura Cloud",
    "experiencia-digital": "Experiencia Digital",
}

MIME_TYPES = {".md": "text/markdown", ".pdf": "application/pdf"}


def psql(sql: str, *, tuples: bool = False) -> str:
    command = [
        "docker", "exec", "-i", CONTAINER, "psql", "-U", PSQL_USER, "-d", DATABASE,
        "-v", "ON_ERROR_STOP=1", "-q",
    ]
    if tuples:
        command += ["-At", "-F", "|"]
    result = subprocess.run(command, input=sql, text=True, capture_output=True)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip())
    return result.stdout


def literal(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def title_of(path: Path) -> str:
    if path.suffix == ".pdf":
        first = PdfReader(str(path)).pages[0].extract_text().strip().splitlines()[0]
    else:
        first = path.read_text(encoding="utf-8").splitlines()[0]
    title = first.lstrip("# ").strip() or path.stem
    return title[:255]


def load_database_state():
    existing = psql("SELECT count(*) FROM rag.documents;", tuples=True).strip()
    if existing != "0":
        sys.exit(f"Ya hay {existing} documentos en rag. Regenera la base (01 y 02) antes de cargarlos.")

    organizations = {}
    for line in psql("SELECT organization_id, name FROM core.organizations;", tuples=True).splitlines():
        org_id, name = line.split("|", 1)
        organizations[name] = org_id

    admins = {}
    rows = psql(
        "SELECT m.organization_id, m.user_id FROM core.memberships m "
        "JOIN core.users u ON u.user_id = m.user_id "
        "WHERE m.role = 'admin' AND NOT u.disabled ORDER BY m.created_at;",
        tuples=True,
    )
    for line in rows.splitlines():
        org_id, user_id = line.split("|")
        admins.setdefault(org_id, user_id)

    projects = {}
    for line in psql(
        "SELECT project_id, organization_id, key, created_by FROM core.projects;", tuples=True
    ).splitlines():
        project_id, org_id, key, created_by = line.split("|")
        projects[(org_id, key)] = (project_id, created_by)

    return organizations, admins, projects


def plan_documents(organizations, admins, projects):
    documents = []
    for slug, org_name in ORG_NAMES.items():
        if org_name not in organizations:
            # The demo does not create every area (02_sample_data.sql uses three)
            print(f"Sin organización «{org_name}» en la base: se omiten sus documentos")
            continue
        org_id = organizations[org_name]
        org_dir = DOCS / slug
        for path in sorted(org_dir.iterdir()):
            if path.is_file():
                documents.append({
                    "path": path,
                    "scope": "organization",
                    "org_id": org_id,
                    "project_id": None,
                    "creator": admins[org_id],
                })
        for project_dir in sorted(p for p in org_dir.iterdir() if p.is_dir()):
            key = project_dir.name.upper()
            if (org_id, key) not in projects:
                # Only the projects of the demo are loaded
                continue
            project_id, created_by = projects[(org_id, key)]
            for path in sorted(project_dir.iterdir()):
                documents.append({
                    "path": path,
                    "scope": "project",
                    "org_id": org_id,
                    "project_id": project_id,
                    "creator": created_by,
                })
    return documents


def s3_client():
    return boto3.client(
        "s3",
        endpoint_url=S3_ENDPOINT,
        aws_access_key_id=S3_ACCESS_KEY,
        aws_secret_access_key=S3_SECRET_KEY,
        region_name=S3_REGION,
        config=Config(s3={"addressing_style": "path"}),
    )


def main():
    organizations, admins, projects = load_database_state()
    documents = plan_documents(organizations, admins, projects)
    s3 = s3_client()
    s3.head_bucket(Bucket=S3_BUCKET)

    uploaded_keys = []
    statements = ["BEGIN;"]
    try:
        for item in documents:
            path = item["path"]
            data = path.read_bytes()
            mime_type = MIME_TYPES[path.suffix]
            document_id = uuid.uuid7()
            version_id = uuid.uuid7()
            key = f"orgs/{item['org_id']}/documents/{document_id}/versions/{version_id}"
            s3.put_object(Bucket=S3_BUCKET, Key=key, Body=data, ContentType=mime_type)
            uploaded_keys.append(key)

            checksum = hashlib.sha256(data).hexdigest()
            title = literal(title_of(path))
            project = literal(item["project_id"]) + "::uuid" if item["project_id"] else "NULL"
            creator = literal(item["creator"]) + "::uuid"
            org = literal(item["org_id"]) + "::uuid"
            statements.append(
                "INSERT INTO rag.documents (document_id, organization_id, scope, project_id, task_id, folder_id, "
                "title, description, current_version_id, indexed_version_id, created_by, updated_by, created_at, updated_at) "
                f"VALUES ({literal(str(document_id))}::uuid, {org}, {literal(item['scope'])}, {project}, NULL, NULL, "
                f"{title}, 'Documento de demostración (sin indexar)', NULL, NULL, {creator}, {creator}, now(), now());"
            )
            statements.append(
                "INSERT INTO rag.document_versions (document_version_id, organization_id, document_id, version_number, "
                "storage_key, original_filename, mime_type, size_bytes, checksum_sha256, status, processing_config, "
                "indexed_at, created_by, created_at, updated_at) "
                f"VALUES ({literal(str(version_id))}::uuid, {org}, {literal(str(document_id))}::uuid, 1, "
                f"{literal(key)}, {literal(path.name)}, {literal(mime_type)}, {len(data)}, {literal(checksum)}, "
                "'not_indexed', '{}', NULL, " + creator + ", now(), now());"
            )
            statements.append(
                f"UPDATE rag.documents SET current_version_id = {literal(str(version_id))}::uuid "
                f"WHERE document_id = {literal(str(document_id))}::uuid;"
            )
        statements.append("COMMIT;")
        psql("\n".join(statements) + "\n")
    except Exception:
        for key in uploaded_keys:
            s3.delete_object(Bucket=S3_BUCKET, Key=key)
        raise

    by_scope = {}
    for item in documents:
        by_scope[item["scope"]] = by_scope.get(item["scope"], 0) + 1
    print(f"{len(documents)} documentos cargados: {by_scope}")


if __name__ == "__main__":
    main()
