from typing import Protocol

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleInvariantResult,
    TransitionPolicyDecision,
)
from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    WorkflowStateSnapshot,
)


class PhaseTransitionPolicy(Protocol):
    def evaluate(
        self,
        current_phase: ProjectPhase,
        target_phase: ProjectPhase,
        workflow_state: WorkflowStateSnapshot,
    ) -> TransitionPolicyDecision:
        ...


class OperationalStatusPolicy(Protocol):
    def evaluate(
        self,
        current_status: ProjectOperationalStatus,
        target_status: ProjectOperationalStatus,
        workflow_state: WorkflowStateSnapshot,
    ) -> TransitionPolicyDecision:
        ...


class LifecycleInvariantValidator(Protocol):
    def validate(
        self,
        workflow_state: WorkflowStateSnapshot,
    ) -> LifecycleInvariantResult:
        ...

