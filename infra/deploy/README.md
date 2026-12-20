# Despliegue de Athena en Azure

Guía de despliegue en **Azure Container Apps** con environment **Standard /
Consumption** (los environments *Express* no soportan Azure Files, Container Apps
Jobs, VNet ni identity — límites aprendidos al configurarlo). El despliegue se hace
desde el **portal de Azure** y desde el Mac (Docker + Azure Container Registry), sin
CI/CD: las imágenes se construyen y publican a mano.

## Arquitectura

| Container App | Imagen | Ingress | Puerto | Notas |
|---|---|---|---|---|
| `athena-frontend` | `frontend` (de este repo, en el ACR) | público | 80 | SPA servida por nginx |
| `athena-domain-api` | `domain-api` (ACR) | público | 8000 | API de gestión, JWT, schema `core` |
| `athena-rag-api` | `rag-api` (ACR) | público | 8001 | Documentos, búsqueda, IA; schema `rag` |
| `athena-worker` | `rag-api` (ACR, otro comando) | **ninguno** | — | `python -m app.worker` |
| `athena-garage` | `garage` (ACR, imagen propia) | público | 3900 | S3-compatible con `garage.toml` de dev |

Las definiciones de las imágenes viven centralizadas en `infra/deploy/` (una
carpeta por imagen, nunca pegadas al código):

```
infra/deploy/
├─ README.md          ← esta guía
├─ garage/            ← Dockerfile + garage.toml (config horneada: Azure Files
│                       no monta ficheros sueltos)
├─ domain-api/        ← Dockerfile + .dockerignore
├─ rag-api/           ← Dockerfile + .dockerignore (misma imagen para API y worker)
├─ frontend/          ← Dockerfile + .dockerignore + nginx.conf
└─ database/          ← 01_schema.sql (creación de la BD, destructiva) y
                       02_sample_data.sql (datos de prueba para la demo, con
                       los casos de demo escritos a mano al final)
```

| Imagen | Dockerfile |
|---|---|
| `garage` | [`infra/deploy/garage/Dockerfile`](./garage/Dockerfile) |
| `domain-api` | [`infra/deploy/domain-api/Dockerfile`](./domain-api/Dockerfile) |
| `rag-api` (API y worker) | [`infra/deploy/rag-api/Dockerfile`](./rag-api/Dockerfile) |
| `frontend` | [`infra/deploy/frontend/Dockerfile`](./frontend/Dockerfile) + [`infra/deploy/frontend/nginx.conf`](./frontend/nginx.conf) |

Recursos de apoyo:

- **PostgreSQL Flexible Server** (ya creado, dentro de la VNet, con pgvector): una
  sola BD para los dos schemas (`core` de domain-api y `rag` de rag-api).
- **Azure Container Registry**: **uno solo** con tres repositorios (`frontend`,
  `domain-api`, `rag-api`, `garage`). Basic es suficiente.
- **Storage account + File shares**: el share `garage-data` (quota 5 GiB, sobra para
  una demo) está creado, pero **no se puede montar**: el environment actual es
  *Express* y Express no soporta Azure Files (solo volúmenes `EmptyDir`, efímeros).
  Garage corre con almacenamiento efímero en la demo: los datos se pierden en cada
  reinicio de réplica. Para persistencia, el environment debe ser Standard
  (creción de un environment nuevo) o cambiar a un S3 gestionado
  (ver [docs/archivo/rag/storage-plan.md](../../docs/archivo/rag/storage-plan.md), integrado en el apartado 4.7.1 de [`docs/memoria/memoria.md`](../../docs/memoria/memoria.md)).

> **Suscripción estudiantil:** nada de este despliegue pasa por el Azure
> Marketplace (el marketplance solo se usa si uno crea la VM de MinIO — no hacerlo);
> todas las imágenes son públicas de Docker Hub o propias del ACR. No intentes crear
> MinIO/Garage desde "Crear un recurso": se crean como Container Apps.

## 0. Prerrequisitos

- Docker Desktop funciona en el Mac y az cli instalado (opcional, no imprescindible).
- Recursos ya creados en Azure: resource group, VNet con subred para Container Apps
  (p. ej. `10.1.0.0/23`) y PostgreSQL Flexible Server en la VNet.
