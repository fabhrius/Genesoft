# WorkspaceManager — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workspace-manager-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for `WorkspaceManager`.

It establishes the quality objectives, test levels, test scenarios, test fixtures, failure injection requirements and acceptance criteria needed to verify that the component satisfies its architectural and public interface contracts.

The strategy is based on:

- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`

It also considers the integration boundaries defined by:

- `ExecutionController`
- `ResourceManager`
- `ProjectService`
- `TaskService`
- `ArtifactRepository`
- `GitService`
- `EventPublisher`
- `Transactional Outbox`

The primary objective is to verify that workspace creation, execution access, finalization, retention, cleanup and recovery preserve workspace isolation and data safety under both normal and abnormal conditions.

This strategy is intended to guide implementation and subsequent test development. It does not prescribe a specific testing framework or internal module organization.

## 2. Quality Objectives

The test strategy must establish evidence for the following quality objectives.

### 2.1 Functional correctness

Verify that all public operations behave according to their contracts:

- `create_workspace`
- `get_workspace`
- `list_workspaces`
- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`
- `update_retention`
- `cleanup`

### 2.2 Workspace isolation

Verify that:

- Each workspace has an independent managed storage boundary.
- One workspace cannot access another workspace's contents through its access reference.
- Execution access is scoped to the intended workspace and execution.
- Physical filesystem operations cannot escape the managed workspace boundary.
- Concurrent executions cannot modify the same workspace.

### 2.3 Lifecycle integrity

Verify that workspace state transitions are valid and persisted consistently.

In particular:

- A workspace is not available before creation is confirmed.
- An execution cannot use a workspace before preparation is confirmed.
- A workspace cannot be reused before finalization is safely completed.
- An uncertain execution keeps the workspace unavailable.
- Cleanup does not make a workspace `CLEANED` before physical deletion is confirmed.

### 2.4 Execution safety

Verify that:

- Execution ownership is exclusive.
- Preparation is idempotent.
- Finalization requires trusted termination evidence.
- Timeout and unknown execution outcomes do not permit finalization.
- Access references are invalidated after successful finalization.
- Failed or uncertain finalization does not make the workspace available.

### 2.5 Data safety

Verify that cleanup never removes:

- Files outside the managed workspace.
- Another workspace's files.
- Shared project resources.
- Persisted artifacts.
- Workspaces protected by retention.
- Workspaces associated with unresolved executions.

### 2.6 Persistence and recovery

Verify that:

- Workspace metadata survives process restarts.
- Filesystem and SQLite inconsistencies are detected.
- Interrupted operations can be reconciled.
- Unknown outcomes remain distinguishable from known failures.
- Recovery is idempotent.
- Recovery does not delete data without verified ownership.

### 2.7 Contract and integration correctness

Verify that:

- Public contracts preserve their defined semantics.
- Internal infrastructure dependencies are accessed through abstractions.
- WorkspaceManager does not duplicate responsibilities owned by other components.
- Domain events are persisted through the existing Transactional Outbox mechanism.

## 3. Testing Principles

### 3.1 Test observable contracts

Tests should primarily verify public behavior, persisted state and observable infrastructure effects.

They should not depend unnecessarily on private method names, internal class arrangements or implementation-specific algorithms.

Internal component tests are appropriate when they verify a specific responsibility or important safety invariant.

### 3.2 Isolation is a mandatory invariant

Isolation tests are not limited to security testing.

Every operation that creates, accesses, modifies or removes physical workspace storage must preserve the managed storage boundary.

A test passing functional assertions is insufficient if it does not also establish that unrelated storage remains untouched.

### 3.3 Unknown is not failure

Tests must distinguish:

- Confirmed success.
- Confirmed failure.
- Pending operations.
- Unknown outcomes.

An unknown outcome must never be converted into success or treated as permission to repeat a destructive operation.

### 3.4 Verify both logical and physical state

WorkspaceManager manages two different forms of state:

1. Logical state persisted in SQLite.
2. Physical workspace state managed by the storage adapter.

Tests must verify consistency between both.

A valid database record does not prove that physical storage exists or is accessible.

Likewise, a physical directory does not prove that a valid workspace exists.

### 3.5 Prefer deterministic failure injection

Infrastructure failures should be simulated through controlled adapters and fault-injection fixtures.

Tests must not depend on unpredictable operating-system failures, timing assumptions or external services.

### 3.6 Verify negative behavior

For critical safety requirements, tests must verify not only what the component does, but also what it must never do.

Examples:

- No process is started by WorkspaceManager.
- No workspace is deleted while execution termination is uncertain.
- No second execution acquires an occupied workspace.
- No filesystem path escapes the managed boundary.
- No source revision is silently substituted.

## 4. Test Levels

