
from dataclasses import FrozenInstanceError
from datetime import UTC, datetime

import pytest

from ai_software_development_team.domain.project_service.enums import (
    ProjectOperationStatus,
    ProjectReferenceType,
    ProjectSelectionUpdateStatus,
)
from ai_software_development_team.domain.project_service.value_objects import (
    ProjectCreationIdempotencyRecord,
    ProjectCreationRequest,
    ProjectListQuery,
    ProjectListResult,
    ProjectOperationResult,
    ProjectReference,
    ProjectReferenceUpdateRequest,
    ProjectRequestMetadata,
    ProjectSelectionRepositoryResult,
    ProjectSelectionRequest,
    ProjectSelectionResult,
    ProjectSelectionSnapshot,
    ProjectSnapshot,
    ProjectUpdateRequest,
)
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
    PlatformErrorCategory,
)


@pytest.fixture
def timestamp() -> datetime:
    return datetime(2026, 12, 30, 12, 0, tzinfo=UTC)


@pytest.fixture
def valid_reference() -> ProjectReference:
    return ProjectReference(
        reference_type=ProjectReferenceType.GIT_REPOSITORY,
        reference_id="repository-001",
    )


@pytest.fixture
def valid_snapshot(timestamp: datetime) -> ProjectSnapshot:
    return ProjectSnapshot(
        project_id="project-001",
        name="AI Software Development Team",
        description="Software development platform",
        objectives=("Build applications",),
        restrictions=("Use local models",),
        preferences={"language": "en"},
        configuration_ref=None,
        repository_ref=None,
        artifact_collection_ref=None,
        created_at=timestamp,
        updated_at=timestamp,
        version=1,
    )


class TestProjectReference:
    def test_creates_valid_reference(self) -> None:
        reference = ProjectReference(
            reference_type=ProjectReferenceType.CONFIGURATION,
            reference_id="config-001",
            version="1.0",
        )

        assert reference.reference_type == ProjectReferenceType.CONFIGURATION
        assert reference.reference_id == "config-001"
        assert reference.version == "1.0"
        assert reference.metadata is None

    def test_accepts_metadata(self) -> None:
        reference = ProjectReference(
            reference_type=ProjectReferenceType.GIT_REPOSITORY,
            reference_id="repository-001",
            metadata={"provider": "github"},
        )

        assert reference.metadata is not None
        assert reference.metadata["provider"] == "github"

    def test_rejects_invalid_reference_type(self) -> None:
        with pytest.raises(TypeError, match="reference_type"):
            ProjectReference(
                reference_type="GIT_REPOSITORY",  # type: ignore[arg-type]
                reference_id="repository-001",
            )

    @pytest.mark.parametrize("reference_id", ["", " ", "\t"])
    def test_rejects_empty_reference_id(self, reference_id: str) -> None:
        with pytest.raises(ValueError, match="reference_id"):
            ProjectReference(
                reference_type=ProjectReferenceType.GIT_REPOSITORY,
                reference_id=reference_id,
            )

    def test_rejects_invalid_version(self) -> None:
        with pytest.raises(ValueError, match="version"):
            ProjectReference(
                reference_type=ProjectReferenceType.GIT_REPOSITORY,
                reference_id="repository-001",
                version=" ",
            )

    def test_rejects_non_mapping_metadata(self) -> None:
        with pytest.raises(TypeError, match="metadata"):
            ProjectReference(
                reference_type=ProjectReferenceType.GIT_REPOSITORY,
                reference_id="repository-001",
                metadata=[],  # type: ignore[arg-type]
            )

    def test_rejects_non_string_metadata_keys(self) -> None:
        with pytest.raises(TypeError, match="keys"):
            ProjectReference(
                reference_type=ProjectReferenceType.GIT_REPOSITORY,
                reference_id="repository-001",
                metadata={1: "value"},  # type: ignore[dict-item]
            )

    def test_metadata_is_immutable(self) -> None:
        metadata = {"provider": "github"}

        reference = ProjectReference(
            reference_type=ProjectReferenceType.GIT_REPOSITORY,
            reference_id="repository-001",
            metadata=metadata,
        )

        metadata["provider"] = "other"

        assert reference.metadata is not None
        assert reference.metadata["provider"] == "github"

        with pytest.raises(TypeError):
            reference.metadata["provider"] = "other"

    def test_nested_metadata_is_immutable(self) -> None:
        metadata = {
            "settings": {
                "branches": ["main", "develop"],
            }
        }

        reference = ProjectReference(
            reference_type=ProjectReferenceType.GIT_REPOSITORY,
            reference_id="repository-001",
            metadata=metadata,
        )

        metadata["settings"]["branches"].append("release")

        assert reference.metadata is not None
        settings = reference.metadata["settings"]
        assert settings["branches"] == ("main", "develop")

        with pytest.raises(TypeError):
            settings["provider"] = "other"

    def test_reference_is_frozen(self, valid_reference: ProjectReference) -> None:
        with pytest.raises(FrozenInstanceError):
            valid_reference.reference_id = "other"  # type: ignore[misc]


