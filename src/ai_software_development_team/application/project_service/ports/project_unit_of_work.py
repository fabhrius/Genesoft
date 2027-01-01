
from __future__ import annotations

from typing import Protocol

from ai_software_development_team.application.project_service.ports import (
    project_creation_idempotency_repository as idemrepo,
)
from ai_software_development_team.application.project_service.ports import (
    project_repository as projrepo,
)
from ai_software_development_team.application.project_service.ports import (
    project_selection_repository as selrepo,
)
from ai_software_development_team.application.shared.transactions.transaction_context import (
    TransactionContext,
)

ProjectCreationIdempotencyRepository = idemrepo.ProjectCreationIdempotencyRepository
ProjectRepository = projrepo.ProjectRepository
ProjectSelectionRepository = selrepo.ProjectSelectionRepository

class ProjectUnitOfWork(Protocol):
    """Transaction boundary for ProjectService persistence operations."""

    project_repository: ProjectRepository
    selection_repository: ProjectSelectionRepository
    idempotency_repository: ProjectCreationIdempotencyRepository
    transaction_context: TransactionContext

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...

    def __enter__(self) -> ProjectUnitOfWork:
        ...

    def __exit__(
        self,
        exc_type,
        exc,
        traceback,
    ) -> None:
        ...