- **ACR con Admin user activado**: portal → tu Container Registry → *Access keys* →
  *Admin user: Enabled*. Ahí verás *Login server* (p. ej. `athenaregistry.azurecr.io`),
  *Username* y *Password*.
- Cuenta de Storage + file share `garage-data` (quota 5) creado desde el portal
  (*Storage account → File shares → + File share*).

## 1. Imagen de Garage

```bash
# desde la raíz del repo: el contexto es esta misma carpeta (Dockerfile + garage.toml)
docker build --platform linux/amd64 -t garage-athena:v1 infra/deploy/garage
# (para push:docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
#   --push -t athenacontreg.azurecr.io/athena-garage:v1 infra/deploy/garage)
```

> `--platform linux/amd64` es obligatorio en Mac con Apple Silicon: Container Apps
> solo ejecuta amd64. El repositorio real en el ACR es `athena-garage` (imagen
> desplegada actual: `athena-garage:v1.2`), no `garage`.

Subir al ACR (con las credenciales de Admin user):

```bash
docker login athenaregistry.azurecr.io -u <Username> -p <Password>
docker tag garage-athena:v1 athenaregistry.azurecr.io/garage:v1
docker push athenaregistry.azurecr.io/garage:v1
```

> Las options `frontend`/`domain-api`/`rag-api`/`garage` pueden variar respecto al
> nombre `athenaregistry` del ejemplo: usa el *Login server* real de tu ACR.

Verifica en el portal: *Container Registry → Repositories → garage → v1*.

## 2. Container App de Garage (portal)

**Container Apps → Create Container App**:

1. **Basics**: resource group, nombre `athena-garage`, environment (el de la subred
   de Container Apps), *Consumption*.
2. **Container**:
   - *Image source: Azure Container Registry* → tu registro → imagen `garage`, tag `v1`
     (si pregunta por "Enable admin credentials", acéptalo).
   - **Command override**: `/garage` — **Arguments**: `server --single-node --default-bucket`
   - **Port**: `3900`
   - **Environment variables** (los valores de desarrollo, sin cambios):
     | Variable | Valor |
     |---|---|
     | `GARAGE_DEFAULT_ACCESS_KEY` | `GK0d3f6c1a9b2e4f8a7c5d0e1f2a3b4c5d` |
     | `GARAGE_DEFAULT_SECRET_KEY` | `9f1c2b7e4a6d8f0e3b5c7a9d1e2f4a6b8c0d2e4f6a8b0c2d4e6f8a0b2c4d6e8f` |
     | `GARAGE_DEFAULT_BUCKET` | `athena-documents` |
3. **Ingress**: *Enable ingress*, **external**, *Target port* **3900**.
4. **Scale**: 1 réplica (min y max).

### Montar el file share de datos (NO APLICABLE en Express)

> **Este apartado no es aplicable con el environment actual**: es *Express* y
> Express **no soporta Azure Files** (error `ExpressEnvironmentResourceNotSupported`
> al registrarlo con `az containerapp env storage set`). Se deja la receta por si
> se migra a un environment Standard:

1. Registrar el share como storage del environment (portal o CLI:
   `az containerapp env storage set -g <rg> -n <env> --storage-name garage-data
   --account-name athenafilestorage --azure-file-account-key <key>
   --azure-file-share-name garage-data --access-mode ReadWrite`).
2. *athena-garage → Containers → Edit and deploy → Containers → tu contenedor →
   Volume mounts → Add Azure File volume*: nombre `garage-data`, share
   `garage-data`, montado en **`/var/lib/garage`**.
3. Guardar → se crea una revisión nueva y Garage formatea el almacén en el primer
   arranque.

### Verificación

- *athena-garage → Log stream*: debe verse el arranque del nodo, la creación del
  access key y bucket (`--default-bucket`) y `Listening on :::3900`.
- FQDN público (Overview): `https://athena-garage-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io`;
  un GET a la raíz responde con XML de error de S3 — es lo esperado.

## 3. Variables para rag-api y worker

Cuando se desplieguen, apuntan a Garage así (mismas credenciales que en desarrollo):

