# WorkflowService — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** WorkflowService Architecture Design  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Destination:** `docs/03-architecture/workflow-service-design.md`

---

## 1. Purpose

This document defines the architecture, responsibilities, boundaries, domain model, and internal organization of the `WorkflowService` component.

WorkflowService is the authoritative application service responsible for managing the lifecycle state of a software development project.

It owns:

- Project lifecycle phases.
- Project operational statuses.
- Lifecycle transition validation.
- Phase-specific business prerequisites.
- Lifecycle invariants.
- Lifecycle history.
- Lifecycle-related domain events.

Its purpose is to ensure that project progression follows explicit, consistent, traceable, and recoverable business rules.

WorkflowService provides the authoritative operations through which project lifecycle state is initialized, inspected, evaluated, and changed.

It is an application-level component within the AI-Software-Development-Team architecture.

WorkflowService operates under the authority of the Orchestrator. It does not independently grant permissions or bypass platform-level authorization, policies, approval requirements, or operational restrictions.

This document establishes the architectural design. The complete public contracts, data structures, transition requests, error definitions, and persistence interfaces will be defined in a separate interface specification.

## 2. Architectural Principles

WorkflowService follows these principles:

1. **Single ownership:** WorkflowService is the sole authoritative owner of project lifecycle state.
2. **Explicit transitions:** Lifecycle changes must occur through defined operations.
3. **Business-rule ownership:** Lifecycle transition rules and prerequisites belong to WorkflowService.
4. **Independent dimensions:** Project lifecycle phase and operational status are distinct dimensions.
5. **No duplicated state:** Other components must not maintain competing authoritative lifecycle state.
6. **Centralized authority:** Operations remain subject to Orchestrator authorization and platform policies.
7. **Traceability:** Effective lifecycle changes must preserve their history and causal relationships.
8. **Concurrency control:** Concurrent changes must not silently overwrite newer lifecycle state.
9. **Idempotency:** Repeated requests must not create unintended duplicate lifecycle changes.
10. **Recoverability:** Interrupted operations must be safely inspectable and reconciled.
11. **Transactional consistency:** Lifecycle state, history, and publication intent must be persisted consistently.
12. **No implicit success:** Missing, inconsistent, or uncertain evidence must never be interpreted as satisfaction of a prerequisite.
13. **Dependency inversion:** The component depends on abstractions rather than concrete infrastructure implementations.
14. **Separation of concerns:** WorkflowService manages lifecycle business rules, not overall workflow coordination or technical execution.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

WorkflowService is responsible for:

1. Initializing lifecycle state for a newly created project.
2. Retrieving the authoritative lifecycle state of a project.
3. Validating project phase transition requests.
4. Validating project operational-status transition requests.
5. Evaluating phase-specific business prerequisites.
6. Enforcing lifecycle invariants.
7. Applying permitted lifecycle transitions.
8. Maintaining lifecycle versions and concurrency information.
9. Recording lifecycle transition history.
10. Preserving the identity and context of the actor requesting a transition.
11. Preserving correlation and causation references.
12. Publishing lifecycle-related domain events through the established EventPublisher infrastructure.
13. Detecting and reporting lifecycle state inconsistencies.
14. Supporting recovery and reconciliation of incomplete lifecycle operations.
15. Providing authoritative lifecycle information to other application services.
16. Providing the information required by WorkflowCoordinator to coordinate project progression.

### 3.2 Explicit Exclusions

WorkflowService must not:

- Own project identity or administrative information.
- Create, delete, or administratively update project records.
- Coordinate the overall software development workflow.
- Decide which development task should be executed next.
- Create, assign, activate, or complete tasks.
- Invoke agents or communicate directly with LLM providers.
- Build agent execution contexts.
- Execute tools.
- Start Docker containers or operating-system processes.
- Schedule technical executions.
- Reserve or release resources.
- Create or decide human approvals.
- Approve artifacts or proposals.
- Manage generated artifacts or Git repositories.
- Grant permissions independently of the Orchestrator.
- Bypass Emergency Stop restrictions.
- Implement platform startup or shutdown.
- Implement a separate event infrastructure.
- Maintain an alternative project lifecycle state in another component.
- Treat an agent proposal as an authorized lifecycle transition.
- Infer that a transition is valid merely because WorkflowCoordinator requested it.

These responsibilities remain with the appropriate platform components.

## 4. Relationship with Other Components

### 4.1 Orchestrator

The Orchestrator is the central operational and authorization authority of the platform.

It controls the authorized path through which lifecycle operations may be requested.

The Orchestrator is responsible for:

- Receiving lifecycle-related requests.
- Identifying and validating the requesting actor.
- Evaluating applicable authorization policies.
- Checking platform-level operational restrictions.
- Enforcing Emergency Stop restrictions.
- Coordinating the appropriate application service.
- Handling user intervention and approval requirements.
- Recording the operational context of the request.

WorkflowService is responsible for lifecycle business validation and state changes.

These responsibilities are distinct.

The Orchestrator must not implement a competing lifecycle transition matrix.

WorkflowService must not treat a request received from an internal component as automatically authorized.

An authorization decision does not replace lifecycle validation. Similarly, a lifecycle-valid transition does not establish that the requesting actor is authorized to perform it.

Both conditions must be satisfied through the authorized application path.

### 4.2 ProjectService

ProjectService owns project identity and administrative information.

It is responsible for:

- Project creation and retrieval.
- Project name and description.
- Objectives and restrictions.
- Administrative preferences.
- Project references.
- Project selection.
- Project administrative versioning.

WorkflowService owns:

- Current lifecycle phase.
- Current operational status.
- Lifecycle version.
- Valid lifecycle transitions.
- Transition prerequisites.
- Lifecycle history.

ProjectService must not store or modify authoritative lifecycle state.

