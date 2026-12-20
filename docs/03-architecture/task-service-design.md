# TaskService — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** TaskService Architecture Design  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial design proposal  
**Destination:** `docs/03-architecture/task-service-design.md`

---

## 1. Purpose

This document defines the architecture, responsibilities, boundaries, and internal organization of the `TaskService` component.

TaskService manages the tasks that constitute the work required to develop a software project.

It provides the authoritative application-level operations for creating, retrieving, updating, assigning, activating, blocking, completing, failing, cancelling, and retrying tasks.

Its purpose is to ensure that development work is represented consistently, that task dependencies and assignments are managed explicitly, and that task state changes remain traceable and recoverable.

TaskService is an application service within the AI-Software-Development-Team platform.

It operates under the authority of the Orchestrator and cooperates with WorkflowCoordinator, AgentManager, ExecutionController, and other application services.

It does not replace any of these components.

## 2. Architectural Principles

TaskService follows these principles:

1. **Single ownership:** TaskService is the authoritative owner of task business data and task lifecycle state.
2. **Separation of concerns:** TaskService manages tasks, not project workflows or technical executions.
3. **Explicit state transitions:** Task state changes must be validated and persisted through controlled operations.
4. **Dependency integrity:** Task dependencies must remain valid, consistent, and free of cycles.
5. **Traceability:** Task operations must preserve their project, assignment, execution, event, and causal relationships.
6. **Idempotency:** Repeated requests must not produce unintended duplicate logical effects.
7. **Concurrency control:** Concurrent modifications must not silently overwrite newer task information.
8. **Recoverability:** Incomplete or uncertain operations must be inspectable and reconciled.
9. **No implicit success:** An execution result or agent response must not automatically be interpreted as functional task completion.
10. **Authorization boundaries:** TaskService does not independently grant permissions or bypass Orchestrator controls.
11. **Dependency inversion:** The application service depends on repository and infrastructure abstractions.
12. **Immutable contracts:** Data exchanged across component boundaries should be immutable wherever practical.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

TaskService is responsible for:

1. Creating tasks associated with an existing project.
2. Retrieving individual tasks and task collections.
3. Updating task descriptions, objectives, restrictions, and other permitted administrative information.
4. Managing task assignments.
5. Managing task priorities.
6. Managing dependencies between tasks.
7. Validating task eligibility for activation.
8. Applying task state transitions.
9. Recording task completion and failure outcomes.
10. Registering and validating task retries.
11. Recording task cancellation and reassignment.
12. Maintaining task versions and concurrency invariants.
13. Preserving task history and relevant relationships.
14. Publishing task-related domain events through the established event infrastructure.
15. Supporting recovery and reconciliation of incomplete task operations.

### 3.2 Explicit Exclusions

TaskService must not:

- Coordinate the overall development workflow.
- Decide which project phase should be active.
- Implement project lifecycle transitions.
- Create or modify project administrative information.
- Invoke agents or communicate directly with LLM providers.
- Build agent execution contexts.
- Execute tools.
- Start Docker containers or operating-system processes.
- Schedule technical executions or manage execution queues.
- Reserve or release technical resources.
- Implement human approval decisions.
- Grant permissions independently of the Orchestrator.
- Manage generated artifacts or Git repositories.
- Maintain independent copies of project lifecycle state.
- Interpret an agent response as automatic proof of task completion.
- Interpret a successful process exit as automatic proof of functional task success.

These responsibilities remain with the appropriate platform components.

## 4. Relationship with Other Components

### 4.1 Orchestrator

The Orchestrator is the central coordination and authorization authority.

It coordinates TaskService operations and ensures that requests comply with:

- Actor permissions.
- Project restrictions.
- Current project lifecycle state.
- Applicable policies.
- Approval requirements.
- Emergency Stop restrictions.
- Other platform-level constraints.

TaskService validates task-specific business invariants, but it does not replace the Orchestrator's authorization responsibilities.

An agent cannot directly modify task state by invoking TaskService outside the authorized platform path.

### 4.2 ProjectService

ProjectService owns project identity and administrative information.

TaskService depends on ProjectService, or an appropriate project-query abstraction, to verify that a project exists and to obtain the information needed for task operations.

