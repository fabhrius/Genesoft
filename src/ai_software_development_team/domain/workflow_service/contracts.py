
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Protocol, TypeAlias

from ai_software_development_team.domain.shared.errors import PlatformError
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    LifecycleEvaluationStatus,
    PrerequisiteApplicability,
    PrerequisiteRequirementType,
    PrerequisiteStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleEvidenceReference,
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


@dataclass(frozen=True)
class LifecycleTransitionEvaluationRequest:
    project_id: str
    dimension: LifecycleDimension
    target_value: LifecycleValue
    expected_version: int
    reason: str

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str):
            raise TypeError("project_id must be a string")
        if not self.project_id.strip():
            raise ValueError("project_id cannot be empty")

        if not isinstance(self.dimension, LifecycleDimension):
            raise TypeError("dimension must be a LifecycleDimension")

        if self.dimension == LifecycleDimension.PHASE:
            if not isinstance(self.target_value, ProjectPhase):
                raise TypeError(
                    "target_value must be a ProjectPhase when dimension is PHASE"
                )
        elif self.dimension == LifecycleDimension.OPERATIONAL_STATUS:
            if not isinstance(self.target_value, ProjectOperationalStatus):
                raise TypeError(
                    "target_value must be a ProjectOperationalStatus "
                    "when dimension is OPERATIONAL_STATUS"
                )

        if isinstance(self.expected_version, bool) or not isinstance(
            self.expected_version, int
        ):
            raise TypeError("expected_version must be an integer")

        if self.expected_version <= 0:
            raise ValueError("expected_version must be greater than zero")

        if not isinstance(self.reason, str):
            raise TypeError("reason must be a string")
        if not self.reason.strip():
            raise ValueError("reason cannot be empty")


