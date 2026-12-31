
from typing import Protocol

from ai_software_development_team.domain.project_service.enums import (
    RepositoryUpdateStatus,
)
from ai_software_development_team.domain.project_service.value_objects import (
    ProjectListQuery,
    ProjectListResult,
    ProjectSnapshot,
)


class ProjectRepository(Protocol):
    """Persistence contract for project administrative information."""

    def create(
        self,
        project: ProjectSnapshot,
    ) -> None:
        ...

    def get_by_id(
        self,
        project_id: str,
    ) -> ProjectSnapshot | None:
        ...

    def list(
        self,
        query: ProjectListQuery,
    ) -> ProjectListResult:
        ...

    def update(
        self,
        project: ProjectSnapshot,
        expected_version: int,
    ) -> RepositoryUpdateStatus:
        ...
