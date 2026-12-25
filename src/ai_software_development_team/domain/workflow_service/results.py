
from dataclasses import dataclass

from ai_software_development_team.domain.shared import PlatformError
from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransition,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    WorkflowStateSnapshot,
)


@dataclass(frozen=True)
class LifecycleTransitionResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    transition: LifecycleTransition | None
    error: PlatformError | None

    def __post_init__(self) -> None:
        if not isinstance(self.status, LifecycleOperationStatus):
            raise TypeError("Status must be a LifecycleOperationStatus.")

        if not isinstance(self.operation_id, str) or not self.operation_id.strip():
            raise ValueError("Operation ID must be a non-empty string.")

        if (
            self.workflow_state is not None
            and not isinstance(self.workflow_state, WorkflowStateSnapshot)
        ):
            raise TypeError("Workflow state must be a WorkflowStateSnapshot or None.")

        if (
            self.transition is not None
            and not isinstance(self.transition, LifecycleTransition)
        ):
            raise TypeError("Transition must be a LifecycleTransition or None.")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("Error must be a PlatformError or None.")

        if self.status is LifecycleOperationStatus.SUCCESS:
            if self.workflow_state is None:
                raise ValueError("Successful results require a workflow state.")
            if self.error is not None:
                raise ValueError("Successful results cannot contain an error.")

        elif self.status in (
            LifecycleOperationStatus.REJECTED,
            LifecycleOperationStatus.FAILED,
        ):
            if self.transition is not None:
                raise ValueError("Rejected or failed results cannot contain a transition.")
            if self.error is None:
                raise ValueError("Rejected or failed results require an error.")




@dataclass(frozen=True)
class LifecycleInitializationResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None

    def __post_init__(self) -> None:
        if not isinstance(self.status, LifecycleOperationStatus):
            raise TypeError("status must be a LifecycleOperationStatus")

        if not isinstance(self.operation_id, str):
            raise TypeError("operation_id must be a string")

        if not self.operation_id.strip():
            raise ValueError("operation_id must be a non-empty string")

        if self.workflow_state is not None and not isinstance(
            self.workflow_state, WorkflowStateSnapshot
        ):
            raise TypeError("workflow_state must be a WorkflowStateSnapshot or None")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")


@dataclass(frozen=True)
class WorkflowStateQueryResult:
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None

    def __post_init__(self) -> None:
        if self.workflow_state is not None and not isinstance(
            self.workflow_state, WorkflowStateSnapshot
        ):
            raise TypeError(
                "workflow_state must be a WorkflowStateSnapshot or None"
            )

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")

        if self.workflow_state is None and self.error is None:
            raise ValueError(
                "workflow_state and error cannot both be None"
            )

        if self.workflow_state is not None and self.error is not None:
            raise ValueError(
                "workflow_state and error cannot both be present"
            )



