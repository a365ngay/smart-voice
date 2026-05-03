from __future__ import annotations

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from src.application.interfaces import StorageService, UploadedFileResult
from src.infrastructure.config.settings import Settings
from src.main import create_app
from src.presentation.dependencies import get_app_settings, get_storage_service


class FakeStorageService(StorageService):
    def __init__(self) -> None:
        self.calls: list[tuple[str, bytes, str | None]] = []

    async def upload_file(
        self,
        *,
        file_name: str,
        content: bytes,
        content_type: str | None = None,
    ) -> UploadedFileResult:
        self.calls.append((file_name, content, content_type))
        return UploadedFileResult(
            storage_url=f"https://storage.example/{file_name}",
            stored_file_name=f"stored-{file_name}",
            uploaded_at=datetime(2026, 5, 1, 14, 0, tzinfo=timezone.utc),
        )


def build_client(settings: Settings | None = None) -> tuple[TestClient, FakeStorageService]:
    app = create_app(settings)
    storage = FakeStorageService()
    app.dependency_overrides[get_storage_service] = lambda: storage
    if settings is not None:
        app.dependency_overrides[get_app_settings] = lambda: settings
    return TestClient(app), storage


def test_upload_audio_route_uploads_valid_file() -> None:
    settings = Settings(
        database_url="sqlite://",
        allowed_audio_formats=["wav", "mp3"],
        max_upload_size=1024,
    )
    client, storage = build_client(settings)

    response = client.post(
        "/api/v1/audio/upload",
        files={"file": ("call.wav", b"audio-bytes", "audio/wav")},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload["file_name"] == "call.wav"
    assert payload["stored_file_name"] == "stored-call.wav"
    assert payload["storage_url"] == "https://storage.example/call.wav"
    assert payload["size_bytes"] == len(b"audio-bytes")
    assert storage.calls == [("call.wav", b"audio-bytes", "audio/wav")]


def test_upload_audio_route_rejects_invalid_extension() -> None:
    settings = Settings(
        database_url="sqlite://",
        allowed_audio_formats=["wav"],
        max_upload_size=1024,
    )
    client, _ = build_client(settings)

    response = client.post(
        "/api/v1/audio/upload",
        files={"file": ("call.txt", b"audio-bytes", "text/plain")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "file extension must be one of: wav"


def test_upload_audio_route_rejects_oversized_file() -> None:
    settings = Settings(
        database_url="sqlite://",
        allowed_audio_formats=["wav"],
        max_upload_size=4,
    )
    client, _ = build_client(settings)

    response = client.post(
        "/api/v1/audio/upload",
        files={"file": ("call.wav", b"12345", "audio/wav")},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "file size exceeds max upload size of 4 bytes"
