
from dataclasses import FrozenInstanceError, replace
from datetime import UTC, datetime, timedelta, timezone

import pytest

from ai_software_development_team.application.workflow_coordinator.contracts import (
    WorkflowAction,
    WorkflowActionOutcomeRequest,
    WorkflowActionPlan,
    WorkflowActionResult,
    WorkflowCondition,
    WorkflowCoordinationRequest,
    WorkflowCoordinationResult,
    WorkflowCoordinationSnapshot,
    WorkflowEvaluation,
    WorkflowEvaluationSourceObservation,
)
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
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


def create_valid_request() -> WorkflowCoordinationRequest:
    return WorkflowCoordinationRequest(
        project_id="project-001",
        trigger_type=WorkflowTriggerType.USER_REQUEST,
        trigger_reference=None,
        correlation_id="correlation-001",
        causation_id=None,
        requested_by="user-001",
        operation_id="operation-001",
        idempotency_key="idempotency-001",
        contract_version="0.2",
    )


def create_valid_snapshot() -> WorkflowCoordinationSnapshot:
    now = datetime.now(UTC)

    return WorkflowCoordinationSnapshot(
        coordination_id="coordination-001",
        project_id="project-001",
        trigger_type=WorkflowTriggerType.USER_REQUEST,
        trigger_reference=None,
        status=CoordinationStatus.PENDING,
        evaluation_outcome=None,
        correlation_id="correlation-001",
        causation_id=None,
        operation_id="operation-001",
        created_at=now,
        updated_at=now,
        completed_at=None,
        version=1,
        error=None,
    )


def test_workflow_coordination_request_can_be_created():
    request = create_valid_request()

    assert request.project_id == "project-001"
    assert request.trigger_type is WorkflowTriggerType.USER_REQUEST
    assert request.requested_by == "user-001"
    assert request.operation_id == "operation-001"
    assert request.idempotency_key == "idempotency-001"


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "correlation_id",
        "requested_by",
        "operation_id",
        "idempotency_key",
        "contract_version",
    ],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_request_rejects_empty_required_strings(field_name, value):
    values = {
        "project_id": "project-001",
        "trigger_type": WorkflowTriggerType.USER_REQUEST,
        "trigger_reference": None,
        "correlation_id": "correlation-001",
        "causation_id": None,
        "requested_by": "user-001",
        "operation_id": "operation-001",
        "idempotency_key": "idempotency-001",
        "contract_version": "0.2",
    }
    values[field_name] = value

    with pytest.raises(ValueError):
        WorkflowCoordinationRequest(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "correlation_id",
        "requested_by",
        "operation_id",
        "idempotency_key",
        "contract_version",
    ],
)
def test_request_rejects_invalid_required_string_types(field_name):
    values = {
        "project_id": "project-001",
        "trigger_type": WorkflowTriggerType.USER_REQUEST,
        "trigger_reference": None,
        "correlation_id": "correlation-001",
        "causation_id": None,
        "requested_by": "user-001",
        "operation_id": "operation-001",
        "idempotency_key": "idempotency-001",
        "contract_version": "0.2",
    }
    values[field_name] = 123

    with pytest.raises(TypeError):
        WorkflowCoordinationRequest(**values)


def test_request_rejects_invalid_trigger_type():
    with pytest.raises(TypeError):
        WorkflowCoordinationRequest(
            project_id="project-001",
            trigger_type="USER_REQUEST",
            trigger_reference=None,
            correlation_id="correlation-001",
            causation_id=None,
            requested_by="user-001",
            operation_id="operation-001",
            idempotency_key="idempotency-001",
            contract_version="0.2",
        )


@pytest.mark.parametrize("field_name", ["trigger_reference", "causation_id"])
@pytest.mark.parametrize("value", ["", "   "])
def test_request_rejects_empty_optional_strings(field_name, value):
    values = {
        "project_id": "project-001",
        "trigger_type": WorkflowTriggerType.USER_REQUEST,
        "trigger_reference": None,
        "correlation_id": "correlation-001",
        "causation_id": None,
        "requested_by": "user-001",
        "operation_id": "operation-001",
        "idempotency_key": "idempotency-001",
        "contract_version": "0.2",
    }
    values[field_name] = value

    with pytest.raises(ValueError):
        WorkflowCoordinationRequest(**values)


def test_request_is_immutable():
    request = create_valid_request()

    with pytest.raises(FrozenInstanceError):
        request.project_id = "another-project"


def test_workflow_coordination_snapshot_can_be_created():
    snapshot = create_valid_snapshot()

    assert snapshot.coordination_id == "coordination-001"
    assert snapshot.project_id == "project-001"
    assert snapshot.status is CoordinationStatus.PENDING
    assert snapshot.evaluation_outcome is None
    assert snapshot.version == 1


