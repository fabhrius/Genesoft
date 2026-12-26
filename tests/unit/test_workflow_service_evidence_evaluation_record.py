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
    LifecycleEvidenceReference,
)


def create_evidence_reference() -> LifecycleEvidenceReference:
    return LifecycleEvidenceReference(
        evidence_id="evidence-001",
        source_component="ArtifactService",
        source_object_id="artifact-001",
        source_version="1.0",
        observed_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )


def create_record(**overrides: object) -> EvidenceEvaluationRecord:
    values: dict[str, object] = {
        "prerequisite_code": "ARTIFACT_APPROVED",
        "requirement_type": PrerequisiteRequirementType.MANDATORY,
        "applicability": PrerequisiteApplicability.REQUIRED,
        "status": PrerequisiteStatus.SATISFIED,
        "evidence_references": (create_evidence_reference(),),
    }
    values.update(overrides)
    return EvidenceEvaluationRecord(**values)  # type: ignore[arg-type]


def test_creates_valid_evidence_evaluation_record() -> None:
    record = create_record()

    assert record.prerequisite_code == "ARTIFACT_APPROVED"
    assert record.requirement_type == PrerequisiteRequirementType.MANDATORY
    assert record.applicability == PrerequisiteApplicability.REQUIRED
    assert record.status == PrerequisiteStatus.SATISFIED
    assert len(record.evidence_references) == 1


def test_accepts_empty_evidence_references() -> None:
    record = create_record(evidence_references=())

    assert record.evidence_references == ()


def test_evidence_evaluation_record_is_immutable() -> None:
    record = create_record()

    with pytest.raises(FrozenInstanceError):
        record.status = PrerequisiteStatus.UNKNOWN  # type: ignore[misc]


def test_rejects_empty_prerequisite_code() -> None:
    with pytest.raises(ValueError, match="prerequisite_code"):
        create_record(prerequisite_code=" ")


def test_rejects_non_string_prerequisite_code() -> None:
    with pytest.raises(ValueError, match="prerequisite_code"):
        create_record(prerequisite_code=123)


@pytest.mark.parametrize(
    ("field_name", "value", "expected_error"),
    [
        ("requirement_type", "MANDATORY", TypeError),
        ("applicability", "REQUIRED", TypeError),
        ("status", "SATISFIED", TypeError),
    ],
)
def test_rejects_invalid_enum_fields(
    field_name: str,
    value: object,
    expected_error: type[Exception],
) -> None:
    with pytest.raises(expected_error, match=field_name):
        create_record(**{field_name: value})


def test_rejects_non_tuple_evidence_references() -> None:
    with pytest.raises(TypeError, match="evidence_references"):
        create_record(evidence_references=[create_evidence_reference()])


def test_rejects_invalid_evidence_reference_items() -> None:
    with pytest.raises(TypeError, match="LifecycleEvidenceReference"):
        create_record(evidence_references=("invalid-reference",))