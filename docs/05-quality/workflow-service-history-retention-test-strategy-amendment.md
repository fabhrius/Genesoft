
# WorkflowService History Retention Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-history-retention-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-service-history-retention-test-strategy-amendment.md`

---

## 1. Purpose

This amendment defines tests for lifecycle history preservation, immutability, retrieval, and retention behavior.

It complements:

- `docs/05-quality/workflow-service-test-strategy.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/workflow-service-history-retention-interface-amendment.md`

It does not replace existing lifecycle history, persistence, recovery, or authorization tests.

## 2. Test Objectives

The tests must verify that:

1. Lifecycle history remains immutable.
2. The MVP does not automatically delete or expire history.
3. Completed and cancelled projects retain history.
4. Corrections and policy migrations append records.
5. History queries remain read-only and deterministic.
6. Historical references remain traceable.
7. Lifecycle transaction consistency is preserved.
8. Storage growth does not trigger silent deletion.
9. Event processing does not delete lifecycle history.
10. Unauthorized callers cannot modify retention behavior.

## 3. Test Environment

The test environment should provide:

- A WorkflowService application instance.
- A LifecycleRepository test implementation.
- A LifecycleHistoryRepository test implementation.
- A LifecycleOperationRepository test implementation.
- A transactional persistence test environment.
- A controllable EventPublisher and Outbox test implementation.
- A controllable clock for timestamp and query-boundary tests.
- Test fixtures for lifecycle policies and policy assignments.
- Test fixtures for evidence and authorization references.
- Fault injection for persistence failures and interrupted operations.

Tests must be deterministic and must not depend on elapsed wall-clock time.

## 4. History Immutability Tests

### 4.1 Append-Only Behavior

Verify that:

- A successful lifecycle transition appends a new history record.
- A later transition does not modify an earlier record.
- A later lifecycle version does not replace earlier records.
- The original record content remains unchanged after subsequent operations.

### 4.2 Correction Behavior

Perform an authorized lifecycle correction and verify:

- The original history record remains unchanged.
- A new correction record is appended.
- The correction identifies the relevant operation.
- The actor and authorization references are preserved.
- The reason is recorded.
- The relationship with the original lifecycle information remains traceable.

### 4.3 Policy Migration Behavior

Perform an authorized policy migration and verify:

- The previous policy assignment remains historically traceable.
- The new policy assignment is recorded.
- A new history record is appended.
- Existing records are not rewritten to reference the new policy.

### 4.4 Unauthorized Mutation Attempts

Verify that ordinary application operations cannot:

- Update an existing history record.
- Delete an existing history record.
- Replace a record with a corrected version.
- Modify its actor or authorization references.
- Change its recorded timestamp.

The repository must not expose ordinary application-level mutation or deletion operations.

## 5. MVP Retention Tests

### 5.1 No Automatic Expiration

Using a controllable clock, create lifecycle history records and advance time beyond arbitrary test intervals.

Verify that all records remain available.

The test must not assume a configured TTL because the MVP does not define one.

### 5.2 Project Completion

Complete a project and verify that its complete lifecycle history remains available.

### 5.3 Project Cancellation

Cancel a project and verify that its complete lifecycle history remains available.

### 5.4 Policy Retirement

Retire or supersede a lifecycle policy and verify that historical records referencing that policy remain unchanged and retrievable.

### 5.5 Evidence Changes

Create a new artifact or evidence version and verify that older lifecycle history remains available with its original references.

### 5.6 No Implicit Cleanup

Verify that:

- Successful event publication does not delete lifecycle history.
- Successful event consumption does not delete lifecycle history.
- Operation completion does not delete required lifecycle history.
- Lifecycle version advancement does not delete older records.
- Application startup does not perform automatic history cleanup.

## 6. Query and Pagination Tests

### 6.1 Deterministic Ordering

Create multiple records with equal timestamps and different history record identifiers.

Verify deterministic ordering using:

1. `recorded_at`
2. `history_record_id`

### 6.2 Pagination Completeness

Create more records than the configured page size.

Retrieve all pages and verify:

- Every eligible record is returned.
- No record is duplicated.
- No record is skipped.
- The sequence remains deterministic.
- The final page has no next cursor.

### 6.3 Filtering

Verify existing query filters:

- Project identifier.
- Lifecycle dimension.
- Lower timestamp boundary.
- Upper timestamp boundary.

Verify that filtering does not modify or delete records.