def test_snapshot_accepts_platform_error():
    error = PlatformError(
        code="INTERNAL_ERROR",
        category=PlatformErrorCategory.INTERNAL,
        message="An internal error occurred.",
    )

    snapshot = create_valid_snapshot()
    snapshot = WorkflowCoordinationSnapshot(
        **{
            **snapshot.__dict__,
            "error": error,
        }
    )

    assert snapshot.error is error


@pytest.mark.parametrize(
    "field_name",
    [
        "coordination_id",
        "project_id",
        "correlation_id",
        "operation_id",
    ],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_snapshot_rejects_empty_required_strings(field_name, value):
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, field_name: value}

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_invalid_status():
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, "status": "PENDING"}

    with pytest.raises(TypeError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_invalid_evaluation_outcome():
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, "evaluation_outcome": "WAITING"}

    with pytest.raises(TypeError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_invalid_error_type():
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, "error": "some error"}

    with pytest.raises(TypeError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_naive_created_at():
    snapshot = create_valid_snapshot()
    values = {
        **snapshot.__dict__,
        "created_at": datetime(2026, 12, 27, 12, 0),
    }

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_naive_updated_at():
    snapshot = create_valid_snapshot()
    values = {
        **snapshot.__dict__,
        "updated_at": datetime(2026, 12, 27, 12, 0),
    }

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_naive_completed_at():
    snapshot = create_valid_snapshot()
    values = {
        **snapshot.__dict__,
        "status": CoordinationStatus.COMPLETED,
        "completed_at": datetime(2026, 12, 27, 12, 0),
    }

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_updated_at_before_created_at():
    snapshot = create_valid_snapshot()
    values = {
        **snapshot.__dict__,
        "created_at": datetime(2026, 12, 27, 13, 0, tzinfo=UTC),
        "updated_at": datetime(2026, 12, 27, 12, 0, tzinfo=UTC),
    }

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_rejects_completed_at_for_non_completed_status():
    snapshot = create_valid_snapshot()
    values = {
        **snapshot.__dict__,
        "completed_at": datetime.now(UTC),
    }

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


@pytest.mark.parametrize("version", [0, -1])
def test_snapshot_rejects_non_positive_version(version):
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, "version": version}

    with pytest.raises(ValueError):
        WorkflowCoordinationSnapshot(**values)


@pytest.mark.parametrize("version", [True, 1.5, "1"])
def test_snapshot_rejects_invalid_version_type(version):
    snapshot = create_valid_snapshot()
    values = {**snapshot.__dict__, "version": version}

    with pytest.raises(TypeError):
        WorkflowCoordinationSnapshot(**values)


def test_snapshot_is_immutable():
    snapshot = create_valid_snapshot()

    with pytest.raises(FrozenInstanceError):
        snapshot.status = CoordinationStatus.COMPLETED


def create_valid_source_observation():
    return WorkflowEvaluationSourceObservation(
        source="TaskService",
        status=WorkflowEvaluationSourceStatus.AVAILABLE,
        observed_at=datetime.now(UTC),
        source_revision="revision-001",
    )


def test_source_observation_can_be_created():
    observation = create_valid_source_observation()

    assert observation.source == "TaskService"
    assert observation.status is WorkflowEvaluationSourceStatus.AVAILABLE
    assert observation.source_revision == "revision-001"


@pytest.mark.parametrize("value", ["", "   "])
def test_source_observation_rejects_empty_source(value):
    observation = create_valid_source_observation()

    with pytest.raises(ValueError):
        WorkflowEvaluationSourceObservation(
            **{**observation.__dict__, "source": value}
        )


def test_source_observation_rejects_invalid_source_type():
    observation = create_valid_source_observation()

    with pytest.raises(TypeError):
        WorkflowEvaluationSourceObservation(
            **{**observation.__dict__, "source": 123}
        )


def test_source_observation_rejects_invalid_status():
    observation = create_valid_source_observation()

    with pytest.raises(TypeError):
        WorkflowEvaluationSourceObservation(
            **{**observation.__dict__, "status": "AVAILABLE"}
        )


def test_source_observation_rejects_naive_datetime():
    observation = create_valid_source_observation()

    with pytest.raises(ValueError):
        WorkflowEvaluationSourceObservation(
            **{
                **observation.__dict__,
                "observed_at": datetime(2026, 12, 27, 12, 0),
            }
        )


def test_source_observation_rejects_non_utc_datetime():
    observation = create_valid_source_observation()

    non_utc = datetime(
        2026, 12, 27, 12, 0,
        tzinfo=timezone(timedelta(hours=2)),
    )

    with pytest.raises(ValueError):
        WorkflowEvaluationSourceObservation(
            **{**observation.__dict__, "observed_at": non_utc}
        )


