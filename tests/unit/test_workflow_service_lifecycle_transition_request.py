from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransitionRequest,
)


@pytest.fixture
def valid_request() -> LifecycleTransitionRequest:
    return LifecycleTransitionRequest(
        project_id="project-001",
        expected_version=1,
        reason="Requirements phase completed.",
        operation_id="operation-001",
        correlation_id="correlation-001",
    )


def test_valid_request_can_be_created() -> None:
    request = LifecycleTransitionRequest(
        project_id="project-001",
        expected_version=1,
        reason="Requirements phase completed.",
        operation_id="operation-001",
        correlation_id="correlation-001",
    )

    assert request.project_id == "project-001"
    assert request.expected_version == 1
    assert request.reason == "Requirements phase completed."
    assert request.operation_id == "operation-001"
    assert request.correlation_id == "correlation-001"
    assert request.causation_id is None
    assert request.idempotency_key is None


def test_request_accepts_optional_fields() -> None:
    request = LifecycleTransitionRequest(
        project_id="project-001",
        expected_version=2,
        reason="Architecture approved.",
        operation_id="operation-002",
        correlation_id="correlation-002",
        causation_id="operation-001",
        idempotency_key="idempotency-001",
    )

    assert request.causation_id == "operation-001"
    assert request.idempotency_key == "idempotency-001"


def test_request_is_immutable(
    valid_request: LifecycleTransitionRequest,
) -> None:
    with pytest.raises(FrozenInstanceError):
        valid_request.expected_version = 2  # type: ignore[misc]


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "reason",
        "operation_id",
        "correlation_id",
    ],
)
def test_request_rejects_empty_required_strings(field_name: str) -> None:
    values = {
        "project_id": "project-001",
        "expected_version": 1,
        "reason": "Valid reason.",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
    }
    values[field_name] = "   "

    with pytest.raises(ValueError, match=field_name):
        LifecycleTransitionRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "reason",
        "operation_id",
        "correlation_id",
    ],
)
def test_request_rejects_invalid_required_string_types(
    field_name: str,
) -> None:
    values = {
        "project_id": "project-001",
        "expected_version": 1,
        "reason": "Valid reason.",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
    }
    values[field_name] = 123

    with pytest.raises(TypeError, match=field_name):
        LifecycleTransitionRequest(**values)


@pytest.mark.parametrize(
    "invalid_version",
    [
        "1",
        1.5,
        True,
    ],
)
def test_request_rejects_invalid_expected_version_types(
    invalid_version: object,
) -> None:
    with pytest.raises(TypeError, match="expected_version"):
        LifecycleTransitionRequest(
            project_id="project-001",
            expected_version=invalid_version,  # type: ignore[arg-type]
            reason="Valid reason.",
            operation_id="operation-001",
            correlation_id="correlation-001",
        )


@pytest.mark.parametrize(
    "invalid_version",
    [
        0,
        -1,
    ],
)
def test_request_rejects_non_positive_expected_version(
    invalid_version: int,
) -> None:
    with pytest.raises(ValueError, match="expected_version"):
        LifecycleTransitionRequest(
            project_id="project-001",
            expected_version=invalid_version,
            reason="Valid reason.",
            operation_id="operation-001",
            correlation_id="correlation-001",
        )


@pytest.mark.parametrize(
    "field_name",
    [
        "causation_id",
        "idempotency_key",
    ],
)
def test_request_rejects_empty_optional_strings(
    field_name: str,
) -> None:
    values = {
        "project_id": "project-001",
        "expected_version": 1,
        "reason": "Valid reason.",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
        "causation_id": None,
        "idempotency_key": None,
    }
    values[field_name] = "   "

    with pytest.raises(ValueError, match=field_name):
        LifecycleTransitionRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "causation_id",
        "idempotency_key",
    ],
)
def test_request_rejects_invalid_optional_string_types(
    field_name: str,
) -> None:
    values = {
        "project_id": "project-001",
        "expected_version": 1,
        "reason": "Valid reason.",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
        "causation_id": None,
        "idempotency_key": None,
    }
    values[field_name] = 123

    with pytest.raises(TypeError, match=field_name):
        LifecycleTransitionRequest(**values)