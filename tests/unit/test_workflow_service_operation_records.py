
from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationState,
    LifecycleOperationStatus,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleOperationRecord,
)


@pytest.fixture
def operation_record():
    now = datetime.now(timezone.utc)

    return LifecycleOperationRecord(
        operation_id="operation-001",
        project_id="project-001",
        operation_type="PHASE_TRANSITION",
        state=LifecycleOperationState.COMPLETED,
        idempotency_key="idempotency-001",
        request_fingerprint="fingerprint-001",
        result_status=LifecycleOperationStatus.SUCCESS,
        lifecycle_version_before=1,
        lifecycle_version_after=2,
        created_at=now,
        updated_at=now,
    )


def test_operation_record_can_be_created(operation_record):
    assert operation_record.operation_id == "operation-001"
    assert operation_record.project_id == "project-001"
    assert operation_record.operation_type == "PHASE_TRANSITION"
    assert operation_record.state == LifecycleOperationState.COMPLETED
    assert operation_record.idempotency_key == "idempotency-001"
    assert operation_record.request_fingerprint == "fingerprint-001"
    assert operation_record.result_status == LifecycleOperationStatus.SUCCESS
    assert operation_record.lifecycle_version_before == 1
    assert operation_record.lifecycle_version_after == 2


def test_operation_record_supports_optional_fields_as_none():
    now = datetime.now(timezone.utc)

    record = LifecycleOperationRecord(
        operation_id="operation-002",
        project_id="project-001",
        operation_type="STATUS_TRANSITION",
        state=LifecycleOperationState.RECEIVED,
        idempotency_key=None,
        request_fingerprint="fingerprint-002",
        result_status=None,
        lifecycle_version_before=None,
        lifecycle_version_after=None,
        created_at=now,
        updated_at=now,
    )

    assert record.idempotency_key is None
    assert record.result_status is None
    assert record.lifecycle_version_before is None
    assert record.lifecycle_version_after is None


def test_operation_record_is_immutable(operation_record):
    with pytest.raises(FrozenInstanceError):
        operation_record.state = LifecycleOperationState.FAILED
