from dataclasses import FrozenInstanceError
from inspect import signature
from typing import get_type_hints

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleInvariantResult,
    LifecycleInvariantViolation,
)
from ai_software_development_team.domain.workflow_service.policies import (
    LifecycleInvariantValidator,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    WorkflowStateSnapshot,
)


def test_invariant_violation_can_be_created():
    violation = LifecycleInvariantViolation(
        code="COMPLETION_CONDITION_UNSATISFIED",
        description="A required delivery condition is not satisfied.",
    )

    assert violation.code == "COMPLETION_CONDITION_UNSATISFIED"
    assert violation.description == (
        "A required delivery condition is not satisfied."
    )


def test_invariant_violation_is_immutable():
    violation = LifecycleInvariantViolation(
        code="INVALID_STATE",
        description="The workflow state is inconsistent.",
    )

    with pytest.raises(FrozenInstanceError):
        violation.code = "OTHER_ERROR"


def test_valid_invariant_result_can_be_created():
    result = LifecycleInvariantResult(
        valid=True,
        violations=(),
    )

    assert result.valid is True
    assert result.violations == ()


def test_invalid_invariant_result_can_be_created():
    violation = LifecycleInvariantViolation(
        code="INVALID_STATE",
        description="The workflow state is inconsistent.",
    )

    result = LifecycleInvariantResult(
        valid=False,
        violations=(violation,),
    )

    assert result.valid is False
    assert result.violations == (violation,)


def test_invariant_result_is_immutable():
    result = LifecycleInvariantResult(
        valid=True,
        violations=(),
    )

    with pytest.raises(FrozenInstanceError):
        result.valid = False


def test_invariant_validator_has_expected_contract():
    method = LifecycleInvariantValidator.validate

    assert tuple(signature(method).parameters) == (
        "self",
        "workflow_state",
    )

    assert get_type_hints(method) == {
        "workflow_state": WorkflowStateSnapshot,
        "return": LifecycleInvariantResult,
    }