from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.task_log import TaskLog
from src.domain.repositories.task_log_repository import TaskLogRepository
from src.domain.value_objects.task_log_level import TaskLogLevel
from src.infrastructure.persistence.models.task_log_model import TaskLogModel


class SQLAlchemyTaskLogRepository(TaskLogRepository):
    FILTER_FIELDS = {
        "task_log_id": TaskLogModel.task_log_id,
        "task_id": TaskLogModel.task_id,
        "level": TaskLogModel.level,
        "module": TaskLogModel.module,
        "progress": TaskLogModel.progress,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, task_log: TaskLog) -> TaskLog:
        if task_log.task_log_id is None:
            raise ValueError("task_log_id is required for persistence")

        with self._session_factory() as session:
            existing = session.get(TaskLogModel, task_log.task_log_id)
            if existing is None:
                model = TaskLogModel.from_entity(task_log)
                session.add(model)
            else:
                existing.update_from_entity(task_log)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, task_log_id: str) -> TaskLog | None:
        with self._session_factory() as session:
            model = session.get(TaskLogModel, task_log_id)
            return None if model is None else model.to_entity()

    async def find_by_task_id(
        self,
        task_id: str,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[TaskLog]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[TaskLogModel]] = (
            select(TaskLogModel)
            .where(TaskLogModel.task_id == task_id.strip())
            .order_by(TaskLogModel.created_at.asc(), TaskLogModel.task_log_id.asc())
        )

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[TaskLog]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[TaskLogModel]] = select(TaskLogModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(TaskLogModel.created_at.asc(), TaskLogModel.task_log_id.asc())

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, task_log_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(TaskLogModel, task_log_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    async def delete_by_task_id(self, task_id: str) -> int:
        with self._session_factory() as session:
            result = session.execute(
                delete(TaskLogModel).where(TaskLogModel.task_id == task_id.strip())
            )
            session.commit()
            return int(result.rowcount or 0)

    def _apply_filters(
        self,
        statement: Select[tuple[TaskLogModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[TaskLogModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported task log filter: {field_name}")

            if field_name == "level":
                value = TaskLogLevel.from_value(value).value
            elif field_name in {"task_log_id", "task_id", "module"}:
                value = value.strip()

            statement = statement.where(column == value)

        return statement
