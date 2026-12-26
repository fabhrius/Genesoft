
from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecyclePolicyMigrationRequest,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_request() -> LifecyclePolicyMigrationRequest:
    return LifecyclePolicyMigrationRequest(
        project_id="project-001",
        expected_lifecycle_version=3,
        current_policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
        target_policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="2.0",
        ),
        reason="Upgrade lifecycle policy",
        migration_operation_id="migration-001",
        correlation_id="correlation-001",
        causation_id=None,
        idempotency_key="idempotency-001",
    )


def test_creates_valid_request(valid_request):
    assert valid_request.project_id == "project-001"
    assert valid_request.expected_lifecycle_version == 3
    assert valid_request.current_policy_reference.policy_version == "1.0"
    assert valid_request.target_policy_reference.policy_version == "2.0"


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "reason",
        "migration_operation_id",
        "correlation_id",
        "idempotency_key",
    ],
)
def test_rejects_non_string_required_fields(valid_request, field_name):
    with pytest.raises(TypeError):
        setattr_value = {
            **valid_request.__dict__,
            field_name: 123,
        }
        LifecyclePolicyMigrationRequest(**setattr_value)


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "reason",
        "migration_operation_id",
        "correlation_id",
        "idempotency_key",
    ],
)
def test_rejects_empty_required_fields(valid_request, field_name):
    with pytest.raises(ValueError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                field_name: "   ",
            }
        )


@pytest.mark.parametrize("version", [0, -1])
def test_rejects_non_positive_lifecycle_version(valid_request, version):
    with pytest.raises(ValueError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                "expected_lifecycle_version": version,
            }
        )


@pytest.mark.parametrize("version", [True, 3.5, "3"])
def test_rejects_non_integer_lifecycle_version(valid_request, version):
    with pytest.raises(TypeError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                "expected_lifecycle_version": version,
            }
        )


@pytest.mark.parametrize(
    "field_name",
    [
        "current_policy_reference",
        "target_policy_reference",
    ],
)
def test_rejects_invalid_policy_reference(valid_request, field_name):
    with pytest.raises(TypeError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                field_name: "invalid-reference",
            }
        )


def test_rejects_invalid_causation_id_type(valid_request):
    with pytest.raises(TypeError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                "causation_id": 123,
            }
        )


def test_rejects_empty_causation_id(valid_request):
    with pytest.raises(ValueError):
        LifecyclePolicyMigrationRequest(
            **{
                **valid_request.__dict__,
                "causation_id": "   ",
            }
        )


def test_accepts_optional_causation_id(valid_request):
    request = LifecyclePolicyMigrationRequest(
        **{
            **valid_request.__dict__,
            "causation_id": "operation-previous",
        }
    )

    assert request.causation_id == "operation-previous"


def test_accepts_same_current_and_target_policy_reference(valid_request):
    request = LifecyclePolicyMigrationRequest(
        **{
            **valid_request.__dict__,
            "target_policy_reference": valid_request.current_policy_reference,
        }
    )

    assert request.target_policy_reference == request.current_policy_reference


def test_request_is_immutable(valid_request):
    with pytest.raises(FrozenInstanceError):
        valid_request.project_id = "another-project"
