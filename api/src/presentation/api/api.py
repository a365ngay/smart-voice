from __future__ import annotations

from fastapi import APIRouter

from src.presentation.api.v1 import (
    audio_router,
    health_router,
    performance_router,
    tasks_router,
    voiceprints_router,
    websocket_router,
)

api_router = APIRouter()
api_router.include_router(health_router.router, tags=["health"])
api_router.include_router(audio_router.router, prefix="/audio", tags=["audio"])
api_router.include_router(tasks_router.router, prefix="/tasks", tags=["tasks"])
api_router.include_router(voiceprints_router.router, prefix="/voiceprints", tags=["voiceprints"])
api_router.include_router(performance_router.router, prefix="/performance", tags=["performance"])
api_router.include_router(websocket_router.router, prefix="/ws", tags=["websocket"])
