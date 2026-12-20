# ExecutionController — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** ExecutionController Architecture Design  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial design proposal  
**Destination:** `docs/03-architecture/execution-controller-design.md`

---

## 1. Purpose

This document defines the architecture and responsibilities of the `ExecutionController` component.

ExecutionController manages the technical execution of platform work. It coordinates execution admission, scheduling, resource reservations, process lifecycle, time limits, cancellation, retries, and recovery.

Its purpose is to ensure that technical work is executed under controlled, observable, resource-bounded, and recoverable conditions.

ExecutionController is an application-level control component. It delegates infrastructure operations to dedicated interfaces and implementations.

It does not replace the Orchestrator, WorkflowCoordinator, AgentManager, ToolManager, or ResourceManager.

## 2. Architectural Principles

ExecutionController follows these principles:

1. **Separation of responsibilities:** technical execution is distinct from workflow coordination, agent invocation, and tool execution.
2. **Deterministic execution control:** execution limits, concurrency, resource constraints, and lifecycle transitions are enforced outside LLM reasoning.
3. **Explicit execution identity:** every technical execution has a persistent identifier and traceable relationship with its originating task and request.
4. **Resource awareness:** execution starts only after the required resources have been reserved.
5. **Controlled concurrency:** independent executions may run concurrently when dependencies, resource availability, and isolation conditions permit.
6. **Safe cancellation:** a cancellation request is not equivalent to confirmed process termination.
7. **No blind retries:** an uncertain execution outcome must be inspected before another execution is started.
8. **Recoverability:** execution state must survive platform restarts and support controlled recovery.
9. **Infrastructure independence:** Docker and other execution technologies are accessed through explicit interfaces.
10. **Observability:** execution lifecycle transitions and relevant technical outcomes are recorded.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

ExecutionController is responsible for:

1. Receiving authorized execution requests from platform components.
2. Validating execution admissibility and applicable technical constraints.
3. Checking execution dependencies and prerequisites.
4. Managing the queue of eligible executions.
5. Applying scheduling priorities and concurrency limits.
6. Requesting and releasing resource reservations through ResourceManager.
7. Creating and supervising technical execution environments.
8. Starting and monitoring processes.
9. Enforcing execution time limits.
10. Coordinating cancellation and termination.
11. Managing controlled retries when execution safety has been established.
12. Persisting execution state and relevant lifecycle information.
13. Recovering interrupted executions after platform restart.
14. Reporting execution outcomes and exceptional conditions to the Orchestrator.

### 3.2 Explicit exclusions

ExecutionController must not:

- Coordinate the overall development workflow.
- Decide which development phase should be active.
- Create, assign, or modify task business data directly.
- Decide whether an agent is authorized to use a tool.
- Execute tools directly.
- Invoke LLM providers.
- Manage the internal interaction loop of an agent.
- Implement application business rules.
- Implement resource accounting independently of ResourceManager.
- Access Docker or operating-system APIs directly from application logic.
- Automatically repeat operations with uncertain outcomes.
- Decide whether generated code is functionally correct.
- Approve artifacts or changes.

The responsible services retain authority over their respective business rules and state.

## 4. Relationship with Other Components

### 4.1 Orchestrator

The Orchestrator is the central coordination authority.

It validates requests, authorization, project state, approval requirements, and applicable policies before coordinating execution.

ExecutionController receives an execution request from trusted platform code after the relevant admission and authorization checks have been completed.

ExecutionController reports the outcome and any condition requiring intervention.

It does not independently grant permissions or override platform policies.

### 4.2 WorkflowCoordinator

WorkflowCoordinator manages logical development workflow progression.

It determines which work is eligible to proceed and coordinates task activation through the appropriate application services.

ExecutionController manages the technical execution of that work.

The distinction is:

| WorkflowCoordinator | ExecutionController |
|---|---|
| Determines workflow progression | Manages technical execution |
| Coordinates workflow dependencies | Verifies execution prerequisites |
| Coordinates task activation | Schedules eligible executions |
| Reacts to workflow outcomes | Monitors process outcomes |
| Coordinates workflow recovery | Recovers interrupted executions |

ExecutionController may verify technical prerequisites, but it does not become the owner of workflow rules or task dependencies.

### 4.3 AgentManager

