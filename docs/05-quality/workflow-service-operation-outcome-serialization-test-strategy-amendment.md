# WorkflowService Operation Outcome Serialization Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-operation-outcome-serialization-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-service-operation-outcome-serialization-test-strategy-amendment.md`

---

## 1. Purpose

This amendment defines the tests required for the persistence and reconstruction of the `LifecycleOperationOutcome` union.

It complements:

- `docs/05-quality/workflow-service-test-strategy.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/workflow-service-operation-outcome-serialization-interface-amendment.md`
- `docs/03-architecture/workflow-service-operation-outcome-serialization-design.md`

It also resolves an inconsistency in the existing test strategy concerning the type of `LifecycleOperationQueryResult.result`.

This document defines test requirements only. It does not claim that tests have been implemented or executed.

## 2. Test Objectives

Verify that:

1. Every supported result variant can be serialized and reconstructed.
2. Result type and operation type remain consistent.
3. Schema versions are explicit and validated.
4. Invalid or unsupported representations are rejected safely.
5. Historical operation meaning is preserved.
6. UNKNOWN remains distinct from known failure.
7. Result persistence participates in the existing Unit of Work.
8. Operation inspection remains read-only.
9. Existing idempotency and recovery guarantees remain intact.

## 3. Supported Result Variants

Tests must cover all variants of the existing union:

- `LifecycleInitializationResult`
- `LifecycleTransitionResult`
- `LifecycleCorrectionResult`
- `LifecyclePolicyMigrationResult`

For each variant, test all applicable statuses:

- SUCCESS
- REJECTED
- FAILED
- UNKNOWN

Test valid and invalid optional-field combinations according to the corresponding result contract.

## 4. Round-Trip Serialization

For every supported result type, verify:

1. A valid result can be serialized.
2. The correct discriminator is generated.
3. The initial schema version is `1`.
4. The JSON payload contains all required fields.
5. Deserialization reconstructs the correct concrete type.
6. The reconstructed values equal the original values.
7. Nested immutable structures retain their semantics.
8. Datetimes remain timezone-aware UTC values.
9. Enumeration values remain exact.
10. Optional values remain distinguishable from missing or invalid values.

Tests must include nested `WorkflowStateSnapshot`, lifecycle transitions, policy references, compatibility results, and `PlatformError` where applicable.

## 5. Operation and Result Type Compatibility

Verify the complete operation/result mapping:

| Operation | Expected result |
|---|---|
| Initialization | `LifecycleInitializationResult` |
| Phase/status transition | `LifecycleTransitionResult` |
| Controlled correction | `LifecycleCorrectionResult` |
| Policy migration | `LifecyclePolicyMigrationResult` |

Negative tests must verify:

- Initialization with a transition result is rejected.
- Transition with a correction result is rejected.
- Correction with a migration result is rejected.
- Migration with an initialization result is rejected.
- Unknown operation types are rejected.
- Unknown result discriminators are rejected.

The implementation must not infer or coerce the expected result type from the payload.

## 6. Operation Identity and Metadata

Verify that:

- The serialized result preserves the original `operation_id`.
- The result operation identifier matches the operation record.
- A mismatched identifier is rejected.
- The operation type matches the result discriminator.
- `result_status` and the result's status are consistent.
- Lifecycle version metadata remains consistent with the recorded operation.
- A result cannot be attached to another operation accidentally.

## 7. Invalid and Unsupported Payloads

Test the following cases:

- Malformed JSON.
- Empty payload where a result is required.
- Missing discriminator.
- Missing schema version.
- Unsupported schema version.
- Missing required fields.
- Unexpected incompatible field types.
- Invalid enumeration values.
- Invalid timestamps.
- Invalid nested structures.
- Invalid `PlatformError` fields.
- Non-serializable details.
- Oversized payloads.
- Invalid or prohibited sensitive values.

Every failure must be explicit and must not result in a fabricated typed outcome.

## 8. Schema Compatibility

Verify that:

1. Schema version `1` is correctly reconstructed.
2. Unsupported versions are rejected.
3. A future explicitly supported migration can reconstruct the intended result.
4. Migration is deterministic.
5. Repeated migration attempts do not corrupt the record.
6. Original persisted data remains available.
7. Historical meaning is preserved.
8. A failed migration does not change operation status or lifecycle state.

No test may assume that a newer software version can automatically reconstruct every older or newer payload.

## 9. UNKNOWN and Missing Result Semantics

Test these cases independently:

1. An operation has no final result.
2. An operation has a typed result with status `UNKNOWN`.
3. An operation has a confirmed final result.
4. An operation has a malformed persisted result.
5. An operation has an unsupported result schema.

Verify that:

