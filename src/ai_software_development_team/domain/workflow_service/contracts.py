
from dataclasses import dataclass
from typing import TypeAlias

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleDimension,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)

LifecycleValue: TypeAlias = ProjectPhase | ProjectOperationalStatus


@dataclass(frozen=True)
class LifecycleTransition:
    dimension: LifecycleDimension
    previous_value: LifecycleValue
    new_value: LifecycleValue

    def __post_init__(self) -> None:
        if not isinstance(self.dimension, LifecycleDimension):
            raise ValueError("dimension must be a LifecycleDimension")

        if self.dimension == LifecycleDimension.PHASE:
            expected_type = ProjectPhase
        else:
            expected_type = ProjectOperationalStatus

        if not isinstance(self.previous_value, expected_type):
            raise ValueError(
                "previous_value must belong to the enumeration "
                "associated with dimension"
            )

        if not isinstance(self.new_value, expected_type):
            raise ValueError(
                "new_value must belong to the enumeration "
                "associated with dimension"
            )

        if self.previous_value == self.new_value:
            raise ValueError("previous_value and new_value must differ")



@dataclass(frozen=True)
class TransitionPolicyDecision:
    permitted: bool
    rejection_code: str | None
    required_prerequisites: tuple[str, ...]
    policy_reference: LifecyclePolicyReference


@dataclass(frozen=True)
class LifecycleInvariantViolation:
    code: str
    description: str


@dataclass(frozen=True)
class LifecycleInvariantResult:
    valid: bool
    violations: tuple[LifecycleInvariantViolation, ...]



@dataclass(frozen=True)
class LifecycleOperationQuery:
    operation_id: str

