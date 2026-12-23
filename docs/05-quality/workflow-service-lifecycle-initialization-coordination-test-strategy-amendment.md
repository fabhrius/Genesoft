
# WorkflowService Lifecycle Initialization Coordination Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-lifecycle-initialization-coordination-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-service-lifecycle-initialization-coordination-test-strategy-amendment.md`

---

## 1. Purpose

This amendment defines the tests required to validate coordination between project creation and lifecycle initialization.

It complements:

- `docs/05-quality/workflow-service-test-strategy.md`
- `docs/05-quality/project-service-test-strategy.md`
- `docs/05-quality/orchestrator-test-strategy.md`

It focuses on cross-component coordination and does not replace the individual component test suites.

The objective is to verify that project creation, lifecycle initialization, admission, idempotency, and recovery remain safe under normal, partial, concurrent, and uncertain outcomes.

## 2. Test Scope

The strategy covers:

1. Orchestrator coordination of project submission.
2. ProjectService creation outcome handling.
3. WorkflowService initialization outcome handling.
4. Parent and component operation identity.
5. Project admission restrictions.
6. Project selection behavior.
7. Event-driven continuation and reconciliation.
8. Idempotency and duplicate requests.
9. Failure and recovery behavior.
10. Authorization and security boundaries.
11. Persistence consistency across independent components.

The tests must distinguish component-local guarantees from the parent coordination guarantees.

## 3. Test Principles

All tests must preserve the following principles:

- ProjectService owns project creation.
- WorkflowService owns lifecycle initialization.
- Orchestrator coordinates the multi-step operation.
- No global transaction is assumed.
- Events are notifications, not proof or authorization.
- Project selection does not imply lifecycle readiness.
- Unknown outcomes remain unknown until reconciled.
- No blind retries are allowed.
- No automatic project deletion is allowed.
- Component operation results remain immutable.
- Ordinary project operations require confirmed lifecycle initialization.
- Authorization remains under Orchestrator control.

## 4. Test Environment and Fixtures

The test environment should provide:

- A controllable ProjectService test implementation.
- A controllable WorkflowService test implementation.
- An Orchestrator configured with the existing public submission handler.
- A test EventPublisher and Outbox implementation.
- A controllable event-delivery mechanism.
- A persistent or restartable parent coordination-operation store.
- A trusted execution context fixture.
- Configurable authorization and platform-admission outcomes.
- Fault injection for timeouts, unavailable dependencies, lost responses, and interrupted processes.

Test doubles must expose deterministic control over operation outcomes.

Tests must not depend on live LLM providers or external Git operations.

## 5. Unit Tests — Coordination Logic

### 5.1 Successful Project Submission

Verify that:

1. The Orchestrator authorizes the request.
2. It establishes the parent operation.
3. It invokes ProjectService creation.
4. It verifies project existence.
5. It invokes WorkflowService initialization.
6. It verifies the lifecycle snapshot.
7. It records the parent operation as `READY`.
8. It returns a successful submission outcome.

The test must verify that the initial lifecycle snapshot identifies the created project and contains `INITIATION / ACTIVE`.

### 5.2 Correct Invocation Order

Verify that WorkflowService initialization is never invoked before authoritative project existence is confirmed.

A successful request dispatch to ProjectService is not sufficient.

### 5.3 Component Ownership

Verify that:

- ProjectService receives only project creation responsibilities.
- WorkflowService receives only lifecycle initialization responsibilities.
- Orchestrator performs coordination without implementing either component's business rules.
- No component directly accesses another component's repository.

### 5.4 Parent Operation Identity

Verify that the parent operation identifier, ProjectService operation identifier, and WorkflowService operation identifier remain distinct where the contracts assign distinct identities.

Verify that all applicable identifiers are associated with the same correlation context.

### 5.5 No New Public Operation

Verify that project submission uses the existing `submit_project_request` public operation.

No additional public lifecycle initialization endpoint is exposed through the Orchestrator.

## 6. Unit Tests — Project Admission

### 6.1 Admission Requires Both Confirmations

Verify that ordinary project operations are rejected when:

- Project creation is not confirmed.
- Lifecycle initialization is not confirmed.
- The parent coordination operation is incomplete.
- The parent coordination operation is `RECOVERY_REQUIRED`.
- The parent coordination operation is `FAILED`.
- Lifecycle state is missing.
- Lifecycle state identifies another project.
- An operation outcome remains uncertain.

### 6.2 Successful Admission

Verify that ordinary project operations may proceed only when:

- Project existence is confirmed.
- Lifecycle initialization is confirmed.
- The parent coordination operation is `READY`.
- The lifecycle snapshot identifies the same project.
- Current authorization and operational admission checks succeed.

### 6.3 Project Selection

Verify that selecting a project:

