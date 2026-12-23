# WorkflowService — Simultaneous Condition Reconciliation Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-condition-reconciliation-test-strategy-amendment.md`  
**Version:** 0.2  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

**Related interface:** `workflow-service-condition-reconciliation-interface-amendment.md` v0.2

**Related design:** `workflow-service-condition-reconciliation-design.md` v0.2

---

## 1. Purpose

This amendment defines the additional tests required to verify the atomic reconciliation of simultaneous approval and blocker conditions.

It supplements the existing WorkflowService test strategy v0.2.

It does not replace existing test coverage or reopen lifecycle decisions WP-01 through WP-17.

## 2. Test objectives

The additional tests must verify that:

1. Approval and blocker conditions remain independently represented.
2. The operational-status transition matrix is preserved.
3. Reconciliation selects the correct final status using authoritative evidence.
4. No intermediate `ACTIVE` state is committed or exposed.
5. Each effective reconciliation is atomic.
6. Concurrent reconciliations cannot produce contradictory lifecycle states.
7. Duplicate requests do not produce duplicate effective operations.
8. Unavailable or inconsistent evidence never enables unsafe progression.
9. Reconciliation records and events preserve traceability.
10. Recovery preserves uncertainty and does not blindly retry.
11. Event delivery order does not determine authoritative condition status.
12. Concurrent initial conditions from `ACTIVE` are safely serialized.
13. The public reconciliation contract is consistent with the interface amendment v0.2.

## 3. Unit tests

### 3.1 Reconciliation from `WAITING_APPROVAL`

| ID | Scenario | Expected result |
|---|---|---|
| RC-UT-001 | Required approval remains pending; blocker also active | Retain `WAITING_APPROVAL`; preserve both conditions |
| RC-UT-002 | All blocking approvals resolved; active verified blocker remains | Reconcile to `BLOCKED` |
| RC-UT-003 | All blocking approvals resolved; no active blocker remains | Reevaluate invariants and reconcile to `ACTIVE` only if permitted |
| RC-UT-004 | One of multiple required approvals resolved; another remains pending | Retain `WAITING_APPROVAL` |
| RC-UT-005 | Approval evidence unavailable | Do not infer approval resolution |
| RC-UT-006 | Blocker evidence unavailable | Do not infer blocker resolution |

### 3.2 Reconciliation from `BLOCKED`

| ID | Scenario | Expected result |
|---|---|---|
| RC-UT-007 | Active blocker remains; approval also pending | Retain `BLOCKED`; preserve both conditions |
| RC-UT-008 | All progression-blocking blockers resolved; required approval remains pending | Reconcile to `WAITING_APPROVAL` |
| RC-UT-009 | All progression-blocking blockers resolved; no blocking approval remains | Reevaluate invariants and reconcile to `ACTIVE` only if permitted |
| RC-UT-010 | One of multiple blockers resolved; another remains active | Retain `BLOCKED` |
| RC-UT-011 | Blocker resolution lacks authoritative evidence | Do not resolve blocker |
| RC-UT-012 | Approval evidence is inconsistent | Do not infer approval resolution |

### 3.3 Reconciliation from `ACTIVE`

| ID | Scenario | Expected result |
|---|---|---|
| RC-UT-013 | Verified triggering approval blocks progression | Reconcile to `WAITING_APPROVAL` |
| RC-UT-014 | Verified triggering blocker prevents progression | Reconcile to `BLOCKED` |
| RC-UT-015 | Triggering condition is no longer active | Do not apply a transition based on stale event information |
| RC-UT-016 | Both conditions active and approval-triggered operation commits first | Establish `WAITING_APPROVAL`; subsequent blocker reconciliation retains it |
| RC-UT-017 | Both conditions active and blocker-triggered operation commits first | Establish `BLOCKED`; subsequent approval reconciliation retains it |
| RC-UT-018 | Concurrent requests use the same expected lifecycle version | At most one effective state change succeeds; the other is rejected or safely reevaluated |
| RC-UT-023 | Both conditions active, approval request wins initial version race, blocker request is stale | Preserve `WAITING_APPROVAL`; reevaluate blocker using current version and retain `WAITING_APPROVAL` |
| RC-UT-024 | Both conditions active, blocker request wins initial version race, approval request is stale | Preserve `BLOCKED`; reevaluate approval using current version and retain `BLOCKED` |
| RC-UT-025 | Losing request is reevaluated after one condition has resolved | Determine final state from current authoritative evidence, not stale trigger data |
| RC-UT-026 | Both conditions become active but one source is unavailable | Do not infer the unavailable condition; preserve the last confirmed state or return the appropriate failure/unknown outcome |

### 3.4 Other statuses

