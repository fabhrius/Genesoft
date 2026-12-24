
from dataclasses import dataclass
from datetime import datetime, timedelta

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationState,
    LifecycleOperationStatus,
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


