

from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime, timedelta
from types import MappingProxyType

from ai_software_development_team.domain.shared.errors import PlatformError

from .enums import (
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


@dataclass(frozen=True)
class WorkflowCoordinationRequest:
    project_id: str
    trigger_type: WorkflowTriggerType
    trigger_reference: str | None
    correlation_id: str
    causation_id: str | None
    requested_by: str
    operation_id: str
    idempotency_key: str
    contract_version: str

    def __post_init__(self) -> None:
        self._validate_non_empty_string("project_id", self.project_id)
        self._validate_non_empty_string("correlation_id", self.correlation_id)
        self._validate_non_empty_string("requested_by", self.requested_by)
        self._validate_non_empty_string("operation_id", self.operation_id)
        self._validate_non_empty_string("idempotency_key", self.idempotency_key)
        self._validate_non_empty_string("contract_version", self.contract_version)

        if not isinstance(self.trigger_type, WorkflowTriggerType):
            raise TypeError("trigger_type must be a WorkflowTriggerType.")

        self._validate_optional_string("trigger_reference", self.trigger_reference)
        self._validate_optional_string("causation_id", self.causation_id)

    @staticmethod
    def _validate_non_empty_string(field_name: str, value: object) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")

        if not value.strip():
            raise ValueError(f"{field_name} must not be empty.")

    @staticmethod
    def _validate_optional_string(field_name: str, value: object) -> None:
        if value is not None:
            WorkflowCoordinationRequest._validate_non_empty_string(
                field_name,
                value,
            )


@dataclass(frozen=True)
class WorkflowCoordinationSnapshot:
    coordination_id: str
    project_id: str
    trigger_type: WorkflowTriggerType
    trigger_reference: str | None
    status: CoordinationStatus
    evaluation_outcome: WorkflowEvaluationOutcome | None
    correlation_id: str
    causation_id: str | None
    operation_id: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    version: int
    error: PlatformError | None

    def __post_init__(self) -> None:
        self._validate_non_empty_string("coordination_id", self.coordination_id)
        self._validate_non_empty_string("project_id", self.project_id)
        self._validate_non_empty_string("correlation_id", self.correlation_id)
        self._validate_non_empty_string("operation_id", self.operation_id)

        if not isinstance(self.trigger_type, WorkflowTriggerType):
            raise TypeError("trigger_type must be a WorkflowTriggerType.")

        if not isinstance(self.status, CoordinationStatus):
            raise TypeError("status must be a CoordinationStatus.")

        if self.evaluation_outcome is not None and not isinstance(
            self.evaluation_outcome,
            WorkflowEvaluationOutcome,
        ):
            raise TypeError(
                "evaluation_outcome must be a WorkflowEvaluationOutcome or None."
            )

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None.")

        self._validate_optional_string("trigger_reference", self.trigger_reference)
        self._validate_optional_string("causation_id", self.causation_id)

        self._validate_aware_datetime("created_at", self.created_at)
        self._validate_aware_datetime("updated_at", self.updated_at)

        if self.completed_at is not None:
            self._validate_aware_datetime("completed_at", self.completed_at)

            if self.status is not CoordinationStatus.COMPLETED:
                raise ValueError(
                    "completed_at requires a COMPLETED coordination status."
                )

        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not precede created_at.")

        if isinstance(self.version, bool) or not isinstance(self.version, int):
            raise TypeError("version must be an integer.")

        if self.version <= 0:
            raise ValueError("version must be positive.")

    @staticmethod
    def _validate_non_empty_string(field_name: str, value: object) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")

        if not value.strip():
            raise ValueError(f"{field_name} must not be empty.")

    @staticmethod
    def _validate_optional_string(field_name: str, value: object) -> None:
        if value is not None:
            WorkflowCoordinationSnapshot._validate_non_empty_string(
                field_name,
                value,
            )

    @staticmethod
    def _validate_aware_datetime(field_name: str, value: object) -> None:
        if not isinstance(value, datetime):
            raise TypeError(f"{field_name} must be a datetime.")

        if value.tzinfo is None or value.utcoffset() is None:
            raise ValueError(f"{field_name} must be timezone-aware.")


@dataclass(frozen=True)
class WorkflowEvaluationSourceObservation:
    source: str
    status: WorkflowEvaluationSourceStatus
    observed_at: datetime
    source_revision: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.source, str):
            raise TypeError("source must be a string.")

        if not self.source.strip():
            raise ValueError("source must not be empty.")

        if not isinstance(self.status, WorkflowEvaluationSourceStatus):
            raise TypeError(
                "status must be a WorkflowEvaluationSourceStatus."
            )

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime.")

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("observed_at must be timezone-aware UTC.")

        if self.source_revision is not None:
            if not isinstance(self.source_revision, str):
                raise TypeError(
                    "source_revision must be a string or None."
                )

            if not self.source_revision.strip():
                raise ValueError(
                    "source_revision must not be empty."
                )