def test_source_observation_rejects_empty_source_revision():
    observation = create_valid_source_observation()

    with pytest.raises(ValueError):
        WorkflowEvaluationSourceObservation(
            **{**observation.__dict__, "source_revision": " "}
        )


def test_source_observation_accepts_missing_source_revision():
    observation = create_valid_source_observation()

    result = WorkflowEvaluationSourceObservation(
        **{**observation.__dict__, "source_revision": None}
    )

    assert result.source_revision is None


def test_source_observation_is_immutable():
    observation = create_valid_source_observation()

    with pytest.raises(FrozenInstanceError):
        observation.source = "AnotherService"


def create_valid_workflow_condition():
    return WorkflowCondition(
        condition_type=WorkflowConditionType.APPROVAL_PENDING,
        description="An approval is pending.",
        source_reference="approval-001",
        blocking=True,
    )


def create_valid_workflow_evaluation():
    return WorkflowEvaluation(
        evaluation_id="evaluation-001",
        project_id="project-001",
        input_id="input-001",
        outcome=WorkflowEvaluationOutcome.WAITING,
        conditions=(create_valid_workflow_condition(),),
        eligible_task_ids=("task-001", "task-002"),
        required_approvals=("approval-001",),
        evaluated_at=datetime.now(UTC),
        evaluation_version="0.1",
    )


def test_workflow_condition_can_be_created():
    condition = create_valid_workflow_condition()

    assert condition.condition_type is WorkflowConditionType.APPROVAL_PENDING
    assert condition.blocking is True


@pytest.mark.parametrize(
    "field_name",
    ["description", "source_reference"],
)
def test_workflow_condition_rejects_empty_strings(field_name):
    condition = create_valid_workflow_condition()

    with pytest.raises(ValueError):
        WorkflowCondition(
            **{**condition.__dict__, field_name: " "}
        )


def test_workflow_condition_rejects_invalid_condition_type():
    condition = create_valid_workflow_condition()

    with pytest.raises(TypeError):
        WorkflowCondition(
            **{**condition.__dict__, "condition_type": "APPROVAL_PENDING"}
        )


def test_workflow_condition_rejects_invalid_blocking_type():
    condition = create_valid_workflow_condition()

    with pytest.raises(TypeError):
        WorkflowCondition(
            **{**condition.__dict__, "blocking": 1}
        )


def test_workflow_condition_is_immutable():
    condition = create_valid_workflow_condition()

    with pytest.raises(FrozenInstanceError):
        condition.blocking = False


def test_workflow_evaluation_can_be_created():
    evaluation = create_valid_workflow_evaluation()

    assert evaluation.evaluation_id == "evaluation-001"
    assert evaluation.outcome is WorkflowEvaluationOutcome.WAITING
    assert len(evaluation.conditions) == 1
    assert evaluation.eligible_task_ids == ("task-001", "task-002")


@pytest.mark.parametrize(
    "field_name",
    [
        "evaluation_id",
        "project_id",
        "input_id",
        "evaluation_version",
    ],
)
def test_workflow_evaluation_rejects_empty_required_strings(field_name):
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(ValueError):
        WorkflowEvaluation(
            **{**evaluation.__dict__, field_name: " "}
        )


def test_workflow_evaluation_rejects_invalid_outcome():
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(TypeError):
        WorkflowEvaluation(
            **{**evaluation.__dict__, "outcome": "WAITING"}
        )


def test_workflow_evaluation_rejects_invalid_condition():
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(TypeError):
        WorkflowEvaluation(
            **{**evaluation.__dict__, "conditions": ("invalid",)}
        )


@pytest.mark.parametrize(
    "field_name",
    ["eligible_task_ids", "required_approvals"],
)
def test_workflow_evaluation_rejects_mutable_collections(field_name):
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(TypeError):
        WorkflowEvaluation(
            **{**evaluation.__dict__, field_name: ["item-001"]}
        )


@pytest.mark.parametrize(
    "field_name",
    ["eligible_task_ids", "required_approvals"],
)
def test_workflow_evaluation_rejects_duplicate_identifiers(field_name):
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(ValueError):
        WorkflowEvaluation(
            **{**evaluation.__dict__, field_name: ("item-001", "item-001")}
        )


def test_workflow_evaluation_rejects_naive_datetime():
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(ValueError):
        WorkflowEvaluation(
            **{
                **evaluation.__dict__,
                "evaluated_at": datetime(2026, 12, 27, 12, 0),
            }
        )


