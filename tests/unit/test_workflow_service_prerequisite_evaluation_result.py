from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteEvaluation,
    PrerequisiteEvaluationResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    PrerequisiteApplicability,
    PrerequisiteRequirementType,
    PrerequisiteStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_evaluation() -> PrerequisiteEvaluation:
    return PrerequisiteEvaluation(
        prerequisite_code="REQUIREMENTS_APPROVED",
        requirement_type=PrerequisiteRequirementType.MANDATORY,
        applicability=PrerequisiteApplicability.REQUIRED,
        status=PrerequisiteStatus.SATISFIED,
        description="Requirements approved",
        evidence_references=(),
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
        evaluated_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )


def test_creates_valid_result(
    valid_evaluation: PrerequisiteEvaluation,
) -> None:
    result = PrerequisiteEvaluationResult(
        evaluations=(valid_evaluation,),
        overall_status=PrerequisiteStatus.SATISFIED,
    )

    assert result.evaluations == (valid_evaluation,)
    assert result.overall_status == PrerequisiteStatus.SATISFIED


def test_accepts_empty_evaluations() -> None:
    result = PrerequisiteEvaluationResult(
        evaluations=(),
        overall_status=PrerequisiteStatus.UNKNOWN,
    )

    assert result.evaluations == ()
    assert result.overall_status == PrerequisiteStatus.UNKNOWN


def test_accepts_all_overall_statuses(
    valid_evaluation: PrerequisiteEvaluation,
) -> None:
    for status in PrerequisiteStatus:
        result = PrerequisiteEvaluationResult(
            evaluations=(valid_evaluation,),
            overall_status=status,
        )
        assert result.overall_status == status


def test_result_is_immutable(
    valid_evaluation: PrerequisiteEvaluation,
) -> None:
    result = PrerequisiteEvaluationResult(
        evaluations=(valid_evaluation,),
        overall_status=PrerequisiteStatus.SATISFIED,
    )

    with pytest.raises(FrozenInstanceError):
        result.overall_status = PrerequisiteStatus.UNKNOWN  # type: ignore[misc]


@pytest.mark.parametrize("evaluations", [None, [], ["invalid"]])
def test_rejects_invalid_evaluations(
    evaluations: object,
) -> None:
    with pytest.raises(TypeError, match="evaluations"):
        PrerequisiteEvaluationResult(
            evaluations=evaluations,  # type: ignore[arg-type]
            overall_status=PrerequisiteStatus.SATISFIED,
        )


def test_rejects_invalid_overall_status() -> None:
    with pytest.raises(TypeError, match="overall_status"):
        PrerequisiteEvaluationResult(
            evaluations=(),
            overall_status="SATISFIED",  # type: ignore[arg-type]
        )