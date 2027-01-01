from inspect import signature
from typing import get_type_hints

from ai_software_development_team.application.shared.events.contracts import (
    EventDraft,
    EventPublicationResult,
)
from ai_software_development_team.application.shared.events.event_publisher import (
    EventPublisher,
)
from ai_software_development_team.application.shared.transactions.transaction_context import (
    TransactionContext,
)


def test_record_has_expected_parameters() -> None:
    operation = EventPublisher.record

    assert tuple(signature(operation).parameters) == (
        "self",
        "event",
        "transaction",
    )


def test_record_uses_expected_parameter_types() -> None:
    annotations = get_type_hints(EventPublisher.record)

    assert annotations["event"] is EventDraft
    assert annotations["transaction"] is TransactionContext


def test_record_returns_event_publication_result() -> None:
    annotations = get_type_hints(EventPublisher.record)

    assert annotations["return"] is EventPublicationResult


def test_event_publisher_is_a_protocol() -> None:
    assert getattr(EventPublisher, "_is_protocol", False)


def test_event_publication_result_has_expected_fields() -> None:
    annotations = get_type_hints(EventPublicationResult)

    assert set(annotations) == {
        "status",
        "event_reference",
        "error",
    }


def test_event_draft_has_expected_fields() -> None:
    annotations = get_type_hints(EventDraft)

    assert set(annotations) == {
        "event_id",
        "event_type",
        "event_version",
        "producer_id",
        "producer_type",
        "aggregate",
        "occurred_at",
        "correlation_id",
        "causation_id",
        "operation_id",
        "payload",
    }
    