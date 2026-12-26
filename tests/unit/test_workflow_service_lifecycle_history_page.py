from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleHistoryPage,
)


def test_lifecycle_history_page_accepts_empty_items():
    page = LifecycleHistoryPage(items=(), next_cursor=None)

    assert page.items == ()
    assert page.next_cursor is None


def test_lifecycle_history_page_accepts_next_cursor():
    page = LifecycleHistoryPage(items=(), next_cursor="cursor-001")

    assert page.next_cursor == "cursor-001"


def test_lifecycle_history_page_rejects_non_tuple_items():
    with pytest.raises(TypeError, match="items must be a tuple"):
        LifecycleHistoryPage(items=[], next_cursor=None)


def test_lifecycle_history_page_rejects_invalid_items():
    with pytest.raises(
        TypeError,
        match="items must contain only LifecycleHistoryRecord instances",
    ):
        LifecycleHistoryPage(items=(object(),), next_cursor=None)


@pytest.mark.parametrize("value", [123, True, object()])
def test_lifecycle_history_page_rejects_invalid_next_cursor_type(value):
    with pytest.raises(
        TypeError,
        match="next_cursor must be a string or None",
    ):
        LifecycleHistoryPage(items=(), next_cursor=value)


@pytest.mark.parametrize("value", ["", " ", "   "])
def test_lifecycle_history_page_rejects_empty_next_cursor(value):
    with pytest.raises(
        ValueError,
        match="next_cursor cannot be empty",
    ):
        LifecycleHistoryPage(items=(), next_cursor=value)


def test_lifecycle_history_page_is_immutable():
    page = LifecycleHistoryPage(items=(), next_cursor=None)

    with pytest.raises(FrozenInstanceError):
        page.next_cursor = "cursor-002"