The strategy defines six complementary test levels.

| Level | Purpose |
|---|---|
| Unit tests | Verify domain rules and internal services |
| Contract tests | Verify public interfaces, types and result semantics |
| Integration tests | Verify SQLite, filesystem, adapters and Outbox |
| Security and isolation tests | Verify access boundaries and safe filesystem behavior |
| Recovery and fault-injection tests | Verify interruption handling and uncertain outcomes |
| End-to-end tests | Verify complete workspace lifecycle scenarios |

Each level has a distinct purpose. Passing one level does not replace the others.

## 5. Unit Test Strategy

Unit tests verify business rules and internal service behavior without requiring a real database, filesystem or external component.

Dependencies should be replaced by deterministic fakes or mocks.

### 5.1 WorkspaceCreationService

Verify:

1. A valid request creates a workspace with a unique logical identity.
2. Project association is mandatory.
3. A `TASK` workspace requires a task identifier.
4. A `PROJECT` workspace does not accept a task identifier.
5. Workspace purpose cannot be changed after creation.
6. A valid source reference is preserved exactly.
7. An empty workspace is created only when permitted by the configured policy.
8. A missing project is rejected through the appropriate dependency.
9. An invalid task association is rejected.
10. A failed storage creation does not produce a usable workspace.
11. A failed source initialization does not produce a `READY` workspace.
12. A partially created workspace is represented by an appropriate failure or uncertain state.
13. A repeated equivalent request returns the existing operation outcome.
14. Reusing an idempotency key with different request content produces an idempotency conflict.
15. Creation does not silently substitute an unavailable source revision.

### 5.2 WorkspaceLifecycleService

Verify:

1. Only valid lifecycle transitions are accepted.
2. A workspace in `READY` can be prepared for execution.
3. A workspace in `IN_USE` cannot be assigned to another execution.
4. Repeated preparation for the same execution is idempotent.
5. Preparation for a different execution is rejected.
6. Preparation validates project and task associations.
7. Preparation does not start an execution.
8. Successful preparation records the active execution.
9. Successful preparation returns a controlled access descriptor.
10. Failed preparation does not expose usable access.
11. Pending preparation does not expose usable access.
12. Unknown preparation does not permit execution startup.
13. Finalization requires the matching execution association.
14. Finalization rejects evidence that cannot be trusted or verified.
15. Successful finalization releases the execution association.
16. Failed finalization does not make the workspace available.
17. Uncertain execution reporting changes the workspace to `UNKNOWN`.
18. An unknown workspace cannot be prepared for another execution.
19. An unknown workspace cannot be finalized without valid termination evidence.
20. An unknown workspace cannot be cleaned up automatically.

### 5.3 WorkspaceIsolationService

Verify:

1. A storage reference belongs to the expected workspace.
2. Access references are scoped to the correct execution.
3. Access references cannot be reused for another workspace.
4. Access references cannot be reused for another execution.
5. Requested access mode is preserved.
6. Unsupported access modes are rejected.
7. Invalid storage references are rejected.
8. Workspace storage cannot resolve outside the managed root.
9. Another workspace's storage cannot be reached through a modified reference.
10. A revoked access reference is rejected.
11. An access reference associated with an uncertain execution remains restricted according to the recovery policy.

### 5.4 WorkspaceCleanupService

Verify:

1. Only eligible workspaces can be cleaned up.
2. `IN_USE` workspaces cannot be cleaned up.
3. `UNKNOWN` workspaces cannot be cleaned up.
4. Retained workspaces cannot be cleaned up.
5. A workspace with unresolved execution associations cannot be cleaned up.
6. A stale expected version is rejected.
7. Successful deletion changes the workspace to `CLEANED`.
8. Known deletion failure is represented as `FAILED` or the appropriate documented failure outcome.
9. An uncertain deletion outcome is represented as `UNKNOWN`.
10. Repeated cleanup does not cause unsafe repeated deletion.
11. Cleanup cannot affect another workspace.
12. Cleanup does not delete persisted artifacts.
13. Cleanup does not modify shared project resources.
14. A cleaned workspace remains queryable as a historical record.
15. A cleaned workspace cannot be prepared for execution.

### 5.5 Retention rules

Verify:

1. `DEFAULT` is accepted without a retention reason.
2. `CLEANUP_ELIGIBLE` is accepted without a retention reason.
3. `RETAIN` requires a non-empty reason.
4. Invalid retention values are rejected.
5. An effective policy change increments workspace version.
6. A stale version produces a concurrency conflict.
7. An equivalent repeated request is idempotent.
8. Changing retention does not delete workspace contents.
9. `CLEANUP_ELIGIBLE` does not automatically initiate deletion.
10. Retention policy cannot override execution safety conditions.

### 5.6 WorkspaceRecoveryService

