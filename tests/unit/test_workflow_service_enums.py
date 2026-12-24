
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    LifecycleOperationStatus,
    LifecyclePolicyCompatibilityStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)


def test_project_phases_have_expected_values():
    assert [phase.value for phase in ProjectPhase] == [
        "INITIATION",
        "REQUIREMENTS",
        "ARCHITECTURE",
        "IMPLEMENTATION",
        "VALIDATION",
        "DELIVERY",
    ]


def test_operational_statuses_have_expected_values():
    assert {status.value for status in ProjectOperationalStatus} == {
        "ACTIVE",
        "WAITING_APPROVAL",
        "BLOCKED",
        "PAUSED",
        "COMPLETED",
        "CANCELLED",
    }


def test_lifecycle_dimensions_are_independent():
    assert LifecycleDimension.PHASE.value == "PHASE"
    assert LifecycleDimension.OPERATIONAL_STATUS.value == "OPERATIONAL_STATUS"


def test_unknown_operation_outcome_is_distinct():
    assert LifecycleOperationStatus.UNKNOWN != LifecycleOperationStatus.FAILED


def test_unknown_policy_compatibility_is_distinct():
    assert (
        LifecyclePolicyCompatibilityStatus.UNKNOWN
        != LifecyclePolicyCompatibilityStatus.COMPATIBLE
    )
