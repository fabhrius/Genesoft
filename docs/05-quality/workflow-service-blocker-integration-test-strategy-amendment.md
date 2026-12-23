# WorkflowService — Blocker Registration and Resolution Integration Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-blocker-integration-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

**Related design:** `workflow-service-blocker-integration-design.md` v0.1

**Related interface:** `workflow-service-blocker-integration-interface-amendment.md` v0.1

## 1. Purpose

This amendment defines the additional test coverage required for project-level blocker registration and resolution integration.

It supplements the existing WorkflowService test strategy.

It does not replace existing tests or modify WP-01 through WP-17.

## 2. Test Objectives

The tests must demonstrate that:

1. WorkflowService owns project-level blocker records.
2. Source components retain ownership of underlying business conditions.
3. Events trigger verification rather than establish truth.
4. Only authoritative evidence can establish active or resolved conditions.
5. Project-level blocker classification remains a WorkflowService responsibility.
6. Task-level blockers do not automatically become project-level blockers.
7. Multiple blockers remain independently tracked.
8. Blocker resolution does not automatically imply project activation.
9. Lifecycle reconciliation preserves the approved transition matrix.
10. Unknown, unavailable, and inconsistent outcomes remain explicit.
11. Idempotency, concurrency, and recovery preserve blocker integrity.
12. Orchestrator retains effective authorization authority.

## 3. Unit Tests — Source Condition Identity

- BI-UT-001: Accept a valid source condition reference.
- BI-UT-002: Reject an empty source component identifier.
- BI-UT-003: Reject an empty source object identifier.
- BI-UT-004: Reject an empty condition type.
- BI-UT-005: Reject an empty condition identifier.
- BI-UT-006: Ensure distinct logical conditions have distinct identities.
- BI-UT-007: Preserve identity when the same condition changes source version.
- BI-UT-008: Reject a source reference from an unregistered component.
- BI-UT-009: Verify that a source reference does not grant authorization.
- BI-UT-010: Verify that a human-readable description cannot replace source condition identity.

## 4. Unit Tests — Source Verification

- BI-UT-011: Accept a verified active source condition.
- BI-UT-012: Accept a verified resolved source condition.
- BI-UT-013: Preserve `NOT_FOUND` distinctly from `RESOLVED`.
- BI-UT-014: Preserve `UNAVAILABLE`.
- BI-UT-015: Preserve `INCONSISTENT`.
- BI-UT-016: Preserve `UNKNOWN`.
- BI-UT-017: Reject an evidence result for another project.
- BI-UT-018: Reject an evidence result for another source condition.
- BI-UT-019: Reject an invalid source version.
- BI-UT-020: Reject an invalid evidence reference.
- BI-UT-021: Reject a naive timestamp.
- BI-UT-022: Ensure a timeout cannot establish resolution.
- BI-UT-023: Ensure an old source revision cannot overwrite a newer verified revision.
- BI-UT-024: Ensure a source result cannot establish project lifecycle status.

## 5. Unit Tests — Project-Level Classification

- BI-UT-025: Classify a verified project-blocking condition.
- BI-UT-026: Classify a verified non-blocking condition.
- BI-UT-027: Preserve `REQUIRES_REVIEW`.
- BI-UT-028: Preserve `UNKNOWN`.
- BI-UT-029: Reject classification without authoritative verification.
- BI-UT-030: Reject classification against an incorrect policy reference.
- BI-UT-031: Reject classification against an obsolete lifecycle version.
- BI-UT-032: Ensure task-level `BLOCKED` does not automatically imply project-level `BLOCKED`.
- BI-UT-033: Ensure an optional task condition may remain non-blocking.
- BI-UT-034: Ensure a mandatory task condition may be classified as project-blocking when policy and evidence establish the impact.
- BI-UT-035: Ensure an agent report cannot establish a project-blocking classification.

## 6. Unit Tests — Blocker Registration

