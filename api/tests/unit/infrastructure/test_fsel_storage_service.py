from __future__ import annotations

import httpx
import pytest

from src.infrastructure.config.settings import Settings
from src.infrastructure.external_services.fsel_storage import FselStorageService


async def test_fsel_storage_service_uploads_file_with_expected_request_shape() -> None:
    captured: dict[str, object] = {}

    async def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["headers"] = dict(request.headers)
        captured["content_type"] = request.headers.get("content-type")
        body = await request.aread()
        captured["body"] = body
        return httpx.Response(
            200,
            json={"isOK": True, "result": "https://storage.example/uploads/call.wav"},
        )

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(
        database_url="sqlite://",
        fsel_api_url="https://fsel.example",
        fsel_api_key="secret-key",
    )
    service = FselStorageService(settings, client=client)

    uploaded = await service.upload_file(
        file_name="call.wav",
        content=b"audio-bytes",
        content_type="audio/wav",
    )

    assert uploaded.storage_url == "https://storage.example/uploads/call.wav"
    assert uploaded.stored_file_name == "call.wav"
    assert captured["url"] == (
        "https://fsel.example/storage-gateway/v1.1/file/Files"
        "?isResize=false&isValidEmpty=false&isAddSuffix=true"
    )
    assert captured["headers"]["x-api-key"] == "secret-key"
    assert b"audio-bytes" in captured["body"]
    assert b'filename="call.wav"' in captured["body"]
    await client.aclose()


async def test_fsel_storage_service_rejects_unsuccessful_payload() -> None:
    async def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"isOK": False, "result": None})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(database_url="sqlite://", fsel_api_url="https://fsel.example")
    service = FselStorageService(settings, client=client)

    with pytest.raises(ValueError, match="FSEL upload failed"):
        await service.upload_file(file_name="call.wav", content=b"audio")
    await client.aclose()


async def test_fsel_storage_service_rejects_missing_storage_url() -> None:
    async def handler(_: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"isOK": True, "result": ""})

    client = httpx.AsyncClient(transport=httpx.MockTransport(handler))
    settings = Settings(database_url="sqlite://", fsel_api_url="https://fsel.example")
    service = FselStorageService(settings, client=client)

    with pytest.raises(ValueError, match="FSEL upload did not return a storage URL"):
        await service.upload_file(file_name="call.wav", content=b"audio")
    await client.aclose()