- Does not initialize lifecycle state.
- Does not change lifecycle phase or status.
- Does not change coordination state to `READY`.
- Does not authorize ordinary project operations.
- Does not resume a paused project.

A selected but uninitialized project must fail the admission check.

### 6.4 No Implicit Initialization

Verify that an ordinary project operation encountering `WORKFLOW_NOT_INITIALIZED` does not silently invoke `initialize_workflow`.

Only the explicit submission or authorized recovery flow may request initialization.

### 6.5 Diagnostic and Recovery Operations

Verify that authorized diagnostic and recovery operations can use their designated paths without incorrectly admitting ordinary project work.

Their authorization requirements must remain enforced.

## 7. Unit Tests — ProjectService Outcomes

Verify the following scenarios:

| Scenario | Expected behavior |
|---|---|
| `SUCCESS` with project snapshot | Verify project identity and continue. |
| `REJECTED` | Do not initialize lifecycle. |
| `FAILED` | Do not initialize lifecycle. |
| `UNKNOWN` | Preserve uncertainty and reconcile original operation. |
| Missing snapshot on successful creation | Treat as inconsistent result; do not initialize without confirmed identity and existence. |
| Duplicate equivalent request | Reconcile or return original creation outcome. |
| Same idempotency key with different request | Reject incompatible reuse. |

A missing or inconsistent result must never be converted into fabricated project information.

## 8. Unit Tests — WorkflowService Outcomes

Verify the following scenarios:

| Scenario | Expected behavior |
|---|---|
| `SUCCESS` with valid initial snapshot | Confirm initialization and continue. |
| `REJECTED` | Record known initialization rejection. |
| `FAILED` | Record known initialization failure. |
| `UNKNOWN` | Inspect original operation and authoritative state. |
| Missing snapshot on `SUCCESS` | Treat as inconsistent outcome; do not admit project. |
| Snapshot for another project | Reject the result as inconsistent. |
| Wrong initial phase or status | Reject readiness confirmation. |
| Missing policy reference | Do not mark parent operation ready. |
| Duplicate initialization | Reconcile the existing state without duplicate initialization history. |

The Orchestrator must not attempt to repair an invalid lifecycle snapshot by directly modifying it.

## 9. Integration Tests — Complete Coordination

### 9.1 Successful End-to-End Submission

Verify the complete sequence:

1. Project creation succeeds.
2. Project existence is confirmed.
3. Lifecycle initialization succeeds.
4. Lifecycle state is confirmed.
5. Parent coordination reaches `READY`.
6. Ordinary project admission succeeds.

### 9.2 Project Creation Failure

Verify that a known ProjectService rejection or failure prevents lifecycle initialization.

### 9.3 Project Creation Unknown

Verify that:

- The parent operation remains unresolved.
- No lifecycle initialization occurs until project existence is confirmed.
- A repeated submission reconciles the original operation.
- A second project is not created.

### 9.4 Initialization Failure After Project Creation

Verify that:

- The project remains persisted.
- The parent operation is not `READY`.
- Ordinary project operations are denied.
- The project is not automatically deleted.
- The parent operation retains both component operation references.
- Recovery can resume through the authorized path.

### 9.5 Initialization Unknown

Verify that:

- The parent operation remains `RECOVERY_REQUIRED`.
- Ordinary project operations are denied.
- The original WorkflowService operation is inspected.
- A lost response does not cause duplicate initialization.
- A confirmed existing initialization allows the parent operation to reconcile to `READY`.

### 9.6 Initialization Already Exists

Verify that an existing lifecycle state is not overwritten and no second initial history record is created.

### 9.7 Cross-Component Persistence Boundaries

Verify that ProjectService and WorkflowService each commit their own local records consistently.

Verify that the test does not assume a transaction spanning both services.

## 10. Event Tests

### 10.1 Project-Created Event

Verify that receipt of a project-created event:

- Can trigger continuation or reconciliation.
- Does not directly authorize lifecycle initialization.
- Causes authoritative ProjectService verification.
- Is correlated with the appropriate parent operation when possible.

### 10.2 Duplicate Events

Verify that repeated delivery of the same event does not create duplicate initialization operations or history records.

### 10.3 Delayed Events

Verify that a delayed event does not cause the Orchestrator to overwrite a newer coordination state.

### 10.4 Event Without Matching Parent Operation

Verify that an event without a resolvable parent operation cannot independently create or initialize a project.

It may be recorded or handled through an explicitly defined reconciliation path.

### 10.5 Event Publication Uncertainty

Verify that an Outbox publication delay does not cause duplicate project creation or lifecycle initialization.

The authoritative component operation records remain the basis for reconciliation.

## 11. Idempotency and Concurrency Tests

### 11.1 Duplicate Submission

