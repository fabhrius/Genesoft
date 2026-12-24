
from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleTransition,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    ProjectOperationalStatus,
    ProjectPhase,
)


def test_valid_phase_transition_can_be_created():
    transition = LifecycleTransition(
        dimension=LifecycleDimension.PHASE,
        previous_value=ProjectPhase.IMPLEMENTATION,
        new_value=ProjectPhase.VALIDATION,
    )

    assert transition.dimension == LifecycleDimension.PHASE
    assert transition.previous_value == ProjectPhase.IMPLEMENTATION
    assert transition.new_value == ProjectPhase.VALIDATION


def test_valid_operational_status_transition_can_be_created():
    transition = LifecycleTransition(
        dimension=LifecycleDimension.OPERATIONAL_STATUS,
        previous_value=ProjectOperationalStatus.ACTIVE,
        new_value=ProjectOperationalStatus.BLOCKED,
    )

    assert transition.dimension == LifecycleDimension.OPERATIONAL_STATUS
    assert transition.previous_value == ProjectOperationalStatus.ACTIVE
    assert transition.new_value == ProjectOperationalStatus.BLOCKED


@pytest.mark.parametrize(
    ("dimension", "previous_value", "new_value"),
    [
        (
            LifecycleDimension.PHASE,
            ProjectOperationalStatus.ACTIVE,
            ProjectPhase.IMPLEMENTATION,
        ),
        (
            LifecycleDimension.PHASE,
            ProjectPhase.IMPLEMENTATION,
            ProjectOperationalStatus.ACTIVE,
        ),
        (
            LifecycleDimension.OPERATIONAL_STATUS,
            ProjectPhase.IMPLEMENTATION,
            ProjectOperationalStatus.ACTIVE,
        ),
    ],
)
def test_transition_rejects_values_from_wrong_dimension(
    dimension,
    previous_value,
    new_value,
):
    with pytest.raises(ValueError):
        LifecycleTransition(
            dimension=dimension,
            previous_value=previous_value,
            new_value=new_value,
        )


@pytest.mark.parametrize(
    "dimension",
    [
        LifecycleDimension.PHASE,
        LifecycleDimension.OPERATIONAL_STATUS,
    ],
)
def test_transition_rejects_equal_values(dimension):
    value = (
        ProjectPhase.IMPLEMENTATION
        if dimension == LifecycleDimension.PHASE
        else ProjectOperationalStatus.ACTIVE
    )

    with pytest.raises(ValueError):
        LifecycleTransition(
            dimension=dimension,
            previous_value=value,
            new_value=value,
        )


def test_transition_is_immutable():
    transition = LifecycleTransition(
        dimension=LifecycleDimension.PHASE,
        previous_value=ProjectPhase.IMPLEMENTATION,
        new_value=ProjectPhase.VALIDATION,
    )

    with pytest.raises(FrozenInstanceError):
        transition.new_value = ProjectPhase.DELIVERY
