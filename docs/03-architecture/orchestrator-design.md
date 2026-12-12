# Orchestrator Design

**Document:** `orchestrator-design.md`  
**Version:** 0.1  
**Date:** 2026-12-09  
**Status:** Initial design baseline  
**Destination:** `docs/03-architecture/orchestrator-design.md`

---

## 1. Purpose

This document defines the internal design of the Orchestrator in the AI Software Development Team platform. It describes its responsibilities, collaborators, internal decomposition, coordination flows, authorization boundaries, and operational safeguards.

The Orchestrator is the central coordination authority of the platform. It receives requests, validates their admissibility, coordinates application services and agent invocations, controls workflow progression, and maintains traceability.

It is not intended to become a monolithic component containing all application and business logic. Its responsibilities are deliberately separated among specialized collaborators and application services.

## 2. Architectural principles

The design follows these principles:

1. **Centralized coordination:** operations that affect platform or project execution are coordinated through the Orchestrator.
2. **Deterministic control:** the Orchestrator and its control collaborators enforce permissions, policies, state transitions, limits, and execution boundaries.
3. **LLM proposals are not authority:** the Director and other agents may analyze and propose actions, but cannot directly execute them or change authoritative state.
4. **Application services own business rules:** ProjectService, TaskService, ApprovalService, and other services validate and apply their respective use-case and domain rules.
5. **Explicit delegation:** the Orchestrator invokes application-service interfaces and does not access repositories, databases, files, Git, or infrastructure directly.
6. **Recoverable coordination:** multi-step workflows are persisted and recoverable; no global database transaction is assumed across services.
7. **Traceability:** operations preserve correlation, causation, execution, task, project, and authorization information as applicable.
8. **Deny by default:** an operation is rejected when its authorization or safety conditions cannot be established.

## 3. Responsibilities and boundaries

### 3.1 Orchestrator responsibilities

The Orchestrator:

- Exposes the platform's high-level application interface.
- Receives user and authorized internal requests.
- Validates request admissibility and coordinates authorization checks.
- Dispatches Commands and Queries to their handlers.
- Coordinates multi-step workflows through WorkflowCoordinator.
- Invokes agents through AgentManager.
- Validates agent proposals before authorizing any resulting operation.
- Coordinates application services without taking ownership of their business rules.
- Coordinates emergency-stop operations.
- Ensures correlation and operational traceability.
- Returns explicit, typed results to callers.

### 3.2 Explicit exclusions

The Orchestrator does not:

- Implement ProjectService, TaskService, ApprovalService, or other services' business rules.
- Access databases, repositories, filesystems, Git, or infrastructure directly.
- Implement provider-specific LLM communication.
- Execute tools or generated code directly.
- Build agent context itself.
- Perform technical execution of generated code, installations, or tests.
- Decide whether generated artifacts meet functional quality criteria.
- Approve artifacts or apply agent proposals without the required validation and approval.
- Treat an agent's output or proposed status as an authoritative platform state transition.

## 4. Internal structure

The Orchestrator is a façade and coordinator over specialized collaborators.

### 4.1 Main collaborators

| Component | Responsibility |
|---|---|
| `CommandDispatcher` | Resolves a Command to its handler and delegates execution. |
| `QueryDispatcher` | Resolves a Query to its handler and delegates execution. |
| `WorkflowCoordinator` | Coordinates workflow steps, dependencies, progression, waiting, and recovery. |
| `AuthorizationService` | Evaluates whether an actor may request an operation under applicable permissions and policies. |
| `EmergencyStopController` | Applies and maintains the global emergency-stop condition and coordinates the global stop procedure. |

The Orchestrator remains the central coordination authority. These collaborators do not provide alternative paths that bypass its controls.

### 4.2 CommandDispatcher and Command handlers

`CommandDispatcher` has a deliberately narrow responsibility:

1. Receive a Command.
2. Identify its registered handler.
3. Delegate execution to that handler.
4. Return the handler's result.

It does not contain business rules, access persistence directly, or execute infrastructure operations.

A Command handler coordinates the use case. It performs or requests the required authorization checks, invokes the relevant application services, and assembles the operation result.

Application services remain responsible for business validation and state changes. For example, for `cancel_task`:

1. The dispatcher locates the handler.
2. The handler obtains the required authorization decision.
3. The handler invokes `TaskService`.
4. `TaskService` checks whether the task can be cancelled and records the transition.
5. The handler returns the result.

Handlers must not become alternative owners of domain rules.

