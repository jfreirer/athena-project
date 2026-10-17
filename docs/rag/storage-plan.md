# Plan: almacenamiento de documentos

> Estado: **aprobado, pendiente de implementar** · Servicio: `rag-api` · Depende de: [entities-plan.md](./entities-plan.md) y [rag-api-access-plan.md](./rag-api-access-plan.md)

## Objetivo
Guardar físicamente los ficheros de los documentos subidos (por organización, proyecto o tarea) en un almacenamiento de objetos compatible con S3, con la base de datos guardando solo su referencia (`rag.document_versions.storage_key`).

## Decisiones
| Tema | Decisión |
|---|---|
| API de almacenamiento | **S3**. La aplicación solo habla S3; el proveedor se cambia por configuración |
| Producción | **Servicio gestionado compatible con S3** (AWS S3, Cloudflare R2 o Google Cloud Storage). Se elige al desplegar |
| Desarrollo | **Garage** en Docker, junto a Postgres (`infra/docker/docker-compose.yml`) |
| Tests | Backend `local` (disco, directorio temporal), sin contenedores |
| MinIO | **Descartado**: el repositorio de la edición comunitaria está archivado y sin mantenimiento desde el 25-04-2026, y ya no publicaba binarios ni imágenes oficiales |
| Código | Interfaz `StorageBackend` con implementaciones `LocalStorage` y `S3Storage` (`aioboto3`, asíncrono) |
| Subida | **A través de `rag-api`** (`multipart/form-data`), que valida tamaño, tipo real y checksum antes de guardar. Sin CORS en el almacenamiento |
| Descarga | `rag-api` comprueba permisos y redirige (`307`) a una **URL prefirmada** de 5 minutos que conserva el nombre original (`Content-Disposition`) |
| Bucket | Privado, uno por entorno (`athena-documents`). Credencial con acceso solo a ese bucket |
| Claves de objeto | `orgs/{organization_id}/documents/{document_id}/versions/{document_version_id}`. Nunca incluyen el nombre del fichero |

## Interfaz `StorageBackend` (`app/core/storage/`)
```python
class StorageBackend(Protocol):
    async def put(self, key: str, stream: AsyncIterator[bytes], *, content_type: str, size: int) -> None: ...
    async def open(self, key: str) -> AsyncIterator[bytes]: ...      # lectura para la ingesta
    async def delete(self, key: str) -> None: ...                     # idempotente
    async def list_keys(self, prefix: str) -> AsyncIterator[StoredObject]: ...  # para el recolector
    async def presigned_download_url(self, key: str, *, filename: str, content_type: str, expires_in: int) -> str: ...
```
- `LocalStorage`: ficheros bajo `storage_local_path`; `presigned_download_url` devuelve una ruta de `rag-api` firmada con HMAC y caducidad (solo desarrollo y tests).
- `S3Storage`: `aioboto3` con `endpoint_url`, región y `addressing_style='path'` cuando `s3_force_path_style=true` (necesario para Garage).
- Factoría `get_storage()` según `storage_backend`, usada como dependencia de FastAPI y por el worker.

## Docker para desarrollo (`infra/docker/`)
- Servicio `athena-garage` en `docker-compose.yml`:
  - imagen oficial de Garage con **versión fija** (comprobar la última estable al implementar);
  - puertos `3900` (API S3) y `3903` (administración);
  - volúmenes `../../data/docker-garage/meta` y `../../data/docker-garage/data`, siguiendo el patrón de Postgres;
  - fichero de configuración montado desde `infra/docker/garage/garage.toml`.
- `garage/garage.toml`: un solo nodo (`replication_factor = 1`), `s3_region = "garage"`, `rpc_secret` y `admin_token` **solo para desarrollo**.
- `garage/init.sh` (idempotente): Garage no crea nada al arrancar, así que el script:
  1. asigna la capacidad al nodo y aplica el *layout*;
  2. crea el bucket `athena-documents`;
  3. crea la clave `athena-dev` y le da permiso de lectura y escritura sobre el bucket;
  4. imprime `S3_ACCESS_KEY_ID` y `S3_SECRET_ACCESS_KEY` para copiarlos al `.env` de `rag-api`.
  
  Los comandos exactos de la CLI (`garage layout`, `garage bucket`, `garage key`) se comprueban contra la documentación de la versión elegida.
- `data/docker-garage/` en `.gitignore` (como `data/docker-postgres`).
- Documentar el arranque en `apps/backend/rag-api/README.md`.

## Subida
`POST /documents` (documento nuevo con su primera versión) y `POST /documents/{document_id}/versions` (versión nueva), `multipart/form-data` con el fichero y, al crear, `scope`, `project_id?`, `task_id?`, `folder_id?`, `title`, `description?`.

1. **Permisos** según el alcance ([rag-api-access-plan.md](./rag-api-access-plan.md)).
2. **Lectura por bloques** del fichero: se calcula `size_bytes` y `checksum_sha256` y se corta en cuanto se supera `storage_max_upload_bytes` → **413**. FastAPI guarda el fichero en un temporal (`SpooledTemporaryFile`), así que la subida al almacenamiento se hace desde ese temporal.
3. **Tipo real**: se detecta con los primeros bytes (librería `filetype`) y se valida contra `storage_allowed_mime_types` → **415** si no coincide o no está permitido.
   - Formatos sin firma (TXT, MD, CSV) se aceptan si son UTF-8 válido y la extensión coincide.
   - DOCX/XLSX/PPTX son ZIP: se comprueba además que contienen `[Content_Types].xml`.
   - `mime_type` se guarda con el tipo detectado, no con el que envía el navegador.