- BI-UT-036: Register a verified active project blocker.
- BI-UT-037: Reject registration when source status is `RESOLVED`.
- BI-UT-038: Reject registration when source status is `NOT_FOUND`.
- BI-UT-039: Reject registration when source status is `UNAVAILABLE`.
- BI-UT-040: Reject registration when source status is `UNKNOWN`.
- BI-UT-041: Reject registration for `NON_BLOCKING` classification.
- BI-UT-042: Reject registration for `REQUIRES_REVIEW`.
- BI-UT-043: Detect an existing blocker for the same source condition.
- BI-UT-044: Preserve blocker identity for the same logical source condition.
- BI-UT-045: Permit distinct source conditions to create distinct blockers.
- BI-UT-046: Preserve source evidence and version.
- BI-UT-047: Reject stale lifecycle version.
- BI-UT-048: Reject mismatched project identities.
- BI-UT-049: Reject mismatched source condition identities.

## 7. Unit Tests — Blocker Resolution

- BI-UT-050: Resolve a blocker after authoritative source confirmation.
- BI-UT-051: Reject resolution when source status remains `ACTIVE`.
- BI-UT-052: Reject resolution when source status is `NOT_FOUND` without an approved source-specific semantic rule.
- BI-UT-053: Reject resolution when source status is `UNAVAILABLE`.
- BI-UT-054: Reject resolution when source status is `INCONSISTENT`.
- BI-UT-055: Reject resolution when source status is `UNKNOWN`.
- BI-UT-056: Reject a resolution request for a different source condition.
- BI-UT-057: Preserve resolution evidence.
- BI-UT-058: Preserve the original blocker record and history.
- BI-UT-059: Reject resolution of an unknown blocker identifier.
- BI-UT-060: Reject stale lifecycle version.
- BI-UT-061: Ensure a resolved blocker cannot be treated as active without a new verified operation.
- BI-UT-062: Ensure a blocker is not deleted to represent resolution.

## 8. Unit Tests — Multiple Blockers and Lifecycle Reconciliation

- BI-UT-063: Preserve multiple independent active blockers.
- BI-UT-064: Resolve one blocker while another remains active.
- BI-UT-065: Keep project status `BLOCKED` while any verified progression-blocking blocker remains.
- BI-UT-066: Permit `BLOCKED → ACTIVE` only after all project-blocking blockers are resolved and remaining conditions permit it.
- BI-UT-067: Prevent direct `WAITING_APPROVAL → BLOCKED`.
- BI-UT-068: Prevent direct `BLOCKED → WAITING_APPROVAL`.
- BI-UT-069: Use the approved atomic reconciliation mechanism when approval and blocker conditions coexist.
- BI-UT-070: Ensure intermediate `ACTIVE` in composed reconciliation is never committed or exposed.
- BI-UT-071: Preserve independently recorded approval and blocker conditions.
- BI-UT-072: Ensure a blocker resolution does not bypass pending blocking approvals.
- BI-UT-073: Ensure a blocker registration does not resolve or cancel an approval.

## 9. Integration Tests — TaskService Adapter

- BI-IT-001: Query the authoritative task snapshot through the approved TaskService contract.
- BI-IT-002: Verify task and project identity.
- BI-IT-003: Verify current task status.
- BI-IT-004: Verify active task blocker identity.
- BI-IT-005: Preserve task version.
- BI-IT-006: Detect task blocker resolution from authoritative TaskService state.
- BI-IT-007: Do not modify TaskService state.
- BI-IT-008: Do not infer project lifecycle status from task status alone.
- BI-IT-009: Preserve unavailable TaskService outcomes.
- BI-IT-010: Preserve inconsistent task evidence.
- BI-IT-011: Preserve unknown task operation outcomes.
- BI-IT-012: Verify that task unblock transitions remain owned by TaskService.

## 10. Integration Tests — ExecutionController Adapter

- BI-IT-013: Query authoritative execution state.
- BI-IT-014: Verify execution and project identity.
- BI-IT-015: Preserve execution version or source revision.
- BI-IT-016: Distinguish confirmed termination from timeout.
- BI-IT-017: Distinguish confirmed termination from unknown outcome.
- BI-IT-018: Reject resolution based solely on a cancellation request.
- BI-IT-019: Reject resolution based solely on a timeout.
- BI-IT-020: Preserve unresolved execution uncertainty.
- BI-IT-021: Ensure WorkflowService does not terminate processes.
- BI-IT-022: Ensure WorkflowService does not release resources or workspaces.

## 11. Integration Tests — Event Processing

