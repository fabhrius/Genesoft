from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteEvidence,
)
from ai_software_development_team.domain.workflow_service.enums import (
    PrerequisiteStatus,
)


def create_evidence(**overrides: object) -> PrerequisiteEvidence:
    values: dict[str, object] = {
        "prerequisite_code": "REQUIREMENTS_APPROVED",
        "status": PrerequisiteStatus.SATISFIED,
        "source_component": "ApprovalService",
        "source_reference": "approval-001",
        "source_version": "v1",
        "observed_at": datetime(2026, 12, 25, tzinfo=timezone.utc),
        "description": "Requirements approval verified",
    }
    values.update(overrides)
    return PrerequisiteEvidence(**values)  # type: ignore[arg-type]


def test_creates_valid_prerequisite_evidence() -> None:
    evidence = create_evidence()

    assert evidence.prerequisite_code == "REQUIREMENTS_APPROVED"
    assert evidence.status == PrerequisiteStatus.SATISFIED
    assert evidence.source_component == "ApprovalService"
    assert evidence.source_reference == "approval-001"
    assert evidence.source_version == "v1"
    assert evidence.observed_at == datetime(
        2026, 12, 25, tzinfo=timezone.utc
    )
    assert evidence.description == "Requirements approval verified"


def test_accepts_source_reference_without_version() -> None:
    evidence = create_evidence(source_version=None)

    assert evidence.source_reference == "approval-001"
    assert evidence.source_version is None


def test_accepts_source_version_without_reference() -> None:
    evidence = create_evidence(source_reference=None)

    assert evidence.source_reference is None
    assert evidence.source_version == "v1"


def test_accepts_optional_description_as_none() -> None:
    evidence = create_evidence(description=None)

    assert evidence.description is None


def test_accepts_all_prerequisite_statuses() -> None:
    for status in PrerequisiteStatus:
        evidence = create_evidence(status=status)
        assert evidence.status == status


def test_evidence_is_immutable() -> None:
    evidence = create_evidence()

    with pytest.raises(FrozenInstanceError):
        evidence.status = PrerequisiteStatus.UNKNOWN  # type: ignore[misc]


@pytest.mark.parametrize("code", ["", "   "])
def test_rejects_empty_prerequisite_code(code: str) -> None:
    with pytest.raises(ValueError, match="prerequisite_code"):
        create_evidence(prerequisite_code=code)


def test_rejects_non_string_prerequisite_code() -> None:
    with pytest.raises(TypeError, match="prerequisite_code"):
        create_evidence(prerequisite_code=123)


def test_rejects_invalid_status() -> None:
    with pytest.raises(TypeError, match="status"):
        create_evidence(status="SATISFIED")


@pytest.mark.parametrize("component", ["", "   "])
def test_rejects_empty_source_component(component: str) -> None:
    with pytest.raises(ValueError, match="source_component"):
        create_evidence(source_component=component)


def test_rejects_non_string_source_component() -> None:
    with pytest.raises(TypeError, match="source_component"):
        create_evidence(source_component=123)


@pytest.mark.parametrize(
    "source_reference,source_version",
    [
        (None, None),
        ("", None),
        (None, "   "),
    ],
)
def test_rejects_evidence_without_verifiable_source(
    source_reference: str | None,
    source_version: str | None,
) -> None:
    with pytest.raises(ValueError):
        create_evidence(
            source_reference=source_reference,
            source_version=source_version,
        )


@pytest.mark.parametrize(
    "field,value",
    [
        ("source_reference", 123),
        ("source_version", 123),
    ],
)
def test_rejects_non_string_source_information(
    field: str,
    value: object,
) -> None:
    with pytest.raises(TypeError, match=field):
        create_evidence(**{field: value})


def test_rejects_non_datetime_observed_at() -> None:
    with pytest.raises(TypeError, match="observed_at"):
        create_evidence(observed_at="2026-12-25T00:00:00Z")


def test_rejects_naive_observed_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_evidence(observed_at=datetime(2026, 12, 25))


def test_rejects_non_utc_observed_at() -> None:
    non_utc = timezone(timedelta(hours=-5))

    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_evidence(
            observed_at=datetime(2026, 12, 25, tzinfo=non_utc)
        )


def test_rejects_non_string_description() -> None:
    with pytest.raises(TypeError, match="description"):
        create_evidence(description=123)


@pytest.mark.parametrize("description", ["", "   "])
def test_rejects_empty_description(description: str) -> None:
    with pytest.raises(ValueError, match="description"):
        create_evidence(description=description)