### 6.4 Read-Only Semantics

Execute repeated history queries and verify:

- Lifecycle state does not change.
- Lifecycle version does not change.
- No new transition history is created.
- No operation is created as a side effect.
- Existing records remain unchanged.

### 6.5 Empty Result Versus Failure

Verify that an empty result means no matching records exist.

A history-store failure or integrity failure must not be represented as an empty result.

## 7. Historical Reference Tests

Verify that history records preserve their original:

- Operation identifier.
- Policy reference.
- Evidence snapshot reference.
- Authorization decision reference.
- Correction operation identifier.
- Policy migration operation identifier.
- Correlation identifier.
- Causation identifier.

Change or remove the availability of a referenced object in its owning component's test environment.

Verify that WorkflowService does not rewrite the historical reference.

Unavailable referenced information must not be silently replaced with a current value.

## 8. Transaction Consistency Tests

### 8.1 Successful Transition

Verify that the applicable transaction consistently persists:

- New lifecycle state.
- New history record.
- Operation outcome.
- Required Outbox intent.

### 8.2 Persistence Failure

Inject failures during lifecycle transition persistence.

Verify that a failed transaction does not leave a partially committed history record.

### 8.3 History Append Failure

Inject a failure when appending the required history record.

Verify that the lifecycle transition does not commit without its required history.

### 8.4 Outbox Failure

Inject an Outbox persistence failure.

Verify that lifecycle state and history are not left in a state that violates the existing transactional consistency contract.

### 8.5 Recovery

Restart WorkflowService after an interrupted transaction.

Verify that recovery preserves committed history and does not fabricate or delete records.

## 9. Storage Growth and Capacity Tests

Verify that:

- History record counts can be measured.
- Storage consumption can be monitored.
- Query performance can be measured across increasing history volumes.
- Configured operational capacity thresholds can be detected.
- Capacity warnings do not trigger automatic history deletion.
- Storage pressure does not silently change retention behavior.

Performance thresholds must be established through implementation benchmarks and deployment requirements, not invented in this test strategy.

## 10. Security Tests

Verify that:

- Unauthorized users cannot retrieve protected project history.
- Agents cannot modify or delete history.
- Project identifiers alone do not grant history access.
- Correlation identifiers do not grant access.
- Idempotency keys do not grant access.
- Retention configuration cannot be changed through an ordinary project operation.
- Diagnostic output does not expose secrets or protected information stored elsewhere.

## 11. Cross-Component Retention Boundary Tests

Verify that WorkflowService:

- Does not delete ProjectService records.
- Does not delete TaskService history.
- Does not delete ApprovalService history.
- Does not delete ArtifactRepository versions.
- Does not delete Event Log records.
- Does not assume ownership of referenced records.

Verify that WorkflowService lifecycle history remains available independently of Event Log retention and consumer processing state.

The Event Infrastructure test suite must continue to enforce its own no-automatic-deletion MVP rule.

## 12. Recovery and Integrity Tests

Inject or simulate:

- Missing history records.
- Inconsistent lifecycle version relationships.
- Invalid historical references.
- Unavailable history storage.
- Persistence corruption.

Verify that:

- Integrity problems are reported explicitly.
- Missing records are not fabricated from events or logs.
- Recovery does not overwrite existing history.
- Uncertainty remains explicit.
- Ordinary lifecycle progression is prevented when required integrity cannot be established.

## 13. Regression Requirements

The amendment must not weaken existing tests for:

- Lifecycle history immutability.
- Lifecycle transition consistency.
- Operation idempotency.
- Lifecycle corrections.
- Policy migrations.
- Evidence consistency.
- Blocker reconciliation.
- Lifecycle recovery.
- Event Log and Outbox consistency.
- Authorization and project admission.

No changes to WP-01 through WP-17 are introduced.

## 14. Acceptance Criteria

The implementation is acceptable when:

1. Lifecycle history remains immutable.
2. The MVP has no automatic expiration or deletion.
3. Completed and cancelled projects retain their history.
4. Corrections and migrations append new records.
5. Query ordering and pagination are deterministic.
6. History retrieval remains read-only.
7. Transaction failures cannot leave inconsistent committed history.
8. Historical references remain unchanged.
9. Capacity warnings do not trigger silent deletion.
10. WorkflowService does not modify records owned by other components.
11. Existing Event Infrastructure retention guarantees remain intact.

This document defines a test strategy. It does not assert that implementation tests have been executed or passed.
