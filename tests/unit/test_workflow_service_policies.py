from inspect import signature
from typing import get_type_hints

from ai_software_development_team.domain.workflow_service.contracts import (
    TransitionPolicyDecision,
)
from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.policies import (
    OperationalStatusPolicy,
    PhaseTransitionPolicy,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    WorkflowStateSnapshot,
)


def test_phase_transition_policy_has_expected_contract():
    method = PhaseTransitionPolicy.evaluate

    assert tuple(signature(method).parameters) == (
        "self",
        "current_phase",
        "target_phase",
        "workflow_state",
    )

    assert get_type_hints(method) == {
        "current_phase": ProjectPhase,
        "target_phase": ProjectPhase,
        "workflow_state": WorkflowStateSnapshot,
        "return": TransitionPolicyDecision,
    }


def test_operational_status_policy_has_expected_contract():
    method = OperationalStatusPolicy.evaluate

    assert tuple(signature(method).parameters) == (
        "self",
        "current_status",
        "target_status",
        "workflow_state",
    )

    assert get_type_hints(method) == {
        "current_status": ProjectOperationalStatus,
        "target_status": ProjectOperationalStatus,
        "workflow_state": WorkflowStateSnapshot,
        "return": TransitionPolicyDecision,
    }