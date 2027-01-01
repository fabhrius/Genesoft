
from datetime import datetime
from inspect import signature
from typing import get_type_hints

import pytest

from ai_software_development_team.application.project_service.ports import (
    project_selection_repository as selection_repository_port,
)
from ai_software_development_team.domain.project_service.value_objects import (
    ProjectSelectionRepositoryResult,
    ProjectSelectionSnapshot,
)

ProjectSelectionRepository = selection_repository_port.ProjectSelectionRepository




def test_project_selection_repository_exposes_expected_operations() -> None:
    public_operations = {
        name
        for name in vars(ProjectSelectionRepository)
        if not name.startswith("_")
    }

    assert public_operations == {
        "get_selection",
        "update_selection",
    }


def test_get_selection_contract() -> None:
    operation = ProjectSelectionRepository.get_selection
    parameters = signature(operation).parameters
    type_hints = get_type_hints(operation)

    assert tuple(parameters) == ("self",)
    assert type_hints["return"] is ProjectSelectionSnapshot


def test_update_selection_contract() -> None:
    operation = ProjectSelectionRepository.update_selection
    parameters = signature(operation).parameters
    type_hints = get_type_hints(operation)

    assert tuple(parameters) == (
        "self",
        "project_id",
        "expected_version",
        "updated_at",
    )

    assert type_hints["project_id"] == str | None
    assert type_hints["expected_version"] is int
    assert type_hints["updated_at"] is datetime
    assert type_hints["return"] is ProjectSelectionRepositoryResult


@pytest.mark.parametrize(
    ("operation_name", "parameter_name"),
    [
        ("get_selection", "self"),
        ("update_selection", "project_id"),
        ("update_selection", "expected_version"),
        ("update_selection", "updated_at"),
    ],
)
def test_repository_parameters_are_required(
    operation_name: str,
    parameter_name: str,
) -> None:
    operation = getattr(ProjectSelectionRepository, operation_name)
    parameter = signature(operation).parameters[parameter_name]

    assert parameter.default is parameter.empty
