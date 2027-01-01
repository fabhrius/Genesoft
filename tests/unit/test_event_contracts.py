from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from ai_software_development_team.application.shared.events.contracts import (
    EventAggregateReference,
    EventDraft,
    EventPersistenceStatus,
    EventProducerType,
    EventPublicationResult,
    EventReference,
)
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


@pytest.fixture
def timestamp() -> datetime:
    return datetime(2027, 1, 1, 12, 0, tzinfo=UTC)


@pytest.fixture
def valid_event(timestamp: datetime) -> EventDraft:
    return EventDraft(
        event_id="event-001",
        event_type="PROJECT_CREATED",
        event_version="1.0",
        producer_id="project-service",
        producer_type=EventProducerType.APPLICATION_SERVICE,
        aggregate=EventAggregateReference(
            aggregate_type="PROJECT",
            aggregate_id="project-001",
            aggregate_sequence=1,
        ),
        occurred_at=timestamp,
        correlation_id="correlation-001",
        causation_id=None,
        operation_id="operation-001",
        payload={"project_id": "project-001"},
    )


@pytest.fixture
def platform_error() -> PlatformError:
    return PlatformError(
        code="EVENT_TEST_ERROR",
        category=PlatformErrorCategory.PERSISTENCE,
        message="Event persistence failed",
    )


class TestEventAggregateReference:
    def test_accepts_valid_reference(self) -> None:
        reference = EventAggregateReference(
            aggregate_type="PROJECT",
            aggregate_id="project-001",
            aggregate_sequence=1,
        )

        assert reference.aggregate_type == "PROJECT"
        assert reference.aggregate_id == "project-001"
        assert reference.aggregate_sequence == 1

    def test_accepts_missing_sequence(self) -> None:
        reference = EventAggregateReference(
            aggregate_type="PROJECT",
            aggregate_id="project-001",
            aggregate_sequence=None,
        )

        assert reference.aggregate_sequence is None

    @pytest.mark.parametrize(
        "field_name",
        ["aggregate_type", "aggregate_id"],
    )
    def test_rejects_empty_identifiers(self, field_name: str) -> None:
        values = {
            "aggregate_type": "PROJECT",
            "aggregate_id": "project-001",
            "aggregate_sequence": 1,
        }
        values[field_name] = " "

        with pytest.raises(ValueError):
            EventAggregateReference(**values)

    @pytest.mark.parametrize("sequence", [0, -1])
    def test_rejects_non_positive_sequence(self, sequence: int) -> None:
        with pytest.raises(ValueError):
            EventAggregateReference(
                aggregate_type="PROJECT",
                aggregate_id="project-001",
                aggregate_sequence=sequence,
            )

    @pytest.mark.parametrize("sequence", [True, 1.5, "1"])
    def test_rejects_invalid_sequence_type(self, sequence: object) -> None:
        with pytest.raises(TypeError):
            EventAggregateReference(
                aggregate_type="PROJECT",
                aggregate_id="project-001",
                aggregate_sequence=sequence,  # type: ignore[arg-type]
            )


