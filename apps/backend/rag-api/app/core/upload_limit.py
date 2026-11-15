"""Rejects uploads bigger than the limit before their body is read.

FastAPI parses multipart forms (and spools files to disk) before the endpoint runs,
so the size check of the service would only happen after receiving the whole
file. With a ``Content-Length`` above the limit (plus room for the other form
fields) the request is answered 413 right away. Requests without
``Content-Length`` (chunked) are still checked by the service while reading.
"""

from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import settings

# Room for the multipart boundaries and the other fields of the form
FORM_OVERHEAD_BYTES = 1024 * 1024


class UploadSizeLimitMiddleware:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["method"] in ("POST", "PUT", "PATCH"):
            for name, value in scope["headers"]:
                if name == b"content-length":
                    try:
                        length = int(value)
                    except ValueError:
                        length = 0
                    if length > settings.storage_max_upload_bytes + FORM_OVERHEAD_BYTES:
                        await self._reject(send)
                        return
                    break
        await self.app(scope, receive, send)

    @staticmethod
    async def _reject(send: Send) -> None:
        body = b'{"detail":"The file is too large"}'
        await send(
            {
                "type": "http.response.start",
                "status": 413,
                "headers": [
                    (b"content-type", b"application/json"),
                    (b"content-length", str(len(body)).encode()),
                    (b"connection", b"close"),
                ],
            }
        )
        await send({"type": "http.response.body", "body": body})