AgentManager controls the lifecycle of agent invocations.

It manages:

- Agent execution iterations.
- LLM interactions.
- Tool request processing.
- Agent-specific limits.
- Agent result validation.
- Agent execution persistence and recovery.

ExecutionController manages technical processes and isolated environments, especially:

- Generated-code execution.
- Dependency installation.
- Automated test execution.
- Build processes.
- Other controlled operating-system processes.

An agent invocation does not necessarily require a technical execution environment.

ExecutionController does not invoke agents directly.

When an agent needs a technical process, the interaction is coordinated through the appropriate platform services.

### 4.4 ToolManager

ToolManager executes individual authorized tool invocations.

ExecutionController does not replace ToolManager or expose an alternative tool execution path.

A registered tool may delegate a long-running technical operation to an application service that uses ExecutionController.

The responsibility boundaries remain:

- Orchestrator: authorization.
- ToolManager: individual tool execution.
- Application service: use-case and business rules.
- ExecutionController: technical process lifecycle.

### 4.5 ResourceManager

ResourceManager owns the platform's resource budget and reservations.

ExecutionController requests reservations before starting work and releases them when the corresponding resource consumption has ended.

ResourceManager is responsible for:

- Global resource budget.
- Reservation allocation.
- Resource availability.
- Resource limits.
- Reservation release.
- Resource usage information.

ExecutionController must not maintain a competing resource accounting mechanism.

The MVP uses configurable global resource budgets and Docker CPU and memory limits.

### 4.6 WorkspaceManager

WorkspaceManager manages isolated workspaces and their lifecycle.

ExecutionController requests the workspace required for an execution and coordinates its use by the technical process.

WorkspaceManager remains responsible for workspace creation, ownership, isolation, and cleanup policies.

ExecutionController must not bypass WorkspaceManager by manipulating shared project files directly.

## 5. Internal Architecture

ExecutionController acts as a façade coordinating execution lifecycle responsibilities.

The initial internal decomposition is:

### 5.1 ExecutionAdmissionService

Validates whether an execution request can be accepted for processing.

It verifies technical and operational preconditions, including:

- Valid execution request.
- Supported execution type.
- Applicable execution limits.
- Platform availability.
- Emergency-stop restrictions.
- Availability of required execution capabilities.
- Consistency of the execution context.

It does not replace Orchestrator authorization or application-service business validation.

### 5.2 ExecutionScheduler

Determines which accepted executions may start.

Responsibilities include:

- Maintaining the pending execution queue.
- Selecting eligible executions.
- Respecting dependencies supplied by the responsible workflow or task services.
- Applying concurrency limits.
- Applying execution priorities.
- Avoiding starvation of lower-priority work.
- Coordinating scheduling decisions with available resources.

The scheduler must not start an execution before all required prerequisites have been satisfied.

### 5.3 ExecutionLifecycleManager

Coordinates the technical lifecycle of an execution.

Responsibilities include:

- Preparing the execution.
- Requesting resource reservations.
- Obtaining the required workspace.
- Creating the execution environment.
- Starting the process.
- Monitoring its status.
- Handling completion and failure.
- Coordinating cancellation and termination.
- Releasing resources after confirmed termination.

The component coordinates lifecycle operations but delegates infrastructure-specific behavior to execution adapters.

### 5.4 ExecutionAdapter

ExecutionAdapter provides the boundary between ExecutionController and a concrete execution technology.

The initial implementation is expected to use Docker.

The interface must allow future implementations without changing the application-level execution control logic.

An adapter is responsible for:

- Creating the execution environment.
- Starting the requested process.
- Obtaining process status.
- Collecting controlled output and exit information.
- Requesting termination.
- Confirming termination when possible.
- Removing execution resources when safe.

Adapters must not implement workflow rules or application business logic.

### 5.5 ExecutionMonitor

Monitors active executions.

Responsibilities include:

- Observing process status.
- Detecting completion.
- Detecting process failures.
- Detecting time limit violations.
- Detecting lost or uncertain execution state.
- Reporting relevant transitions.
- Triggering the appropriate lifecycle handling.

Monitoring must distinguish between a known process failure and an unknown process outcome.

### 5.6 ExecutionRecoveryService

Coordinates recovery after process or platform interruption.

Responsibilities include:

