
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType

from ai_software_development_team.domain.project_service.enums import (
    ProjectOperationStatus,
    ProjectReferenceType,
    ProjectSelectionUpdateStatus,
)
from ai_software_development_team.domain.shared.errors import (
    PlatformError,
)


def _freeze_value(value: object) -> object:
    """Recursively protect standard mutable collection types."""

    if isinstance(value, Mapping):
        return MappingProxyType(
            {
                key: _freeze_value(item)
                for key, item in value.items()
            }
        )

    if isinstance(value, (list, tuple)):
        return tuple(_freeze_value(item) for item in value)

    if isinstance(value, (set, frozenset)):
        return frozenset(_freeze_value(item) for item in value)

    return value


def _freeze_mapping(
    value: Mapping[str, object],
    field_name: str,
) -> Mapping[str, object]:
    if not isinstance(value, Mapping):
        raise TypeError(f"{field_name} must be a mapping")

    if not all(isinstance(key, str) for key in value):
        raise TypeError(f"{field_name} keys must be strings")

    return _freeze_value(value)


def _validate_non_empty_string(value: object, field_name: str) -> None:
    if not isinstance(value, str):
        raise TypeError(f"{field_name} must be a string")

    if not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")


def _validate_timestamp(value: object, field_name: str) -> None:
    if not isinstance(value, datetime):
        raise TypeError(f"{field_name} must be a datetime")

    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{field_name} must be timezone-aware")


@dataclass(frozen=True)
class ProjectReference:
    reference_type: ProjectReferenceType
    reference_id: str
    version: str | None = None
    metadata: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.reference_type, ProjectReferenceType):
            raise TypeError(
                "reference_type must be a ProjectReferenceType"
            )

        _validate_non_empty_string(self.reference_id, "reference_id")

        if self.version is not None:
            _validate_non_empty_string(self.version, "version")

        if self.metadata is not None:
            object.__setattr__(
                self,
                "metadata",
                _freeze_mapping(self.metadata, "metadata"),
            )


@dataclass(frozen=True)
class ProjectSnapshot:
    project_id: str
    name: str
    description: str
    objectives: tuple[str, ...]
    restrictions: tuple[str, ...]
    preferences: Mapping[str, object]
    configuration_ref: ProjectReference | None
    repository_ref: ProjectReference | None
    artifact_collection_ref: ProjectReference | None
    created_at: datetime
    updated_at: datetime
    version: int

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.project_id, "project_id")
        _validate_non_empty_string(self.name, "name")

        if not isinstance(self.description, str):
            raise TypeError("description must be a string")

        for field_name, value in (
            ("objectives", self.objectives),
            ("restrictions", self.restrictions),
        ):
            if not isinstance(value, tuple):
                raise TypeError(f"{field_name} must be a tuple")

            if not all(isinstance(item, str) for item in value):
                raise TypeError(f"{field_name} must contain strings")

        object.__setattr__(
            self,
            "preferences",
            _freeze_mapping(self.preferences, "preferences"),
        )

        for field_name, reference in (
            ("configuration_ref", self.configuration_ref),
            ("repository_ref", self.repository_ref),
            ("artifact_collection_ref", self.artifact_collection_ref),
        ):
            if reference is not None and not isinstance(
                reference,
                ProjectReference,
            ):
                raise TypeError(
                    f"{field_name} must be a ProjectReference or None"
                )

        _validate_timestamp(self.created_at, "created_at")
        _validate_timestamp(self.updated_at, "updated_at")

        if self.created_at > self.updated_at:
            raise ValueError("created_at must not be later than updated_at")

        if isinstance(self.version, bool) or not isinstance(self.version, int):
            raise TypeError("version must be an integer")

        if self.version <= 0:
            raise ValueError("version must be positive")



