from dataclasses import FrozenInstanceError, replace

import pytest

from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)
from ai_software_development_team.domain.workflow_service.contracts import (
    LifecyclePolicyCompatibilityIssue,
    LifecyclePolicyCompatibilityResult,
    LifecyclePolicyMigrationResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationStatus,
    LifecyclePolicyCompatibilityStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def previous_policy_reference():
    return LifecyclePolicyReference(
        policy_id="standard",
        policy_version="1.0",
    )


@pytest.fixture
def new_policy_reference():
    return LifecyclePolicyReference(
        policy_id="standard",
        policy_version="2.0",
    )


@pytest.fixture
def compatibility_result():
    issue = LifecyclePolicyCompatibilityIssue(
        code="APPROVAL_POLICY_MISMATCH",
        description="An existing approval requires review.",
        affected_area="approvals",
    )

    return LifecyclePolicyCompatibilityResult(
        status=LifecyclePolicyCompatibilityStatus.REQUIRES_REVIEW,
        issues=(issue,),
    )


@pytest.fixture
def valid_result(
    previous_policy_reference,
    new_policy_reference,
    compatibility_result,
):
    return LifecyclePolicyMigrationResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="migration-001",
        previous_policy_reference=previous_policy_reference,
        new_policy_reference=new_policy_reference,
        compatibility_result=compatibility_result,
        error=None,
    )


@pytest.fixture
def valid_error():
    return PlatformError(
        code="LIFECYCLE_POLICY_MIGRATION_REJECTED",
        category=PlatformErrorCategory.BUSINESS_REJECTION,
        message="The policy migration was rejected.",
    )


def test_creates_valid_result(
    valid_result,
    previous_policy_reference,
    new_policy_reference,
    compatibility_result,
):
    assert valid_result.status == LifecycleOperationStatus.SUCCESS
    assert valid_result.operation_id == "migration-001"
    assert valid_result.previous_policy_reference == previous_policy_reference
    assert valid_result.new_policy_reference == new_policy_reference
    assert valid_result.compatibility_result == compatibility_result
    assert valid_result.error is None


@pytest.mark.parametrize(
    "status",
    [
        LifecycleOperationStatus.SUCCESS,
        LifecycleOperationStatus.REJECTED,
        LifecycleOperationStatus.FAILED,
        LifecycleOperationStatus.UNKNOWN,
    ],
)
def test_accepts_all_operation_statuses(valid_result, status):
    result = replace(valid_result, status=status)

    assert result.status == status


def test_rejects_invalid_status(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, status="SUCCESS")


def test_rejects_non_string_operation_id(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, operation_id=123)


def test_rejects_empty_operation_id(valid_result):
    with pytest.raises(ValueError):
        replace(valid_result, operation_id="   ")


def test_rejects_invalid_previous_policy_reference(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, previous_policy_reference="invalid")


def test_rejects_invalid_new_policy_reference(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, new_policy_reference="invalid")


def test_accepts_missing_new_policy_reference(valid_result):
    result = replace(valid_result, new_policy_reference=None)

    assert result.new_policy_reference is None


def test_rejects_invalid_compatibility_result(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, compatibility_result="invalid")


def test_rejects_invalid_error(valid_result):
    with pytest.raises(TypeError):
        replace(valid_result, error="invalid")


def test_accepts_platform_error(valid_result, valid_error):
    result = replace(valid_result, error=valid_error)

    assert result.error == valid_error


def test_accepts_unknown_operation_result_without_new_policy_reference(
    valid_result,
):
    result = replace(
        valid_result,
        status=LifecycleOperationStatus.UNKNOWN,
        new_policy_reference=None,
    )

    assert result.status == LifecycleOperationStatus.UNKNOWN
    assert result.new_policy_reference is None


def test_result_is_immutable(valid_result):
    with pytest.raises(FrozenInstanceError):
        valid_result.operation_id = "another-operation"