- Finding executions that were not in a terminal state before interruption.
- Inspecting their persisted state.
- Querying the execution adapter when possible.
- Determining whether execution is still active, completed, terminated, or unknown.
- Releasing resources only when safe.
- Identifying executions that may be resumed or retried.
- Requesting intervention when safety cannot be established.

Recovery must not assume that a process stopped merely because the platform lost contact with it.

### 5.7 ExecutionRepository

Persists execution records and lifecycle state.

It supports:

- Creating execution records.
- Retrieving executions.
- Updating execution state.
- Optimistic concurrency control.
- Listing active and non-terminal executions.
- Querying execution history by task, project, or correlation identifier.

The repository is an infrastructure boundary. ExecutionController must not depend on a specific database implementation.

## 6. Execution Model

### 6.1 Execution identity

Each technical execution has a unique `execution_id`.

An execution record should preserve, as applicable:

- `execution_id`
- `project_id`
- `task_id`
- `correlation_id`
- `causation_id`
- Originating request identifier
- Execution type
- Execution configuration version
- Workspace identifier
- Resource reservation identifier
- Execution adapter identifier
- Creation and update timestamps
- Current execution status
- Result and controlled error information

The execution identifier is distinct from `task_id`.

A task may have multiple executions over time. Previous executions remain available for traceability.

### 6.2 Execution types

The initial platform may support the following technical execution types:

- `COMMAND`: execution of a controlled command or process.
- `BUILD`: compilation or application build.
- `TEST`: execution of automated tests.
- `INSTALL`: dependency installation.
- `SCRIPT`: execution of an approved script.

These types describe the technical execution being requested.

They do not grant permissions or determine business authorization.

The exact supported types and their configurations must be explicitly registered.

### 6.3 Execution lifecycle

The proposed execution states are:

| State | Meaning |
|---|---|
| `PENDING` | Accepted and waiting to be scheduled |
| `RESERVED` | Required resources have been reserved |
| `PREPARING` | Workspace and execution environment are being prepared |
| `RUNNING` | The process is executing |
| `CANCEL_REQUESTED` | Cancellation has been requested |
| `CANCELLING` | Termination is being attempted |
| `SUCCEEDED` | Execution completed successfully |
| `FAILED` | Execution failed with a known outcome |
| `CANCELLED` | Termination was confirmed |
| `TIMED_OUT` | Execution exceeded its configured time limit |
| `UNKNOWN` | The actual execution outcome cannot currently be established |

`SUCCEEDED`, `FAILED`, and `CANCELLED` are terminal states for a known execution outcome.

`TIMED_OUT` and `UNKNOWN` require special treatment because they do not necessarily prove that the underlying process has stopped.

An execution must not be treated as safe to repeat until its previous process state has been established or an explicit recovery decision has been made.

### 6.4 State transition rules

The initial permitted transitions are:

- `PENDING` → `RESERVED`, `CANCELLED`, `FAILED`.
- `RESERVED` → `PREPARING`, `CANCELLED`, `FAILED`.
- `PREPARING` → `RUNNING`, `CANCEL_REQUESTED`, `FAILED`, `UNKNOWN`.
- `RUNNING` → `SUCCEEDED`, `FAILED`, `CANCEL_REQUESTED`, `TIMED_OUT`, `UNKNOWN`.
- `CANCEL_REQUESTED` → `CANCELLING`, `CANCELLED`, `RUNNING`, `UNKNOWN`.
- `CANCELLING` → `CANCELLED`, `RUNNING`, `UNKNOWN`.

A transition not explicitly permitted must be rejected.

A process that cannot be confirmed as terminated must not transition to `CANCELLED`.

A timeout may cause the execution to enter `TIMED_OUT`, but the platform must continue tracking or inspecting the underlying process when possible.

If the process later reaches a known outcome, the platform records that information without erasing the historical timeout event.

### 6.5 Execution result

A completed execution produces a structured result containing, as applicable:

- Final execution status.
- Exit code.
- Controlled standard output.
- Controlled standard error.
- Start and completion timestamps.
- Duration.
- Resource usage information.
- References to generated artifacts or reports.
- Error information.

Output collection must be bounded and must not expose secrets.

A successful process exit does not necessarily mean that the development task is functionally successful.