def test_workflow_evaluation_is_immutable():
    evaluation = create_valid_workflow_evaluation()

    with pytest.raises(FrozenInstanceError):
        evaluation.outcome = WorkflowEvaluationOutcome.BLOCKED


def create_valid_action() -> WorkflowAction:
    return WorkflowAction(
        action_id="action-001",
        action_type=WorkflowActionType.ACTIVATE_TASK,
        project_id="project-001",
        task_id="task-001",
        target_reference=None,
        responsible_component="TaskService",
        parameters={"priority": "HIGH"},
        prerequisites=(),
        idempotency_key="action-idempotency-001",
        originating_coordination_id="coordination-001",
        expected_result="Task activated successfully.",
    )


def test_workflow_action_can_be_created():
    action = create_valid_action()

    assert action.action_id == "action-001"
    assert action.action_type is WorkflowActionType.ACTIVATE_TASK
    assert action.project_id == "project-001"
    assert action.task_id == "task-001"
    assert action.responsible_component == "TaskService"
    assert action.parameters["priority"] == "HIGH"
    assert action.prerequisites == ()


@pytest.mark.parametrize(
    "field_name",
    [
        "action_id",
        "project_id",
        "responsible_component",
        "idempotency_key",
        "originating_coordination_id",
        "expected_result",
    ],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_action_rejects_empty_required_strings(field_name, value):
    action = create_valid_action()
    values = {**action.__dict__, field_name: value}

    with pytest.raises(ValueError):
        WorkflowAction(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "action_id",
        "project_id",
        "responsible_component",
        "idempotency_key",
        "originating_coordination_id",
        "expected_result",
    ],
)
def test_action_rejects_invalid_required_string_types(field_name):
    action = create_valid_action()
    values = {**action.__dict__, field_name: 123}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_invalid_action_type():
    action = create_valid_action()
    values = {**action.__dict__, "action_type": "ACTIVATE_TASK"}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


@pytest.mark.parametrize("field_name", ["task_id", "target_reference"])
@pytest.mark.parametrize("value", ["", "   "])
def test_action_rejects_empty_optional_strings(field_name, value):
    action = create_valid_action()
    values = {**action.__dict__, field_name: value}

    with pytest.raises(ValueError):
        WorkflowAction(**values)


@pytest.mark.parametrize("field_name", ["task_id", "target_reference"])
def test_action_rejects_invalid_optional_string_types(field_name):
    action = create_valid_action()
    values = {**action.__dict__, field_name: 123}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_non_mapping_parameters():
    action = create_valid_action()
    values = {**action.__dict__, "parameters": ["invalid"]}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_non_string_parameter_keys():
    action = create_valid_action()
    values = {**action.__dict__, "parameters": {123: "value"}}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_empty_parameter_keys():
    action = create_valid_action()
    values = {**action.__dict__, "parameters": {" ": "value"}}

    with pytest.raises(ValueError):
        WorkflowAction(**values)


def test_action_rejects_unsupported_parameter_values():
    action = create_valid_action()
    values = {**action.__dict__, "parameters": {"value": object()}}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_parameters_are_immutable():
    action = create_valid_action()

    with pytest.raises(TypeError):
        action.parameters["priority"] = "LOW"


def test_action_parameters_are_defensively_copied():
    parameters = {"priority": "HIGH"}

    action = WorkflowAction(
        **{
            **create_valid_action().__dict__,
            "parameters": parameters,
        }
    )

    parameters["priority"] = "LOW"

    assert action.parameters["priority"] == "HIGH"


def test_action_nested_parameters_are_immutable():
    action = WorkflowAction(
        **{
            **create_valid_action().__dict__,
            "parameters": {
                "configuration": {
                    "enabled": True,
                    "tags": ["python", "agents"],
                }
            },
        }
    )

    with pytest.raises(TypeError):
        action.parameters["configuration"]["enabled"] = False

    assert action.parameters["configuration"]["tags"] == (
        "python",
        "agents",
    )


def test_action_rejects_non_tuple_prerequisites():
    action = create_valid_action()
    values = {**action.__dict__, "prerequisites": ["action-002"]}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_empty_prerequisite_identifiers():
    action = create_valid_action()
    values = {**action.__dict__, "prerequisites": ("action-002", "")}

    with pytest.raises(ValueError):
        WorkflowAction(**values)


def test_action_rejects_invalid_prerequisite_types():
    action = create_valid_action()
    values = {**action.__dict__, "prerequisites": (123,)}

    with pytest.raises(TypeError):
        WorkflowAction(**values)


def test_action_rejects_duplicate_prerequisites():
    action = create_valid_action()
    values = {
        **action.__dict__,
        "prerequisites": ("action-002", "action-002"),
    }

    with pytest.raises(ValueError):
        WorkflowAction(**values)


