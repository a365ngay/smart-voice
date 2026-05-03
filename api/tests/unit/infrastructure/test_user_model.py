from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine, inspect
from sqlalchemy.orm import sessionmaker

from src.domain.entities.user import User
from src.infrastructure.persistence.models import UserModel
from src.infrastructure.persistence.session import Base


def make_user(is_active: bool = True) -> User:
    return User(
        user_id="user_001",
        phone="0971234567",
        full_name="Nguyen Van A",
        is_active=is_active,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 3, 3, tzinfo=timezone.utc),
    )


def test_user_model_table_metadata() -> None:
    table = UserModel.__table__

    assert table.name == "users"
    assert set(table.columns.keys()) == {
        "user_id",
        "phone",
        "full_name",
        "is_active",
        "created_at",
        "updated_at",
    }
    assert table.c.user_id.primary_key
    assert not table.c.phone.nullable
    assert table.c.phone.unique
    assert not table.c.is_active.nullable
    assert not table.c.created_at.nullable


def test_user_model_from_entity_maps_all_fields() -> None:
    user = make_user()

    model = UserModel.from_entity(user)

    assert model.user_id == "user_001"
    assert model.phone == "0971234567"
    assert model.full_name == "Nguyen Van A"
    assert model.is_active is True
    assert model.created_at == user.created_at
    assert model.updated_at == user.updated_at


def test_user_model_to_entity_maps_all_fields() -> None:
    model = UserModel(
        user_id="user_001",
        phone="0971234567",
        full_name="Nguyen Van A",
        is_active=True,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 1, 3, 3, tzinfo=timezone.utc),
    )

    user = model.to_entity()

    assert user == make_user()


def test_user_model_round_trip_preserves_domain_entity() -> None:
    user = make_user(is_active=False)

    model = UserModel.from_entity(user)
    restored = model.to_entity()

    assert restored == user
    assert not restored.is_active


def test_user_model_update_from_entity_updates_mutable_fields() -> None:
    model = UserModel.from_entity(make_user())
    updated_user = User(
        user_id="user_001",
        phone="+84971234567",
        full_name=None,
        is_active=False,
        created_at=datetime(2026, 5, 1, 1, 2, 3, tzinfo=timezone.utc),
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
    )

    model.update_from_entity(updated_user)

    assert model.user_id == "user_001"
    assert model.phone == "+84971234567"
    assert model.full_name is None
    assert model.is_active is False
    assert model.updated_at == updated_user.updated_at


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("user_id", " ", "user_id is required"),
        ("phone", " ", "phone is required"),
        ("phone", "abc", "phone must contain only digits"),
    ],
)
def test_user_model_to_entity_reuses_domain_validation(
    field: str,
    value: str,
    message: str,
) -> None:
    model = UserModel.from_entity(make_user())
    setattr(model, field, value)

    with pytest.raises(ValueError, match=message):
        model.to_entity()


def test_user_model_can_create_sqlite_table_and_persist_row() -> None:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[UserModel.__table__])
    session_factory = sessionmaker(bind=engine)

    inspector = inspect(engine)
    assert "users" in inspector.get_table_names()

    with session_factory() as session:
        session.add(UserModel.from_entity(make_user()))
        session.commit()

        persisted = session.get(UserModel, "user_001")

    assert persisted is not None
    assert persisted.to_entity() == make_user()
