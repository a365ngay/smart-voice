from __future__ import annotations

from src.application.dto.audio_dto import UploadAudioCommand, UploadedAudioDTO
from src.application.interfaces.storage_interface import StorageService


class UploadAudioUseCase:
    def __init__(
        self,
        storage_service: StorageService,
        *,
        allowed_formats: list[str],
        max_upload_size: int,
    ) -> None:
        self._storage_service = storage_service
        self._allowed_formats = {value.strip().lower() for value in allowed_formats}
        self._max_upload_size = max_upload_size

    async def execute(self, command: UploadAudioCommand) -> UploadedAudioDTO:
        file_name = command.file_name.strip()
        if not file_name:
            raise ValueError("file_name is required")
        if not command.content:
            raise ValueError("file content is empty")

        size_bytes = len(command.content)
        if size_bytes > self._max_upload_size:
            raise ValueError(
                f"file size exceeds max upload size of {self._max_upload_size} bytes"
            )

        if "." not in file_name:
            raise ValueError("file extension is required")

        extension = file_name.rsplit(".", 1)[1].strip().lower()
        if extension not in self._allowed_formats:
            allowed = ", ".join(sorted(self._allowed_formats))
            raise ValueError(f"file extension must be one of: {allowed}")

        uploaded = await self._storage_service.upload_file(
            file_name=file_name,
            content=command.content,
            content_type=command.content_type,
        )
        return UploadedAudioDTO(
            file_name=file_name,
            content_type=command.content_type,
            size_bytes=size_bytes,
            storage_url=uploaded.storage_url,
            stored_file_name=uploaded.stored_file_name,
            uploaded_at=uploaded.uploaded_at,
        )
