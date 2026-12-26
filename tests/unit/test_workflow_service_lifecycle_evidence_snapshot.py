from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.enums import (
    PrerequisiteApplicability,
    PrerequisiteRequirementType,
    PrerequisiteStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    EvidenceEvaluationRecord,
    LifecycleEvidenceSnapshot,
    LifecyclePolicyReference,
)


def create_evaluation() -> EvidenceEvaluationRecord:
    return EvidenceEvaluationRecord(
        prerequisite_code="ARTIFACT_APPROVED",
        requirement_type=PrerequisiteRequirementType.MANDATORY,
        applicability=PrerequisiteApplicability.REQUIRED,
        status=PrerequisiteStatus.SATISFIED,
        evidence_references=(),
    )


def create_snapshot(**overrides: object) -> LifecycleEvidenceSnapshot:
    values: dict[str, object] = {
        "evidence_snapshot_id": "snapshot-001",
        "project_id": "project-001",
        "evaluated_lifecycle_version": 3,
        "policy_reference": LifecyclePolicyReference(
            policy_id="default-policy",
            policy_version="1.0",
        ),
        "evaluations": (create_evaluation(),),
        "created_at": datetime(2026, 12, 26, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return LifecycleEvidenceSnapshot(**values)  # type: ignore[arg-type]


def test_creates_valid_lifecycle_evidence_snapshot() -> None:
    snapshot = create_snapshot()

    assert snapshot.evidence_snapshot_id == "snapshot-001"
    assert snapshot.project_id == "project-001"
    assert snapshot.evaluated_lifecycle_version == 3
    assert snapshot.policy_reference.policy_id == "default-policy"
    assert len(snapshot.evaluations) == 1


def test_accepts_empty_evaluations() -> None:
    snapshot = create_snapshot(evaluations=())

    assert snapshot.evaluations == ()


def test_lifecycle_evidence_snapshot_is_immutable() -> None:
    snapshot = create_snapshot()

    with pytest.raises(FrozenInstanceError):
        snapshot.project_id = "project-002"  # type: ignore[misc]


@pytest.mark.parametrize(
    "field_name",
    ["evidence_snapshot_id", "project_id"],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_empty_required_strings(
    field_name: str,
    value: str,
) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_snapshot(**{field_name: value})


@pytest.mark.parametrize(
    "field_name",
    ["evidence_snapshot_id", "project_id"],
)
def test_rejects_non_string_required_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_snapshot(**{field_name: 123})


@pytest.mark.parametrize("value", [0, -1, True, 1.5])
def test_rejects_invalid_evaluated_lifecycle_version(
    value: object,
) -> None:
    with pytest.raises(ValueError, match="evaluated_lifecycle_version"):
        create_snapshot(evaluated_lifecycle_version=value)


def test_rejects_invalid_policy_reference() -> None:
    with pytest.raises(TypeError, match="policy_reference"):
        create_snapshot(policy_reference="invalid")


def test_rejects_non_tuple_evaluations() -> None:
    with pytest.raises(TypeError, match="evaluations"):
        create_snapshot(evaluations=[create_evaluation()])


def test_rejects_invalid_evaluation_items() -> None:
    with pytest.raises(TypeError, match="EvidenceEvaluationRecord"):
        create_snapshot(evaluations=("invalid",))


def test_rejects_non_datetime_created_at() -> None:
    with pytest.raises(TypeError, match="created_at"):
        create_snapshot(created_at="2026-12-26T00:00:00Z")


def test_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_snapshot(created_at=datetime(2026, 12, 26))