| ID | Scenario | Expected result |
|---|---|---|
| RC-UT-019 | Reconciliation requested for `PAUSED` project | No transition to an ordinary active/blocking status |
| RC-UT-020 | Reconciliation requested for `COMPLETED` project | Terminal-state protection preserved |
| RC-UT-021 | Reconciliation requested for `CANCELLED` project | Terminal-state protection preserved |
| RC-UT-022 | Task-level blocker without project-level progression impact | No automatic project-level `BLOCKED` status |

## 4. Atomicity tests

### 4.1 Successful reconciliation

For a successful effective reconciliation, verify that the following are committed consistently:

- Final operational status.
- Lifecycle version.
- Reconciliation record.
- Applicable lifecycle history.
- Operation outcome.
- Idempotency information.
- Outbox publication intent.

### 4.2 Failure injection

| ID | Failure point | Expected result |
|---|---|---|
| RC-AT-001 | Failure before transaction begins | No lifecycle changes |
| RC-AT-002 | Failure after status update but before reconciliation record persistence | Entire transaction rolled back |
| RC-AT-003 | Failure after reconciliation record persistence but before operation outcome persistence | Entire transaction rolled back |
| RC-AT-004 | Failure during Outbox intent persistence | Entire transaction rolled back |
| RC-AT-005 | Commit succeeds but response is lost | Operation can be inspected; no blind retry |
| RC-AT-006 | Commit outcome cannot be established | Return or recover `UNKNOWN` without fabricating certainty |

No partial effective reconciliation may be visible.

## 5. Intermediate-state invisibility tests

These tests are mandatory.

For the logical path:

`WAITING_APPROVAL → ACTIVE → BLOCKED`

verify that:

1. `ACTIVE` is never committed as an independent lifecycle state.
2. No query can observe `ACTIVE` during reconciliation.
3. No `ProjectOperationalStatusChanged` event announces an intermediate `ACTIVE` state.
4. No Outbox record contains an intermediate `ACTIVE` status-change event.
5. No consumer can receive an authorization or workflow-progression signal based on the intermediate state.
6. The final committed state is `BLOCKED`.

Apply the equivalent tests to:

`BLOCKED → ACTIVE → WAITING_APPROVAL`

The final committed state must be `WAITING_APPROVAL`.

Apply equivalent visibility checks to reconciliation requests that start concurrently from `ACTIVE`. The committed result must be one confirmed blocking status, never an intermediate status.

## 6. Event trigger and authoritative query tests

### 6.1 Event validation and triggering

| ID | Scenario | Expected result |
|---|---|---|
| RC-EV-001 | Duplicate approval event | No duplicate effective reconciliation |
| RC-EV-002 | Duplicate blocker event | No duplicate effective reconciliation |
| RC-EV-003 | Events delivered out of order | Current authoritative conditions determine the result |
| RC-EV-004 | Stale event references resolved condition | No transition based solely on event payload |
| RC-EV-010 | Malformed or unsupported event contract | Reject or quarantine according to event-consumer contract; no lifecycle mutation |
| RC-EV-011 | Event references unknown project | No fabricated project or lifecycle state |
| RC-EV-012 | Event has invalid correlation or reference data | No lifecycle mutation |
| RC-EV-013 | Event arrives after a newer condition change | Reconciliation evaluates current source state |
| RC-EV-014 | Event is redelivered after successful reconciliation | Idempotent no-op or established operation result |

### 6.2 Authoritative condition queries

| ID | Scenario | Expected result |
|---|---|---|
| RC-QY-001 | Approval query returns multiple required approvals | Evaluate all relevant approvals |
| RC-QY-002 | One required approval remains pending | `WAITING_APPROVAL` condition remains active |
| RC-QY-003 | All required blocking approvals are resolved | Approval condition no longer blocks progression, subject to other conditions |
| RC-QY-004 | Approval query unavailable | Do not infer approval resolution |
| RC-QY-005 | Approval query returns inconsistent information | Preserve uncertainty; no unsafe transition |
| RC-QY-006 | Blocker query returns multiple active blockers | Evaluate all relevant progression-blocking blockers |
| RC-QY-007 | One blocker resolves while another remains active | Blocker condition remains active |
| RC-QY-008 | All progression-blocking blockers are resolved with authoritative evidence | Blocker condition no longer blocks progression |
| RC-QY-009 | Blocker source unavailable | Do not infer blocker resolution |
| RC-QY-010 | Blocker evidence is inconsistent or stale | Do not enable progression |
| RC-QY-011 | Task-level blocker has no project-level impact | Do not establish project-level `BLOCKED` |
| RC-QY-012 | Relevant source changes during evaluation | Reject, safely reevaluate, or preserve uncertainty |

Queries must use the established public integration contracts. Tests must not rely on direct access to another component's database.

