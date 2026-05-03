from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import urljoin

from src.infrastructure.config.settings import Settings


@dataclass(frozen=True)
class FselUploadEndpoint:
    url: str
    query_params: dict[str, str]


def build_upload_endpoint(settings: Settings) -> FselUploadEndpoint:
    return FselUploadEndpoint(
        url=urljoin(settings.fsel_api_url.rstrip("/") + "/", settings.fsel_upload_path.lstrip("/")),
        query_params={
            "isResize": "false",
            "isValidEmpty": "false",
            "isAddSuffix": "true",
        },
    )
