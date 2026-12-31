
from typing import Protocol

from ai_software_development_team.domain.project_service.value_objects import (
    ProjectCreationRequest,
    ProjectListQuery,
    ProjectListResult,
    ProjectOperationResult,
    ProjectReferenceUpdateRequest,
    ProjectRequestMetadata,
    ProjectSelectionRequest,
    ProjectSelectionResult,
    ProjectSelectionSnapshot,
    ProjectSnapshot,
    ProjectUpdateRequest,
)


class ProjectService(Protocol):
    """Public application contract for project administration."""

    def create_project(
        self,
        request: ProjectCreationRequest,
        metadata: ProjectRequestMetadata,
    ) -> ProjectOperationResult:
        ...

    def get_project(
        self,
        project_id: str,
    ) -> ProjectSnapshot | None:
        ...

    def list_projects(
        self,
        query: ProjectListQuery,
    ) -> ProjectListResult:
        ...

    def update_project(
        self,
        request: ProjectUpdateRequest,
        metadata: ProjectRequestMetadata,
    ) -> ProjectOperationResult:
        ...

    def update_project_reference(
        self,
        request: ProjectReferenceUpdateRequest,
        metadata: ProjectRequestMetadata,
    ) -> ProjectOperationResult:
        ...

    def get_current_project(
        self,
    ) -> ProjectSnapshot | None:
        ...

    def get_project_selection(
        self,
    ) -> ProjectSelectionSnapshot:
        ...

    def select_project(
        self,
        request: ProjectSelectionRequest,
        metadata: ProjectRequestMetadata,
    ) -> ProjectSelectionResult:
        ...