### 6.3 Event publication

| ID | Scenario | Expected result |
|---|---|---|
| RC-EV-005 | Successful status-changing reconciliation | One final status-change publication intent |
| RC-EV-006 | Successful no-op | No false status-change event |
| RC-EV-007 | Same idempotency key and equivalent request | Return the established operation outcome |
| RC-EV-008 | Same idempotency key with conflicting request | Reject conflicting reuse |
| RC-EV-009 | Reconciliation event consumed more than once | Consumer effects remain idempotent |
| RC-EV-015 | Reconciliation changes status | Outbox event contains previous and final confirmed statuses |
| RC-EV-016 | Reconciliation uses a composed logical path | No intermediate `ACTIVE` event is created |
| RC-EV-017 | Reconciliation no-op event is enabled by the event catalogue | Completed evaluation is distinguishable from status change |
| RC-EV-018 | Outbox publication is delayed or redelivered | Existing at-least-once publication and consumer idempotency rules are preserved |

## 7. Concurrency tests

The following concurrency scenarios must be verified:

1. Approval and blocker reconciliation requests start concurrently from `ACTIVE`.
2. Both requests use the same expected lifecycle version.
3. Only one request can successfully commit the first effective status change for that version.
4. The losing request cannot overwrite the winning state.
5. The losing request can be safely reevaluated through a new controlled operation.
6. The final state represents a verified active blocking condition.
7. Neither request exposes an intermediate `ACTIVE` state.
8. Concurrent resolution of multiple approvals does not prematurely enable progression.
9. Concurrent resolution of multiple blockers does not prematurely enable progression.
10. A condition changing during evaluation invalidates stale evidence or causes safe reevaluation.
11. The first successful commitment does not create an implicit business-priority rule.
12. Reordered event delivery does not change the authoritative final result when the underlying condition set is unchanged.
13. Reconciliation requests with different idempotency keys but the same stale lifecycle version cannot produce duplicate effective status changes.
14. A controlled reevaluation uses the current lifecycle version and a new operation identity where required.

Tests must also verify that the resulting lifecycle version and reconciliation history remain consistent.

## 8. Evidence consistency tests

Verify that:

- Approval decisions are read through the authoritative ApprovalService contract.
- Blocker status is supported by authoritative originating-component evidence.
- Evidence references and source versions are retained.
- Unavailable sources do not become successful resolution results.
- Inconsistent source information does not enable `ACTIVE`.
- A task-level blocker does not automatically become a project-level blocker.
- Evidence that changes during evaluation cannot silently authorize a stale transition.
- Event payloads are never substituted for authoritative condition queries.
- Multiple approvals and blockers are evaluated as sets of relevant conditions, not as isolated event notifications.

The tests must not assume a global transaction across independent component databases.

## 9. Recovery tests

| ID | Scenario | Expected result |
|---|---|---|
| RC-RC-001 | Process stops before reconciliation transaction begins | Previous lifecycle state remains authoritative |
| RC-RC-002 | Process stops during transaction before commit | Atomic rollback |
| RC-RC-003 | Process stops after successful commit but before response | Recover committed operation by identity |
| RC-RC-004 | Operation outcome is uncertain | Preserve `UNKNOWN` until established |
| RC-RC-005 | Outbox intent committed but publication pending | Existing Outbox recovery handles publication |
| RC-RC-006 | Approval source unavailable during recovery | Do not infer approval resolution |
| RC-RC-007 | Blocker source unavailable during recovery | Do not infer blocker resolution |
| RC-RC-008 | Duplicate recovery request | Idempotent recovery; no duplicate lifecycle change |
| RC-RC-009 | Persisted state and reconciliation record inconsistent | Preserve evidence and enter controlled recovery |
| RC-RC-010 | Recovery attempts to expose intermediate `ACTIVE` | Reject unsafe recovery behavior |
| RC-RC-011 | Recovery discovers stale concurrent reconciliation request | Do not overwrite newer lifecycle version |
| RC-RC-012 | Recovery discovers a committed status change with delayed event publication | Preserve committed result and resume existing Outbox processing |

Recovery must not bypass Orchestrator authorization or component ownership boundaries.

## 10. Authorization and security tests

Verify that:

- Reconciliation requires a valid `TrustedExecutionContext`.
- Effective authorization is established by Orchestrator.
- An agent recommendation alone cannot authorize reconciliation.
- Event payloads cannot supply trusted actor or authorization identity.
- A blocker reference is not an authorization capability.
- Approval evidence cannot be fabricated by request data.
- Reconciliation records and events do not expose secrets.
- Unauthorized requests are rejected without lifecycle mutation.
- An event consumer cannot bypass the established authorization path by invoking reconciliation with untrusted context.

## 11. Integration tests