Concurrent equivalent `submit_project_request` calls using the same idempotency key must not create multiple projects.

### 11.2 Incompatible Duplicate Submission

Reusing an idempotency key with different request content must be rejected.

### 11.3 Concurrent Initialization Attempts

Concurrent initialization attempts for the same project must not create multiple lifecycle states or duplicate initialization history.

WorkflowService remains responsible for enforcing initialization idempotency.

### 11.4 Parent Operation Recovery

Restarting the Orchestrator must preserve enough information to identify:

- The parent operation.
- The project identifier, if known.
- The ProjectService operation.
- The WorkflowService operation, if known.
- The last confirmed coordination step.
- Any unresolved outcome.

### 11.5 Concurrent Event and Request Processing

A project-created event and a repeated user submission processed concurrently must not initiate conflicting duplicate work.

The parent coordination mechanism must serialize or safely reconcile the logical operation.

## 12. Recovery and Fault-Injection Tests

The following fault points must be tested:

1. Orchestrator stops before ProjectService invocation.
2. ProjectService persists the project but the response is lost.
3. ProjectService persists the project and Outbox intent but event delivery is delayed.
4. Orchestrator stops after confirming project existence but before lifecycle initialization.
5. WorkflowService persists initialization but the response is lost.
6. WorkflowService persists initialization but event delivery is delayed.
7. Orchestrator stops after receiving successful initialization but before recording parent `READY`.
8. A component becomes temporarily unavailable during reconciliation.
9. ProjectService and WorkflowService return inconsistent or unavailable information.
10. Parent operation persistence is interrupted.

For each scenario, verify:

- No duplicate project is created.
- No duplicate lifecycle state is created.
- Unknown outcomes remain explicit.
- Ordinary project admission remains denied while unresolved.
- Recovery queries authoritative component state.
- Recovery does not directly modify component-owned persistence.
- No automatic project deletion occurs.
- The parent operation reaches `READY` only after successful reconciliation.

## 13. Security and Authorization Tests

Verify that:

- Unauthorized callers cannot submit projects.
- Agents cannot directly initialize lifecycle state.
- Project-created events cannot authorize initialization.
- Project identifiers do not act as authorization capabilities.
- Correlation and idempotency identifiers do not grant authorization.
- The trusted execution context is supplied through the authorized platform boundary.
- Recovery operations require the applicable authorization.
- Ordinary operations cannot bypass the admission gate through an alternate component entry point.

Test attempts to invoke ProjectService or WorkflowService through unsupported direct paths where the platform architecture requires Orchestrator mediation.

## 14. Failure and Error Semantics Tests

Verify that:

- `UNKNOWN` is never translated automatically into `FAILED`.
- A known failure is not represented as success.
- A partial multi-step outcome is not represented as a fully operational project.
- A missing lifecycle snapshot is not interpreted as the default initial state.
- A successful initialization result is associated with the correct operation.
- Component results are not rewritten to represent later parent coordination outcomes.
- Unavailable dependencies do not result in fabricated confirmation.

## 15. Observability and Audit Tests

Verify that the coordination record preserves:

- Parent operation identity.
- Project identifier.
- ProjectService operation identifier.
- WorkflowService operation identifier.
- Correlation and causation references.
- Authorization decision reference.
- Coordination state.
- Confirmed steps.
- Uncertain outcomes.
- Recovery attempts.
- Final result.

Verify that logs and diagnostics do not expose secrets or protected request information.

## 16. Regression Requirements

The amendment must not weaken existing tests for:

- ProjectService creation idempotency.
- ProjectService project identity and administrative consistency.
- WorkflowService initialization idempotency.
- Initial lifecycle state `INITIATION / ACTIVE`.
- Lifecycle policy assignment.
- Lifecycle operation history.
- WorkflowService operation recovery.
- Orchestrator authorization.
- Orchestrator operational admission.
- Platform Emergency Stop.
- Event Log and Transactional Outbox behavior.

No changes to WP-01 through WP-17 are introduced.

## 17. Acceptance Criteria

The coordination implementation is acceptable when:

1. The existing project-submission operation coordinates both component operations.
2. Project creation and lifecycle initialization retain independent ownership.
3. Lifecycle initialization occurs only after project existence is confirmed.
4. Ordinary project operations remain blocked until both outcomes are confirmed.
5. Project selection cannot bypass lifecycle readiness.
6. Duplicate requests and events do not create duplicate projects or lifecycle states.
7. Unknown outcomes are reconciled before retry.
8. Recovery preserves component operation identities and parent coordination history.
9. No global transaction or automatic project deletion is assumed.
10. Authorization remains centralized through the Orchestrator.
11. All component-specific regression requirements remain satisfied.

This document defines a test strategy. It does not assert that implementation tests have been executed or passed.
