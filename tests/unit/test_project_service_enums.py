
from ai_software_development_team.domain.project_service.enums import (
    ProjectOperationStatus,
    ProjectReferenceType,
    ProjectSelectionUpdateStatus,
    RepositoryUpdateStatus,
)


def test_project_reference_type_contains_expected_members() -> None:
    assert set(ProjectReferenceType) == {
        ProjectReferenceType.CONFIGURATION,
        ProjectReferenceType.GIT_REPOSITORY,
        ProjectReferenceType.ARTIFACT_COLLECTION,
    }


def test_project_reference_type_values_are_strings() -> None:
    for reference_type in ProjectReferenceType:
        assert isinstance(reference_type, str)
        assert isinstance(reference_type.value, str)
        assert reference_type == reference_type.value


def test_project_reference_type_supports_string_comparison() -> None:
    assert ProjectReferenceType.CONFIGURATION == "CONFIGURATION"
    assert ProjectReferenceType.GIT_REPOSITORY == "GIT_REPOSITORY"
    assert ProjectReferenceType.ARTIFACT_COLLECTION == "ARTIFACT_COLLECTION"


def test_project_operation_status_members() -> None:
    assert [status.value for status in ProjectOperationStatus] == [
        "SUCCESS",
        "REJECTED",
        "FAILED",
        "UNKNOWN",
    ]


def test_repository_update_status_members() -> None:
    assert [status.value for status in RepositoryUpdateStatus] == [
        "UPDATED",
        "UNCHANGED",
        "NOT_FOUND",
        "VERSION_MISMATCH",
    ]


def test_project_selection_update_status_members() -> None:
    assert [status.value for status in ProjectSelectionUpdateStatus] == [
        "UPDATED",
        "UNCHANGED",
        "PROJECT_NOT_FOUND",
        "VERSION_MISMATCH",
    ]


def test_project_selection_update_status_values_are_strings() -> None:
    for status in ProjectSelectionUpdateStatus:
        assert isinstance(status, str)
        assert isinstance(status.value, str)
        assert status == status.value
