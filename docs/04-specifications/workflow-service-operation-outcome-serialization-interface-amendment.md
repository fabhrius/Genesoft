# WorkflowService Operation Outcome Serialization Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-operation-outcome-serialization-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-operation-outcome-serialization-interface-amendment.md`

---

## 1. Purpose

This amendment defines the persistence and reconstruction contracts for the existing `LifecycleOperationOutcome` union.

It complements:

- `docs/04-specifications/workflow-service-interface.md`
- `docs/03-architecture/workflow-service-operation-outcome-serialization-design.md`

It does not replace the existing WorkflowService interface or introduce a new public API.

## 2. Existing Typed Union

The existing interface defines:

```python
LifecycleOperationOutcome: TypeAlias = (
    LifecycleInitializationResult
    | LifecycleTransitionResult
    | LifecycleCorrectionResult
    | LifecyclePolicyMigrationResult
)
```

The union remains unchanged.

The initial implementation must support all four variants.

New variants require an explicit contract extension.

## 3. Persistence Contract

The existing `LifecycleOperationRecord` remains the authoritative operation record.

The persistence implementation must associate the following optional fields with each operation:

```python
@dataclass(frozen=True)
class PersistedLifecycleOperationOutcome:
    operation_id: str
    result_type: str
    result_schema_version: int
    result_payload_json: str
```

This structure describes the internal persistence representation. It is not a new public query result.

The database implementation may use separate columns in the existing operation table or an equivalent internal representation, provided that operation identity and uniqueness are preserved.

### 3.1 Result discriminators

The following identifiers are required:

```python
LIFECYCLE_INITIALIZATION_RESULT
LIFECYCLE_TRANSITION_RESULT
LIFECYCLE_CORRECTION_RESULT
LIFECYCLE_POLICY_MIGRATION_RESULT
```

The discriminator must be selected from an explicit allowlist.

### 3.2 Schema versions

The initial persisted schema version for each result type is `1`.

The schema version must be stored independently of the platform software version.

## 4. Internal Codec Contract

The implementation must provide an internal codec equivalent to:

```python
class LifecycleOperationOutcomeCodec(Protocol):

    def serialize(
        self,
        operation_type: str,
        outcome: LifecycleOperationOutcome,
    ) -> PersistedLifecycleOperationOutcome:
        ...

    def deserialize(
        self,
        operation_type: str,
        persisted: PersistedLifecycleOperationOutcome,
    ) -> LifecycleOperationOutcome:
        ...
```

This protocol is an internal implementation contract.

It must not be exposed as a new public WorkflowService operation.

The codec must:

- Support only explicitly registered result types.
- Validate operation/result compatibility.
- Validate schema versions.
- Preserve operation identity.
- Validate nested contract values.
- Reject malformed or inconsistent data.
- Avoid arbitrary object serialization.
- Avoid dynamic class loading.
- Never silently coerce unsupported results.

## 5. Supported Type Mapping

| Operation type | Result type |
|---|---|
| Initialization | `LifecycleInitializationResult` |
| Phase/status transition | `LifecycleTransitionResult` |
| Controlled correction | `LifecycleCorrectionResult` |
| Policy migration | `LifecyclePolicyMigrationResult` |

The exact operation-type identifiers must remain consistent with the existing WorkflowService operation contracts.

A mismatch must produce an explicit persistence or contract error.

## 6. Serialization Format

The initial format is UTF-8 JSON.

The serializer must preserve:

- All required result fields.
- Explicit optional values.
- Enumeration values.
- UTC timestamps.
- Nested immutable contract structures.
- `PlatformError` fields and validated details.
- Operation identity and result status.

The serializer must not use `pickle` or another arbitrary Python object serialization mechanism.

The JSON payload must not contain secrets, credentials, or prohibited sensitive information.

## 7. Reconstruction and Compatibility

Deserialization must validate:

1. Recognized result discriminator.
2. Supported schema version.
3. Operation/result type compatibility.
4. Required fields and field types.
5. Enumeration values.
6. Timestamp validity.
7. Nested contract invariants.
8. Operation identifier consistency.
9. Result status consistency with operation metadata.

Unsupported schema versions must remain inspectable but must not be reconstructed through an implicit conversion.

Any future schema migration must be explicit, deterministic, validated, and covered by tests.

The original persisted representation must not be silently overwritten.

## 8. Operation Inspection Contract

The existing `LifecycleOperationQueryResult` remains:

```python
@dataclass(frozen=True)
class LifecycleOperationQueryResult:
    operation: LifecycleOperationRecord | None
    result: LifecycleOperationOutcome | None
    error: PlatformError | None
```

The following rules apply:

1. The operation record remains authoritative for operation identity and processing state.
2. A missing result must remain distinguishable from a typed result with `UNKNOWN` status.
3. A reconstructed result must match the operation type.
4. Unsupported or inconsistent persisted results must not be fabricated.
5. The query must remain read-only.
6. Reconstruction must not initiate a retry or mutate the operation.
7. An operation with an uncertain outcome must remain inspectable.
8. Reconstruction failure must not change the persisted operation state.

When an operation is present but its result cannot be reconstructed, the query must preserve the operation record and provide an appropriate structured error.

## 9. Atomicity Requirements

Serialization and result persistence must participate in the existing `WorkflowUnitOfWork`.

The operation record, result representation, lifecycle state, history, and Outbox intent must preserve the atomicity requirements already defined by the interface.

The codec must not independently commit or roll back transactions.

No cross-component transaction is introduced.

## 10. Error Semantics

The implementation must distinguish:

- Unsupported result type.
- Operation/result type mismatch.
- Unsupported schema version.
- Invalid JSON representation.
- Missing required fields.
- Invalid nested values.
- Operation identity mismatch.
- Inconsistent operation metadata.

Errors must use the existing `PlatformError` contract.

An error during reconstruction does not prove that the original operation failed.

An uncertain commit remains subject to the existing recovery rules.

## 11. Compatibility with Existing Contracts

This amendment does not modify:

- `LifecycleOperationOutcome`.
- The four existing result dataclasses.
- `LifecycleOperationRecord`.
- `LifecycleOperationQuery`.
- `LifecycleOperationQueryResult`.
- `WorkflowUnitOfWork`.
- The public WorkflowService method catalogue.

It clarifies how their existing contracts are persisted and reconstructed.

## 12. Conclusion

The existing typed outcome union remains the sole public representation of lifecycle operation results.

The implementation uses an internal, versioned JSON codec and strict reconstruction rules to preserve type safety, operation identity, compatibility, and uncertainty.

**This amendment clarifies implementation semantics without changing the public WorkflowService API.**