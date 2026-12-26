from ai_software_development_team.domain.workflow_service.enums import (
    WorkflowServiceErrorCode,
)


def test_workflow_service_error_codes_are_strings():
    for error_code in WorkflowServiceErrorCode:
        assert isinstance(error_code, str)
        assert isinstance(error_code.value, str)


def test_workflow_service_error_codes_are_unique():
    values = [error_code.value for error_code in WorkflowServiceErrorCode]

    assert len(values) == len(set(values))


def test_workflow_service_error_codes_include_internal_error():
    assert (
        WorkflowServiceErrorCode.INTERNAL_ERROR.value
        == "INTERNAL_ERROR"
    )


def test_workflow_service_error_codes_include_uncertain_outcome():
    assert (
        WorkflowServiceErrorCode.OPERATION_OUTCOME_UNKNOWN.value
        == "OPERATION_OUTCOME_UNKNOWN"
    )
