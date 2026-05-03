from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

from src.infrastructure.persistence.models.task_model import TaskModel
from src.infrastructure.persistence.repositories import SQLAlchemyTaskRepository
from src.infrastructure.persistence.session import Base
from src.main import create_app
from src.presentation.dependencies import get_task_repository


def test_health_endpoint_returns_foundation_status() -> None:
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "Smart-Voice API"
    assert payload["device"]["selected"] in {"cpu", "cuda"}


def test_not_implemented_routes_are_registered() -> None:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine, tables=[TaskModel.__table__])
    repository = SQLAlchemyTaskRepository(
        sessionmaker(bind=engine, autoflush=False, autocommit=False)
    )
    app = create_app()
    app.dependency_overrides[get_task_repository] = lambda: repository
    client = TestClient(app)

    response = client.get("/api/v1/tasks")

    assert response.status_code == 200
    assert response.json() == {
        "items": [],
        "limit": None,
        "offset": 0,
        "total": 0,
    }
    app.dependency_overrides.clear()
