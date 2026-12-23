# WorkflowService — Simultaneous Lifecycle Condition Reconciliation Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-condition-reconciliation-design.md`  
**Version:** 0.2  
**Date:** 2026-12-23  
**Status:** Approved  
**Component:** WorkflowService

**Related documents:**
- `workflow-service-design.md`
- `workflow-service-design-amendment.md` v0.2
- `workflow-service-interface.md` v0.3
- `workflow-service-condition-reconciliation-interface-amendment.md` v0.2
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
- Safe handling of concurrent and reordered reconciliation requests.

This document does not reopen or modify lifecycle decisions WP-01 through WP-17.

## 2. Approved lifecycle constraints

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

When both types of condition remain active, the existing blocking status is retained. The second condition is recorded independently. This prevents an invalid direct transition and avoids implying that either condition has been resolved.

The status is a single operational representation, not a complete inventory of all outstanding conditions. The underlying approval and blocker records remain independently queryable.

### 3.1 Initial `ACTIVE` state with both conditions present

A special case occurs when the project is initially `ACTIVE` and both a required pending approval and a verified progression-blocking blocker become active concurrently.

There is no previously established blocking status to preserve.

The following rule applies:

1. Each reconciliation request must independently verify its triggering condition through its authoritative source.
2. Both requests must use lifecycle-version concurrency control.
3. The first request that successfully commits an effective status change establishes the initial blocking status corresponding to its verified triggering condition.
4. The competing request must not overwrite the committed status using its stale expected lifecycle version.
5. The competing request may be reevaluated through a new controlled operation using the current lifecycle version.
6. If both conditions remain active, the reevaluated operation preserves the already established blocking status.
7. Both conditions remain independently recorded and traceable.

Therefore, the first successfully committed reconciliation determines the initial representation, but event arrival order alone never establishes the result.

This is a concurrency rule, not a business-priority rule.

It does not imply that an approval has priority over a blocker or vice versa.

## 4. Reconciliation scenarios

### 4.1 Approval pending, then blocker appears

Initial state:

- Project status: `WAITING_APPROVAL`.
- At least one required approval is pending and blocks progression.

An independent blocker appears.

Required behavior:

1. WorkflowService receives or discovers a reconciliation trigger.
2. It verifies the blocker using authoritative evidence.
3. It persists the project-level blocker record.
4. It verifies that the blocker is active and prevents ordinary progression.
5. It retains `WAITING_APPROVAL`.
6. It does not emit a status-change event.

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

### 4.6 Concurrent initial conditions from `ACTIVE`

Initial state:

- Project status: `ACTIVE`.
- A required pending approval becomes active.
- An independent progression-blocking blocker becomes active.
- Two reconciliation requests may be submitted concurrently using the same expected lifecycle version.

Required behavior:

1. Each request verifies its triggering condition independently.
2. The lifecycle version is checked as part of the atomic commitment.
3. At most one request can commit the first effective lifecycle change for that version.
4. The winning request establishes either `WAITING_APPROVAL` or `BLOCKED`, according to its verified triggering condition.
5. The losing request cannot overwrite the winning status.
6. The losing request must be rejected as stale or reevaluated through a new controlled operation.
7. The reevaluation observes both current conditions.
8. If both remain active, the already established blocking status is retained.
9. No intermediate `ACTIVE` state is exposed during either operation.
10. Both conditions remain independently queryable.

If one condition has already resolved before reevaluation, the final result must reflect current authoritative evidence rather than the historical triggering event.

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

## 7. Triggering and authoritative condition evaluation

Reconciliation may be requested after:

- An approval decision or approval cancellation changes the set of blocking approvals.
- A blocker is registered, resolved, or otherwise changes its verified status.
- A recovery process identifies a potentially incomplete reconciliation.
- An authorized operation explicitly requests reevaluation.

Events are triggers for reevaluation, not authoritative proof of current condition.

WorkflowService must verify relevant conditions through its established read-only integration contracts.

### 7.1 Event handling

Event delivery may be duplicated, delayed, or reordered.

WorkflowService must therefore:

1. Identify the project and triggering condition from the event reference.
2. Validate the event contract and correlation information.
3. Request a controlled reconciliation operation.
4. Query current authoritative condition information.
5. Apply lifecycle-version concurrency control.
6. Persist the final outcome and applicable Outbox intent atomically.

An event must never directly mutate lifecycle status based solely on its payload.

Duplicate event delivery must not produce duplicate effective lifecycle changes.

### 7.2 Authoritative queries

Approval information must be obtained through the established ApprovalService query contract.

Blocker information must be supported by the authoritative originating component and the established trusted blocker integration contracts.

The reconciliation must evaluate all relevant conditions, including multiple pending approvals and multiple active blockers.

A source that is unavailable, inconsistent, or unable to establish current condition status must not be treated as evidence of resolution.

### 7.3 No global cross-component transaction

WorkflowService does not establish a distributed transaction across ApprovalService, blocker-originating components, and its own persistence.

The operation records the evidence references and source versions used for evaluation.

If relevant evidence changes during evaluation, the operation must reject, safely reevaluate, or preserve uncertainty according to the available evidence.

### 7.4 Event publication

When the operational status changes, the shared Outbox may publish one final status-change event describing:

- Previous confirmed status.
- Final confirmed status.
- Resulting lifecycle version.
- Reconciliation reference.
- Correlation identifier.

No event may describe the internal `ACTIVE` step as a committed state.

A reconciliation-completed event may communicate a completed evaluation, including a no-op, if required by the platform event catalogue.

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
8. The first successful reconciliation from `ACTIVE` establishes the initial blocking status for the committed lifecycle version.
9. A competing stale request must not overwrite that result.
10. Re-evaluation must use the current lifecycle version and current authoritative evidence.

The first successful commitment is not a business-priority rule. It is the outcome of serialized lifecycle-version concurrency control.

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
- `workflow-service-condition-reconciliation-interface-amendment.md`
- `workflow-service-lifecycle-policies.md`
- `workflow-service-lifecycle-policies-amendment.md`
- `workflow-service-test-strategy.md`
- `workflow-service-condition-reconciliation-test-strategy-amendment.md`

The interface amendment defines the public reconciliation operation and typed result.

The test strategy amendment defines the corresponding unit, integration, concurrency, failure, recovery, and acceptance tests.

## 13. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Initial design for atomic reconciliation of simultaneous approval and blocker conditions without changing the approved lifecycle transition matrix. |
| 0.2 | 2026-12-23 | Approved | Adds explicit handling of concurrent initial conditions from `ACTIVE`, event-triggered reevaluation, authoritative condition queries, and lifecycle-version serialization. |