
import pytest

from ai_software_development_team.application.shared.security.trusted_execution_context import (
    TrustedExecutionContext,
)


def create_valid_context() -> TrustedExecutionContext:
    return TrustedExecutionContext(
        actor_id="user-123",
        authorized_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
        project_id="project-456",
        authorization_decision_reference="auth-decision-789",
    )


def test_trusted_execution_context_can_be_created():
    context = create_valid_context()

    assert context.actor_id == "user-123"
    assert (
        context.authorized_operation
        == "WORKFLOW_REQUEST_PHASE_TRANSITION"
    )
    assert context.project_id == "project-456"
    assert (
        context.authorization_decision_reference
        == "auth-decision-789"
    )


def test_trusted_execution_context_accepts_platform_wide_scope():
    context = TrustedExecutionContext(
        actor_id="platform-service",
        authorized_operation="PLATFORM_OPERATION",
        project_id=None,
        authorization_decision_reference="auth-decision-001",
    )

    assert context.project_id is None


@pytest.mark.parametrize(
    "field_name",
    [
        "actor_id",
        "authorized_operation",
        "authorization_decision_reference",
    ],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_context_rejects_empty_required_string_fields(
    field_name,
    value,
):
    values = {
        "actor_id": "user-123",
        "authorized_operation": "WORKFLOW_REQUEST_PHASE_TRANSITION",
        "project_id": "project-456",
        "authorization_decision_reference": "auth-decision-789",
    }
    values[field_name] = value

    with pytest.raises(ValueError):
        TrustedExecutionContext(**values)


@pytest.mark.parametrize(
    "field_name",
    [
        "actor_id",
        "authorized_operation",
        "authorization_decision_reference",
    ],
)
def test_context_rejects_invalid_required_string_types(field_name):
    values = {
        "actor_id": "user-123",
        "authorized_operation": "WORKFLOW_REQUEST_PHASE_TRANSITION",
        "project_id": "project-456",
        "authorization_decision_reference": "auth-decision-789",
    }
    values[field_name] = 123

    with pytest.raises(TypeError):
        TrustedExecutionContext(**values)


@pytest.mark.parametrize("project_id", ["", "   "])
def test_context_rejects_empty_project_scope(project_id):
    with pytest.raises(ValueError):
        TrustedExecutionContext(
            actor_id="user-123",
            authorized_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
            project_id=project_id,
            authorization_decision_reference="auth-decision-789",
        )


def test_context_rejects_invalid_project_scope_type():
    with pytest.raises(TypeError):
        TrustedExecutionContext(
            actor_id="user-123",
            authorized_operation="WORKFLOW_REQUEST_PHASE_TRANSITION",
            project_id=123,
            authorization_decision_reference="auth-decision-789",
        )


def test_trusted_execution_context_is_immutable():
    context = create_valid_context()

    with pytest.raises(AttributeError):
        context.actor_id = "another-user"
