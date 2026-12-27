
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime, timedelta, timezone

import pytest

from ai_software_development_team.application.workflow_coordinator.contracts import (
    WorkflowCondition,
    WorkflowCoordinationRequest,
    WorkflowCoordinationSnapshot,
    WorkflowEvaluation,
    WorkflowEvaluationSourceObservation,
)
from ai_software_development_team.application.workflow_coordinator.enums import (
    CoordinationStatus,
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


