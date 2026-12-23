
# WorkflowService Unit of Work Implementation Design

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-unit-of-work-implementation-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-unit-of-work-implementation-design.md`

---

## 1. Purpose

This document defines the implementation architecture for the internal `WorkflowUnitOfWork`.

It complements the existing WorkflowService architecture and interface specifications.

The objective is to ensure that each effective lifecycle operation persists all its required local changes consistently, without introducing multiple transaction boundaries or distributed transaction assumptions.

## 2. Existing Architecture

WorkflowService already defines an internal `WorkflowUnitOfWork` contract.

The Unit of Work coordinates the persistence of:

- Lifecycle state.
- Lifecycle version.
- Lifecycle history.
- Lifecycle operation records and outcomes.
- Policy assignment changes.
- Evidence snapshot references.
- Project-level blocker changes.
- Transactional Outbox publication intent.

This document clarifies implementation responsibilities. It does not introduce another public service or repository abstraction.

## 3. MVP Persistence Model

The MVP uses SQLite for WorkflowService persistence.

All repositories participating in one effective lifecycle operation must use the same underlying SQLite database transaction.

The Unit of Work owns the transaction boundary and provides the transaction context to participating repositories.

Repositories must not independently open, commit, or roll back transactions when operating inside an active Unit of Work.

The concrete SQLite connection and transaction-management mechanism remain infrastructure implementation details.

## 4. Responsibilities

### 4.1 WorkflowService Application Operation

The application operation:

1. Validates the request and trusted execution context.
2. Obtains the required authorization decision.
3. Creates or obtains a Unit of Work.
4. Reads authoritative local state through participating repositories.
5. Applies lifecycle domain rules.
6. Persists all required changes through the Unit of Work.
7. Requests transaction commit.
8. Returns a result only after the commit outcome is established.

It must not independently commit individual repositories.

### 4.2 WorkflowUnitOfWork

The Unit of Work:

- Begins and owns one local transaction.
- Coordinates participating repositories.
- Ensures they share the same transaction.
- Commits the complete operation.
- Rolls back only when non-commit is established.
- Preserves uncertainty when commit outcome cannot be established.
- Prevents accidental reuse after completion.

It does not implement lifecycle business rules.

### 4.3 Repository Adapters

Repository adapters:

- Execute persistence operations using the transaction supplied by the Unit of Work.
- Do not commit or roll back the shared transaction.
- Do not create independent database transactions for participating writes.
- Do not expose database connections to application callers.
- Preserve repository-specific persistence responsibilities.

### 4.4 EventPublisher

The existing EventPublisher records the required event and Outbox intent within the producer's transaction.

It does not commit the transaction.

The Event Processor publishes persisted Outbox records independently after the producer transaction commits.

## 5. Transaction Lifecycle

The expected lifecycle is:

1. Create Unit of Work.
2. Begin local transaction.
3. Execute all required reads and writes within that transaction.
4. Record mandatory publication intent through EventPublisher.
5. Request commit.
6. Establish whether the transaction committed.
7. Return the corresponding operation outcome.

If a known failure occurs before commit, the transaction may be rolled back.

If commit is confirmed, the operation is committed even if a later response or event publication fails.

If commit outcome cannot be established, the operation must remain `UNKNOWN` until recovery determines the effective result.

## 6. Transaction Atomicity

For an effective lifecycle operation, the applicable records must be committed atomically.

The transaction includes, where applicable:

- Lifecycle state changes.
- Lifecycle version changes.
- History records.
- Operation outcome records.
- Policy assignment changes.
- Evidence metadata and references.
- Blocker changes.
- Event records and Outbox publication intent.

A transaction must not commit only a subset of these required changes.

Read-only operations need not create a write transaction unless required by their consistency contract.

## 7. Transaction Scope Restrictions

The Unit of Work must not include:

- Calls to ProjectService.
- Calls to ApprovalService.
- Calls to TaskService.
- Calls to ArtifactRepository.
- Calls to other independently persisted components.
- External LLM requests.
- Event delivery to consumers.
- Long-running agent executions.
- Human approval waiting periods.

External information required by a lifecycle operation must be obtained and validated through the established contracts before the local commit boundary, with the relevant evidence and consistency guarantees rechecked as required.

No network or cross-component operation may be assumed atomic with the SQLite transaction.

## 8. Commit Uncertainty

A commit request may fail or time out without establishing whether the database committed the transaction.

The implementation must distinguish:

- Confirmed commit.
- Confirmed non-commit.
- Unknown commit outcome.

A database exception must not automatically be interpreted as proof of rollback.

When the outcome is unknown:

1. Preserve the original operation identity.
2. Do not execute the lifecycle operation again blindly.
3. Do not return a fabricated successful result.
4. Do not report a confirmed rollback.
5. Initiate the established WorkflowService recovery process.
6. Inspect authoritative persisted state and operation records.
7. Reconcile the outcome using the existing idempotency and recovery contracts.

If the original operation is confirmed committed, recovery returns or reconstructs its recorded result without applying it again.

If confirmed not committed, a retry may proceed under the original operation's idempotency contract.

## 9. Context Manager Semantics

The Unit of Work may implement the existing context-manager protocol.

Its exit behavior must be explicit:

- An exception before commit may trigger rollback when non-commit is established.
- A successful commit must not be rolled back by subsequent cleanup.
- An uncertain commit must remain uncertain.
- `__exit__` must not suppress an exception that communicates an uncertain transaction outcome.
- Repeated commit or rollback attempts must not create a second logical transaction outcome.

The context manager must not silently commit merely because its block exits without an exception unless that behavior is explicitly selected and documented by the implementation.

The recommended MVP behavior is explicit commit by the application operation.

## 10. Nested Transactions and Reuse

The MVP does not support independent nested Unit of Work instances for one effective lifecycle operation.

All participating repositories must join the same Unit of Work.

An application operation that already owns a Unit of Work must not create another independent transaction for part of the same logical operation.

Savepoints may be used internally only if they preserve the atomicity of the complete effective lifecycle operation. They do not authorize partial commits.

A completed Unit of Work cannot be reused.

## 11. Concurrency and Isolation

The Unit of Work must preserve the existing lifecycle concurrency contract.

Lifecycle operations must validate the expected lifecycle version against authoritative persisted state within the transaction boundary.

Concurrent operations must not both commit incompatible transitions against the same previous lifecycle version.

The implementation must rely on SQLite transaction and concurrency mechanisms appropriate to the selected deployment configuration.

A concurrency conflict must remain distinguishable from an uncertain commit outcome.

The Unit of Work must not resolve business conflicts by silently retrying lifecycle decisions against a different state.

## 12. Transaction Resource Management

The implementation must:

- Release database resources after confirmed commit or rollback.
- Avoid returning a connection to the pool while its transaction outcome remains unresolved.
- Prevent transaction leakage between requests.
- Prevent repositories from retaining transaction handles beyond their valid scope.
- Record sufficient diagnostic information to identify transaction failures without exposing secrets.

Recovery must handle interrupted or abandoned transactions according to the database's confirmed state.

## 13. Outbox Integration

The existing common EventPublisher and Transactional Outbox infrastructure must be reused.

For a lifecycle operation requiring an event:

1. The application operation applies its lifecycle changes.
2. EventPublisher records the event and Outbox intent using the active transaction.
3. The Unit of Work commits all participating records.
4. The Event Processor later handles publication.

The EventPublisher must not commit independently.

Event publication failure after the transaction commits does not undo the lifecycle transition.

## 14. Error Handling

The implementation must distinguish:

- Validation failure.
- Authorization rejection.
- Domain rule rejection.
- Concurrency conflict.
- Confirmed persistence failure.
- Confirmed rollback.
- Unknown commit outcome.
- Post-commit event publication failure.

A known failure before commit must not leave partial committed changes.

An unknown commit outcome must enter recovery rather than being translated into a normal failure or automatic retry.

## 15. Observability

Transaction diagnostics should include:

- Operation identifier.
- Project identifier.
- Correlation identifier.
- Transaction start and completion observations.
- Commit outcome classification.
- Failure category.
- Recovery reference where applicable.

Diagnostics must not include secret values, database credentials, or unrestricted persistence contents.

## 16. Implementation Constraints

The MVP must:

1. Reuse the existing `WorkflowUnitOfWork` contract.
2. Use one SQLite transaction for each effective lifecycle operation.
3. Ensure participating repositories share that transaction.
4. Keep transaction ownership inside WorkflowService.
5. Integrate Outbox intent into the same transaction.
6. Avoid independent repository commits.
7. Preserve commit uncertainty.
8. Reuse existing idempotency and recovery mechanisms.
9. Avoid distributed transactions.
10. Avoid introducing a second persistence abstraction or transaction coordinator.
11. Preserve the existing public WorkflowService interface.

## 17. Acceptance Criteria

The design is satisfied when:

- All participating repositories use one local transaction.
- Required lifecycle changes and Outbox intent commit atomically.
- Known failures cannot leave partial committed state.
- Unknown commit outcomes remain explicit.
- Repeated requests cannot duplicate a committed lifecycle operation.
- Repositories cannot independently commit participating changes.
- External component operations remain outside the local transaction.
- Existing concurrency and recovery contracts remain effective.