| Variable | Valor |
|---|---|
| `S3_BACKEND`… ver `.env.example` de rag-api | |
| `S3_ENDPOINT_URL` | `http://athena-garage-cap.internal.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io:3900` (visible en *Environment → Overview*) |
| `S3_PUBLIC_ENDPOINT_URL` | `https://athena-garage-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io` (FQDN público, para las URLs presigned del navegador) |
| `S3_REGION` | `garage` |
| `S3_BUCKET` | `athena-documents` |
| `S3_ACCESS_KEY_ID` / `S3_SECRET_ACCESS_KEY` | los `GARAGE_DEFAULT_*` de arriba |
| `S3_FORCE_PATH_STYLE` | `true` (Garage lo exige, como en dev) |

(Azul Files: el navegador solo habla con Garage por HTTPS público al descargar con
URL presigned; rag-api y el worker usan el *internal FQDN* sin TLS dentro del
environment.)

## 4. Imágenes de las aplicaciones

Las tres imágenes de la app comparten el patrón de Garage (`ARG TARGET_ARCH` +
`FROM --platform=$TARGET_ARCH` para garantizar `linux/amd64`). **El comando de
build/push es `docker buildx` directo al registro** (el `docker build` + `docker
push` clásico puede publicar la variante arm64 con el containerd image store del
Mac): los tres usan `-f infra/deploy/<app>/Dockerfile` con **el código como
contexto**, y el `frontend` añade el contexto extra `--build-context
deploy=infra/deploy/frontend` para traer el `nginx.conf`:

URLs públicas reales del despliegue (suffix del environment:
`jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io`):

| App | FQDN |
|---|---|
| domain-api | `https://athena-domain-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io` ✅ desplegada |
| garage | `https://athena-garage-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io` ✅ desplegada |
| rag-api | `https://athena-rag-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io` ⚠️ *supuesto por el patrón del nombre — confirmar el FQDN real de la app desplegada y rehacer el build del frontend si difiere* |

```bash
# domain-api: contexto = fuentes del backend
docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
  --push -f infra/deploy/domain-api/Dockerfile -t athenacontreg.azurecr.io/athena-domain:v1 \
  apps/backend/domain-api

# rag-api: contexto = fuentes del backend
docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
  --push -f infra/deploy/rag-api/Dockerfile -t athenacontreg.azurecr.io/athena-rag:v1 \
  apps/backend/rag-api

# frontend: URLs reales de las APIs horneadas + contexto extra "deploy" con nginx.conf
docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
  --build-arg VITE_DOMAIN_API_URL=https://athena-domain-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io \
  --build-arg VITE_RAG_API_URL=https://athena-rag-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io \
  --build-context deploy=infra/deploy/frontend \
  --push -f infra/deploy/frontend/Dockerfile -t athenacontreg.azurecr.io/athena-frontend:v1 \
  apps/frontend/main-app
```

### `domain-api`

- Imagen: `domain-api`, tag `v1`; **sin** command override (el CMD del Dockerfile ya
  es `uvicorn app.main:app --host 0.0.0.0 --port 8000`).
- *Target port*: **8000** (ingress externo).
- Variables de entorno (todas las de [`.env.example`](../../apps/backend/domain-api/.env.example)):
  | Variable | Valor para el despliegue |
  |---|---|
  | `DATABASE_URL` | `postgresql+asyncpg://<usuario>:<password>@<servidor>.postgres.database.azure.com:5432/athenadb` |
  | `CORS_ORIGINS` | la URL pública del frontend |
  | `JWT_SECRET_KEY` / `INTERNAL_API_TOKEN` | nuevos valores de producción (`openssl rand -hex 32`) — **distintos a los de dev** |
  | `DOMAIN_API_HOST` / `DOMAIN_API_PORT` / `DOMAIN_API_NAME` / `DOMAIN_API_VERSION` | `0.0.0.0` / `8000` / `Domain API` / `0.1` |
- *Health probe (opcional)*: `/health`.

`domain-api` → Container App, y `rag-api`/`worker`:

**`athena-rag-api`**: imagen `rag-api:v1`, sin command override, port
**8001**, ingress externo. Variables (base de [`.env.example`](../../apps/backend/rag-api/.env.example)):