@dataclass(frozen=True)
class ProjectCreationRequest:
    name: str
    description: str
    objectives: tuple[str, ...]
    restrictions: tuple[str, ...]
    preferences: Mapping[str, object]
    configuration_ref: ProjectReference | None = None

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.name, "name")

        if not isinstance(self.description, str):
            raise TypeError("description must be a string")

        for field_name, value in (
            ("objectives", self.objectives),
            ("restrictions", self.restrictions),
        ):
            if not isinstance(value, tuple):
                raise TypeError(f"{field_name} must be a tuple")
            if not all(isinstance(item, str) for item in value):
                raise TypeError(f"{field_name} must contain strings")

        object.__setattr__(
            self,
            "preferences",
            _freeze_mapping(self.preferences, "preferences"),
        )

        if self.configuration_ref is not None and not isinstance(
            self.configuration_ref,
            ProjectReference,
        ):
            raise TypeError(
                "configuration_ref must be a ProjectReference or None"
            )


@dataclass(frozen=True)
class ProjectUpdateRequest:
    project_id: str
    expected_version: int
    name: str | None = None
    description: str | None = None
    objectives: tuple[str, ...] | None = None
    restrictions: tuple[str, ...] | None = None
    preferences: Mapping[str, object] | None = None

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.project_id, "project_id")

        if isinstance(self.expected_version, bool) or not isinstance(
            self.expected_version,
            int,
        ):
            raise TypeError("expected_version must be an integer")
        if self.expected_version <= 0:
            raise ValueError("expected_version must be positive")

        if all(
            value is None
            for value in (
                self.name,
                self.description,
                self.objectives,
                self.restrictions,
                self.preferences,
            )
        ):
            raise ValueError("at least one field must be supplied for update")

        if self.name is not None:
            _validate_non_empty_string(self.name, "name")

        if self.description is not None and not isinstance(
            self.description,
            str,
        ):
            raise TypeError("description must be a string")

        for field_name, value in (
            ("objectives", self.objectives),
            ("restrictions", self.restrictions),
        ):
            if value is not None:
                if not isinstance(value, tuple):
                    raise TypeError(f"{field_name} must be a tuple")
                if not all(isinstance(item, str) for item in value):
                    raise TypeError(f"{field_name} must contain strings")

        if self.preferences is not None:
            object.__setattr__(
                self,
                "preferences",
                _freeze_mapping(self.preferences, "preferences"),
            )


@dataclass(frozen=True)
class ProjectReferenceUpdateRequest:
    project_id: str
    expected_version: int
    reference: ProjectReference

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.project_id, "project_id")

        if (
            not isinstance(self.expected_version, int)
            or isinstance(self.expected_version, bool)
            or self.expected_version <= 0
        ):
            raise ValueError("expected_version must be a positive integer")

        if not isinstance(self.reference, ProjectReference):
            raise TypeError("reference must be a ProjectReference")


@dataclass(frozen=True)
class ProjectListQuery:
    limit: int = 50
    cursor: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.limit, int)
            or isinstance(self.limit, bool)
            or self.limit <= 0
        ):
            raise ValueError("limit must be a positive integer")

        if self.cursor is not None:
            _validate_non_empty_string(self.cursor, "cursor")


@dataclass(frozen=True)
class ProjectListResult:
    projects: tuple[ProjectSnapshot, ...]
    next_cursor: str | None

    def __post_init__(self) -> None:
        if not isinstance(self.projects, tuple):
            raise TypeError("projects must be a tuple")

        if not all(
            isinstance(project, ProjectSnapshot)
            for project in self.projects
        ):
            raise TypeError("all projects must be ProjectSnapshot instances")

        if self.next_cursor is not None:
            _validate_non_empty_string(self.next_cursor, "next_cursor")


@dataclass(frozen=True)
class ProjectSelectionSnapshot:
    project_id: str | None
    updated_at: datetime | None
    version: int

    def __post_init__(self) -> None:
        if self.project_id is not None:
            _validate_non_empty_string(self.project_id, "project_id")

        if self.updated_at is not None:
            _validate_timestamp(self.updated_at, "updated_at")

        if (
            not isinstance(self.version, int)
            or isinstance(self.version, bool)
            or self.version < 0
        ):
            raise ValueError("version must be a non-negative integer")


