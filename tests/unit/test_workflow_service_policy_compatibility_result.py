from dataclasses import FrozenInstanceError, replace

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecyclePolicyCompatibilityIssue,
    LifecyclePolicyCompatibilityResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecyclePolicyCompatibilityStatus,
)


@pytest.fixture
def valid_issue() -> LifecyclePolicyCompatibilityIssue:
    return LifecyclePolicyCompatibilityIssue(
        code="APPROVAL_POLICY_MISMATCH",
        description="An existing approval is incompatible with the target policy.",
        affected_area="approvals",
    )


@pytest.fixture
def valid_result(valid_issue):
    return LifecyclePolicyCompatibilityResult(
        status=LifecyclePolicyCompatibilityStatus.REQUIRES_REVIEW,
        issues=(valid_issue,),
    )


def test_creates_valid_result(valid_result, valid_issue):
    assert (
        valid_result.status
        == LifecyclePolicyCompatibilityStatus.REQUIRES_REVIEW
    )
    assert valid_result.issues == (valid_issue,)


@pytest.mark.parametrize(
    "status",
    [
        LifecyclePolicyCompatibilityStatus.COMPATIBLE,
        LifecyclePolicyCompatibilityStatus.INCOMPATIBLE,
        LifecyclePolicyCompatibilityStatus.REQUIRES_REVIEW,
        LifecyclePolicyCompatibilityStatus.UNKNOWN,
    ],
)
def test_accepts_all_compatibility_statuses(status):
    result = LifecyclePolicyCompatibilityResult(
        status=status,
        issues=(),
    )

    assert result.status == status


def test_rejects_invalid_status(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, status="COMPATIBLE")


def test_rejects_non_tuple_issues(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, issues=[])


def test_rejects_invalid_issue_type(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, issues=("invalid-issue",))


def test_accepts_multiple_issues(valid_issue):
    another_issue = LifecyclePolicyCompatibilityIssue(
        code="ARTIFACT_VERSION_MISMATCH",
        description="An artifact version is incompatible.",
        affected_area="artifacts",
    )

    result = LifecyclePolicyCompatibilityResult(
        status=LifecyclePolicyCompatibilityStatus.REQUIRES_REVIEW,
        issues=(valid_issue, another_issue),
    )

    assert len(result.issues) == 2


def test_accepts_empty_issues_with_unknown_status():
    result = LifecyclePolicyCompatibilityResult(
        status=LifecyclePolicyCompatibilityStatus.UNKNOWN,
        issues=(),
    )

    assert result.issues == ()
    assert result.status == LifecyclePolicyCompatibilityStatus.UNKNOWN


def test_result_is_immutable(valid_result):
    with pytest.raises(FrozenInstanceError):
        valid_result.status = LifecyclePolicyCompatibilityStatus.COMPATIBLE