### 4.3 QueryDispatcher and Query handlers

`QueryDispatcher` follows the same dispatch pattern for read-only operations:

1. Receive a Query.
2. Identify its handler.
3. Delegate execution.
4. Return a query-specific DTO.

Query handlers coordinate retrieval through application services. Queries must not modify business state or cause business side effects.

Queries are also subject to authorization when the requested data is protected or access-restricted. Public or unrestricted information may use a simpler access policy, but authorization must be evaluated before protected data is accessed.

### 4.4 WorkflowCoordinator

`WorkflowCoordinator` coordinates the development workflow, including:

- Determining which workflow step is eligible to proceed.
- Checking workflow dependencies and prerequisites.
- Coordinating progression, waiting, returns to earlier phases, and recovery.
- Coordinating the creation or activation of work through the appropriate services.
- Reacting to persisted outcomes and relevant events.
- Coordinating re-entry of retried tasks into the workflow.

It does not own project or task business rules and does not directly modify their entities.

The relevant application services remain authoritative:

- `ProjectService` validates and records project phase and operational-status transitions.
- `TaskService` validates and records task creation, assignment, priority, status, dependencies, cancellation, and retry registration.
- `ApprovalService` manages approval requests and decisions.

The WorkflowCoordinator determines when a transition or action is appropriate; the responsible service validates and records it.

`WorkflowCoordinator` is distinct from `ExecutionController`:
- WorkflowCoordinator manages the development process and its logical progression.
- ExecutionController manages technical execution, resources, timeouts, cancellation, and execution environments.

### 4.5 AuthorizationService

`AuthorizationService` determines whether an actor is allowed to request an operation. It does not replace application-service business validation.

The following are separate checks:

- **Authorization:** may this actor request this operation?
- **Business validity:** is this operation allowed for the current entity state and business conditions?

Effective authorization is the intersection of:

1. Static permissions in the active, approved `AgentDefinition` or applicable user policy.
2. The concrete execution context, including project, task, artifacts, and resources.
3. Global platform policies.

No one of these scopes can expand the permissions of another. A global prohibition cannot be overridden by a specific agent permission.

The platform applies **Deny by Default**:
- An undeclared permission is denied.
- Invalid, unavailable, or unverifiable configuration is denied.
- If the actor, context, or required permission cannot be established, the operation is not executed.
- Exceptions must be explicit, versioned, validated, and approved.

Each authorization decision produces a persistent audit record containing, as applicable:
- Actor.
- Requested operation.
- Project and task identifiers.
- Decision and reason.
- Applicable policy or permission.
- Configuration version.
- Timestamp and `correlation_id`.

These records complement the Project Event Log. Security authorization auditing and functional domain history are related but distinct concerns. Normal application interfaces must not permit alteration of authorization audit records.

Configuration changes do not silently change the permissions of an execution already in progress. However, a security revocation may require active operations to be cancelled or restricted. An execution's pinned configuration does not permit it to ignore a current security revocation.

### 4.6 EmergencyStopController

`EmergencyStopController` applies and maintains the global emergency-stop condition.

It:
- Prevents new executions from starting.
- Coordinates controlled cancellation or stopping of active work.
- Blocks agent and tool activity as required by the emergency policy.
- Coordinates inspection of uncertain execution states.
- Preserves operational history.
- Requires explicit user intervention and safety checks before the platform resumes.

It does not implement a separate authorization system. `AuthorizationService` validates who may activate or deactivate the emergency stop. Once active, the emergency-stop condition is a global restriction that takes precedence over ordinary permissions.

No agent may activate or deactivate the emergency stop.

### 4.7 EventPublisher

Services persist their state changes and corresponding events using the applicable persistence mechanism, including Transactional Outbox where appropriate.

`EventPublisher` publishes pending persisted events. It does not decide workflow progression.

`WorkflowCoordinator` may react to relevant event outcomes and coordinate the next workflow step. Events do not invoke the Director directly. Event consumers perform their own responsibilities and must be idempotent.

## 5. Agent invocation and communication

### 5.1 AgentManager boundary

All agent invocations pass through `AgentManager`. The Orchestrator does not communicate directly with LLM providers or implement the agent invocation lifecycle.

The typical internal flow is:

1. WorkflowCoordinator or an authorized request identifies the work to be performed.
2. The Orchestrator coordinates the invocation through AgentManager.
3. AgentManager uses ContextBuilder to obtain a coherent, authorized context.
4. AgentManager invokes the configured agent using LLMService.
5. AgentManager validates the technical structure and contract of the result.
6. The Orchestrator evaluates proposals and coordinates any authorized follow-up operations.

