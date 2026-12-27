
from dataclasses import dataclass


@dataclass(frozen=True)
class TrustedExecutionContext:
    actor_id: str
    authorized_operation: str
    project_id: str | None
    authorization_decision_reference: str

    def __post_init__(self) -> None:
        self._validate_non_empty_string("actor_id", self.actor_id)
        self._validate_non_empty_string(
            "authorized_operation",
            self.authorized_operation,
        )
        self._validate_non_empty_string(
            "authorization_decision_reference",
            self.authorization_decision_reference,
        )

        if self.project_id is not None:
            self._validate_non_empty_string(
                "project_id",
                self.project_id,
            )

    @staticmethod
    def _validate_non_empty_string(
        field_name: str,
        value: object,
    ) -> None:
        if not isinstance(value, str):
            raise TypeError(f"{field_name} must be a string.")

        if not value.strip():
            raise ValueError(f"{field_name} must not be empty.")