The ProjectSnapshot returned by ProjectService deliberately excludes:

- Project lifecycle phase.
- Project operational status.
- Task state.
- Approval state.
- Execution state.

WorkflowService must not introduce a competing project identity or administrative model.

The project identifier is the stable relationship between the two components.

#### 4.2.1 Project creation and lifecycle initialization

Project creation and lifecycle initialization are separate responsibilities.

ProjectService creates the project record.

WorkflowService initializes its lifecycle state through an explicit operation.

The platform must coordinate these operations so that a partially initialized project cannot silently become available for normal development work.

The creation flow must account for:

- Successful project creation.
- Successful lifecycle initialization.
- Failure during lifecycle initialization.
- Interrupted coordination.
- Uncertain persistence outcomes.
- Recovery after platform restart.

A project without a confirmed lifecycle initialization must not be treated as an ordinary active project.

WorkflowService must not create a project record as a side effect of lifecycle initialization.

The coordination of project creation and lifecycle initialization belongs to the appropriate application-level flow under Orchestrator authority.

No global transaction spanning ProjectService and WorkflowService is assumed.

### 4.3 WorkflowCoordinator

WorkflowCoordinator coordinates the logical progression of a software development project.

It evaluates workflow conditions, determines which logical actions should be considered, and coordinates subsequent work.

WorkflowService owns the authoritative lifecycle business rules and state changes.

The distinction is:

| WorkflowCoordinator | WorkflowService |
|---|---|
| Evaluates overall workflow progression | Owns project lifecycle state |
| Determines when a transition should be considered | Validates the requested transition |
| Coordinates the transition request | Applies a permitted transition |
| Evaluates workflow continuation | Evaluates lifecycle prerequisites |
| Reacts to lifecycle events | Produces lifecycle events |
| Coordinates work across services | Enforces lifecycle invariants |

WorkflowCoordinator may request:

- A phase transition.
- An operational-status transition.
- Lifecycle state retrieval.
- Lifecycle evaluation information needed for coordination.

WorkflowCoordinator must not:

- Maintain its own authoritative phase or status.
- Duplicate the lifecycle transition matrix.
- Implement phase-specific lifecycle prerequisites.
- Modify lifecycle persistence directly.
- Assume that a requested transition has succeeded.
- Infer a new lifecycle state from an agent response or an event that does not establish the authoritative result.

The result returned by WorkflowService is authoritative for the lifecycle operation.

### 4.4 WorkflowService and TaskService

TaskService owns task information and task lifecycle state.

WorkflowService owns project lifecycle state.

TaskService must consult authoritative project lifecycle information when validating task operations.

For example, task activation must respect project operational restrictions.

WorkflowService must not implement task dependencies, task eligibility, task assignment, or task status transitions.

TaskService must not implement project phase or operational-status transitions.

The two services may depend on each other's public contracts where required, but must not access each other's persistence directly.

Care must be taken to avoid circular service dependencies.

Where a narrow read-only lifecycle query is sufficient, it should be preferred over a broad dependency on the complete WorkflowService interface.

### 4.5 ApprovalService

ApprovalService owns human approval requests and decisions.

WorkflowService may evaluate lifecycle prerequisites that depend on an approval outcome.

It must obtain approval information through the appropriate ApprovalService contract.

WorkflowService must not:

- Create approval requests independently.
- Record approval decisions.
- Change approval state.
- Interpret an agent assertion as proof of human approval.
- Substitute its own decision for an approval decision.

When an approval is required, lifecycle progression must remain subject to the authoritative approval record.

An approval applies only to the exact artifact version identified by its request.

### 4.6 Event Infrastructure

WorkflowService publishes lifecycle-related events through the established EventPublisher abstraction.

It must reuse the platform's common Event Log and Transactional Outbox infrastructure.

It must not introduce an independent event publisher, event log, or outbox.

Lifecycle state changes and their publication intent must be persisted consistently.

Events allow other components, including WorkflowCoordinator, to react to lifecycle changes.

Events do not:

- Grant authorization.
- Apply lifecycle transitions automatically.
- Replace authoritative lifecycle queries.
- Establish that an operation has been successfully completed unless the event represents a confirmed persisted outcome.

### 4.7 PlatformLifecycleManager

PlatformLifecycleManager owns platform startup, recovery, readiness, and shutdown coordination.

WorkflowService owns project lifecycle state.

The two lifecycle concepts are independent.

PlatformLifecycleManager may prevent new operations when platform readiness or safety conditions do not permit them.

It must not modify project lifecycle state as a substitute for its own platform lifecycle management.

WorkflowService must respect platform-level operational restrictions communicated through the authorized application path.

### 4.8 Emergency Stop

Emergency Stop is a platform-level safety condition controlled through the Orchestrator.

WorkflowService must not activate, deactivate, or override Emergency Stop.

When Emergency Stop is active, lifecycle operations must be subject to the restrictions enforced by the Orchestrator.

WorkflowService must not interpret a valid business transition as permission to bypass an active Emergency Stop.

Emergency Stop is not a project operational status.

## 5. Project Lifecycle Model

### 5.1 Two Independent Dimensions

Project lifecycle state consists of two independent dimensions:

1. Project lifecycle phase.
2. Project operational status.

They represent different aspects of project progression.

The phase identifies the current stage of the software development process.

The operational status identifies whether project work is currently permitted, waiting, blocked, paused, or finished.

A project may therefore be in a particular phase while having different operational conditions.

For example, a project may be in the IMPLEMENTATION phase and be:

- ACTIVE.
- WAITING_APPROVAL.
- BLOCKED.
- PAUSED.

The two dimensions must not be merged into a single state enumeration.

Their transition rules must be defined independently, while enforcing any cross-dimensional invariants required by the domain.

### 5.2 Project Lifecycle Phases

The platform's established lifecycle phases are:

