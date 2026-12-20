"""Download route of the local storage: the local equivalent of an S3 presigned
URL. Only mounted when STORAGE_BACKEND=local (see app/main.py)."""

from fastapi import APIRouter, HTTPException, Query, status
from fastapi.responses import FileResponse

from . import get_storage
from .base import content_disposition
from .local import LOCAL_DOWNLOAD_PREFIX, InvalidSignature, LocalStorage

router = APIRouter(prefix=LOCAL_DOWNLOAD_PREFIX, include_in_schema=False)


@router.get("/{key:path}")
async def download(
    key: str,
    expires: int = Query(),
    filename: str = Query(),
    content_type: str = Query(),
    signature: str = Query(),
) -> FileResponse:
    storage = get_storage()
    assert isinstance(storage, LocalStorage)
    try:
        storage.verify(
            key,
            expires=expires,
            filename=filename,
            content_type=content_type,
            signature=signature,
        )
        path = storage.path_of(key)
    except (InvalidSignature, ValueError):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid link")
    if not path.is_file():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")
    return FileResponse(
        path,
        media_type=content_type,
        headers={"Content-Disposition": content_disposition(filename)},
    )
