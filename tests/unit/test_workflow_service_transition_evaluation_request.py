from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransitionEvaluationRequest,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    ProjectOperationalStatus,
    ProjectPhase,
)


def create_request(**overrides: object) -> LifecycleTransitionEvaluationRequest:
    values: dict[str, object] = {
        "project_id": "project-001",
        "dimension": LifecycleDimension.PHASE,
        "target_value": ProjectPhase.REQUIREMENTS,
        "expected_version": 1,
        "reason": "Evaluate requirements phase transition",
    }
    values.update(overrides)
    return LifecycleTransitionEvaluationRequest(**values)  # type: ignore[arg-type]


def test_creates_valid_phase_evaluation_request() -> None:
    request = create_request()

    assert request.project_id == "project-001"
    assert request.dimension == LifecycleDimension.PHASE
    assert request.target_value == ProjectPhase.REQUIREMENTS
    assert request.expected_version == 1
    assert request.reason == "Evaluate requirements phase transition"


def test_creates_valid_operational_status_evaluation_request() -> None:
    request = create_request(
        dimension=LifecycleDimension.OPERATIONAL_STATUS,
        target_value=ProjectOperationalStatus.BLOCKED,
    )

    assert request.dimension == LifecycleDimension.OPERATIONAL_STATUS
    assert request.target_value == ProjectOperationalStatus.BLOCKED


def test_request_is_immutable() -> None:
    request = create_request()

    with pytest.raises(FrozenInstanceError):
        request.project_id = "project-002"  # type: ignore[misc]


@pytest.mark.parametrize("project_id", ["", "   "])
def test_rejects_empty_project_id(project_id: str) -> None:
    with pytest.raises(ValueError, match="project_id"):
        create_request(project_id=project_id)


def test_rejects_non_string_project_id() -> None:
    with pytest.raises(TypeError, match="project_id"):
        create_request(project_id=123)


def test_rejects_invalid_dimension() -> None:
    with pytest.raises(TypeError, match="dimension"):
        create_request(dimension="PHASE")


@pytest.mark.parametrize(
    ("dimension", "target_value"),
    [
        (LifecycleDimension.PHASE, ProjectOperationalStatus.ACTIVE),
        (LifecycleDimension.OPERATIONAL_STATUS, ProjectPhase.IMPLEMENTATION),
        (LifecycleDimension.PHASE, "REQUIREMENTS"),
        (LifecycleDimension.OPERATIONAL_STATUS, "BLOCKED"),
    ],
)
def test_rejects_target_value_from_wrong_dimension(
    dimension: LifecycleDimension,
    target_value: object,
) -> None:
    with pytest.raises(TypeError, match="target_value"):
        create_request(
            dimension=dimension,
            target_value=target_value,
        )


@pytest.mark.parametrize(
    "expected_version",
    ["1", 1.5, True],
)
def test_rejects_non_integer_expected_version(
    expected_version: object,
) -> None:
    with pytest.raises(TypeError, match="expected_version"):
        create_request(expected_version=expected_version)


@pytest.mark.parametrize("expected_version", [0, -1])
def test_rejects_non_positive_expected_version(
    expected_version: int,
) -> None:
    with pytest.raises(ValueError, match="expected_version"):
        create_request(expected_version=expected_version)


@pytest.mark.parametrize("reason", ["", "   "])
def test_rejects_empty_reason(reason: str) -> None:
    with pytest.raises(ValueError, match="reason"):
        create_request(reason=reason)


def test_rejects_non_string_reason() -> None:
    with pytest.raises(TypeError, match="reason"):
        create_request(reason=123)