| Phase | Description |
|---|---|
| INITIATION | Establishing the project and its initial definition. |
| REQUIREMENTS | Defining and validating project requirements. |
| ARCHITECTURE | Defining the solution architecture and technical design. |
| IMPLEMENTATION | Producing the software deliverables. |
| VALIDATION | Evaluating the resulting software against its requirements and acceptance criteria. |
| DELIVERY | Preparing and completing the delivery of the approved result. |

These phases define the high-level development lifecycle.

WorkflowService owns the authoritative current phase and the rules governing phase changes.

The exact permitted transition graph, including whether and under which conditions a project may return to an earlier phase, must be established in the interface specification and corresponding business-rule decisions.

This document does not assume that every phase can transition directly to every other phase.

### 5.3 Project Operational Statuses

The established operational statuses are:

| Status | Description |
|---|---|
| ACTIVE | The project is eligible to progress, subject to applicable prerequisites and platform restrictions. |
| WAITING_APPROVAL | Progression is waiting for a required approval decision. |
| BLOCKED | A condition prevents safe or valid progression and requires resolution. |
| PAUSED | Project progression has been intentionally suspended. |
| COMPLETED | The project has reached its accepted completion condition. |
| CANCELLED | The project has been cancelled through an authorized operation. |

WorkflowService owns the authoritative operational status and the rules governing status changes.

Operational status must not be interpreted as a technical execution status.

For example, ACTIVE does not mean that a process or agent is currently running.

Similarly, BLOCKED does not necessarily mean that the platform is unavailable.

### 5.4 Lifecycle State Snapshot

WorkflowService must expose a read-only representation of the current authoritative lifecycle state.

Conceptually, this snapshot contains:

- Project identifier.
- Current phase.
- Current operational status.
- Lifecycle version.
- Creation timestamp.
- Last effective update timestamp.
- Relevant lifecycle metadata, where explicitly defined by the contract.

The snapshot must not duplicate:

- Project administrative information.
- Task state.
- Approval state.
- Technical execution state.
- Agent invocation state.
- Platform lifecycle state.

The snapshot represents the lifecycle information owned by WorkflowService.

The exact structure will be defined in the interface specification.

### 5.5 Lifecycle State Version

Lifecycle state must have an independent version used for optimistic concurrency control.

A successful effective lifecycle transition increments the lifecycle version.

A request that does not produce an effective change must not increment the version.

The lifecycle version must not be confused with:

- ProjectService administrative version.
- Task version.
- Artifact version.
- WorkflowCoordinator coordination version.
- Platform lifecycle version.

Each component retains ownership of its own concurrency model.

## 6. Lifecycle Transition Management

### 6.1 General Transition Rules

Lifecycle transitions must be explicit operations.

A transition request must identify:

- The target project.
- The requested lifecycle dimension.
- The target phase or status.
- The expected current lifecycle version.
- The reason or business context.
- The request's correlation and causation context.

The trusted application path must also provide the authenticated actor and authorization context.

The caller must not be allowed to establish its own authorization by supplying arbitrary actor information.

WorkflowService validates the business operation and applies the transition only when all applicable conditions are satisfied.

### 6.2 Phase Transitions

A phase transition changes the project's current development phase.

Before applying a phase transition, WorkflowService must evaluate:

1. Whether the target phase is supported.
2. Whether the current phase is known and valid.
3. Whether the requested transition is permitted.
4. Whether phase-specific prerequisites are satisfied.
5. Whether required approvals have been confirmed.
6. Whether applicable lifecycle invariants remain satisfied.
7. Whether the expected lifecycle version matches the persisted version.

The phase transition matrix and detailed prerequisites are not established by this architecture document.

They must be explicitly defined and reviewed before implementation.

A transition must not be accepted solely because WorkflowCoordinator or an agent proposed it.

### 6.3 Operational-Status Transitions

An operational-status transition changes the project's current operational condition.

Before applying a status transition, WorkflowService must evaluate:

1. Whether the target status is supported.
2. Whether the current status is known and valid.
3. Whether the requested transition is permitted.
4. Whether the business conditions for the target status are satisfied.
5. Whether the transition conflicts with terminal-state restrictions.
6. Whether the expected lifecycle version matches the persisted version.

The status transition matrix must be defined separately from the phase transition matrix.

The architecture must not assume that every operational status can transition to every other status.

### 6.4 Cross-Dimensional Invariants

Although phase and operational status are independent dimensions, their combination must satisfy lifecycle invariants.

Examples of conditions that require explicit validation include:

- A project must not enter COMPLETED without satisfying its delivery and acceptance conditions.
- A project must not enter CANCELLED through an ordinary workflow progression request.
- A project must not resume normal progression while a mandatory approval remains unresolved.
- A project must not progress when a blocking lifecycle condition remains unresolved.
- A project must not be initialized in a lifecycle state that allows work before its creation flow is safely established.

These examples illustrate the kinds of invariants WorkflowService must enforce.

They do not establish the complete transition matrix or replace the detailed business-rule specification.

Cross-dimensional validation must be performed against the authoritative current state and relevant authoritative information from other services.

### 6.5 Terminal Statuses

COMPLETED and CANCELLED represent terminal operational outcomes in the initial lifecycle model.

Ordinary progression must not move a project out of either terminal status.

If a future business requirement permits reopening a completed or cancelled project, that behavior must be introduced as an explicit, authorized operation with its own rules and audit history.

It must not be implemented as an ordinary status transition or an implicit retry.

### 6.6 No-Op Transitions

A request that targets the already-current phase or status may be treated as a no-op where the interface contract permits it.

A no-op must:

- Preserve the current lifecycle state.
- Preserve the lifecycle version.
- Preserve the last effective update timestamp.
- Avoid publishing a state-change event.
- Return an explicit result indicating that no effective change occurred.

