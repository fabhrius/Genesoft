from dataclasses import FrozenInstanceError
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleCorrectionResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationState,
    LifecycleOperationStatus,
)
from ai_software_development_team.domain.workflow_service.results import (
    LifecycleOperationOutcome,
    LifecycleOperationQueryResult,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleOperationRecord,
)


def create_operation_record() -> LifecycleOperationRecord:
    now = datetime.now(timezone.utc)

    return LifecycleOperationRecord(
        operation_id="operation-001",
        project_id="project-001",
        operation_type="LIFECYCLE_CORRECTION",
        state=LifecycleOperationState.COMPLETED,
        idempotency_key="idempotency-001",
        request_fingerprint="fingerprint-001",
        result_status=LifecycleOperationStatus.SUCCESS,
        lifecycle_version_before=1,
        lifecycle_version_after=2,
        created_at=now,
        updated_at=now,
    )


def create_correction_result() -> LifecycleCorrectionResult:
    return LifecycleCorrectionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-001",
        workflow_state=None,
        history_record_id="history-001",
        error=None,
    )


def test_operation_query_result_can_represent_completed_operation():
    operation = create_operation_record()
    result = create_correction_result()

    query_result = LifecycleOperationQueryResult(
        operation=operation,
        result=result,
        error=None,
    )

    assert query_result.operation == operation
    assert query_result.result == result
    assert query_result.error is None


def test_operation_query_result_can_represent_unknown_operation():
    operation = create_operation_record()

    query_result = LifecycleOperationQueryResult(
        operation=operation,
        result=None,
        error=None,
    )

    assert query_result.operation == operation
    assert query_result.result is None


def test_operation_query_result_can_represent_missing_operation():
    query_result = LifecycleOperationQueryResult(
        operation=None,
        result=None,
        error=None,
    )

    assert query_result.operation is None
    assert query_result.result is None


def test_operation_query_result_rejects_result_without_operation():
    result = create_correction_result()

    with pytest.raises(ValueError, match="operation is absent"):
        LifecycleOperationQueryResult(
            operation=None,
            result=result,
            error=None,
        )


def test_operation_query_result_rejects_mismatched_operation_ids():
    operation = create_operation_record()

    result = LifecycleCorrectionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="operation-002",
        workflow_state=None,
        history_record_id="history-001",
        error=None,
    )

    with pytest.raises(ValueError, match="same operation_id"):
        LifecycleOperationQueryResult(
            operation=operation,
            result=result,
            error=None,
        )


def test_operation_query_result_rejects_invalid_operation_type():
    with pytest.raises(TypeError, match="LifecycleOperationRecord"):
        LifecycleOperationQueryResult(
            operation="invalid",
            result=None,
            error=None,
        )


def test_operation_query_result_rejects_unsupported_result_type():
    operation = create_operation_record()

    with pytest.raises(TypeError, match="LifecycleOperationOutcome"):
        LifecycleOperationQueryResult(
            operation=operation,
            result="invalid",
            error=None,
        )


def test_operation_query_result_is_immutable():
    query_result = LifecycleOperationQueryResult(
        operation=create_operation_record(),
        result=None,
        error=None,
    )

    with pytest.raises(FrozenInstanceError):
        query_result.result = create_correction_result()


def test_lifecycle_operation_outcome_contains_supported_result_types():
    assert LifecycleOperationOutcome is not None