TaskService must not maintain a competing copy of project information.

A task belongs to one project. Its `project_id` is stable after creation.

Changing the project associated with an existing task is not part of the MVP. If work must move to another project, the platform should use an explicit controlled process rather than silently changing task ownership.

### 4.3 WorkflowService

WorkflowService owns project lifecycle rules and transitions.

TaskService must respect the authoritative project phase and operational status when validating task operations.

For example:

- A task must not be activated when the project is paused.
- New work must not be initiated for a cancelled or completed project.
- Operations requiring an approval must respect the applicable approval condition.

TaskService does not implement project lifecycle rules itself.

WorkflowService remains responsible for validating and applying project phase and operational-status transitions.

### 4.4 WorkflowCoordinator

WorkflowCoordinator manages logical workflow progression.

It evaluates project and task information, determines which tasks are eligible to proceed, and coordinates their activation through TaskService.

TaskService provides authoritative task information and validates the requested task operations.

The responsibilities are distinct:

| WorkflowCoordinator | TaskService |
|---|---|
| Evaluates workflow progression | Owns task business state |
| Determines which work should proceed | Validates task eligibility |
| Coordinates task activation | Applies task activation |
| Reacts to task outcomes | Records task outcomes |
| Coordinates workflow retries | Validates and registers task retries |

WorkflowCoordinator must not maintain an independent task state or dependency model.

TaskService must not implement an alternative workflow planner.

### 4.5 AgentManager

AgentManager manages the lifecycle of agent invocations.

TaskService provides the task information required to identify and assign work.

AgentManager validates the compatibility between an agent invocation, its task contract, and the selected agent implementation.

An agent assignment does not itself authorize invocation.

TaskService does not invoke the assigned agent.

Agent results are returned through the authorized platform path and may be used as evidence when evaluating a task outcome.

### 4.6 ExecutionController

ExecutionController manages technical process execution.

TaskService owns the logical task. ExecutionController owns individual technical executions associated with that task.

A task may have multiple technical executions over time.

For example, a task may require:

- A build execution.
- Several test executions.
- A dependency installation.
- A retry after a technical failure.

Each execution has its own `execution_id` and lifecycle.

A successful technical execution does not necessarily mean that the task has been completed successfully.

TaskService must not duplicate execution status or process lifecycle information.

### 4.7 ApprovalService

ApprovalService owns human approval requests and decisions.

TaskService may expose task information required to establish approval prerequisites, but it does not create or decide approvals independently.

Where task completion or progression requires human approval, the appropriate approval condition must be verified through ApprovalService and the applicable workflow coordination.

A task must not be marked complete merely because an agent or another component claims that an approval was obtained.

### 4.8 EventPublisher and Project Event Log

TaskService publishes relevant domain events through the existing EventPublisher abstraction.

Task events are persisted using the platform's established Event Log and Transactional Outbox mechanisms.

TaskService must not introduce an independent event infrastructure.

Events provide traceability and allow other components, including WorkflowCoordinator, to react to task changes.

Events do not grant authorization or directly invoke agents.

## 5. Task Domain Model

### 5.1 Task Identity

Each task has a unique, stable `task_id`.

The identifier must not be reused for another task.

Every task belongs to exactly one project through `project_id`.

A task may have relationships with:

- Other tasks through dependencies.
- One or more assignments over its lifetime.
- Agent invocations.
- Technical executions.
- Artifacts and artifact versions.
- Events and operation records.
- Previous task attempts or retry records.

These relationships must remain traceable without duplicating the authoritative information owned by other components.

### 5.2 Task Information

The conceptual task model includes:

- `task_id`
- `project_id`
- `title`
- `description`
- `objectives`
- `constraints`
- `acceptance_criteria`
- `task_type`
- `priority`
- `status`
- `dependencies`
- `assignment`
- `artifact_refs`
- `created_at`
- `updated_at`
- `version`

The exact structures and enumerations will be defined in the interface specification.

The model must distinguish between information describing the work and information describing its current operational state.

### 5.3 Task Description and Objectives

A task must describe the work to be performed with enough precision to support planning, assignment, execution, and evaluation.