The responsible application service, agent, Reviewer, or Tester interprets the result according to the corresponding use case.

## 7. Scheduling and Concurrency

### 7.1 Scheduling eligibility

An execution may be scheduled only when:

1. The request has been accepted.
2. The relevant task and workflow prerequisites are satisfied.
3. The project and platform permit execution.
4. Required approvals are present.
5. Required execution capabilities are available.
6. Resource reservations can be obtained.
7. Concurrency limits are respected.
8. No applicable pause or emergency-stop condition prevents execution.

ExecutionController verifies technical conditions and consumes the authoritative decisions and state provided by the responsible components.

It does not independently alter task or project state to make an execution eligible.

### 7.2 Priorities

The platform uses the following priorities:

- `LOW`
- `NORMAL`
- `HIGH`
- `CRITICAL`

The Director may propose a priority.

The Orchestrator validates the proposal and the responsible services record authorized priority changes.

ExecutionController applies the effective priority during scheduling.

Priority must not override:

- Task dependencies.
- Required approvals.
- Authorization.
- Resource limits.
- Emergency stop.
- Execution safety constraints.

The scheduler must include a starvation-prevention policy so that lower-priority executions are not indefinitely postponed.

The precise scheduling algorithm may evolve without changing the public execution contract.

### 7.3 Concurrency limits

ExecutionController enforces configurable concurrency limits.

The MVP supports:

- A global maximum number of active technical executions.
- Resource-budget restrictions.
- Per-execution CPU and memory limits through Docker.
- Optional execution-type-specific limits when justified.

Concurrency is constrained by both execution count and available resources.

The existence of independent tasks does not imply that they must all execute simultaneously.

### 7.4 Conflicting workspaces and artifacts

Executions that modify the same shared artifacts must not operate concurrently without an explicit isolation and integration strategy.

WorkspaceManager provides the isolation boundary.

ExecutionController verifies that the requested workspace and execution configuration are compatible with the operation.

Conflict detection and artifact integration remain responsibilities of the appropriate workspace and artifact services.

## 8. Resource Reservation

Before preparing an execution environment, ExecutionController requests the required resources from ResourceManager.

The reservation request includes the execution identity and the expected resource requirements.

The reservation may include:

- CPU allocation or limit.
- Memory allocation or limit.
- Storage requirements.
- Other supported execution resources.

The MVP prioritizes CPU and memory limits for Docker containers.

The general flow is:

1. ExecutionController selects an eligible execution.
2. It requests a reservation from ResourceManager.
3. ResourceManager accepts or rejects the reservation.
4. If accepted, ExecutionController records the reservation reference.
5. It prepares and starts the execution.
6. After confirmed termination and cleanup, it requests resource release.

If reservation fails, the execution remains pending or receives a controlled rejection according to the failure condition.

Resource reservations must not be duplicated when an execution is recovered.

A reservation must not be released while its associated process may still be consuming resources, unless ResourceManager has an explicit safe reconciliation mechanism.

## 9. Timeouts and Cancellation

### 9.1 Time limits

Each execution may have a configured maximum duration.

The effective limit is determined by platform policy and the approved execution configuration.

An agent or Director cannot extend its own execution limit.

When the time limit is exceeded:

1. ExecutionController records the timeout condition.
2. It requests termination through the execution adapter.
3. It monitors the termination attempt.
4. It records confirmed termination or an uncertain outcome.
5. It releases resources only when safe.

Timeout handling must not assume that the process stopped immediately.

### 9.2 Cancellation

Cancellation may originate from:

- An authorized user request.
- An authorized Orchestrator operation.
- Project pause.
- Project cancellation.
- Emergency stop.
- A controlled platform shutdown.

ExecutionController coordinates technical cancellation.

The cancellation flow is:

1. Validate that the execution can receive a cancellation request.
2. Record `CANCEL_REQUESTED`.
3. Request termination through the execution adapter.
4. Record `CANCELLING` when termination is in progress.
5. Confirm process termination.
6. Record `CANCELLED`.
7. Release resources after safe cleanup.

If termination cannot be confirmed, the execution must remain in an uncertain state and be reported to the Orchestrator.

Cancellation does not undo effects already produced by a process.

### 9.3 Idempotent cancellation

Repeated cancellation requests for the same execution must not produce contradictory state transitions.

