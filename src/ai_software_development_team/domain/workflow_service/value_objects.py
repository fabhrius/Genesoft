
from dataclasses import dataclass
from datetime import datetime, timedelta

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleBlockerStatus,
    LifecycleOperationState,
    LifecycleOperationStatus,
    PrerequisiteApplicability,
    PrerequisiteRequirementType,
    PrerequisiteStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)


@dataclass(frozen=True)
class LifecyclePolicyReference:
    policy_id: str
    policy_version: str


@dataclass(frozen=True)
class LifecyclePolicyAssignment:
    project_id: str
    policy_reference: LifecyclePolicyReference
    assigned_at: datetime
    assignment_operation_id: str


@dataclass(frozen=True)
class WorkflowStateReference:
    project_id: str
    version: int


@dataclass(frozen=True)
class WorkflowStateSnapshot:
    project_id: str
    current_phase: ProjectPhase
    operational_status: ProjectOperationalStatus
    version: int
    policy_reference: LifecyclePolicyReference
    created_at: datetime
    updated_at: datetime

    def __post_init__(self) -> None:
        if not isinstance(self.project_id, str) or not self.project_id.strip():
            raise ValueError("project_id must be a non-empty string")

        if isinstance(self.version, bool) or not isinstance(self.version, int):
            raise ValueError("version must be a positive integer")

        if self.version <= 0:
            raise ValueError("version must be a positive integer")

        if not isinstance(self.current_phase, ProjectPhase):
            raise ValueError("current_phase must be a ProjectPhase")

        if not isinstance(self.operational_status, ProjectOperationalStatus):
            raise ValueError(
                "operational_status must be a ProjectOperationalStatus"
            )

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise ValueError(
                "policy_reference must be a LifecyclePolicyReference"
            )

        for field_name, timestamp in (
            ("created_at", self.created_at),
            ("updated_at", self.updated_at),
        ):
            if not isinstance(timestamp, datetime):
                raise ValueError(f"{field_name} must be a datetime")

            if timestamp.tzinfo is None or timestamp.utcoffset() != timedelta(0):
                raise ValueError(f"{field_name} must be timezone-aware UTC")

        if self.updated_at < self.created_at:
            raise ValueError("updated_at must not precede created_at")

        if (
            self.operational_status == ProjectOperationalStatus.COMPLETED
            and self.current_phase != ProjectPhase.DELIVERY
        ):
            raise ValueError("COMPLETED status requires DELIVERY phase")

@dataclass(frozen=True)
class LifecycleOperationRecord:
    operation_id: str
    project_id: str
    operation_type: str
    state: LifecycleOperationState
    idempotency_key: str | None
    request_fingerprint: str
    result_status: LifecycleOperationStatus | None
    lifecycle_version_before: int | None
    lifecycle_version_after: int | None
    created_at: datetime
    updated_at: datetime


@dataclass(frozen=True)
class LifecycleEvidenceReference:
    evidence_id: str
    source_component: str
    source_object_id: str
    source_version: str | None
    observed_at: datetime

    def __post_init__(self) -> None:
        for field_name in (
            "evidence_id",
            "source_component",
            "source_object_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if self.source_version is not None:
            if not isinstance(self.source_version, str):
                raise TypeError("source_version must be a string or None")

            if not self.source_version.strip():
                raise ValueError("source_version must be a non-empty string or None")

        if not isinstance(self.observed_at, datetime):
            raise TypeError("observed_at must be a datetime")

        if (
            self.observed_at.tzinfo is None
            or self.observed_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("observed_at must be timezone-aware UTC")


@dataclass(frozen=True)
class EvidenceEvaluationRecord:
    prerequisite_code: str
    requirement_type: PrerequisiteRequirementType
    applicability: PrerequisiteApplicability
    status: PrerequisiteStatus
    evidence_references: tuple[LifecycleEvidenceReference, ...]

    def __post_init__(self) -> None:
        if (
            not isinstance(self.prerequisite_code, str)
            or not self.prerequisite_code.strip()
        ):
            raise ValueError("prerequisite_code must be a non-empty string")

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

        if not isinstance(self.evidence_references, tuple):
            raise TypeError("evidence_references must be a tuple")

        if not all(
            isinstance(reference, LifecycleEvidenceReference)
            for reference in self.evidence_references
        ):
            raise TypeError(
                "evidence_references must contain LifecycleEvidenceReference instances"
            )


@dataclass(frozen=True)
class LifecycleEvidenceSnapshot:
    evidence_snapshot_id: str
    project_id: str
    evaluated_lifecycle_version: int
    policy_reference: LifecyclePolicyReference
    evaluations: tuple[EvidenceEvaluationRecord, ...]
    created_at: datetime

    def __post_init__(self) -> None:
        for field_name in (
            "evidence_snapshot_id",
            "project_id",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if (
            isinstance(self.evaluated_lifecycle_version, bool)
            or not isinstance(self.evaluated_lifecycle_version, int)
            or self.evaluated_lifecycle_version <= 0
        ):
            raise ValueError(
                "evaluated_lifecycle_version must be a positive integer"
            )

        if not isinstance(self.policy_reference, LifecyclePolicyReference):
            raise TypeError(
                "policy_reference must be a LifecyclePolicyReference"
            )

        if not isinstance(self.evaluations, tuple):
            raise TypeError("evaluations must be a tuple")

        if not all(
            isinstance(evaluation, EvidenceEvaluationRecord)
            for evaluation in self.evaluations
        ):
            raise TypeError(
                "evaluations must contain EvidenceEvaluationRecord instances"
            )

        if not isinstance(self.created_at, datetime):
            raise TypeError("created_at must be a datetime")

        if (
            self.created_at.tzinfo is None
            or self.created_at.utcoffset() != timedelta(0)
        ):
            raise ValueError("created_at must be timezone-aware UTC")


@dataclass(frozen=True)
class LifecycleBlockerRecord:
    blocker_id: str
    project_id: str
    category: str
    description: str
    evidence_reference: LifecycleEvidenceReference
    status: LifecycleBlockerStatus
    created_at: datetime
    resolved_at: datetime | None
    resolution_reference: str | None

    def __post_init__(self) -> None:
        for field_name in (
            "blocker_id",
            "project_id",
            "category",
            "description",
        ):
            value = getattr(self, field_name)

            if not isinstance(value, str):
                raise TypeError(f"{field_name} must be a string")

            if not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string")

        if not isinstance(
            self.evidence_reference,
            LifecycleEvidenceReference,
        ):
            raise TypeError(
                "evidence_reference must be a LifecycleEvidenceReference"
            )

        if not isinstance(self.status, LifecycleBlockerStatus):
            raise TypeError("status must be a LifecycleBlockerStatus")

        for field_name, timestamp in (
            ("created_at", self.created_at),
            ("resolved_at", self.resolved_at),
        ):
            if timestamp is None and field_name == "resolved_at":
                continue

            if not isinstance(timestamp, datetime):
                raise TypeError(f"{field_name} must be a datetime")

            if (
                timestamp.tzinfo is None
                or timestamp.utcoffset() != timedelta(0)
            ):
                raise ValueError(
                    f"{field_name} must be timezone-aware UTC"
                )

        if self.resolution_reference is not None:
            if not isinstance(self.resolution_reference, str):
                raise TypeError(
                    "resolution_reference must be a string or None"
                )

            if not self.resolution_reference.strip():
                raise ValueError(
                    "resolution_reference must be a non-empty string or None"
                )


