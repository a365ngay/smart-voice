from __future__ import annotations

from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.domain.entities.user import User
from src.infrastructure.persistence.models.user_model import UserModel
from src.infrastructure.persistence.repositories import SQLAlchemyUserRepository
from src.infrastructure.persistence.session import Base


def make_user(
    *,
    user_id: str,
    created_at: datetime,
    phone: str = "0971234567",
    full_name: str | None = "Nguyen Van A",
    is_active: bool = True,
    updated_at: datetime | None = None,
) -> User:
    return User(
        user_id=user_id,
        phone=phone,
        full_name=full_name,
        is_active=is_active,
        created_at=created_at,
        updated_at=updated_at,
    )


def build_repository() -> SQLAlchemyUserRepository:
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine, tables=[UserModel.__table__])
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return SQLAlchemyUserRepository(session_factory)


@pytest.mark.asyncio
async def test_save_persists_new_user() -> None:
    repository = build_repository()
    user = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(user)
    persisted = await repository.find_by_id("user_001")

    assert saved == user
    assert persisted == user


@pytest.mark.asyncio
async def test_save_updates_existing_user() -> None:
    repository = build_repository()
    original = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(original)

    updated = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="+84 971 234 567",
        full_name=None,
        is_active=False,
        updated_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
    )

    saved = await repository.save(updated)

    assert saved == updated
    assert await repository.find_by_id("user_001") == updated


@pytest.mark.asyncio
async def test_find_by_id_returns_none_for_missing_user() -> None:
    repository = build_repository()

    assert await repository.find_by_id("missing") is None


@pytest.mark.asyncio
async def test_find_by_phone_uses_normalized_phone() -> None:
    repository = build_repository()
    user = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="+84971234567",
    )
    await repository.save(user)

    found = await repository.find_by_phone("+84 971 234 567")

    assert found == user


@pytest.mark.asyncio
async def test_find_all_returns_users_with_filters_limit_and_offset() -> None:
    repository = build_repository()
    first = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        full_name="Nguyen Van A",
        is_active=True,
    )
    second = make_user(
        user_id="user_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        phone="+84981234567",
        full_name="Tran Thi B",
        is_active=False,
    )
    third = make_user(
        user_id="user_003",
        created_at=datetime(2026, 5, 1, 3, 0, 0, tzinfo=timezone.utc),
        phone="0981111222",
        full_name="Tran Thi B",
        is_active=False,
    )

    for user in (first, second, third):
        await repository.save(user)

    all_users = await repository.find_all()
    filtered = await repository.find_all(filters={"full_name": "Tran Thi B", "is_active": False})
    paged = await repository.find_all(limit=1, offset=1)

    assert list(all_users) == [first, second, third]
    assert list(filtered) == [second, third]
    assert list(paged) == [second]


@pytest.mark.asyncio
async def test_find_all_supports_phone_filter_with_normalization() -> None:
    repository = build_repository()
    first = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
        phone="+84971234567",
    )
    second = make_user(
        user_id="user_002",
        created_at=datetime(2026, 5, 1, 2, 0, 0, tzinfo=timezone.utc),
        phone="0987654321",
    )

    await repository.save(first)
    await repository.save(second)

    filtered = await repository.find_all(filters={"phone": "+84 971 234 567"})

    assert list(filtered) == [first]


@pytest.mark.asyncio
async def test_find_all_rejects_unsupported_filter() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="Unsupported user filter: unknown"):
        await repository.find_all(filters={"unknown": "value"})


@pytest.mark.asyncio
async def test_find_all_rejects_negative_limit_and_offset() -> None:
    repository = build_repository()

    with pytest.raises(ValueError, match="limit must be greater than or equal to 0"):
        await repository.find_all(limit=-1)

    with pytest.raises(ValueError, match="offset must be greater than or equal to 0"):
        await repository.find_all(offset=-1)


@pytest.mark.asyncio
async def test_delete_removes_user_and_reports_missing_rows() -> None:
    repository = build_repository()
    user = make_user(
        user_id="user_001",
        created_at=datetime(2026, 5, 1, 1, 0, 0, tzinfo=timezone.utc),
    )
    await repository.save(user)

    deleted = await repository.delete("user_001")
    deleted_missing = await repository.delete("user_001")

    assert deleted is True
    assert deleted_missing is False
    assert await repository.find_by_id("user_001") is None
