from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timedelta, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleHistoryQuery,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
)


@pytest.fixture
def valid_query() -> LifecycleHistoryQuery:
    return LifecycleHistoryQuery(
        project_id="project-001",
        page_size=50,
        cursor="cursor-001",
        dimension=LifecycleDimension.PHASE,
        from_timestamp=datetime(2026, 12, 1, tzinfo=timezone.utc),
        to_timestamp=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )


def test_creates_valid_query(valid_query):
    assert valid_query.project_id == "project-001"
    assert valid_query.page_size == 50
    assert valid_query.cursor == "cursor-001"
    assert valid_query.dimension == LifecycleDimension.PHASE


def test_accepts_optional_fields_as_none():
    query = LifecycleHistoryQuery(
        project_id="project-001",
        page_size=20,
    )

    assert query.cursor is None
    assert query.dimension is None
    assert query.from_timestamp is None
    assert query.to_timestamp is None


def test_rejects_non_string_project_id():
    with pytest.raises(TypeError):
        LifecycleHistoryQuery(
            project_id=123,
            page_size=20,
        )


def test_rejects_empty_project_id():
    with pytest.raises(ValueError):
        LifecycleHistoryQuery(
            project_id="   ",
            page_size=20,
        )


@pytest.mark.parametrize("page_size", [True, 1.5, "20"])
def test_rejects_non_integer_page_size(page_size):
    with pytest.raises(TypeError):
        LifecycleHistoryQuery(
            project_id="project-001",
            page_size=page_size,
        )


@pytest.mark.parametrize("page_size", [0, -1])
def test_rejects_non_positive_page_size(page_size):
    with pytest.raises(ValueError):
        LifecycleHistoryQuery(
            project_id="project-001",
            page_size=page_size,
        )


def test_rejects_non_string_cursor():
    with pytest.raises(TypeError):
        LifecycleHistoryQuery(
            project_id="project-001",
            page_size=20,
            cursor=123,
        )


def test_rejects_empty_cursor():
    with pytest.raises(ValueError):
        LifecycleHistoryQuery(
            project_id="project-001",
            page_size=20,
            cursor="   ",
        )


def test_rejects_invalid_dimension():
    with pytest.raises(TypeError):
        LifecycleHistoryQuery(
            project_id="project-001",
            page_size=20,
            dimension="PHASE",
        )


@pytest.mark.parametrize(
    "field_name",
    ["from_timestamp", "to_timestamp"],
)
def test_rejects_non_datetime_timestamp(valid_query, field_name):
    with pytest.raises(TypeError):
        replace(valid_query, **{field_name: "2026-12-26"})


@pytest.mark.parametrize(
    "field_name",
    ["from_timestamp", "to_timestamp"],
)
def test_rejects_naive_timestamp(valid_query, field_name):
    with pytest.raises(ValueError):
        replace(
            valid_query,
            **{field_name: datetime(2026, 12, 26)},
        )


@pytest.mark.parametrize(
    "field_name",
    ["from_timestamp", "to_timestamp"],
)
def test_rejects_non_utc_timestamp(valid_query, field_name):
    with pytest.raises(ValueError):
        replace(
            valid_query,
            **{
                field_name: datetime(
                    2026,
                    12,
                    26,
                    tzinfo=timezone(timedelta(hours=1)),
                )
            },
        )


def test_rejects_inverted_timestamp_range(valid_query):
    with pytest.raises(ValueError):
        replace(
            valid_query,
            from_timestamp=datetime(2026, 12, 27, tzinfo=timezone.utc),
            to_timestamp=datetime(2026, 12, 26, tzinfo=timezone.utc),
        )


def test_accepts_equal_timestamp_bounds():
    timestamp = datetime(2026, 12, 26, tzinfo=timezone.utc)

    query = LifecycleHistoryQuery(
        project_id="project-001",
        page_size=20,
        from_timestamp=timestamp,
        to_timestamp=timestamp,
    )

    assert query.from_timestamp == query.to_timestamp


def test_query_is_immutable(valid_query):
    with pytest.raises(FrozenInstanceError):
        valid_query.page_size = 100