
from ai_software_development_team.application.shared.events.contracts import (
    EventContractDescriptor,
    EventPayloadValidationResult,
    EventTypeVersionStatus,
)
from ai_software_development_team.application.shared.events.event_contract_registry import (
    EventContractRegistry,
)


def test_event_type_version_status_contains_expected_values() -> None:
    assert set(EventTypeVersionStatus) == {
        EventTypeVersionStatus.ACTIVE,
        EventTypeVersionStatus.DEPRECATED,
        EventTypeVersionStatus.UNSUPPORTED,
    }


def test_creates_valid_event_contract_descriptor() -> None:
    descriptor = EventContractDescriptor(
        event_type="PROJECT_CREATED",
        event_version="1.0",
        producer_id="project-service",
        status=EventTypeVersionStatus.ACTIVE,
        payload_schema_reference="schemas/project-created-v1.json",
    )

    assert descriptor.event_type == "PROJECT_CREATED"
    assert descriptor.event_version == "1.0"
    assert descriptor.producer_id == "project-service"
    assert descriptor.status is EventTypeVersionStatus.ACTIVE
    assert descriptor.payload_schema_reference == "schemas/project-created-v1.json"


def test_event_contract_descriptor_is_immutable() -> None:
    descriptor = EventContractDescriptor(
        event_type="PROJECT_CREATED",
        event_version="1.0",
        producer_id="project-service",
        status=EventTypeVersionStatus.ACTIVE,
        payload_schema_reference="schemas/project-created-v1.json",
    )

    try:
        descriptor.event_type = "PROJECT_UPDATED"  # type: ignore[misc]
    except AttributeError:
        pass
    else:
        raise AssertionError("Expected frozen descriptor to reject assignment")


def test_event_contract_descriptor_rejects_empty_required_strings() -> None:
    required_fields = (
        "event_type",
        "event_version",
        "producer_id",
        "payload_schema_reference",
    )

    for field_name in required_fields:
        values = {
            "event_type": "PROJECT_CREATED",
            "event_version": "1.0",
            "producer_id": "project-service",
            "status": EventTypeVersionStatus.ACTIVE,
            "payload_schema_reference": "schemas/project-created-v1.json",
        }
        values[field_name] = "   "

        try:
            EventContractDescriptor(**values)  # type: ignore[arg-type]
        except ValueError:
            pass
        else:
            raise AssertionError(
                f"Expected empty {field_name} to be rejected"
            )


def test_event_contract_descriptor_rejects_invalid_status() -> None:
    try:
        EventContractDescriptor(
            event_type="PROJECT_CREATED",
            event_version="1.0",
            producer_id="project-service",
            status="ACTIVE",  # type: ignore[arg-type]
            payload_schema_reference="schemas/project-created-v1.json",
        )
    except TypeError:
        pass
    else:
        raise AssertionError("Expected invalid status to be rejected")


def test_creates_valid_payload_validation_result() -> None:
    result = EventPayloadValidationResult(
        valid=True,
        error_code=None,
        message=None,
    )

    assert result.valid is True
    assert result.error_code is None
    assert result.message is None


def test_creates_invalid_payload_validation_result() -> None:
    result = EventPayloadValidationResult(
        valid=False,
        error_code="INVALID_PAYLOAD",
        message="The event payload does not match its registered schema",
    )

    assert result.valid is False
    assert result.error_code == "INVALID_PAYLOAD"
    assert result.message == (
        "The event payload does not match its registered schema"
    )


def test_payload_validation_result_is_immutable() -> None:
    result = EventPayloadValidationResult(
        valid=True,
        error_code=None,
        message=None,
    )

    try:
        result.valid = False  # type: ignore[misc]
    except AttributeError:
        pass
    else:
        raise AssertionError("Expected frozen result to reject assignment")


def test_valid_payload_result_rejects_error_information() -> None:
    try:
        EventPayloadValidationResult(
            valid=True,
            error_code="INVALID_PAYLOAD",
            message="Unexpected error",
        )
    except ValueError:
        pass
    else:
        raise AssertionError(
            "Expected valid result with error information to be rejected"
        )


def test_invalid_payload_result_requires_error_code() -> None:
    try:
        EventPayloadValidationResult(
            valid=False,
            error_code=None,
            message="Invalid payload",
        )
    except TypeError:
        pass
    else:
        raise AssertionError("Expected missing error code to be rejected")


def test_invalid_payload_result_requires_message() -> None:
    try:
        EventPayloadValidationResult(
            valid=False,
            error_code="INVALID_PAYLOAD",
            message=None,
        )
    except TypeError:
        pass
    else:
        raise AssertionError("Expected missing message to be rejected")


def test_invalid_payload_result_rejects_empty_error_information() -> None:
    invalid_values = (
        ("", "Invalid payload"),
        ("INVALID_PAYLOAD", "   "),
    )

    for error_code, message in invalid_values:
        try:
            EventPayloadValidationResult(
                valid=False,
                error_code=error_code,
                message=message,
            )
        except ValueError:
            pass
        else:
            raise AssertionError(
                "Expected empty validation error information to be rejected"
            )


def test_event_contract_registry_is_a_protocol() -> None:
    assert getattr(EventContractRegistry, "_is_protocol", False) is True


def test_event_contract_registry_defines_get_contract() -> None:
    assert hasattr(EventContractRegistry, "get_contract")


def test_event_contract_registry_defines_validate_payload() -> None:
    assert hasattr(EventContractRegistry, "validate_payload")
