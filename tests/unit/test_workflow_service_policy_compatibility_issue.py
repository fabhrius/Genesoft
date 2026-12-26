from dataclasses import FrozenInstanceError, replace

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecyclePolicyCompatibilityIssue,
)


@pytest.fixture
def valid_issue() -> LifecyclePolicyCompatibilityIssue:
    return LifecyclePolicyCompatibilityIssue(
        code="APPROVAL_POLICY_MISMATCH",
        description="An existing approval is incompatible with the target policy.",
        affected_area="approvals",
    )


def test_creates_valid_issue(valid_issue):
    assert valid_issue.code == "APPROVAL_POLICY_MISMATCH"
    assert (
        valid_issue.description
        == "An existing approval is incompatible with the target policy."
    )
    assert valid_issue.affected_area == "approvals"


@pytest.mark.parametrize(
    "field_name",
    ["code", "description", "affected_area"],
)
def test_rejects_non_string_fields(valid_issue, field_name):
    with pytest.raises(TypeError):
        replace(valid_issue, **{field_name: 123})


@pytest.mark.parametrize(
    "field_name",
    ["code", "description", "affected_area"],
)
def test_rejects_empty_fields(valid_issue, field_name):
    with pytest.raises(ValueError):
        replace(valid_issue, **{field_name: "   "})


def test_issue_is_immutable(valid_issue):
    with pytest.raises(FrozenInstanceError):
        valid_issue.code = "ANOTHER_CODE"