The description and objectives should identify the expected contribution to the project.

Acceptance criteria define the conditions that must be satisfied before the task can be considered functionally complete.

TaskService stores and validates the structural consistency of this information.

It does not determine the technical correctness of generated code or other deliverables.

### 5.4 Task Constraints

Task constraints express restrictions applicable to the task.

Examples include:

- Required technologies.
- Architectural restrictions.
- Dependencies on existing components.
- Security requirements.
- Required output formats.
- Restrictions on modifying existing artifacts.
- Project-specific implementation constraints.

Constraints must remain explicit and traceable.

TaskService must not silently discard or reinterpret constraints during task updates or reassignment.

### 5.5 Task Type

A task type identifies the general nature of the work.

Possible conceptual categories include:

- Analysis.
- Design.
- Implementation.
- Review.
- Testing.
- Documentation.
- Integration.
- Maintenance.

The initial catalogue should remain controlled and extensible.

Task type is descriptive classification. It does not automatically determine authorization, agent selection, or technical execution behavior.

Those decisions belong to the responsible components.

### 5.6 Priority

Task priority represents the relative importance of a task within the development process.

The platform uses the established priority levels:

- `LOW`
- `NORMAL`
- `HIGH`
- `CRITICAL`

The Director may propose a priority change.

The Orchestrator validates the proposal and the responsible service records an authorized change.

TaskService maintains the effective task priority.

Priority must not override:

- Authorization.
- Mandatory human approvals.
- Task dependencies.
- Project lifecycle restrictions.
- Emergency Stop.
- Resource limits.
- Technical execution constraints.

Priority influences planning and scheduling but does not guarantee immediate execution.

ExecutionController applies the effective priority when scheduling technical executions.

## 6. Task Lifecycle and State Management

### 6.1 Task Status Ownership

TaskService is the authoritative owner of task status.

Other components may request or coordinate status changes, but they must not directly modify the task entity or maintain competing task status values.

The final status catalogue and transition matrix will be defined in the interface specification.

The initial conceptual lifecycle should distinguish the following situations:

- **PENDING:** The task exists but has not yet been made available for work.
- **READY:** The task's business prerequisites are satisfied and it may be considered for activation.
- **ACTIVE:** The task is currently authorized to proceed.
- **BLOCKED:** A condition prevents further progress.
- **COMPLETED:** The task's acceptance conditions have been satisfied and completion has been confirmed.
- **FAILED:** The task cannot be completed successfully under its current attempt or conditions.
- **CANCELLED:** The task has been explicitly cancelled.

These are proposed conceptual states, not a finalized interface contract.

The implementation must define permitted transitions and the conditions required for each transition.

### 6.2 Task Creation

A task is created through an explicit application-service operation.

Creation must validate:

- The project exists.
- Required task information is present.
- The task type and priority are supported.
- Dependencies are valid.
- Referenced resources are structurally valid.
- The request is authorized by the Orchestrator.

Creation must produce a unique task identity.

The initial status is assigned by TaskService according to the task creation rules.

Task creation must not automatically activate an agent or start a technical execution.

### 6.3 Task Activation

Activation makes a task available to proceed through the development workflow.

Before applying activation, TaskService must validate the applicable task-specific conditions.

These include:

- The task exists.
- The task is in a state from which activation is permitted.
- Required dependencies have been completed.
- The task is not cancelled or already completed.
- Required assignment information is available when applicable.
- The project permits the operation.
- Required approval and other business prerequisites are satisfied.

WorkflowCoordinator determines when activation should be considered.

TaskService validates and applies the operation.

ExecutionController independently determines whether a requested technical execution can be admitted and scheduled.

Task activation does not guarantee immediate execution.

### 6.4 Task Blocking

A task may be blocked when a condition prevents safe or valid continuation.

Examples include:

- An incomplete dependency.
- Missing required information.
- A pending human approval.
- An unresolved architectural decision.
- An unavailable external dependency.
- A required artifact that cannot be obtained.
- An inconsistent or uncertain previous operation.

A blocked task must preserve the reason and, where possible, a reference to the authoritative source of the condition.

TaskService records the task state and associated information.

