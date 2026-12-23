# WorkflowService — Implementation Plan

**Project:** AI-Software-Development-Team  
**Document:** WorkflowService Implementation Plan  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/06-implementation/workflow-service-implementation-plan.md`

---

## 1. Purpose

This document defines the implementation sequence for `WorkflowService`.

Its purpose is to translate the approved architecture, interfaces, behavioral rules, persistence contracts and test strategies into a set of manageable implementation work packages.

The implementation must:

- Follow the approved architecture and public interfaces.
- Preserve the responsibilities and boundaries of dependent components.
- Implement lifecycle operations incrementally.
- Maintain consistency between operational state, history, operation outcomes and published events.
- Support idempotency, concurrency control and recovery.
- Provide automated tests throughout implementation.
- Avoid introducing new behavior or contracts without an explicit design and approval process.

This plan does not replace any approved design, interface or test strategy document.

## 2. Implementation Principles

### 2.1 Approved contracts are authoritative

Implementation must follow the current approved versions of:

- WorkflowService architecture and design documents.
- WorkflowService public interface and approved amendments.
- WorkflowService test strategy and approved amendments.
- Dependency interface contracts.
- Unit of Work and persistence specifications.
- Lifecycle, evidence, approval, blocker and reconciliation rules.

When documents overlap, their approved amendments and consolidation documents determine the current integrated contract.

Implementation must not revive superseded interpretations.

### 2.2 Incremental implementation

Each work package must produce a coherent, testable increment.

A work package is not complete merely because its classes or interfaces exist. Its implementation and corresponding tests must satisfy its acceptance criteria.

### 2.3 Explicit ownership

WorkflowService owns workflow lifecycle decisions and its own persistent state.

It must not:

- Access another component's database directly.
- Reimplement another component's business rules.
- Bypass authorization enforced by the Orchestrator.
- Treat events as authoritative proof of another component's state.
- Silently substitute missing, unavailable or inconsistent dependency data.

### 2.4 No premature integration

Dependencies must initially be represented through their approved interfaces.

Test doubles may be used for isolated tests. Contract and integration tests must subsequently verify compatibility with the actual implementations.

## 3. Work Package Overview

Implementation is divided into the following work packages:

| ID | Work package | Main outcome |
|---|---|---|
| WP-01 | Project structure and architectural foundations | Component skeleton and dependency boundaries |
| WP-02 | Domain model and internal contracts | Lifecycle, operation and domain types |
| WP-03 | Persistence and Unit of Work | Atomic persistence infrastructure |
| WP-04 | Core lifecycle operations | Basic lifecycle management |
| WP-05 | Approvals, evidence and blockers | Independent condition recording and evaluation |
| WP-06 | Reconciliation and recovery | Consistent operational status reconciliation |
| WP-07 | Events and integration | Outbox publishing and dependency integration |
| WP-08 | End-to-end validation and hardening | Integrated verification and readiness evidence |

The work packages establish the recommended implementation order. Some activities may overlap when their dependencies and contracts are already stable.

## 4. WP-01 — Project Structure and Architectural Foundations

### Objective

Create the WorkflowService implementation skeleton while establishing the approved architectural boundaries.

### Activities

1. Identify the existing project conventions and package structure.
2. Create the WorkflowService module or package.
3. Separate domain, application, ports, adapters and infrastructure responsibilities.
4. Define dependency injection and component construction conventions.
5. Establish test package structure.
6. Configure static analysis and basic automated test execution.
7. Verify that dependencies point in the approved direction.

### Expected structure

The final structure must follow the platform's approved architecture. A conceptual separation is:

- `domain`
- `application`
- `ports`
- `adapters`
- `infrastructure`

This is a responsibility separation, not a requirement to create a specific number of packages or classes.

### Acceptance criteria

- WorkflowService has a clear component boundary.
- Domain and application logic do not depend on infrastructure implementations.
- External dependencies are accessed through approved ports.
- The module can be built and its initial tests executed.
- No direct database access to other components exists.

## 5. WP-02 — Domain Model and Internal Contracts

### Objective

Implement the domain concepts and internal types required by the approved WorkflowService interface.

### Activities

1. Implement project lifecycle phase and operational status representations.
2. Implement lifecycle version and expected-version handling.
3. Implement operation identity and idempotency concepts.
4. Implement operation outcomes and their serialization-compatible representations.
5. Implement approval and blocker domain representations.
6. Implement evidence references and consistency representations.
7. Implement typed dependency query results.
8. Implement domain validation and relevant domain exceptions.
9. Implement immutable request and result types where appropriate.

### Important constraints

- Project phases and operational statuses remain independent dimensions.
- Approval and blocker conditions remain independently recorded.
- There is only one operational status at a time.
- Unavailable and inconsistent dependency information must remain distinguishable from missing information.
- Domain types must not depend on database or messaging implementation details.

### Acceptance criteria

- All required domain types are implemented.
- Domain invariants are covered by unit tests.
- Invalid combinations and unsupported transitions are rejected.
- Serialization preserves the distinctions required by the approved contracts.

## 6. WP-03 — Persistence and Unit of Work

### Objective

Implement the persistence mechanisms required to preserve WorkflowService consistency.

### Activities

1. Define WorkflowService-owned repository implementations.
2. Implement lifecycle state persistence.
3. Implement lifecycle history persistence.
4. Implement approval and blocker persistence.
5. Implement operation outcome and idempotency persistence.
6. Implement reconciliation audit persistence.
7. Implement transactional Outbox persistence.
8. Implement Unit of Work integration.
9. Implement optimistic concurrency using lifecycle versions.
10. Implement the required history retention behavior.

### Atomic consistency requirements

The persistence mechanism must support the approved atomic commit boundaries.

For a lifecycle operation, the applicable changes must be committed consistently, including:

- Final lifecycle state.
- Lifecycle version.
- Relevant history records.
- Reconciliation audit information, when applicable.
- Operation outcome and idempotency information.
- Outbox publication intent.

The implementation must not expose partially committed lifecycle operations.

### Acceptance criteria

- Repository operations respect component ownership.
- Unit of Work provides the required transaction boundary.
- Optimistic concurrency conflicts are detected.
- Failed transactions do not leave partial logical operations.
- Operation outcomes can be reconstructed after interruption.
- Outbox records are committed consistently with their corresponding state changes.
- Persistence and recovery behavior is covered by automated tests.

## 7. WP-04 — Core Lifecycle Operations

### Objective

Implement the fundamental lifecycle operations exposed by WorkflowService.

### Activities

1. Implement project lifecycle initialization.
2. Implement lifecycle state retrieval.
3. Implement supported phase changes.
4. Implement supported operational status changes.
5. Implement expected-version validation.
6. Implement request idempotency.
7. Implement operation outcome recording.
8. Implement lifecycle history recording.
9. Implement the approved authorization context requirements.

### Implementation approach

Start with the simplest lifecycle operations that do not require complex condition reconciliation.

Each operation must follow a consistent application flow:

1. Validate the request and trusted execution context.
2. Resolve idempotency and previous operation outcomes.
3. Load the current lifecycle state.
4. Validate the expected lifecycle version.
5. Apply domain rules.
6. Persist the new state and associated records through Unit of Work.
7. Return the operation result.

The exact sequence must respect the approved operation recovery and concurrency contracts.

### Acceptance criteria

- Supported lifecycle operations work according to the approved interface.
- Unsupported transitions are rejected.
- Stale lifecycle versions cannot overwrite newer state.
- Repeated requests do not duplicate completed logical operations.
- History and operation outcomes remain consistent with lifecycle state.
- All operations respect the authorization boundary.

## 8. WP-05 — Approvals, Evidence and Blockers

### Objective

Implement the independent recording and evaluation of approval, evidence and blocker conditions.

### Activities

1. Implement approval condition recording and updates.
2. Implement approval lifecycle queries through the approved query port.
3. Implement evidence consistency evaluation.
4. Implement exact artifact version reference handling.
5. Implement blocker recording and resolution.
6. Implement blocker dependency integration.
7. Implement conditional prerequisite evaluation using approved policies and configuration.
8. Implement the distinction between missing, unavailable and inconsistent dependency information.
9. Implement the required audit and history records.

### Important constraints

- Approval and blocker conditions must not be collapsed into a single condition record.
- A condition update does not automatically authorize a lifecycle transition.
- Events may trigger reevaluation but do not replace authoritative queries.
- Evidence must be checked against the exact artifact version required by the relevant contract.
- Conditional prerequisites must be evaluated through approved policies and configuration.
- Uncertain dependency outcomes must not be interpreted as successful verification.

### Acceptance criteria

- Approval and blocker conditions can be recorded independently.
- Evidence consistency follows the approved contract.
- Conditional prerequisites are evaluated correctly.
- Missing, unavailable and inconsistent information produce distinguishable outcomes.
- Condition updates are traceable.
- No unauthorized lifecycle transition is performed as a side effect of recording a condition.

## 9. WP-06 — Reconciliation and Recovery

### Objective

Implement the atomic reconciliation of operational status when multiple conditions affect the same workflow.

### Activities

1. Implement the reconciliation request and result contract.
2. Evaluate current authoritative lifecycle conditions.
3. Determine the required final operational status.
4. Apply the approved intermediate-state reconciliation logic.
5. Persist the final status, version, history and audit information atomically.
6. Implement optimistic concurrency handling for simultaneous condition changes.
7. Implement safe handling of uncertain operation outcomes.
8. Implement recovery of interrupted reconciliation operations.

### Reconciliation rules

The implementation must preserve these approved rules:

- Only one operational status is committed at a time.
- When approval and blocker conditions are simultaneously active, the existing blocking status is preserved.
- There are no direct committed transitions between `WAITING_APPROVAL` and `BLOCKED`.
- Reconciliation may logically pass through `ACTIVE` as an internal intermediate state.
- This intermediate state must never be committed, exposed through queries, published as an event or used to enable work.
- The final state and all associated records must be committed atomically.
- Simultaneous operations must use lifecycle version control.
- A stale operation must not overwrite a newer committed state.

### Acceptance criteria

- All approved reconciliation paths are implemented.
- The intermediate `ACTIVE` state is never externally observable.
- Concurrent reconciliation operations cannot produce inconsistent lifecycle state.
- Failed or interrupted operations can be safely recovered.
- No blind retry is performed when the previous operation outcome is uncertain.
- Reconciliation audit and history are consistent with the final committed state.

## 10. WP-07 — Events and Integration

### Objective

Integrate WorkflowService with the platform event infrastructure and actual dependency implementations.

### Activities

1. Implement Outbox event creation for applicable lifecycle operations.
2. Implement event publication integration.
3. Implement idempotent event consumption where required.
4. Implement the approved dependency query port adapters.
5. Integrate with ProjectService.
6. Integrate with TaskService.
7. Integrate with ApprovalService and ArtifactRepository through their approved contracts.
8. Integrate blocker and evidence dependencies.
9. Verify contract compatibility with actual component implementations.
10. Implement integration-level error handling and observability.

### Important constraints

- WorkflowService must not publish events before the corresponding transaction is committed.
- Event delivery may be repeated; consumers must handle duplicates safely.
- Events are triggers for reevaluation, not authoritative proof of external state.
- Dependency failures must preserve uncertainty.
- Cross-component operations must not assume a global transaction.
- Integration must use approved public interfaces.

### Acceptance criteria

- Outbox publication is reliable and recoverable.
- Duplicate event delivery does not duplicate logical effects.
- Dependency adapters conform to approved contracts.
- Integration failures do not corrupt WorkflowService state.
- Actual dependency implementations pass the applicable contract tests.

## 11. WP-08 — End-to-End Validation and Hardening

### Objective

Verify that the integrated WorkflowService satisfies its approved functional, architectural and operational requirements.

### Activities

1. Complete unit test coverage for domain and application behavior.
2. Execute repository and persistence tests.
3. Execute Unit of Work and transaction consistency tests.
4. Execute dependency contract tests.
5. Execute integration tests.
6. Execute lifecycle and reconciliation concurrency tests.
7. Execute idempotency and recovery tests.
8. Execute authorization and security tests.
9. Execute relevant failure and uncertainty scenarios.
10. Review logs, metrics and diagnostic information.
11. Verify traceability from approved requirements to implementation and executed tests.
12. Record actual test results and unresolved limitations.

### Acceptance criteria

- All mandatory approved test scenarios are implemented and executed.
- No unresolved critical consistency or authorization defects remain.
- Recovery behavior is verified through executed tests.
- Dependency contracts are verified against their actual implementations.
- Test results are recorded accurately.
- The component's implementation status is supported by evidence, not inferred from document approval.

## 12. Cross-Cutting Implementation Requirements

The following requirements apply to all work packages:

### 12.1 Authorization

WorkflowService must receive and validate the trusted execution context according to its approved contract. The Orchestrator remains responsible for the platform authorization boundary.

### 12.2 Idempotency

Operations that support idempotency must persist and recover their logical outcomes. A retry must not create duplicate effects.

### 12.3 Concurrency

Lifecycle version control and the approved concurrency rules must be applied consistently. Concurrency handling must not silently discard valid condition changes.

### 12.4 Observability

Relevant operations, failures and recovery decisions must produce structured diagnostic information. Sensitive data and secrets must not be logged.

### 12.5 Error handling

Errors must preserve their semantic meaning. In particular, unavailable dependencies, inconsistent information, concurrency conflicts and uncertain operation outcomes must not be collapsed into generic success or absence results.

### 12.6 Testing

Tests must be implemented alongside the corresponding functionality. A planned test is not considered executed, and an implemented test is not considered passed until its execution result is available.

## 13. Work Package Completion Protocol

Each work package follows this completion process:

1. Confirm that its prerequisites are satisfied.
2. Review the relevant approved contracts and test requirements.
3. Implement the smallest coherent increment.
4. Add or update automated tests.
5. Execute the applicable tests.
6. Review architectural boundaries and consistency.
7. Record implementation and test evidence.
8. Identify any deviations or unresolved issues.
9. Obtain approval before proceeding when a design or contract change is required.

If implementation reveals a design defect, the affected artifacts must be corrected through the established change process. Implementation must not silently redefine an approved contract.

## 14. Implementation Readiness and First Increment

The first implementation increment should be WP-01.

Before starting WP-02, the project structure, dependency direction and test execution conventions must be established.

The implementation must proceed incrementally rather than attempting to implement all WorkflowService capabilities in one development cycle.

The initial target is a small, buildable and testable component skeleton. Subsequent work packages will progressively add domain behavior, persistence and lifecycle functionality.

## 15. Out of Scope

This plan does not authorize:

- Changes to approved public interfaces.
- New lifecycle states or transitions.
- Changes to WP-01 through WP-17.
- Replacement of approved dependency contracts.
- Direct access to other components' persistence.
- Premature integration with components whose contracts or implementations are not ready.
- Claims of implementation completion or test success without corresponding evidence.

Any such change must follow the project's established design and approval process.

## 16. Definition of WorkflowService Implementation Completion

WorkflowService implementation may be considered complete only when:

- All required work packages have been implemented.
- The approved public interface is satisfied.
- All applicable approved test scenarios have been executed.
- Persistence, concurrency, idempotency and recovery requirements are verified.
- Dependency contracts and integrations are validated.
- Architectural boundaries are preserved.
- Remaining limitations and known issues are documented.
- The implementation evidence supports the completion claim.

Approval of this plan does not constitute approval of the implementation or validation results.