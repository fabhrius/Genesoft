# WorkflowService Operation Outcome Serialization Design

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-operation-outcome-serialization-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-operation-outcome-serialization-design.md`

---

## 1. Purpose

This document defines the persistence representation and reconstruction mechanism for the `LifecycleOperationOutcome` union.

It complements the existing WorkflowService architecture and interface specifications.

The implementation must preserve:

- The identity of each lifecycle operation.
- The relationship between operation type and result type.
- The exact typed result and its semantic meaning.
- Serialization schema compatibility.
- The distinction between known outcomes and uncertain outcomes.
- The ability to inspect historical operations without silently changing their meaning.

## 2. Architectural Principles

The implementation follows these principles:

1. **Typed persistence:** An operation result must retain its explicit result type.
2. **Explicit versioning:** Every serialized result identifies its schema version.
3. **Strict reconstruction:** Persisted data must be validated before reconstructing a typed result.
4. **No arbitrary object serialization:** Python object serialization mechanisms such as `pickle` are prohibited.
5. **No silent conversion:** Unsupported or inconsistent persisted data must not be converted into another result type.
6. **Immutable historical meaning:** Recovery and future software versions must not silently rewrite historical results.
7. **Local atomicity:** Operation metadata and its result must participate in the existing WorkflowService Unit of Work.
8. **Uncertainty preservation:** Missing or uncertain results must not be interpreted as confirmed failures or rollbacks.

## 3. Existing Typed Outcome Contract

The existing interface defines:

```python
LifecycleOperationOutcome: TypeAlias = (
    LifecycleInitializationResult
    | LifecycleTransitionResult
    | LifecycleCorrectionResult
    | LifecyclePolicyMigrationResult
)
```

The serializer must support exactly these four variants in the initial implementation.

Adding another variant requires an explicit interface change and corresponding serializer, deserializer, and tests.

The serializer must not infer a result type solely from the shape of its payload.

## 4. Persistence Representation

### 4.1 Operation record

The existing lifecycle operation record remains the authoritative owner of operation identity and processing state.

The implementation must retain the existing operation metadata, including:

- `operation_id`
- `operation_type`
- `state`
- `idempotency_key`
- `request_fingerprint`
- `result_status`
- `lifecycle_version_before`
- `lifecycle_version_after`

The operation record must not be replaced by a serialized result object.

### 4.2 Result persistence fields

The persistence adapter must associate the following fields with an operation:

| Field | Purpose |
|---|---|
| `result_type` | Explicit discriminator identifying the typed result variant |
| `result_schema_version` | Integer identifying the payload schema version |
| `result_payload_json` | JSON representation of the typed result |

These fields are optional until a typed result is available.

The operation identity and operation type remain stored independently of the result payload.

### 4.3 Result type identifiers

The MVP uses an explicit allowlist:

| Result class | Persisted discriminator |
|---|---|
| `LifecycleInitializationResult` | `LIFECYCLE_INITIALIZATION_RESULT` |
| `LifecycleTransitionResult` | `LIFECYCLE_TRANSITION_RESULT` |
| `LifecycleCorrectionResult` | `LIFECYCLE_CORRECTION_RESULT` |
| `LifecyclePolicyMigrationResult` | `LIFECYCLE_POLICY_MIGRATION_RESULT` |

Discriminators are stable identifiers and must not depend on Python module paths or class names.

### 4.4 JSON representation

The payload uses UTF-8 JSON.

The persisted representation must include the result type and schema version explicitly, either in the database columns or in an equivalent validated serialization envelope.

The JSON representation must preserve all fields required to reconstruct the corresponding immutable result contract.

Nested values must use explicitly defined representations:

- Enumerations: their declared string values.
- Datetimes: timezone-aware ISO 8601 values normalized to UTC.
- Tuples: JSON arrays, reconstructed as tuples.
- Optional values: explicit `null` where permitted.
- Nested dataclasses: explicitly defined field representations.
- `PlatformError`: its defined fields, with validated and serializable `details`.

The implementation must reject unsupported values instead of applying arbitrary object conversion.

## 5. Serialization and Reconstruction

### 5.1 Internal codec

WorkflowService uses an internal `LifecycleOperationOutcomeCodec`.

This is an implementation utility, not a new platform component or public service interface.

It provides two responsibilities:

- Serialize a supported typed result into its persisted representation.
- Reconstruct and validate a supported typed result from persisted data.

The codec must use an explicit registry or equivalent allowlisted mapping.

Dynamic imports based on persisted type names are prohibited.

### 5.2 Serialization validation

Before persistence, the codec must verify:

1. The result belongs to the declared union.
2. Its discriminator corresponds to its actual concrete type.
3. Its operation identifier matches the operation record.
4. Its status is valid.
5. Its nested values satisfy their contract invariants.
6. Its payload can be represented by the supported JSON format.
7. No secret values or prohibited sensitive information are included.

The serializer must reject invalid combinations.

### 5.3 Reconstruction validation

During reconstruction, the codec must verify:

1. The discriminator is recognized.
2. The schema version is supported.
3. The operation type permits the declared result type.
4. All required fields are present.
5. No incompatible field types are accepted.
6. Enumerations contain recognized values.
7. Datetimes are valid and timezone-aware.
8. Nested contracts satisfy their invariants.
9. The reconstructed result's operation identifier matches the operation record.
10. The reconstructed status is consistent with the persisted operation metadata.

The codec must never infer missing values that materially change the meaning of the result.

## 6. Operation Type and Result Type Compatibility

The implementation must enforce an explicit compatibility mapping.

| Operation type | Permitted result |
|---|---|
| Lifecycle initialization | `LifecycleInitializationResult` |
| Phase/status transition | `LifecycleTransitionResult` |
| Controlled lifecycle correction | `LifecycleCorrectionResult` |
| Lifecycle policy migration | `LifecyclePolicyMigrationResult` |

A mismatch must be reported as an inconsistent persisted operation.

The implementation must not coerce a result into the type expected by the operation.

## 7. Schema Versioning

### 7.1 Initial schema

Each result variant starts with schema version `1`.

The version applies to the persisted representation of that specific result type.

A change to the persisted representation that affects reconstruction or semantic interpretation requires an explicit schema-version decision.

### 7.2 Future schema changes

A future schema version may be supported through an explicit, tested migration or compatibility decoder.

Such migration must:

- Identify the source and target schema versions.
- Preserve the original operation identity.
- Preserve the original result meaning.
- Validate all converted fields.
- Be deterministic and repeatable.
- Preserve an audit trail when a persisted record is migrated.

A migration must not silently change the meaning of a historical result.

### 7.3 Unsupported versions

When a result uses an unsupported schema version:

- Reconstruction must fail safely.
- The operation record must remain available for inspection.
- The implementation must report a structured compatibility or persistence error.
- The result must not be fabricated or coerced.
- The original persisted payload must remain unchanged.

## 8. UNKNOWN and Missing Results

The implementation must distinguish:

1. An operation whose result has not yet been established.
2. An operation with a persisted typed result whose status is `UNKNOWN`.
3. An operation with a confirmed final result.
4. An operation whose persisted result cannot be reconstructed.

An absent result is not equivalent to a result with `UNKNOWN` status.

An operation with an uncertain outcome remains queryable.

Reconstruction failure must not change the operation into `FAILED`, `REJECTED`, or another definitive status.

Recovery must reconcile the operation using authoritative operation, lifecycle state, history, and transaction evidence.

## 9. Atomic Persistence

The result representation must participate in the existing `WorkflowUnitOfWork`.

For an effective lifecycle operation, the following information must be persisted consistently within the same local transaction:

- Lifecycle state changes, when applicable.
- Lifecycle history.
- Operation record and outcome metadata.
- Typed result discriminator.
- Result schema version.
- Serialized result payload.
- Outbox publication intent.

The serializer must not open independent transactions or commit repositories.

Serialization validation should occur before the transaction commits.

If persistence fails, the existing Unit of Work and uncertain-commit recovery rules apply.

The serializer must not independently decide whether an operation succeeded.

## 10. Query Behavior

`get_operation` and equivalent operation inspection paths must reconstruct the typed result through the codec.

The query must:

- Remain read-only.
- Preserve operation identity.
- Return only a result compatible with the operation type.
- Preserve uncertainty.
- Report unsupported or inconsistent persisted data explicitly.

A query must not trigger automatic migration, retry, or mutation of the inspected operation.

## 11. Security and Data Integrity

The implementation must:

- Reject arbitrary Python object serialization.
- Avoid dynamic class loading from persisted values.
- Validate JSON size and structure.
- Avoid storing secrets or credentials.
- Apply the existing `PlatformError.details` restrictions.
- Preserve immutable historical operation meaning.
- Avoid exposing raw persistence internals through public contracts.

## 12. Testing Requirements

The implementation must be tested against:

- Round-trip serialization for every union variant.
- Exact preservation of nested values.
- Type/discriminator mismatches.
- Operation/result compatibility violations.
- Unsupported schema versions.
- Invalid JSON and malformed payloads.
- Missing and unexpected fields.
- Invalid enumeration values and timestamps.
- Operation identifier mismatches.
- Result status and operation metadata inconsistencies.
- UNKNOWN and absent-result distinctions.
- Historical result immutability.
- Unit of Work atomicity.
- Recovery after uncertain commits.
- Repeated operation inspection.
- Security and prohibited serialization mechanisms.

Tests must use the real SQLite persistence adapter in addition to isolated codec tests.

## 13. Scope Boundaries

This design does not introduce:

- A new public WorkflowService API.
- A new persistence component.
- A distributed transaction.
- A general-purpose serialization framework.
- Automatic historical data rewriting.
- A dynamic plugin mechanism for result types.

The existing WorkflowService and Unit of Work remain authoritative for lifecycle operation persistence.

## 14. Conclusion

WorkflowService will persist lifecycle operation outcomes through explicit, versioned JSON representations and reconstruct them using strict allowlisted codecs.

The approach preserves the typed union, operation identity, historical meaning, compatibility boundaries, and uncertainty semantics while remaining compatible with the existing SQLite and Unit of Work architecture.

**This document defines the proposed implementation design. It does not claim that the implementation or its tests have been completed.**