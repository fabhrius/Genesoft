
from enum import Enum

from ai_software_development_team.application.shared.security.trusted_execution_context import (
    TrustedExecutionContext,
)
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


class TrustedExecutionContextErrorCode(str, Enum):
    MISSING_CONTEXT = "MISSING_CONTEXT"
    INVALID_CONTEXT = "INVALID_CONTEXT"
    INVALID_ACTOR_IDENTITY = "INVALID_ACTOR_IDENTITY"
    AUTHORIZED_OPERATION_MISMATCH = "AUTHORIZED_OPERATION_MISMATCH"
    PROJECT_SCOPE_MISMATCH = "PROJECT_SCOPE_MISMATCH"
    INVALID_AUTHORIZATION_REFERENCE = "INVALID_AUTHORIZATION_REFERENCE"


def validate_trusted_execution_context(
    context: object | None,
    expected_operation: str,
    expected_project_id: str | None,
) -> PlatformError | None:
    _validate_expected_arguments(expected_operation, expected_project_id)

    if context is None:
        return _create_error(
            TrustedExecutionContextErrorCode.MISSING_CONTEXT,
            "Trusted execution context is required.",
        )

    if not isinstance(context, TrustedExecutionContext):
        return _create_error(
            TrustedExecutionContextErrorCode.INVALID_CONTEXT,
            "Trusted execution context has an invalid type.",
        )

    if not _is_non_empty_string(context.actor_id):
        return _create_error(
            TrustedExecutionContextErrorCode.INVALID_ACTOR_IDENTITY,
            "Trusted execution context contains an invalid actor identity.",
        )

    if context.authorized_operation != expected_operation:
        return _create_error(
            TrustedExecutionContextErrorCode.AUTHORIZED_OPERATION_MISMATCH,
            "Trusted execution context does not authorize the requested operation.",
        )

    if context.project_id != expected_project_id:
        return _create_error(
            TrustedExecutionContextErrorCode.PROJECT_SCOPE_MISMATCH,
            "Trusted execution context does not match the requested project scope.",
        )

    if not _is_non_empty_string(
        context.authorization_decision_reference
    ):
        return _create_error(
            TrustedExecutionContextErrorCode.INVALID_AUTHORIZATION_REFERENCE,
            "Trusted execution context contains an invalid authorization reference.",
        )

    return None


def _validate_expected_arguments(
    expected_operation: str,
    expected_project_id: str | None,
) -> None:
    if not _is_non_empty_string(expected_operation):
        raise ValueError("Expected operation must be a non-empty string.")

    if (
        expected_project_id is not None
        and not _is_non_empty_string(expected_project_id)
    ):
        raise ValueError(
            "Expected project ID must be a non-empty string or None."
        )


def _is_non_empty_string(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _create_error(
    code: TrustedExecutionContextErrorCode,
    message: str,
) -> PlatformError:
    return PlatformError(
        code=code.value,
        category=PlatformErrorCategory.AUTHORIZATION,
        message=message,
    )