class TestEventDraft:
    def test_accepts_valid_event(self, valid_event: EventDraft) -> None:
        assert valid_event.event_id == "event-001"
        assert valid_event.event_type == "PROJECT_CREATED"
        assert valid_event.producer_type is EventProducerType.APPLICATION_SERVICE

    def test_accepts_event_without_aggregate(
        self,
        timestamp: datetime,
    ) -> None:
        event = EventDraft(
            event_id="event-001",
            event_type="PLATFORM_STARTED",
            event_version="1.0",
            producer_id="platform",
            producer_type=EventProducerType.PLATFORM_COMPONENT,
            aggregate=None,
            occurred_at=timestamp,
            correlation_id="correlation-001",
            causation_id=None,
            operation_id=None,
            payload={},
        )

        assert event.aggregate is None

    @pytest.mark.parametrize(
        "field_name",
        [
            "event_id",
            "event_type",
            "event_version",
            "producer_id",
            "correlation_id",
        ],
    )
    def test_rejects_empty_required_identifiers(
        self,
        field_name: str,
        timestamp: datetime,
    ) -> None:
        values = {
            "event_id": "event-001",
            "event_type": "PROJECT_CREATED",
            "event_version": "1.0",
            "producer_id": "project-service",
            "producer_type": EventProducerType.APPLICATION_SERVICE,
            "aggregate": None,
            "occurred_at": timestamp,
            "correlation_id": "correlation-001",
            "causation_id": None,
            "operation_id": None,
            "payload": {},
        }
        values[field_name] = " "

        with pytest.raises(ValueError):
            EventDraft(**values)

    def test_rejects_invalid_producer_type(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="producer_type"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type="APPLICATION_SERVICE",  # type: ignore[arg-type]
                aggregate=None,
                occurred_at=timestamp,
                correlation_id="correlation-001",
                causation_id=None,
                operation_id=None,
                payload={},
            )

    def test_rejects_naive_timestamp(self) -> None:
        with pytest.raises(ValueError, match="occurred_at"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type=EventProducerType.APPLICATION_SERVICE,
                aggregate=None,
                occurred_at=datetime(2027, 1, 1),
                correlation_id="correlation-001",
                causation_id=None,
                operation_id=None,
                payload={},
            )

    def test_rejects_invalid_optional_identifiers(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(ValueError, match="causation_id"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type=EventProducerType.APPLICATION_SERVICE,
                aggregate=None,
                occurred_at=timestamp,
                correlation_id="correlation-001",
                causation_id=" ",
                operation_id=None,
                payload={},
            )

    def test_rejects_invalid_aggregate(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="aggregate"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type=EventProducerType.APPLICATION_SERVICE,
                aggregate="invalid",  # type: ignore[arg-type]
                occurred_at=timestamp,
                correlation_id="correlation-001",
                causation_id=None,
                operation_id=None,
                payload={},
            )

    def test_rejects_non_mapping_payload(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="payload"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type=EventProducerType.APPLICATION_SERVICE,
                aggregate=None,
                occurred_at=timestamp,
                correlation_id="correlation-001",
                causation_id=None,
                operation_id=None,
                payload=[],  # type: ignore[arg-type]
            )

    def test_rejects_non_string_payload_keys(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="keys"):
            EventDraft(
                event_id="event-001",
                event_type="PROJECT_CREATED",
                event_version="1.0",
                producer_id="project-service",
                producer_type=EventProducerType.APPLICATION_SERVICE,
                aggregate=None,
                occurred_at=timestamp,
                correlation_id="correlation-001",
                causation_id=None,
                operation_id=None,
                payload={1: "invalid"},  # type: ignore[dict-item]
            )

    def test_freezes_payload(self) -> None:
        nested = {"items": ["first", "second"]}
        payload = {"metadata": nested}

        event = EventDraft(
            event_id="event-001",
            event_type="PROJECT_CREATED",
            event_version="1.0",
            producer_id="project-service",
            producer_type=EventProducerType.APPLICATION_SERVICE,
            aggregate=None,
            occurred_at=datetime(2027, 1, 1, tzinfo=UTC),
            correlation_id="correlation-001",
            causation_id=None,
            operation_id=None,
            payload=payload,
        )

        nested["items"].append("third")

        assert event.payload["metadata"]["items"] == ("first", "second")

        with pytest.raises(TypeError):
            event.payload["new"] = "value"  # type: ignore[index]

    def test_freezes_nested_mapping(self) -> None:
        event = EventDraft(
            event_id="event-001",
            event_type="PROJECT_CREATED",
            event_version="1.0",
            producer_id="project-service",
            producer_type=EventProducerType.APPLICATION_SERVICE,
            aggregate=None,
            occurred_at=datetime(2027, 1, 1, tzinfo=UTC),
            correlation_id="correlation-001",
            causation_id=None,
            operation_id=None,
            payload={"metadata": {"name": "Project"}},
        )

        with pytest.raises(TypeError):
            event.payload["metadata"]["name"] = "Changed"  # type: ignore[index]

    def test_event_is_frozen(self, valid_event: EventDraft) -> None:
        with pytest.raises(FrozenInstanceError):
            valid_event.event_id = "another-event"  # type: ignore[misc]


class TestEventReference:
    def test_accepts_valid_reference(self) -> None:
        reference = EventReference(event_id="event-001")

        assert reference.event_id == "event-001"

    @pytest.mark.parametrize("event_id", ["", " "])
    def test_rejects_empty_event_id(self, event_id: str) -> None:
        with pytest.raises(ValueError):
            EventReference(event_id=event_id)


class TestEventPublicationResult:
    def test_accepts_recorded_result(self) -> None:
        reference = EventReference(event_id="event-001")

        result = EventPublicationResult(
            status=EventPersistenceStatus.RECORDED,
            event_reference=reference,
            error=None,
        )

        assert result.event_reference is reference

    def test_accepts_already_recorded_result(self) -> None:
        reference = EventReference(event_id="event-001")

        result = EventPublicationResult(
            status=EventPersistenceStatus.ALREADY_RECORDED,
            event_reference=reference,
            error=None,
        )

        assert result.event_reference is reference

    @pytest.mark.parametrize(
        "status",
        [
            EventPersistenceStatus.REJECTED,
            EventPersistenceStatus.FAILED,
        ],
    )
    def test_accepts_failure_result(
        self,
        status: EventPersistenceStatus,
        platform_error: PlatformError,
    ) -> None:
        result = EventPublicationResult(
            status=status,
            event_reference=None,
            error=platform_error,
        )

        assert result.error is platform_error

    def test_accepts_unknown_with_event_identity(self) -> None:
        reference = EventReference(event_id="event-001")

        result = EventPublicationResult(
            status=EventPersistenceStatus.UNKNOWN,
            event_reference=reference,
            error=None,
        )

        assert result.event_reference is reference

    @pytest.mark.parametrize(
        "status",
        [
            EventPersistenceStatus.RECORDED,
            EventPersistenceStatus.ALREADY_RECORDED,
        ],
    )
    def test_rejects_success_without_reference(
        self,
        status: EventPersistenceStatus,
    ) -> None:
        with pytest.raises(ValueError, match="event reference"):
            EventPublicationResult(
                status=status,
                event_reference=None,
                error=None,
            )

    def test_rejects_success_with_error(
        self,
        platform_error: PlatformError,
    ) -> None:
        with pytest.raises(ValueError, match="must not include an error"):
            EventPublicationResult(
                status=EventPersistenceStatus.RECORDED,
                event_reference=EventReference("event-001"),
                error=platform_error,
            )

    @pytest.mark.parametrize(
        "status",
        [
            EventPersistenceStatus.REJECTED,
            EventPersistenceStatus.FAILED,
        ],
    )
    def test_rejects_failure_without_error(
        self,
        status: EventPersistenceStatus,
    ) -> None:
        with pytest.raises(ValueError, match="requires an error"):
            EventPublicationResult(
                status=status,
                event_reference=None,
                error=None,
            )

    def test_rejects_failure_with_event_reference(
        self,
        platform_error: PlatformError,
    ) -> None:
        with pytest.raises(ValueError, match="must not include an event reference"):
            EventPublicationResult(
                status=EventPersistenceStatus.FAILED,
                event_reference=EventReference("event-001"),
                error=platform_error,
            )

    def test_rejects_unknown_without_event_reference(self) -> None:
        with pytest.raises(ValueError, match="preserve the event reference"):
            EventPublicationResult(
                status=EventPersistenceStatus.UNKNOWN,
                event_reference=None,
                error=None,
            )

    def test_rejects_invalid_status(self) -> None:
        with pytest.raises(TypeError, match="status"):
            EventPublicationResult(
                status="RECORDED",  # type: ignore[arg-type]
                event_reference=EventReference("event-001"),
                error=None,
            )

    def test_rejects_invalid_error(self) -> None:
        with pytest.raises(TypeError, match="error"):
            EventPublicationResult(
                status=EventPersistenceStatus.RECORDED,
                event_reference=EventReference("event-001"),
                error="invalid",  # type: ignore[arg-type]
            )

    def test_result_is_frozen(self) -> None:
        result = EventPublicationResult(
            status=EventPersistenceStatus.RECORDED,
            event_reference=EventReference("event-001"),
            error=None,
        )

        with pytest.raises(FrozenInstanceError):
            result.status = EventPersistenceStatus.FAILED  # type: ignore[misc]