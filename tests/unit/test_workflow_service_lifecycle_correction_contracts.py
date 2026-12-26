
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)
from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleCorrectionRequest,
    LifecycleCorrectionResult,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleOperationStatus,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecycleEvidenceReference,
    LifecyclePolicyReference,
    WorkflowStateSnapshot,
)


@pytest.fixture
def evidence_reference() -> LifecycleEvidenceReference:
    return LifecycleEvidenceReference(
        evidence_id="evidence-001",
        source_component="ValidationService",
        source_object_id="validation-001",
        source_version="1.0",
        observed_at=datetime.now(UTC),
    )


@pytest.fixture
def workflow_state() -> WorkflowStateSnapshot:
    now = datetime.now(UTC)

    return WorkflowStateSnapshot(
        project_id="project-001",
        current_phase=ProjectPhase.INITIATION,
        operational_status=ProjectOperationalStatus.ACTIVE,
        version=2,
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
        code="CORRECTION_FAILED",
        category=PlatformErrorCategory.INTERNAL,
        message="Lifecycle correction failed.",
    )


def create_request(**overrides: object) -> LifecycleCorrectionRequest:
    values: dict[str, object] = {
        "project_id": "project-001",
        "expected_version": 1,
        "correction_operation_id": "correction-001",
        "corrected_phase": ProjectPhase.REQUIREMENTS,
        "corrected_status": None,
        "reason": "Repair incorrect lifecycle phase",
        "evidence_references": (),
        "correlation_id": "correlation-001",
        "causation_id": None,
        "idempotency_key": "idempotency-001",
    }
    values.update(overrides)
    return LifecycleCorrectionRequest(**values)  # type: ignore[arg-type]


def test_creates_valid_correction_request() -> None:
    request = create_request()

    assert request.project_id == "project-001"
    assert request.expected_version == 1
    assert request.corrected_phase is ProjectPhase.REQUIREMENTS
    assert request.corrected_status is None


def test_accepts_correction_of_both_dimensions() -> None:
    request = create_request(
        corrected_phase=ProjectPhase.VALIDATION,
        corrected_status=ProjectOperationalStatus.PAUSED,
    )

    assert request.corrected_phase is ProjectPhase.VALIDATION
    assert request.corrected_status is ProjectOperationalStatus.PAUSED


def test_accepts_status_only_correction() -> None:
    request = create_request(
        corrected_phase=None,
        corrected_status=ProjectOperationalStatus.BLOCKED,
    )

    assert request.corrected_phase is None
    assert request.corrected_status is ProjectOperationalStatus.BLOCKED


def test_accepts_evidence_references(
    evidence_reference: LifecycleEvidenceReference,
) -> None:
    request = create_request(
        evidence_references=(evidence_reference,),
    )

    assert request.evidence_references == (evidence_reference,)


def test_accepts_causation_id() -> None:
    request = create_request(causation_id="causation-001")

    assert request.causation_id == "causation-001"


def test_correction_request_is_immutable() -> None:
    request = create_request()

    with pytest.raises(FrozenInstanceError):
        request.project_id = "modified"  # type: ignore[misc]


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "correction_operation_id",
        "reason",
        "correlation_id",
        "idempotency_key",
    ],
)
@pytest.mark.parametrize("value", ["", "   "])
def test_rejects_empty_required_strings(
    field_name: str,
    value: str,
) -> None:
    with pytest.raises(ValueError, match=field_name):
        create_request(**{field_name: value})


@pytest.mark.parametrize(
    "field_name",
    [
        "project_id",
        "correction_operation_id",
        "reason",
        "correlation_id",
        "idempotency_key",
    ],
)
def test_rejects_non_string_required_fields(field_name: str) -> None:
    with pytest.raises(TypeError, match=field_name):
        create_request(**{field_name: 123})


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "1"])
def test_rejects_invalid_expected_version(value: object) -> None:
    with pytest.raises((TypeError, ValueError), match="expected_version"):
        create_request(expected_version=value)


def test_rejects_missing_corrected_dimensions() -> None:
    with pytest.raises(ValueError, match="at least one"):
        create_request(corrected_phase=None, corrected_status=None)


