# WorkflowService — Simultaneous Lifecycle Condition Reconciliation Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-condition-reconciliation-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Component:** WorkflowService  
**Related documents:**
- `workflow-service-design.md`
- `workflow-service-design-amendment.md` v0.2
- `workflow-service-interface.md` v0.3
- `workflow-service-lifecycle-policies.md`
- `workflow-service-lifecycle-policies-amendment.md`

---

## 1. Purpose

This document defines the architectural strategy for reconciling simultaneous progress-blocking approval and blocker conditions.

The design addresses situations in which a project has an operational status representing one blocking condition while another independent blocking condition appears or remains active.

The strategy must preserve:

- The approved operational-status transition matrix.
- The independent ownership of approval and blocker information.
- WorkflowService as the sole owner of project-level lifecycle state.
- Atomicity of each effective lifecycle reconciliation.
- The prohibition against exposing an intermediate `ACTIVE` state when another blocking condition remains.

This document does not reopen or modify lifecycle decisions WP-01 through WP-17.

## 2. Approved lifecycle constraints

The following constraints remain unchanged.

### 2.1 Operational statuses

The project has exactly one operational status at a time.

The relevant statuses are:

- `ACTIVE`
- `WAITING_APPROVAL`
- `BLOCKED`

No combined operational status is introduced.

### 2.2 Transition restrictions

Ordinary direct transitions between `WAITING_APPROVAL` and `BLOCKED` remain prohibited.

The permitted transition paths are:

- `WAITING_APPROVAL → ACTIVE`
- `ACTIVE → BLOCKED`
- `BLOCKED → ACTIVE`
- `ACTIVE → WAITING_APPROVAL`

A reconciliation may compose permitted transitions internally, but it must not create a new ordinary transition or change the approved transition matrix.

### 2.3 Independent conditions

Approval requests and blocker records are independent lifecycle conditions.

Resolving one condition does not resolve the other.

WorkflowService owns project-level blocker records and lifecycle consequences. ApprovalService remains authoritative for approval requests and decisions. The originating component remains authoritative for the underlying business condition of a blocker.

## 3. Core design decision

WorkflowService uses a dedicated reconciliation operation to determine the correct operational status after a relevant approval or blocker condition changes.

The operation evaluates the complete set of currently relevant, authoritative conditions and applies one atomic state change.

The operational status represents the remaining progress-blocking condition:

| Blocking conditions after evaluation | Resulting operational status |
|---|---|
| One or more required approvals pending; no active progression-blocking blockers | `WAITING_APPROVAL` |
| One or more active progression-blocking blockers; no pending approval that independently blocks progression | `BLOCKED` |
| Both approval and blocker conditions remain active | Preserve the current blocking status; do not transition between `WAITING_APPROVAL` and `BLOCKED` |
| Neither condition remains active | `ACTIVE`, provided all other lifecycle invariants and prerequisites permit it |

When both types of condition remain active, the existing status is retained. The second condition is recorded independently. This prevents an invalid direct transition and avoids implying that either condition has been resolved.

The status is therefore a single operational representation, not a complete inventory of all outstanding conditions. The underlying approval and blocker records remain independently queryable.

## 4. Reconciliation scenarios

### 4.1 Approval pending, then blocker appears

Initial state:

- Project status: `WAITING_APPROVAL`.
- At least one required approval is pending and blocks progression.

An independent blocker appears.

Required behavior:

1. WorkflowService receives or discovers trusted evidence of the blocker.
2. It persists the project-level blocker record.
3. It verifies that the blocker is active and prevents ordinary progression.
4. It retains `WAITING_APPROVAL`.
5. It does not emit a status-change event.

Both conditions remain independently recorded.

### 4.2 Approval resolves while blocker remains active

Initial state:

- Project status: `WAITING_APPROVAL`.
- No remaining required pending approval blocks progression.
- At least one active, verified blocker prevents progression.

Required behavior:

1. WorkflowService evaluates the current approval condition.
2. It verifies the active blocker condition.
3. It determines that the final operational status must be `BLOCKED`.
4. It applies the reconciliation atomically.
5. It records the reconciliation and final status.
6. It emits only the final status-change event, if the status changed.

The logical path is:

`WAITING_APPROVAL → ACTIVE → BLOCKED`

`ACTIVE` is an internal evaluation step only. It is never committed as an independently observable project state.

### 4.3 Blocker resolves while approval remains pending

Initial state:

- Project status: `BLOCKED`.
- No active progression-blocking blockers remain.
- At least one required approval remains pending and blocks progression.

Required behavior:

1. WorkflowService verifies blocker resolution using authoritative evidence.
2. It reevaluates the required approvals.
3. It determines that the final status must be `WAITING_APPROVAL`.
4. It applies the reconciliation atomically.
5. It records the reconciliation and final status.
6. It emits only the final status-change event, if the status changed.

The logical path is:

`BLOCKED → ACTIVE → WAITING_APPROVAL`

Again, `ACTIVE` is not committed or externally observable.

### 4.4 Both conditions resolve

If all relevant approval and blocker conditions are resolved, WorkflowService may reconcile to `ACTIVE`, but only after checking all other applicable lifecycle invariants and authorization requirements.

The reconciliation must not infer that unrelated prerequisites, evidence requirements, or project-level blockers have been satisfied.

### 4.5 Both conditions remain active

If both condition types remain active after evaluation, WorkflowService preserves the current blocking status.

Examples:

- `WAITING_APPROVAL` remains while required approvals are pending, even if a blocker also exists.
- `BLOCKED` remains while active blockers exist, even if a required approval is also pending.

No transition between the two blocking statuses is performed.