The integration suite must exercise:

1. WorkflowService with ApprovalLifecycleQueryPort.
2. WorkflowService with blocker evidence integration.
3. WorkflowService with WorkflowUnitOfWork.
4. WorkflowService with the shared EventPublisher and Outbox.
5. Orchestrator authorization and trusted context.
6. WorkflowCoordinator-triggered reevaluation.
7. Event redelivery and duplicate processing.
8. Restart and recovery with unresolved reconciliation outcomes.
9. Concurrent event-triggered requests against the actual persistence implementation.
10. Outbox publication after a confirmed final status change.
11. Query failures and inconsistent evidence from independent component contracts.

Mocks may be used for isolated contract tests, but the critical atomicity, event handling, and concurrency guarantees must also be verified against the actual persistence implementation.

## 12. System and acceptance tests

### 12.1 Approval first, blocker second

1. Create a project in `WAITING_APPROVAL`.
2. Register a verified independent blocker.
3. Verify that the status remains `WAITING_APPROVAL`.
4. Resolve all blocking approvals.
5. Trigger reconciliation.
6. Verify that the final status is `BLOCKED`.
7. Verify that no intermediate `ACTIVE` state or event exists.
8. Verify that the blocker remains active and traceable.

### 12.2 Blocker first, approval second

1. Create a project in `BLOCKED`.
2. Register a required pending approval.
3. Verify that the status remains `BLOCKED`.
4. Resolve all progression-blocking blockers.
5. Trigger reconciliation.
6. Verify that the final status is `WAITING_APPROVAL`.
7. Verify that no intermediate `ACTIVE` state or event exists.
8. Verify that the approval remains pending and traceable.

### 12.3 Both conditions resolve

1. Start with both conditions active.
2. Resolve both through their authoritative owners.
3. Trigger reconciliation.
4. Verify that the project becomes `ACTIVE` only when all other applicable lifecycle invariants permit it.
5. Verify that the reconciliation and final status are auditable.

### 12.4 Concurrent initial conditions from `ACTIVE`

1. Start with an `ACTIVE` project.
2. Make a required approval and independent blocker active.
3. Submit both reconciliation requests concurrently using the same expected lifecycle version.
4. Verify that only one request establishes the initial blocking status.
5. Verify that the other request cannot overwrite the committed status.
6. Reevaluate the losing request using the current lifecycle version and current authoritative evidence.
7. Verify that both conditions remain independently traceable.
8. Verify that the established blocking status is retained while its corresponding condition remains active.
9. Verify that no intermediate `ACTIVE` state or event exists.
10. Repeat the scenario with the approval request winning and with the blocker request winning.

### 12.5 Event duplication and reordering

1. Deliver an approval event and a blocker event.
2. Deliver duplicates of both events.
3. Deliver the events in reversed order in a separate execution.
4. Verify that every event triggers only controlled reevaluation.
5. Verify that authoritative queries determine current condition status.
6. Verify that duplicate or stale events cannot overwrite a newer lifecycle version.
7. Verify that only confirmed final status changes are published.

## 13. Traceability

The new tests must be traceable to:

- WP-05 — Operational-status transition matrix.
- WP-07 — Cross-dimensional invariants.
- WP-10 — `WAITING_APPROVAL`.
- WP-11 — `BLOCKED`.
- WP-17 — Recovery.

They must also be traceable to:

- Reconciliation design v0.2.
- Reconciliation interface amendment v0.2.
- Existing Event Log and Outbox contracts.
- Existing WorkflowService concurrency and idempotency contracts.

## 14. Acceptance criteria

The reconciliation capability is acceptable only when:

1. All applicable existing WorkflowService tests continue to pass.
2. The new unit, integration, concurrency, failure, recovery, and system tests pass.
3. No direct ordinary transition between `WAITING_APPROVAL` and `BLOCKED` is introduced.
4. No intermediate `ACTIVE` state is committed or observable.
5. Both approval and blocker conditions remain independently traceable.
6. Effective reconciliation is atomic and idempotent.
7. Unknown outcomes remain explicitly uncertain.
8. Outbox publication represents only confirmed final state.
9. Event delivery order does not replace authoritative condition evaluation.
10. Concurrent initial conditions from `ACTIVE` are safely serialized.
11. Authorization and component ownership boundaries remain intact.
12. No lifecycle decision WP-01 through WP-17 is weakened.

This document defines required tests; it does not claim that they have been implemented or executed.

## 15. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Adds test coverage for atomic reconciliation of simultaneous approval and blocker conditions. |
| 0.2 | 2026-12-23 | Approved | Adds explicit coverage for concurrent initial conditions from `ACTIVE`, event-triggered reevaluation, authoritative condition queries, event publication, and interface amendment v0.2. |