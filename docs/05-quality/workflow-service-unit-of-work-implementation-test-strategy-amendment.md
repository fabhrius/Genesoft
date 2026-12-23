
# WorkflowService Unit of Work Implementation Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-unit-of-work-implementation-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-service-unit-of-work-implementation-test-strategy-amendment.md`

---

## 1. Purpose

This amendment defines tests for the concrete implementation of the WorkflowService Unit of Work.

It complements:

- `docs/05-quality/workflow-service-test-strategy.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/workflow-service-unit-of-work-implementation-interface-amendment.md`

It does not replace existing lifecycle persistence, idempotency, recovery, or Outbox tests.

## 2. Test Objectives

Verify that:

1. One effective lifecycle operation uses one local transaction.
2. All participating repositories share the same transaction.
3. Required records commit atomically.
4. Known failures do not leave partial committed state.
5. Commit uncertainty is preserved.
6. Repositories cannot independently commit.
7. EventPublisher participates in the producer transaction.
8. Context-manager behavior is deterministic.
9. Concurrency guarantees remain effective.
10. Recovery does not duplicate an operation already committed.

## 3. Test Environment

Provide:

- A real SQLite test database.
- The concrete WorkflowUnitOfWork implementation.
- All participating repository adapters.
- A controllable EventPublisher and Outbox implementation.
- Transaction fault-injection capabilities.
- A controllable clock.
- Concurrent operation test workers.
- Persistence inspection utilities.
- Recovery test fixtures.

Tests should use a temporary isolated database per test or test group.

Mock-only tests are insufficient to establish SQLite transaction atomicity.

## 4. Unit of Work Lifecycle Tests

### 4.1 Transaction Initialization

Verify that:

- Entering the Unit of Work establishes one transaction scope.
- Participating repositories receive the same transaction context.
- The transaction belongs to the correct WorkflowService operation.
- A second independent transaction is not created for the same operation.

### 4.2 Successful Commit

Perform a lifecycle operation and verify:

- `commit()` completes successfully.
- All participating records become visible.
- The Unit of Work releases its transaction resources.
- The operation returns its confirmed result.

### 4.3 Confirmed Rollback

Inject a known failure before commit.

Verify:

- The transaction is rolled back.
- No partial lifecycle state is committed.
- No partial history record is committed.
- No successful operation outcome is committed.
- No mandatory Outbox intent is committed.
- Previously committed history remains unchanged.

### 4.4 Unit of Work Reuse

After commit or rollback, attempt to reuse the Unit of Work.

Verify that the implementation rejects reuse and does not create an unintended second transaction.

## 5. Repository Transaction Participation Tests

Verify that every participating repository uses the same transaction.

Test repositories for:

- Lifecycle state.
- Lifecycle history.
- Lifecycle operation records.
- Policy assignment.
- Evidence references.
- Blocker records.
- Event Log and Outbox intent.

Verify that:

- No participating repository commits independently.
- No participating repository rolls back independently.
- No repository writes outside the active transaction.
- Repository transaction handles do not escape their valid scope.

## 6. Atomicity Tests

### 6.1 Successful Lifecycle Operation

Verify consistent commit of all applicable records:

- Lifecycle state.
- Lifecycle version.
- History.
- Operation outcome.
- Policy assignment changes.
- Evidence references.
- Blocker changes.
- Event records.
- Outbox intent.

### 6.2 Failure During Persistence

Inject a failure at each participating repository write.

Verify that the complete transaction is rolled back when non-commit is established.

No subset of the required changes may remain committed.

### 6.3 History Persistence Failure

Inject a failure while appending the required history record.

Verify that the lifecycle state does not commit without the corresponding history.

### 6.4 Operation Record Failure

Inject a failure while persisting the operation outcome.

Verify that the transaction does not report a successful lifecycle operation without its required operation record.

### 6.5 Outbox Persistence Failure

Inject failure while recording mandatory event and Outbox intent.

Verify that the corresponding lifecycle operation does not commit without the required publication intent.

## 7. Commit Outcome Tests

### 7.1 Confirmed Commit

Verify that a successful commit is reported only after the persistence mechanism confirms it.

### 7.2 Confirmed Non-Commit

Inject a failure for which the database establishes that the transaction did not commit.

Verify that:

- The operation is not reported as successful.
- Rollback is applied when appropriate.
- The existing operation outcome semantics are preserved.

### 7.3 Unknown Commit Outcome

Simulate interruption or loss of confirmation after the commit may have occurred.

