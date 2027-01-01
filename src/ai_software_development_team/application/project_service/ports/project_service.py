
from typing import Protocol

from ai_software_development_team.application.shared.security.trusted_execution_context import (
    TrustedExecutionContext,
)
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
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def get_project(
        self,
        project_id: str,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSnapshot | None:
        ...

    def list_projects(
        self,
        query: ProjectListQuery,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectListResult:
        ...

    def update_project(
        self,
        request: ProjectUpdateRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def update_project_reference(
        self,
        request: ProjectReferenceUpdateRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def get_current_project(
        self,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSnapshot | None:
        ...

    def get_project_selection(
        self,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSelectionSnapshot:
        ...

    def select_project(
        self,
        request: ProjectSelectionRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSelectionResult:
        ...
