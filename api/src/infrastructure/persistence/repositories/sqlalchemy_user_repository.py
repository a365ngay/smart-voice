from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any

from sqlalchemy import Select, select
from sqlalchemy.orm import Session, sessionmaker

from src.domain.entities.user import User, normalize_phone
from src.domain.repositories.user_repository import UserRepository
from src.infrastructure.persistence.models.user_model import UserModel


class SQLAlchemyUserRepository(UserRepository):
    FILTER_FIELDS = {
        "user_id": UserModel.user_id,
        "phone": UserModel.phone,
        "full_name": UserModel.full_name,
        "is_active": UserModel.is_active,
    }

    def __init__(self, session_factory: sessionmaker[Session]) -> None:
        self._session_factory = session_factory

    async def save(self, user: User) -> User:
        with self._session_factory() as session:
            existing = session.get(UserModel, user.user_id)
            if existing is None:
                model = UserModel.from_entity(user)
                session.add(model)
            else:
                existing.update_from_entity(user)
                model = existing

            session.commit()
            session.refresh(model)
            return model.to_entity()

    async def find_by_id(self, user_id: str) -> User | None:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)
            return None if model is None else model.to_entity()

    async def find_by_phone(self, phone: str) -> User | None:
        normalized_phone = normalize_phone(phone)
        statement = select(UserModel).where(UserModel.phone == normalized_phone)

        with self._session_factory() as session:
            model = session.scalars(statement).first()
            return None if model is None else model.to_entity()

    async def find_all(
        self,
        filters: Mapping[str, Any] | None = None,
        *,
        limit: int | None = None,
        offset: int = 0,
    ) -> Sequence[User]:
        if limit is not None and limit < 0:
            raise ValueError("limit must be greater than or equal to 0")
        if offset < 0:
            raise ValueError("offset must be greater than or equal to 0")

        statement: Select[tuple[UserModel]] = select(UserModel)
        statement = self._apply_filters(statement, filters)
        statement = statement.order_by(UserModel.created_at.asc(), UserModel.user_id.asc())

        if offset:
            statement = statement.offset(offset)
        if limit is not None:
            statement = statement.limit(limit)

        with self._session_factory() as session:
            models = session.scalars(statement).all()
            return [model.to_entity() for model in models]

    async def delete(self, user_id: str) -> bool:
        with self._session_factory() as session:
            model = session.get(UserModel, user_id)
            if model is None:
                return False

            session.delete(model)
            session.commit()
            return True

    def _apply_filters(
        self,
        statement: Select[tuple[UserModel]],
        filters: Mapping[str, Any] | None,
    ) -> Select[tuple[UserModel]]:
        if not filters:
            return statement

        for field_name, value in filters.items():
            column = self.FILTER_FIELDS.get(field_name)
            if column is None:
                raise ValueError(f"Unsupported user filter: {field_name}")

            if field_name == "phone":
                value = normalize_phone(value)
            elif field_name == "is_active":
                value = bool(value)

            statement = statement.where(column == value)

        return statement
