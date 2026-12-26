from dataclasses import FrozenInstanceError, replace
from datetime import datetime, timezone

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleHistoryRecord,
)
from ai_software_development_team.domain.workflow_service.enums import (
    LifecycleHistoryRecordType,
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
)


@pytest.fixture
def valid_record() -> LifecycleHistoryRecord:
    return LifecycleHistoryRecord(
        history_record_id="history-001",
        project_id="project-001",
        record_type=LifecycleHistoryRecordType.PHASE_CHANGED,
        previous_phase=ProjectPhase.REQUIREMENTS,
        new_phase=ProjectPhase.ARCHITECTURE,
        previous_status=ProjectOperationalStatus.ACTIVE,
        new_status=ProjectOperationalStatus.ACTIVE,
        lifecycle_version_before=3,
        lifecycle_version_after=4,
        operation_id="operation-001",
        actor_id="director-001",
        reason="Architecture phase started.",
        policy_reference=LifecyclePolicyReference(
            policy_id="standard",
            policy_version="1.0",
        ),
        evidence_snapshot_id="evidence-001",
        authorization_decision_reference="authorization-001",
        correction_operation_id=None,
        policy_migration_operation_id=None,
        correlation_id="correlation-001",
        causation_id="causation-001",
        recorded_at=datetime(2026, 12, 26, tzinfo=timezone.utc),
    )


def test_creates_valid_record(valid_record):
    assert valid_record.history_record_id == "history-001"
    assert valid_record.project_id == "project-001"
    assert valid_record.record_type == LifecycleHistoryRecordType.PHASE_CHANGED
    assert valid_record.previous_phase == ProjectPhase.REQUIREMENTS
    assert valid_record.new_phase == ProjectPhase.ARCHITECTURE
    assert valid_record.lifecycle_version_before == 3
    assert valid_record.lifecycle_version_after == 4


@pytest.mark.parametrize(
    "field_name",
    [
        "history_record_id",
        "project_id",
        "operation_id",
        "actor_id",
        "reason",
        "correlation_id",
    ],
)
def test_rejects_non_string_required_fields(valid_record, field_name):
    with pytest.raises(TypeError):
        replace(valid_record, **{field_name: 123})


@pytest.mark.parametrize(
    "field_name",
    [
        "history_record_id",
        "project_id",
        "operation_id",
        "actor_id",
        "reason",
        "correlation_id",
    ],
)
def test_rejects_empty_required_fields(valid_record, field_name):
    with pytest.raises(ValueError):
        replace(valid_record, **{field_name: "   "})


def test_rejects_invalid_record_type(valid_record):
    with pytest.raises(TypeError):
        replace(valid_record, record_type="PHASE_CHANGED")


@pytest.mark.parametrize(
    ("field_name", "invalid_value"),
    [
        ("previous_phase", "REQUIREMENTS"),
        ("new_phase", "ARCHITECTURE"),
        ("previous_status", "ACTIVE"),
        ("new_status", "ACTIVE"),
    ],
)
def test_rejects_invalid_optional_enum_fields(
    valid_record,
    field_name,
    invalid_value,
):
    with pytest.raises(TypeError):
        replace(valid_record, **{field_name: invalid_value})


def test_accepts_none_for_optional_lifecycle_values(valid_record):
    record = replace(
        valid_record,
        previous_phase=None,
        new_phase=None,
        previous_status=None,
        new_status=None,
    )

    assert record.previous_phase is None
    assert record.new_phase is None
    assert record.previous_status is None
    assert record.new_status is None


@pytest.mark.parametrize("version", [0, -1])
def test_rejects_non_positive_previous_version(valid_record, version):
    with pytest.raises(ValueError):
        replace(valid_record, lifecycle_version_before=version)


@pytest.mark.parametrize("version", [True, 3.5, "3"])
def test_rejects_non_integer_previous_version(valid_record, version):
    with pytest.raises(TypeError):
        replace(valid_record, lifecycle_version_before=version)


@pytest.mark.parametrize("version", [0, -1])
def test_rejects_non_positive_after_version(valid_record, version):
    with pytest.raises(ValueError):
        replace(valid_record, lifecycle_version_after=version)


@pytest.mark.parametrize("version", [True, 4.5, "4"])
def test_rejects_non_integer_after_version(valid_record, version):
    with pytest.raises(TypeError):
        replace(valid_record, lifecycle_version_after=version)


def test_accepts_none_previous_version(valid_record):
    record = replace(valid_record, lifecycle_version_before=None)

    assert record.lifecycle_version_before is None


def test_rejects_invalid_policy_reference(valid_record):
    with pytest.raises(TypeError):
        replace(valid_record, policy_reference="invalid")


@pytest.mark.parametrize(
    "field_name",
    [
        "evidence_snapshot_id",
        "authorization_decision_reference",
        "correction_operation_id",
        "policy_migration_operation_id",
        "causation_id",
    ],
)
def test_rejects_non_string_optional_fields(valid_record, field_name):
    with pytest.raises(TypeError):
        replace(valid_record, **{field_name: 123})


@pytest.mark.parametrize(
    "field_name",
    [
        "evidence_snapshot_id",
        "authorization_decision_reference",
        "correction_operation_id",
        "policy_migration_operation_id",
        "causation_id",
    ],
)
def test_rejects_empty_optional_fields(valid_record, field_name):
    with pytest.raises(ValueError):
        replace(valid_record, **{field_name: "   "})


def test_accepts_none_for_optional_string_fields(valid_record):
    record = replace(
        valid_record,
        evidence_snapshot_id=None,
        authorization_decision_reference=None,
        correction_operation_id=None,
        policy_migration_operation_id=None,
        causation_id=None,
    )

    assert record.evidence_snapshot_id is None
    assert record.authorization_decision_reference is None
    assert record.correction_operation_id is None
    assert record.policy_migration_operation_id is None
    assert record.causation_id is None


def test_rejects_non_datetime_recorded_at(valid_record):
    with pytest.raises(TypeError):
        replace(valid_record, recorded_at="2026-12-26")


def test_rejects_naive_recorded_at(valid_record):
    with pytest.raises(ValueError):
        replace(
            valid_record,
            recorded_at=datetime(2026, 12, 26),
        )


def test_rejects_non_utc_recorded_at(valid_record):
    with pytest.raises(ValueError):
        replace(
            valid_record,
            recorded_at=datetime.fromisoformat(
                "2026-12-26T12:00:00+01:00"
            ),
        )


def test_record_is_immutable(valid_record):
    with pytest.raises(FrozenInstanceError):
        valid_record.reason = "Changed reason"