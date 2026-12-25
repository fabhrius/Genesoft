from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransitionEvaluationResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    LifecycleEvaluationStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_result() -> LifecycleTransitionEvaluationResult:
    return LifecycleTransitionEvaluationResult(
        status=LifecycleEvaluationStatus.PERMITTED,
        project_id="project-001",
        dimension=LifecycleDimension.PHASE,
        target_value=ProjectPhase.REQUIREMENTS,
        evaluated_version=1,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
        prerequisites=(),
        evidence_snapshot_id="evidence-001",
        evaluated_at=datetime(2026, 12, 25, tzinfo=timezone.utc),
        error=None,
    )


def test_creates_valid_result(valid_result):
    assert valid_result.status == LifecycleEvaluationStatus.PERMITTED
    assert valid_result.project_id == "project-001"
    assert valid_result.dimension == LifecycleDimension.PHASE
    assert valid_result.target_value == ProjectPhase.REQUIREMENTS
    assert valid_result.evaluated_version == 1


def test_accepts_operational_status_dimension():
    result = LifecycleTransitionEvaluationResult(
        status=LifecycleEvaluationStatus.NOT_PERMITTED,
        project_id="project-001",
        dimension=LifecycleDimension.OPERATIONAL_STATUS,
        target_value=ProjectOperationalStatus.BLOCKED,
        evaluated_version=2,
        policy_reference=LifecyclePolicyReference("standard", "1.0"),
        prerequisites=(),
        evidence_snapshot_id=None,
        evaluated_at=datetime(2026, 12, 25, tzinfo=timezone.utc),
        error=None,
    )

    assert result.target_value == ProjectOperationalStatus.BLOCKED


def test_rejects_target_value_from_wrong_dimension(valid_result):
    with pytest.raises(TypeError):
        LifecycleTransitionEvaluationResult(
            status=valid_result.status,
            project_id=valid_result.project_id,
            dimension=LifecycleDimension.PHASE,
            target_value=ProjectOperationalStatus.BLOCKED,
            evaluated_version=1,
            policy_reference=valid_result.policy_reference,
            prerequisites=(),
            evidence_snapshot_id=None,
            evaluated_at=valid_result.evaluated_at,
            error=None,
        )


@pytest.mark.parametrize("version", [0, -1, True, 1.5])
def test_rejects_invalid_evaluated_version(valid_result, version):
    with pytest.raises(ValueError):
        LifecycleTransitionEvaluationResult(
            **{
                **valid_result.__dict__,
                "evaluated_version": version,
            }
        )


def test_rejects_empty_project_id(valid_result):
    with pytest.raises(ValueError):
        LifecycleTransitionEvaluationResult(
            **{**valid_result.__dict__, "project_id": " "}
        )


def test_rejects_non_tuple_prerequisites(valid_result):
    with pytest.raises(TypeError):
        LifecycleTransitionEvaluationResult(
            **{**valid_result.__dict__, "prerequisites": []}
        )


def test_rejects_naive_evaluated_at(valid_result):
    with pytest.raises(ValueError):
        LifecycleTransitionEvaluationResult(
            **{
                **valid_result.__dict__,
                "evaluated_at": datetime(2026, 12, 25),
            }
        )


def test_rejects_non_utc_evaluated_at(valid_result):
    from datetime import timedelta

    non_utc = timezone(timedelta(hours=-5))

    with pytest.raises(ValueError):
        LifecycleTransitionEvaluationResult(
            **{
                **valid_result.__dict__,
                "evaluated_at": datetime(2026, 12, 25, tzinfo=non_utc),
            }
        )


def test_result_is_immutable(valid_result):
    with pytest.raises(FrozenInstanceError):
        valid_result.project_id = "project-002"