A no-op must not conceal an invalid or stale request.

The interface specification will define the exact distinction between a valid no-op and a rejected transition request.

### 6.7 Transition Evaluation and Application

The internal design must distinguish between evaluating a transition and applying it.

Evaluation determines whether a requested operation satisfies the applicable lifecycle rules.

Application persists the permitted change.

This separation supports:

- Clear validation results.
- Consistent error handling.
- Auditable transition decisions.
- Controlled persistence.
- Prevention of duplicated business rules.

Evaluation results must not be treated as permanent authorization to apply a transition later.

The current state and expected version must be checked again within the atomic application operation.

## 7. Phase-Specific Business Prerequisites

### 7.1 General Responsibility

WorkflowService owns the lifecycle conditions that must be satisfied before a project may enter or leave a phase.

These conditions are business rules, not workflow coordination decisions.

WorkflowCoordinator may collect information and determine when a transition should be considered.

WorkflowService evaluates the authoritative prerequisites before applying the transition.

### 7.2 Sources of Prerequisite Information

Phase-specific prerequisites may depend on information owned by other components, including:

- ProjectService.
- TaskService.
- ApprovalService.
- ArtifactRepository.
- GitService.
- Other explicitly defined application services.

WorkflowService must obtain this information through public interfaces or narrow read-only ports.

It must not access other components' databases or internal repositories directly.

### 7.3 Authoritative Evidence

Prerequisite evaluation must rely on authoritative evidence.

Examples:

- A task completion prerequisite must use TaskService's authoritative task state.
- An approval prerequisite must use ApprovalService's recorded decision.
- An artifact prerequisite must use ArtifactRepository's authoritative artifact and version information.
- A project existence prerequisite must use ProjectService or an established project-query abstraction.

A claim made by an agent, Director, or WorkflowCoordinator is not sufficient evidence by itself.

When evidence is unavailable, inconsistent, or uncertain, WorkflowService must report that condition.

It must not assume that the prerequisite is satisfied.

### 7.4 Evaluation Results

A prerequisite evaluation should distinguish at least:

- Satisfied.
- Not satisfied.
- Information unavailable.
- State inconsistent.
- Outcome uncertain.

The exact enumeration and result structures will be established in the interface specification.

A failed prerequisite must not be silently ignored.

An unavailable prerequisite must not be interpreted as a negative business decision unless the applicable rule explicitly defines that behavior.

### 7.5 Avoiding Excessive Coupling

WorkflowService must not become a general-purpose workflow engine or a direct integration point for every platform component.

Prerequisite evaluation should use narrow interfaces and explicit policies.

Where a prerequisite requires complex coordination across multiple components, WorkflowCoordinator may gather and organize the necessary information, but WorkflowService must retain ownership of the lifecycle business decision.

The exact division between information supplied in a transition request and information independently queried by WorkflowService must be established in the interface specification.

## 8. Lifecycle History and Auditability

### 8.1 Lifecycle History

Every effective lifecycle transition must produce a durable history record.

The history must allow the platform to determine:

- Which project changed.
- Which lifecycle dimension changed.
- The previous value.
- The new value.
- When the change was recorded.
- Which authorized actor initiated the operation.
- The reason or business context.
- The operation identifier.
- The correlation identifier.
- The causation reference, when applicable.
- The lifecycle version before and after the change.

The history is owned by WorkflowService.

It must not be reconstructed from transient application logs or event-consumer state.

### 8.2 Immutable History

Recorded lifecycle history must be immutable.

A later transition must append a new record rather than modify an earlier transition.

Corrections to erroneous lifecycle information must use an explicit controlled operation with an auditable explanation.

The implementation must not silently rewrite historical records.

### 8.3 Relationship with Events

Lifecycle history and domain events serve related but different purposes.

Lifecycle history records authoritative business changes.

Domain events communicate confirmed changes to other components.

An event must reference the lifecycle operation and version that produced it.

The event must not be the only durable evidence of the transition.

### 8.4 Actor Identity

The actor identity used in lifecycle history must come from trusted application context.

WorkflowService must not trust an arbitrary actor identifier supplied by an agent or an untrusted caller.

The interface specification must define the trusted actor-context contract.

Sensitive information must not be copied into lifecycle history unnecessarily.

## 9. Persistence and Transactional Consistency

### 9.1 Persistence Ownership

WorkflowService owns the persistence of:

- Current lifecycle state.
- Lifecycle version.
- Lifecycle transition history.
- Lifecycle operation records where required.
- Idempotency information where required.

It must not persist authoritative copies of project administrative data, task state, or approval state.

### 9.2 Initial Persistence Technology

The initial implementation will use SQLite.

Persistence access must be encapsulated behind repository abstractions.

The domain and application layers must not depend directly on SQLite-specific APIs.

The design must preserve the possibility of replacing the persistence implementation without changing the public WorkflowService contract.

### 9.3 Atomic Lifecycle Changes

An effective lifecycle transition must preserve consistency between:

1. The current lifecycle state.
2. The lifecycle history record.
3. The publication intent for the corresponding domain event.
4. The operation result needed for idempotency and recovery.

These changes must be committed atomically within the WorkflowService persistence boundary.

The platform's established Transactional Outbox mechanism must be reused.

### 9.4 Event Publication

WorkflowService must use the common EventPublisher abstraction.

The publication intent must be persisted consistently with the lifecycle state change.

Actual event delivery may occur asynchronously.

A publication failure must not cause the service to report that the lifecycle state was rolled back if the state change was already committed.

The service must preserve sufficient information for publication recovery.

### 9.5 No Global Transaction

No global transaction is assumed across:

- WorkflowService.
- ProjectService.
- TaskService.
- ApprovalService.
- ArtifactRepository.
- WorkflowCoordinator.
- Event consumers.

