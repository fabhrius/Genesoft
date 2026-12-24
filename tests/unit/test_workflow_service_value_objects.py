
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyAssignment,
    LifecyclePolicyReference,
    WorkflowStateReference,
)


def test_lifecycle_policy_reference_can_be_created():
    reference = LifecyclePolicyReference(
        policy_id="standard-lifecycle",
        policy_version="1.0",
    )

    assert reference.policy_id == "standard-lifecycle"
    assert reference.policy_version == "1.0"


def test_lifecycle_policy_reference_is_immutable():
    reference = LifecyclePolicyReference(
        policy_id="standard-lifecycle",
        policy_version="1.0",
    )

    with pytest.raises(FrozenInstanceError):
        reference.policy_id = "another-policy"


def test_lifecycle_policy_assignment_can_be_created():
    policy_reference = LifecyclePolicyReference(
        policy_id="standard-lifecycle",
        policy_version="1.0",
    )
    assigned_at = datetime.now(timezone.utc)

    assignment = LifecyclePolicyAssignment(
        project_id="project-001",
        policy_reference=policy_reference,
        assigned_at=assigned_at,
        assignment_operation_id="operation-001",
    )

    assert assignment.project_id == "project-001"
    assert assignment.policy_reference == policy_reference
    assert assignment.assigned_at == assigned_at
    assert assignment.assignment_operation_id == "operation-001"


def test_lifecycle_policy_assignment_is_immutable():
    assignment = LifecyclePolicyAssignment(
        project_id="project-001",
        policy_reference=LifecyclePolicyReference(
            policy_id="standard-lifecycle",
            policy_version="1.0",
        ),
        assigned_at=datetime.now(timezone.utc),
        assignment_operation_id="operation-001",
    )

    with pytest.raises(FrozenInstanceError):
        assignment.project_id = "project-002"


def test_workflow_state_reference_can_be_created():
    reference = WorkflowStateReference(
        project_id="project-001",
        version=3,
    )

    assert reference.project_id == "project-001"
    assert reference.version == 3


def test_workflow_state_reference_is_immutable():
    reference = WorkflowStateReference(
        project_id="project-001",
        version=3,
    )

    with pytest.raises(FrozenInstanceError):
        reference.version = 4