def test_action_is_immutable():
    action = create_valid_action()

    with pytest.raises(FrozenInstanceError):
        action.project_id = "another-project"


def create_valid_action_plan() -> WorkflowActionPlan:
    return WorkflowActionPlan(
        plan_id="plan-001",
        coordination_id="coordination-001",
        project_id="project-001",
        evaluation_id="evaluation-001",
        actions=(create_valid_action(),),
        created_at=datetime.now(UTC),
        plan_version="0.1",
    )


def test_workflow_action_plan_accepts_valid_data() -> None:
    plan = create_valid_action_plan()

    assert plan.plan_id == "plan-001"
    assert plan.coordination_id == "coordination-001"
    assert plan.project_id == "project-001"
    assert plan.evaluation_id == "evaluation-001"
    assert len(plan.actions) == 1
    assert plan.plan_version == "0.1"


def test_workflow_action_plan_accepts_empty_actions() -> None:
    plan = replace(create_valid_action_plan(), actions=())

    assert plan.actions == ()


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("plan_id", ""),
        ("coordination_id", ""),
        ("project_id", ""),
        ("evaluation_id", ""),
        ("plan_version", ""),
    ],
)
def test_workflow_action_plan_rejects_empty_required_fields(
    field_name: str,
    value: str,
) -> None:
    with pytest.raises(ValueError):
        replace(create_valid_action_plan(), **{field_name: value})


def test_workflow_action_plan_rejects_non_tuple_actions() -> None:
    action = create_valid_action()

    with pytest.raises(ValueError, match="actions must be a tuple"):
        replace(create_valid_action_plan(), actions=[action])


def test_workflow_action_plan_rejects_invalid_action_items() -> None:
    with pytest.raises(ValueError, match="WorkflowAction instances"):
        replace(create_valid_action_plan(), actions=("invalid",))


def test_workflow_action_plan_rejects_actions_from_another_project() -> None:
    action = replace(create_valid_action(), project_id="project-002")

    with pytest.raises(ValueError, match="plan project"):
        replace(create_valid_action_plan(), actions=(action,))


def test_workflow_action_plan_rejects_duplicate_action_ids() -> None:
    action = create_valid_action()

    with pytest.raises(ValueError, match="must be unique"):
        replace(create_valid_action_plan(), actions=(action, action))


def test_workflow_action_plan_rejects_missing_prerequisite() -> None:
    action = replace(
        create_valid_action(),
        prerequisites=("missing-action",),
    )

    with pytest.raises(ValueError, match="prerequisite"):
        replace(create_valid_action_plan(), actions=(action,))


def test_workflow_action_plan_accepts_valid_dependencies() -> None:
    first_action = create_valid_action()

    second_action = replace(
        first_action,
        action_id="action-002",
        prerequisites=(first_action.action_id,),
    )

    plan = replace(
        create_valid_action_plan(),
        actions=(first_action, second_action),
    )

    assert len(plan.actions) == 2
    assert plan.actions[1].prerequisites == ("action-001",)


def test_workflow_action_plan_rejects_cyclic_dependencies() -> None:
    first_action = replace(
        create_valid_action(),
        action_id="action-001",
        prerequisites=("action-002",),
    )

    second_action = replace(
        create_valid_action(),
        action_id="action-002",
        prerequisites=("action-001",),
    )

    with pytest.raises(ValueError, match="cycles"):
        replace(
            create_valid_action_plan(),
            actions=(first_action, second_action),
        )


def test_workflow_action_plan_rejects_naive_created_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        replace(
            create_valid_action_plan(),
            created_at=datetime(2026, 12, 28, 12, 0, 0),
        )


def create_valid_action_outcome_request() -> WorkflowActionOutcomeRequest:
    return WorkflowActionOutcomeRequest(
        outcome_id="outcome-001",
        coordination_id="coordination-001",
        action_id="action-001",
        dispatch_status=WorkflowActionDispatchStatus.DISPATCHED,
        non_dispatch_reason=None,
        operation_reference="operation-001",
        outcome_status=WorkflowActionOutcomeStatus.COMPLETED,
        error=None,
        observed_at=datetime.now(UTC),
        correlation_id="correlation-001",
        causation_id="causation-001",
    )


def test_workflow_action_outcome_request_accepts_dispatched_action() -> None:
    request = create_valid_action_outcome_request()

    assert request.dispatch_status is WorkflowActionDispatchStatus.DISPATCHED
    assert request.operation_reference == "operation-001"
    assert request.outcome_status is WorkflowActionOutcomeStatus.COMPLETED


