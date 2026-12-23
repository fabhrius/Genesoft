
# WorkflowService Unit of Work Implementation Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-unit-of-work-implementation-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-unit-of-work-implementation-interface-amendment.md`

---

## 1. Purpose

This amendment clarifies the implementation semantics of the existing internal `WorkflowUnitOfWork` contract.

It complements:

- `docs/04-specifications/workflow-service-interface.md`
- `docs/03-architecture/workflow-service-unit-of-work-implementation-design.md`

It does not replace the existing interface or introduce a new public API.

## 2. Existing Contract

The existing internal contract remains:

```python
class WorkflowUnitOfWork(Protocol):

    lifecycle_repository: LifecycleRepository
    history_repository: LifecycleHistoryRepository
    operation_repository: LifecycleOperationRepository

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...

    def __enter__(self) -> "WorkflowUnitOfWork":
        ...

    def __exit__(
        self,
        exc_type,
        exc,
        traceback
    ) -> None:
        ...
```

Additional repositories may participate through the same transaction implementation.

The public WorkflowService interface must not expose this internal abstraction.

## 3. Transaction Ownership

The Unit of Work owns the transaction boundary.

Its implementation must:

- Begin one local transaction.
- Supply the transaction context to participating repositories.
- Commit or roll back the transaction.
- Release resources according to the established outcome.
- Prevent independent repository transaction completion.

The application operation owns the decision to commit after successful validation and persistence preparation.

The Unit of Work owns the technical execution of that commit.

## 4. Repository Participation

All repositories participating in one effective lifecycle operation must use the same transaction context.

The participating repositories include, as applicable:

- `LifecycleRepository`
- `LifecycleHistoryRepository`
- `LifecycleOperationRepository`
- Policy-assignment persistence.
- Evidence-reference persistence.
- Blocker persistence.
- Event Log and Outbox persistence through the existing EventPublisher integration.

Repository adapters must not independently commit or roll back the shared transaction.

The concrete transaction handle must remain internal to infrastructure adapters.

It must not be returned through public application contracts.

## 5. Commit Semantics

The existing method remains:

```python
def commit(self) -> None:
    ...
```

Its semantics are clarified:

- Normal return means the local transaction commit is confirmed.
- An established non-commit outcome must be reported as a persistence failure.
- An outcome that cannot be established must be represented through the existing operation outcome and recovery semantics as `UNKNOWN`.
- A commit failure must not automatically be interpreted as a confirmed rollback.

The existing operation outcome contract remains authoritative for communicating the effective operation result.

No new public lifecycle status is introduced.

## 6. Rollback Semantics

The existing method remains:

```python
def rollback(self) -> None:
    ...
```

Rollback is permitted only when the implementation can establish that the transaction has not committed.

Rollback must not:

- Undo an already confirmed commit.
- Erase previously committed history.
- Delete a committed operation outcome.
- Remove an Outbox record belonging to a committed operation.
- Convert an uncertain commit into a confirmed non-commit.

A rollback failure must be surfaced through the applicable persistence and recovery semantics.

## 7. Context Manager Semantics

The existing context-manager methods remain unchanged.

Their required behavior is:

1. `__enter__` establishes the transaction scope.
2. Participating repositories use the established transaction.
3. The application operation explicitly invokes `commit()` after successful processing.
4. An exception before commit may trigger rollback when non-commit is established.
5. An uncertain commit outcome remains uncertain.
6. `__exit__` must not silently convert an unknown outcome into a confirmed rollback.
7. The context manager must not suppress relevant transaction exceptions.

Implicit commit on successful block exit is not part of the MVP contract.

## 8. Transaction Completion and Reuse

A Unit of Work represents one transaction.

After confirmed commit or rollback:

- It cannot be reused.
- Its participating repositories cannot continue writing through its transaction context.
- Its transaction resources must be released.

The implementation must prevent multiple effective commits or rollbacks from changing the recorded operation outcome.

Independent nested transactions are not supported for one effective lifecycle operation.

Internal savepoints are permitted only when they do not weaken complete-operation atomicity.

## 9. Outbox Participation

The existing EventPublisher integration remains unchanged at the public contract level.

The EventPublisher records required event and Outbox intent within the supplied transaction.

It must not:

- Commit the producer transaction.
- Roll back the producer transaction.
- Open an independent transaction for the same publication intent.
- Report transaction commit merely because event persistence succeeded.

The Unit of Work commits the lifecycle changes and mandatory Outbox intent together.

## 10. Concurrency Semantics

The Unit of Work must support the existing optimistic concurrency requirements.

The expected lifecycle version must be checked against authoritative persisted state within the transaction.

The implementation must preserve the distinction between:

- A known concurrency rejection.
- A known persistence failure.
- An unknown transaction outcome.

A concurrency rejection must not be reported as `UNKNOWN` when non-commit is established.

An unknown commit must not be reported as a concurrency rejection without evidence.

## 11. External Operations

The Unit of Work contract does not extend across independent components.

The following remain outside its transaction:

- ProjectService operations.
- TaskService operations.
- ApprovalService operations.
- ArtifactRepository operations.
- External provider calls.
- Agent and LLM execution.
- Event consumer processing.

Their outcomes must be handled through existing operation, evidence, event, and recovery contracts.

## 12. Error and Recovery Compatibility

No new public error hierarchy is introduced by this amendment.

The implementation must map persistence conditions to the existing operation outcome semantics.

For an unknown commit outcome:

- Preserve the original operation identity.
- Preserve idempotency information.
- Do not blindly retry.
- Do not fabricate a successful result.
- Do not assume rollback.
- Use the existing WorkflowService recovery process.

## 13. Compatibility

This amendment:

- Retains the existing `WorkflowUnitOfWork` name and protocol.
- Retains `commit()` and `rollback()`.
- Retains the existing context-manager methods.
- Retains the existing repository contracts.
- Does not introduce a public transaction API.
- Does not introduce a new transaction coordinator.
- Does not change lifecycle statuses or phases.
- Does not change WP-01 through WP-17.
- Does not introduce distributed transactions.

## 14. Acceptance Criteria

The interface alignment is complete when:

- The Unit of Work owns one local transaction.
- Participating repositories share the same transaction.
- Repository adapters do not independently commit.
- Commit and rollback semantics preserve uncertainty.
- Context-manager behavior is explicit.
- EventPublisher participates without taking transaction ownership.
- Existing operation and recovery contracts remain authoritative.
- No public interface compatibility is broken.
