
# WorkflowService Lifecycle Initialization Coordination Design

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-lifecycle-initialization-coordination-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-lifecycle-initialization-coordination-design.md`

---

## 1. Purpose

This document defines how project creation and initial lifecycle establishment are coordinated across `ProjectService` and `WorkflowService`.

It addresses:

- The separation between project creation and lifecycle initialization.
- The coordination responsibilities of the Orchestrator.
- The consistency boundaries between participating components.
- Project admission while initialization is incomplete.
- Idempotency and operation traceability.
- Failure handling and recovery.
- Event handling and authoritative state verification.
- Security and authorization requirements.

This document clarifies the existing architecture. It does not introduce a new application service or replace the public Orchestrator interface.

## 2. Architectural Context

Project creation and lifecycle initialization are two independent operations owned by different components.

`ProjectService` owns project identity and administrative information.

`WorkflowService` owns the authoritative project lifecycle state, including its initial phase, operational status, lifecycle version, policy assignment, and history.

The initial lifecycle state is:

- Phase: `INITIATION`
- Operational status: `ACTIVE`

These responsibilities must remain separate.

A successfully created project is not necessarily ready for ordinary project operations. It becomes operationally admissible only after lifecycle initialization has been confirmed.

## 3. Ownership and Responsibilities

### 3.1 ProjectService

ProjectService:

- Validates project creation information.
- Generates the stable project identifier.
- Persists the project administrative record.
- Enforces project creation idempotency.
- Publishes the project-created event through the established EventPublisher and Outbox infrastructure.
- Returns a typed creation outcome.
- Provides authoritative project existence and retrieval information.

ProjectService does not:

- Initialize lifecycle state.
- Assign lifecycle policy.
- Set project phase or operational status.
- Decide whether a project is ready for ordinary workflow operations.

### 3.2 WorkflowService

WorkflowService:

- Verifies project existence through its established `ProjectExistenceQueryPort`.
- Resolves the applicable approved and active lifecycle policy.
- Establishes the initial lifecycle state.
- Persists the lifecycle policy assignment.
- Creates the initial lifecycle state at version 1.
- Records immutable initialization history.
- Persists operation identity and outcome.
- Publishes lifecycle event intent through the common event infrastructure.

WorkflowService does not:

- Create project administrative records.
- Assume that a missing project exists.
- Initialize a project based only on an unverified event.
- Delegate lifecycle ownership to ProjectService or Orchestrator.

### 3.3 Orchestrator

The Orchestrator coordinates the complete project-submission use case.

It:

- Receives `submit_project_request`.
- Performs authorization and operational admission checks.
- Establishes and preserves the parent operation identity and correlation context.
- Invokes ProjectService to create the project.
- Verifies the project creation outcome.
- Invokes WorkflowService to initialize lifecycle state only after project existence is confirmed.
- Verifies the initialization outcome.
- Makes the project available for ordinary operations only after both operations are confirmed.
- Preserves partial and uncertain outcomes for recovery.

The Orchestrator does not implement project or lifecycle business rules and does not directly access component persistence.

### 3.4 Other Components

Other components must not assume that the existence of a project administrative record means that lifecycle initialization has completed.

Any operation requiring an operational project must pass through the established Orchestrator admission path.

ProjectService selection is not an authorization or readiness mechanism.

WorkflowCoordinator may coordinate subsequent logical workflow progression, but it does not become the owner of this project-creation coordination process.

## 4. Coordination Model

The MVP uses an Orchestrator-coordinated, multi-step operation.

No distributed transaction or global atomic commit is assumed.

The logical sequence is:

1. The Orchestrator receives and validates the project submission.
2. The Orchestrator establishes the parent coordination operation.
3. The Orchestrator invokes `ProjectService.create_project`.
4. ProjectService validates and persists the project, its idempotency record, and the required Outbox intent within its local transaction.
5. ProjectService returns a typed operation result.
6. The Orchestrator confirms that the project exists through authoritative ProjectService information.
7. The Orchestrator invokes `WorkflowService.initialize_workflow`.
8. WorkflowService verifies project existence, resolves the applicable lifecycle policy, and initializes the lifecycle.
9. The Orchestrator confirms the initialization result and authoritative lifecycle state.
10. The Orchestrator marks the parent coordination operation as successfully completed and admits ordinary project operations.

The Orchestrator must not treat an event notification or an unverified response as a substitute for the required authoritative checks.

## 5. Coordination State

The Orchestrator must be able to distinguish the progress and uncertainty of the multi-step operation.

The following conceptual coordination states are defined:

| State | Meaning |
|---|---|
| `CREATE_PENDING` | Project creation has been requested but is not yet confirmed. |
| `PROJECT_CREATED` | Project existence has been confirmed; lifecycle initialization has not yet been confirmed. |
| `LIFECYCLE_INITIALIZATION_PENDING` | Lifecycle initialization has been requested but is not yet confirmed. |
| `READY` | Project creation and lifecycle initialization are both confirmed. |
| `RECOVERY_REQUIRED` | A partial or uncertain outcome requires reconciliation. |
| `FAILED` | The operation has a known terminal failure outcome. |

These are internal states of the Orchestrator's coordination operation.

They are not:

- Project operational statuses.
- WorkflowService lifecycle states.
- ProjectService administrative attributes.
- Platform lifecycle states.

They must not be added to the project's authoritative lifecycle model.

The implementation may use equivalent internal representations, provided the distinctions and safety semantics are preserved.

## 6. Operation Identity and Idempotency

### 6.1 Parent Operation

The Orchestrator establishes a stable parent coordination operation identity for the logical project submission.

The parent operation preserves:

- Parent operation identifier.
- Correlation identifier.
- Original request identity or fingerprint.
- Project identifier, once established.
- ProjectService operation identifier, when available.
- WorkflowService operation identifier, when available.
- Current coordination state.
- Last confirmed step.
- Unresolved outcome information.
- Relevant authorization decision references.

### 6.2 Component Operations

ProjectService and WorkflowService retain ownership of their respective operation identities and idempotency records.

The parent operation identity must not be confused with either component operation identifier.

Each component operation must follow its own contract.

The Orchestrator must preserve the association between the parent operation and the component operations.

Idempotency keys must be scoped and namespaced according to the owning component's contract. The same raw key must not accidentally identify unrelated operations in different components.

### 6.3 Duplicate Submission

A repeated `submit_project_request` with the same idempotency key and equivalent request data must return or reconcile the existing parent operation.

It must not create another project or another initial lifecycle state.

Reusing the key with incompatible request content must be rejected.

An uncertain parent operation must be reconciled before any new logical project creation is attempted.

## 7. Project Admission Gate

A project is operationally ready for ordinary operations only when:

1. ProjectService confirms that the project exists.
2. WorkflowService confirms that lifecycle initialization completed successfully.
3. The authoritative lifecycle snapshot exists.
4. The snapshot identifies the same project.
5. The initial lifecycle state and policy assignment are valid.
6. The coordination operation is not in an unresolved or uncertain state.
7. Applicable authorization, platform admission, and safety checks permit the requested operation.

The admission decision remains under Orchestrator authority.

### 7.1 Operations Subject to the Gate

The gate applies to operations that require an initialized project, including:

- Director conversations that may initiate project work.
- Ordinary workflow progression.
- Task creation or activation.
- Agent invocations associated with project work.
- Artifact-generation operations.
- Project execution requests.
- Project-specific actions that depend on lifecycle policy or state.

Read-only administrative inspection and explicitly authorized diagnostic or recovery operations may remain available under their own access controls.

### 7.2 Project Selection

Selecting a project through ProjectService must not:

- Initialize its lifecycle.
- Change its operational status.
- Resume a paused project.
- Mark it ready.
- Authorize project work.

The Orchestrator must independently apply the admission gate whenever a selected project is used for an operation requiring initialized lifecycle state.

A selected but uninitialized project must remain unavailable for ordinary project operations.

### 7.3 No Implicit Initialization

An ordinary operation that discovers an uninitialized project must not silently initialize it as a side effect.

Initialization is part of the explicitly coordinated project-submission use case or an explicitly authorized recovery operation.

## 8. Event Handling

ProjectService publishes its project-created event through the common event infrastructure.

This event:

- Announces a persisted project creation.
- May notify the Orchestrator that coordination can continue.
- May assist recovery after an interrupted response.
- Provides traceability through event and correlation identifiers.

The event is not:

- Proof by itself that the project remains retrievable.
- An authorization decision.
- A lifecycle initialization command.
- A substitute for the ProjectService operation result.
- A substitute for querying authoritative project state.

An event consumer that resumes coordination must be idempotent and must verify project existence through ProjectService before requesting lifecycle initialization.

WorkflowService lifecycle events likewise do not replace authoritative lifecycle state and operation queries.

The common EventPublisher, Event Log, and Transactional Outbox infrastructure must be reused. No additional event store or independent event-delivery mechanism is introduced.

## 9. Failure and Recovery Semantics

### 9.1 Project Creation Rejected or Failed

If ProjectService returns a known rejection or failure:

- WorkflowService initialization must not be requested.
- The parent operation records the known outcome.
- No lifecycle state may be fabricated.
- Any already-persisted project information must be reconciled according to ProjectService's authoritative result.

### 9.2 Project Creation Outcome Unknown

If project creation returns `UNKNOWN`, times out, or loses its response:

- The Orchestrator must not assume that creation failed.
- The Orchestrator must not immediately create another project.
- It must inspect the original ProjectService operation and query authoritative project information.
- Lifecycle initialization must not proceed until the project identifier and existence are confirmed.

If the outcome cannot be established, the parent operation remains in recovery.

### 9.3 Project Exists but Lifecycle Is Not Initialized

If project existence is confirmed but WorkflowService reports `WORKFLOW_NOT_INITIALIZED`:

- The Orchestrator may continue the original authorized initialization process.
- It must preserve the original parent operation and correlation.
- It must use the applicable lifecycle initialization idempotency contract.
- It must not create another project.

### 9.4 Lifecycle Initialization Outcome Unknown

If WorkflowService returns `UNKNOWN` or its response is lost:

- The Orchestrator must inspect the original WorkflowService operation.
- It must query authoritative lifecycle state.
- It must not assume initialization failed.
- It must not blindly issue a new initialization operation.

If the original initialization is confirmed successful, the Orchestrator reconciles the parent operation to `READY`.

If initialization is confirmed not to have completed and the original operation can safely be resumed under the WorkflowService contract, the Orchestrator may request recovery or retry through the authorized path.

If the outcome remains uncertain, the project remains unavailable for ordinary operations.

### 9.5 Lifecycle Already Initialized

If the original initialization succeeded but its response was lost, a repeated request must not create another lifecycle state or duplicate `INITIALIZED` history.

WorkflowService must return or expose the existing operation outcome according to its idempotency and operation-query contracts.

An existing lifecycle state must not be silently overwritten or reinitialized.

### 9.6 No Automatic Project Deletion

Failure to initialize lifecycle state must not trigger automatic project deletion.

Project creation and lifecycle initialization are independent component operations. Compensating deletion would introduce additional risks and is not part of the MVP.

The project remains inspectable and recoverable.

## 10. Recovery Ownership

- ProjectService recovers its own project records, idempotency records, and Outbox state.
- WorkflowService recovers its own lifecycle state, operation records, history, policy assignment, and Outbox state.
- Orchestrator recovers the parent coordination operation and reconciles component outcomes.
- PlatformLifecycleManager coordinates platform-wide startup and recovery readiness but does not implement project-specific recovery rules.

Each component remains authoritative for its own persisted information.

Recovery must preserve uncertainty. A timeout or missing response is not proof of failure, rollback, or termination.

No component may directly modify another component's persistence.

## 11. Authorization and Security

The Orchestrator must authorize the project submission and applicable lifecycle initialization path.

WorkflowService receives the established trusted execution context.

ProjectService and WorkflowService must not infer authorization from:

- A project-created event.
- A project identifier.
- A correlation identifier.
- An idempotency key.
- A Director or agent proposal.
- Project selection.

The parent operation's traceability information must not become an authorization capability.

All recovery actions must pass through the applicable Orchestrator authorization and operational admission checks.

## 12. Consistency Boundaries

The following local consistency guarantees apply:

**ProjectService local transaction**

Project record, project creation idempotency record, and required project-created Outbox intent must be persisted consistently according to the ProjectService contract.

**WorkflowService local transaction**

Lifecycle state, policy assignment, initialization history, lifecycle operation outcome, and required lifecycle Outbox intent must be persisted consistently according to the WorkflowService contract.

**Orchestrator coordination**

Parent operation progress and component operation references must be preserved so that partial completion can be reconciled.

No global atomic transaction is claimed across these three boundaries.

A parent operation may temporarily remain incomplete even when one or both component operations have completed successfully.

## 13. Observability and Audit

The coordination process must preserve:

- Parent operation identity.
- Project identifier.
- ProjectService operation identifier.
- WorkflowService operation identifier.
- Correlation and causation references.
- Authorization decision references.
- Confirmed coordination state.
- Uncertain outcomes.
- Recovery attempts and decisions.
- Final coordination outcome.

Logs and diagnostics must not contain secrets or sensitive request content beyond what is permitted by platform logging policies.

The coordination history must distinguish component operation outcomes from the parent operation outcome.

## 14. Implementation Constraints

The MVP must:

1. Reuse the existing Orchestrator `submit_project_request` public operation.
2. Reuse the existing ProjectService creation interface.
3. Reuse the existing WorkflowService `initialize_workflow` interface.
4. Reuse existing operation-query and idempotency contracts.
5. Avoid adding a new coordinator service.
6. Avoid duplicating project or lifecycle state.
7. Avoid direct component database access.
8. Avoid a global transaction or automatic compensating deletion.
9. Enforce the project admission gate.
10. Preserve uncertainty and support recovery.

Any change to these constraints requires an explicit architectural decision and corresponding contract updates.

## 15. Acceptance Criteria

The design is satisfied when:

- Project creation and lifecycle initialization remain independently owned.
- Orchestrator coordinates the complete submission.
- A project is not admitted for ordinary operations until both component outcomes are confirmed.
- Project selection does not bypass admission.
- Events are treated as notifications, not authorization or authoritative proof.
- Duplicate submissions do not create duplicate projects or lifecycle states.
- Unknown outcomes remain recoverable and do not trigger blind retries.
- No automatic project deletion is introduced.
- Component-local transactions and recovery boundaries remain intact.
- The existing public component interfaces are reused without unnecessary duplication.
