from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from src.application.dto import UploadAudioCommand
from src.application.interfaces import StorageService
from src.application.use_cases.audio import UploadAudioUseCase
from src.infrastructure.config.settings import Settings
from src.presentation.dependencies import (
    get_app_settings,
    get_storage_service,
)
from src.presentation.schemas import UploadAudioResponse

router = APIRouter()


@router.post("/upload", response_model=UploadAudioResponse, status_code=status.HTTP_201_CREATED)
async def upload_audio(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_app_settings),
    storage_service: StorageService = Depends(get_storage_service),
) -> UploadAudioResponse:
    use_case = UploadAudioUseCase(
        storage_service,
        allowed_formats=settings.allowed_audio_formats,
        max_upload_size=settings.max_upload_size,
    )
    try:
        content = await file.read()
        uploaded = await use_case.execute(
            UploadAudioCommand(
                file_name=file.filename or "",
                content=content,
                content_type=file.content_type,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await file.close()

    return UploadAudioResponse.from_dto(uploaded)
