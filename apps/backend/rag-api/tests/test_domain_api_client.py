import httpx
import pytest

from app.core.domain_api_client import (
    DomainApiClient,
    DomainApiError,
    DomainApiUnavailable,
)

TOKEN = "internal-token"


def client_with(handler) -> DomainApiClient:
    return DomainApiClient(
        base_url="http://domain-api", token=TOKEN, transport=httpx.MockTransport(handler)
    )


async def test_sends_the_internal_token_and_returns_json():
    seen = {}

    def handler(request: httpx.Request) -> httpx.Response:
        seen["token"] = request.headers["X-Internal-Token"]
        seen["body"] = request.content
        return httpx.Response(200, json={"ok": True})

    async with client_with(handler) as client:
        assert await client.post("/internal/tasks/effort", {"task_ids": []}) == {"ok": True}
    assert seen == {"token": TOKEN, "body": b'{"task_ids":[]}'}


async def test_retries_once_on_network_errors():
    calls = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if len(calls) == 1:
            raise httpx.ConnectError("refused")
        return httpx.Response(200, json={"status": "ok"})

    async with client_with(handler) as client:
        await client.post("/internal/tasks/effort", {})
    assert len(calls) == 2


async def test_unavailable_after_the_retry():
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("slow")

    async with client_with(handler) as client:
        with pytest.raises(DomainApiUnavailable):
            await client.post("/internal/tasks/effort", {})


async def test_server_errors_are_unavailable():
    async with client_with(lambda request: httpx.Response(503)) as client:
        with pytest.raises(DomainApiUnavailable):
            await client.post("/internal/tasks/effort", {})


async def test_client_errors_keep_the_detail():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(401, json={"detail": "Invalid internal token"})

    async with client_with(handler) as client:
        with pytest.raises(DomainApiError) as error:
            await client.post("/internal/tasks/effort", {})
    assert error.value.status_code == 401
    assert error.value.detail == "Invalid internal token"
