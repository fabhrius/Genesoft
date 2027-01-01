
from typing import Protocol

from ai_software_development_team.domain.project_service.value_objects import (
    ProjectCreationIdempotencyRecord,
)


class ProjectCreationIdempotencyRepository(Protocol):
    """Persistence contract for project creation idempotency records."""

    def get(
        self,
        scope: str,
        idempotency_key: str,
    ) -> ProjectCreationIdempotencyRecord | None:
        ...

    def create(
        self,
        record: ProjectCreationIdempotencyRecord,
    ) -> None:
        ...
