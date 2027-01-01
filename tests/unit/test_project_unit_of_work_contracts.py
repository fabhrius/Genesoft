
from inspect import signature
from types import NoneType
from typing import get_type_hints

from ai_software_development_team.application.project_service.ports import (
    project_creation_idempotency_repository as idemrepo,
)
from ai_software_development_team.application.project_service.ports import (
    project_repository as projrepo,
)
from ai_software_development_team.application.project_service.ports import (
    project_selection_repository as selrepo,
)
from ai_software_development_team.application.project_service.ports import (
    project_unit_of_work as unitw,
)
from ai_software_development_team.application.shared.transactions.transaction_context import (
    TransactionContext,
)

ProjectCreationIdempotencyRepository = idemrepo.ProjectCreationIdempotencyRepository
ProjectRepository = projrepo.ProjectRepository
ProjectSelectionRepository = selrepo.ProjectSelectionRepository
ProjectUnitOfWork = unitw.ProjectUnitOfWork


def test_unit_of_work_exposes_expected_dependencies() -> None:
    annotations = get_type_hints(ProjectUnitOfWork)

    assert annotations == {
        "project_repository": ProjectRepository,
        "selection_repository": ProjectSelectionRepository,
        "idempotency_repository": ProjectCreationIdempotencyRepository,
        "transaction_context": TransactionContext,
    }


def test_commit_has_no_parameters_and_returns_none() -> None:
    operation = ProjectUnitOfWork.commit

    assert tuple(signature(operation).parameters) == ("self",)
    assert get_type_hints(operation)["return"] is NoneType


def test_rollback_has_no_parameters_and_returns_none() -> None:
    operation = ProjectUnitOfWork.rollback

    assert tuple(signature(operation).parameters) == ("self",)
    assert get_type_hints(operation)["return"] is NoneType


def test_enter_returns_project_unit_of_work() -> None:
    operation = ProjectUnitOfWork.__enter__

    assert tuple(signature(operation).parameters) == ("self",)
    assert get_type_hints(operation)["return"] is ProjectUnitOfWork


def test_exit_has_expected_parameters() -> None:
    operation = ProjectUnitOfWork.__exit__
    parameters = signature(operation).parameters

    assert tuple(parameters) == (
        "self",
        "exc_type",
        "exc",
        "traceback",
    )
    assert get_type_hints(operation)["return"] is NoneType
