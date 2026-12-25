
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.shared import (
    PlatformError,
    PlatformErrorCategory,
)
from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransition,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    LifecycleOperationStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.results import (
    LifecycleTransitionResult,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
    WorkflowStateSnapshot,
)


@pytest.fixture
def valid_snapshot():
    timestamp = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)

    return WorkflowStateSnapshot(
        project_id="project-001",
        current_phase=ProjectPhase.IMPLEMENTATION,
        operational_status=ProjectOperationalStatus.ACTIVE,
        version=1,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard-lifecycle",
            policy_version="1.0",
        ),
        created_at=timestamp,
        updated_at=timestamp,
    )


@pytest.fixture
def valid_transition():
    return LifecycleTransition(
        dimension=LifecycleDimension.PHASE,
        previous_value=ProjectPhase.IMPLEMENTATION,
        new_value=ProjectPhase.VALIDATION,
    )


@pytest.fixture
def valid_error():
    return PlatformError(
        code="WORKFLOW_TRANSITION_REJECTED",
        category=PlatformErrorCategory.BUSINESS_REJECTION,
        message="The requested transition is not permitted.",
    )


def test_successful_transition_result(
    valid_snapshot,
    valid_transition,
):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-001",
        workflow_state=valid_snapshot,
        transition=valid_transition,
        error=None,
    )

    assert result.status == LifecycleOperationStatus.SUCCESS
    assert result.operation_id == "operation-001"
    assert result.workflow_state == valid_snapshot
    assert result.transition == valid_transition
    assert result.error is None


def test_successful_no_op_result(valid_snapshot):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-002",
        workflow_state=valid_snapshot,
        transition=None,
        error=None,
    )

    assert result.status == LifecycleOperationStatus.SUCCESS
    assert result.workflow_state == valid_snapshot
    assert result.transition is None
    assert result.error is None


def test_rejected_transition_result(
    valid_snapshot,
    valid_error,
):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.REJECTED,
        operation_id="operation-003",
        workflow_state=valid_snapshot,
        transition=None,
        error=valid_error,
    )

    assert result.status == LifecycleOperationStatus.REJECTED
    assert result.workflow_state == valid_snapshot
    assert result.transition is None
    assert result.error == valid_error


def test_failed_transition_result(valid_error):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.FAILED,
        operation_id="operation-004",
        workflow_state=None,
        transition=None,
        error=valid_error,
    )

    assert result.status == LifecycleOperationStatus.FAILED
    assert result.workflow_state is None
    assert result.transition is None
    assert result.error == valid_error




def test_unknown_transition_result_accepts_all_optional_fields_as_none():
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.UNKNOWN,
        operation_id="operation-005",
        workflow_state=None,
        transition=None,
        error=None,
    )

    assert result.status == LifecycleOperationStatus.UNKNOWN
    assert result.workflow_state is None
    assert result.transition is None
    assert result.error is None


def test_unknown_result_can_include_available_information(
    valid_snapshot,
    valid_transition,
    valid_error,
):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.UNKNOWN,
        operation_id="operation-006",
        workflow_state=valid_snapshot,
        transition=valid_transition,
        error=valid_error,
    )

    assert result.status == LifecycleOperationStatus.UNKNOWN
    assert result.workflow_state == valid_snapshot
    assert result.transition == valid_transition
    assert result.error == valid_error


def test_successful_result_requires_workflow_state(valid_transition):
    with pytest.raises(ValueError):
        LifecycleTransitionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id="operation-007",
            workflow_state=None,
            transition=valid_transition,
            error=None,
        )


def test_successful_result_rejects_error(
    valid_snapshot,
    valid_error,
):
    with pytest.raises(ValueError):
        LifecycleTransitionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id="operation-008",
            workflow_state=valid_snapshot,
            transition=None,
            error=valid_error,
        )


@pytest.mark.parametrize(
    "status",
    [
        LifecycleOperationStatus.REJECTED,
        LifecycleOperationStatus.FAILED,
    ],
)
def test_rejected_or_failed_result_requires_error(status):
    with pytest.raises(ValueError):
        LifecycleTransitionResult(
            status=status,
            operation_id="operation-009",
            workflow_state=None,
            transition=None,
            error=None,
        )


@pytest.mark.parametrize(
    "status",
    [
        LifecycleOperationStatus.REJECTED,
        LifecycleOperationStatus.FAILED,
    ],
)
def test_rejected_or_failed_result_cannot_contain_transition(
    status,
    valid_transition,
    valid_error,
):
    with pytest.raises(ValueError):
        LifecycleTransitionResult(
            status=status,
            operation_id="operation-010",
            workflow_state=None,
            transition=valid_transition,
            error=valid_error,
        )


def test_result_rejects_empty_operation_id(valid_snapshot):
    with pytest.raises(ValueError):
        LifecycleTransitionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id=" ",
            workflow_state=valid_snapshot,
            transition=None,
            error=None,
        )


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("status", "SUCCESS"),
        ("workflow_state", "invalid"),
        ("transition", "invalid"),
        ("error", "invalid"),
    ],
)
def test_result_rejects_invalid_field_types(
    valid_snapshot,
    field_name,
    value,
):
    values = {
        "status": LifecycleOperationStatus.SUCCESS,
        "operation_id": "operation-011",
        "workflow_state": valid_snapshot,
        "transition": None,
        "error": None,
    }
    values[field_name] = value

    with pytest.raises(TypeError):
        LifecycleTransitionResult(**values)


def test_result_is_immutable(valid_snapshot):
    result = LifecycleTransitionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-012",
        workflow_state=valid_snapshot,
        transition=None,
        error=None,
    )

    with pytest.raises(FrozenInstanceError):
        result.operation_id = "operation-modified"
