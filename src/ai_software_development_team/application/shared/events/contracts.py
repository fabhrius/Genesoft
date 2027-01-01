from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from enum import Enum, auto
from types import MappingProxyType

from ai_software_development_team.domain.shared.errors import PlatformError


def _validate_non_empty_string(value: object, field_name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")

    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _validate_timestamp(value: object, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")


def _freeze_value(value: object) -> object:
    """Recursively protect standard mutable collection types."""

    if isinstance(value, Mapping):
        return MappingProxyType(
            {
                key: _freeze_value(item)
                for key, item in value.items()
            }
        )

    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(item) for item in value)

    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_value(item) for item in value)

    return value


def _freeze_mapping(
    value: Mapping[str, object],
    field_name: str,
) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")

    if not all(isinstance(key, str) for key in value):
        raise TypeError(f"{field_name} keys must be strings")

    return _freeze_value(value)


class EventProducerType(Enum):
    APPLICATION_SERVICE = auto()
    PLATFORM_COMPONENT = auto()
    INFRASTRUCTURE_COMPONENT = auto()


class EventPersistenceStatus(Enum):
    RECORDED = auto()
    ALREADY_RECORDED = auto()
    REJECTED = auto()
    FAILED = auto()
    UNKNOWN = auto()


@dataclass(frozen=True)
class EventAggregateReference:
    aggregate_type: str
    aggregate_id: str
    aggregate_sequence: int | None

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.aggregate_type, "aggregate_type")
        _validate_non_empty_string(self.aggregate_id, "aggregate_id")

        if self.aggregate_sequence is not None:
            if (
                isinstance(self.aggregate_sequence, bool)
                or not isinstance(self.aggregate_sequence, int)
            ):
                raise TypeError("aggregate_sequence must be an integer or None")

            if self.aggregate_sequence <= 0:
                raise ValueError("aggregate_sequence must be positive")


@dataclass(frozen=True)
class EventDraft:
    event_id: str
    event_type: str
    event_version: str
    producer_id: str
    producer_type: EventProducerType
    aggregate: EventAggregateReference | None
    occurred_at: datetime
    correlation_id: str
    causation_id: str | None
    operation_id: str | None
    payload: Mapping[str, object]

    def __post_init__(self) -> None:
        for field_name in (
            "event_id",
            "event_type",
            "event_version",
            "producer_id",
            "correlation_id",
        ):
            _validate_non_empty_string(
                getattr(self, field_name),
                field_name,
            )

        if not isinstance(self.producer_type, EventProducerType):
            raise TypeError("producer_type must be an EventProducerType")

        if self.aggregate is not None and not isinstance(
            self.aggregate,
            EventAggregateReference,
        ):
            raise TypeError("aggregate must be an EventAggregateReference or None")

        _validate_timestamp(self.occurred_at, "occurred_at")

        for field_name in ("causation_id", "operation_id"):
            value = getattr(self, field_name)

            if value is not None:
                _validate_non_empty_string(value, field_name)

        object.__setattr__(
            self,
            "payload",
            _freeze_mapping(self.payload, "payload"),
        )


@dataclass(frozen=True)
class EventReference:
    event_id: str

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.event_id, "event_id")


@dataclass(frozen=True)
class EventPublicationResult:
    status: EventPersistenceStatus
    event_reference: EventReference | None
    error: PlatformError | None

    def __post_init__(self) -> None:
        if not isinstance(self.status, EventPersistenceStatus):
            raise TypeError("status must be an EventPersistenceStatus")

        if self.event_reference is not None and not isinstance(
            self.event_reference,
            EventReference,
        ):
            raise TypeError("event_reference must be an EventReference or None")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")

        if self.status in (
            EventPersistenceStatus.RECORDED,
            EventPersistenceStatus.ALREADY_RECORDED,
        ):
            if self.event_reference is None:
                raise ValueError("successful persistence result requires an event reference")

            if self.error is not None:
                raise ValueError("successful persistence result must not include an error")

        elif self.status in (
            EventPersistenceStatus.REJECTED,
            EventPersistenceStatus.FAILED,
        ):
            if self.event_reference is not None:
                raise ValueError("rejected or failed result must not include an event reference")

            if self.error is None:
                raise ValueError("rejected or failed result requires an error")

        elif self.status == EventPersistenceStatus.UNKNOWN:
            if self.event_reference is None:
                raise ValueError("unknown result must preserve the event reference")


class EventTypeVersionStatus(Enum):
    ACTIVE = auto()
    DEPRECATED = auto()
    UNSUPPORTED = auto()


@dataclass(frozen=True)
class EventContractDescriptor:
    event_type: str
    event_version: str
    producer_id: str
    status: EventTypeVersionStatus
    payload_schema_reference: str

    def __post_init__(self) -> None:
        for field_name in (
            "event_type",
            "event_version",
            "producer_id",
            "payload_schema_reference",
        ):
            _validate_non_empty_string(getattr(self, field_name), field_name)

        if not isinstance(self.status, EventTypeVersionStatus):
            raise TypeError("status must be an EventTypeVersionStatus")


@dataclass(frozen=True)
class EventPayloadValidationResult:
    valid: bool
    error_code: str | None
    message: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.valid, bool):
            raise TypeError("valid must be a boolean")

        if self.valid:
            if self.error_code is not None or self.message is not None:
                raise ValueError(
                    "valid result must not contain validation error information"
                )
        else:
            _validate_non_empty_string(self.error_code, "error_code")
            _validate_non_empty_string(self.message, "message")


