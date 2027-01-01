
from inspect import get_annotations

from ai_software_development_team.application.shared.transactions.transaction_context import (
    TransactionContext,
)


def test_transaction_context_exposes_expected_properties() -> None:
    assert set(vars(TransactionContext)) >= {
        "transaction_id",
        "is_active",
    }


def test_transaction_id_has_expected_return_type() -> None:
    annotations = get_annotations(
        TransactionContext.transaction_id.fget
    )

    assert annotations["return"] is str


def test_is_active_has_expected_return_type() -> None:
    annotations = get_annotations(
        TransactionContext.is_active.fget
    )

    assert annotations["return"] is bool
