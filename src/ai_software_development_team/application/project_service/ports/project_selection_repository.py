
from datetime import datetime
from typing import Protocol

from ai_software_development_team.domain.project_service.value_objects import (
    ProjectSelectionRepositoryResult,
    ProjectSelectionSnapshot,
)


class ProjectSelectionRepository(Protocol):
    """Persistence contract for the current project selection."""

    def get_selection(
        self,
    ) -> ProjectSelectionSnapshot:
        ...

    def update_selection(
        self,
        project_id: str | None,
        expected_version: int,
        updated_at: datetime,
    ) -> ProjectSelectionRepositoryResult:
        ...
