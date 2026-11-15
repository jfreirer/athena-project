"""Client of the internal endpoints of domain-api (/internal/*).

rag-api reads business data computed by domain-api (real hours, project structure,
bug data) through these endpoints instead of duplicating its logic. It always sends
the organization and the projects already authorized for the user, and domain-api
filters by them. domain-api never calls rag-api.

Authenticated with ``X-Internal-Token`` (not with the user's JWT: workers call it
after the request, when the token may have expired).
"""

from typing import Any

import httpx

from app.core.config import settings


class DomainApiError(Exception):
    """domain-api answered with an error (4xx) to an internal request."""

    def __init__(self, status_code: int, detail: Any):
        super().__init__(f"domain-api answered {status_code}: {detail}")
        self.status_code = status_code
        self.detail = detail


class DomainApiUnavailable(Exception):
    """domain-api could not be reached, timed out or failed (5xx). Retryable."""


class DomainApiClient:
    """Use it as an async context manager (one connection pool per use)."""

    def __init__(
        self,
        *,
        base_url: str | None = None,
        token: str | None = None,
        timeout: float | None = None,
        transport: httpx.AsyncBaseTransport | None = None,
    ):
        if token is None:
            if settings.internal_api_token is None:
                raise RuntimeError("INTERNAL_API_TOKEN is not configured")
            token = settings.internal_api_token.get_secret_value()
        self._client = httpx.AsyncClient(
            base_url=base_url or settings.domain_api_url,
            headers={"X-Internal-Token": token},
            timeout=timeout or settings.domain_api_timeout_seconds,
            transport=transport,
        )

    async def __aenter__(self) -> "DomainApiClient":
        return self

    async def __aexit__(self, *exc_info) -> None:
        await self._client.aclose()

    async def get(self, path: str, **params: Any) -> Any:
        return await self._request("GET", path, params=params or None)

    async def post(self, path: str, payload: Any) -> Any:
        return await self._request("POST", path, json=payload)

    async def ping(self) -> None:
        await self.get("/internal/ping")

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        # One retry on network errors (connection reset, refused, timeout)
        for attempt in range(2):
            try:
                response = await self._client.request(method, path, **kwargs)
            except httpx.TransportError as exc:
                if attempt == 1:
                    raise DomainApiUnavailable(str(exc) or type(exc).__name__) from exc
                continue
            break

        if response.status_code >= 500:
            raise DomainApiUnavailable(f"domain-api answered {response.status_code}")
        if response.status_code >= 400:
            try:
                detail = response.json().get("detail")
            except ValueError:
                detail = response.text
            raise DomainApiError(response.status_code, detail)
        return response.json() if response.content else None