If the execution is already terminal, the controller returns its current known outcome.

If cancellation is already in progress, the controller must not initiate an independent competing termination procedure.

## 10. Retry Policy

A retry is a new execution associated with the original task and, when applicable, the previous execution.

It must not overwrite or erase the previous execution record.

Responsibilities are separated:

- `TaskService` validates whether the task may be retried and records the retry relationship.
- `WorkflowCoordinator` reintegrates the task into the workflow.
- `ExecutionController` verifies that the previous execution is no longer active or uncertain in a way that makes retry unsafe.

Retries may be considered for known transient failures when the operation is safe to repeat.

The following conditions prohibit automatic retry:

- Previous execution is still running.
- Previous execution has an unknown outcome.
- Termination cannot be confirmed.
- The operation may have produced non-idempotent external effects.
- Required resources or execution conditions are not available.
- The failure requires human intervention.

Retry limits and delay policies must be configurable and bounded.

A retry must preserve the relationship with the original execution and record the reason for the retry.

## 11. Recovery After Platform Restart

ExecutionController must support recovery of non-terminal executions.

On startup, ExecutionRecoveryService:

1. Queries ExecutionRepository for non-terminal executions.
2. Loads their persisted configuration and identifiers.
3. Inspects the corresponding execution environment through the adapter.
4. Determines whether each process is active, completed, terminated, or unknown.
5. Reconciles resource reservations with ResourceManager.
6. Updates the persisted execution state using concurrency control.
7. Reports unresolved conditions to the Orchestrator.

Possible recovery outcomes include:

- Confirmed completion: record the known result.
- Confirmed failure: record the failure.
- Confirmed termination: record the corresponding terminal outcome.
- Still running: resume monitoring when safe.
- Unknown: retain the uncertain state and request intervention when necessary.

Recovery must not blindly restart a process because the platform no longer has an active in-memory task.

If the execution adapter cannot establish the process state, the platform must preserve the uncertainty.

## 12. Pause and Emergency Stop

### 12.1 Project pause

When a project is paused:

- No new executions for that project may start.
- Pending executions remain pending or are cancelled according to the applicable policy.
- Active executions are allowed to finish or are cancelled at a safe point.
- Execution state and results are preserved.
- Resumption requires the Orchestrator to coordinate the appropriate workflow and execution decisions.

A project pause is not equivalent to a global emergency stop.

### 12.2 Emergency stop

EmergencyStopController owns the global emergency-stop condition.

ExecutionController performs the technical actions required for executions under its control:

- Rejecting new execution starts.
- Coordinating cancellation of active processes.
- Inspecting uncertain processes.
- Preserving execution history.
- Reporting unresolved termination conditions.

ExecutionController does not activate or deactivate the global emergency-stop condition independently.

Resumption requires explicit user confirmation and the platform's safety checks.

## 13. Persistence and Concurrency Control

ExecutionRepository persists execution state and history.

Updates to execution records must use optimistic concurrency control.

An update based on an outdated version must fail explicitly.

Execution lifecycle transitions must be recorded consistently with the corresponding state update.

Where persistence and event publication are required together, the platform's Transactional Outbox mechanism must be used.

ExecutionController must not rely on in-memory state as the only source of truth.

## 14. Error Handling

The following error categories are proposed:

| Error code | Description |
|---|---|
| `EXECUTION_REQUEST_INVALID` | Execution request is structurally invalid |
| `EXECUTION_NOT_FOUND` | Execution identifier does not exist |
| `EXECUTION_NOT_ADMISSIBLE` | Execution cannot be accepted |
| `EXECUTION_DEPENDENCY_UNSATISFIED` | Required prerequisite is not satisfied |
| `EXECUTION_RESOURCE_UNAVAILABLE` | Required resource reservation cannot be obtained |
| `EXECUTION_CAPABILITY_UNAVAILABLE` | Required execution capability is unavailable |
| `EXECUTION_ENVIRONMENT_FAILED` | Execution environment preparation failed |
| `EXECUTION_START_FAILED` | Process could not be started |
| `EXECUTION_FAILED` | Process failed with a known outcome |
| `EXECUTION_TIMEOUT` | Execution exceeded its time limit |
| `EXECUTION_CANCELLATION_FAILED` | Cancellation could not be completed |
| `EXECUTION_STATE_UNKNOWN` | Actual process outcome cannot be established |
| `EXECUTION_CONCURRENCY_CONFLICT` | Concurrent update conflict |
| `EXECUTION_RECOVERY_REQUIRED` | Execution requires recovery or intervention |

