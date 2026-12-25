import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    PrerequisiteDefinition,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    PrerequisiteRequirementType,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_definition() -> PrerequisiteDefinition:
    return PrerequisiteDefinition(
        prerequisite_code="REQUIREMENTS_APPROVED",
        target_dimension=LifecycleDimension.PHASE,
        target_value=ProjectPhase.ARCHITECTURE,
        requirement_type=PrerequisiteRequirementType.MANDATORY,
        evidence_source="ApprovalService",
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    )


def test_creates_valid_prerequisite_definition(
    valid_definition: PrerequisiteDefinition,
) -> None:
    assert valid_definition.prerequisite_code == "REQUIREMENTS_APPROVED"
    assert valid_definition.target_dimension == LifecycleDimension.PHASE
    assert valid_definition.target_value == ProjectPhase.ARCHITECTURE
    assert (
        valid_definition.requirement_type
        == PrerequisiteRequirementType.MANDATORY
    )


def test_accepts_operational_status_dimension() -> None:
    definition = PrerequisiteDefinition(
        prerequisite_code="NO_ACTIVE_BLOCKERS",
        target_dimension=LifecycleDimension.OPERATIONAL_STATUS,
        target_value=ProjectOperationalStatus.COMPLETED,
        requirement_type=PrerequisiteRequirementType.CONDITIONAL,
        evidence_source="BlockerService",
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
    )

    assert definition.target_value == ProjectOperationalStatus.COMPLETED


@pytest.mark.parametrize(
    "field,value,exception",
    [
        ("prerequisite_code", "", ValueError),
        ("prerequisite_code", None, TypeError),
        ("target_dimension", "PHASE", TypeError),
        ("target_value", ProjectOperationalStatus.ACTIVE, TypeError),
        ("requirement_type", "MANDATORY", TypeError),
        ("evidence_source", "", ValueError),
        ("evidence_source", None, TypeError),
        ("policy_reference", None, TypeError),
    ],
)
def test_rejects_invalid_definition_fields(
    valid_definition: PrerequisiteDefinition,
    field: str,
    value: object,
    exception: type[Exception],
) -> None:
    with pytest.raises(exception):
        PrerequisiteDefinition(
            **{
                **valid_definition.__dict__,
                field: value,
            }
        )


def test_definition_is_immutable(
    valid_definition: PrerequisiteDefinition,
) -> None:
    with pytest.raises(AttributeError):
        valid_definition.prerequisite_code = "CHANGED"  # type: ignore[misc]