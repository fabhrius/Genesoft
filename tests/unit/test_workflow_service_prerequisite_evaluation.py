from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteEvaluation,
)
from ai_software_development_team.domain.workflow_service.enums import (
    PrerequisiteApplicability,
    PrerequisiteRequirementType,
    PrerequisiteStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


def create_evaluation(**overrides: object) -> PrerequisiteEvaluation:
    values: dict[str, object] = {
        "prerequisite_code": "REQUIREMENTS_APPROVED",
        "requirement_type": PrerequisiteRequirementType.MANDATORY,
        "applicability": PrerequisiteApplicability.REQUIRED,
        "status": PrerequisiteStatus.SATISFIED,
        "description": "Requirements must be approved",
        "evidence_references": (),
        "policy_reference": LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
        "evaluated_at": datetime(2026, 12, 25, tzinfo=timezone.utc),
    }
    values.update(overrides)
    return PrerequisiteEvaluation(**values)  # type: ignore[arg-type]


def test_creates_valid_prerequisite_evaluation() -> None:
    evaluation = create_evaluation()

    assert evaluation.prerequisite_code == "REQUIREMENTS_APPROVED"
    assert evaluation.requirement_type == PrerequisiteRequirementType.MANDATORY
    assert evaluation.applicability == PrerequisiteApplicability.REQUIRED
    assert evaluation.status == PrerequisiteStatus.SATISFIED
    assert evaluation.description == "Requirements must be approved"
    assert evaluation.evidence_references == ()
    assert evaluation.policy_reference.policy_id == "standard"
    assert evaluation.evaluated_at == datetime(
        2026, 12, 25, tzinfo=timezone.utc
    )


def test_accepts_conditional_prerequisite() -> None:
    evaluation = create_evaluation(
        requirement_type=PrerequisiteRequirementType.CONDITIONAL,
        applicability=PrerequisiteApplicability.NOT_APPLICABLE,
    )

    assert evaluation.requirement_type == PrerequisiteRequirementType.CONDITIONAL
    assert evaluation.applicability == PrerequisiteApplicability.NOT_APPLICABLE


def test_accepts_unknown_applicability() -> None:
    evaluation = create_evaluation(
        applicability=PrerequisiteApplicability.UNKNOWN,
    )

    assert evaluation.applicability == PrerequisiteApplicability.UNKNOWN


def test_accepts_different_prerequisite_statuses() -> None:
    for status in PrerequisiteStatus:
        evaluation = create_evaluation(status=status)
        assert evaluation.status == status


def test_request_is_immutable() -> None:
    evaluation = create_evaluation()

    with pytest.raises(FrozenInstanceError):
        evaluation.prerequisite_code = "OTHER"  # type: ignore[misc]


@pytest.mark.parametrize("code", ["", "   "])
def test_rejects_empty_prerequisite_code(code: str) -> None:
    with pytest.raises(ValueError, match="prerequisite_code"):
        create_evaluation(prerequisite_code=code)


def test_rejects_non_string_prerequisite_code() -> None:
    with pytest.raises(TypeError, match="prerequisite_code"):
        create_evaluation(prerequisite_code=123)


def test_rejects_invalid_requirement_type() -> None:
    with pytest.raises(TypeError, match="requirement_type"):
        create_evaluation(requirement_type="MANDATORY")


def test_rejects_invalid_applicability() -> None:
    with pytest.raises(TypeError, match="applicability"):
        create_evaluation(applicability="REQUIRED")


def test_rejects_invalid_prerequisite_status() -> None:
    with pytest.raises(TypeError, match="status"):
        create_evaluation(status="SATISFIED")


@pytest.mark.parametrize("description", ["", "   "])
def test_rejects_empty_description(description: str) -> None:
    with pytest.raises(ValueError, match="description"):
        create_evaluation(description=description)


def test_rejects_non_string_description() -> None:
    with pytest.raises(TypeError, match="description"):
        create_evaluation(description=123)


@pytest.mark.parametrize(
    "evidence_references",
    [
        None,
        [],
        ["evidence-001"],
    ],
)
def test_rejects_non_tuple_evidence_references(
    evidence_references: object,
) -> None:
    with pytest.raises(TypeError, match="evidence_references"):
        create_evaluation(evidence_references=evidence_references)


def test_rejects_invalid_policy_reference() -> None:
    with pytest.raises(TypeError, match="policy_reference"):
        create_evaluation(policy_reference="standard")


def test_rejects_non_datetime_evaluated_at() -> None:
    with pytest.raises(TypeError, match="evaluated_at"):
        create_evaluation(evaluated_at="2026-12-25T00:00:00Z")


def test_rejects_naive_evaluated_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_evaluation(evaluated_at=datetime(2026, 12, 25))


def test_rejects_non_utc_evaluated_at() -> None:
    non_utc = timezone(timedelta(hours=-5))

    with pytest.raises(ValueError, match="timezone-aware UTC"):
        create_evaluation(
            evaluated_at=datetime(2026, 12, 25, tzinfo=non_utc)
        )