@dataclass(frozen=True)
class PrerequisiteEvaluation:
    prerequisite_code: str
    requirement_type: PrerequisiteRequirementType
    applicability: PrerequisiteApplicability
    status: PrerequisiteStatus
    description: str
    evidence_references: tuple["LifecycleEvidenceReference", ...]
    policy_reference: LifecyclePolicyReference
    evaluated_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.prerequisite_code, str):
            raise TypeError("prerequisite_code must be a string")
        if not self.prerequisite_code.strip():
            raise ValueError("prerequisite_code cannot be empty")

        if not isinstance(self.requirement_type, PrerequisiteRequirementType):
            raise TypeError(
                "requirement_type must be a PrerequisiteRequirementType"
            )

        if not isinstance(self.applicability, PrerequisiteApplicability):
            raise TypeError(
                "applicability must be a PrerequisiteApplicability"
            )

        if not isinstance(self.status, PrerequisiteStatus):
            raise TypeError("status must be a PrerequisiteStatus")

        if not isinstance(self.description, str):
            raise TypeError("description must be a string")
        if not self.description.strip():
            raise ValueError("description cannot be empty")

        if not isinstance(self.evidence_references, tuple):
            raise TypeError("evidence_references must be a tuple")

        if not all(
            isinstance(item, LifecycleEvidenceReference)
            for item in self.evidence_references
        ):
            raise TypeError(
                "evidence_references must contain LifecycleEvidenceReference instances"
    )

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError(
                "policy_reference must be a LifecyclePolicyReference"
            )

        if not isinstance(self.evaluated_at, datetime):
            raise TypeError("evaluated_at must be a datetime")

        if (
            self.evaluated_at.tzinfo is None
            or self.evaluated_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("evaluated_at must be timezone-aware UTC")


@dataclass(frozen=True)
class LifecycleTransitionEvaluationResult:
    status: LifecycleEvaluationStatus
    project_id: str
    dimension: LifecycleDimension
    target_value: LifecycleValue
    evaluated_version: int
    policy_reference: LifecyclePolicyReference
    prerequisites: tuple[PrerequisiteEvaluation, ...]
    evidence_snapshot_id: str | None
    evaluated_at: datetime
    error: PlatformError | None

    def __post_init__(self) -> None:
        if not isinstance(self.status, LifecycleEvaluationStatus):
            raise TypeError("status must be a LifecycleEvaluationStatus")

        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must be a non-empty string")

        if not isinstance(self.dimension, LifecycleDimension):
            raise TypeError("dimension must be a LifecycleDimension")

        expected_type = (
            ProjectPhase
            if self.dimension == LifecycleDimension.PHASE
            else ProjectOperationalStatus
        )

        if not isinstance(self.target_value, expected_type):
            raise TypeError("target_value does not match dimension")

        if (
            not isinstance(self.evaluated_version, int)
            or isinstance(self.evaluated_version, bool)
            or self.evaluated_version <= 0
        ):
            raise ValueError("evaluated_version must be a positive integer")

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError("policy_reference must be a LifecyclePolicyReference")

        if not isinstance(self.prerequisites, tuple):
            raise TypeError("prerequisites must be a tuple")

        if not all(
            isinstance(item, PrerequisiteEvaluation)
            for item in self.prerequisites
        ):
            raise TypeError("prerequisites must contain PrerequisiteEvaluation instances")

        if self.evidence_snapshot_id is not None:
            if (
                not isinstance(self.evidence_snapshot_id, str)
                or not self.evidence_snapshot_id.strip()
            ):
                raise ValueError(
                    "evidence_snapshot_id must be None or a non-empty string"
                )

        if not isinstance(self.evaluated_at, datetime):
            raise TypeError("evaluated_at must be a datetime")

        if (
            self.evaluated_at.tzinfo is None
            or self.evaluated_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("evaluated_at must be a timezone-aware UTC datetime")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")


@dataclass(frozen=True)
class PrerequisiteDefinition:
    prerequisite_code: str
    target_dimension: LifecycleDimension
    target_value: LifecycleValue
    requirement_type: PrerequisiteRequirementType
    evidence_source: str
    policy_reference: LifecyclePolicyReference

    def __post_init__(self) -> None:
        if not isinstance(self.prerequisite_code, str):
            raise TypeError("prerequisite_code must be a string")

        if not self.prerequisite_code.strip():
            raise ValueError("prerequisite_code cannot be empty")

        if not isinstance(self.target_dimension, LifecycleDimension):
            raise TypeError("target_dimension must be a LifecycleDimension")

        if self.target_dimension == LifecycleDimension.PHASE:
            expected_type = ProjectPhase
        else:
            expected_type = ProjectOperationalStatus

        if not isinstance(self.target_value, expected_type):
            raise TypeError(
                "target_value must belong to the enumeration "
                "associated with target_dimension"
            )

        if not isinstance(
            self.requirement_type, PrerequisiteRequirementType
        ):
            raise TypeError(
                "requirement_type must be a PrerequisiteRequirementType"
            )

        if not isinstance(self.evidence_source, str):
            raise TypeError("evidence_source must be a string")

        if not self.evidence_source.strip():
            raise ValueError("evidence_source cannot be empty")

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError(
                "policy_reference must be a LifecyclePolicyReference"
            )


@dataclass(frozen=True)
class PrerequisiteQuery:
    project_id: str
    prerequisite_code: str
    lifecycle_dimension: LifecycleDimension
    target_value: LifecycleValue
    expected_workflow_version: int
    policy_reference: LifecyclePolicyReference

    def __post_init__(self) -> None:
        for field_name in ("project_id", "prerequisite_code"):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if not isinstance(self.lifecycle_dimension, LifecycleDimension):
            raise TypeError(
                "lifecycle_dimension must be a LifecycleDimension"
            )

        if self.lifecycle_dimension == LifecycleDimension.PHASE:
            expected_type = ProjectPhase
        else:
            expected_type = ProjectOperationalStatus

        if not isinstance(self.target_value, expected_type):
            raise TypeError(
                "target_value must belong to the enumeration "
                "associated with lifecycle_dimension"
            )

        if (
            isinstance(self.expected_workflow_version, bool)
            or not isinstance(self.expected_workflow_version, int)
        ):
            raise TypeError("expected_workflow_version must be an integer")

        if self.expected_workflow_version <= 0:
            raise ValueError(
                "expected_workflow_version must be a positive integer"
            )

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError(
                "policy_reference must be a LifecyclePolicyReference"
            )


@dataclass(frozen=True)
class PrerequisiteEvidence:
    prerequisite_code: str
    status: PrerequisiteStatus
    source_component: str
    source_reference: str | None
    source_version: str | None
    observed_at: datetime
    description: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.prerequisite_code, str):
            raise TypeError("prerequisite_code must be a string")
        if not self.prerequisite_code.strip():
            raise ValueError("prerequisite_code cannot be empty")

        if not isinstance(self.status, PrerequisiteStatus):
            raise TypeError("status must be a PrerequisiteStatus")

        if not isinstance(self.source_component, str):
            raise TypeError("source_component must be a string")
        if not self.source_component.strip():
            raise ValueError("source_component cannot be empty")

        for field_name in ("source_reference", "source_version"):
            value = getattr(self, field_name)

            if value is not None and not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string or None")

            if value is not None and not value.strip():
                raise ValueError(f"{field_name} cannot be empty")

        if self.source_reference is None and self.source_version is None:
            raise ValueError(
                "at least one of source_reference or source_version "
                "must be provided"
            )

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime")

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("observed_at must be timezone-aware UTC")

        if self.description is not None:
            if not isinstance(self.description, str):
                raise TypeError("description must be a string or None")
            if not self.description.strip():
                raise ValueError("description cannot be empty")


@dataclass(frozen=True)
class PrerequisiteEvaluationResult:
    evaluations: tuple[PrerequisiteEvaluation, ...]
    overall_status: PrerequisiteStatus

    def __post_init__(self) -> None:
        if not isinstance(self.evaluations, tuple):
            raise TypeError("evaluations must be a tuple")

        if not all(
            isinstance(item, PrerequisiteEvaluation)
            for item in self.evaluations
        ):
            raise TypeError(
                "evaluations must contain PrerequisiteEvaluation instances"
            )

        if not isinstance(self.overall_status, PrerequisiteStatus):
            raise TypeError("overall_status must be a PrerequisiteStatus")


class PrerequisiteEvaluator(Protocol):
    def evaluate(
        self,
        query: PrerequisiteQuery,
    ) -> PrerequisiteEvaluationResult:
        ...


