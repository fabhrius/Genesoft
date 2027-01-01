
from inspect import signature
from typing import get_type_hints

import pytest

from ai_software_development_team.application.project_service.ports import (
    project_creation_idempotency_repository as idempotency_repository_port,
)
from ai_software_development_team.domain.project_service.value_objects import (
    ProjectCreationIdempotencyRecord,
)

ProjectCreationIdempotencyRepository = (
    idempotency_repository_port.ProjectCreationIdempotencyRepository
)


PUBLIC_OPERATIONS = ("get", "create")


def test_repository_exposes_expected_public_operations() -> None:
    public_operations = {
        name
        for name in vars(ProjectCreationIdempotencyRepository)
        if not name.startswith("_")
    }

    assert public_operations == set(PUBLIC_OPERATIONS)


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_public_operation_has_expected_parameters(
    operation_name: str,
) -> None:
    operation = getattr(ProjectCreationIdempotencyRepository, operation_name)
    parameters = signature(operation).parameters

    if operation_name == "get":
        assert tuple(parameters) == ("self", "scope", "idempotency_key")
    else:
        assert tuple(parameters) == ("self", "record")


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_public_operation_has_expected_parameter_types(
    operation_name: str,
) -> None:
    operation = getattr(ProjectCreationIdempotencyRepository, operation_name)
    type_hints = get_type_hints(operation)

    if operation_name == "get":
        assert type_hints["scope"] is str
        assert type_hints["idempotency_key"] is str
    else:
        assert (
            type_hints["record"]
            is ProjectCreationIdempotencyRecord
        )


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_public_operation_has_expected_return_type(
    operation_name: str,
) -> None:
    operation = getattr(ProjectCreationIdempotencyRepository, operation_name)
    return_type = get_type_hints(operation)["return"]

    if operation_name == "get":
        assert return_type == ProjectCreationIdempotencyRecord | None
    else:
        assert return_type is type(None)


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_public_operation_parameters_are_required(
    operation_name: str,
) -> None:
    operation = getattr(ProjectCreationIdempotencyRepository, operation_name)
    parameters = signature(operation).parameters

    for parameter in parameters.values():
        assert parameter.default is parameter.empty
