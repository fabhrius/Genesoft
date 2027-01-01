
from inspect import signature
from typing import get_type_hints

import pytest

from ai_software_development_team.application.project_service.ports.project_service import (
    ProjectService,
)
from ai_software_development_team.application.shared.security.trusted_execution_context import (
    TrustedExecutionContext,
)

PUBLIC_OPERATIONS = (
    "create_project",
    "get_project",
    "list_projects",
    "update_project",
    "update_project_reference",
    "get_current_project",
    "get_project_selection",
    "select_project",
)


def test_project_service_exposes_expected_public_operations() -> None:
    public_operations = {
        name
        for name in vars(ProjectService)
        if not name.startswith("_")
    }

    assert public_operations == set(PUBLIC_OPERATIONS)


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_public_operation_requires_trusted_execution_context(
    operation_name: str,
) -> None:
    operation = getattr(ProjectService, operation_name)
    parameters = signature(operation).parameters
    type_hints = get_type_hints(operation)

    assert "trusted_context" in parameters
    assert parameters["trusted_context"].annotation is TrustedExecutionContext
    assert type_hints["trusted_context"] is TrustedExecutionContext


@pytest.mark.parametrize("operation_name", PUBLIC_OPERATIONS)
def test_trusted_execution_context_is_required(
    operation_name: str,
) -> None:
    operation = getattr(ProjectService, operation_name)
    parameter = signature(operation).parameters["trusted_context"]

    assert parameter.default is parameter.empty


