
# WorkflowService History Retention Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-history-retention-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-history-retention-interface-amendment.md`

---

## 1. Purpose

This amendment defines interface and persistence requirements for lifecycle history retention.

It complements:

- `docs/04-specifications/workflow-service-interface.md`
- `docs/03-architecture/workflow-service-history-retention-design.md`

It clarifies the behavior of existing history contracts without introducing a new public history API.

## 2. Existing Public Contracts

The existing history record remains unchanged:

```python
@dataclass(frozen=True)
class LifecycleHistoryRecord:
    history_record_id: str
    project_id: str

    record_type: LifecycleHistoryRecordType

    previous_phase: ProjectPhase | None
    new_phase: ProjectPhase | None

    previous_status: ProjectOperationalStatus | None
    new_status: ProjectOperationalStatus | None

    lifecycle_version_before: int | None
    lifecycle_version_after: int

    operation_id: str
    actor_id: str
    reason: str

    policy_reference: LifecyclePolicyReference
    evidence_snapshot_id: str | None

    authorization_decision_reference: str | None

    correction_operation_id: str | None
    policy_migration_operation_id: str | None

    correlation_id: str
    causation_id: str | None

    recorded_at: datetime
```

History records remain immutable.

No retention-specific field is added to this public record in the MVP.

## 3. Existing Query Contract

The existing query remains unchanged:

```python
@dataclass(frozen=True)
class LifecycleHistoryQuery:
    project_id: str
    page_size: int
    cursor: str | None = None
    dimension: LifecycleDimension | None = None
    from_timestamp: datetime | None = None
    to_timestamp: datetime | None = None
```

The existing result remains:

```python
@dataclass(frozen=True)
class LifecycleHistoryPage:
    items: tuple[LifecycleHistoryRecord, ...]
    next_cursor: str | None
```

The public operation remains:

```python
def get_history(
    query: LifecycleHistoryQuery
) -> LifecycleHistoryPage:
    ...
```

No new public operation is introduced for:

- Archiving history.
- Expiring history.
- Deleting history.
- Restoring archived history.
- Changing retention policy.

These capabilities are outside the MVP.

## 4. Retention Invariants

The implementation must enforce the following invariants:

1. A successfully persisted lifecycle history record remains available for the lifetime of the MVP deployment.
2. No ordinary operation may delete or modify an existing history record.
3. A later lifecycle transition appends a new record.
4. A correction appends a new record and preserves the original.
5. Policy migration appends the required historical record and preserves previous assignments.
6. Project completion or cancellation does not trigger history deletion.
7. A policy becoming `SUPERSEDED` or `RETIRED` does not trigger deletion of records referencing that policy.
8. A newer lifecycle version does not invalidate older history.
9. Event publication or successful event consumption does not trigger history deletion.
10. Retention behavior must not depend on an implicit default TTL.

## 5. Repository Contract

The existing repository contract remains:

```python
class LifecycleHistoryRepository(Protocol):

    def append(
        self,
        record: LifecycleHistoryRecord
    ) -> None:
        ...

    def get_history(
        self,
        query: LifecycleHistoryQuery
    ) -> LifecycleHistoryPage:
        ...
```

The repository must provide append-only semantics to application operations.

The implementation must not expose a general-purpose public delete or update method for lifecycle history.

If low-level maintenance capabilities are ever required, they must be isolated from ordinary application operations and governed by a separately approved maintenance design.

## 6. Transactional Consistency

The existing consistency requirement remains:

Lifecycle state changes, required history records, operation outcomes, and corresponding Outbox intent must be persisted consistently within the applicable WorkflowService transaction boundary.

Retention must not introduce a separate transaction that can delete history while a lifecycle operation is being committed.

A failed lifecycle transaction must not leave a partially committed history record.

A committed lifecycle transition must not lose its required history record through ordinary retention processing.

## 7. Query Semantics

History queries must preserve:

- Project-scoped retrieval.
- Deterministic ordering by recorded timestamp and history record identifier.
- Stable pagination behavior.
- Read-only semantics.
- Existing filtering by lifecycle dimension and timestamp range.

During the MVP, all retained lifecycle history remains in the authoritative history store.

A future archive must preserve the logical query contract, including the ability to retrieve older records without requiring callers to know their physical storage location.

No archive-specific query parameter is introduced.

## 8. Cursor Semantics

Pagination cursors remain opaque to callers.

The implementation must preserve deterministic ordering and must not expose storage-specific paths or identifiers.

Because the MVP does not move or delete history records, retention does not introduce additional cursor invalidation rules.

A future archival implementation must explicitly define how cursors behave when records are moved between storage tiers. It must not silently skip or duplicate records across pages.

## 9. Historical References

A lifecycle history record may reference:

- A lifecycle operation.
- A policy version.
- An evidence snapshot.
- An authorization decision.
- A correction operation.
- A policy migration operation.
- A correlation or causation identifier.

Retention must preserve these references as recorded.

The referenced component remains responsible for its own data and retention.

WorkflowService must not silently rewrite a historical reference because the referenced object has become unavailable or has changed.

A missing or unavailable referenced object must be represented through the applicable query or diagnostic semantics, not by modifying the historical record.

## 10. Error Semantics

The existing history query error model remains applicable.

Retention-related failures must not be reported as an empty history result.

In particular:

- An unavailable history store must be reported as an unavailable or operational error.
- An integrity failure must be reported explicitly.
- An incomplete query must not be represented as a complete page.
- An unavailable future archive must not be represented as proof that no older history exists.

No new error code is required for the MVP because no archival or expiration operation is introduced.

## 11. Authorization and Access Control

The existing authorization model remains in force.

History retrieval must follow the applicable project access and data-protection rules.

No public caller or agent may:

- Modify history records.
- Delete history records.
- Change retention behavior.
- Initiate archival.
- Bypass history query access controls.

A future privileged maintenance capability requires an explicit contract and authorization design.

## 12. Compatibility

This amendment:

- Does not change `LifecycleHistoryRecord`.
- Does not change `LifecycleHistoryQuery`.
- Does not change `LifecycleHistoryPage`.
- Does not change `get_history`.
- Does not change `LifecycleHistoryRepository`.
- Does not introduce a new public API.
- Does not introduce retention metadata into every record.
- Does not introduce a configurable TTL.
- Does not introduce automatic archival or deletion.
- Does not modify WP-01 through WP-17.

It clarifies the preservation semantics of the existing contracts.

## 13. Acceptance Criteria

The interface alignment is complete when:

- Existing history records remain immutable.
- The repository exposes append and query behavior without ordinary deletion.
- History remains available throughout the MVP.
- Query ordering and pagination remain deterministic.
- Historical references remain unchanged.
- Retention does not weaken lifecycle transaction consistency.
- No automatic expiration or archival operation is exposed.
- The existing public interface remains compatible.
