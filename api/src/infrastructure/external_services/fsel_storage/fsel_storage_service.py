from __future__ import annotations

from datetime import datetime, timezone
from pathlib import PurePosixPath

import httpx

from src.application.interfaces.storage_interface import StorageService, UploadedFileResult
from src.infrastructure.config.settings import Settings
from src.infrastructure.external_services.fsel_storage.fsel_client import build_upload_endpoint


class FselStorageService(StorageService):
    def __init__(
        self,
        settings: Settings,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self._settings = settings
        self._client = client

    async def upload_file(
        self,
        *,
        file_name: str,
        content: bytes,
        content_type: str | None = None,
    ) -> UploadedFileResult:
        endpoint = build_upload_endpoint(self._settings)
        headers: dict[str, str] = {}
        if self._settings.fsel_api_key:
            headers["x-api-key"] = self._settings.fsel_api_key

        files = {
            "file": (
                file_name,
                content,
                content_type or "application/octet-stream",
            )
        }

        if self._client is not None:
            response = await self._client.post(
                endpoint.url,
                params=endpoint.query_params,
                headers=headers,
                files=files,
            )
        else:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    endpoint.url,
                    params=endpoint.query_params,
                    headers=headers,
                    files=files,
                )

        response.raise_for_status()
        payload = response.json()
        if not payload.get("isOK"):
            raise ValueError("FSEL upload failed")

        storage_url = str(payload.get("result") or "").strip()
        if not storage_url:
            raise ValueError("FSEL upload did not return a storage URL")

        stored_file_name = PurePosixPath(storage_url).name or file_name
        return UploadedFileResult(
            storage_url=storage_url,
            stored_file_name=stored_file_name,
            uploaded_at=datetime.now(timezone.utc),
        )
