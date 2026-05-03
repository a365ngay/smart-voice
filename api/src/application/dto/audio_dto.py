from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class UploadAudioCommand:
    file_name: str
    content: bytes
    content_type: str | None = None


@dataclass(frozen=True)
class UploadedAudioDTO:
    file_name: str
    content_type: str | None
    size_bytes: int
    storage_url: str
    stored_file_name: str
    uploaded_at: datetime
