from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleInitializationRequest,
)


def test_initialization_request_can_be_created():
    request = LifecycleInitializationRequest(
        project_id="project-001",
        operation_id="operation-001",
        correlation_id="correlation-001",
    )

    assert request.project_id == "project-001"
    assert request.operation_id == "operation-001"
    assert request.correlation_id == "correlation-001"
    assert request.causation_id is None
    assert request.idempotency_key is None


def test_initialization_request_accepts_optional_fields():
    request = LifecycleInitializationRequest(
        project_id="project-001",
        operation_id="operation-001",
        correlation_id="correlation-001",
        causation_id="operation-parent",
        idempotency_key="idempotency-001",
    )

    assert request.causation_id == "operation-parent"
    assert request.idempotency_key == "idempotency-001"


def test_initialization_request_is_immutable():
    request = LifecycleInitializationRequest(
        project_id="project-001",
        operation_id="operation-001",
        correlation_id="correlation-001",
    )

    with pytest.raises(FrozenInstanceError):
        request.project_id = "project-002"


@pytest.mark.parametrize(
    "field_name",
    ["project_id", "operation_id", "correlation_id"],
)
def test_initialization_request_rejects_empty_required_fields(field_name):
    values = {
        "project_id": "project-001",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
    }
    values[field_name] = " "

    with pytest.raises(ValueError):
        LifecycleInitializationRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    ["project_id", "operation_id", "correlation_id"],
)
def test_initialization_request_rejects_invalid_required_field_types(field_name):
    values = {
        "project_id": "project-001",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
    }
    values[field_name] = 123

    with pytest.raises(TypeError):
        LifecycleInitializationRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    ["causation_id", "idempotency_key"],
)
def test_initialization_request_rejects_empty_optional_fields(field_name):
    values = {
        "project_id": "project-001",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
        field_name: " ",
    }

    with pytest.raises(ValueError):
        LifecycleInitializationRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    ["causation_id", "idempotency_key"],
)
def test_initialization_request_rejects_invalid_optional_field_types(field_name):
    values = {
        "project_id": "project-001",
        "operation_id": "operation-001",
        "correlation_id": "correlation-001",
        field_name: 123,
    }

    with pytest.raises(TypeError):
        LifecycleInitializationRequest(**values)