4. **Fichero repetido**: si el checksum coincide con el de la versión actual del documento → **409** "el fichero no ha cambiado".
5. **Guardar en el almacenamiento** con la clave `orgs/{organization_id}/documents/{document_id}/versions/{document_version_id}` (los ids se generan antes con `uuid7` para poder construir la clave).
6. **Transacción**: crear `documents` (si es nuevo) y `document_versions` (`pending`), actualizar `current_version_id` y encolar el `ingestion_job`. `commit`.
   - Si la transacción falla, se intenta borrar el objeto en ese momento; si eso también falla, lo limpia el recolector.
7. Respuesta **201** con el documento y su versión (estado `pending`). El frontend muestra el progreso de la ingesta consultando el estado de la versión.

## Descarga
`GET /documents/{document_id}/versions/{document_version_id}/download` (y `GET /documents/{document_id}/download` para la versión actual):
1. Comprobar permisos de lectura según el alcance.
2. Generar la URL prefirmada (`storage_presign_ttl_seconds`, 300 s) con `ResponseContentDisposition: attachment; filename*=UTF-8''<original_filename>` y el `mime_type` guardado.
3. Responder **307** a esa URL. El frontend también puede pedirla como JSON (`?redirect=false`) para abrirla en una pestaña nueva.

## Borrado y ficheros huérfanos
- **Borrar un documento** (`DELETE /documents/{document_id}`): se borran las filas (CASCADE a versiones, fragmentos, vectores y trabajos) y, tras el `commit`, los objetos de todas sus versiones. Si falla el borrado de objetos, lo hará el recolector.
- **Borrados en cascada desde `core`** (se borra un proyecto o una tarea): `rag-api` no se entera; los objetos quedan huérfanos hasta que pasa el recolector.
- **Recolector** (tarea periódica del worker, `storage_gc_interval_hours`): recorre `orgs/` y borra los objetos cuya clave no esté en `rag.document_versions.storage_key` y tengan más de `storage_gc_grace_hours` (24 h). El margen evita borrar subidas en curso.

## Ingesta
El worker de ingesta lee el fichero con `StorageBackend.open(storage_key)`; nunca a través de URLs prefirmadas. Los parsers por tipo (PDF, DOCX, MD, TXT…) se definirán en el plan de ingesta.

## Configuración (`rag-api`)
| Variable | Ejemplo / valor por defecto |
|---|---|
| `storage_backend` | `s3` (desarrollo y producción), `local` (tests) |
| `storage_local_path` | `./data/storage` |
| `s3_endpoint_url` | `http://127.0.0.1:3900` (Garage); vacío en AWS |
| `s3_region` | `garage` en desarrollo |
| `s3_bucket` | `athena-documents` |
| `s3_access_key_id`, `s3_secret_access_key` | Generadas por `init.sh` en desarrollo |
| `s3_force_path_style` | `true` en Garage |
| `storage_max_upload_bytes` | `52428800` (50 MB) |
| `storage_allowed_mime_types` | `application/pdf`, `application/vnd.openxmlformats-officedocument.wordprocessingml.document`, `text/markdown`, `text/plain`, … |
| `storage_presign_ttl_seconds` | `300` |
| `storage_gc_interval_hours`, `storage_gc_grace_hours` | `24`, `24` |

## Dependencias (`rag-api/pyproject.toml`)
`aioboto3`, `filetype`, `python-multipart` (para `multipart/form-data`).

## Verificación
- `docker compose up` + `init.sh` dejan Garage listo; subir un PDF crea el objeto con la clave esperada y la versión `pending`.
- Ficheros por encima del límite → 413; un `.exe` renombrado a `.pdf` → 415; el mismo fichero dos veces → 409.
- La descarga redirige a una URL que caduca a los 5 minutos y descarga con el nombre original.
- Un usuario sin acceso al proyecto del documento recibe 404 al descargar.
- Borrar el documento borra sus objetos; borrar en `core` el proyecto del documento deja objetos huérfanos que el recolector elimina pasado el margen.
- Los tests de `rag-api` pasan con `storage_backend=local`.

## Riesgos
- **URLs prefirmadas en desarrollo** apuntan a `localhost:3900`; en producción, al dominio del proveedor. Si `rag-api` corre en Docker, el `endpoint_url` interno y el público pueden diferir (configurar `s3_public_endpoint_url` si hace falta).
- **Cifrado en reposo**: Garage no cifra los datos por sí mismo. Aceptable en desarrollo; los servicios gestionados cifran por defecto.
- **Google Cloud Storage**: su compatibilidad S3 funciona con claves HMAC; comprobar multipart y URLs prefirmadas si se elige.
- **Ficheros maliciosos**: no se ejecutan, solo se parsean, pero los parsers de PDF/DOCX pueden tener vulnerabilidades. Mantenerlos actualizados y valorar antivirus (ClamAV) más adelante.
- **Coste de almacenamiento**: se conservan todas las versiones. Valorar más adelante una política de retención de versiones antiguas.

## Orden de implementación
1. `infra/docker`: Garage, `garage.toml`, `init.sh`, `.gitignore`.
2. `rag-api`: dependencias, configuración y `StorageBackend` (`local` y `s3`), con tests.
3. `rag-api`: endpoints de documentos (subida, versiones, descarga, borrado) — requieren las entidades de [entities-plan.md](./entities-plan.md) y la autenticación de [rag-api-access-plan.md](./rag-api-access-plan.md).
4. `rag-api`: recolector de huérfanos en el worker.
