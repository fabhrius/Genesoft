from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleEvidenceReference,
)


def create_reference(**overrides: object) -> LifecycleEvidenceReference:
    values: dict[str, object] = {
        "evidence_id": "evidence-001",
        "source_component": "ArtifactService",
        "source_object_id": "artifact-001",
        "source_version": "2.0",
        "observed_at": datetime(2026, 12, 26, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return LifecycleEvidenceReference(**values)  # type: ignore[arg-type]


def test_creates_valid_lifecycle_evidence_reference() -> None:
    reference = create_reference()

    assert reference.evidence_id == "evidence-001"
    assert reference.source_component == "ArtifactService"
    assert reference.source_object_id == "artifact-001"
    assert reference.source_version == "2.0"
    assert reference.observed_at == datetime(
        2026, 12, 26, tzinfo=timezone.utc
    )


def test_accepts_missing_source_version() -> None:
    reference = create_reference(source_version=None)

    assert reference.source_version is None


def test_lifecycle_evidence_reference_is_immutable() -> None:
    reference = create_reference()

    with pytest.raises(FrozenInstanceError):
        reference.evidence_id = "evidence-002"  # type: ignore[misc]


@pytest.mark.parametrize(
    "field_name",
    ["evidence_id", "source_component", "source_object_id"],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_empty_required_strings(
    field_name: str,
    value: str,
) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_reference(**{field_name: value})


@pytest.mark.parametrize(
    "field_name",
    ["evidence_id", "source_component", "source_object_id"],
)
def test_rejects_non_string_required_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_reference(**{field_name: 123})


def test_rejects_non_string_source_version() -> None:
    with pytest.raises(TypeError, match="source_version"):
        create_reference(source_version=123)


def test_rejects_empty_source_version() -> None:
    with pytest.raises(ValueError, match="source_version"):
        create_reference(source_version=" ")


def test_rejects_non_datetime_observed_at() -> None:
    with pytest.raises(TypeError, match="observed_at"):
        create_reference(observed_at="2026-12-26T00:00:00Z")


def test_rejects_naive_observed_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_reference(observed_at=datetime(2026, 12, 26))


def test_rejects_non_utc_observed_at() -> None:
    non_utc = timezone(timedelta(hours=-5))

    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_reference(
            observed_at=datetime(2026, 12, 26, tzinfo=non_utc)
        )