## 5. Atomic reconciliation

A reconciliation is one logical lifecycle operation.

The following must be committed atomically within WorkflowService's persistence boundary:

- Final operational status, when changed.
- Lifecycle version update, when applicable.
- Reconciliation audit record.
- Lifecycle history information.
- Idempotency and operation outcome information.
- Relevant Outbox publication intent.

The operation must use the existing `WorkflowUnitOfWork` abstraction or its approved equivalent.

No intermediate `ACTIVE` state may be committed.

No intermediate `ACTIVE` event may be published or placed in the Outbox.

If the operation fails before commit, the previous authoritative lifecycle state remains in effect.

If the commit outcome is uncertain, WorkflowService must preserve `UNKNOWN` and recover using persisted operation identity and evidence. It must not retry blindly.

## 6. Reconciliation audit record

A reconciliation must preserve enough information to explain why the final state was selected.

The record must include at least:

- Reconciliation identifier.
- Project identifier.
- Operation identifier and idempotency key.
- Previous operational status.
- Final operational status.
- Previous and resulting lifecycle versions.
- Relevant approval references and observed decision/status information.
- Relevant blocker identifiers and observed statuses.
- Evidence references and source-version information used in the evaluation.
- Logical transition path, when a composed path was necessary.
- Policy reference.
- Trusted actor and authorization reference.
- Correlation identifier.
- Creation timestamp.
- Reconciliation outcome.

The logical path is audit information. It must not be represented as a sequence of independently committed ordinary lifecycle transitions.

The reconciliation record must be immutable after successful commitment. Corrections must use the established controlled correction mechanism.

## 7. Triggering and coordination

Reconciliation may be requested after:

- An approval decision or approval cancellation changes the set of blocking approvals.
- A blocker is registered, resolved, or otherwise changes its verified status.
- A recovery process identifies a potentially incomplete reconciliation.
- An authorized operation explicitly requests reevaluation.

Events are triggers for reevaluation, not authoritative proof of current condition.

WorkflowService must verify relevant conditions through its established read-only integration contracts.

Event delivery may be duplicated or reordered. Reconciliation must therefore be idempotent and must evaluate current authoritative information rather than blindly applying an event's implied state.

WorkflowCoordinator may coordinate the request, but it must not implement lifecycle reconciliation rules or modify WorkflowService state.

Orchestrator retains authorization authority.

## 8. Consistency and concurrency

The reconciliation operation must protect against stale evidence and concurrent lifecycle changes.

At minimum:

1. It must use the expected lifecycle version or an equivalent optimistic concurrency mechanism.
2. It must verify the freshness and consistency of the evidence used.
3. It must not claim atomic consistency across independent component databases.
4. If an authoritative source is unavailable or inconsistent, the operation must not infer that a condition has been resolved.
5. If relevant conditions change during evaluation, the operation must reject, retry through a controlled idempotent evaluation, or return an uncertain outcome as appropriate.
6. Concurrent reconciliation requests must not produce conflicting final lifecycle states.
7. A successful no-op must not create a false status-change event.

A failed or incomplete evidence evaluation must never enable ordinary workflow progression.

## 9. Interaction with other operational statuses

This reconciliation strategy applies only to the interaction between approval and blocker conditions.

It does not override:

- `PAUSED` semantics.
- `COMPLETED` terminal conditions.
- `CANCELLED` terminal conditions.
- Controlled lifecycle correction.
- Policy migration.
- Recovery rules.

A project in `PAUSED`, `COMPLETED`, or `CANCELLED` must not be moved to `ACTIVE`, `WAITING_APPROVAL`, or `BLOCKED` by this ordinary reconciliation operation.

Relevant approval and blocker information may still be recorded or reevaluated where permitted, but lifecycle changes must respect the rules for the current status.

## 10. Failure and recovery

Reconciliation outcomes must distinguish:

- Confirmed successful reconciliation.
- Successful no-op.
- Rejected evaluation, such as stale lifecycle version or invalid request.
- Known failure before commitment.
- Unknown commitment outcome.

Recovery must inspect the persisted operation outcome, reconciliation record, lifecycle state, history, and Outbox intent.

Recovery must not:

- Assume a timeout means failure.
- Assume a missing response means no commit occurred.
- Publish an intermediate `ACTIVE` state.
- Discard an approval or blocker condition.
- Automatically authorize ordinary work.
- Perform an unbounded retry.

If the authoritative condition sources cannot be consulted, the last confirmed lifecycle status remains authoritative until a safe reconciliation can be completed.

## 11. Ownership boundaries

| Responsibility | Owner |
|---|---|
| Approval request and decision | ApprovalService |
| Underlying business condition of a blocker | Authoritative originating component |
| Project-level blocker record | WorkflowService |
| Project lifecycle status and reconciliation | WorkflowService |
| Workflow progression coordination | WorkflowCoordinator |
| Effective authorization | Orchestrator |
| Technical execution lifecycle | ExecutionController |
| Event publication infrastructure | Shared EventPublisher / Outbox |

No component may update WorkflowService persistence directly.

## 12. Relationship with other documents

This design supplements:

- `workflow-service-design.md`
- `workflow-service-design-amendment.md`
- `workflow-service-interface.md`
- `workflow-service-lifecycle-policies.md`
- `workflow-service-lifecycle-policies-amendment.md`
- `workflow-service-test-strategy.md`

The interface amendment must define the public reconciliation operation and typed result.

The test strategy amendment must define the corresponding unit, integration, concurrency, failure, recovery, and acceptance tests.

## 13. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Initial design for atomic reconciliation of simultaneous approval and blocker conditions without changing the approved lifecycle transition matrix. |