@dataclass(frozen=True)
class WorkflowCondition:
    condition_type: WorkflowConditionType
    description: str
    source_reference: str | None
    blocking: bool

    def __post_init__(self) -> None:
        if not isinstance(self.condition_type, WorkflowConditionType):
            raise TypeError(
                "condition_type must be a WorkflowConditionType."
            )

        if not isinstance(self.description, str):
            raise TypeError("description must be a string.")

        if not self.description.strip():
            raise ValueError("description must not be empty.")

        if self.source_reference is not None:
            if not isinstance(self.source_reference, str):
                raise TypeError(
                    "source_reference must be a string or None."
                )

            if not self.source_reference.strip():
                raise ValueError(
                    "source_reference must not be empty."
                )

        if not isinstance(self.blocking, bool):
            raise TypeError("blocking must be a boolean.")


@dataclass(frozen=True)
class WorkflowEvaluation:
    evaluation_id: str
    project_id: str
    input_id: str
    outcome: WorkflowEvaluationOutcome
    conditions: tuple[WorkflowCondition, ...]
    eligible_task_ids: tuple[str, ...]
    required_approvals: tuple[str, ...]
    evaluated_at: datetime
    evaluation_version: str

    def __post_init__(self) -> None:
        self._validate_non_empty_string("evaluation_id", self.evaluation_id)
        self._validate_non_empty_string("project_id", self.project_id)
        self._validate_non_empty_string("input_id", self.input_id)
        self._validate_non_empty_string(
            "evaluation_version",
            self.evaluation_version,
        )

        if not isinstance(self.outcome, WorkflowEvaluationOutcome):
            raise TypeError(
                "outcome must be a WorkflowEvaluationOutcome."
            )

        if not isinstance(self.conditions, tuple):
            raise TypeError("conditions must be a tuple.")

        if not all(
            isinstance(condition, WorkflowCondition)
            for condition in self.conditions
        ):
            raise TypeError(
                "Every condition must be a WorkflowCondition."
            )

        self._validate_identifier_tuple(
            "eligible_task_ids",
            self.eligible_task_ids,
        )
        self._validate_identifier_tuple(
            "required_approvals",
            self.required_approvals,
        )

        self._validate_utc_datetime("evaluated_at", self.evaluated_at)

    @staticmethod
    def _validate_non_empty_string(
        field_name: str,
        value: object,
    ) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")

        if not value.strip():
            raise ValueError(f"{field_name} must not be empty.")

    @staticmethod
    def _validate_identifier_tuple(
        field_name: str,
        value: object,
    ) -> None:
        if not isinstance(value, tuple):
            raise TypeError(f"{field_name} must be a tuple.")

        for identifier in value:
            if not isinstance(identifier, str):
                raise TypeError(
                    f"Every item in {field_name} must be a string."
                )

            if not identifier.strip():
                raise ValueError(
                    f"Items in {field_name} must not be empty."
                )

        if len(value) != len(set(value)):
            raise ValueError(
                f"{field_name} must not contain duplicates."
            )

    @staticmethod
    def _validate_utc_datetime(
        field_name: str,
        value: object,
    ) -> None:
        if not isinstance(value, datetime):
            raise TypeError(f"{field_name} must be a datetime.")

        if value.tzinfo is None or value.utcoffset() != timedelta(0):
            raise ValueError(f"{field_name} must be timezone-aware UTC.")


