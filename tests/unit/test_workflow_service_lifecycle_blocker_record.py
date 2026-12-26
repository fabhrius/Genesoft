from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleBlockerStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleBlockerRecord,
    LifecycleEvidenceReference,
)


def create_evidence_reference() -> LifecycleEvidenceReference:
    return LifecycleEvidenceReference(
        evidence_id="evidence-001",
        source_component="ValidationService",
        source_object_id="validation-001",
        source_version="1.0",
        observed_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )


def create_blocker(**overrides: object) -> LifecycleBlockerRecord:
    values: dict[str, object] = {
        "blocker_id": "blocker-001",
        "project_id": "project-001",
        "category": "VALIDATION_FAILURE",
        "description": "Required validation has failed",
        "evidence_reference": create_evidence_reference(),
        "status": LifecycleBlockerStatus.ACTIVE,
        "created_at": datetime(2026, 12, 26, tzinfo=timezone.utc),
        "resolved_at": None,
        "resolution_reference": None,
    }
    values.update(overrides)
    return LifecycleBlockerRecord(**values)  # type: ignore[arg-type]


def test_creates_valid_lifecycle_blocker_record() -> None:
    blocker = create_blocker()

    assert blocker.blocker_id == "blocker-001"
    assert blocker.project_id == "project-001"
    assert blocker.category == "VALIDATION_FAILURE"
    assert blocker.status == LifecycleBlockerStatus.ACTIVE
    assert blocker.resolved_at is None
    assert blocker.resolution_reference is None


def test_accepts_resolved_blocker_data() -> None:
    resolved_at = datetime(2026, 12, 27, tzinfo=timezone.utc)

    blocker = create_blocker(
        status=LifecycleBlockerStatus.RESOLVED,
        resolved_at=resolved_at,
        resolution_reference="resolution-001",
    )

    assert blocker.status == LifecycleBlockerStatus.RESOLVED
    assert blocker.resolved_at == resolved_at
    assert blocker.resolution_reference == "resolution-001"


def test_lifecycle_blocker_record_is_immutable() -> None:
    blocker = create_blocker()

    with pytest.raises(FrozenInstanceError):
        blocker.status = LifecycleBlockerStatus.RESOLVED  # type: ignore[misc]


@pytest.mark.parametrize(
    "field_name",
    ["blocker_id", "project_id", "category", "description"],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_empty_required_strings(
    field_name: str,
    value: str,
) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_blocker(**{field_name: value})


@pytest.mark.parametrize(
    "field_name",
    ["blocker_id", "project_id", "category", "description"],
)
def test_rejects_non_string_required_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_blocker(**{field_name: 123})


def test_rejects_invalid_evidence_reference() -> None:
    with pytest.raises(TypeError, match="evidence_reference"):
        create_blocker(evidence_reference="invalid")


def test_rejects_invalid_status() -> None:
    with pytest.raises(TypeError, match="status"):
        create_blocker(status="ACTIVE")


def test_rejects_non_datetime_created_at() -> None:
    with pytest.raises(TypeError, match="created_at"):
        create_blocker(created_at="2026-12-26T00:00:00Z")


def test_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="created_at"):
        create_blocker(created_at=datetime(2026, 12, 26))


def test_rejects_non_datetime_resolved_at() -> None:
    with pytest.raises(TypeError, match="resolved_at"):
        create_blocker(resolved_at="2026-12-27T00:00:00Z")


def test_rejects_naive_resolved_at() -> None:
    with pytest.raises(ValueError, match="resolved_at"):
        create_blocker(resolved_at=datetime(2026, 12, 27))


def test_rejects_non_string_resolution_reference() -> None:
    with pytest.raises(TypeError, match="resolution_reference"):
        create_blocker(resolution_reference=123)


def test_rejects_empty_resolution_reference() -> None:
    with pytest.raises(ValueError, match="resolution_reference"):
        create_blocker(resolution_reference=" ")