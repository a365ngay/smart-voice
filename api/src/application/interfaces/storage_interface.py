from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from typing import NamedTuple


class UploadedFileResult(NamedTuple):
    storage_url: str
    stored_file_name: str
    uploaded_at: datetime


class StorageService(ABC):
    @abstractmethod
    async def upload_file(
        self,
        *,
        file_name: str,
        content: bytes,
        content_type: str | None = None,
    ) -> UploadedFileResult:
        raise NotImplementedError
