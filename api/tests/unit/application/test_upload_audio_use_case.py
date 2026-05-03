from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.application.dto import UploadAudioCommand
from src.application.interfaces import StorageService, UploadedFileResult
from src.application.use_cases.audio import UploadAudioUseCase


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
            stored_file_name=file_name,
            uploaded_at=datetime(2026, 5, 1, 13, 0, tzinfo=timezone.utc),
        )


async def test_upload_audio_use_case_uploads_valid_file() -> None:
    storage = FakeStorageService()
    use_case = UploadAudioUseCase(
        storage,
        allowed_formats=["wav", "mp3"],
        max_upload_size=1024,
    )

    uploaded = await use_case.execute(
        UploadAudioCommand(
            file_name="call.wav",
            content=b"audio-bytes",
            content_type="audio/wav",
        )
    )

    assert uploaded.file_name == "call.wav"
    assert uploaded.size_bytes == len(b"audio-bytes")
    assert uploaded.storage_url == "https://storage.example/call.wav"
    assert storage.calls == [("call.wav", b"audio-bytes", "audio/wav")]


@pytest.mark.parametrize(
    ("command", "message"),
    [
        (UploadAudioCommand(file_name="", content=b"audio"), "file_name is required"),
        (UploadAudioCommand(file_name="call.wav", content=b""), "file content is empty"),
        (
            UploadAudioCommand(file_name="call", content=b"audio"),
            "file extension is required",
        ),
        (
            UploadAudioCommand(file_name="call.txt", content=b"audio"),
            "file extension must be one of: mp3, wav",
        ),
    ],
)
async def test_upload_audio_use_case_rejects_invalid_input(
    command: UploadAudioCommand,
    message: str,
) -> None:
    storage = FakeStorageService()
    use_case = UploadAudioUseCase(
        storage,
        allowed_formats=["wav", "mp3"],
        max_upload_size=1024,
    )

    with pytest.raises(ValueError, match=message):
        await use_case.execute(command)


async def test_upload_audio_use_case_rejects_oversized_file() -> None:
    storage = FakeStorageService()
    use_case = UploadAudioUseCase(
        storage,
        allowed_formats=["wav"],
        max_upload_size=4,
    )

    with pytest.raises(ValueError, match="file size exceeds max upload size of 4 bytes"):
        await use_case.execute(UploadAudioCommand(file_name="call.wav", content=b"12345"))
