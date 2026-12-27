
from dataclasses import dataclass
from datetime import datetime, timedelta

from ai_software_development_team.domain.shared.errors import PlatformError

from .enums import (
    CoordinationStatus,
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