def _freeze_parameter_value(value: object) -> object:
    """Return an immutable representation of a parameter value."""
    if isinstance(value, Mapping):
        frozen_items: dict[str, object] = {}

        for key, item in value.items():
            if not isinstance(key, str):
                raise TypeError("Parameter mapping keys must be strings.")

            if not key.strip():
                raise ValueError("Parameter mapping keys must not be empty.")

            frozen_items[key] = _freeze_parameter_value(item)

        return MappingProxyType(frozen_items)

    if isinstance(value, (list, tuple)):
        return tuple(_freeze_parameter_value(item) for item in value)

    if value is None or isinstance(value, (str, int, float, bool)):
        return value

    raise TypeError("Parameter values must use supported immutable data types.")


@dataclass(frozen=True)
class WorkflowAction:
    action_id: str
    action_type: WorkflowActionType
    project_id: str
    task_id: str | None
    target_reference: str | None
    responsible_component: str
    parameters: Mapping[str, object]
    prerequisites: tuple[str, ...]
    idempotency_key: str
    originating_coordination_id: str
    expected_result: str

    def __post_init__(self) -> None:
        self._validate_non_empty_string("action_id", self.action_id)
        self._validate_non_empty_string("project_id", self.project_id)
        self._validate_non_empty_string(
            "responsible_component",
            self.responsible_component,
        )
        self._validate_non_empty_string(
            "idempotency_key",
            self.idempotency_key,
        )
        self._validate_non_empty_string(
            "originating_coordination_id",
            self.originating_coordination_id,
        )
        self._validate_non_empty_string(
            "expected_result",
            self.expected_result,
        )

        if not isinstance(self.action_type, WorkflowActionType):
            raise TypeError("action_type must be a WorkflowActionType.")

        self._validate_optional_string("task_id", self.task_id)
        self._validate_optional_string(
            "target_reference",
            self.target_reference,
        )

        if not isinstance(self.parameters, Mapping):
            raise TypeError("parameters must be a mapping.")

        frozen_parameters = _freeze_parameter_value(self.parameters)
        object.__setattr__(self, "parameters", frozen_parameters)

        if not isinstance(self.prerequisites, tuple):
            raise TypeError("prerequisites must be a tuple.")

        for prerequisite in self.prerequisites:
            self._validate_non_empty_string("prerequisite", prerequisite)

        if len(set(self.prerequisites)) != len(self.prerequisites):
            raise ValueError("prerequisites must not contain duplicates.")

    @staticmethod
    def _validate_non_empty_string(field_name: str, value: object) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")

        if not value.strip():
            raise ValueError(f"{field_name} must not be empty.")

    @staticmethod
    def _validate_optional_string(field_name: str, value: object) -> None:
        if value is not None:
            WorkflowAction._validate_non_empty_string(field_name, value)


@dataclass(frozen=True)
class WorkflowActionPlan:
    """Immutable plan containing the actions proposed for a coordination."""

    plan_id: str
    coordination_id: str
    project_id: str
    evaluation_id: str
    actions: tuple[WorkflowAction, ...]
    created_at: datetime
    plan_version: str

    def __post_init__(self) -> None:
        required_fields = (
            ("plan_id", self.plan_id),
            ("coordination_id", self.coordination_id),
            ("project_id", self.project_id),
            ("evaluation_id", self.evaluation_id),
            ("plan_version", self.plan_version),
        )

        for field_name, value in required_fields:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string.")

        if not isinstance(self.actions, tuple):
            raise ValueError("actions must be a tuple.")

        if not all(isinstance(action, WorkflowAction) for action in self.actions):
            raise ValueError("all actions must be WorkflowAction instances.")

        if not isinstance(self.created_at, datetime):
            raise ValueError("created_at must be a datetime.")

        if self.created_at.tzinfo is None or self.created_at.utcoffset() is None:
            raise ValueError("created_at must be timezone-aware.")

        action_by_id: dict[str, WorkflowAction] = {}

        for action in self.actions:
            if action.project_id != self.project_id:
                raise ValueError("all actions must belong to the plan project.")

            if action.action_id in action_by_id:
                raise ValueError("action_id values must be unique within the plan.")

            action_by_id[action.action_id] = action

        in_degree = {action_id: 0 for action_id in action_by_id}
        dependents = {action_id: [] for action_id in action_by_id}

        for action in self.actions:
            for prerequisite_id in action.prerequisites:
                if prerequisite_id not in action_by_id:
                    raise ValueError(
                        "every action prerequisite must reference an action in the plan."
                    )

                in_degree[action.action_id] += 1
                dependents[prerequisite_id].append(action.action_id)

        ready = [
            action_id
            for action_id, degree in in_degree.items()
            if degree == 0
        ]

        processed_count = 0

        while ready:
            current_id = ready.pop()
            processed_count += 1

            for dependent_id in dependents[current_id]:
                in_degree[dependent_id] -= 1

                if in_degree[dependent_id] == 0:
                    ready.append(dependent_id)

        if processed_count != len(action_by_id):
            raise ValueError("action dependencies must not contain cycles.")