@dataclass(frozen=True)
class ProjectSelectionRequest:
    project_id: str | None
    expected_version: int

    def __post_init__(self) -> None:
        if self.project_id is not None:
            _validate_non_empty_string(self.project_id, "project_id")

        if (
            not isinstance(self.expected_version, int)
            or isinstance(self.expected_version, bool)
            or self.expected_version < 0
        ):
            raise ValueError("expected_version must be a non-negative integer")


@dataclass(frozen=True)
class ProjectOperationResult:
    status: ProjectOperationStatus
    project: ProjectSnapshot | None
    error: PlatformError | None
    operation_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.status, ProjectOperationStatus):
            raise TypeError("status must be a ProjectOperationStatus")

        if self.project is not None and not isinstance(
            self.project, ProjectSnapshot
        ):
            raise TypeError("project must be a ProjectSnapshot or None")

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")

        _validate_non_empty_string(self.operation_id, "operation_id")

        if self.status == ProjectOperationStatus.SUCCESS:
            if self.project is None:
                raise ValueError("successful operation must include a project")

            if self.error is not None:
                raise ValueError("successful operation must not include an error")

        elif self.status in (
            ProjectOperationStatus.REJECTED,
            ProjectOperationStatus.FAILED,
        ):
            if self.error is None:
                raise ValueError("rejected or failed operation must include an error")


@dataclass(frozen=True)
class ProjectSelectionResult:
    status: ProjectOperationStatus
    selection: ProjectSelectionSnapshot | None
    error: PlatformError | None
    operation_id: str

    def __post_init__(self) -> None:
        if not isinstance(self.status, ProjectOperationStatus):
            raise TypeError("status must be a ProjectOperationStatus")

        if self.selection is not None and not isinstance(
            self.selection, ProjectSelectionSnapshot
        ):
            raise TypeError(
                "selection must be a ProjectSelectionSnapshot or None"
            )

        if self.error is not None and not isinstance(self.error, PlatformError):
            raise TypeError("error must be a PlatformError or None")

        _validate_non_empty_string(self.operation_id, "operation_id")

        if self.status == ProjectOperationStatus.SUCCESS:
            if self.selection is None:
                raise ValueError("successful operation must include a selection")

            if self.error is not None:
                raise ValueError("successful operation must not include an error")

        elif self.status in (
            ProjectOperationStatus.REJECTED,
            ProjectOperationStatus.FAILED,
        ):
            if self.error is None:
                raise ValueError("rejected or failed operation must include an error")


@dataclass(frozen=True)
class ProjectRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str | None

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.correlation_id, "correlation_id")

        if self.causation_id is not None:
            _validate_non_empty_string(self.causation_id, "causation_id")

        if self.idempotency_key is not None:
            _validate_non_empty_string(self.idempotency_key, "idempotency_key")


@dataclass(frozen=True)
class ProjectSelectionRepositoryResult:
    status: ProjectSelectionUpdateStatus
    selection: ProjectSelectionSnapshot

    def __post_init__(self) -> None:
        if not isinstance(self.status, ProjectSelectionUpdateStatus):
            raise TypeError("status must be a ProjectSelectionUpdateStatus")

        if not isinstance(self.selection, ProjectSelectionSnapshot):
            raise TypeError("selection must be a ProjectSelectionSnapshot")


@dataclass(frozen=True)
class ProjectCreationIdempotencyRecord:
    scope: str
    idempotency_key: str
    request_fingerprint: str
    operation_id: str
    result: ProjectOperationResult
    created_at: datetime

    def __post_init__(self) -> None:
        _validate_non_empty_string(self.scope, "scope")
        _validate_non_empty_string(self.idempotency_key, "idempotency_key")
        _validate_non_empty_string(
            self.request_fingerprint,
            "request_fingerprint",
        )
        _validate_non_empty_string(self.operation_id, "operation_id")

        if not isinstance(self.result, ProjectOperationResult):
            raise TypeError("result must be a ProjectOperationResult")

        _validate_timestamp(self.created_at, "created_at")