WorkflowCoordinator evaluates the effect on the overall project workflow.

A task must not be unblocked solely because an agent reports that the problem has been resolved. The relevant condition must be verified.

### 6.5 Task Completion

Task completion is a business outcome.

A task may be marked completed only after its applicable acceptance conditions have been evaluated and satisfied.

Evidence may include:

- Agent results.
- Review outcomes.
- Test results.
- Artifact references and versions.
- Required human approvals.
- Other verifiable results relevant to the task.

The responsible components provide authoritative information for their respective domains.

TaskService validates and records the completion operation.

It does not independently perform code review, execute tests, or approve artifacts.

A successful agent invocation or technical process exit is insufficient by itself to establish functional task completion.

### 6.6 Task Failure

A task may fail when its current attempt cannot satisfy its objectives or when an unrecoverable condition prevents continuation.

Failure must preserve:

- The reason for failure.
- Relevant operation references.
- Related execution or agent invocation references.
- The current task version.
- Relevant timestamps.
- Available diagnostic information.

Failure must not erase previous results or historical attempts.

A failed task may be eligible for retry, correction, reassignment, or cancellation according to the applicable business rules.

### 6.7 Task Cancellation

Cancellation is an explicit business operation.

TaskService validates whether cancellation is permitted and records the resulting task state.

Cancellation of a task does not automatically terminate an associated technical execution.

If an execution is active, the appropriate cancellation request must be coordinated with ExecutionController.

The task and execution outcomes must remain independently traceable.

A cancellation request must not be interpreted as proof that a technical process has stopped.

## 7. Task Dependencies

### 7.1 Dependency Model

A task may depend on one or more other tasks.

A dependency indicates that a prerequisite task must reach an acceptable outcome before the dependent task may proceed.

Dependencies are represented as directed relationships.

For example:

`Task A -> Task B`

means that Task B depends on Task A.

TaskService owns the authoritative dependency relationships.

WorkflowCoordinator uses this information when evaluating workflow progression.

### 7.2 Dependency Validation

When creating or modifying dependencies, TaskService must validate:

- The referenced tasks exist.
- The tasks belong to the same project.
- A task cannot depend on itself.
- Duplicate dependencies are not introduced.
- The resulting dependency graph contains no cycles.
- The dependency relationship is compatible with the current task states.

A dependency graph containing a cycle must be rejected.

The validation must consider the resulting graph, not only the newly submitted relationship.

### 7.3 Dependency Completion

A dependency is satisfied only when the prerequisite task reaches an outcome explicitly accepted by the dependency rules.

For the MVP, successful task completion is the normal condition for satisfying a dependency.

A failed or cancelled prerequisite must not silently satisfy a dependency.

Exceptional cases, such as explicitly waived dependencies, require a controlled and traceable operation. They must not be inferred by WorkflowCoordinator or an agent.

### 7.4 Dependency Changes

Dependencies may be modified through explicit TaskService operations.

Changes must preserve graph integrity and concurrency guarantees.

A dependency must not be removed or modified silently when the affected task has already progressed in a way that makes the change inconsistent.

Where a change affects an active task or previously completed work, TaskService must apply the appropriate validation and preserve the historical information.

## 8. Task Assignment

### 8.1 Assignment Ownership

TaskService owns task assignment information.

An assignment identifies the agent or other authorized execution responsibility associated with the task.

The assignment model must support:

- Initial assignment.
- Reassignment.
- Assignment history.
- Assignment removal when permitted.
- Validation of assignment compatibility.

The exact assignment structure will be defined in the interface specification.

### 8.2 Assignment Validation

TaskService validates the business-level assignment conditions.

These may include:

- The task is eligible for assignment.
- The assigned agent or role is recognized.
- The assignment is compatible with the task type and project constraints.
- The assignment does not violate applicable task rules.

AgentManager remains responsible for validating agent implementation and contract compatibility before invocation.

TaskService must not duplicate AgentRegistry or AgentManager responsibilities.

### 8.3 Reassignment

Reassignment must be an explicit operation.

It must preserve the previous assignment and the reason for the change when applicable.

Reassignment must not silently modify an agent invocation that is already running.

