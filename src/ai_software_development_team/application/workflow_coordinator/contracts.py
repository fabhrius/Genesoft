
from dataclasses import dataclass
from datetime import datetime

from ai_software_development_team.domain.shared.errors import PlatformError

from .enums import (
    CoordinationStatus,
    WorkflowEvaluationOutcome,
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
