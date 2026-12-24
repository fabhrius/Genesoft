
from dataclasses import FrozenInstanceError
from datetime import datetime, timedelta, timezone

import pytest

from ai_software_development_team.domain.workflow_service.enums import (
    ProjectOperationalStatus,
    ProjectPhase,
)
from ai_software_development_team.domain.workflow_service.value_objects import (
    LifecyclePolicyReference,
    WorkflowStateSnapshot,
)


@pytest.fixture
def valid_snapshot():
    timestamp = datetime(2026, 12, 23, 12, 0, tzinfo=timezone.utc)

    return WorkflowStateSnapshot(
        project_id="project-001",
        current_phase=ProjectPhase.IMPLEMENTATION,
        operational_status=ProjectOperationalStatus.ACTIVE,
        version=1,
        policy_reference=LifecyclePolicyReference(
            policy_id="standard-lifecycle",
            policy_version="1.0",
        ),
        created_at=timestamp,
        updated_at=timestamp,
    )


def test_valid_snapshot_can_be_created(valid_snapshot):
    assert valid_snapshot.project_id == "project-001"
    assert valid_snapshot.version == 1
    assert valid_snapshot.current_phase == ProjectPhase.IMPLEMENTATION
    assert valid_snapshot.operational_status == ProjectOperationalStatus.ACTIVE


def test_snapshot_rejects_empty_project_id(valid_snapshot):
    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                "project_id": " ",
            }
        )


@pytest.mark.parametrize("version", [0, -1, True])
def test_snapshot_rejects_invalid_version(valid_snapshot, version):
    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                "version": version,
            }
        )


@pytest.mark.parametrize(
    ("field_name", "timestamp"),
    [
        ("created_at", datetime(2026, 12, 23, 12, 0)),
        (
            "updated_at",
            datetime(
                2026,
                12,
                23,
                12,
                0,
                tzinfo=timezone(timedelta(hours=-5)),
            ),
        ),
    ],
)
def test_snapshot_rejects_invalid_timestamps(
    valid_snapshot,
    field_name,
    timestamp,
):
    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                field_name: timestamp,
            }
        )


def test_snapshot_rejects_updated_at_before_created_at(valid_snapshot):
    earlier_timestamp = datetime(2026, 12, 23, 11, 0, tzinfo=timezone.utc)

    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                "updated_at": earlier_timestamp,
            }
        )


def test_snapshot_rejects_invalid_phase(valid_snapshot):
    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                "current_phase": "IMPLEMENTATION",
            }
        )


def test_completed_status_requires_delivery_phase(valid_snapshot):
    with pytest.raises(ValueError):
        WorkflowStateSnapshot(
            **{
                **valid_snapshot.__dict__,
                "operational_status": ProjectOperationalStatus.COMPLETED,
            }
        )


def test_completed_status_is_valid_in_delivery(valid_snapshot):
    snapshot = WorkflowStateSnapshot(
        **{
            **valid_snapshot.__dict__,
            "current_phase": ProjectPhase.DELIVERY,
            "operational_status": ProjectOperationalStatus.COMPLETED,
        }
    )

    assert snapshot.operational_status == ProjectOperationalStatus.COMPLETED
    assert snapshot.current_phase == ProjectPhase.DELIVERY


def test_snapshot_is_immutable(valid_snapshot):
    with pytest.raises(FrozenInstanceError):
        valid_snapshot.version = 2