Verify:

1. Transitional workspaces are identified.
2. Existing physical storage is inspected through the storage adapter.
3. Missing physical storage is detected.
4. Orphaned physical directories are detected.
5. Execution associations are reconciled through ExecutionController.
6. An active execution prevents workspace reuse.
7. An uncertain execution prevents workspace reuse.
8. Confirmed termination permits the appropriate reconciliation.
9. Insufficient evidence preserves `UNKNOWN`.
10. Recovery does not start, stop or restart processes.
11. Recovery does not delete storage without verified ownership.
12. Repeated recovery does not duplicate lifecycle effects.
13. Recovery results preserve operation and correlation references.

## 6. Contract Test Strategy

Contract tests verify that public requests, snapshots, results and methods conform to the approved interface.

### 6.1 Domain type validation

Test every public enum and data contract.

Verify:

- Required fields.
- Optional fields.
- Type validation.
- Identifier validation.
- Timestamp timezone requirements.
- Deep immutability.
- Valid status combinations.
- Valid workspace purpose and task association combinations.
- Version constraints.
- Opaque storage and access references.

A frozen dataclass containing a mutable dictionary must not be accepted as deeply immutable without normalization.

### 6.2 WorkspaceSnapshot consistency

Test the following invariants:

| Condition | Expected result |
|---|---|
| `TASK` without `task_id` | Rejected |
| `PROJECT` with `task_id` | Rejected |
| `IN_USE` without active execution | Rejected |
| `READY` with active execution | Rejected |
| `UNKNOWN` with unresolved execution | Accepted |
| `CLEANED` with usable storage access | Rejected |
| `RETAIN` without reason | Rejected |
| Non-positive workspace version | Rejected |

### 6.3 Operation result consistency

For each operation result, verify the relationship between:

- `status`
- `workspace`
- `access`, when applicable
- `error`
- `operation_id`

In particular:

- `COMPLETED` creation requires a `READY` workspace.
- `COMPLETED` preparation requires an `IN_USE` workspace and valid access.
- `PENDING` preparation must not expose usable access.
- `COMPLETED` finalization must not retain active execution ownership.
- `COMPLETED` uncertainty reporting must preserve the execution association and `UNKNOWN` state.
- `COMPLETED` cleanup requires a `CLEANED` workspace.
- `UNKNOWN` must never be interpreted as successful completion.

### 6.4 Public interface completeness

Verify that the public `WorkspaceManager` exposes exactly the intended application operations:

- `create_workspace`
- `get_workspace`
- `list_workspaces`
- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`
- `update_retention`
- `cleanup`

Verify that internal repositories, physical paths, Docker objects and infrastructure adapter details are not exposed through the public contract.

### 6.5 ExecutionControllerPort compatibility

Verify that `WorkspaceManagerPort` exposes:

- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`

Verify request and result compatibility with the approved WorkspaceManager contracts.

The integration must not require ExecutionController to access workspace creation, retention administration or cleanup operations through its narrow dependency.

The corresponding ExecutionController specification must be aligned with this approved interface before implementation integration is considered complete.

## 7. Integration Test Strategy

Integration tests use real SQLite persistence and a controlled filesystem implementation.

External components should normally be represented by contract-compatible test doubles.

### 7.1 SQLite persistence

Verify:

1. Workspace creation persists all required metadata.
2. Workspace queries return the persisted snapshot.
3. Workspace updates preserve version semantics.
4. Optimistic concurrency rejects stale updates.
5. Concurrent preparation attempts cannot acquire the same workspace.
6. Operation records survive process restart.
7. Idempotency keys remain unique within their defined scope.
8. Repeated requests retrieve the original operation outcome.
9. Idempotency conflicts are persisted or reported consistently.
10. Historical cleaned workspace records remain queryable.
11. Correlation and causation references are preserved.
12. Persisted timestamps are timezone-aware and normalized to UTC.

### 7.2 Filesystem storage adapter

Use a dedicated temporary root directory for integration tests.

Verify:

1. Workspace creation produces storage inside the configured root.
2. Different workspaces have independent storage.
3. Storage references resolve only through the adapter.
4. Workspace contents survive adapter reconstruction when appropriate.
5. Inspection reports missing or invalid storage.
6. Deletion removes only the intended workspace.
7. Deletion does not affect sibling workspaces.
8. Repeated deletion is handled according to operation idempotency.
9. Storage failures are propagated using the established error contract.
10. Physical storage is not exposed through public snapshots as an unrestricted host path.

Tests must use temporary directories and must never operate on real user project directories.

### 7.3 Transactional Outbox

Verify that lifecycle changes and their corresponding events are persisted consistently.

Test at least:

- `WORKSPACE_CREATED`
- `WORKSPACE_CREATION_FAILED`
- `WORKSPACE_PREPARED`
- `WORKSPACE_EXECUTION_FINALIZED`
- `WORKSPACE_EXECUTION_UNKNOWN`
- `WORKSPACE_CLEANUP_REQUESTED`
- `WORKSPACE_CLEANED`
- `WORKSPACE_CLEANUP_FAILED`
- `WORKSPACE_STATE_UNKNOWN`
- `WORKSPACE_RECOVERY_REQUIRED`
- `WORKSPACE_RECOVERY_COMPLETED`
- `WORKSPACE_RETENTION_CHANGED`

Verify:

1. Workspace state and applicable Outbox event are committed atomically.
2. A failed database transaction does not leave a published event without the corresponding state change.
3. An event publication failure does not lose the persisted Outbox record.
4. Reprocessing does not duplicate logical effects.
5. Event payloads preserve workspace, project, task, execution, operation and correlation references where applicable.
6. Events do not expose filesystem paths, secrets or credentials.
7. Event schemas follow the platform's established versioning conventions.

WorkspaceManager must reuse the platform EventPublisher and Outbox infrastructure.

### 7.4 Source initialization integration

Use a test implementation of `WorkspaceSourceProvider`.

Verify:

1. The requested source reference is passed unchanged.
2. The exact revision is requested.
3. An unavailable revision produces a known failure.
4. A source provider cannot silently substitute a different revision.
5. Credentials are not included in operation results or logs.
6. Source initialization failure does not produce a usable `READY` workspace.
7. A successful initialization produces the expected workspace contents.

Git-specific behavior should be tested through the GitService integration tests and a smaller set of WorkspaceManager integration tests.

WorkspaceManager must not execute Git commands independently.

## 8. Security and Isolation Test Strategy

Security and isolation tests are mandatory for MVP acceptance.

### 8.1 Path traversal

Test attempts to access or delete paths containing:

- Parent-directory traversal segments.
- Absolute paths.
- Encoded traversal sequences.
- Unexpected path separators.
- Invalid or manipulated storage references.
- References containing unexpected filesystem components.

Expected behavior:

- The operation is rejected.
- No external file is modified or deleted.
- A structured error is produced.
- Sensitive host path information is not exposed to the caller.

### 8.2 Symbolic links

Create controlled symbolic-link fixtures.

Test:

1. A link inside a workspace pointing outside the managed root.
2. A link targeting another workspace.
3. A link targeting shared project resources.
4. A link whose target changes between inspection and deletion.
5. Nested symbolic links.
6. Dangling symbolic links.

Verify that the storage adapter and isolation boundary cannot follow a link to delete or expose content outside the authorized workspace.

Where the operating system does not support a particular symbolic-link operation, the test must be explicitly marked as platform-dependent rather than silently omitted.

### 8.3 Cross-workspace access

Create at least two independent workspaces.

Verify:

- Workspace A cannot obtain usable access to workspace B through A's access reference.
- Execution A cannot use an access reference issued to execution B.
- Revoking one access reference does not revoke unrelated valid references.
- Cleanup of A does not modify B.
- Identifiers cannot be manipulated to derive another workspace's physical location.

### 8.4 Access modes

Verify:

1. `READ_ONLY` execution access cannot modify workspace content.
2. `READ_WRITE` access permits only the intended workspace modifications.
3. Access mode is enforced by the trusted infrastructure adapter, not merely recorded in metadata.
4. Unsupported modes are rejected.
5. Access is invalidated after successful finalization.
6. An access reference cannot be used after it has been revoked.
7. A stale reference cannot silently become valid for a new execution.

### 8.5 Information exposure

Verify that:

- Public snapshots do not expose physical host paths.
- Operation errors do not disclose secrets.
- Events do not contain credentials.
- Diagnostic output does not expose unrestricted filesystem information.
- Logs contain correlation and operation references without sensitive workspace content.

### 8.6 Cleanup containment

Use a temporary directory tree containing:

- A managed workspace.
- A second workspace.
- A shared project directory.
- An unrelated sentinel file.

After cleanup, verify that only the intended managed workspace storage has been removed.

The sentinel file and all unrelated content must remain unchanged.

## 9. Concurrency and Idempotency Test Strategy

### 9.1 Concurrent preparation

Run simultaneous preparation requests against the same workspace.

Scenarios:

1. Two requests for different executions.
2. Two equivalent requests for the same execution.
3. Requests with different idempotency keys for the same execution.
4. Requests using different access modes.
5. Preparation racing with cleanup.
6. Preparation racing with a retention update.

Expected behavior:

- At most one execution acquires exclusive ownership.
- Equivalent repeated requests resolve to the same logical operation.
- Conflicting requests are rejected.
- No invalid intermediate state is exposed.
- Workspace version and operation history remain consistent.

