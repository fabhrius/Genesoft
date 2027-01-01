from typing import Protocol

from ai_software_development_team.application.shared.events.contracts import (
    EventDraft,
    EventPublicationResult,
)
from ai_software_development_team.application.shared.transactions.transaction_context import (
    TransactionContext,
)


class EventPublisher(Protocol):
    """Producer-facing contract for transactional event persistence."""

    def record(
        self,
        event: EventDraft,
        transaction: TransactionContext,
    ) -> EventPublicationResult:
        ...