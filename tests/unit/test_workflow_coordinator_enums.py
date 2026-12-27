import pytest

from ai_software_development_team.application.workflow_coordinator.enums import (
    CoordinationStatus,
    WorkflowActionDispatchStatus,
    WorkflowActionNonDispatchReason,
    WorkflowActionOutcomeStatus,
    WorkflowActionStatus,
    WorkflowActionType,
    WorkflowConditionType,
    WorkflowEvaluationOutcome,
    WorkflowEvaluationSourceStatus,
    WorkflowTriggerType,
)


@pytest.mark.parametrize(
    ("enum_type", "expected_values"),
    [
        (
            WorkflowTriggerType,
            (
                "USER_REQUEST",
                "INTERNAL_REQUEST",
                "PROJECT_EVENT",
                "TASK_EVENT",
                "APPROVAL_EVENT",
                "EXECUTION_EVENT",
                "RECOVERY",
            ),
        ),
        (
            CoordinationStatus,
            (
                "PENDING",
                "EVALUATING",
                "PLANNED",
                "WAITING",
                "BLOCKED",
                "COMPLETED",
                "FAILED",
                "UNKNOWN",
            ),
        ),
        (
            WorkflowActionType,
            (
                "INVOKE_AGENT",
                "CREATE_TASK",
                "ACTIVATE_TASK",
                "REQUEST_APPROVAL",
                "REQUEST_PHASE_TRANSITION",
                "REQUEST_STATUS_TRANSITION",
                "COORDINATE_EXECUTION",
                "WAIT_FOR_CONDITION",
                "REQUEST_INTERVENTION",
                "REEVALUATE_WORKFLOW",
            ),
        ),
        (
            WorkflowActionStatus,
            (
                "PROPOSED",
                "DISPATCHED",
                "PENDING",
                "COMPLETED",
                "WAITING",
                "BLOCKED",
                "REJECTED",
                "FAILED",
                "UNKNOWN",
                "SUPERSEDED",
                "CANCELLED",
            ),
        ),
        (
            WorkflowActionDispatchStatus,
            (
                "NOT_DISPATCHED",
                "DISPATCHED",
            ),
        ),
        (
            WorkflowActionNonDispatchReason,
            (
                "AUTHORIZATION_REJECTED",
                "ADMISSION_REJECTED",
                "DEFERRED",
                "SUPERSEDED",
                "CANCELLED",
            ),
        ),
        (
            WorkflowActionOutcomeStatus,
            (
                "PENDING",
                "COMPLETED",
                "WAITING",
                "BLOCKED",
                "REJECTED",
                "FAILED",
                "UNKNOWN",
            ),
        ),
        (
            WorkflowConditionType,
            (
                "PREREQUISITE_PENDING",
                "TASK_DEPENDENCY_PENDING",
                "APPROVAL_PENDING",
                "RESOURCE_UNAVAILABLE",
                "PROJECT_PAUSED",
                "PROJECT_BLOCKED",
                "EMERGENCY_STOP_ACTIVE",
                "INFORMATION_UNAVAILABLE",
                "STATE_INCONSISTENCY",
                "EXTERNAL_INTERVENTION_REQUIRED",
            ),
        ),
        (
            WorkflowEvaluationOutcome,
            (
                "ACTIONS_AVAILABLE",
                "WAITING",
                "BLOCKED",
                "NO_ACTION_REQUIRED",
                "INTERVENTION_REQUIRED",
                "INFORMATION_INCOMPLETE",
            ),
        ),
    ],
)
def test_enum_contains_exact_contract_values(enum_type, expected_values):
    actual_values = tuple(member.value for member in enum_type)

    assert actual_values == expected_values


@pytest.mark.parametrize(
    "enum_type",
    [
        WorkflowTriggerType,
        CoordinationStatus,
        WorkflowActionType,
        WorkflowActionStatus,
        WorkflowActionDispatchStatus,
        WorkflowActionNonDispatchReason,
        WorkflowActionOutcomeStatus,
        WorkflowConditionType,
        WorkflowEvaluationOutcome,
    ],
)
def test_enum_values_are_strings(enum_type):
    for member in enum_type:
        assert isinstance(member, str)
        assert member == member.value


@pytest.mark.parametrize(
    ("enum_type", "value"),
    [
        (WorkflowTriggerType, "USER_REQUEST"),
        (CoordinationStatus, "PENDING"),
        (WorkflowActionType, "CREATE_TASK"),
        (WorkflowActionStatus, "PROPOSED"),
        (WorkflowActionDispatchStatus, "DISPATCHED"),
        (WorkflowActionNonDispatchReason, "DEFERRED"),
        (WorkflowActionOutcomeStatus, "UNKNOWN"),
        (WorkflowConditionType, "APPROVAL_PENDING"),
        (WorkflowEvaluationOutcome, "ACTIONS_AVAILABLE"),
    ],
)
def test_enum_can_be_created_from_string_value(enum_type, value):
    assert enum_type(value).value == value


@pytest.mark.parametrize(
    "value",
    [
        "AVAILABLE",
        "PARTIAL",
        "UNAVAILABLE",
    ],
)
def test_workflow_evaluation_source_status_values(value: str) -> None:
    assert WorkflowEvaluationSourceStatus(value).value == value