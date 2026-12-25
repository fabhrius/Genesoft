import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteQuery,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_query() -> PrerequisiteQuery:
    return PrerequisiteQuery(
        project_id="project-001",
        prerequisite_code="REQUIREMENTS_APPROVED",
        lifecycle_dimension=LifecycleDimension.PHASE,
        target_value=ProjectPhase.ARCHITECTURE,
        expected_workflow_version=3,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    )


def test_creates_valid_prerequisite_query(
    valid_query: PrerequisiteQuery,
) -> None:
    assert valid_query.project_id == "project-001"
    assert valid_query.prerequisite_code == "REQUIREMENTS_APPROVED"
    assert valid_query.lifecycle_dimension == LifecycleDimension.PHASE
    assert valid_query.target_value == ProjectPhase.ARCHITECTURE
    assert valid_query.expected_workflow_version == 3


def test_accepts_operational_status_dimension() -> None:
    query = PrerequisiteQuery(
        project_id="project-001",
        prerequisite_code="NO_ACTIVE_BLOCKERS",
        lifecycle_dimension=LifecycleDimension.OPERATIONAL_STATUS,
        target_value=ProjectOperationalStatus.COMPLETED,
        expected_workflow_version=5,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    )

    assert query.target_value == ProjectOperationalStatus.COMPLETED


@pytest.mark.parametrize(
    "field,value,exception",
    [
        ("project_id", "", ValueError),
        ("project_id", None, TypeError),
        ("prerequisite_code", "", ValueError),
        ("prerequisite_code", None, TypeError),
        ("lifecycle_dimension", "PHASE", TypeError),
        ("target_value", ProjectOperationalStatus.ACTIVE, TypeError),
        ("expected_workflow_version", 0, ValueError),
        ("expected_workflow_version", -1, ValueError),
        ("expected_workflow_version", True, TypeError),
        ("expected_workflow_version", "3", TypeError),
        ("policy_reference", None, TypeError),
    ],
)
def test_rejects_invalid_query_fields(
    valid_query: PrerequisiteQuery,
    field: str,
    value: object,
    exception: type[Exception],
) -> None:
    with pytest.raises(exception):
        PrerequisiteQuery(
            **{
                **valid_query.__dict__,
                field: value,
            }
        )


def test_query_is_immutable(valid_query: PrerequisiteQuery) -> None:
    with pytest.raises(AttributeError):
        valid_query.project_id = "changed"  # type: ignore[misc]