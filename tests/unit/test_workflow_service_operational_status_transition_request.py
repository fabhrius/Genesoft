from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    OperationalStatusTransitionRequest,
)
from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)


def create_request(**overrides: object) -> OperationalStatusTransitionRequest:
    values: dict[str, object] = {
        "project_id": "project-001",
        "target_status": ProjectOperationalStatus.BLOCKED,
        "expected_version": 1,
        "reason": "An active blocker prevents progression",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
    }
    values.update(overrides)
    return OperationalStatusTransitionRequest(**values)  # type: ignore[arg-type]


def test_creates_valid_request() -> None:
    request = create_request()

    assert request.project_id == "project-001"
    assert request.target_status == ProjectOperationalStatus.BLOCKED
    assert request.expected_version == 1
    assert request.reason == "An active blocker prevents progression"
    assert request.operation_id == "operation-001"
    assert request.correlation_id == "correlation-001"
    assert request.causation_id is None
    assert request.idempotency_key is None


def test_accepts_optional_fields() -> None:
    request = create_request(
        causation_id="causation-001",
        idempotency_key="idempotency-001",
    )

    assert request.causation_id == "causation-001"
    assert request.idempotency_key == "idempotency-001"


def test_request_is_immutable() -> None:
    request = create_request()

    with pytest.raises(FrozenInstanceError):
        request.project_id = "project-002"  # type: ignore[misc]


@pytest.mark.parametrize(
    "target_status",
    [
        "BLOCKED",
        None,
        ProjectPhase.IMPLEMENTATION,
    ],
)
def test_rejects_invalid_target_status(target_status: object) -> None:
    with pytest.raises(TypeError, match="target_status"):
        create_request(target_status=target_status)


@pytest.mark.parametrize(
    "field_name",
    ["project_id", "reason", "operation_id", "correlation_id"],
)
def test_rejects_empty_required_strings(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_request(**{field_name: "   "})


@pytest.mark.parametrize(
    "field_name",
    ["project_id", "reason", "operation_id", "correlation_id"],
)
def test_rejects_non_string_required_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_request(**{field_name: 123})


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


@pytest.mark.parametrize(
    "field_name",
    ["causation_id", "idempotency_key"],
)
def test_rejects_empty_optional_strings(field_name: str) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_request(**{field_name: "   "})


@pytest.mark.parametrize(
    "field_name",
    ["causation_id", "idempotency_key"],
)
def test_rejects_non_string_optional_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_request(**{field_name: 123})