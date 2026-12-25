
import pytest

from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


def test_platform_error_can_be_created():
    error = PlatformError(
        code="PROJECT_NOT_FOUND",
        category=PlatformErrorCategory.BUSINESS_REJECTION,
        message="The requested project does not exist.",
    )

    assert error.code == "PROJECT_NOT_FOUND"
    assert error.category is PlatformErrorCategory.BUSINESS_REJECTION
    assert error.message == "The requested project does not exist."
    assert error.details is None


def test_platform_error_accepts_structured_details():
    details = {"project_id": "project-123", "attempt": 2}

    error = PlatformError(
        code="PROJECT_NOT_FOUND",
        category=PlatformErrorCategory.BUSINESS_REJECTION,
        message="The requested project does not exist.",
        details=details,
    )

    assert error.details == details


def test_platform_error_details_are_immutable():
    error = PlatformError(
        code="DEPENDENCY_UNAVAILABLE",
        category=PlatformErrorCategory.DEPENDENCY,
        message="A required dependency is unavailable.",
        details={"dependency": "repository"},
    )

    with pytest.raises(TypeError):
        error.details["dependency"] = "other"  # type: ignore[index]


def test_platform_error_is_immutable():
    error = PlatformError(
        code="INTERNAL_ERROR",
        category=PlatformErrorCategory.INTERNAL,
        message="An unexpected error occurred.",
    )

    with pytest.raises(AttributeError):
        error.code = "OTHER_ERROR"  # type: ignore[misc]


@pytest.mark.parametrize("code", ["", "   "])
def test_platform_error_rejects_empty_code(code):
    with pytest.raises(ValueError):
        PlatformError(
            code=code,
            category=PlatformErrorCategory.INTERNAL,
            message="An unexpected error occurred.",
        )


@pytest.mark.parametrize("message", ["", "   "])
def test_platform_error_rejects_empty_message(message):
    with pytest.raises(ValueError):
        PlatformError(
            code="INTERNAL_ERROR",
            category=PlatformErrorCategory.INTERNAL,
            message=message,
        )


def test_platform_error_rejects_invalid_category():
    with pytest.raises(TypeError):
        PlatformError(
            code="INTERNAL_ERROR",
            category="INTERNAL",  # type: ignore[arg-type]
            message="An unexpected error occurred.",
        )


def test_platform_error_rejects_invalid_details():
    with pytest.raises(TypeError):
        PlatformError(
            code="INTERNAL_ERROR",
            category=PlatformErrorCategory.INTERNAL,
            message="An unexpected error occurred.",
            details=["invalid"],  # type: ignore[arg-type]
        )