| Variable | Valor para el despliegue |
|---|---|
| `DATABASE_URL` | igual que domain-api (misma BD, otro schema) |
| `CORS_ORIGINS` | la URL pública del frontend |
| `JWT_SECRET_KEY` / `JWT_ALGORITHM` | **idénticos a domain-api** (valida los JWT emitidos por él) |
| `INTERNAL_API_TOKEN` | idéntico a domain-api |
| `GOOGLE_API_KEY` | la clave de Gemini (plan de pago) |
| `EMBEDDING_*`, `CHUNK_*` | por defecto (`.env.example`) salvo cambios de plan |
| `RAG_API_HOST` / `RAG_API_PORT` / `RAG_API_NAME` / `RAG_API_VERSION` | `0.0.0.0` / `8001` / `RAG API` / `0.1` |
| `DOMAIN_API_URL` | la URL pública de domain-api: `https://athena-domain-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io` |
| `S3_*` | las de Garage, ver sección 3 de esta guía |
| `STORAGE_BACKEND` | `s3` |

Container App `athena-worker`: misma imagen `rag-api:v1`, **Command override**:
`python` · **Arguments**: `-m`, `app.worker` — *Ingress: disable* (sin puerto), 1
réplica. Mismas variables de entorno que la API, salvo las que solo afectan al
ingress público (`CORS_ORIGINS`, `RAG_API_HOST/PORT/NAME/VERSION`), que puedes
omitir; mantén `S3_PUBLIC_ENDPOINT_URL` (el worker también genera URLs presigned al
procesar versiones de documentos).

### `frontend` (variables de entorno para las URLs)

El `Dockerfile` declara las URLs de las APIs como variables de entorno del build
(`ARG` → `ENV`), de forma que puedes pasarlas con `--build-arg` o con
`--env` de shell — y Vite las inlinea en el bundle resultante:

```dockerfile
ARG VITE_DOMAIN_API_URL
ARG VITE_RAG_API_URL
ENV VITE_DOMAIN_API_URL=$VITE_DOMAIN_API_URL \
    VITE_RAG_API_URL=$VITE_RAG_API_URL
```

Aviso técnico (importante no confundir): en una SPA estática Vite **sustituye**
`import.meta.env.VITE_*` **en build time**, no en runtime — "variables de entorno"
aquí significa "variables del proceso de build horneadas en el JS resultante". Si
alguna día hace falta cambiar las URLs sin rebuild, habría que añadir una
inyección runtime (fetch de un `/config.json` al arrancar la SPA): fuera de scope
para la demo.

El build con las variables (comando completo):

```bash
docker buildx build --platform linux/amd64 --provenance=false --sbom=false \
  --build-arg VITE_DOMAIN_API_URL=https://athena-domain-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io \
  --build-arg VITE_RAG_API_URL=https://athena-rag-cap.jollygrass-0b5f07c6.spaincentral.azurecontainerapps.io \
  --build-context deploy=infra/deploy/frontend \
  --push -f infra/deploy/frontend/Dockerfile -t athenacontreg.azurecr.io/athena-frontend:v1 \
  apps/frontend/main-app
```

Container App `athena-frontend`: imagen `athena-frontend:v1`, port **80**, ingress externo.
Sin variables de entorno. Nginx lleva el fallback SPA (`try_files … /index.html`,
ver [`infra/deploy/frontend/nginx.conf`](./frontend/nginx.conf)).
**Importante**: cambiar las URLs de las APIs = rebuild de la imagen (no bastan
variables de entorno en runtime: Vite las inlinea en el JS de producción).

### `athena-worker` (recordatorio)

Misma imagen que rag-api, sin ingress; las imágenes/variables ya descritas arriba.
Si escala a más de 1 réplica se puede (el worker es seguro para procesos concurrentes
por leasing de jobs), pero para la demo basta 1.

## 5. Migraciones de Alembic (Container Apps Jobs)

En environment **Standard** sí hay *Container Apps Jobs* (en Express no existen).
Se crean dos jobs one-off (`athena-migrate-domain`, `athena-migrate-rag`) para los
despliegues incrementales, y se lanzan manualmente en orden tras cada despliegue que
toque migraciones.