An active invocation remains associated with the assignment and task context under which it was initiated.

Any new assignment applies to subsequent work, subject to the applicable lifecycle rules.

## 9. Retry Management

### 9.1 Task Retry

TaskService validates whether a failed or otherwise eligible task may be retried.

It records the retry relationship and the reason for the retry.

A retry must preserve the identity of the logical task.

The retry does not create an unrelated new task.

The platform must preserve the history of previous attempts and their outcomes.

### 9.2 Relationship with ExecutionController

A task retry and a technical execution retry are distinct concepts.

TaskService validates the business-level retry and records the task retry relationship.

ExecutionController manages technical execution attempts and verifies that previous executions are no longer active or uncertain in a way that makes a new execution unsafe.

WorkflowCoordinator reintegrates the eligible task into the logical workflow.

The three components must not duplicate each other's retry responsibilities.

### 9.3 Retry Restrictions

Automatic retry must not occur when:

- The previous operation outcome is unknown.
- A previous execution may still be active.
- Termination cannot be confirmed when required.
- The operation may have produced non-idempotent external effects.
- Required approvals are missing.
- The task is no longer eligible.
- Applicable retry limits have been reached.

Retry limits and delay policies must be bounded and configurable.

An uncertain outcome must be reconciled before another attempt is initiated.

### 9.4 Retry History

Retry information should preserve:

- Original task identity.
- Attempt identity or sequence.
- Previous attempt reference.
- Retry reason.
- Requesting actor or component.
- Relevant operation identifiers.
- Creation timestamp.
- Resulting task state.

Historical results must not be overwritten by later attempts.

## 10. Internal Architecture

TaskService acts as an application-service façade coordinating specialized internal responsibilities.

The initial internal decomposition is:

### 10.1 TaskApplicationService

Provides the public TaskService operations.

Responsibilities include:

- Receiving task requests.
- Coordinating task validation.
- Delegating persistence operations.
- Coordinating task state transitions.
- Managing operation outcomes.
- Publishing relevant domain events.
- Returning structured results.

It must not implement technical execution or workflow planning.

### 10.2 TaskValidator

Validates task-specific business invariants.

Responsibilities include:

- Validating task creation information.
- Validating task updates.
- Validating status transitions.
- Validating assignment changes.
- Validating priority changes.
- Validating retry eligibility.
- Validating dependency relationships.

It must not duplicate Orchestrator authorization policies or project lifecycle transition rules.

### 10.3 TaskDependencyService

Manages dependency-specific business operations.

Responsibilities include:

- Adding dependencies.
- Removing permitted dependencies.
- Retrieving dependency relationships.
- Validating dependency graph integrity.
- Detecting cycles.
- Evaluating dependency completion information.
- Identifying tasks whose dependencies remain unresolved.

It does not schedule task execution.

Its results provide authoritative dependency information to TaskService and WorkflowCoordinator.

### 10.4 TaskAssignmentService

Manages task assignments and reassignment.

Responsibilities include:

- Validating assignment requests.
- Recording assignments.
- Recording reassignment history.
- Retrieving current assignments.
- Preserving assignment relationships with previous work.

It does not invoke agents or select LLM providers.

### 10.5 TaskLifecycleManager

Coordinates task lifecycle operations.

Responsibilities include:

- Applying permitted task transitions.
- Validating transition prerequisites.
- Recording task outcomes.
- Managing cancellation operations.
- Coordinating retry registration.
- Preserving task lifecycle history.

It does not manage project lifecycle transitions.

### 10.6 TaskRepository

Defines the persistence abstraction for task entities and their authoritative information.

Responsibilities include:

- Creating task records.
- Retrieving tasks.
- Listing tasks.
- Updating task information with optimistic concurrency control.
- Persisting task relationships.
- Supporting queries by project, status, assignment, or other relevant attributes.

TaskRepository must not implement application authorization or workflow planning.

### 10.7 TaskHistoryRepository

Provides access to historical task information when the persistence model requires a separate history abstraction.

Responsibilities include:

- Recording relevant task changes.
- Retrieving previous task states or attempts.
- Preserving assignment history.
- Supporting task retry history.
- Supporting audit and recovery queries.