class TestProjectSnapshot:
    def test_creates_valid_snapshot(
        self,
        valid_snapshot: ProjectSnapshot,
    ) -> None:
        assert valid_snapshot.project_id == "project-001"
        assert valid_snapshot.name == "AI Software Development Team"
        assert valid_snapshot.version == 1

    def test_accepts_project_references(
        self,
        timestamp: datetime,
        valid_reference: ProjectReference,
    ) -> None:
        snapshot = ProjectSnapshot(
            project_id="project-001",
            name="Project",
            description="Description",
            objectives=(),
            restrictions=(),
            preferences={},
            configuration_ref=None,
            repository_ref=valid_reference,
            artifact_collection_ref=None,
            created_at=timestamp,
            updated_at=timestamp,
            version=1,
        )

        assert snapshot.repository_ref is valid_reference

    @pytest.mark.parametrize("project_id", ["", " ", "\t"])
    def test_rejects_empty_project_id(
        self,
        timestamp: datetime,
        project_id: str,
    ) -> None:
        with pytest.raises(ValueError, match="project_id"):
            ProjectSnapshot(
                project_id=project_id,
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    @pytest.mark.parametrize("name", ["", " ", "\t"])
    def test_rejects_empty_name(
        self,
        timestamp: datetime,
        name: str,
    ) -> None:
        with pytest.raises(ValueError, match="name"):
            ProjectSnapshot(
                project_id="project-001",
                name=name,
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_non_string_description(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="description"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description=None,  # type: ignore[arg-type]
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_non_tuple_objectives(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="objectives"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=["Objective"],  # type: ignore[arg-type]
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_non_string_objectives(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="objectives"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(1,),  # type: ignore[arg-type]
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_non_tuple_restrictions(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="restrictions"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=["Restriction"],  # type: ignore[arg-type]
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_invalid_preferences(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="preferences"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences=[],  # type: ignore[arg-type]
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_preferences_are_immutable(
        self,
        timestamp: datetime,
    ) -> None:
        preferences = {"theme": "dark"}

        snapshot = ProjectSnapshot(
            project_id="project-001",
            name="Project",
            description="Description",
            objectives=(),
            restrictions=(),
            preferences=preferences,
            configuration_ref=None,
            repository_ref=None,
            artifact_collection_ref=None,
            created_at=timestamp,
            updated_at=timestamp,
            version=1,
        )

        preferences["theme"] = "light"

        assert snapshot.preferences["theme"] == "dark"

        with pytest.raises(TypeError):
            snapshot.preferences["theme"] = "light"

    def test_rejects_invalid_reference(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="repository_ref"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref="repository-001",  # type: ignore[arg-type]
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_naive_created_at(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(ValueError, match="created_at"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=datetime(2026, 12, 30, 12, 0),
                updated_at=timestamp,
                version=1,
            )

    def test_rejects_naive_updated_at(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(ValueError, match="updated_at"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=datetime(2026, 12, 30, 12, 0),
                version=1,
            )

    def test_rejects_updated_at_before_created_at(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(ValueError, match="created_at"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=datetime(2026, 12, 29, 12, 0, tzinfo=UTC),
                version=1,
            )

    @pytest.mark.parametrize("version", [0, -1])
    def test_rejects_non_positive_version(
        self,
        timestamp: datetime,
        version: int,
    ) -> None:
        with pytest.raises(ValueError, match="version"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=version,
            )

    def test_rejects_boolean_version(self, timestamp: datetime) -> None:
        with pytest.raises(TypeError, match="version"):
            ProjectSnapshot(
                project_id="project-001",
                name="Project",
                description="Description",
                objectives=(),
                restrictions=(),
                preferences={},
                configuration_ref=None,
                repository_ref=None,
                artifact_collection_ref=None,
                created_at=timestamp,
                updated_at=timestamp,
                version=True,  # type: ignore[arg-type]
            )

    def test_snapshot_is_frozen(
        self,
        valid_snapshot: ProjectSnapshot,
    ) -> None:
        with pytest.raises(FrozenInstanceError):
            valid_snapshot.name = "Other project"  # type: ignore[misc]


def test_project_creation_request_accepts_valid_data(
    valid_reference: ProjectReference,
) -> None:
    request = ProjectCreationRequest(
        name="AI Platform",
        description="Development platform",
        objectives=("Build applications",),
        restrictions=("Use local models",),
        preferences={"model": "qwen"},
        configuration_ref=valid_reference,
    )

    assert request.name == "AI Platform"
    assert request.objectives == ("Build applications",)
    assert request.configuration_ref == valid_reference


def test_project_creation_request_accepts_none_configuration_ref() -> None:
    request = ProjectCreationRequest(
        name="AI Platform",
        description="Development platform",
        objectives=(),
        restrictions=(),
        preferences={},
    )

    assert request.configuration_ref is None


def test_project_creation_request_rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        ProjectCreationRequest(
            name=" ",
            description="Description",
            objectives=(),
            restrictions=(),
            preferences={},
        )


def test_project_creation_request_rejects_invalid_description() -> None:
    with pytest.raises(TypeError):
        ProjectCreationRequest(
            name="Project",
            description=123,  # type: ignore[arg-type]
            objectives=(),
            restrictions=(),
            preferences={},
        )


@pytest.mark.parametrize("field_name", ["objectives", "restrictions"])
def test_project_creation_request_rejects_non_tuple_collections(
    field_name: str,
) -> None:
    values = {
        "name": "Project",
        "description": "Description",
        "objectives": (),
        "restrictions": (),
        "preferences": {},
    }
    values[field_name] = ["item"]

    with pytest.raises(TypeError):
        ProjectCreationRequest(**values)  # type: ignore[arg-type]


def test_project_creation_request_rejects_non_string_collection_items() -> None:
    with pytest.raises(TypeError):
        ProjectCreationRequest(
            name="Project",
            description="Description",
            objectives=(123,),  # type: ignore[arg-type]
            restrictions=(),
            preferences={},
        )


def test_project_creation_request_freezes_preferences() -> None:
    preferences = {"settings": {"branches": ["main"]}}

    request = ProjectCreationRequest(
        name="Project",
        description="Description",
        objectives=(),
        restrictions=(),
        preferences=preferences,
    )

    preferences["settings"]["branches"].append("develop")

    assert request.preferences["settings"]["branches"] == ("main",)


def test_project_creation_request_rejects_invalid_configuration_ref() -> None:
    with pytest.raises(TypeError):
        ProjectCreationRequest(
            name="Project",
            description="Description",
            objectives=(),
            restrictions=(),
            preferences={},
            configuration_ref="invalid",  # type: ignore[arg-type]
        )


def test_project_update_request_accepts_valid_partial_update() -> None:
    request = ProjectUpdateRequest(
        project_id="project-001",
        expected_version=1,
        name="Updated project",
    )

    assert request.project_id == "project-001"
    assert request.expected_version == 1
    assert request.name == "Updated project"
    assert request.description is None


def test_project_update_request_accepts_empty_collection() -> None:
    request = ProjectUpdateRequest(
        project_id="project-001",
        expected_version=1,
        objectives=(),
    )

    assert request.objectives == ()


def test_project_update_request_rejects_empty_project_id() -> None:
    with pytest.raises(ValueError):
        ProjectUpdateRequest(
            project_id=" ",
            expected_version=1,
            name="Updated",
        )


@pytest.mark.parametrize("version", [0, -1])
def test_project_update_request_rejects_non_positive_version(
    version: int,
) -> None:
    with pytest.raises(ValueError):
        ProjectUpdateRequest(
            project_id="project-001",
            expected_version=version,
            name="Updated",
        )


def test_project_update_request_rejects_boolean_version() -> None:
    with pytest.raises(TypeError):
        ProjectUpdateRequest(
            project_id="project-001",
            expected_version=True,  # type: ignore[arg-type]
            name="Updated",
        )


def test_project_update_request_rejects_empty_name() -> None:
    with pytest.raises(ValueError):
        ProjectUpdateRequest(
            project_id="project-001",
            expected_version=1,
            name=" ",
        )


def test_project_update_request_rejects_empty_update() -> None:
    with pytest.raises(ValueError):
        ProjectUpdateRequest(
            project_id="project-001",
            expected_version=1,
        )


def test_project_update_request_freezes_preferences() -> None:
    preferences = {"settings": {"branches": ["main"]}}

    request = ProjectUpdateRequest(
        project_id="project-001",
        expected_version=1,
        preferences=preferences,
    )

    preferences["settings"]["branches"].append("develop")

    assert request.preferences is not None
    assert request.preferences["settings"]["branches"] == ("main",)


def test_project_update_request_is_immutable() -> None:
    request = ProjectUpdateRequest(
        project_id="project-001",
        expected_version=1,
        name="Updated",
    )

    with pytest.raises(FrozenInstanceError):
        request.name = "Another name"  # type: ignore[misc]


def test_project_reference_update_request_accepts_valid_values() -> None:
    reference = ProjectReference(
        reference_type=ProjectReferenceType.GIT_REPOSITORY,
        reference_id="repository-001",
    )

    request = ProjectReferenceUpdateRequest(
        project_id="project-001",
        expected_version=1,
        reference=reference,
    )

    assert request.project_id == "project-001"
    assert request.expected_version == 1
    assert request.reference is reference


@pytest.mark.parametrize(
    "project_id",
    ["", "   "],
)
def test_project_reference_update_request_rejects_empty_project_id(
    project_id: str,
) -> None:
    reference = ProjectReference(
        reference_type=ProjectReferenceType.GIT_REPOSITORY,
        reference_id="repository-001",
    )

    with pytest.raises(ValueError):
        ProjectReferenceUpdateRequest(
            project_id=project_id,
            expected_version=1,
            reference=reference,
        )


@pytest.mark.parametrize("version", [0, -1, True, 1.5])
def test_project_reference_update_request_rejects_invalid_version(
    version: int,
) -> None:
    reference = ProjectReference(
        reference_type=ProjectReferenceType.GIT_REPOSITORY,
        reference_id="repository-001",
    )

    with pytest.raises(ValueError):
        ProjectReferenceUpdateRequest(
            project_id="project-001",
            expected_version=version,
            reference=reference,
        )


def test_project_reference_update_request_rejects_invalid_reference() -> None:
    with pytest.raises(TypeError):
        ProjectReferenceUpdateRequest(
            project_id="project-001",
            expected_version=1,
            reference="invalid",  # type: ignore[arg-type]
        )


def test_project_list_query_uses_default_values() -> None:
    query = ProjectListQuery()

    assert query.limit == 50
    assert query.cursor is None


def test_project_list_query_accepts_valid_values() -> None:
    query = ProjectListQuery(limit=25, cursor="opaque-cursor")

    assert query.limit == 25
    assert query.cursor == "opaque-cursor"


@pytest.mark.parametrize("limit", [0, -1, True, 1.5])
def test_project_list_query_rejects_invalid_limit(limit: int) -> None:
    with pytest.raises(ValueError):
        ProjectListQuery(limit=limit)


@pytest.mark.parametrize("cursor", ["", "   "])
def test_project_list_query_rejects_empty_cursor(cursor: str) -> None:
    with pytest.raises(ValueError):
        ProjectListQuery(cursor=cursor)


def test_project_list_result_accepts_valid_values(
    valid_snapshot: ProjectSnapshot,
) -> None:
    result = ProjectListResult(
        projects=(valid_snapshot,),
        next_cursor="next-page",
    )

    assert result.projects == (valid_snapshot,)
    assert result.next_cursor == "next-page"


def test_project_list_result_accepts_empty_projects() -> None:
    result = ProjectListResult(
        projects=(),
        next_cursor=None,
    )

    assert result.projects == ()
    assert result.next_cursor is None


def test_project_list_result_rejects_non_tuple_projects() -> None:
    project = (valid_snapshot,)

    with pytest.raises(TypeError):
        ProjectListResult(
            projects=[project],  # type: ignore[arg-type]
            next_cursor=None,
        )


def test_project_list_result_rejects_invalid_project_items() -> None:
    with pytest.raises(TypeError):
        ProjectListResult(
            projects=("invalid",),  # type: ignore[arg-type]
            next_cursor=None,
        )


def test_project_list_result_rejects_empty_next_cursor() -> None:
    with pytest.raises(ValueError):
        ProjectListResult(
            projects=(),
            next_cursor="",
        )


def test_project_selection_snapshot_accepts_initial_state() -> None:
    snapshot = ProjectSelectionSnapshot(
        project_id=None,
        updated_at=None,
        version=0,
    )

    assert snapshot.project_id is None
    assert snapshot.updated_at is None
    assert snapshot.version == 0


def test_project_selection_snapshot_accepts_selected_project(
    timestamp: datetime,
) -> None:
    snapshot = ProjectSelectionSnapshot(
        project_id="project-001",
        updated_at=timestamp,
        version=1,
    )

    assert snapshot.project_id == "project-001"
    assert snapshot.updated_at == timestamp
    assert snapshot.version == 1


def test_project_selection_snapshot_accepts_cleared_selection_with_timestamp(
    timestamp: datetime,
) -> None:
    snapshot = ProjectSelectionSnapshot(
        project_id=None,
        updated_at=timestamp,
        version=2,
    )

    assert snapshot.project_id is None
    assert snapshot.updated_at == timestamp
    assert snapshot.version == 2


@pytest.mark.parametrize("project_id", ["", "   "])
def test_project_selection_snapshot_rejects_empty_project_id(
    project_id: str,
    timestamp: datetime,
) -> None:
    with pytest.raises(ValueError):
        ProjectSelectionSnapshot(
            project_id=project_id,
            updated_at=timestamp,
            version=1,
        )


@pytest.mark.parametrize("version", [-1, True, 1.5])
def test_project_selection_snapshot_rejects_invalid_version(
    version: int,
) -> None:
    with pytest.raises(ValueError):
        ProjectSelectionSnapshot(
            project_id=None,
            updated_at=None,
            version=version,
        )


def test_project_selection_snapshot_rejects_naive_timestamp() -> None:
    with pytest.raises(ValueError):
        ProjectSelectionSnapshot(
            project_id="project-001",
            updated_at=datetime(2026, 12, 30),
            version=1,
        )


def test_project_selection_request_accepts_project_selection() -> None:
    request = ProjectSelectionRequest(
        project_id="project-001",
        expected_version=0,
    )

    assert request.project_id == "project-001"
    assert request.expected_version == 0


def test_project_selection_request_accepts_clearing_selection() -> None:
    request = ProjectSelectionRequest(
        project_id=None,
        expected_version=1,
    )

    assert request.project_id is None
    assert request.expected_version == 1


@pytest.mark.parametrize("project_id", ["", "   "])
def test_project_selection_request_rejects_empty_project_id(
    project_id: str,
) -> None:
    with pytest.raises(ValueError):
        ProjectSelectionRequest(
            project_id=project_id,
            expected_version=0,
        )


@pytest.mark.parametrize("version", [-1, True, 1.5])
def test_project_selection_request_rejects_invalid_expected_version(
    version: int,
) -> None:
    with pytest.raises(ValueError):
        ProjectSelectionRequest(
            project_id=None,
            expected_version=version,
        )


def create_valid_platform_error() -> PlatformError:
    return PlatformError(
        code="PROJECT_TEST_ERROR",
        category=PlatformErrorCategory.INTERNAL,
        message="Test error",
    )


def test_project_operation_result_accepts_success(
    valid_snapshot: ProjectSnapshot,
) -> None:
    result = ProjectOperationResult(
        status=ProjectOperationStatus.SUCCESS,
        project=valid_snapshot,
        error=None,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.SUCCESS
    assert result.project is valid_snapshot
    assert result.error is None


def test_project_operation_result_accepts_rejected() -> None:
    error = create_valid_platform_error()

    result = ProjectOperationResult(
        status=ProjectOperationStatus.REJECTED,
        project=None,
        error=error,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.REJECTED
    assert result.error is error


def test_project_operation_result_accepts_unknown_without_error() -> None:
    result = ProjectOperationResult(
        status=ProjectOperationStatus.UNKNOWN,
        project=None,
        error=None,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.UNKNOWN
    assert result.error is None


def test_project_operation_result_accepts_unknown_with_error() -> None:
    error = create_valid_platform_error()

    result = ProjectOperationResult(
        status=ProjectOperationStatus.UNKNOWN,
        project=None,
        error=error,
        operation_id="operation-001",
    )

    assert result.error is error


def test_project_operation_result_rejects_success_without_project() -> None:
    with pytest.raises(ValueError):
        ProjectOperationResult(
            status=ProjectOperationStatus.SUCCESS,
            project=None,
            error=None,
            operation_id="operation-001",
        )


def test_project_operation_result_rejects_success_with_error(
    valid_snapshot: ProjectSnapshot,
) -> None:
    with pytest.raises(ValueError):
        ProjectOperationResult(
            status=ProjectOperationStatus.SUCCESS,
            project=valid_snapshot,
            error=create_valid_platform_error(),
            operation_id="operation-001",
        )


@pytest.mark.parametrize(
    "status",
    [ProjectOperationStatus.REJECTED, ProjectOperationStatus.FAILED],
)
def test_project_operation_result_rejects_failure_without_error(
    status: ProjectOperationStatus,
) -> None:
    with pytest.raises(ValueError):
        ProjectOperationResult(
            status=status,
            project=None,
            error=None,
            operation_id="operation-001",
        )


def test_project_selection_result_accepts_success(
    timestamp: datetime,
) -> None:
    selection = ProjectSelectionSnapshot(
        project_id="project-001",
        updated_at=timestamp,
        version=1,
    )

    result = ProjectSelectionResult(
        status=ProjectOperationStatus.SUCCESS,
        selection=selection,
        error=None,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.SUCCESS
    assert result.selection is selection
    assert result.error is None


def test_project_selection_result_accepts_rejected() -> None:
    error = create_valid_platform_error()

    result = ProjectSelectionResult(
        status=ProjectOperationStatus.REJECTED,
        selection=None,
        error=error,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.REJECTED
    assert result.error is error


def test_project_selection_result_accepts_unknown_without_error() -> None:
    result = ProjectSelectionResult(
        status=ProjectOperationStatus.UNKNOWN,
        selection=None,
        error=None,
        operation_id="operation-001",
    )

    assert result.status == ProjectOperationStatus.UNKNOWN


def test_project_selection_result_rejects_success_without_selection() -> None:
    with pytest.raises(ValueError):
        ProjectSelectionResult(
            status=ProjectOperationStatus.SUCCESS,
            selection=None,
            error=None,
            operation_id="operation-001",
        )


@pytest.mark.parametrize(
    "status",
    [ProjectOperationStatus.REJECTED, ProjectOperationStatus.FAILED],
)
def test_project_selection_result_rejects_failure_without_error(
    status: ProjectOperationStatus,
) -> None:
    with pytest.raises(ValueError):
        ProjectSelectionResult(
            status=status,
            selection=None,
            error=None,
            operation_id="operation-001",
        )


def test_project_request_metadata_accepts_valid_values() -> None:
    metadata = ProjectRequestMetadata(
        correlation_id="correlation-123",
        causation_id="causation-456",
        idempotency_key="idempotency-789",
    )

    assert metadata.correlation_id == "correlation-123"
    assert metadata.causation_id == "causation-456"
    assert metadata.idempotency_key == "idempotency-789"


def test_project_request_metadata_accepts_optional_none_values() -> None:
    metadata = ProjectRequestMetadata(
        correlation_id="correlation-123",
        causation_id=None,
        idempotency_key=None,
    )

    assert metadata.causation_id is None
    assert metadata.idempotency_key is None


@pytest.mark.parametrize(
    ("field_name", "value"),
    [
        ("correlation_id", ""),
        ("correlation_id", "   "),
        ("causation_id", ""),
        ("causation_id", "   "),
        ("idempotency_key", ""),
        ("idempotency_key", "   "),
    ],
)
def test_project_request_metadata_rejects_empty_identifiers(
    field_name: str,
    value: str,
) -> None:
    values = {
        "correlation_id": "correlation-123",
        "causation_id": None,
        "idempotency_key": None,
    }
    values[field_name] = value

    with pytest.raises(ValueError):
        ProjectRequestMetadata(**values)



class TestProjectSelectionRepositoryResult:
    @pytest.fixture
    def valid_selection(self) -> ProjectSelectionSnapshot:
        return ProjectSelectionSnapshot(
            project_id="project-001",
            updated_at=datetime(2026, 12, 30, 12, 0, tzinfo=UTC),
            version=1,
        )

    @pytest.mark.parametrize(
        "status",
        [
            ProjectSelectionUpdateStatus.UPDATED,
            ProjectSelectionUpdateStatus.UNCHANGED,
            ProjectSelectionUpdateStatus.PROJECT_NOT_FOUND,
            ProjectSelectionUpdateStatus.VERSION_MISMATCH,
        ],
    )
    def test_accepts_all_update_statuses(
        self,
        status: ProjectSelectionUpdateStatus,
        valid_selection: ProjectSelectionSnapshot,
    ) -> None:
        result = ProjectSelectionRepositoryResult(
            status=status,
            selection=valid_selection,
        )

        assert result.status is status
        assert result.selection is valid_selection

    def test_rejects_invalid_status(
        self,
        valid_selection: ProjectSelectionSnapshot,
    ) -> None:
        with pytest.raises(TypeError, match="status"):
            ProjectSelectionRepositoryResult(
                status="UPDATED",  # type: ignore[arg-type]
                selection=valid_selection,
            )

    def test_rejects_invalid_selection(self) -> None:
        with pytest.raises(TypeError, match="selection"):
            ProjectSelectionRepositoryResult(
                status=ProjectSelectionUpdateStatus.UPDATED,
                selection=None,  # type: ignore[arg-type]
            )

    def test_result_is_frozen(
        self,
        valid_selection: ProjectSelectionSnapshot,
    ) -> None:
        result = ProjectSelectionRepositoryResult(
            status=ProjectSelectionUpdateStatus.UPDATED,
            selection=valid_selection,
        )

        with pytest.raises(FrozenInstanceError):
            result.status = ProjectSelectionUpdateStatus.UNCHANGED  # type: ignore[misc]



class TestProjectCreationIdempotencyRecord:
    def test_accepts_valid_record(
        self,
        valid_snapshot: ProjectSnapshot,
        timestamp: datetime,
    ) -> None:
        result = ProjectOperationResult(
            status=ProjectOperationStatus.SUCCESS,
            project=valid_snapshot,
            error=None,
            operation_id="operation-001",
        )

        record = ProjectCreationIdempotencyRecord(
            scope="actor-001:CREATE_PROJECT",
            idempotency_key="idempotency-001",
            request_fingerprint="fingerprint-001",
            operation_id="operation-001",
            result=result,
            created_at=timestamp,
        )

        assert record.scope == "actor-001:CREATE_PROJECT"
        assert record.idempotency_key == "idempotency-001"
        assert record.request_fingerprint == "fingerprint-001"
        assert record.operation_id == "operation-001"
        assert record.result is result
        assert record.created_at == timestamp

    @pytest.mark.parametrize(
        "field_name",
        [
            "scope",
            "idempotency_key",
            "request_fingerprint",
            "operation_id",
        ],
    )
    def test_rejects_empty_identifiers(
        self,
        field_name: str,
        valid_snapshot: ProjectSnapshot,
        timestamp: datetime,
    ) -> None:
        result = ProjectOperationResult(
            status=ProjectOperationStatus.SUCCESS,
            project=valid_snapshot,
            error=None,
            operation_id="operation-001",
        )

        values = {
            "scope": "actor-001:CREATE_PROJECT",
            "idempotency_key": "idempotency-001",
            "request_fingerprint": "fingerprint-001",
            "operation_id": "operation-001",
            "result": result,
            "created_at": timestamp,
        }
        values[field_name] = " "

        with pytest.raises(ValueError):
            ProjectCreationIdempotencyRecord(**values)  # type: ignore[arg-type]

    def test_rejects_invalid_result(
        self,
        timestamp: datetime,
    ) -> None:
        with pytest.raises(TypeError, match="result"):
            ProjectCreationIdempotencyRecord(
                scope="actor-001:CREATE_PROJECT",
                idempotency_key="idempotency-001",
                request_fingerprint="fingerprint-001",
                operation_id="operation-001",
                result=None,  # type: ignore[arg-type]
                created_at=timestamp,
            )

    def test_rejects_naive_created_at(self) -> None:
        with pytest.raises(ValueError, match="created_at"):
            ProjectCreationIdempotencyRecord(
                scope="actor-001:CREATE_PROJECT",
                idempotency_key="idempotency-001",
                request_fingerprint="fingerprint-001",
                operation_id="operation-001",
                result=ProjectOperationResult(
                    status=ProjectOperationStatus.UNKNOWN,
                    project=None,
                    error=None,
                    operation_id="operation-001",
                ),
                created_at=datetime(2026, 12, 30, 12, 0),
            )

    def test_record_is_frozen(
        self,
        valid_snapshot: ProjectSnapshot,
        timestamp: datetime,
    ) -> None:
        record = ProjectCreationIdempotencyRecord(
            scope="actor-001:CREATE_PROJECT",
            idempotency_key="idempotency-001",
            request_fingerprint="fingerprint-001",
            operation_id="operation-001",
            result=ProjectOperationResult(
                status=ProjectOperationStatus.SUCCESS,
                project=valid_snapshot,
                error=None,
                operation_id="operation-001",
            ),
            created_at=timestamp,
        )

        with pytest.raises(FrozenInstanceError):
            record.scope = "other-scope"  # type: ignore[misc]


