from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleInitializationDecision,
)
from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


def create_valid_decision() -> LifecycleInitializationDecision:
    return LifecycleInitializationDecision(
        initial_phase=ProjectPhase.INITIATION,
        initial_status=ProjectOperationalStatus.ACTIVE,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    )


def test_initialization_decision_accepts_valid_values() -> None:
    decision = create_valid_decision()

    assert decision.initial_phase == ProjectPhase.INITIATION
    assert decision.initial_status == ProjectOperationalStatus.ACTIVE
    assert decision.policy_reference.policy_id == "standard"


def test_initialization_decision_is_immutable() -> None:
    decision = create_valid_decision()

    with pytest.raises(FrozenInstanceError):
        decision.initial_phase = ProjectPhase.REQUIREMENTS


@pytest.mark.parametrize(
    ("field_name", "invalid_value"),
    [
        ("initial_phase", "INITIATION"),
        ("initial_status", "ACTIVE"),
        ("policy_reference", "standard"),
    ],
)
def test_initialization_decision_rejects_invalid_field_types(
    field_name: str,
    invalid_value: str,
) -> None:
    values = {
        "initial_phase": ProjectPhase.INITIATION,
        "initial_status": ProjectOperationalStatus.ACTIVE,
        "policy_reference": LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    }
    values[field_name] = invalid_value

    with pytest.raises(TypeError):
        LifecycleInitializationDecision(**values)