The implementation may use the same underlying database as TaskRepository.

This is a logical responsibility boundary, not a requirement for a separate database or independent persistence subsystem.

### 10.8 TaskOperationRepository

Persists operation-level information required for idempotency and recovery.

Responsibilities include:

- Recording operation identifiers.
- Recording operation progress.
- Associating requests with their results.
- Identifying incomplete operations.
- Supporting reconciliation of uncertain outcomes.

It must reuse the platform's established operation and persistence conventions wherever possible.

It must not introduce a competing general-purpose operation-management subsystem.

## 11. Persistence and Consistency

### 11.1 Persistence Model

TaskService uses repository abstractions.

The initial implementation is expected to use the platform's SQLite persistence infrastructure.

The database model must preserve task identity, project association, dependencies, assignments, task versions, and relevant historical information.

TaskService must not expose database-specific structures through its public contracts.

### 11.2 Optimistic Concurrency

Task entities must use optimistic concurrency control.

A state-changing operation must verify the expected task version before applying the update.

If the supplied version is outdated, the operation must fail explicitly.

Concurrent changes must not silently overwrite each other.

An operation that produces no effective state change must not artificially increment the task version or publish a state-change event.

### 11.3 Atomicity

A task state change and its corresponding persisted event must remain consistent.

Where both must be persisted together, the platform's Transactional Outbox mechanism must be used.

TaskService must not report a successful state change if the required persistence operation failed.

### 11.4 Historical Preservation

Task history must preserve relevant changes and outcomes.

The system must not silently rewrite previous task results, assignments, or retry information.

Corrections and reconciliations must be represented through explicit operations and corresponding records or events.

### 11.5 Idempotency

Operations with relevant side effects must support the platform's idempotency conventions.

Repeated delivery of the same logical request must not create duplicate tasks, duplicate assignments, duplicate retry registrations, or duplicate state transitions.

The idempotency mechanism must distinguish a genuine repeated request from a new operation that happens to contain similar data.

### 11.6 Uncertain Outcomes

When an operation may have been persisted but its response was lost, TaskService must preserve the uncertainty until the outcome can be established.

It must not blindly repeat a potentially completed operation.

Recovery must inspect persisted operation information and authoritative task state before deciding whether continuation is safe.

## 12. Event Integration

### 12.1 Domain Events

TaskService publishes domain events for relevant task state changes.

The initial event catalogue may include:

- `TASK_CREATED`
- `TASK_UPDATED`
- `TASK_ASSIGNED`
- `TASK_REASSIGNED`
- `TASK_PRIORITY_CHANGED`
- `TASK_DEPENDENCY_ADDED`
- `TASK_DEPENDENCY_REMOVED`
- `TASK_ACTIVATED`
- `TASK_BLOCKED`
- `TASK_UNBLOCKED`
- `TASK_COMPLETED`
- `TASK_FAILED`
- `TASK_CANCELLED`
- `TASK_RETRY_REGISTERED`

The final event names and payload contracts will be established in the interface and event specifications.

Not every internal operation must produce a domain event.

Events should represent meaningful, persisted changes.

### 12.2 Event Information

A task event should contain the applicable information required for traceability:

- Event identifier.
- Event type.
- Aggregate type.
- Task identifier.
- Project identifier.
- Task version.
- Timestamp.
- Correlation identifier.
- Causation identifier.
- Relevant operation reference.
- Contract or schema version.
- Relevant event data.

Events must not contain credentials, secrets, or unnecessary sensitive information.

### 12.3 Event Publication

TaskService publishes events through EventPublisher.

The existing Project Event Log remains the authoritative event infrastructure.

Event publication must respect the established requirements for:

- Transactional consistency.
- Idempotent processing.
- Duplicate delivery.
- Retry and backoff.
- Correlation and causation.
- Consumer progress tracking.

TaskService must not implement a separate event queue or event log.

### 12.4 Event Consumers

TaskService may consume events from other components when required for task-specific business operations.

Examples include events that indicate:

- A project has been cancelled.
- A relevant approval has been granted or rejected.
- A technical execution has completed.
- A technical execution has failed.
- An external operation has an uncertain outcome.