@dataclass(frozen=True)
class WorkflowActionOutcomeRequest:
    """Immutable outcome observation reported by the Orchestrator."""

    outcome_id: str
    coordination_id: str
    action_id: str
    dispatch_status: WorkflowActionDispatchStatus
    non_dispatch_reason: WorkflowActionNonDispatchReason | None
    operation_reference: str | None
    outcome_status: WorkflowActionOutcomeStatus | None
    error: PlatformError | None
    observed_at: datetime
    correlation_id: str
    causation_id: str | None

    def __post_init__(self) -> None:
        required_fields = (
            ("outcome_id", self.outcome_id),
            ("coordination_id", self.coordination_id),
            ("action_id", self.action_id),
            ("correlation_id", self.correlation_id),
        )

        for field_name, value in required_fields:
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string.")

        if not isinstance(self.dispatch_status, WorkflowActionDispatchStatus):
            raise ValueError("dispatch_status must be a WorkflowActionDispatchStatus.")

        if self.non_dispatch_reason is not None and not isinstance(
            self.non_dispatch_reason,
            WorkflowActionNonDispatchReason,
        ):
            raise ValueError(
                "non_dispatch_reason must be a WorkflowActionNonDispatchReason or None."
            )

        if self.outcome_status is not None and not isinstance(
            self.outcome_status,
            WorkflowActionOutcomeStatus,
        ):
            raise ValueError(
                "outcome_status must be a WorkflowActionOutcomeStatus or None."
            )

        if self.operation_reference is not None:
            if (
                not isinstance(self.operation_reference, str)
                or not self.operation_reference.strip()
            ):
                raise ValueError(
                    "operation_reference must be a non-empty string or None."
                )

        if self.causation_id is not None:
            if not isinstance(self.causation_id, str) or not self.causation_id.strip():
                raise ValueError("causation_id must be a non-empty string or None.")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise ValueError("error must be a PlatformError or None.")

        if not isinstance(self.observed_at, datetime):
            raise ValueError("observed_at must be a datetime.")

        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware.")

        if self.dispatch_status is WorkflowActionDispatchStatus.NOT_DISPATCHED:
            if self.non_dispatch_reason is None:
                raise ValueError(
                    "non_dispatch_reason is required when the action was not dispatched."
                )

            if self.operation_reference is not None:
                raise ValueError(
                    "operation_reference must be None when the action was not dispatched."
                )

            if self.outcome_status is not None:
                raise ValueError(
                    "outcome_status must be None when the action was not dispatched."
                )

        else:
            if self.non_dispatch_reason is not None:
                raise ValueError(
                    "non_dispatch_reason must be None when the action was dispatched."
                )

            if self.operation_reference is None:
                raise ValueError(
                    "operation_reference is required when the action was dispatched."
                )

            if self.outcome_status is None:
                raise ValueError(
                    "outcome_status is required when the action was dispatched."
                )