- BI-IT-023: Accept a valid persisted source notification.
- BI-IT-024: Reject an event with an invalid contract.
- BI-IT-025: Reject an event from an unregistered source.
- BI-IT-026: Treat the event as a reevaluation trigger.
- BI-IT-027: Verify source state before registering a blocker.
- BI-IT-028: Verify source state before resolving a blocker.
- BI-IT-029: Process duplicate events idempotently.
- BI-IT-030: Process delayed events without overwriting newer source state.
- BI-IT-031: Process out-of-order events using authoritative source state.
- BI-IT-032: Preserve event correlation and causation.
- BI-IT-033: Preserve event processing uncertainty.
- BI-IT-034: Reuse the common Event Log and Outbox.
- BI-IT-035: Ensure event payloads do not directly authorize lifecycle changes.

## 12. Integration Tests — Persistence and Transaction Semantics

- BI-IT-036: Persist blocker record and lifecycle state atomically.
- BI-IT-037: Persist blocker history and operation outcome atomically.
- BI-IT-038: Persist Outbox publication intent in the same local transaction.
- BI-IT-039: Roll back all local changes after a confirmed transaction failure.
- BI-IT-040: Preserve `UNKNOWN` after an uncertain commit outcome.
- BI-IT-041: Prevent partially committed lifecycle state from being exposed.
- BI-IT-042: Enforce optimistic lifecycle concurrency.
- BI-IT-043: Reject incompatible idempotency-key reuse.
- BI-IT-044: Return the established result for an equivalent repeated request.
- BI-IT-045: Prevent duplicate active blocker records for one logical source condition.
- BI-IT-046: Preserve blocker history after resolution.
- BI-IT-047: Verify that no cross-component transaction is assumed.

## 13. Recovery Tests

- BI-RC-001: Inspect incomplete blocker registration operations.
- BI-RC-002: Inspect incomplete blocker resolution operations.
- BI-RC-003: Re-query authoritative source state when required.
- BI-RC-004: Preserve `UNKNOWN` when source verification remains uncertain.
- BI-RC-005: Reconcile a confirmed local commit without duplicating blocker records.
- BI-RC-006: Reconcile a confirmed uncommitted operation safely.
- BI-RC-007: Avoid duplicate history and event publication intent.
- BI-RC-008: Preserve source-condition identity during recovery.
- BI-RC-009: Do not interpret a missing source record as resolved without an approved rule.
- BI-RC-010: Do not automatically convert inconsistent lifecycle state to `ACTIVE`.
- BI-RC-011: Reconcile lifecycle status after authoritative blocker verification.
- BI-RC-012: Preserve simultaneous approval and blocker conditions during recovery.

## 14. Security and Authorization Tests

- BI-SE-001: Reject untrusted source component identity.
- BI-SE-002: Reject an agent-provided source verification result.
- BI-SE-003: Reject direct agent blocker registration.
- BI-SE-004: Reject direct agent blocker resolution.
- BI-SE-005: Verify Orchestrator authorization for state-changing integration operations.
- BI-SE-006: Verify project scope restrictions.
- BI-SE-007: Verify Emergency Stop restrictions.
- BI-SE-008: Verify that source references do not grant authorization.
- BI-SE-009: Prevent direct access to source component persistence.
- BI-SE-010: Prevent secret values from entering blocker records or events.

## 15. System and Acceptance Tests

### 15.1 Task Blocker That Does Not Block the Project

Given a project with multiple tasks:

- One optional task becomes `BLOCKED`.
- TaskService publishes a relevant event.
- WorkflowService verifies the authoritative task state.
- The lifecycle policy determines that the condition does not prevent ordinary project progression.
- Verify that no project-level blocker is registered solely because the task is blocked.
- Verify that the task remains owned by TaskService.

### 15.2 Mandatory Task Blocker

Given a mandatory task required for the next project phase:

- TaskService confirms that the task is `BLOCKED`.
- WorkflowService verifies the task condition and policy relationship.
- Verify that the condition is classified as project-blocking when required progression is prevented.
- Verify that the project blocker record references the authoritative task evidence.
- Verify that the project status follows the approved transition rules.

### 15.3 Authoritative Task Resolution

Given an active project-level blocker originating from a task:

- TaskService confirms the corresponding task condition is resolved.
- WorkflowService verifies the same source condition identity.
- WorkflowService resolves the project-level blocker.
- Verify that blocker history remains preserved.
- Verify that other active blockers are reevaluated.
- Verify that the project returns to `ACTIVE` only when all required conditions permit it.

