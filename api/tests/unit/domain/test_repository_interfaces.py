from __future__ import annotations

import inspect
from collections.abc import Sequence
from typing import get_type_hints

import pytest

from src.domain.entities import (
    PerformanceLog,
    Segment,
    Task,
    TaskLog,
    User,
    Voiceprint,
)
from src.domain.repositories import (
    PerformanceLogRepository,
    SegmentRepository,
    TaskLogRepository,
    TaskRepository,
    UserRepository,
    VoiceprintRepository,
)


REPOSITORY_EXPECTATIONS = [
    (
        TaskRepository,
        {
            "save",
            "find_by_id",
            "find_all",
            "delete",
        },
        Task,
    ),
    (
        UserRepository,
        {
            "save",
            "find_by_id",
            "find_by_phone",
            "find_all",
            "delete",
        },
        User,
    ),
    (
        VoiceprintRepository,
        {
            "save",
            "find_by_id",
            "find_by_user_id",
            "find_by_phone",
            "find_all",
            "delete",
        },
        Voiceprint,
    ),
    (
        SegmentRepository,
        {
            "save",
            "find_by_id",
            "find_by_task_id",
            "find_all",
            "delete",
        },
        Segment,
    ),
    (
        PerformanceLogRepository,
        {
            "save",
            "find_by_id",
            "find_by_task_id",
            "find_all",
            "delete",
        },
        PerformanceLog,
    ),
    (
        TaskLogRepository,
        {
            "save",
            "find_by_id",
            "find_by_task_id",
            "find_all",
            "delete",
            "delete_by_task_id",
        },
        TaskLog,
    ),
]


@pytest.mark.parametrize(("repository_class", "methods", "_entity_class"), REPOSITORY_EXPECTATIONS)
def test_repository_interfaces_are_abstract(
    repository_class: type,
    methods: set[str],
    _entity_class: type,
) -> None:
    assert inspect.isabstract(repository_class)
    assert repository_class.__abstractmethods__ == methods


@pytest.mark.parametrize(("repository_class", "methods", "_entity_class"), REPOSITORY_EXPECTATIONS)
def test_repository_interface_methods_are_async(
    repository_class: type,
    methods: set[str],
    _entity_class: type,
) -> None:
    for method_name in methods:
        assert inspect.iscoroutinefunction(getattr(repository_class, method_name))


@pytest.mark.parametrize(("repository_class", "methods", "entity_class"), REPOSITORY_EXPECTATIONS)
def test_repository_interface_type_hints_resolve(
    repository_class: type,
    methods: set[str],
    entity_class: type,
) -> None:
    for method_name in methods:
        method = getattr(repository_class, method_name)
        hints = get_type_hints(method)

        assert "return" in hints
        signature = inspect.signature(method)
        for parameter_name, parameter in signature.parameters.items():
            if parameter_name == "self":
                continue
            if parameter.kind is inspect.Parameter.VAR_KEYWORD:
                continue
            assert parameter_name in hints

    if hasattr(repository_class, "save"):
        save_hints = get_type_hints(repository_class.save)
        parameter_name = next(name for name in save_hints if name != "return")
        assert save_hints[parameter_name] is entity_class
        assert save_hints["return"] is entity_class


@pytest.mark.parametrize(
    ("repository_class", "collection_method"),
    [
        (TaskRepository, "find_all"),
        (UserRepository, "find_all"),
        (VoiceprintRepository, "find_all"),
        (VoiceprintRepository, "find_by_user_id"),
        (VoiceprintRepository, "find_by_phone"),
        (SegmentRepository, "find_all"),
        (SegmentRepository, "find_by_task_id"),
        (PerformanceLogRepository, "find_all"),
        (PerformanceLogRepository, "find_by_task_id"),
        (TaskLogRepository, "find_all"),
        (TaskLogRepository, "find_by_task_id"),
    ],
)
def test_collection_methods_return_sequences(repository_class: type, collection_method: str) -> None:
    hints = get_type_hints(getattr(repository_class, collection_method))

    assert getattr(hints["return"], "__origin__", hints["return"]) is Sequence