Verify that:

- The operation is classified as `UNKNOWN`.
- The implementation does not assume rollback.
- The implementation does not return a fabricated successful result.
- The original operation identity is preserved.
- Recovery is required before retry.

### 7.4 Commit Followed by Response Failure

Commit successfully and interrupt result delivery.

Verify that recovery identifies the committed operation and returns or reconstructs its recorded result without applying it again.

## 8. Context Manager Tests

Verify:

- `__enter__` establishes the transaction.
- Explicit commit works as expected.
- Exceptions before commit trigger rollback when non-commit is established.
- `__exit__` does not silently commit.
- `__exit__` does not suppress transaction uncertainty.
- Cleanup after successful commit does not roll back committed data.
- Cleanup does not change the recorded operation outcome.

## 9. Nested Transaction and Savepoint Tests

Verify that:

- Independent nested Unit of Work instances are not allowed for one effective operation.
- Participating application services reuse the existing transaction context.
- Savepoints, if implemented, do not permit partial commit of the effective lifecycle operation.
- A savepoint rollback does not erase previously committed information.

## 10. Concurrency Tests

Run concurrent lifecycle operations using the same expected lifecycle version.

Verify that:

- Only a valid operation can commit against the expected version.
- Conflicting operations do not both commit incompatible state.
- Known concurrency conflicts remain distinguishable from persistence uncertainty.
- No lifecycle version is incremented by a confirmed rejected operation.
- A stale operation cannot silently overwrite newer state.

## 11. Outbox Integration Tests

Verify that:

- EventPublisher records event and Outbox intent in the active transaction.
- EventPublisher does not commit the transaction.
- A rolled-back lifecycle operation leaves no corresponding committed Outbox intent.
- A committed lifecycle operation retains its mandatory Outbox intent.
- Publication after commit is independent of the producer transaction.
- Publication failure does not undo committed lifecycle state.
- Retrying publication does not create a duplicate event identity.

## 12. External Transaction Boundary Tests

Verify that the WorkflowUnitOfWork does not attempt to include:

- ProjectService.
- TaskService.
- ApprovalService.
- ArtifactRepository.
- External LLM providers.
- Agent executions.
- Event consumer processing.

Inject failures in external operations before or after the local transaction.

Verify that local transaction outcomes are not falsely described as globally atomic.

## 13. Recovery Tests

Test interruption:

- Before transaction creation.
- During repository writes.
- Immediately before commit.
- During commit.
- After commit but before response delivery.
- After commit but before Outbox publication.

Verify that recovery:

- Inspects authoritative persisted state.
- Preserves the original operation identity.
- Distinguishes committed and non-committed outcomes.
- Preserves `UNKNOWN` while evidence is insufficient.
- Does not blindly repeat an operation.
- Does not fabricate missing history or operation records.

## 14. Resource Management Tests

Verify that:

- Database resources are released after confirmed commit.
- Database resources are released after confirmed rollback.
- Unresolved transactions are not incorrectly returned as available.
- Transaction handles cannot be reused after completion.
- Failure during cleanup is reported without altering an established commit outcome.
- No transaction leaks between independent requests.

## 15. Security Tests

Verify that:

- The Unit of Work is not exposed through public WorkflowService operations.
- Agents cannot obtain transaction handles.
- WorkflowCoordinator cannot directly control database transactions.
- Repository internals are not exposed to external callers.
- Transaction diagnostics do not expose credentials or secret values.

## 16. Regression Requirements

Existing tests must continue to pass for:

- Lifecycle transition rules.
- Lifecycle version concurrency.
- History immutability.
- Operation idempotency.
- Policy migration.
- Evidence consistency.
- Blocker reconciliation.
- Lifecycle corrections.
- Recovery.
- Transactional Outbox integration.
- Authorization.

No changes to WP-01 through WP-17 are introduced.

## 17. Acceptance Criteria

The implementation is acceptable when:

1. One effective operation uses one local transaction.
2. All required repository writes participate in that transaction.
3. Known failures cannot leave partial committed state.
4. Unknown commit outcomes remain explicit.
5. Event and Outbox intent are transactionally consistent.
6. Repository adapters cannot independently commit.
7. Concurrency conflicts remain distinguishable from uncertain outcomes.
8. Recovery does not duplicate committed operations.
9. External component operations remain outside the transaction.
10. Existing public interfaces remain compatible.

This document defines a test strategy. It does not assert that implementation tests have been executed or passed.