def test_workflow_action_outcome_request_accepts_not_dispatched_action() -> None:
    request = WorkflowActionOutcomeRequest(
        outcome_id="outcome-002",
        coordination_id="coordination-001",
        action_id="action-001",
        dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
        non_dispatch_reason=WorkflowActionNonDispatchReason.AUTHORIZATION_REJECTED,
        operation_reference=None,
        outcome_status=None,
        error=None,
        observed_at=datetime.now(UTC),
        correlation_id="correlation-001",
        causation_id=None,
    )

    assert request.dispatch_status is WorkflowActionDispatchStatus.NOT_DISPATCHED
    assert request.non_dispatch_reason is (
        WorkflowActionNonDispatchReason.AUTHORIZATION_REJECTED
    )
    assert request.operation_reference is None
    assert request.outcome_status is None


@pytest.mark.parametrize(
    "field_name",
    ["outcome_id", "coordination_id", "action_id", "correlation_id"],
)
def test_workflow_action_outcome_request_rejects_empty_required_fields(
    field_name: str,
) -> None:
    with pytest.raises(ValueError):
        replace(
            create_valid_action_outcome_request(),
            **{field_name: ""},
        )


def test_workflow_action_outcome_request_rejects_missing_non_dispatch_reason() -> None:
    with pytest.raises(ValueError, match="non_dispatch_reason is required"):
        replace(
            create_valid_action_outcome_request(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=None,
            operation_reference=None,
            outcome_status=None,
        )


def test_workflow_action_outcome_request_rejects_operation_reference_when_not_dispatched() -> None:
    with pytest.raises(ValueError, match="operation_reference must be None"):
        replace(
            create_valid_action_outcome_request(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
        )


def test_workflow_action_outcome_request_rejects_outcome_when_not_dispatched() -> None:
    with pytest.raises(ValueError, match="outcome_status must be None"):
        replace(
            create_valid_action_outcome_request(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
            operation_reference=None,
        )


def test_workflow_action_outcome_request_rejects_non_dispatch_reason_when_dispatched() -> None:
    with pytest.raises(ValueError, match="non_dispatch_reason must be None"):
        replace(
            create_valid_action_outcome_request(),
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
        )


def test_workflow_action_outcome_request_rejects_missing_operation_reference() -> None:
    with pytest.raises(ValueError, match="operation_reference is required"):
        replace(
            create_valid_action_outcome_request(),
            operation_reference=None,
        )


def test_workflow_action_outcome_request_rejects_missing_outcome_status() -> None:
    with pytest.raises(ValueError, match="outcome_status is required"):
        replace(
            create_valid_action_outcome_request(),
            outcome_status=None,
        )


def test_workflow_action_outcome_request_rejects_empty_operation_reference() -> None:
    with pytest.raises(ValueError, match="operation_reference must be a non-empty string"):
        replace(
            create_valid_action_outcome_request(),
            operation_reference=" ",
        )


def test_workflow_action_outcome_request_rejects_empty_causation_id() -> None:
    with pytest.raises(ValueError, match="causation_id must be a non-empty string"):
        replace(
            create_valid_action_outcome_request(),
            causation_id=" ",
        )


def test_workflow_action_outcome_request_rejects_invalid_dispatch_status() -> None:
    with pytest.raises(ValueError, match="dispatch_status"):
        replace(
            create_valid_action_outcome_request(),
            dispatch_status="DISPATCHED",
        )


def test_workflow_action_outcome_request_rejects_invalid_non_dispatch_reason() -> None:
    with pytest.raises(ValueError, match="non_dispatch_reason"):
        replace(
            create_valid_action_outcome_request(),
            non_dispatch_reason="DEFERRED",
        )


def test_workflow_action_outcome_request_rejects_invalid_outcome_status() -> None:
    with pytest.raises(ValueError, match="outcome_status"):
        replace(
            create_valid_action_outcome_request(),
            outcome_status="COMPLETED",
        )


def test_workflow_action_outcome_request_rejects_naive_observed_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware"):
        replace(
            create_valid_action_outcome_request(),
            observed_at=datetime(2026, 12, 28, 12, 0, 0),
        )


def test_workflow_action_outcome_request_accepts_unknown_outcome() -> None:
    request = replace(
        create_valid_action_outcome_request(),
        outcome_status=WorkflowActionOutcomeStatus.UNKNOWN,
    )

    assert request.outcome_status is WorkflowActionOutcomeStatus.UNKNOWN



def create_valid_workflow_action_result() -> WorkflowActionResult:
    return WorkflowActionResult(
        outcome_id="outcome-001",
        coordination_id="coordination-001",
        action_id="action-001",
        dispatch_status=WorkflowActionDispatchStatus.DISPATCHED,
        non_dispatch_reason=None,
        status=WorkflowActionStatus.COMPLETED,
        operation_reference="operation-001",
        error=None,
        observed_at=datetime.now(UTC),
        correlation_id="correlation-001",
        causation_id="causation-001",
    )


def test_workflow_action_result_accepts_dispatched_action() -> None:
    result = create_valid_workflow_action_result()

    assert result.outcome_id == "outcome-001"
    assert result.dispatch_status is WorkflowActionDispatchStatus.DISPATCHED
    assert result.status is WorkflowActionStatus.COMPLETED
    assert result.operation_reference == "operation-001"


def test_workflow_action_result_accepts_not_dispatched_action() -> None:
    result = WorkflowActionResult(
        outcome_id="outcome-002",
        coordination_id="coordination-001",
        action_id="action-001",
        dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
        non_dispatch_reason=WorkflowActionNonDispatchReason.AUTHORIZATION_REJECTED,
        status=WorkflowActionStatus.REJECTED,
        operation_reference=None,
        error=None,
        observed_at=datetime.now(UTC),
        correlation_id="correlation-001",
        causation_id=None,
    )

    assert result.dispatch_status is WorkflowActionDispatchStatus.NOT_DISPATCHED
    assert result.non_dispatch_reason is (
        WorkflowActionNonDispatchReason.AUTHORIZATION_REJECTED
    )
    assert result.status is WorkflowActionStatus.REJECTED
    assert result.operation_reference is None


@pytest.mark.parametrize(
    "field_name",
    ["outcome_id", "coordination_id", "action_id", "correlation_id"],
)
def test_workflow_action_result_rejects_empty_required_fields(
    field_name: str,
) -> None:
    with pytest.raises(ValueError, match="must not be empty"):
        replace(
            create_valid_workflow_action_result(),
            **{field_name: ""},
        )


def test_workflow_action_result_rejects_invalid_dispatch_status() -> None:
    with pytest.raises(TypeError, match="dispatch_status"):
        replace(
            create_valid_workflow_action_result(),
            dispatch_status="DISPATCHED",
        )


def test_workflow_action_result_rejects_invalid_non_dispatch_reason() -> None:
    with pytest.raises(TypeError, match="non_dispatch_reason"):
        replace(
            create_valid_workflow_action_result(),
            non_dispatch_reason="DEFERRED",
        )


def test_workflow_action_result_rejects_invalid_status() -> None:
    with pytest.raises(TypeError, match="status"):
        replace(
            create_valid_workflow_action_result(),
            status="COMPLETED",
        )


def test_workflow_action_result_rejects_missing_non_dispatch_reason() -> None:
    with pytest.raises(ValueError, match="non_dispatch_reason is required"):
        replace(
            create_valid_workflow_action_result(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=None,
            operation_reference=None,
            status=WorkflowActionStatus.REJECTED,
        )


def test_workflow_action_result_rejects_operation_reference_when_not_dispatched() -> None:
    with pytest.raises(ValueError, match="operation_reference must be None"):
        replace(
            create_valid_workflow_action_result(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
            status=WorkflowActionStatus.WAITING,
        )


def test_workflow_action_result_rejects_completed_status_when_not_dispatched() -> None:
    with pytest.raises(ValueError, match="cannot have COMPLETED status"):
        replace(
            create_valid_workflow_action_result(),
            dispatch_status=WorkflowActionDispatchStatus.NOT_DISPATCHED,
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
            operation_reference=None,
        )


def test_workflow_action_result_rejects_non_dispatch_reason_when_dispatched() -> None:
    with pytest.raises(ValueError, match="non_dispatch_reason must be None"):
        replace(
            create_valid_workflow_action_result(),
            non_dispatch_reason=WorkflowActionNonDispatchReason.DEFERRED,
        )


def test_workflow_action_result_rejects_missing_operation_reference() -> None:
    with pytest.raises(ValueError, match="operation_reference is required"):
        replace(
            create_valid_workflow_action_result(),
            operation_reference=None,
        )


def test_workflow_action_result_rejects_empty_operation_reference() -> None:
    with pytest.raises(ValueError, match="operation_reference must not be empty"):
        replace(
            create_valid_workflow_action_result(),
            operation_reference=" ",
        )


def test_workflow_action_result_rejects_empty_causation_id() -> None:
    with pytest.raises(ValueError, match="causation_id must not be empty"):
        replace(
            create_valid_workflow_action_result(),
            causation_id=" ",
        )


def test_workflow_action_result_rejects_naive_observed_at() -> None:
    with pytest.raises(ValueError, match="timezone-aware UTC"):
        replace(
            create_valid_workflow_action_result(),
            observed_at=datetime(2026, 12, 30, 12, 0, 0),
        )


def test_workflow_action_result_accepts_unknown_status() -> None:
    result = replace(
        create_valid_workflow_action_result(),
        status=WorkflowActionStatus.UNKNOWN,
    )

    assert result.status is WorkflowActionStatus.UNKNOWN


def test_workflow_action_result_preserves_observation_identity() -> None:
    first_result = create_valid_workflow_action_result()

    second_result = replace(
        first_result,
        outcome_id="outcome-002",
        status=WorkflowActionStatus.UNKNOWN,
        observed_at=datetime.now(UTC),
    )

    assert first_result.outcome_id == "outcome-001"
    assert first_result.status is WorkflowActionStatus.COMPLETED
    assert second_result.outcome_id == "outcome-002"
    assert second_result.status is WorkflowActionStatus.UNKNOWN
    assert first_result is not second_result


def test_workflow_coordination_result_accepts_valid_data() -> None:
    action_plan = create_valid_action_plan()
    action_result = replace(
        create_valid_workflow_action_result(),
        coordination_id=action_plan.coordination_id,
    )

    result = WorkflowCoordinationResult(
        coordination_id=action_plan.coordination_id,
        project_id=action_plan.project_id,
        status=CoordinationStatus.PLANNED,
        evaluation=None,
        action_plan=action_plan,
        action_results=(action_result,),
        message="Coordination plan created.",
    )

    assert result.coordination_id == action_plan.coordination_id
    assert result.project_id == action_plan.project_id
    assert result.status is CoordinationStatus.PLANNED
    assert result.action_plan is action_plan
    assert result.action_results == (action_result,)
    assert result.message == "Coordination plan created."


def test_workflow_coordination_result_accepts_empty_optional_data() -> None:
    result = WorkflowCoordinationResult(
        coordination_id="coordination-001",
        project_id="project-001",
        status=CoordinationStatus.PENDING,
        evaluation=None,
        action_plan=None,
        action_results=(),
        message=None,
    )

    assert result.evaluation is None
    assert result.action_plan is None
    assert result.action_results == ()
    assert result.message is None


@pytest.mark.parametrize(
    "coordination_id",
    ["", " ", None, 123],
)
def test_workflow_coordination_result_rejects_invalid_coordination_id(
    coordination_id: object,
) -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id=coordination_id,
            project_id="project-001",
            status=CoordinationStatus.PENDING,
            evaluation=None,
            action_plan=None,
            action_results=(),
            message=None,
        )


@pytest.mark.parametrize(
    "project_id",
    ["", " ", None, 123],
)
def test_workflow_coordination_result_rejects_invalid_project_id(
    project_id: object,
) -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id=project_id,
            status=CoordinationStatus.PENDING,
            evaluation=None,
            action_plan=None,
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_status() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status="PLANNED",
            evaluation=None,
            action_plan=None,
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_evaluation_type() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation="invalid",
            action_plan=None,
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_action_plan_type() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan="invalid",
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_action_results_type() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=None,
            action_results=[],
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_action_result_item() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=None,
            action_results=("invalid",),
            message=None,
        )


def test_workflow_coordination_result_rejects_invalid_message() -> None:
    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="coordination-001",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=None,
            action_results=(),
            message=123,
        )


def test_workflow_coordination_result_rejects_action_plan_coordination_mismatch() -> None:
    action_plan = create_valid_action_plan()

    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="different-coordination",
            project_id=action_plan.project_id,
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=action_plan,
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_action_plan_project_mismatch() -> None:
    action_plan = create_valid_action_plan()

    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id=action_plan.coordination_id,
            project_id="different-project",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=action_plan,
            action_results=(),
            message=None,
        )


def test_workflow_coordination_result_rejects_action_result_coordination_mismatch() -> None:
    action_result = create_valid_workflow_action_result()

    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id="different-coordination",
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=None,
            action_results=(action_result,),
            message=None,
        )


def test_workflow_coordination_result_rejects_duplicate_outcome_ids() -> None:
    action_result = create_valid_workflow_action_result()

    with pytest.raises(ValueError):
        WorkflowCoordinationResult(
            coordination_id=action_result.coordination_id,
            project_id="project-001",
            status=CoordinationStatus.PLANNED,
            evaluation=None,
            action_plan=None,
            action_results=(action_result, action_result),
            message=None,
        )


def test_workflow_coordination_result_is_immutable() -> None:
    result = WorkflowCoordinationResult(
        coordination_id="coordination-001",
        project_id="project-001",
        status=CoordinationStatus.PENDING,
        evaluation=None,
        action_plan=None,
        action_results=(),
        message=None,
    )

    with pytest.raises(FrozenInstanceError):
        result.status = CoordinationStatus.COMPLETED