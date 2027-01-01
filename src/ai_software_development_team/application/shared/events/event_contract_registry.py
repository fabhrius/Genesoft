
from collections.abc import Mapping
from typing import Protocol

from ai_software_development_team.application.shared.events.contracts import (
    EventContractDescriptor,
    EventPayloadValidationResult,
)


class EventContractRegistry(Protocol):
    """Contract registry for supported event types and versions."""

    def get_contract(
        self,
        event_type: str,
        event_version: str,
    ) -> EventContractDescriptor | None:
        ...

    def validate_payload(
        self,
        event_type: str,
        event_version: str,
        payload: Mapping[str, object],
    ) -> EventPayloadValidationResult:
        ...