Errors must use the existing platform error contract where applicable.

Error information must be useful for diagnosis without exposing secrets, credentials, or unrestricted process output.

## 15. Observability

ExecutionController must provide structured operational information.

Relevant records include:

- Execution accepted.
- Execution scheduled.
- Resource reservation obtained or rejected.
- Environment prepared.
- Process started.
- Execution completed.
- Execution failed.
- Timeout detected.
- Cancellation requested.
- Termination confirmed.
- Recovery started and completed.
- Execution state became uncertain.

Records should include applicable identifiers:

- `project_id`
- `task_id`
- `execution_id`
- `correlation_id`
- `causation_id`
- `workspace_id`
- `resource_reservation_id`

The platform must not log secrets or unrestricted environment variables.

Basic metrics include:

- Pending execution count.
- Active execution count.
- Execution duration.
- Success and failure rates.
- Cancellation count.
- Timeout count.
- Retry count.
- Queue waiting time.
- CPU and memory usage.
- Resource reservation failures.
- Recovery outcomes.

The MVP uses local metrics and structured logs. External monitoring infrastructure is not required initially.

## 16. Security and Isolation

ExecutionController must ensure that technical processes execute within controlled boundaries.

The initial Docker implementation must apply:

- Least privilege.
- CPU and memory limits.
- Controlled filesystem access.
- Restricted network access according to policy.
- Explicit workspace mounting.
- Controlled environment variables.
- No unnecessary host access.
- No exposure of platform secrets to generated processes.

Execution requests and their arguments are untrusted input, including when generated by internal agents.

ExecutionController must not interpret arbitrary request content as platform instructions.

The execution adapter must enforce the technical isolation configuration.

Security restrictions cannot be overridden by execution priority or agent instructions.

## 17. Responsibility Matrix

| Responsibility | Owner |
|---|---|
| Global workflow progression | WorkflowCoordinator |
| Task business state and retry registration | TaskService |
| Authorization decisions | Orchestrator |
| Agent invocation lifecycle | AgentManager |
| Individual tool execution | ToolManager |
| Execution admission and scheduling | ExecutionController |
| Technical process lifecycle | ExecutionController |
| Resource budget and reservations | ResourceManager |
| Workspace lifecycle and isolation | WorkspaceManager |
| Concrete process execution | ExecutionAdapter |
| Execution persistence | ExecutionRepository |
| Global emergency-stop condition | EmergencyStopController |
| Technical execution recovery | ExecutionRecoveryService |

## 18. MVP Scope

The initial implementation should include:

- A single configured execution adapter based on Docker.
- Explicitly registered execution types.
- Persistent execution identifiers and state.
- A pending execution queue.
- Global concurrency limits.
- CPU and memory restrictions.
- Resource reservations through ResourceManager.
- Execution timeouts.
- Controlled cancellation.
- Basic process monitoring.
- Recovery inspection after platform restart.
- Structured logs and basic metrics.

The MVP does not require:

- Distributed execution across multiple hosts.
- A general-purpose distributed scheduler.
- Kubernetes.
- Dynamic execution adapter installation.
- Advanced autoscaling.
- Complex workflow scheduling algorithms.
- Automatic recovery of executions whose outcomes cannot be established.

## 19. Future Evolution

The architecture should allow future capabilities without changing the core responsibilities:

- Additional execution adapters.
- More detailed resource policies.
- Per-project execution quotas.
- Execution pools.
- Advanced scheduling strategies.
- Distributed execution.
- Improved process supervision.
- More sophisticated recovery mechanisms.
- Additional isolation technologies.

These capabilities are outside the initial MVP.

## 20. Related Documents

- `components.md`
- `project-lifecycle.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `agent-manager-design.md`
- `agent-manager-interface.md`
- `tool-manager-design.md`
- `tool-manager-interface.md`
- `tool-manager-test-strategy.md`
- ResourceManager design and interface specifications, when available.
- WorkspaceManager design and interface specifications, when available.

## 21. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial ExecutionController architecture proposal |