Agents are stateless and do not directly access databases, repositories, files, Git, Docker, or external services.

### 5.2 User communication and internal Director invocation

Two communication paths are distinguished:

**User-initiated communication**
- The user submits a message through the public Orchestrator interface.
- The Orchestrator coordinates context construction and invokes the Director through AgentManager.
- The response is associated with the project's persistent Director conversation.
- Proposals are validated by the Orchestrator before any action is taken.

**Internal Director invocation**
- A workflow or platform process determines that Director analysis is required.
- The Orchestrator coordinates the internal invocation through AgentManager.
- The public user-facing method is not used as an internal shortcut.
- The Director returns analysis or proposals; the Orchestrator validates them.

Agents do not invoke the Orchestrator's public user-facing methods to bypass internal authorization and workflow controls.

## 6. Tool authorization and execution

Tool calls follow the approved authorization path:

1. An agent requests a tool through AgentManager.
2. AgentManager validates the `ToolRequest` structure, registered tool name, contract version, and applicable argument schema.
3. The Orchestrator evaluates authorization and platform policies.
4. `ToolManager` locates and executes the authorized tool.
5. ToolManager returns a normalized `ToolResult`.
6. AgentManager returns the result to the agent so its work can continue.

`ToolManager` executes tools but does not decide whether an agent is authorized to use them. AgentManager cannot bypass Orchestrator authorization.

Each tool has a declarative, versioned `ToolDefinition`, including its identifier and version, argument schema, category (`READ`, `WRITE`, or `EXECUTE`), required permissions, target resources, security constraints, asynchronous support, and idempotency characteristics.

Sensitive tools and services may perform additional checks, such as resource ownership, target scope, artifact version, and current state. These checks provide defense in depth and do not replace central authorization.

For asynchronous tools, the initial result may include an operation identifier and an initial status. The operation's later state is tracked separately; a historical `ToolResult` is not rewritten when the asynchronous operation progresses.

## 7. Execution control and agent lifecycle

`AgentManager` and `ExecutionController` manage different kinds of execution.

- **AgentManager** manages the logical lifecycle of agent invocations: context, LLM calls, tool requests, result validation, and agent-specific limits.
- **ExecutionController** manages technical processes and isolated environments, especially generated-code execution, dependency installation, and tests in Docker.

Not every agent invocation requires a Docker container. Agent invocation and generated-code execution are separate mechanisms.

A typical workflow is:

1. WorkflowCoordinator determines that a task is ready.
2. ExecutionController prepares or reserves the required technical resources when the task needs an isolated process.
3. AgentManager invokes the assigned agent.
4. AgentManager uses ContextBuilder and LLMService as required.
5. ExecutionController supervises technical processes when applicable.
6. WorkflowCoordinator receives the outcome and coordinates the next workflow step.

ExecutionController does not invoke agents directly.

## 8. Project request coordination

`submit_project_request` is coordinated as a recoverable multi-step operation:

1. The Orchestrator receives the request and validates its admissibility.
2. AuthorizationService verifies that the actor may create a project.
3. ProjectService registers the project.
4. WorkflowCoordinator initializes the project's workflow.
5. TaskService registers initial tasks when required by the workflow.
6. The Orchestrator returns an `ACCEPTED` result with the `project_id` and `correlation_id`.

The operation does not rely on one global database transaction across all services. Each service manages its local transaction. The overall coordination is persisted and recoverable. If a later step fails, the system records progress and resumes or compensates where a safe compensation exists.

Acceptance means the request was accepted for processing; it does not mean the project workflow has completed or will necessarily complete successfully.

## 9. Idempotency and concurrency

### 9.1 Idempotency

Commands with a material risk of duplicated effects support an `idempotency_key`.

For a given key:
- Repeating the same operation with the same data returns the previously recorded result.
- Reusing the key with different data is rejected.
- The responsible application service persists the key and associated result.

For `submit_project_request`, ProjectService owns persistence and enforcement of the idempotency key. The Orchestrator coordinates the operation but does not own every service's idempotency records.

Not every Command requires an idempotency key. Its use depends on the operation's side-effect and retry characteristics.

### 9.2 Optimistic concurrency

Entities use version information where concurrent modification is possible. The responsible service checks the current version before committing a change.

