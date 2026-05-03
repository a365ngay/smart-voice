from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.segment import Segment, normalize_language
from src.domain.repositories.segment_repository import SegmentRepository
from src.infrastructure.persistence.models.segment_model import SegmentModel


class SQLAlchemySegmentRepository(SegmentRepository):
    FILTER_FIELDS = {
        "segment_id": SegmentModel.segment_id,
        "task_id": SegmentModel.task_id,
        "speaker_label": SegmentModel.speaker_label,
        "lang": SegmentModel.lang,
        "is_valid": SegmentModel.is_valid,
        "has_single_speaker": SegmentModel.has_single_speaker,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, segment: Segment) -> Segment:
        with self._session_factory() as session:
            existing = session.get(SegmentModel, segment.segment_id)
            if existing is None:
                model = SegmentModel.from_entity(segment)
                session.add(model)
            else:
                existing.update_from_entity(segment)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, segment_id: str) -> Segment | None:
        with self._session_factory() as session:
            model = session.get(SegmentModel, segment_id)
            return None if model is None else model.to_entity()

    async def find_by_task_id(self, task_id: str) -> Sequence[Segment]:
        statement = (
            select(SegmentModel)
            .where(SegmentModel.task_id == task_id.strip())
            .order_by(SegmentModel.created_at.asc(), SegmentModel.segment_id.asc())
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
    ) -> Sequence[Segment]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[SegmentModel]] = select(SegmentModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(SegmentModel.created_at.asc(), SegmentModel.segment_id.asc())

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, segment_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(SegmentModel, segment_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    def _apply_filters(
        self,
        statement: Select[tuple[SegmentModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[SegmentModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported segment filter: {field_name}")

            if field_name == "lang":
                value = normalize_language(value)
            elif field_name in {"segment_id", "task_id", "speaker_label"}:
                value = value.strip()
            elif field_name in {"is_valid", "has_single_speaker"}:
                value = bool(value)

            statement = statement.where(column == value)

        return statement
