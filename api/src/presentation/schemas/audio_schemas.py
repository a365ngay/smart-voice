from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.application.dto.audio_dto import UploadedAudioDTO


class UploadAudioResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    file_name: str
    content_type: str | None
    size_bytes: int
    storage_url: str
    stored_file_name: str
    uploaded_at: datetime

    @classmethod
    def from_dto(cls, dto: UploadedAudioDTO) -> "UploadAudioResponse":
        return cls(
            file_name=dto.file_name,
            content_type=dto.content_type,
            size_bytes=dto.size_bytes,
            storage_url=dto.storage_url,
            stored_file_name=dto.stored_file_name,
            uploaded_at=dto.uploaded_at,
        )