**Alternativa para la primera puesta en marcha:** ejecutar
[`infra/deploy/database/01_schema.sql`](./database/01_schema.sql), que crea
*toda* la base desde cero (schemas `core` y `rag`, 24 tablas, índices, FKs y los
heads de Alembic anotados en `alembic_version` de cada schema: `core` =
`5c1e7a9b3d20`, `rag` = `e4b8c2f1a7d3`). **Es destructivo**: borra los schemas
`core` y `rag` antes de crearlos, así que solo para una base de demo o una base
nueva. Con ese script no hacen falta los jobs de migración para el arranque
inicial, solo para los siguientes despliegues incrementales: `psql` (desde
cualquier cliente con el firewall abierto, p. ej. tu Mac con DBeaver) contra el
Flexible Server.

Para la demo, después de `01_schema.sql` se ejecuta
[`infra/deploy/database/02_sample_data.sql`](./database/02_sample_data.sql): 3
organizaciones (Analytics, Plataforma de Datos e Ingeniería de Software), 36 usuarios
(incluido el superadministrador) con roles mezclados, 27 proyectos (9 por organización)
con 50 a 90 elementos de trabajo cada uno, y su historial, tiempo, comentarios, menciones
entre elementos (en comentarios y en descripciones) y equipos. Al final del mismo script
hay unos casos de demo escritos a mano (bugs parecidos cerrados, una estimación muy
alejada, una cadena de menciones, tareas parecidas con responsables distintos y una tarea
vencida). Las preguntas para comprobar el asistente están en
[`docs/memoria/memoria.md`](../../docs/memoria/memoria.md), anexo 9.6.
La contraseña de todos los usuarios es `tfguocjuliofr` y sus correos
terminan en `@athenatfg.dev`. No es compatible con los
`sample_data*.sql` antiguos: no hace falta ejecutarlos. Los títulos, descripciones, bugs y comentarios
se generan a partir de los documentos de cada tipo de proyecto (carpetas `analytics/`, `plataforma-datos/`, etc.), así que
los datos de un proyecto coinciden con su ficha y su runbook.

1. *Container Apps Environment → Jobs → + Create* (o desde Container Apps → Jobs):
   - *Job trigger*: **Manual**.
   - Imagen: `domain-api:v1` / `rag-api:v1` (del ACR).
   - **Command override**: `alembic` · **Arguments**: `upgrade head` (con working
     dir `/app`, que es donde vive el `alembic.ini` — la imagen está preparada).
   - Las mismas variables de entorno que la app correspondiente (`DATABASE_URL` +
     los de settings que usan las migraciones).
   - *Scale: 0-1* (un intento).
2. **Orden: primero `athena-migrate-domain` (schema `core`), después
   `athena-migrate-rag` (schema `rag`)** — las migraciones de rag dependen de core.
3. Lanzar: *Jobs → el job → Start*; verificar en *Console/logs* que termina en
   "INFO [alembic.runtime.migration] Context implemented..." y sin errores.

extensión pgvector: la primera migración de rag-api ya crea la extensión
(`CREATE EXTENSION IF NOT EXISTS vector`) — no hace nada a mano si el usuario de la
BD tiene permisos; si no, ejecutarlo una vez con el admin.

## 6. Registro de decisiones

- Garage en vez de MinIO: misma imagen y configuración que en `docker-compose.yml`
  de desarrollo → paridad dev = prod y cero cambios de credenciales.
- Config de Garage horneada en la imagen (Azure Files no munta ficheros sueltos).
- **Environment Standard/Consumption**: los Express no soportan Azure Files,
  Container Apps Jobs (migraciones), VNet ni identity.
- Un solo ACR; Garage referencia Docker Hub como base de su imagen propia.
- Publicación de imágenes: **`docker buildx build --platform linux/amd64
  --provenance=false --sbom=false --push`** — el push clásico publica la variante
  arm64 del Mac con containerd image store (lección del despliegue de Garage).
- Las `VITE_*` del front son build args (Vite las inlinea en el bundle): cambiar las
  URLs de las APIs implica rebuild de la imagen.
- **Container Apps no soporta IPv6**: los binds de Garage en la imagen de despliegue
  son IPv4 (`0.0.0.0:3900/3901/3903`); con los `[::]` del `garage.toml` de dev el
  proceso hace pánico al abrir el RPC con error 97 (EAFNOSUPPORT, "Address family
  not supported by protocol") y la app queda en crash-loop.
- Credenciales fijas de desarrollo en el Garage de la demo; JWT/INTERNAL_API_TOKEN de
  producción nuevos. Rotar las de Garage si la demo deja de ser efímera.