- Missing result is not converted into a typed failure.
- UNKNOWN is not converted into FAILED.
- UNKNOWN is not converted into SUCCESS.
- Reconstruction errors do not overwrite operation state.
- Operation identity remains queryable.
- Recovery is required before an uncertain operation is retried.
- A query never fabricates a result.

## 10. LifecycleOperationQueryResult

The existing interface defines:

```python
@dataclass(frozen=True)
class LifecycleOperationQueryResult:
    operation: LifecycleOperationRecord | None
    result: LifecycleOperationOutcome | None
    error: PlatformError | None
```

Tests must verify that `result` supports the complete `LifecycleOperationOutcome` union, not only `LifecycleTransitionResult`.

Verify:

- Every supported result variant can be returned.
- A missing operation has no result.
- A known operation with no established outcome remains distinguishable.
- An UNKNOWN operation remains inspectable.
- A malformed result produces an explicit error.
- A type mismatch is reported.
- An unsupported schema does not fabricate a result.
- Querying does not change operation state or lifecycle state.
- Querying does not initiate retries or recovery actions.

## 11. SQLite Persistence Tests

Tests must use the real SQLite persistence adapter, not only mocks.

Verify:

- Correct persistence of result discriminator.
- Correct persistence of schema version.
- Correct persistence of JSON payload.
- Correct association with operation identity.
- Correct reconstruction after closing and reopening the database.
- Correct reconstruction after application restart.
- Correct preservation of historical results.
- Correct behavior when optional result fields are absent.
- Correct behavior when a result is not yet available.

The tests must also verify that database constraints prevent invalid or duplicate result associations where applicable.

## 12. Unit of Work and Atomicity

Verify that result persistence participates in the existing `WorkflowUnitOfWork`.

Inject failures during:

- Result serialization.
- Operation record persistence.
- Result payload persistence.
- History persistence.
- Outbox persistence.
- Transaction commit.

Verify that the implementation does not leave a partially committed effective lifecycle operation.

For uncertain commit outcomes:

- Preserve the original operation identity.
- Preserve UNKNOWN where required.
- Do not assume rollback.
- Do not blindly repeat the lifecycle operation.
- Reconcile using authoritative persisted information.

## 13. Idempotency and Recovery

Verify that:

- Repeated requests return the appropriate existing operation outcome.
- A duplicate request does not create another effective transition.
- A conflicting request identity is rejected.
- An uncertain operation is inspected before retry.
- Reconstructed historical results are not silently rewritten.
- Recovery preserves the original operation identity.
- Recovery does not invent a result when evidence is insufficient.

## 14. Security Tests

Verify that:

- `pickle` is not used.
- Persisted discriminators cannot trigger arbitrary dynamic imports.
- Only allowlisted result types are reconstructed.
- Secrets and credentials are not persisted in result payloads.
- Prohibited sensitive information is rejected.
- Invalid payloads cannot bypass type validation.
- Error details follow the existing `PlatformError` restrictions.

## 15. Regression Tests

Run the existing WorkflowService test suite against the amended serialization behavior.

In particular, preserve tests for:

- Lifecycle initialization.
- Phase and status transitions.
- Controlled corrections.
- Policy migration.
- Idempotency.
- Operation inspection.
- Lifecycle history.
- Unit of Work atomicity.
- Outbox publication intent.
- Recovery and uncertain outcomes.
- Optimistic concurrency.

No existing lifecycle policy or WP-01 through WP-17 behavior may change as a consequence of serialization.

## 16. Traceability

The implementation test suite must map each requirement in this amendment to one or more automated tests.

Test reports must identify:

- Test identifier.
- Requirement covered.
- Test type.
- Expected result.
- Actual result.
- Execution status.
- Relevant failure evidence.

A documented test strategy is not evidence that the tests have passed.

## 17. Acceptance Criteria

The implementation is acceptable when:

1. All four union variants pass round-trip tests.
2. Operation/result type compatibility is enforced.
3. Schema version validation works.
4. Invalid payloads fail safely.
5. UNKNOWN and missing results remain distinguishable.
6. SQLite persistence and reconstruction work across restart.
7. Unit of Work atomicity is preserved.
8. Idempotency and recovery tests pass.
9. Security restrictions are verified.
10. Existing WorkflowService regression tests pass.
11. Every requirement has traceable test coverage.

## 18. Conclusion

The tests must establish that typed lifecycle operation outcomes remain reliable across persistence, reconstruction, application restart, and recovery.

The test strategy explicitly covers the complete `LifecycleOperationOutcome` union and corrects the previous narrower description of `LifecycleOperationQueryResult.result`.

**This document defines the required test strategy. It does not claim that implementation or test execution has occurred.**