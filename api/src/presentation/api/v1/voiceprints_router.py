from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query

from src.application.dto import ListVoiceprintsQuery
from src.application.use_cases.voiceprints import GetVoiceprintUseCase, ListVoiceprintsUseCase
from src.domain.repositories.voiceprint_repository import VoiceprintRepository
from src.presentation.dependencies import get_voiceprint_repository
from src.presentation.schemas import VoiceprintListResponse, VoiceprintResponse

router = APIRouter()


@router.post("/enroll")
async def enroll_voiceprint() -> None:
    raise HTTPException(status_code=501, detail="Enroll voiceprint use case is not implemented yet")


@router.post("/verify")
async def verify_voiceprint() -> None:
    raise HTTPException(status_code=501, detail="Verify voiceprint use case is not implemented yet")


@router.post("/identify")
async def identify_voiceprint() -> None:
    raise HTTPException(status_code=501, detail="Identify voiceprint use case is not implemented yet")


@router.get("", response_model=VoiceprintListResponse)
async def list_voiceprints(
    voiceprint_id: str | None = None,
    user_id: str | None = None,
    phone: str | None = None,
    status: str | None = None,
    source_task_id: str | None = None,
    limit: int | None = Query(default=None, ge=0),
    offset: int = Query(default=0, ge=0),
    voiceprint_repository: VoiceprintRepository = Depends(get_voiceprint_repository),
) -> VoiceprintListResponse:
    use_case = ListVoiceprintsUseCase(voiceprint_repository)
    try:
        voiceprints = await use_case.execute(
            ListVoiceprintsQuery(
                voiceprint_id=voiceprint_id,
                user_id=user_id,
                phone=phone,
                status=status,
                source_task_id=source_task_id,
                limit=limit,
                offset=offset,
            )
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    items = [VoiceprintResponse.from_dto(voiceprint) for voiceprint in voiceprints]
    return VoiceprintListResponse(items=items, total=len(items), limit=limit, offset=offset)


@router.get("/{voiceprint_id}", response_model=VoiceprintResponse)
async def get_voiceprint(
    voiceprint_id: str,
    voiceprint_repository: VoiceprintRepository = Depends(get_voiceprint_repository),
) -> VoiceprintResponse:
    use_case = GetVoiceprintUseCase(voiceprint_repository)
    voiceprint = await use_case.execute(voiceprint_id)
    if voiceprint is None:
        raise HTTPException(status_code=404, detail=f"Voiceprint not found: {voiceprint_id}")
    return VoiceprintResponse.from_dto(voiceprint)


@router.delete("/{voiceprint_id}")
async def delete_voiceprint(voiceprint_id: str) -> None:
    raise HTTPException(
        status_code=501,
        detail=f"Delete voiceprint use case is not implemented yet: {voiceprint_id}",
    )