Cross-component operations must be coordinated through explicit requests, persisted outcomes, events, and recovery mechanisms.

A failure in a subsequent component must not silently undo a lifecycle transition that has already been committed.

Where compensation is required, it must be an explicit business operation rather than an automatic database rollback across service boundaries.

## 10. Concurrency and Idempotency

### 10.1 Optimistic Concurrency

Lifecycle updates must use optimistic concurrency control.

Each effective transition request must identify the expected lifecycle version.

The persistence operation must verify that the current version matches the expected version.

If the version differs, the operation must be rejected as a concurrency conflict.

The service must not overwrite the newer lifecycle state.

### 10.2 Atomic Version Check

The version check and lifecycle update must occur atomically.

A separate read followed by an unconditional write is insufficient.

The implementation must ensure that two concurrent transition requests cannot both apply against the same previous version.

### 10.3 Idempotent Requests

Lifecycle operations must support safe handling of repeated requests.

The same logical request must not create duplicate transitions or duplicate history entries.

An idempotency key or equivalent operation identity must be associated with the request where required.

The idempotency record and lifecycle change must be persisted consistently.

### 10.4 Duplicate Requests with Different Context

Requests that target the same resulting phase or status are not necessarily the same logical operation.

The service must distinguish:

- A repeated delivery of the same request.
- A new request that happens to target the current state.
- A new request based on a stale lifecycle version.
- A request that conflicts with a previously recorded operation.

The interface specification must define the precise behavior for these cases.

### 10.5 Uncertain Outcomes

If an operation's persistence outcome cannot be established, WorkflowService must not assume either success or failure.

The operation must remain inspectable and subject to recovery.

The service must not blindly repeat a transition that may already have been committed.

Recovery must first establish the authoritative persisted state and operation outcome.

## 11. Internal Architecture

WorkflowService should be implemented as a façade over specialized internal responsibilities.

The initial internal decomposition is:

### 11.1 WorkflowStateManager

Owns the application-level operations for retrieving and managing current lifecycle state.

Responsibilities include:

- Retrieving lifecycle state.
- Initializing lifecycle state.
- Coordinating transition evaluation.
- Applying permitted transitions.
- Enforcing lifecycle version checks.
- Returning authoritative operation outcomes.

It must not duplicate the detailed business rules implemented by the domain policies.

### 11.2 PhaseTransitionPolicy

Owns the rules governing project phase transitions.

Responsibilities include:

- Validating supported phase values.
- Evaluating permitted phase transitions.
- Identifying phase-specific prerequisites.
- Enforcing phase-related invariants.
- Producing structured evaluation results.

The policy must not persist lifecycle state or publish events.

The exact transition graph and prerequisite rules will be defined in the business-rule specification.

### 11.3 OperationalStatusPolicy

Owns the rules governing project operational-status transitions.

Responsibilities include:

- Validating supported status values.
- Evaluating permitted status transitions.
- Enforcing terminal-status restrictions.
- Evaluating operational conditions.
- Enforcing status-related invariants.

The policy must not persist lifecycle state or publish events.

### 11.4 LifecycleInvariantValidator

Evaluates invariants that apply across lifecycle dimensions.

Responsibilities include:

- Validating consistency between phase and operational status.
- Detecting invalid lifecycle combinations.
- Enforcing terminal-state restrictions.
- Validating lifecycle initialization conditions.
- Identifying inconsistent persisted state.

It must not replace the phase or operational-status policies.

### 11.5 PrerequisiteEvaluator

Coordinates the evaluation of authoritative information required by lifecycle policies.

Responsibilities include:

- Identifying required prerequisite information.
- Calling the appropriate read-only application-service interfaces.
- Validating returned information.
- Distinguishing unsatisfied prerequisites from unavailable information.
- Reporting inconsistent or uncertain evidence.

It must not:

- Modify task state.
- Modify approval state.
- Modify artifact state.
- Make decisions belonging to other components.
- Access other components' databases directly.

### 11.6 LifecycleHistoryManager

Owns the creation and retrieval of lifecycle history records.

Responsibilities include:

- Creating immutable transition records.
- Preserving actor and operation references.
- Maintaining lifecycle version relationships.
- Supporting lifecycle history queries.
- Preserving audit consistency.

It must not modify historical records after they have been committed.

### 11.7 LifecycleEventPublisher

Coordinates the creation of lifecycle domain events through the established EventPublisher abstraction.

Responsibilities include:

- Constructing lifecycle event data.
- Preserving operation and version references.
- Preserving correlation and causation information.
- Participating in the lifecycle persistence transaction through the established outbox mechanism.

It must not create an independent event infrastructure.

### 11.8 LifecycleRecoveryManager

Coordinates the inspection and reconciliation of incomplete lifecycle operations.

Responsibilities include:

- Identifying incomplete or uncertain lifecycle operations.
- Inspecting persisted lifecycle state.
- Inspecting operation and history records.
- Reconciling publication state through the common event infrastructure.
- Reporting unresolved inconsistencies.
- Preventing unsafe duplicate transitions.

It must not infer successful completion from missing records or incomplete evidence.

### 11.9 LifecycleRepository

Provides persistence operations for authoritative lifecycle data.

Responsibilities include:

- Retrieving lifecycle state.
- Creating initial lifecycle state.
- Applying version-checked state changes.
- Persisting lifecycle history.
- Retrieving operation records.
- Supporting recovery queries.

The repository must not implement application authorization or independently decide business transition validity.

### 11.10 LifecycleOperationRepository

Where required by the implementation, this repository manages operation identity and idempotency records.

It must support inspection of previously processed requests and uncertain outcomes.

It must not become a second source of truth for the current lifecycle state.

### 11.11 Internal Component Relationships

The intended high-level flow is:

