
from typing import Protocol


class TransactionContext(Protocol):
    """Opaque contract representing an active transaction."""

    @property
    def transaction_id(self) -> str:
        ...

    @property
    def is_active(self) -> bool:
        ...
