from __future__ import annotations

from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from src.domain.entities.voiceprint import Voiceprint
from src.domain.value_objects.voiceprint_status import VoiceprintStatus
from src.infrastructure.persistence.models.voiceprint_model import VoiceprintModel
from src.infrastructure.persistence.repositories import SQLAlchemyVoiceprintRepository
from src.infrastructure.persistence.session import Base
from src.main import create_app
from src.presentation.dependencies import get_voiceprint_repository


def make_voiceprint(
    *,
    voiceprint_id: str,
    user_id: str = "user-001",
    phone: str = "0971234567",
    status: VoiceprintStatus | str = VoiceprintStatus.PENDING,
    created_at: datetime | None = None,
    source_task_id: str | None = None,
) -> Voiceprint:
    normalized_status = VoiceprintStatus.from_value(status)
    base_time = created_at or datetime(2026, 5, 1, tzinfo=timezone.utc)
    if normalized_status == VoiceprintStatus.ENROLLED:
        return Voiceprint(
            voiceprint_id=voiceprint_id,
            user_id=user_id,
            phone=phone,
            status=normalized_status,
            embedding=(0.1, 0.2, 0.3),
            model_name="speechbrain/spkrec-ecapa-voxceleb",
            model_version="2026.05",
            source_task_id=source_task_id or "task-001",
            source_segment_ids=("segment-001", "segment-002"),
            enrolled_at=base_time,
            created_at=base_time,
            updated_at=base_time,
        )
    return Voiceprint(
        voiceprint_id=voiceprint_id,
        user_id=user_id,
        phone=phone,
        status=normalized_status,
        created_at=base_time,
        source_task_id=source_task_id,
    )


def build_client() -> tuple[TestClient, SQLAlchemyVoiceprintRepository, FastAPI]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine, tables=[VoiceprintModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    repository = SQLAlchemyVoiceprintRepository(session_factory)
    app = create_app()
    app.dependency_overrides[get_voiceprint_repository] = lambda: repository
    return TestClient(app), repository, app


def test_list_voiceprints_route_supports_filters_and_pagination() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_voiceprint(
                voiceprint_id="voiceprint-001",
                user_id="user-001",
                phone="0971234567",
                status=VoiceprintStatus.PENDING,
                created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
            )
        )
    )
    asyncio.run(
        repository.save(
            make_voiceprint(
                voiceprint_id="voiceprint-002",
                user_id="user-002",
                phone="0971234568",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
                source_task_id="task-123",
            )
        )
    )
    asyncio.run(
        repository.save(
            make_voiceprint(
                voiceprint_id="voiceprint-003",
                user_id="user-003",
                phone="0971234569",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
                source_task_id="task-123",
            )
        )
    )

    response = client.get(
        "/api/v1/voiceprints",
        params={"status": "enrolled", "source_task_id": "task-123", "limit": 1, "offset": 1},
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["voiceprint_id"] == "voiceprint-003"
    assert payload["items"][0]["embedding_dimension"] == 3
    assert payload["items"][0]["can_verify"] is True

    app.dependency_overrides.clear()


def test_list_voiceprints_route_supports_phone_normalization() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_voiceprint(
                voiceprint_id="voiceprint-001",
                phone="+84971234567",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
            )
        )
    )

    response = client.get("/api/v1/voiceprints", params={"phone": "+84 971 234 567"})

    assert response.status_code == 200
    payload = response.json()
    assert payload["total"] == 1
    assert payload["items"][0]["phone"] == "+84971234567"

    app.dependency_overrides.clear()


def test_list_voiceprints_route_rejects_invalid_status_filter() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/voiceprints", params={"status": "unknown"})

    assert response.status_code == 400
    assert response.json()["detail"] == "Unknown voiceprint status: unknown"

    app.dependency_overrides.clear()


def test_get_voiceprint_route_returns_detail_response() -> None:
    client, repository, app = build_client()
    import asyncio

    asyncio.run(
        repository.save(
            make_voiceprint(
                voiceprint_id="voiceprint-001",
                user_id="user-001",
                phone="0971234567",
                status=VoiceprintStatus.ENROLLED,
                created_at=datetime(2026, 5, 1, tzinfo=timezone.utc),
                source_task_id="task-001",
            )
        )
    )

    response = client.get("/api/v1/voiceprints/voiceprint-001")

    assert response.status_code == 200
    payload = response.json()
    assert payload["voiceprint_id"] == "voiceprint-001"
    assert payload["status"] == "Enrolled"
    assert payload["model_identity"] == "speechbrain/spkrec-ecapa-voxceleb:2026.05"
    assert payload["embedding_dimension"] == 3
    assert payload["can_verify"] is True

    app.dependency_overrides.clear()


def test_get_voiceprint_route_returns_not_found_for_missing_voiceprint() -> None:
    client, _, app = build_client()

    response = client.get("/api/v1/voiceprints/missing-voiceprint")

    assert response.status_code == 404
    assert response.json()["detail"] == "Voiceprint not found: missing-voiceprint"

    app.dependency_overrides.clear()