```text
Orchestrator
    |
    v
WorkflowService
    |
    +--> WorkflowStateManager
    |       |
    |       +--> PhaseTransitionPolicy
    |       |
    |       +--> OperationalStatusPolicy
    |       |
    |       +--> LifecycleInvariantValidator
    |       |
    |       +--> PrerequisiteEvaluator
    |
    +--> LifecycleHistoryManager
    |
    +--> LifecycleEventPublisher
    |
    +--> LifecycleRecoveryManager
    |
    +--> LifecycleRepository
    |
    +--> LifecycleOperationRepository
```

The diagram describes logical responsibilities, not a requirement that every responsibility must be implemented as a separate Python class.

The implementation may group closely related responsibilities where this improves clarity without weakening ownership boundaries.

## 12. Public Interaction Model

### 12.1 General

WorkflowService exposes a controlled application interface.

Other components must use this interface rather than accessing internal policies or repositories.

The interface specification will define the exact method signatures.

At the architectural level, the public operations must cover the following capabilities.

### 12.2 Initialize Lifecycle

Creates the initial lifecycle state associated with an existing project.

The operation must:

- Verify the project identity through the appropriate trusted boundary.
- Reject duplicate initialization.
- Establish an explicitly defined initial phase and operational status.
- Create the initial lifecycle version.
- Record initialization history.
- Persist the initial state consistently.
- Publish the corresponding lifecycle event through the common event infrastructure.

The exact initial values and initialization conditions must be explicitly approved.

They must not be inferred from ProjectService defaults or WorkflowCoordinator assumptions.

### 12.3 Retrieve Lifecycle State

Returns the authoritative lifecycle snapshot for a project.

The operation must distinguish:

- Existing initialized lifecycle state.
- Project without initialized lifecycle state.
- Unknown project.
- Unavailable persistence.
- Inconsistent lifecycle information.

It must not return fabricated default values when lifecycle initialization has not been confirmed.

### 12.4 Request Phase Transition

Requests a change to the project's lifecycle phase.

The operation must validate the transition and its prerequisites before applying it.

It must preserve version, history, operation, and event consistency.

### 12.5 Request Operational-Status Transition

Requests a change to the project's operational status.

The operation must validate the transition and its applicable conditions before applying it.

It must preserve version, history, operation, and event consistency.

### 12.6 Evaluate Lifecycle Transition

Provides a structured evaluation of a proposed lifecycle transition without applying it.

This capability may be useful to WorkflowCoordinator when deciding whether a transition should be considered.

An evaluation result is informational and is not a reservation or guarantee that the transition will remain valid.

The application operation must revalidate the current state and expected version.

### 12.7 Retrieve Lifecycle History

Provides access to the project's lifecycle transition history.

The operation must preserve deterministic ordering and support bounded retrieval.

It must not expose internal persistence structures.

The exact pagination and filtering contract will be defined in the interface specification.

### 12.8 Inspect Operation Outcome

Provides the information needed to determine the outcome of a previously submitted lifecycle operation.

This is particularly important for uncertain outcomes and recovery.

The operation must not create a new lifecycle transition.

## 13. Error Handling

WorkflowService must return structured, predictable operation results.

The service must distinguish at least the following categories:

- Project not found.
- Lifecycle not initialized.
- Unsupported lifecycle value.
- Invalid transition.
- Unmet prerequisite.
- Prerequisite information unavailable.
- Lifecycle state inconsistent.
- Concurrency conflict.
- Duplicate request.
- Authorization context missing or invalid.
- Persistence failure.
- Event publication pending.
- Operation outcome unknown.
- Internal failure.

The exact error codes and result structures will be established in the interface specification.

Error responses must not expose:

- Secret values.
- Encryption keys.
- Internal credentials.
- Database connection details.
- Sensitive filesystem paths.
- Unnecessary implementation details.

Technical diagnostics may retain additional information through the established structured logging and diagnostic mechanisms.

A rejected business transition must not be reported as a technical execution failure.

Similarly, an infrastructure failure must not be represented as an ordinary invalid transition.

## 14. Events

### 14.1 Event Ownership

WorkflowService owns the lifecycle domain events produced by its state changes.

It must use the common EventPublisher and Event Log infrastructure.

### 14.2 Candidate Event Categories

The initial event catalogue may include events representing:

- Lifecycle initialized.
- Project phase changed.
- Project operational status changed.
- Lifecycle transition rejected, where rejection events are explicitly required.
- Lifecycle inconsistency detected.
- Lifecycle operation outcome reconciled.

The exact event names, payloads, and versioning rules belong to the event contract specifications.

This architecture document does not establish new event contracts.

### 14.3 Event Content

A lifecycle state-change event should identify:

- Event identifier.
- Project identifier.
- Lifecycle operation identifier.
- Changed lifecycle dimension.
- Previous value.
- New value.
- Lifecycle version.
- Occurrence timestamp.
- Correlation identifier.
- Causation reference.

It must not include unnecessary project, user, or secret information.

### 14.4 Event Semantics

Events represent confirmed persisted outcomes.

A phase-change event must not be published before the corresponding lifecycle state change is committed.

A rejected transition must not be represented as a successful state-change event.

Event delivery is at least once under the established event infrastructure.

Consumers must be idempotent.

WorkflowService must not assume that publication means every consumer has processed the event.

### 14.5 Event Ordering

Lifecycle events for a project must preserve the ordering information necessary to identify the sequence of effective lifecycle changes.

Consumers must use lifecycle versions to detect stale, duplicate, or out-of-order information.

The platform's general event-ordering guarantees remain applicable.

## 15. Recovery and Failure Handling

### 15.1 Recovery Principles

WorkflowService must support recovery after:

- Application interruption.
- Process termination.
- Database connection failure.
- Persistence failure.
- Event publication failure.
- Duplicate request delivery.
- Concurrent transition attempts.
- Incomplete lifecycle initialization.
- Uncertain operation outcomes.