An incoming event is evidence of a recorded outcome, not authorization to perform an operation.

Event processing must be idempotent.

TaskService must not assume that event arrival order is globally guaranteed.

Where ordering matters, it must use the relevant aggregate version and authoritative state.

## 13. Recovery and Reconciliation

TaskService must support recovery after process interruption or application restart.

Recovery responsibilities include:

1. Identifying incomplete task operations.
2. Inspecting persisted operation information.
3. Retrieving the authoritative task state.
4. Checking whether an operation was already applied.
5. Identifying missing or duplicate event publication.
6. Reconciling task state with relevant external operation outcomes.
7. Preserving uncertain results when reconciliation is not possible.
8. Requesting intervention when safe continuation cannot be established.

Recovery must not automatically activate, complete, cancel, or retry tasks based solely on incomplete in-memory information.

A technical execution that timed out or became uncertain must not be treated as terminated without confirmation from ExecutionController.

Task history must remain intact throughout recovery.

## 14. Errors and Exceptional Conditions

TaskService must return structured errors using the platform's established error model.

The initial conceptual error categories include:

| Error | Meaning |
|---|---|
| `TASK_NOT_FOUND` | The requested task does not exist. |
| `PROJECT_NOT_FOUND` | The associated project does not exist. |
| `INVALID_TASK_DATA` | Task information is structurally or semantically invalid. |
| `INVALID_TASK_STATE` | The requested operation is not permitted in the current task state. |
| `INVALID_TASK_TRANSITION` | The requested state transition is not permitted. |
| `TASK_DEPENDENCY_INVALID` | A dependency relationship is invalid. |
| `TASK_DEPENDENCY_CYCLE` | The resulting dependency graph contains a cycle. |
| `TASK_DEPENDENCY_UNSATISFIED` | A required dependency has not been satisfied. |
| `TASK_ASSIGNMENT_INVALID` | The requested assignment is invalid. |
| `TASK_RETRY_NOT_ALLOWED` | The task is not eligible for retry. |
| `TASK_VERSION_MISMATCH` | The task has been modified since the supplied version. |
| `PROJECT_OPERATION_NOT_ALLOWED` | The project state or policy prevents the operation. |
| `APPROVAL_REQUIRED` | A required approval has not been obtained. |
| `OPERATION_OUTCOME_UNKNOWN` | The operation outcome cannot currently be established. |
| `DEPENDENCY_UNAVAILABLE` | A required application component is unavailable. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

The final error catalogue and mapping to PlatformError will be defined in the interface specification.

Errors returned to users must not expose internal implementation details, credentials, or sensitive diagnostic information.

Detailed diagnostic information belongs in controlled platform logs.

## 15. Security and Authorization

TaskService operates within the platform's centralized authorization architecture.

The Orchestrator remains responsible for effective authorization.

TaskService must nevertheless enforce business-level safeguards, including:

- Validating that the target task belongs to the intended project.
- Preventing unauthorized changes to task information.
- Preventing unauthorized assignment or reassignment.
- Preventing invalid dependency modifications.
- Rejecting invalid state transitions.
- Preserving approval requirements.
- Preventing operations against cancelled or completed projects when prohibited.
- Preventing unauthorized retry registration.
- Avoiding disclosure of task information outside the authorized project context.

These checks are defense in depth and do not replace Orchestrator authorization.

Agent proposals and task data must be treated as untrusted input until validated through the authorized application path.

## 16. Observability

TaskService must provide structured logs and metrics using the platform's established observability mechanisms.

Relevant information includes:

- `task_id`
- `project_id`
- Operation identifier.
- Correlation identifier.
- Causation identifier.
- Operation type.
- Previous and resulting task versions.
- Previous and resulting task states.
- Assignment changes.
- Dependency changes.
- Retry registration.
- Operation outcome.
- Error category.
- Processing duration.

Logs must not expose credentials, secrets, or unnecessary task content.

TaskService must use the platform's existing correlation and tracing conventions.

It must not introduce an independent observability subsystem.

## 17. Configuration

TaskService may use configuration for:

- Maximum task description and metadata sizes.
- Supported task types.
- Supported priority values.
- Dependency validation limits.
- Maximum number of dependencies per task, if required.
- Retry limits and retry delay policies.
- Pagination limits.
- Relevant operation timeouts.

Configuration must be validated during application startup.

Security-sensitive values must use the platform's SecretManager and established configuration rules.

Runtime configuration changes must not silently alter the semantics of already-running operations.

## 18. Testing and Quality Requirements

TaskService must be designed for independent testing.

The architecture must support:

- Unit testing of task validation and lifecycle rules.
- Unit testing of dependency graph validation.
- Unit testing of assignment and retry rules.
- Component testing with controlled repository implementations.
- Contract testing of the public TaskService interface.
- Persistence testing with SQLite.
- Concurrency testing for optimistic updates.
- Idempotency testing for repeated operations.
- Event and Transactional Outbox consistency testing.
- Recovery testing after interrupted operations.
- Security testing of task and project boundaries.
- Integration testing with ProjectService, WorkflowService, ApprovalService, and other relevant components.
- Architecture tests verifying dependency boundaries.

The detailed test strategy will be defined in a separate document.

## 19. MVP Scope

The initial TaskService implementation should support:

1. Task creation and retrieval.
2. Task listing and filtering by project.
3. Task information updates.
4. Task assignment and reassignment.
5. Task priority management.
6. Task dependency management.
7. Dependency graph validation and cycle detection.
8. Controlled task lifecycle transitions.
9. Task blocking and unblocking.
10. Task completion and failure registration.
11. Task cancellation.
12. Task retry registration and validation.
13. Optimistic concurrency control.
14. Idempotent operations.
15. Task history and traceability.
16. Event publication through the existing infrastructure.
17. Recovery and reconciliation of incomplete operations.
18. SQLite persistence.

The MVP does not require:

- Distributed task scheduling.
- A separate task orchestration engine.
- An independent execution queue.
- Direct agent invocation.
- Direct process execution.
- Dynamic task-type plugins.
- Complex resource allocation.
- Automatic dependency waiver.
- Arbitrary user-defined dependency graph execution.
- Distributed database infrastructure.

## 20. Future Evolution

The architecture should allow future extensions without changing the fundamental responsibility boundaries.

Possible future capabilities include:

- More sophisticated task decomposition.
- Task templates.
- Task groups and milestones.
- Richer dependency conditions.
- Conditional task activation.
- Task estimation and progress reporting.
- Advanced assignment policies.
- Workload balancing.
- Cross-project task relationships, if explicitly supported by future requirements.
- More detailed task analytics.

These capabilities must be introduced through explicit contracts and controlled architectural changes.

They must not cause TaskService to absorb workflow coordination, agent management, or technical execution responsibilities.

## 21. Architectural Decisions and Open Specification Items

The following decisions are established by this design:

1. TaskService is the authoritative owner of task business state.
2. Every task belongs to one project.
3. TaskService owns dependency relationships and their integrity.
4. TaskService owns assignment and reassignment information.
5. TaskService owns task priority.
6. TaskService validates and applies task lifecycle transitions.
7. TaskService records task outcomes but does not independently establish functional correctness.
8. TaskService validates task retries and preserves retry history.
9. WorkflowCoordinator determines when task activation or workflow continuation should be considered.
10. ExecutionController owns technical execution lifecycle and scheduling.
11. AgentManager owns agent invocation lifecycle.
12. Orchestrator retains centralized authorization authority.
13. TaskService uses the existing persistence and event infrastructure.
14. Task operations must support idempotency, concurrency control, and recovery.

The following items require detailed definition in the interface specification:

- Exact task status enumeration and transition matrix.
- Exact task type catalogue.
- Task assignment contract.
- Dependency representation and supported dependency operations.
- Acceptance-criteria representation.
- Task retry and attempt-history contracts.
- Task operation result structures.
- Error codes and mappings.
- Idempotency request metadata.
- Event payload contracts.
- Repository interfaces.
- Pagination and filtering contracts.
- Detailed concurrency and recovery semantics.

These items must be defined consistently with the existing platform contracts and without duplicating responsibilities owned by other components.

---

**End of document**