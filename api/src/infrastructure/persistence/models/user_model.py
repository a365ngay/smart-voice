from __future__ import annotations

from datetime import datetime

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column

from src.domain.entities.user import User
from src.infrastructure.persistence.models.datetime_utils import ensure_timezone
from src.infrastructure.persistence.session import Base


class UserModel(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, unique=True, index=True)
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def to_entity(self) -> User:
        return User(
            user_id=self.user_id,
            phone=self.phone,
            full_name=self.full_name,
            is_active=self.is_active,
            created_at=ensure_timezone(self.created_at),
            updated_at=ensure_timezone(self.updated_at),
        )

    @classmethod
    def from_entity(cls, user: User) -> "UserModel":
        return cls(
            user_id=user.user_id,
            phone=user.phone,
            full_name=user.full_name,
            is_active=user.is_active,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )

    def update_from_entity(self, user: User) -> None:
        self.phone = user.phone
        self.full_name = user.full_name
        self.is_active = user.is_active
        self.created_at = user.created_at
        self.updated_at = user.updated_at