Recovery must use persisted authoritative information.

It must not reconstruct lifecycle state from logs, agent responses, or unverified event deliveries.

### 15.2 Interrupted Operations

An interrupted operation may have:

- Not started.
- Failed before persistence.
- Committed its lifecycle state but not completed event publication.
- Committed fully but failed to return its result.
- An uncertain outcome requiring inspection.

The implementation must preserve enough operation information to distinguish these situations where possible.

### 15.3 Recovery of Uncertain Outcomes

An uncertain operation must not be blindly retried.

Recovery must inspect:

- Current lifecycle state.
- Lifecycle version.
- Lifecycle history.
- Operation identity.
- Idempotency information.
- Outbox publication state.

If the original transition is confirmed as committed, recovery must return or reconstruct its recorded outcome without applying it again.

If the transition is confirmed not to have been committed, the operation may be safely retried according to its idempotency contract.

If the outcome cannot be established, the service must preserve the uncertainty and report it.

### 15.4 Lifecycle Initialization Recovery

Lifecycle initialization is particularly important because ProjectService creation and WorkflowService initialization are separate operations.

An interrupted creation flow must not result in a project being treated as fully initialized when that cannot be established.

The platform-level coordination flow must be able to identify projects requiring lifecycle initialization recovery.

WorkflowService must expose enough information to distinguish an uninitialized project from a project with a valid initial lifecycle state.

### 15.5 No Automatic Business Compensation

WorkflowService must not automatically reverse a previously committed lifecycle transition merely because a later workflow action failed.

Any compensating lifecycle transition must be an explicit business operation, validated against current state and authorized through the Orchestrator.

## 16. Security and Authorization Boundaries

WorkflowService is not an authorization service.

It must operate within the authorized application path established by the Orchestrator.

The implementation must:

- Accept only trusted operation context.
- Preserve actor identity and authorization references.
- Validate request structure.
- Reject missing or malformed trusted context.
- Avoid accepting arbitrary actor identity from agents.
- Avoid exposing internal persistence interfaces.
- Avoid exposing sensitive operational information.
- Respect platform restrictions communicated by the Orchestrator.

Business validation and authorization must remain separate.

WorkflowService may reject an operation because its lifecycle conditions are not satisfied, even when the actor is authorized.

The Orchestrator may reject an operation because the actor is not authorized, even when the requested transition is business-valid.

Neither decision substitutes for the other.

## 17. Observability and Diagnostics

WorkflowService must integrate with the platform's established logging and diagnostic mechanisms.

Structured logs should include, where applicable:

- Project identifier.
- Lifecycle operation identifier.
- Lifecycle version.
- Changed lifecycle dimension.
- Previous and target values.
- Correlation identifier.
- Causation reference.
- Result category.
- Error code.
- Duration.

Logs must not contain secret values or unnecessary sensitive information.

The component should expose useful operational measurements, including:

- Lifecycle initialization outcomes.
- Transition requests.
- Accepted and rejected transitions.
- Concurrency conflicts.
- Unmet prerequisites.
- Unavailable prerequisite information.
- Uncertain operations.
- Recovery outcomes.
- Pending lifecycle event publication.

Metrics and diagnostics must not become alternative sources of authoritative lifecycle state.

## 18. Configuration

WorkflowService configuration must remain separate from project lifecycle state.

Potential configuration includes:

- Persistence settings.
- Operation timeout limits.
- History query limits.
- Recovery batch limits.
- Diagnostic verbosity.
- Operational thresholds.

Lifecycle business rules must not be silently changed through ordinary runtime configuration.

Changes to lifecycle behavior, transition rules, or mandatory prerequisites require explicit versioned design and approval.

Runtime configuration changes must not retroactively alter an operation already in progress.

The platform's Configuration Management component owns configuration management and validation.

WorkflowService must not maintain an independent configuration system.

## 19. Testing and Quality Requirements

The architecture must support testing at multiple levels.

### 19.1 Domain Tests

Verify:

- Phase transition policy behavior.
- Operational-status transition policy behavior.
- Cross-dimensional invariants.
- Terminal-state restrictions.
- Phase-specific prerequisites.
- Invalid and unsupported values.
- No-op semantics.

### 19.2 Application-Service Tests

Verify:

- Lifecycle initialization.
- Lifecycle retrieval.
- Phase transition requests.
- Operational-status transition requests.
- Evaluation without application.
- Lifecycle history.
- Idempotency.
- Error mapping.
- Trusted operation context.

### 19.3 Persistence Tests

Verify:

- Atomic state and history persistence.
- Optimistic concurrency.
- Version increments.
- No-op persistence behavior.
- Idempotency records.
- Transactional Outbox consistency.
- Database interruption behavior.

### 19.4 Integration Tests

Verify:

- ProjectService relationship.
- TaskService lifecycle queries.
- ApprovalService prerequisite evaluation.
- EventPublisher integration.
- Orchestrator authorization path.
- WorkflowCoordinator interaction.
- Platform restriction handling.

### 19.5 Recovery Tests

Verify:

- Interrupted initialization.
- Interrupted transitions.
- Committed state with pending event publication.
- Duplicate request delivery.
- Uncertain operation outcomes.
- Recovery after process restart.
- Inconsistent lifecycle records.

### 19.6 Architectural Tests

Verify that:

- ProjectService does not own lifecycle state.
- WorkflowCoordinator does not implement lifecycle transition rules.
- TaskService does not modify project lifecycle state.
- WorkflowService does not access other components' databases.
- WorkflowService does not bypass Orchestrator authorization.
- WorkflowService uses the common EventPublisher.
- No alternative lifecycle state store is introduced.

The complete test catalogue will be defined in the dedicated test strategy.

## 20. Implementation Considerations

### 20.1 Initial Technology

