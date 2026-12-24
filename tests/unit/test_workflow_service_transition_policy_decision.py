
from dataclasses import FrozenInstanceError

import pytest

# from datetime import datetime, timezone
from ai_software_development_team.domain.workflow_service.contracts import (
    TransitionPolicyDecision,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def policy_reference():
    return LifecyclePolicyReference(
        policy_id="standard-lifecycle",
        policy_version="1.0",
    )


def test_permitted_decision_can_be_created(policy_reference):
    decision = TransitionPolicyDecision(
        permitted=True,
        rejection_code=None,
        required_prerequisites=("requirements_approved",),
        policy_reference=policy_reference,
    )

    assert decision.permitted is True
    assert decision.rejection_code is None
    assert decision.required_prerequisites == ("requirements_approved",)
    assert decision.policy_reference == policy_reference


def test_rejected_decision_can_be_created(policy_reference):
    decision = TransitionPolicyDecision(
        permitted=False,
        rejection_code="PHASE_TRANSITION_NOT_ALLOWED",
        required_prerequisites=(),
        policy_reference=policy_reference,
    )

    assert decision.permitted is False
    assert decision.rejection_code == "PHASE_TRANSITION_NOT_ALLOWED"
    assert decision.required_prerequisites == ()
    assert decision.policy_reference == policy_reference


def test_decision_can_contain_multiple_prerequisites(policy_reference):
    prerequisites = (
        "requirements_approved",
        "architecture_documented",
        "security_review_completed",
    )

    decision = TransitionPolicyDecision(
        permitted=True,
        rejection_code=None,
        required_prerequisites=prerequisites,
        policy_reference=policy_reference,
    )

    assert decision.required_prerequisites == prerequisites


def test_decision_is_immutable(policy_reference):
    decision = TransitionPolicyDecision(
        permitted=True,
        rejection_code=None,
        required_prerequisites=(),
        policy_reference=policy_reference,
    )

    with pytest.raises(FrozenInstanceError):
        decision.permitted = False


def test_decision_preserves_policy_reference(policy_reference):
    decision = TransitionPolicyDecision(
        permitted=True,
        rejection_code=None,
        required_prerequisites=(),
        policy_reference=policy_reference,
    )

    assert decision.policy_reference.policy_id == "standard-lifecycle"
    assert decision.policy_reference.policy_version == "1.0"