A version conflict is explicit; the system must not silently overwrite a newer state. The Orchestrator coordinates conflict handling and may request a new Director assessment when appropriate.

## 10. Task retry and recovery

A task retry is a new execution associated with the original task. It does not erase or overwrite previous execution history.

Responsibilities are separated:

- `TaskService` validates whether the task may be retried and records the retry/new execution association.
- `WorkflowCoordinator` reintegrates the task into the workflow and checks workflow dependencies.
- `ExecutionController` verifies that an earlier execution is not still active or in an uncertain state that would make retry unsafe.

A timeout or lost response does not prove that an external process has stopped. Potentially duplicative operations must not be retried automatically until their state and safety have been checked.

Cancellation does not automatically reverse effects that have already occurred.

## 11. Emergency-stop flow

Emergency stop is distinct from ordinary project or execution pause.

At a high level:

1. The request is authorized.
2. EmergencyStopController activates the global stop condition.
3. New executions are blocked.
4. Active work is stopped or cancelled through the responsible execution and agent controls.
5. Uncertain operations are inspected and recorded.
6. History and artifacts are preserved.
7. Resumption requires explicit user intervention and successful safety checks.

ExecutionController performs technical stopping and state verification for processes under its control. EmergencyStopController remains responsible for the global condition and coordination.

## 12. Results, errors, and traceability

Commands return operation-specific result contracts. Common result statuses include:
- `ACCEPTED`: validated and accepted for processing.
- `REJECTED`: rejected before processing begins.
- `COMPLETED`: synchronous operation completed successfully.

An `ACCEPTED` result is not a claim that asynchronous work has started or completed successfully. Subsequent execution failures are recorded against the relevant execution or workflow.

Queries return query-specific DTOs and do not modify state.

Errors use the common `PlatformError` contract and stable error codes. Validation, business, and technical errors are distinguished. User-facing messages must not expose secrets, sensitive context, or unrestricted stack traces.

`ExecutionContext` and `correlation_id` are propagated through the relevant components. Causation and entity identifiers are included where applicable. Authorization decisions, workflow transitions, executions, tool calls, and events remain traceable through their identifiers.

## 13. Related components and documents

This design relies on the following platform components and contracts:

- ProjectService, TaskService, ApprovalService, WorkflowService.
- AgentManager, ContextBuilder, LLMService.
- ToolManager and versioned ToolDefinition contracts.
- ExecutionController, ResourceManager, WorkspaceManager.
- EventPublisher and Transactional Outbox.
- AuthorizationService and SecretManager.
- AgentTask, AgentContext, AgentResult, ExecutionContext, ToolRequest, ToolResult, and PlatformError.

Related documents include:
- `docs/03-architecture/components.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/architecture-decisions/ADR-001-centralized-orchestration.md`
- `docs/03-architecture/architecture-decisions/ADR-002-layered-architecture-and-dependency-inversion.md`
- `docs/03-architecture/architecture-decisions/ADR-005-tool-authorization-and-execution.md`
- `docs/03-architecture/architecture-decisions/ADR-006-persistence-events-and-outbox.md`
- `docs/04-specifications/agent-contracts.md`

## 14. Implementation decisions still open

The following details are intentionally not fixed by this design and must be resolved during implementation or a later specification:

- Exact Python interfaces, method signatures, and DTO schemas for internal collaborators.
- Concrete Command and Query handler registration mechanism.
- Transaction boundaries and persistence schemas for each service.
- Exact workflow persistence and recovery representation.
- Retry, timeout, backoff, and retention values.
- Detailed authorization policy syntax and evaluation implementation.
- Exact emergency-stop state model and platform startup recovery behavior.
- Exact event subscription and consumer registration mechanism.
- Asynchronous operation polling and notification details.
- Exact idempotency-key format, retention, and conflict response contract.
- Detailed compensation strategies for individual multi-step use cases.

These decisions must remain consistent with the approved responsibilities and invariants in this document.

## 15. Design summary

The Orchestrator is a small public façade and central coordinator, not a monolithic business service. Dispatchers route Commands and Queries; handlers coordinate use cases; application services own business rules; WorkflowCoordinator manages process progression; AuthorizationService evaluates permissions; EmergencyStopController enforces the global emergency stop; AgentManager manages agent invocations; ToolManager executes authorized tools; and ExecutionController manages technical execution.

This separation keeps decision-making, authorization, business rules, agent reasoning, tool execution, and technical process control distinct while preserving centralized governance and end-to-end traceability.