The initial implementation is expected to use:

- Python.
- SQLite.
- Repository abstractions.
- Immutable data-transfer objects where appropriate.
- Explicit domain policies.
- The established EventPublisher and Transactional Outbox infrastructure.

The architecture must not depend on a specific ORM or database framework.

### 20.2 Layering

The implementation should follow the platform's established architectural layering and dependency inversion principles.

The intended dependency direction is:

- Domain policies contain lifecycle business rules.
- Application services coordinate lifecycle operations.
- Repository interfaces abstract persistence.
- Infrastructure implements repository and event integration details.

Domain policies must not depend on SQLite, EventPublisher implementations, or external application services.

### 20.3 Shared Abstractions

WorkflowService must reuse established platform abstractions where appropriate.

It must not introduce alternative implementations of:

- Event infrastructure.
- Logging.
- Configuration.
- Secret management.
- Authorization.
- Platform lifecycle management.

New interfaces must be justified by a distinct responsibility and must not duplicate an existing contract.

### 20.4 Statelessness

WorkflowService application components should remain stateless between operations wherever practical.

Authoritative lifecycle state belongs in persistence.

Policies and evaluators should receive the information required for an operation and return explicit results.

Recovery must not depend on in-memory state surviving a process restart.

## 21. Architectural Decisions

The following decisions are established by this design:

1. WorkflowService is the sole authoritative owner of project lifecycle state.
2. Project lifecycle phase and operational status are independent dimensions.
3. ProjectService owns project identity and administrative information, not lifecycle state.
4. WorkflowCoordinator coordinates lifecycle progression but does not implement lifecycle rules.
5. WorkflowService validates and applies lifecycle transitions.
6. The Orchestrator retains operational and authorization authority.
7. TaskService owns task state and must respect authoritative project lifecycle conditions.
8. ApprovalService remains the authority for human approval decisions.
9. Lifecycle history is immutable and owned by WorkflowService.
10. Lifecycle changes use optimistic concurrency control.
11. Lifecycle state, history, and publication intent must be persisted consistently.
12. The common EventPublisher and Transactional Outbox infrastructure must be reused.
13. Cross-component operations do not assume a global transaction.
14. Uncertain outcomes must be inspected before retry.
15. SQLite is the initial persistence technology.
16. WorkflowService must not introduce an independent event, authorization, or configuration infrastructure.

## 22. Open Design Decisions

The following decisions require explicit resolution during the interface specification and subsequent implementation design.

They must not be silently inferred from this architecture document.

### 22.1 Initial Lifecycle State

Determine:

- Initial project phase.
- Initial operational status.
- Whether initialization is a distinct operation or part of a coordinated creation workflow.
- Conditions under which an initialized project becomes eligible for normal work.

### 22.2 Phase Transition Matrix

Define:

- Permitted transitions between phases.
- Whether backward transitions are permitted.
- Conditions for returning to an earlier phase.
- Whether some transitions require a new approval cycle.
- Whether phase changes can skip intermediate phases.

### 22.3 Operational-Status Transition Matrix

Define:

- Permitted transitions between operational statuses.
- Who may request each transition.
- Conditions for resuming from PAUSED or BLOCKED.
- Conditions for entering WAITING_APPROVAL.
- Conditions for entering COMPLETED or CANCELLED.
- Whether any controlled reopening operation is required in the future.

### 22.4 Phase-Specific Prerequisites

Define the authoritative prerequisites for entering and leaving each phase.

Identify:

- Required tasks and their completion conditions.
- Required artifacts and exact versions.
- Required approval decisions.
- Required validation outcomes.
- Conditions requiring user intervention.

### 22.5 Cross-Dimensional Invariants

Define which combinations of phase and operational status are valid.

Clarify which combinations are prohibited and how existing state is handled if an invariant becomes invalid because of a later external change.

### 22.6 Prerequisite Evaluation Boundary

Determine:

- Which prerequisite information WorkflowService queries directly.
- Which information may be supplied by WorkflowCoordinator.
- How supplied information is validated.
- How unavailable or inconsistent information affects transition evaluation.
- Whether any prerequisite evaluation requires a persisted evaluation record.

### 22.7 Initialization Failure and Recovery

Define the exact coordination and recovery behavior when ProjectService successfully creates a project but WorkflowService initialization fails or has an uncertain outcome.

### 22.8 Operation and Idempotency Contracts

Define:

- Operation identifier generation.
- Idempotency-key semantics.
- Duplicate request behavior.
- Operation outcome inspection.
- Retention of operation records.

### 22.9 History Retention

Define:

- Lifecycle history retention policy.
- Pagination and filtering.
- Whether administrative corrections require a separate history event.
- Whether history export is required in the MVP.

### 22.10 Lifecycle Policy Versioning

Determine whether lifecycle policies need explicit versions recorded with transition decisions, particularly if business rules evolve after projects have already been created.

### 22.11 Event Catalogue

Define the exact event names, payload contracts, versioning, and compatibility requirements.

These decisions should be aligned with the platform's established Event Infrastructure.

---

## 23. Conclusion

WorkflowService provides the authoritative business foundation for project lifecycle management.

Its responsibility is deliberately narrower than WorkflowCoordinator's overall workflow coordination role and distinct from ProjectService's administrative responsibilities.

The central architectural rule is:

**WorkflowCoordinator decides when a lifecycle transition should be considered. WorkflowService determines whether that transition is valid and applies it. The Orchestrator retains operational and authorization authority.**

This separation prevents lifecycle rules from being duplicated across components, keeps project state authoritative, and provides a consistent foundation for traceable and recoverable project progression.

The next design stage is to translate this architecture into a complete interface specification, resolving the open lifecycle rules and defining the exact contracts required by WorkflowCoordinator, ProjectService, TaskService, and the Orchestrator.