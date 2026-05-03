from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.domain.entities.user import User, normalize_phone


def make_user() -> User:
    return User(
        user_id="user_001",
        phone=" 097-123-4567 ",
        full_name=" Nguyen   Van   A ",
        created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
    )


def test_user_normalizes_identity_fields() -> None:
    user = make_user()

    assert user.user_id == "user_001"
    assert user.phone == "0971234567"
    assert user.full_name == "Nguyen Van A"
    assert user.display_name() == "Nguyen Van A"
    assert user.is_active


def test_display_name_falls_back_to_phone() -> None:
    user = User(
        user_id="user_001",
        phone="0971234567",
        full_name=" ",
        created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
    )

    assert user.full_name is None
    assert user.display_name() == "0971234567"


@pytest.mark.parametrize(
    ("raw_phone", "expected"),
    [
        ("097 123 4567", "0971234567"),
        ("097-123-4567", "0971234567"),
        ("(097) 123.4567", "0971234567"),
        ("+84 97 123 4567", "+84971234567"),
    ],
)
def test_normalize_phone(raw_phone: str, expected: str) -> None:
    assert normalize_phone(raw_phone) == expected


@pytest.mark.parametrize(
    ("raw_phone", "message"),
    [
        (" ", "phone is required"),
        ("09712abc", "phone must contain only digits"),
        ("1234567", "phone must contain between 8 and 15 digits"),
        ("1234567890123456", "phone must contain between 8 and 15 digits"),
    ],
)
def test_normalize_phone_rejects_invalid_values(raw_phone: str, message: str) -> None:
    with pytest.raises(ValueError, match=message):
        normalize_phone(raw_phone)


def test_matches_phone_uses_normalized_value() -> None:
    user = make_user()

    assert user.matches_phone("097 123 4567")
    assert not user.matches_phone("0971234568")


def test_change_phone_updates_value_and_timestamp() -> None:
    user = make_user()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    user.change_phone("+84 97 123 4567", now=now)

    assert user.phone == "+84971234567"
    assert user.updated_at == now


def test_change_phone_noops_when_value_is_same() -> None:
    user = make_user()

    user.change_phone("0971234567")

    assert user.phone == "0971234567"
    assert user.updated_at is None


def test_update_full_name_updates_value_and_timestamp() -> None:
    user = make_user()
    now = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)

    user.update_full_name(" Tran   Thi   B ", now=now)

    assert user.full_name == "Tran Thi B"
    assert user.updated_at == now


def test_update_full_name_can_clear_name() -> None:
    user = make_user()

    user.update_full_name(" ")

    assert user.full_name is None


def test_activate_and_deactivate_update_state() -> None:
    user = make_user()
    disabled_at = datetime(2026, 4, 30, 1, 2, 3, tzinfo=timezone.utc)
    enabled_at = datetime(2026, 4, 30, 1, 3, 3, tzinfo=timezone.utc)

    user.deactivate(now=disabled_at)
    assert not user.is_active
    assert user.updated_at == disabled_at

    user.activate(now=enabled_at)
    assert user.is_active
    assert user.updated_at == enabled_at


def test_user_requires_user_id() -> None:
    with pytest.raises(ValueError, match="user_id is required"):
        User(
            user_id=" ",
            phone="0971234567",
            full_name=None,
            created_at=datetime(2026, 4, 30, tzinfo=timezone.utc),
        )
