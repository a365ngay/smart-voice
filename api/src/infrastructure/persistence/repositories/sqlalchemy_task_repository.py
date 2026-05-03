from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.task import Task
from src.domain.repositories.task_repository import TaskRepository
from src.domain.value_objects.processing_mode import ProcessingMode
from src.domain.value_objects.task_status import TaskStatus
from src.infrastructure.persistence.models.task_model import TaskModel


class SQLAlchemyTaskRepository(TaskRepository):
    FILTER_FIELDS = {
        "task_id": TaskModel.task_id,
        "file_name": TaskModel.file_name,
        "mode": TaskModel.mode,
        "phone": TaskModel.phone,
        "status": TaskModel.status,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, task: Task) -> Task:
        with self._session_factory() as session:
            existing = session.get(TaskModel, task.task_id)
            if existing is None:
                model = TaskModel.from_entity(task)
                session.add(model)
            else:
                existing.update_from_entity(task)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, task_id: str) -> Task | None:
        with self._session_factory() as session:
            model = session.get(TaskModel, task_id)
            return None if model is None else model.to_entity()

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[Task]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[TaskModel]] = select(TaskModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(TaskModel.created_at.asc(), TaskModel.task_id.asc())

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, task_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(TaskModel, task_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    def _apply_filters(
        self,
        statement: Select[tuple[TaskModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[TaskModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported task filter: {field_name}")

            if field_name == "mode":
                value = ProcessingMode.from_value(value).value
            elif field_name == "status":
                value = TaskStatus.from_value(value).value

            statement = statement.where(column == value)

        return statement
