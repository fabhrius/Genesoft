from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)
from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.results import (
    WorkflowStateQueryResult,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
    WorkflowStateSnapshot,
)


@pytest.fixture
def workflow_state() -> WorkflowStateSnapshot:
    now = datetime.now(UTC)

    return WorkflowStateSnapshot(
        project_id="project-001",
        current_phase=ProjectPhase.INITIATION,
        operational_status=ProjectOperationalStatus.ACTIVE,
        version=1,
        policy_reference=LifecyclePolicyReference(
            policy_id="default-policy",
            policy_version="1.0",
        ),
        created_at=now,
        updated_at=now,
    )


@pytest.fixture
def platform_error() -> PlatformError:
    return PlatformError(
        code="WORKFLOW_NOT_INITIALIZED",
        category=PlatformErrorCategory.BUSINESS_REJECTION,
        message="Workflow has not been initialized.",
    )


def test_query_result_accepts_initialized_workflow(
    workflow_state: WorkflowStateSnapshot,
) -> None:
    result = WorkflowStateQueryResult(
        workflow_state=workflow_state,
        error=None,
    )

    assert result.workflow_state is workflow_state
    assert result.error is None


def test_query_result_accepts_error_without_workflow(
    platform_error: PlatformError,
) -> None:
    result = WorkflowStateQueryResult(
        workflow_state=None,
        error=platform_error,
    )

    assert result.workflow_state is None
    assert result.error is platform_error


def test_query_result_is_immutable(
    workflow_state: WorkflowStateSnapshot,
) -> None:
    result = WorkflowStateQueryResult(
        workflow_state=workflow_state,
        error=None,
    )

    with pytest.raises(FrozenInstanceError):
        result.workflow_state = None  # type: ignore[misc]


def test_query_result_rejects_both_fields_as_none() -> None:
    with pytest.raises(ValueError, match="both be None"):
        WorkflowStateQueryResult(
            workflow_state=None,
            error=None,
        )


def test_query_result_rejects_both_fields_present(
    workflow_state: WorkflowStateSnapshot,
    platform_error: PlatformError,
) -> None:
    with pytest.raises(ValueError, match="both be present"):
        WorkflowStateQueryResult(
            workflow_state=workflow_state,
            error=platform_error,
        )


def test_query_result_rejects_invalid_workflow_state() -> None:
    with pytest.raises(TypeError, match="workflow_state"):
        WorkflowStateQueryResult(
            workflow_state="invalid",  # type: ignore[arg-type]
            error=None,
        )


def test_query_result_rejects_invalid_error() -> None:
    with pytest.raises(TypeError, match="error"):
        WorkflowStateQueryResult(
            workflow_state=None,
            error="invalid",  # type: ignore[arg-type]
        )