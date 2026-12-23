# WorkflowService — Blocker Registration and Resolution Integration Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-blocker-integration-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

## 1. Purpose

This document defines the architecture for registering, verifying, maintaining, and resolving project-level lifecycle blockers using authoritative information from other platform components.

It resolves implementation clarification 29.4 in `workflow-service-interface.md` v0.3.

The design preserves the approved WP-01 through WP-17 decisions and the previously approved simultaneous approval and blocker reconciliation mechanism.

## 2. Architectural Principles

1. WorkflowService is the sole owner of project-level lifecycle blocker records.
2. The originating component remains the authoritative owner of the underlying business condition.
3. Source components provide facts and authoritative evidence, not project lifecycle decisions.
4. WorkflowService determines whether a verified source condition constitutes a project-level blocker.
5. Events trigger reevaluation but do not establish the current authoritative condition.
6. Blocker registration and resolution require authoritative source verification.
7. Multiple project-level blockers may coexist.
8. Resolving one blocker does not automatically return the project to `ACTIVE`.
9. Unavailable, inconsistent, and unknown outcomes remain explicit.
10. No global transaction is assumed across WorkflowService and source components.
11. Orchestrator remains responsible for effective authorization.
12. WorkflowService must not access another component's persistence directly.

## 3. Ownership Boundaries

### 3.1 WorkflowService

WorkflowService owns:

- Project-level blocker identities and records.
- The relationship between a blocker and its originating source condition.
- Project-level blocker classification.
- Evaluation of whether a source condition prevents ordinary project progression.
- Lifecycle consequences of blocker registration and resolution.
- Blocker history and idempotency.
- Reconciliation of project operational status.
- Recovery of incomplete blocker operations.

WorkflowService does not own the underlying source condition.

### 3.2 Originating Components

An originating component owns:

- The business entity or operation associated with the condition.
- The authoritative state of that entity or operation.
- The source condition identity.
- The source condition's current status and version.
- Evidence supporting the condition.
- Evidence establishing resolution.
- Source-side history and recovery.

Examples include:

- TaskService: task-level blockers.
- ExecutionController: execution conditions that prevent safe continuation.
- ArtifactRepository: artifact integrity or availability conditions.
- Other approved components: future domain-specific blocking conditions.

A component must not change project lifecycle state directly.

### 3.3 WorkflowCoordinator

WorkflowCoordinator may coordinate follow-up actions after blocker changes.

It must not:

- Create project-level blocker records directly.
- Infer source condition status from event payloads.
- Resolve blockers based solely on agent reports.
- Modify WorkflowService persistence.
- Independently decide project lifecycle status.

### 3.4 Orchestrator

Orchestrator remains responsible for effective authorization and operational admission.

It authorizes the permitted integration path and ensures applicable platform restrictions are respected.

A source component's ability to report its own state does not grant it permission to perform arbitrary project lifecycle operations.

## 4. Core Integration Model

The integration uses three distinct mechanisms:

1. **Source notification:** an event indicates that a relevant condition may have changed.
2. **Authoritative verification:** WorkflowService queries the originating component through a narrow, source-specific read contract.
3. **Lifecycle application:** WorkflowService records the verified condition and evaluates its project-level consequences.

These mechanisms must not be collapsed into one event-driven state update.

## 5. Source Condition Identity

Every source condition must have a stable identity within its authoritative component.

The logical identity consists of:

- Originating component.
- Source condition type.
- Source object identity.
- Source condition identity.

The identity must remain stable while the same logical condition evolves.

A new independent condition must have a distinct identity.

A source condition identity must not be inferred from a human-readable description.

## 6. Source Notifications

Source components publish relevant domain events through the common EventPublisher infrastructure.

A notification should identify:

- Event identity.
- Source component.
- Source object.
- Source condition identity.
- Project identity, when available.
- Source revision or version, when available.
- Correlation and causation references.
- Event occurrence time.

The event indicates that authoritative state may have changed.

It does not establish that the condition is currently active or resolved.

Events must be processed idempotently.

Duplicate, delayed, or out-of-order events must not produce duplicate logical blocker records or overwrite newer verified source state.

## 7. Authoritative Verification

WorkflowService uses narrow source-specific query adapters.

Each adapter queries the originating component's public application boundary or an explicitly approved internal read contract.

The adapter must verify:

- Source object identity.
- Source condition identity.
- Project association.
- Current condition status.
- Source revision or version.
- Evidence identity.
- Evidence consistency requirements.

