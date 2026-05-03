from __future__ import annotations

from collections.abc import Generator

from src.application.interfaces import StorageService
from src.infrastructure.config.settings import Settings, get_settings
from src.infrastructure.external_services.fsel_storage import FselStorageService
from src.infrastructure.persistence.repositories import (
    SQLAlchemyPerformanceLogRepository,
    SQLAlchemyTaskRepository,
    SQLAlchemyVoiceprintRepository,
)
from src.infrastructure.persistence.session import build_session_factory


def get_app_settings() -> Settings:
    return get_settings()


def get_db_session() -> Generator:
    session_factory = build_session_factory()
    session = session_factory()
    try:
        yield session
    finally:
        session.close()


def get_task_repository() -> SQLAlchemyTaskRepository:
    return SQLAlchemyTaskRepository(build_session_factory())


def get_performance_log_repository() -> SQLAlchemyPerformanceLogRepository:
    return SQLAlchemyPerformanceLogRepository(build_session_factory())


def get_voiceprint_repository() -> SQLAlchemyVoiceprintRepository:
    return SQLAlchemyVoiceprintRepository(build_session_factory())


def get_storage_service() -> StorageService:
    return FselStorageService(get_settings())
