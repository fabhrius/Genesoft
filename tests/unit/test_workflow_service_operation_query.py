from dataclasses import FrozenInstanceError

import pytest

from ai_software_development_team.domain.workflow_service.contracts import (
    LifecycleOperationQuery,
)


def test_operation_query_can_be_created():
    query = LifecycleOperationQuery(operation_id="operation-001")

    assert query.operation_id == "operation-001"


def test_operation_query_is_immutable():
    query = LifecycleOperationQuery(operation_id="operation-001")

    with pytest.raises(FrozenInstanceError):
        query.operation_id = "operation-002"