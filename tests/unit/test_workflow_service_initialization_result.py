from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.results import (
    LifecycleInitializationResult,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
    WorkflowStateSnapshot,
)


@pytest.fixture
def workflow_state() -> WorkflowStateSnapshot:
    now = datetime.now(UTC)

    return WorkflowStateSnapshot(
        project_id="project-001",
        current_phase=ProjectPhase.INITIATION,
        operational_status=ProjectOperationalStatus.ACTIVE,
        version=1,
        policy_reference=LifecyclePolicyReference(
            policy_id="default-policy",
            policy_version="1.0",
        ),
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def platform_error() -> PlatformError:
    return PlatformError(
        code="WORKFLOW_INITIALIZATION_FAILED",
        category=PlatformErrorCategory.INTERNAL,
        message="Workflow initialization failed.",
    )


def test_initialization_result_accepts_valid_data(
    workflow_state: WorkflowStateSnapshot,
) -> None:
    result = LifecycleInitializationResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-001",
        workflow_state=workflow_state,
        error=None,
    )

    assert result.status is LifecycleOperationStatus.SUCCESS
    assert result.operation_id == "operation-001"
    assert result.workflow_state is workflow_state
    assert result.error is None


def test_initialization_result_accepts_optional_fields_as_none() -> None:
    result = LifecycleInitializationResult(
        status=LifecycleOperationStatus.UNKNOWN,
        operation_id="operation-002",
        workflow_state=None,
        error=None,
    )

    assert result.workflow_state is None
    assert result.error is None


def test_initialization_result_accepts_error(
    platform_error: PlatformError,
) -> None:
    result = LifecycleInitializationResult(
        status=LifecycleOperationStatus.FAILED,
        operation_id="operation-003",
        workflow_state=None,
        error=platform_error,
    )

    assert result.error is platform_error


def test_initialization_result_is_immutable(
    workflow_state: WorkflowStateSnapshot,
) -> None:
    result = LifecycleInitializationResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-004",
        workflow_state=workflow_state,
        error=None,
    )

    with pytest.raises(FrozenInstanceError):
        result.operation_id = "operation-modified"  # type: ignore[misc]


@pytest.mark.parametrize(
    "invalid_status",
    [
        "SUCCESS",
        None,
        1,
    ],
)
def test_initialization_result_rejects_invalid_status(
    invalid_status: object,
) -> None:
    with pytest.raises(TypeError, match="status"):
        LifecycleInitializationResult(
            status=invalid_status,  # type: ignore[arg-type]
            operation_id="operation-005",
            workflow_state=None,
            error=None,
        )


@pytest.mark.parametrize(
    "invalid_operation_id",
    [
        "",
        "   ",
    ],
)
def test_initialization_result_rejects_empty_operation_id(
    invalid_operation_id: str,
) -> None:
    with pytest.raises(ValueError, match="operation_id"):
        LifecycleInitializationResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id=invalid_operation_id,
            workflow_state=None,
            error=None,
        )


def test_initialization_result_rejects_non_string_operation_id() -> None:
    with pytest.raises(TypeError, match="operation_id"):
        LifecycleInitializationResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id=123,  # type: ignore[arg-type]
            workflow_state=None,
            error=None,
        )


def test_initialization_result_rejects_invalid_workflow_state() -> None:
    with pytest.raises(TypeError, match="workflow_state"):
        LifecycleInitializationResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id="operation-006",
            workflow_state="invalid",  # type: ignore[arg-type]
            error=None,
        )


def test_initialization_result_rejects_invalid_error() -> None:
    with pytest.raises(TypeError, match="error"):
        LifecycleInitializationResult(
            status=LifecycleOperationStatus.FAILED,
            operation_id="operation-007",
            workflow_state=None,
            error="invalid",  # type: ignore[arg-type]
        )