def test_rejects_invalid_corrected_phase() -> None:
    with pytest.raises(TypeError, match="corrected_phase"):
        create_request(corrected_phase="REQUIREMENTS")


def test_rejects_invalid_corrected_status() -> None:
    with pytest.raises(TypeError, match="corrected_status"):
        create_request(corrected_status="ACTIVE")


def test_rejects_non_tuple_evidence_references() -> None:
    with pytest.raises(TypeError, match="evidence_references"):
        create_request(evidence_references=[])


def test_rejects_invalid_evidence_reference() -> None:
    with pytest.raises(TypeError, match="LifecycleEvidenceReference"):
        create_request(evidence_references=("invalid",))


def test_rejects_invalid_causation_id_type() -> None:
    with pytest.raises(TypeError, match="causation_id"):
        create_request(causation_id=123)


def test_rejects_empty_causation_id() -> None:
    with pytest.raises(ValueError, match="causation_id"):
        create_request(causation_id=" ")


def test_creates_valid_correction_result(
    workflow_state: WorkflowStateSnapshot,
) -> None:
    result = LifecycleCorrectionResult(
        status=LifecycleOperationStatus.SUCCESS,
        operation_id="correction-001",
        workflow_state=workflow_state,
        history_record_id="history-001",
        error=None,
    )

    assert result.status is LifecycleOperationStatus.SUCCESS
    assert result.operation_id == "correction-001"
    assert result.workflow_state is workflow_state
    assert result.history_record_id == "history-001"
    assert result.error is None


def test_accepts_optional_result_fields_as_none() -> None:
    result = LifecycleCorrectionResult(
        status=LifecycleOperationStatus.UNKNOWN,
        operation_id="correction-002",
        workflow_state=None,
        history_record_id=None,
        error=None,
    )

    assert result.workflow_state is None
    assert result.history_record_id is None
    assert result.error is None


def test_accepts_result_error(
    platform_error: PlatformError,
) -> None:
    result = LifecycleCorrectionResult(
        status=LifecycleOperationStatus.FAILED,
        operation_id="correction-003",
        workflow_state=None,
        history_record_id=None,
        error=platform_error,
    )

    assert result.error is platform_error


def test_correction_result_is_immutable() -> None:
    result = LifecycleCorrectionResult(
        status=LifecycleOperationStatus.UNKNOWN,
        operation_id="correction-004",
        workflow_state=None,
        history_record_id=None,
        error=None,
    )

    with pytest.raises(FrozenInstanceError):
        result.operation_id = "modified"  # type: ignore[misc]


def test_result_rejects_invalid_status() -> None:
    with pytest.raises(TypeError, match="status"):
        LifecycleCorrectionResult(
            status="SUCCESS",  # type: ignore[arg-type]
            operation_id="correction-005",
            workflow_state=None,
            history_record_id=None,
            error=None,
        )


def test_result_rejects_empty_operation_id() -> None:
    with pytest.raises(ValueError, match="operation_id"):
        LifecycleCorrectionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id=" ",
            workflow_state=None,
            history_record_id=None,
            error=None,
        )


def test_result_rejects_invalid_workflow_state() -> None:
    with pytest.raises(TypeError, match="workflow_state"):
        LifecycleCorrectionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id="correction-006",
            workflow_state="invalid",  # type: ignore[arg-type]
            history_record_id=None,
            error=None,
        )


def test_result_rejects_empty_history_record_id() -> None:
    with pytest.raises(ValueError, match="history_record_id"):
        LifecycleCorrectionResult(
            status=LifecycleOperationStatus.SUCCESS,
            operation_id="correction-007",
            workflow_state=None,
            history_record_id=" ",
            error=None,
        )


def test_result_rejects_invalid_error() -> None:
    with pytest.raises(TypeError, match="error"):
        LifecycleCorrectionResult(
            status=LifecycleOperationStatus.FAILED,
            operation_id="correction-008",
            workflow_state=None,
            history_record_id=None,
            error="invalid",  # type: ignore[arg-type]
        )
