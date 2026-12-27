
import pytest

from ai_software_development_team.application.shared.security import (
    trusted_execution_context_validator as validator,
)
from ai_software_development_team.application.shared.security.trusted_execution_context import (
    TrustedExecutionContext,
)
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


def create_valid_context() -> TrustedExecutionContext:
    return TrustedExecutionContext(
        actor_id="user-123",
        authorized_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        project_id="project-456",
        authorization_decision_reference="auth-decision-789",
    )


def test_validator_accepts_matching_context():
    result = validator.validate_trusted_execution_context(
        context=create_valid_context(),
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert result is None


def test_validator_accepts_matching_platform_wide_context():
    context = TrustedExecutionContext(
        actor_id="platform-service",
        authorized_operation="PLATFORM_OPERATION",
        project_id=None,
        authorization_decision_reference="auth-decision-001",
    )

    result = validator.validate_trusted_execution_context(
        context=context,
        expected_operation="PLATFORM_OPERATION",
        expected_project_id=None,
    )

    assert result is None


def test_validator_rejects_missing_context():
    result = validator.validate_trusted_execution_context(
        context=None,
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert result.code == validator.TrustedExecutionContextErrorCode.MISSING_CONTEXT.value
    assert result.category is PlatformErrorCategory.AUTHORIZATION


def test_validator_rejects_invalid_context_type():
    result = validator.validate_trusted_execution_context(
        context="invalid-context",
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert result.code == validator.TrustedExecutionContextErrorCode.INVALID_CONTEXT.value


def test_validator_rejects_invalid_actor_identity():
    context = create_valid_context()
    object.__setattr__(context, "actor_id", " ")

    result = validator.validate_trusted_execution_context(
        context=context,
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert (
        result.code
        == validator.TrustedExecutionContextErrorCode.INVALID_ACTOR_IDENTITY.value
    )


def test_validator_rejects_operation_mismatch():
    result = validator.validate_trusted_execution_context(
        context=create_valid_context(),
        expected_operation="WORKFLOW_INITIALIZE",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert (
        result.code
        == validator.TrustedExecutionContextErrorCode.AUTHORIZED_OPERATION_MISMATCH.value
    )


def test_validator_rejects_project_scope_mismatch():
    result = validator.validate_trusted_execution_context(
        context=create_valid_context(),
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="another-project",
    )

    assert isinstance(result, PlatformError)
    assert result.code == validator.TrustedExecutionContextErrorCode.PROJECT_SCOPE_MISMATCH.value


def test_validator_rejects_platform_wide_context_for_project_operation():
    context = TrustedExecutionContext(
        actor_id="platform-service",
        authorized_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        project_id=None,
        authorization_decision_reference="auth-decision-001",
    )

    result = validator.validate_trusted_execution_context(
        context=context,
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert result.code == validator.TrustedExecutionContextErrorCode.PROJECT_SCOPE_MISMATCH.value


def test_validator_rejects_invalid_authorization_reference():
    context = create_valid_context()
    object.__setattr__(context, "authorization_decision_reference", " ")

    result = validator.validate_trusted_execution_context(
        context=context,
        expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        expected_project_id="project-456",
    )

    assert isinstance(result, PlatformError)
    assert (
        result.code
        == validator.TrustedExecutionContextErrorCode.INVALID_AUTHORIZATION_REFERENCE.value
    )


@pytest.mark.parametrize("expected_operation", ["", " "])
def test_validator_rejects_invalid_expected_operation(expected_operation):
    with pytest.raises(ValueError):
        validator.validate_trusted_execution_context(
            context=create_valid_context(),
            expected_operation=expected_operation,
            expected_project_id="project-456",
        )


@pytest.mark.parametrize("expected_project_id", ["", " "])
def test_validator_rejects_invalid_expected_project_id(expected_project_id):
    with pytest.raises(ValueError):
        validator.validate_trusted_execution_context(
            context=create_valid_context(),
            expected_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
            expected_project_id=expected_project_id,
        )