@dataclass(frozen=True)
class WorkflowActionResult:
    """Immutable recorded observation of a workflow action."""

    outcome_id: str
    coordination_id: str
    action_id: str
    dispatch_status: WorkflowActionDispatchStatus
    non_dispatch_reason: WorkflowActionNonDispatchReason | None
    status: WorkflowActionStatus
    operation_reference: str | None
    error: PlatformError | None
    observed_at: datetime
    correlation_id: str
    causation_id: str | None

    def __post_init__(self) -> None:
        required_fields = (
            ("outcome_id", self.outcome_id),
            ("coordination_id", self.coordination_id),
            ("action_id", self.action_id),
            ("correlation_id", self.correlation_id),
        )

        for field_name, value in required_fields:
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string.")

            if not value.strip():
                raise ValueError(f"{field_name} must not be empty.")

        if not isinstance(self.dispatch_status, WorkflowActionDispatchStatus):
            raise TypeError(
                "dispatch_status must be a WorkflowActionDispatchStatus."
            )

        if self.non_dispatch_reason is not None and not isinstance(
            self.non_dispatch_reason,
            WorkflowActionNonDispatchReason,
        ):
            raise TypeError(
                "non_dispatch_reason must be a WorkflowActionNonDispatchReason or None."
            )

        if not isinstance(self.status, WorkflowActionStatus):
            raise TypeError("status must be a WorkflowActionStatus.")

        if self.operation_reference is not None:
            if not isinstance(self.operation_reference, str):
                raise TypeError(
                    "operation_reference must be a string or None."
                )

            if not self.operation_reference.strip():
                raise ValueError(
                    "operation_reference must not be empty."
                )

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None.")

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime.")

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("observed_at must be timezone-aware UTC.")

        if self.causation_id is not None:
            if not isinstance(self.causation_id, str):
                raise TypeError("causation_id must be a string or None.")

            if not self.causation_id.strip():
                raise ValueError("causation_id must not be empty.")

        if self.dispatch_status is WorkflowActionDispatchStatus.NOT_DISPATCHED:
            if self.non_dispatch_reason is None:
                raise ValueError(
                    "non_dispatch_reason is required when the action was not dispatched."
                )

            if self.operation_reference is not None:
                raise ValueError(
                    "operation_reference must be None when the action was not dispatched."
                )

            if self.status is WorkflowActionStatus.COMPLETED:
                raise ValueError(
                    "a non-dispatched action cannot have COMPLETED status."
                )

        else:
            if self.non_dispatch_reason is not None:
                raise ValueError(
                    "non_dispatch_reason must be None when the action was dispatched."
                )

            if self.operation_reference is None:
                raise ValueError(
                    "operation_reference is required when the action was dispatched."
                )


@dataclass(frozen=True)
class WorkflowCoordinationResult:
    coordination_id: str
    project_id: str
    status: CoordinationStatus

    evaluation: WorkflowEvaluation | None
    action_plan: WorkflowActionPlan | None

    action_results: tuple[WorkflowActionResult, ...]

    message: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.coordination_id, str) or not self.coordination_id.strip():
            raise ValueError("coordination_id must be a non-empty string.")

        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must be a non-empty string.")

        if not isinstance(self.status, CoordinationStatus):
            raise ValueError("status must be a CoordinationStatus.")

        if self.evaluation is not None:
            if not isinstance(self.evaluation, WorkflowEvaluation):
                raise ValueError("evaluation must be a WorkflowEvaluation or None.")

            if self.evaluation.project_id != self.project_id:
                raise ValueError("evaluation project_id must match result project_id.")

        if self.action_plan is not None:
            if not isinstance(self.action_plan, WorkflowActionPlan):
                raise ValueError("action_plan must be a WorkflowActionPlan or None.")

            if self.action_plan.coordination_id != self.coordination_id:
                raise ValueError(
                    "action_plan coordination_id must match result coordination_id."
                )

            if self.action_plan.project_id != self.project_id:
                raise ValueError("action_plan project_id must match result project_id.")

            if (
                self.evaluation is not None
                and self.action_plan.evaluation_id != self.evaluation.evaluation_id
            ):
                raise ValueError(
                    "action_plan evaluation_id must match evaluation evaluation_id."
                )

        if not isinstance(self.action_results, tuple):
            raise ValueError("action_results must be a tuple.")

        outcome_ids: set[str] = set()

        for result in self.action_results:
            if not isinstance(result, WorkflowActionResult):
                raise ValueError(
                    "Every action_results item must be a WorkflowActionResult."
                )

            if result.coordination_id != self.coordination_id:
                raise ValueError(
                    "Every action result must belong to the result coordination."
                )

            if result.outcome_id in outcome_ids:
                raise ValueError("action_results must not contain duplicate outcome_ids.")

            outcome_ids.add(result.outcome_id)

        if self.message is not None and not isinstance(self.message, str):
            raise ValueError("message must be a string or None.")

        