The adapter must preserve the distinction between:

- Verified active condition.
- Verified resolved condition.
- Source condition not found.
- Source unavailable.
- Source information inconsistent.
- Outcome unknown.

A missing condition must not automatically be interpreted as resolved.

A source timeout must not establish resolution.

An old event must not override newer authoritative state.

## 8. Project-Level Blocker Classification

A verified source condition does not automatically become a project-level blocker.

WorkflowService applies the assigned lifecycle policy and relevant project context to determine whether the condition prevents ordinary project progression.

The classification must consider:

- Whether the condition affects the current or required future workflow.
- Whether it prevents an ordinary project action.
- Whether the condition is already represented by an existing project-level blocker.
- Whether it is merely a task-level or execution-level condition.
- Whether the applicable policy identifies it as blocking.
- Whether sufficient authoritative evidence exists.

An agent report may help identify a possible condition, but cannot establish a project-level blocker.

A non-blocking source condition may be retained as a diagnostic or workflow coordination observation without changing project operational status.

## 9. Blocker Registration

When a condition is verified as active and classified as project-blocking, WorkflowService creates or updates the corresponding project-level blocker record.

The operation must:

1. Verify the project exists and its lifecycle is initialized.
2. Verify source identity and current condition state.
3. Evaluate project-level blocking semantics.
4. Detect an existing record for the same source condition.
5. Preserve the source evidence reference and version.
6. Create the blocker record if no corresponding active record exists.
7. Preserve the existing blocker identity when updating the same logical condition.
8. Reevaluate project lifecycle invariants.
9. Apply an operational-status change only when permitted and required.
10. Persist blocker changes, lifecycle state, history, operation outcome, and Outbox intent atomically within WorkflowService.

A duplicate notification must not create a second active blocker for the same source condition.

A changed source revision must trigger verification and reevaluation rather than blindly replacing the stored evidence.

## 10. Blocker Resolution

A blocker may be resolved only after the originating component establishes authoritative resolution.

The resolution process must:

1. Identify the existing project-level blocker.
2. Verify the originating source condition.
3. Obtain authoritative resolution evidence.
4. Verify source identity and relevant version information.
5. Ensure that the resolution refers to the same logical source condition.
6. Persist the blocker as `RESOLVED`.
7. Preserve resolution evidence and timestamp.
8. Reevaluate all remaining project-level blockers.
9. Reevaluate pending blocking approvals and relevant lifecycle conditions.
10. Reconcile the project operational status through the approved lifecycle rules.

An agent report, task assignment change, cancellation request, timeout, or event notification alone is insufficient to establish resolution.

A blocker must not be deleted to represent resolution.

Historical blocker records remain preserved.

## 11. TaskService Integration

TaskService remains authoritative for task status and task-level blockers.

A task in `BLOCKED` does not automatically make its project `BLOCKED`.

WorkflowService must evaluate whether the task condition prevents ordinary project progression.

Examples:

- A blocked optional task that does not prevent other required work need not create a project-level blocker.
- A blocked mandatory task that prevents a required phase transition may justify a project-level blocker.
- Resolution of a task blocker requires authoritative confirmation from TaskService.
- TaskService remains responsible for moving the task to `READY` or `PENDING` according to its own rules.

WorkflowService must not modify task state.

## 12. ExecutionController Integration

ExecutionController remains authoritative for technical execution state.

An execution timeout or unknown outcome must not be treated as confirmed termination or resolution.

A condition affecting project progression may be registered as a project-level blocker only when:

- The execution condition is verified.
- Its relationship to the project is established.
- The applicable lifecycle policy identifies its impact as blocking.
- The required evidence consistency is available.

ExecutionController remains responsible for execution cancellation, termination evidence, and recovery.

WorkflowService must not terminate processes or release resources.

## 13. Multiple Blockers

A project may have multiple independent active blockers.

Each blocker is tracked separately.

Resolving one blocker must not resolve another blocker merely because both have the same category or description.

The project remains `BLOCKED` while at least one verified active blocker prevents ordinary progression, subject to the approved reconciliation rules for simultaneous approval conditions.

## 14. Lifecycle Status Reconciliation

Blocker registration and resolution must use the approved lifecycle transition matrix.

In particular:

- An active project-blocking condition may require `ACTIVE → BLOCKED`.
- Resolving all active blockers may permit `BLOCKED → ACTIVE`, provided all other lifecycle conditions allow it.
- If a required approval is still pending, the project must not become effectively active for ordinary work.
- Direct `WAITING_APPROVAL ↔ BLOCKED` transitions remain prohibited.
- When approval and blocker conditions coexist, the approved atomic reconciliation mechanism must be used.
- Intermediate `ACTIVE` states in a composed reconciliation must never be committed or exposed.

Blocker state and approval state remain independently recorded.

## 15. Event and Query Consistency

Events are triggers for authoritative reevaluation.

The authoritative source query determines the current condition.

The implementation must account for:

- Duplicate event delivery.
- Delayed event delivery.
- Out-of-order event delivery.
- Source version changes.
- Source unavailability.
- Event publication uncertainty.
- Source query uncertainty.
- Concurrent blocker operations.

An event consumer must not overwrite newer verified information with an older event.

Where source-version comparison is available, the adapter must use it.

Where the source cannot establish sufficient consistency, WorkflowService must preserve uncertainty.

## 16. Idempotency and Concurrency

Blocker registration and resolution operations must support idempotency.

The idempotency identity must distinguish:

- The logical source condition.
- The requested operation.
- The source revision or relevant evidence identity.
- The request fingerprint.

The same logical source condition must not produce duplicate active project-level blockers.

Optimistic concurrency must protect lifecycle state and blocker persistence.

A stale lifecycle version must not overwrite a newer state.

A repeated equivalent operation must return the previously established logical outcome.

An incompatible reuse of an idempotency key must be rejected.

## 17. Local Transaction Boundary

Each effective WorkflowService blocker operation must atomically persist, as applicable:

- Project-level blocker record.
- Blocker status and evidence references.
- Lifecycle operational status.
- Lifecycle version.
- Immutable lifecycle history.
- Operation outcome and idempotency record.
- Transactional Outbox publication intent.

No transaction is assumed across WorkflowService and the originating component.

If the local commit outcome is uncertain, the operation must remain `UNKNOWN` until reconciled.

## 18. Recovery

Recovery must:

1. Inspect incomplete blocker operations.
2. Inspect persisted blocker records.
3. Inspect current lifecycle state and version.
4. Re-query the authoritative source when required.
5. Compare source evidence and revisions.
6. Detect duplicate or inconsistent source-condition associations.
7. Reconcile only when authoritative evidence establishes the result.
8. Preserve `UNKNOWN` when the outcome cannot be established.
9. Avoid duplicate history and events.
10. Reevaluate lifecycle status using the approved reconciliation rules.

Recovery must not assume that a missing source record means resolution.

Recovery must not automatically convert an inconsistent project state into `ACTIVE`.

## 19. Security and Trust Boundaries

Source identity must be established by trusted platform integration context.

WorkflowService must not trust arbitrary source identity fields supplied by agents or untrusted callers.

Source evidence must be associated with an authorized component and project scope.

Blocker operations must preserve the relevant authorization decision and correlation references.

Agents may recommend that a condition be investigated. They cannot register, resolve, or authorize project-level blockers directly.

No secrets or unnecessary sensitive information may be stored in blocker records, events, or diagnostics.

## 20. Implementation Boundaries

The MVP requires:

- Stable source-condition identities.
- Narrow source-specific verification adapters.
- Event-triggered reevaluation.
- Authoritative source verification.
- Policy-based project-level blocker classification.
- Idempotent blocker registration and resolution.
- Atomic local persistence.
- Lifecycle status reconciliation.
- Explicit uncertainty and recovery.

The MVP does not require:

- Direct cross-component database access.
- A generic unrestricted blocker-management plugin system.
- Distributed transactions.
- Automatic inference of project blockers from all task blockers.
- Agent-controlled blocker state.
- Automatic resolution based on event payloads.
- Deletion of historical blocker records.

## 21. Relationship with Existing Documents

This document supplements:

- `workflow-service-design.md`
- `workflow-service-design-amendment.md` v0.2
- `workflow-service-interface.md` v0.3
- `workflow-service-lifecycle-policies-amendment.md`
- `workflow-service-condition-reconciliation-design.md` v0.2
- `workflow-service-evidence-consistency-design.md` v0.1
- `task-service-interface.md`
- `execution-controller-interface.md`
- `event-infrastructure-design.md`

It resolves the architectural approach for implementation clarification 29.4.

It does not modify WP-01 through WP-17 or the approved status transition matrix.

## 22. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines source-owned blocker evidence, authoritative verification, project-level classification, registration, resolution, event integration, and recovery. |