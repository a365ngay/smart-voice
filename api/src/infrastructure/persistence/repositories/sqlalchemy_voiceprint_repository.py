from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.user import normalize_phone
from src.domain.entities.voiceprint import Voiceprint
from src.domain.repositories.voiceprint_repository import VoiceprintRepository
from src.domain.value_objects.voiceprint_status import VoiceprintStatus
from src.infrastructure.persistence.models.voiceprint_model import VoiceprintModel


class SQLAlchemyVoiceprintRepository(VoiceprintRepository):
    FILTER_FIELDS = {
        "voiceprint_id": VoiceprintModel.voiceprint_id,
        "user_id": VoiceprintModel.user_id,
        "phone": VoiceprintModel.phone,
        "status": VoiceprintModel.status,
        "source_task_id": VoiceprintModel.source_task_id,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, voiceprint: Voiceprint) -> Voiceprint:
        with self._session_factory() as session:
            existing = session.get(VoiceprintModel, voiceprint.voiceprint_id)
            if existing is None:
                model = VoiceprintModel.from_entity(voiceprint)
                session.add(model)
            else:
                existing.update_from_entity(voiceprint)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, voiceprint_id: str) -> Voiceprint | None:
        with self._session_factory() as session:
            model = session.get(VoiceprintModel, voiceprint_id)
            return None if model is None else model.to_entity()

    async def find_by_user_id(self, user_id: str) -> Sequence[Voiceprint]:
        statement = (
            select(VoiceprintModel)
            .where(VoiceprintModel.user_id == user_id.strip())
            .order_by(VoiceprintModel.created_at.asc(), VoiceprintModel.voiceprint_id.asc())
        )

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def find_by_phone(self, phone: str) -> Sequence[Voiceprint]:
        normalized_phone = normalize_phone(phone)
        statement = (
            select(VoiceprintModel)
            .where(VoiceprintModel.phone == normalized_phone)
            .order_by(VoiceprintModel.created_at.asc(), VoiceprintModel.voiceprint_id.asc())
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
    ) -> Sequence[Voiceprint]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[VoiceprintModel]] = select(VoiceprintModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(VoiceprintModel.created_at.asc(), VoiceprintModel.voiceprint_id.asc())

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, voiceprint_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(VoiceprintModel, voiceprint_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    def _apply_filters(
        self,
        statement: Select[tuple[VoiceprintModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[VoiceprintModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported voiceprint filter: {field_name}")

            if field_name == "phone":
                value = normalize_phone(value)
            elif field_name == "status":
                value = VoiceprintStatus.from_value(value).value
            elif field_name == "user_id":
                value = value.strip()
            elif field_name == "voiceprint_id":
                value = value.strip()
            elif field_name == "source_task_id" and value is not None:
                value = value.strip()

            statement = statement.where(column == value)

        return statement