### 9.2 Concurrent finalization

Run simultaneous finalization requests for:

- The same execution and same idempotency key.
- The same execution and different idempotency keys.
- Different executions.
- A stale workspace version where applicable.

Verify that:

- Execution ownership is released only once.
- Access revocation is safe and idempotent.
- A completed finalization cannot be applied to another execution.
- Conflicting finalization does not make the workspace available prematurely.

### 9.3 Idempotency matrix

For each mutating operation, test:

| Scenario | Expected behavior |
|---|---|
| First valid request | Operation is created |
| Equivalent request with same key | Existing outcome is returned |
| Same key with different content | Idempotency conflict |
| Same key after confirmed completion | No duplicate effect |
| Same key after known failure | Original operation outcome is preserved according to contract |
| Same key after unknown outcome | Original operation is reconciled |
| Different key for a conflicting operation | Domain preconditions still apply |

Apply this matrix to:

- `create_workspace`
- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`
- `update_retention`
- `cleanup`

### 9.4 Optimistic concurrency

Verify that:

1. An update using the current workspace version succeeds.
2. An update using a stale version is rejected.
3. Two concurrent updates cannot both overwrite the same version silently.
4. A failed update does not partially modify workspace metadata.
5. Version increments occur only for effective changes according to the contract.
6. Operation and Outbox records remain consistent after conflicts.

## 10. Recovery and Fault-Injection Test Strategy

Recovery tests are among the most important tests for WorkspaceManager because logical persistence and physical filesystem operations cannot participate in one atomic transaction.

### 10.1 Creation interruption

Inject failures at these points:

1. Before physical storage creation.
2. During physical storage creation.
3. After storage creation but before metadata persistence.
4. After metadata persistence but before source initialization.
5. During source initialization.
6. After source initialization but before final operation confirmation.
7. After operation confirmation but before event publication.

Verify:

- Partial storage is not treated as a valid available workspace.
- Persisted operation identity is preserved.
- Recovery identifies inconsistent states.
- Repeated recovery does not create duplicate workspaces.
- Orphaned directories are not deleted without verified ownership.

### 10.2 Preparation interruption

Inject failures:

1. Before exclusive ownership is acquired.
2. After ownership is acquired but before access reference creation.
3. After access reference creation but before persistence.
4. After persistence but before returning the result.
5. During access reference validation.
6. During infrastructure adapter preparation.

Verify:

- No execution starts with an unconfirmed preparation.
- A pending or unknown result does not expose usable access.
- Recovery can establish whether ownership was acquired.
- Conflicting executions cannot acquire the workspace during reconciliation.
- Access references created by an interrupted operation are handled safely.

### 10.3 Execution uncertainty

Simulate ExecutionController reporting:

- Confirmed successful termination.
- Confirmed failed termination outcome with process stopped.
- Timeout without termination evidence.
- Unknown execution state.
- Infrastructure unavailable during reconciliation.

Verify:

1. Confirmed termination with valid evidence permits finalization.
2. Timeout alone does not permit finalization.
3. Unknown execution outcome produces or preserves workspace `UNKNOWN`.
4. The active execution association is preserved while uncertainty remains.
5. New executions cannot acquire the workspace.
6. Cleanup cannot proceed.
7. Recovery does not infer termination from an ambiguous execution status.

### 10.4 Finalization interruption

Inject failures:

1. Before evidence validation.
2. During evidence verification.
3. After access revocation but before metadata update.
4. After metadata update but before operation confirmation.
5. During Outbox persistence.

Verify:

- Access is not accidentally restored.
- The workspace is not exposed as available before safe finalization.
- Recovery can reconcile the operation.
- A repeated request does not corrupt lifecycle state.
- Finalization preserves workspace contents.

### 10.5 Cleanup interruption

Inject failures:

1. Before cleanup begins.
2. After cleanup is accepted.
3. During physical deletion.
4. After physical deletion but before metadata update.
5. After metadata update but before operation confirmation.
6. During Outbox persistence.

Verify:

- Partial deletion is not reported as completed.
- Unknown deletion outcomes remain `UNKNOWN`.
- Reconciliation checks physical state and operation history.
- Repeated cleanup does not escape the workspace boundary.
- Missing storage alone is not treated as sufficient proof of successful cleanup.
- Unrelated files and workspaces remain intact.

### 10.6 Recovery consistency matrix

Test representative combinations of persisted and physical state.

| Persisted state | Physical state | Expected recovery behavior |
|---|---|---|
| `CREATING` | Storage absent | Reconcile incomplete creation |
| `CREATING` | Storage present | Verify ownership and initialization |
| `READY` | Storage present | Verify consistency and availability |
| `READY` | Storage absent | Mark inconsistent; do not permit execution |
| `IN_USE` | Execution confirmed active | Preserve ownership |
| `IN_USE` | Execution unknown | Preserve uncertainty |
| `IN_USE` | Execution confirmed terminated | Finalize only with valid evidence |
| `CLEANUP_PENDING` | Storage present | Continue safe cleanup when eligible |
| `CLEANUP_PENDING` | Storage absent | Verify operation history and ownership before reconciliation |
| `UNKNOWN` | State cannot be established | Preserve `UNKNOWN` |
| `CLEANED` | Managed storage absent | Confirm consistent terminal state |
| `CLEANED` | Managed storage present | Report inconsistency; do not silently accept |

### 10.7 Recovery idempotency

Run recovery repeatedly against identical conditions.

Verify:

- No duplicate logical operations.
- No repeated unsafe deletion.
- No repeated ownership acquisition.
- No unnecessary workspace version changes.
- No contradictory recovery events.
- Unknown conditions remain unknown until sufficient evidence is available.

## 11. End-to-End Test Scenarios

End-to-end tests verify complete workflows using the public WorkspaceManager interface and controlled infrastructure adapters.

### 11.1 Create and inspect workspace

1. Submit a valid creation request.
2. Verify creation completes.
3. Retrieve the workspace.
4. Verify its metadata and source reference.
5. Verify physical storage exists.
6. Verify storage is inside the managed root.
7. Verify the workspace is `READY`.

### 11.2 Execute using a workspace

1. Create a workspace.
2. Request preparation for an execution.
3. Verify exclusive ownership.
4. Verify a valid access descriptor is returned.
5. Simulate the execution infrastructure using that descriptor.
6. Confirm process termination through trusted evidence.
7. Request finalization.
8. Verify access revocation.
9. Verify workspace returns to `READY`.
10. Verify workspace contents are preserved.

The test must verify that WorkspaceManager does not start or terminate the process itself.

### 11.3 Reject concurrent execution

1. Create a workspace.
2. Prepare it for execution A.
3. Attempt preparation for execution B.
4. Verify execution B is rejected.
5. Verify execution A retains ownership.
6. Finalize execution A using valid evidence.
7. Prepare the workspace for execution B.
8. Verify successful acquisition after safe finalization.

### 11.4 Preserve uncertain execution

1. Create and prepare a workspace.
2. Report execution uncertainty.
3. Verify the workspace becomes `UNKNOWN`.
4. Attempt another preparation.
5. Attempt cleanup.
6. Verify both operations are rejected.
7. Reconcile the execution with the test ExecutionController adapter.
8. Supply valid termination evidence.
9. Complete safe finalization or the documented recovery transition.
10. Verify the workspace becomes available only after reconciliation.

### 11.5 Retain workspace results

1. Create a workspace.
2. Prepare and finalize an execution.
3. Change retention to `RETAIN`.
4. Verify the reason is recorded.
5. Attempt cleanup.
6. Verify cleanup is rejected.
7. Change retention to `CLEANUP_ELIGIBLE` using the current workspace version.
8. Request cleanup.
9. Verify physical deletion and terminal `CLEANED` state.

### 11.6 Recover after platform restart

1. Create a workspace.
2. Interrupt a lifecycle operation at a controlled failure point.
3. Reconstruct WorkspaceManager with the same persistent storage.
4. Execute recovery.
5. Verify the operation is reconciled.
6. Verify logical and physical state agree.
7. Verify no unrelated workspace was modified.
8. Execute recovery a second time.
9. Verify idempotent behavior.

### 11.7 Prevent unsafe cleanup

1. Create two workspaces.
2. Populate both with different sentinel files.
3. Add a sentinel file outside the managed workspace root.
4. Request cleanup for the first workspace.
5. Verify only its storage is removed.
6. Verify the second workspace remains intact.
7. Verify the external sentinel remains intact.
8. Verify the cleaned workspace remains queryable.

## 12. Cross-Component Integration Tests

These tests verify responsibility boundaries rather than reimplementing the test suites of other components.

### 12.1 ExecutionController

Verify:

- ExecutionController requests preparation before starting a process.
- ExecutionController receives the controlled access descriptor.
- The execution adapter resolves the reference through a trusted boundary.
- ExecutionController reports verified termination evidence.
- ExecutionController reports uncertain outcomes without fabricating termination evidence.
- WorkspaceManager does not control process lifecycle.
- ExecutionController cannot bypass workspace preparation through the defined integration path.

The integration tests must cover the three methods of `WorkspaceManagerPort`.

### 12.2 ResourceManager

Verify:

- WorkspaceManager does not maintain a competing global resource budget.
- WorkspaceManager does not modify ResourceManager reservations.
- Any future storage reservation integration uses the approved ResourceManager contract.
- Failure in an unrelated resource operation does not leave workspace metadata inconsistent.

The MVP does not require automatic workspace storage reservation unless that capability is explicitly added to the approved contract.

### 12.3 ProjectService and TaskService

Verify:

- Project references are validated through the appropriate contract.
- Task references are validated for task-specific workspaces.
- WorkspaceManager does not modify project or task business state.
- Workspace associations remain consistent with their original project and task identities.

### 12.4 ArtifactRepository

Verify:

- Workspace contents are not automatically registered as persisted artifacts.
- Workspace cleanup does not remove ArtifactRepository content.
- Persisted artifact references remain independent of workspace storage.
- Retention and cleanup do not bypass artifact persistence requirements.

### 12.5 GitService

Verify:

- Source initialization delegates Git-specific operations through the approved boundary.
- Exact source revisions are preserved.
- WorkspaceManager does not execute Git commands directly.
- Missing source revisions are not replaced by implicit latest revisions.
- Source initialization failures are represented accurately.

### 12.6 EventPublisher and Transactional Outbox

Verify that workspace events use the shared platform event infrastructure.

WorkspaceManager must not introduce a separate event log, event dispatcher or Outbox implementation.

## 13. Performance and Reliability Tests

Performance tests should focus on the expected MVP workload and correctness under concurrent use.

### 13.1 Workspace creation

Measure:

- Creation latency.
- Filesystem initialization latency.
- Source initialization latency.
- Metadata persistence latency.
- Behavior with multiple concurrent creation requests.

Separate filesystem and source initialization time from application-level processing time.

### 13.2 Workspace queries

Measure:

- `get_workspace` latency.
- `list_workspaces` latency.
- Pagination behavior with increasing workspace counts.
- Query performance for common project, task and status filters.

Verify deterministic pagination and correct results under concurrent metadata changes.

### 13.3 Concurrent lifecycle operations

Measure and verify:

- Concurrent preparation attempts.
- Concurrent retention updates.
- Concurrent cleanup requests.
- Recovery while other workspace operations are pending.

The principal acceptance criterion is consistency and safety, not maximum throughput.

### 13.4 Storage usage

Verify that storage usage diagnostics:

- Report only managed workspace usage.
- Do not traverse unrelated host directories.
- Do not modify ResourceManager global accounting.
- Handle missing or inaccessible storage without crashing the component.

No fixed numerical performance target is established in this document. Targets should be defined after the MVP implementation has a representative local workload.

## 14. Test Fixtures and Infrastructure

The test suite should provide reusable fixtures.

### 14.1 Workspace fixtures

Provide factories for:

- A valid `TASK` workspace.
- A valid `PROJECT` workspace.
- A `READY` workspace.
- An `IN_USE` workspace.
- An `UNKNOWN` workspace.
- A retained workspace.
- A cleanup-eligible workspace.
- A `CLEANED` workspace.

Factories must generate internally consistent contracts.

### 14.2 Filesystem fixtures

Provide:

- Isolated temporary managed root.
- Multiple independent workspace directories.
- Shared project sentinel directory.
- External sentinel files.
- Symbolic-link fixtures where supported.
- Controlled storage adapter failures.
- Partial creation and deletion scenarios.

All filesystem fixtures must be automatically isolated and cleaned up after tests.

### 14.3 Dependency fakes

Provide deterministic fakes for:

- ProjectService.
- TaskService.
- ExecutionController recovery port.
- GitService integration through WorkspaceSourceProvider.
- EventPublisher.
- WorkspaceStorageAdapter.
- Clock and identifier generation where deterministic values are required.

Fakes must implement the same relevant public contracts as their production counterparts.

### 14.4 Persistence fixtures

Provide:

- In-memory SQLite for isolated unit-adjacent tests where appropriate.
- Temporary file-backed SQLite for persistence and restart tests.
- Transaction rollback injection.
- Concurrent transaction scenarios.
- Outbox failure injection.

File-backed SQLite must be used for tests that verify persistence across component reconstruction.

### 14.5 Failure injection controls

The storage and infrastructure fakes should support deterministic failure at specific operation boundaries.

Each injected failure must identify:

- Operation.
- Failure point.
- Known or unknown outcome.
- Physical side effects already performed.
- Expected persisted state.

This allows recovery scenarios to be reproduced consistently.

## 15. Test Data and State Coverage

The test suite must cover all workspace lifecycle states:

- `CREATING`
- `READY`
- `IN_USE`
- `CLEANUP_PENDING`
- `CLEANED`
- `FAILED`
- `UNKNOWN`

It must also cover:

- Both workspace purposes.
- Both execution access modes.
- All retention policies.
- All operation statuses.
- Valid and invalid project/task associations.
- Valid, stale and conflicting workspace versions.
- Valid, invalid and repeated idempotency keys.
- Confirmed and uncertain execution outcomes.
- Existing, missing, partial and inconsistent physical storage.

Test data must include multiple workspaces belonging to different projects and tasks to verify isolation and association rules.

## 16. Test Coverage and Quality Gates

Coverage metrics are useful but must not replace invariant-based testing.

The following quality gates are proposed.

### 16.1 Functional coverage

Every public method must have:

- Successful scenario coverage.
- Invalid input coverage.
- Relevant domain conflict coverage.
- Failure coverage.
- Idempotency coverage where applicable.

### 16.2 Lifecycle coverage

Every lifecycle state and every permitted transition must have tests.

Every prohibited transition must have at least one negative test.

### 16.3 Isolation coverage

All critical isolation requirements must have explicit tests, including:

- Cross-workspace access.
- Cross-execution access.
- Path traversal.
- Symbolic-link escape.
- Cleanup containment.
- Access revocation.

### 16.4 Recovery coverage

Every identified interruption boundary in creation, preparation, finalization and cleanup must have at least one deterministic recovery test.

Unknown outcomes must have explicit tests demonstrating that the component preserves uncertainty.

### 16.5 Persistence coverage

Verify:

- Database restart behavior.
- Optimistic concurrency.
- Idempotency persistence.
- Operation history.
- Transactional Outbox consistency.

### 16.6 Release acceptance criteria

WorkspaceManager is eligible for MVP acceptance only when:

1. All public interface contracts are implemented and tested.
2. All lifecycle states have verified semantics.
3. Exclusive execution ownership is enforced under concurrency.
4. No execution can start with unconfirmed workspace preparation.
5. Finalization requires trusted termination evidence.
6. Unknown execution outcomes preserve workspace isolation.
7. Cleanup is proven to remain inside the managed workspace boundary.
8. Cross-workspace isolation tests pass.
9. SQLite and filesystem recovery tests pass.
10. Idempotency and optimistic concurrency tests pass.
11. Transactional Outbox integration tests pass.
12. ExecutionController integration tests pass against the aligned interface.
13. No critical or high-severity security or data-loss defect remains unresolved.

## 17. Test Execution Strategy

The recommended execution order is:

### During development

1. Unit tests for each domain service.
2. Contract tests for public types and methods.
3. Integration tests for SQLite and filesystem adapters.
4. Focused security and isolation tests.
5. Recovery and fault-injection tests.

### Before integration

1. Complete WorkspaceManager public contract suite.
2. Verify ExecutionControllerPort compatibility.
3. Verify shared Outbox integration.
4. Execute concurrency and idempotency tests.
5. Execute cross-component tests.

### Before MVP release

1. Run the complete test suite.
2. Run filesystem security and cleanup containment tests.
3. Run persistence restart and recovery scenarios.
4. Run end-to-end lifecycle scenarios.
5. Review unresolved test failures and deferred implementation decisions.
6. Confirm all acceptance criteria.

The full suite must be repeatable and must not depend on external Git repositories, live Docker environments or network availability unless a specific infrastructure integration test explicitly requires them.

## 18. Test Reporting

Test reports should identify:

- Test level.
- Component or internal service.
- Contract or invariant being verified.
- Scenario and expected behavior.
- Actual result.
- Failure classification.
- Relevant workspace, execution and operation references.
- Correlation identifier where applicable.

Failure reports must not include secrets, credentials, unrestricted filesystem paths or workspace content that may contain sensitive information.

For recovery and fault-injection tests, reports should additionally identify the injected interruption point and the physical side effects that occurred before the interruption.

## 19. Deferred Testing Considerations

The following areas may require additional tests when their implementation contracts become available:

1. Exact workspace access-reference resolution mechanism.
2. Exact trusted termination evidence catalogue.
3. Exact source provider registry and GitService mapping.
4. Detailed filesystem permission and symbolic-link strategy.
5. Workspace size limits.
6. Optional ResourceManager storage reservation integration.
7. Cleanup scheduling and retention enforcement.
8. Detailed recovery protocol for orphaned physical directories.
9. Alternative storage adapter implementations.
10. Additional platform-specific filesystem behavior.

These deferred tests must not weaken the mandatory isolation, lifecycle, uncertainty and cleanup invariants established by this strategy.

## 20. Status and Change Control

This document defines version `0.1` of the WorkspaceManager test strategy.

It is submitted for review and approval.

Changes to public contracts, lifecycle semantics, isolation guarantees or cleanup safety requirements must be reflected in the corresponding architecture and interface documents before the test strategy is updated.

Implementation-specific test details may evolve as long as the quality objectives and mandatory safety invariants remain satisfied.