from __future__ import annotations

from fastapi import APIRouter

from src.infrastructure.ai.device import get_device_info
from src.infrastructure.config.settings import get_settings
from src.infrastructure.external_services.fsel_storage.fsel_client import build_upload_endpoint
from src.infrastructure.external_services.rabbitmq.rabbitmq_client import parse_rabbitmq_url

router = APIRouter()


@router.get("/health")
async def health_check() -> dict:
    settings = get_settings()
    device = get_device_info(settings)
    rabbitmq = parse_rabbitmq_url(settings.rabbitmq_url)
    fsel = build_upload_endpoint(settings)
    return {
        "status": "ok",
        "service": settings.app_name,
        "version": settings.app_version,
        "device": {
            "selected": device.selected,
            "cuda_available": device.cuda_available,
            "reason": device.reason,
        },
        "database": {"configured": bool(settings.database_url)},
        "rabbitmq": {
            "configured": bool(settings.rabbitmq_url),
            "host": rabbitmq.host,
            "vhost": rabbitmq.vhost,
        },
        "storage": {"configured": bool(fsel.url), "upload_url": fsel.url},
    }
