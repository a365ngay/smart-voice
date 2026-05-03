from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.performance_log import PerformanceLog, ProcessingDevice
from src.domain.repositories.performance_log_repository import PerformanceLogRepository
from src.infrastructure.persistence.models.performance_log_model import PerformanceLogModel


class SQLAlchemyPerformanceLogRepository(PerformanceLogRepository):
    FILTER_FIELDS = {
        "performance_log_id": PerformanceLogModel.performance_log_id,
        "task_id": PerformanceLogModel.task_id,
        "device": PerformanceLogModel.device,
        "model_name": PerformanceLogModel.model_name,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, performance_log: PerformanceLog) -> PerformanceLog:
        if performance_log.performance_log_id is None:
            raise ValueError("performance_log_id is required for persistence")

        with self._session_factory() as session:
            existing = session.get(PerformanceLogModel, performance_log.performance_log_id)
            if existing is None:
                model = PerformanceLogModel.from_entity(performance_log)
                session.add(model)
            else:
                existing.update_from_entity(performance_log)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, performance_log_id: str) -> PerformanceLog | None:
        with self._session_factory() as session:
            model = session.get(PerformanceLogModel, performance_log_id)
            return None if model is None else model.to_entity()

    async def find_by_task_id(self, task_id: str) -> Sequence[PerformanceLog]:
        statement = (
            select(PerformanceLogModel)
            .where(PerformanceLogModel.task_id == task_id.strip())
            .order_by(PerformanceLogModel.created_at.asc(), PerformanceLogModel.performance_log_id.asc())
        )

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[PerformanceLog]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[PerformanceLogModel]] = select(PerformanceLogModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(
            PerformanceLogModel.created_at.asc(),
            PerformanceLogModel.performance_log_id.asc(),
        )

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, performance_log_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(PerformanceLogModel, performance_log_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    def _apply_filters(
        self,
        statement: Select[tuple[PerformanceLogModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[PerformanceLogModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported performance log filter: {field_name}")

            if field_name == "device":
                value = ProcessingDevice.from_value(value).value
            elif field_name in {"performance_log_id", "task_id"}:
                value = value.strip()
            elif field_name == "model_name" and value is not None:
                value = value.strip()

            statement = statement.where(column == value)

        return statement