### 15.4 Multiple Independent Blockers

Given a project with two independent active blockers:

- Resolve the first source condition.
- Verify that only its corresponding blocker is resolved.
- Verify that the second blocker remains active.
- Verify that the project remains `BLOCKED` while the second condition still prevents progression.
- Resolve the second source condition.
- Verify that lifecycle reconciliation occurs only after authoritative verification.

### 15.5 Event Without Source Verification

Given an event claiming that a blocker has been resolved:

- Deliver the event to WorkflowService.
- Verify that the event triggers an authoritative source query.
- Make the source report that the condition remains active.
- Verify that the blocker remains active.
- Verify that the event payload is not treated as proof of resolution.

### 15.6 Source Unavailability

Given an active project blocker and an unavailable source component:

- Request blocker resolution.
- Verify that WorkflowService preserves the existing blocker.
- Verify that the result is unavailable or unknown as appropriate.
- Verify that the project does not become `ACTIVE` based on an unverified resolution.
- Restore the source and perform authoritative reevaluation.

### 15.7 Delayed and Out-of-Order Events

Given two notifications for different source revisions:

- Deliver the newer event first.
- Deliver the older event afterwards.
- Verify that the older event cannot overwrite newer verified state.
- Verify that source revision and condition identity remain traceable.

### 15.8 Simultaneous Approval and Blocker Conditions

Given a project waiting for a blocking approval:

- Register an independent verified project blocker.
- Verify that both conditions remain independently recorded.
- Resolve the approval while the blocker remains active.
- Verify the approved atomic status reconciliation.
- Verify that the intermediate `ACTIVE` state is never exposed.
- Resolve the blocker.
- Verify that the project remains subject to all remaining lifecycle conditions.

### 15.9 Uncertain Execution Outcome

Given an execution with an unknown termination outcome:

- Publish an execution-related notification.
- Query ExecutionController.
- Verify that `UNKNOWN` is preserved.
- Verify that WorkflowService does not register resolution.
- Verify that resources and workspace ownership remain with their respective components.

### 15.10 Recovery After Interruption

Given an interrupted blocker registration or resolution operation:

- Restart the platform.
- Inspect the persisted WorkflowService operation.
- Query the authoritative source if necessary.
- Reconcile only when evidence establishes the result.
- Verify that no duplicate blocker, lifecycle transition, history record, or event intent is created.

## 16. Traceability

| Requirement | Test coverage |
|---|---|
| Source condition identity | BI-UT-001 to BI-UT-010 |
| Source verification | BI-UT-011 to BI-UT-024 |
| Project-level classification | BI-UT-025 to BI-UT-035 |
| Blocker registration | BI-UT-036 to BI-UT-049 |
| Blocker resolution | BI-UT-050 to BI-UT-062 |
| Multiple blockers and reconciliation | BI-UT-063 to BI-UT-073 |
| TaskService integration | BI-IT-001 to BI-IT-012 |
| ExecutionController integration | BI-IT-013 to BI-IT-022 |
| Event processing | BI-IT-023 to BI-IT-035 |
| Persistence and transactions | BI-IT-036 to BI-IT-047 |
| Recovery | BI-RC-001 to BI-RC-012 |
| Security and authorization | BI-SE-001 to BI-SE-010 |
| End-to-end behavior | Sections 15.1 to 15.10 |

## 17. Acceptance Criteria

The amendment is considered covered when:

1. Source components remain authoritative for their own conditions.
2. WorkflowService remains authoritative for project-level blocker records.
3. Events trigger verification and are never accepted as proof.
4. Project-level classification is policy-based.
5. Task-level blockers do not automatically block projects.
6. Resolution requires authoritative source confirmation.
7. Multiple blockers remain independently traceable.
8. Status reconciliation follows the approved transition matrix.
9. Approval and blocker conditions remain independently recorded.
10. Unknown, unavailable, and inconsistent outcomes are preserved.
11. Local blocker and lifecycle persistence is atomic.
12. Recovery does not duplicate records or infer resolution.
13. Orchestrator retains effective authorization authority.

This document defines test coverage. It does not assert that tests have been implemented or executed.

## 18. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Adds test coverage for source verification, blocker classification, registration, resolution, event integration, lifecycle reconciliation, and recovery. |