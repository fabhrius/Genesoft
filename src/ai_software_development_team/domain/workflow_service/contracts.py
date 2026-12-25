
from dataclasses import dataclass
from typing import TypeAlias

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)

LifecycleValue: TypeAlias = ProjectPhase | ProjectOperationalStatus


@dataclass(frozen=True)
class LifecycleTransition:
    dimension: LifecycleDimension
    previous_value: LifecycleValue
    new_value: LifecycleValue

    def __post_init__(self) -> None:
        if not isinstance(self.dimension, LifecycleDimension):
            raise ValueError("dimension must be a LifecycleDimension")

        if self.dimension == LifecycleDimension.PHASE:
            expected_type = ProjectPhase
        else:
            expected_type = ProjectOperationalStatus

        if not isinstance(self.previous_value, expected_type):
            raise ValueError(
                "previous_value must belong to the enumeration "
                "associated with dimension"
            )

        if not isinstance(self.new_value, expected_type):
            raise ValueError(
                "new_value must belong to the enumeration "
                "associated with dimension"
            )

        if self.previous_value == self.new_value:
            raise ValueError("previous_value and new_value must differ")



@dataclass(frozen=True)
class TransitionPolicyDecision:
    permitted: bool
    rejection_code: str | None
    required_prerequisites: tuple[str, ...]
    policy_reference: LifecyclePolicyReference


@dataclass(frozen=True)
class LifecycleInvariantViolation:
    code: str
    description: str


@dataclass(frozen=True)
class LifecycleInvariantResult:
    valid: bool
    violations: tuple[LifecycleInvariantViolation, ...]


@dataclass(frozen=True)
class LifecycleOperationQuery:
    operation_id: str


@dataclass(frozen=True)
class LifecycleInitializationRequest:
    project_id: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "project_id",
            "operation_id",
            "correlation_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        for field_name in ("causation_id", "idempotency_key"):
            value = getattr(self, field_name)

            if value is not None and not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string or None")

            if value is not None and not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string or None")


@dataclass(frozen=True)
class LifecycleInitializationDecision:
    initial_phase: ProjectPhase
    initial_status: ProjectOperationalStatus
    policy_reference: LifecyclePolicyReference

    def __post_init__(self) -> None:
        if not isinstance(self.initial_phase, ProjectPhase):
            raise TypeError("initial_phase must be a ProjectPhase")

        if not isinstance(self.initial_status, ProjectOperationalStatus):
            raise TypeError(
                "initial_status must be a ProjectOperationalStatus"
            )

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError(
                "policy_reference must be a LifecyclePolicyReference"
            )


@dataclass(frozen=True)
class LifecycleTransitionRequest:
    project_id: str
    expected_version: int
    reason: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None

    def __post_init__(self) -> None:
        for field_name in (
            "project_id",
            "reason",
            "operation_id",
            "correlation_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if (
            not isinstance(self.expected_version, int)
            or isinstance(self.expected_version, bool)
        ):
            raise TypeError("expected_version must be an integer")

        if self.expected_version <= 0:
            raise ValueError("expected_version must be a positive integer")

        for field_name in ("causation_id", "idempotency_key"):
            value = getattr(self, field_name)

            if value is not None and not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string or None")

            if value is not None and not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string or None")


@dataclass(frozen=True)
class PhaseTransitionRequest:
    project_id: str
    target_phase: ProjectPhase
    expected_version: int
    reason: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None

    def __post_init__(self) -> None:
        required_strings = {
            "project_id": self.project_id,
            "reason": self.reason,
            "operation_id": self.operation_id,
            "correlation_id": self.correlation_id,
        }

        for field_name, value in required_strings.items():
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if not isinstance(self.target_phase, ProjectPhase):
            raise TypeError("target_phase must be a ProjectPhase")

        if isinstance(self.expected_version, bool) or not isinstance(
            self.expected_version, int
        ):
            raise TypeError("expected_version must be an integer")

        if self.expected_version <= 0:
            raise ValueError("expected_version must be greater than zero")

        optional_strings = {
            "causation_id": self.causation_id,
            "idempotency_key": self.idempotency_key,
        }

        for field_name, value in optional_strings.items():
            if value is not None:
                if not isinstance(value, str):
                    raise TypeError(f"{field_name} must be a string or None")
                if not value.strip():
                    raise ValueError(f"{field_name} cannot be empty")


@dataclass(frozen=True)
class OperationalStatusTransitionRequest:
    project_id: str
    target_status: ProjectOperationalStatus
    expected_version: int
    reason: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None

    def __post_init__(self) -> None:
        required_strings = {
            "project_id": self.project_id,
            "reason": self.reason,
            "operation_id": self.operation_id,
            "correlation_id": self.correlation_id,
        }

        for field_name, value in required_strings.items():
            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")
            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if not isinstance(self.target_status, ProjectOperationalStatus):
            raise TypeError("target_status must be a ProjectOperationalStatus")

        if isinstance(self.expected_version, bool) or not isinstance(
            self.expected_version, int
        ):
            raise TypeError("expected_version must be an integer")

        if self.expected_version <= 0:
            raise ValueError("expected_version must be greater than zero")

        optional_strings = {
            "causation_id": self.causation_id,
            "idempotency_key": self.idempotency_key,
        }

        for field_name, value in optional_strings.items():
            if value is not None:
                if not isinstance(value, str):
                    raise TypeError(f"{field_name} must be a string or None")
                if not value.strip():
                    raise ValueError(f"{field_name} cannot be empty")

