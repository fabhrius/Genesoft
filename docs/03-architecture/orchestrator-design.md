# Orchestrator Design

**Project:** AI-Software-Development-Team  
**Document:** `orchestrator-design.md`  
**Version:** 0.3  
**Date:** 2026-12-21  
**Status:** Approved  
**Destination:** `docs/03-architecture/orchestrator-design.md`

---

## 1. Purpose

This document defines the internal design of the Orchestrator in the AI-Software-Development-Team platform.

It describes its responsibilities, collaborators, internal decomposition, coordination flows, authorization boundaries, platform lifecycle integration, operational safeguards, and relationships with the specialized platform components.

The Orchestrator is the central coordination authority of the platform. It receives requests, validates their admissibility, coordinates application services and agent invocations, controls operational admission, and maintains traceability.

It is not intended to become a monolithic component containing all application and business logic. Its responsibilities are deliberately separated among specialized collaborators and application services.

The design preserves a fundamental architectural rule:

**The Orchestrator decides whether an operation may proceed. The responsible component owns and performs that operation.**

## 2. Architectural principles

The design follows these principles:

1. **Centralized coordination:** operations that affect platform or project execution are coordinated through the Orchestrator.
2. **Deterministic control:** the Orchestrator and its control collaborators enforce permissions, policies, operational restrictions, and execution boundaries.
3. **LLM proposals are not authority:** the Director and other agents may analyze and propose actions, but cannot directly execute them or change authoritative state.
4. **Application services own business rules:** ProjectService, TaskService, ApprovalService, and other services validate and apply their respective use-case and domain rules.
5. **Specialized component ownership:** each platform component owns its data, lifecycle, internal recovery, and technical responsibilities.
6. **Explicit delegation:** the Orchestrator invokes component interfaces and does not access repositories, databases, files, Git, or infrastructure directly.
7. **Recoverable coordination:** multi-step operations are persisted and recoverable; no global database transaction is assumed across services.
8. **Traceability:** operations preserve correlation, causation, execution, task, project, and authorization information as applicable.
9. **Deny by default:** an operation is rejected when its authorization or safety conditions cannot be established.
10. **Independent safety restrictions:** platform lifecycle restrictions and Emergency Stop are separate conditions. Neither may silently override or clear the other.
11. **No false certainty:** unknown outcomes remain unknown until reconciled by the component that owns the relevant operation.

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
- Applies platform lifecycle admission restrictions.
- Coordinates Emergency Stop operations through EmergencyStopController.
- Checks operational restrictions before admitting or continuing affected operations.
- Coordinates configuration and secret-related authorization where applicable.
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
- Manage resource reservations or resource accounting.
- Manage workspace creation, physical storage, or cleanup.
- Store, retrieve, decrypt, or distribute secret values.
- Implement configuration persistence, schema validation, or component-specific configuration application.
- Implement component-specific startup, shutdown, or recovery logic.
- Decide whether generated artifacts meet functional quality criteria.
- Approve artifacts or apply agent proposals without the required validation and approval.
- Treat an agent's output or proposed status as an authoritative platform state transition.
- Interpret events as authorization to execute operations.

## 4. Internal structure

The Orchestrator is a façade and coordinator over specialized collaborators.

### 4.1 Main collaborators

| Component | Responsibility |
|---|---|
| `CommandDispatcher` | Resolves a Command to its handler and delegates execution. |
| `QueryDispatcher` | Resolves a Query to its handler and delegates execution. |
| `WorkflowCoordinator` | Coordinates workflow steps, dependencies, progression, waiting, and recovery. |
| `AuthorizationService` | Evaluates whether an actor may request an operation under applicable permissions and policies. |
| `EmergencyStopController` | Applies and maintains the global Emergency Stop condition and coordinates the global stop procedure. |
| `PlatformAdmissionController` | Applies lifecycle-derived admission restrictions and evaluates operational availability before work is admitted. |

`PlatformAdmissionController` is an Orchestrator-side coordination collaborator. It does not replace PlatformLifecycleManager or own platform lifecycle state.

The Orchestrator remains the central coordination authority. These collaborators do not provide alternative paths that bypass its controls.

### 4.2 CommandDispatcher and Command handlers

`CommandDispatcher` has a deliberately narrow responsibility:

1. Receive a Command.
2. Identify its registered handler.
3. Delegate execution to that handler.
4. Return the handler's result.

It does not contain business rules, access persistence directly, or execute infrastructure operations.

A Command handler coordinates the use case. It performs or requests the required authorization checks, evaluates applicable operational restrictions, invokes the relevant application services, and assembles the operation result.

Application services remain responsible for business validation and state changes.

For example, for `cancel_task`:

1. The dispatcher locates the handler.
2. The handler obtains the trusted actor and execution context.
3. AuthorizationService evaluates whether the actor may request cancellation.
4. PlatformAdmissionController evaluates applicable platform restrictions.
5. The handler invokes TaskService.
6. TaskService checks whether the task can be cancelled and records the transition.
7. The handler returns the result.

Handlers must not become alternative owners of domain rules.

### 4.3 QueryDispatcher and Query handlers

`QueryDispatcher` follows the same dispatch pattern for read-only operations:

1. Receive a Query.
2. Identify its registered handler.
3. Delegate execution.
4. Return a query-specific DTO.

Query handlers coordinate retrieval through application services. Queries must not modify business state or cause business side effects.

Queries are subject to authorization when the requested data is protected or access-restricted. Public or unrestricted information may use a simpler access policy, but authorization must be evaluated before protected data is accessed.

Operational diagnostics and lifecycle information must also respect their corresponding access restrictions.

### 4.4 WorkflowCoordinator

`WorkflowCoordinator` coordinates the development workflow, including:

- Determining which workflow step is eligible to proceed.
- Checking workflow dependencies and prerequisites using authoritative information supplied through the Orchestrator-controlled query path.
- Coordinating progression and waiting conditions.
- Coordinating artifact revision, task rework, and revalidation within the current lifecycle phase.
- Coordinating the creation or activation of work through proposed actions.
- Reacting to persisted outcomes and relevant events.
- Coordinating re-entry of retried tasks into the workflow.
- Recording authoritative operation outcomes and coordinating subsequent evaluation.

WorkflowCoordinator does not own project or task business rules and does not directly modify their entities.

The relevant application services remain authoritative:

- `ProjectService` owns project identity, descriptive information, configuration, and project administration.
- `WorkflowService` exclusively owns project lifecycle phase, operational status, lifecycle transition validation, and lifecycle history.
- `TaskService` validates and records task creation, assignment, priority, status, dependencies, cancellation, and retry registration.
- `ApprovalService` manages approval requests and decisions.

WorkflowCoordinator evaluates workflow conditions and proposes logical actions. The Orchestrator independently validates authorization and operational admissibility and dispatches accepted operations through the appropriate CommandDispatcher handler.

The Orchestrator obtains authoritative read-only information through QueryDispatcher. WorkflowCoordinator must not bypass this path by accessing application services directly.

Read-only operations that require authorization or TrustedExecutionContext must follow the corresponding Orchestrator checks before dispatch.

WorkflowCoordinator must not implement lifecycle transition rules or maintain an independent representation of authoritative project lifecycle state.

`WorkflowCoordinator` is distinct from `ExecutionController`:

- WorkflowCoordinator manages the development process and its logical progression.
- ExecutionController manages technical execution, resources, timeouts, cancellation, and execution environments.

WorkflowCoordinator does not authorize or dispatch operations independently and does not bypass Orchestrator authorization or operational-admissibility checks.

### 4.5 AuthorizationService

`AuthorizationService` determines whether an actor is allowed to request an operation. It does not replace application-service business validation.

The following are separate checks:

- **Authorization:** may this actor request this operation?
- **Business validity:** is this operation allowed for the current entity state and business conditions?
- **Operational admissibility:** may this operation proceed under the current platform lifecycle and safety restrictions?

Effective authorization is the intersection of:

1. Static permissions in the active, approved `AgentDefinition` or applicable user policy.
2. The concrete execution context, including project, task, artifacts, and resources.
3. Global platform policies.
4. Current security restrictions and revocations.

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

`EmergencyStopController` applies and maintains the global Emergency Stop condition.

It:

- Prevents new executions from starting.
- Coordinates controlled cancellation or stopping of active work.
- Blocks agent and tool activity as required by the emergency policy.
- Coordinates inspection of uncertain execution states.
- Preserves operational history.
- Requires explicit user intervention and safety checks before the platform resumes.

It does not implement a separate authorization system. AuthorizationService validates who may activate or request recovery from Emergency Stop.

Once active, Emergency Stop is a global operational restriction that takes precedence over ordinary permissions and normal lifecycle readiness.

No agent may activate or deactivate Emergency Stop.

PlatformLifecycleManager does not own or clear Emergency Stop. It observes the condition and coordinates lifecycle restrictions accordingly.

Recovery from Emergency Stop requires:

1. An authorized human request.
2. Evaluation by EmergencyStopController.
3. Inspection of affected operations and unresolved uncertainty.
4. Successful safety checks.
5. Explicit user confirmation before the global restriction is cleared.

A platform lifecycle transition to `READY` does not clear Emergency Stop.

### 4.7 PlatformAdmissionController

`PlatformAdmissionController` is responsible for applying platform lifecycle restrictions communicated by PlatformLifecycleManager.

PlatformLifecycleManager communicates through its approved `PlatformAdmissionControlPort`:

- `request_admission_restriction(operation_id, reason)`
- `report_lifecycle_readiness(assessment)`

The admission decision remains under Orchestrator authority.

PlatformAdmissionController must:

- Receive and validate lifecycle restriction requests.
- Preserve the association with the lifecycle operation and correlation identifier.
- Apply restrictions before new work is admitted during startup, recovery, and shutdown.
- Process readiness assessments and their capability restrictions.
- Prevent operations requiring unavailable or restricted capabilities.
- Reevaluate admission when a new readiness assessment is reported.
- Preserve restrictions when lifecycle outcomes are uncertain.

It must not:

- Modify PlatformLifecycleManager state.
- Perform component initialization or recovery.
- Clear Emergency Stop.
- Infer readiness from process availability.
- Grant authorization based on a readiness assessment.

The Orchestrator does not duplicate the lifecycle manager's full persistence model. It maintains only the operational admission information required to enforce the reported restrictions.

### 4.8 Event Infrastructure

Application services persist their state changes and corresponding events using the applicable persistence mechanism, including Transactional Outbox where appropriate.

The Orchestrator and its collaborators use the common Event Infrastructure.

The responsibilities are distinct:

- `EventPublisher` records an event and its publication intent within the producer's transaction.
- The producing component owns its domain event and its state transition.
- The Event Processor handles persisted publication work and delivery.
- Event consumers process delivered events according to their own responsibilities.

`EventPublisher` does not execute consumer handlers or publish pending events itself.

The Orchestrator does not create a competing Event Log or Outbox.

WorkflowCoordinator may react to relevant persisted events and coordinate workflow reevaluation. Events do not invoke the Director directly.

Event consumers must be idempotent. An event is a notification of a persisted fact, not authorization to perform an operation.

## 5. Platform lifecycle integration

### 5.1 PlatformLifecycleManager boundary

`PlatformLifecycleManager` coordinates:

- Platform startup.
- Component initialization.
- Component-owned recovery.
- Readiness evaluation.
- Controlled shutdown.
- Lifecycle diagnostics.

It owns the platform lifecycle state and its coordination records.

The Orchestrator does not implement these procedures and does not directly invoke component recovery repositories or infrastructure.

The relationship is deliberately asymmetric:

- PlatformLifecycleManager evaluates and reports platform lifecycle readiness and restrictions.
- Orchestrator applies operational admission restrictions and retains authorization authority.
- Components remain responsible for their own initialization, recovery, and shutdown behavior.

### 5.2 Admission during startup and recovery

During startup and recovery, PlatformLifecycleManager requests an admission restriction through PlatformAdmissionControlPort.

The Orchestrator must prevent new ordinary project and execution work until the reported readiness conditions permit it.

Lifecycle and recovery operations themselves must remain possible through the trusted platform lifecycle entry points. They must not be treated as ordinary project work.

A successful startup or recovery operation is not automatically equivalent to permission to execute every platform capability.

### 5.3 Readiness and degraded operation

PlatformLifecycleManager reports a `ReadinessAssessment` containing:

- Readiness status.
- Available capabilities.
- Restricted capabilities.
- Blocking recovery requirements.
- Emergency Stop observation.

The Orchestrator applies the assessment as an operational admission constraint.

The following rules apply:

- `NOT_READY`: ordinary platform work is not admitted.
- `READY`: operations may be considered, subject to authorization, Emergency Stop, and operation-specific checks.
- `DEGRADED`: only operations whose required capabilities are explicitly available may be admitted.

A generic `DEGRADED` status must never be interpreted as unrestricted availability.

For example:

- If Docker is unavailable, operations requiring technical container execution are blocked.
- If GitService is unavailable, Git-dependent operations are blocked.
- If SecretManager is unavailable, operations requiring secret delivery are blocked.
- If Event Infrastructure is unavailable, operations requiring its guarantees are blocked according to their component contracts.
- If ResourceManager is unavailable, resource-consuming executions are blocked.

These examples describe capability restrictions, not new authorization rules.

A `READY` assessment does not override an active Emergency Stop.

### 5.4 Shutdown

When PlatformLifecycleManager begins shutdown, it requests admission restrictions before coordinating component shutdown.

The Orchestrator must prevent new ordinary work from being admitted.

Existing operations are handled through their responsible components and their established cancellation, completion, and recovery contracts.

The Orchestrator must not assume that a shutdown request, cancellation acceptance, or timeout proves that an operation has terminated.

An incomplete shutdown remains recoverable. The Orchestrator preserves restrictions until a subsequent readiness assessment establishes that normal work may safely resume.

### 5.5 Platform lifecycle API boundary

The existing public Orchestrator interface does not expose general startup, recovery, or shutdown methods.

These operations remain under trusted platform lifecycle entry points and PlatformLifecycleManager's public contract.

The Orchestrator participates through admission control and safety coordination. It must not introduce alternative lifecycle APIs that bypass PlatformLifecycleManager.

## 6. Configuration Management integration

Configuration Management owns configuration versions, validation, resolution, activation, rollback, and application reporting.

The Orchestrator remains responsible for:

- Authorization of configuration-related operations.
- Determining applicable approval requirements.
- Obtaining human approval through ApprovalService where required.
- Authorizing configuration activation.
- Coordinating recovery and intervention when activation or application is incomplete.

Configuration Management remains responsible for:

- Configuration schema validation.
- Configuration resolution and effective snapshots.
- Version persistence and activation history.
- Coordination of component application.
- Reporting application outcomes.

The Orchestrator must not directly modify configuration repositories or construct effective configuration snapshots.

### 6.1 Configuration activation flow

A configuration activation follows this conceptual path:

1. An authorized user or trusted platform operation requests activation.
2. The Orchestrator obtains the trusted actor and execution context.
3. AuthorizationService evaluates the request.
4. The Orchestrator determines whether a formal approval is required.
5. ApprovalService records any required human decision.
6. The Orchestrator delegates the authorized activation request to Configuration Management.
7. Configuration Management validates the exact configuration version and activation preconditions.
8. Configuration Management persists the activation operation and coordinates component application.
9. Components apply configuration through their own interfaces and report their outcomes.
10. The Orchestrator coordinates intervention or recovery if the resulting state requires it.

The Orchestrator must not claim that a configuration is fully applied merely because its activation reference was persisted.

### 6.2 Configuration snapshots and running operations

Effective configuration snapshots are immutable and associated with the relevant consumer and execution context.

An execution or agent invocation uses its pinned configuration.

Runtime configuration changes do not silently alter an operation already in progress.

Security revocations remain effective according to the platform's security policy even when an execution has pinned an earlier configuration version.

Configuration snapshots contain secret references, not secret values.

## 7. SecretManager integration

SecretManager owns secret values, versions, encrypted storage, authorization-grant validation, delivery, revocation, cleanup, and recovery.

The Orchestrator owns authorization decisions and coordinates trusted secret-related operations.

The Orchestrator must:

- Validate the actor, project, task, execution, consumer, purpose, and applicable policy.
- Determine whether the requested secret use is permitted.
- Establish the required trusted authorization context.
- Coordinate issuance of the grant through the approved SecretManager contract.
- Coordinate emergency revocation when required.
- Preserve operation identity and uncertainty.

SecretManager validates the trusted grant and performs the authorized secret operation.

The Orchestrator must never:

- Retrieve or decrypt secret values.
- Include secret material in commands, prompts, events, logs, or diagnostics.
- Give secret values to agents or the Director.
- Treat a `SecretReference` as authorization.
- Treat an agent proposal as a valid grant.
- Claim that revocation or cleanup succeeded without confirmation from SecretManager.

### 7.1 Secret delivery boundaries

Secret delivery is performed through the established trusted integration boundaries:

- LLMService uses trusted in-process delivery for provider initialization.
- ExecutionController coordinates container delivery through its dedicated secret-delivery integration.
- SecretManager retains ownership of secret values and delivery records.

ExecutionController remains responsible for technical process lifecycle. SecretManager does not terminate containers or own execution state.

The exact implementation ownership and invocation point of the proposed `ExecutionSecretDeliveryPort` must be resolved through its corresponding approved integration work. The Orchestrator design must not prematurely redefine that contract.

### 7.2 Uncertain secret operations

An unknown delivery, revocation, or cleanup outcome remains uncertain.

The Orchestrator must coordinate intervention or recovery through the responsible components.

It must not:

- Assume a delivery was not created because a response was lost.
- Assume that revocation clears material already read into process memory.
- Assume that cleanup occurred because an execution timed out.
- Initiate a new delivery merely to bypass an unresolved operation.

## 8. Agent invocation and communication

### 8.1 AgentManager boundary

All agent invocations pass through `AgentManager`.

The Orchestrator does not communicate directly with LLM providers or implement the agent invocation lifecycle.

The typical internal flow is:

1. WorkflowCoordinator or an authorized request identifies the work to be performed.
2. The Orchestrator evaluates authorization and operational admissibility.
3. The Orchestrator coordinates the invocation through AgentManager.
4. AgentManager uses ContextBuilder to obtain a coherent, authorized context.
5. AgentManager resolves the exact agent definition and implementation.
6. AgentManager invokes the configured agent using LLMService.
7. AgentManager validates the technical structure and contract of the result.
8. The Orchestrator evaluates proposals and coordinates any authorized follow-up operations.

Agents are stateless and do not directly access databases, repositories, files, Git, Docker, secrets, or external services.

### 8.2 User communication and internal Director invocation

Two communication paths are distinguished.

**User-initiated communication**

- The user submits a message through the public Orchestrator interface.
- The Orchestrator validates the request and applicable authorization.
- The Orchestrator coordinates context construction and invokes the Director through AgentManager.
- The response is associated with the project's persistent Director conversation.
- Proposals are validated by the Orchestrator before any action is taken.

**Internal Director invocation**

- A workflow or platform process determines that Director analysis is required.
- The Orchestrator coordinates the internal invocation through AgentManager.
- The public user-facing method is not used as an internal shortcut.
- The Director returns analysis or proposals; the Orchestrator validates them.

Agents do not invoke the Orchestrator's public user-facing methods to bypass internal authorization and workflow controls.

### 8.3 Agent proposals

A proposal is not an operation request that has already been authorized.

The Orchestrator must establish:

- Whether the proposal is structurally valid.
- Whether the proposed operation is supported.
- Whether the actor and execution context are valid.
- Whether the requested permissions are available.
- Whether platform lifecycle restrictions permit the operation.
- Whether Emergency Stop or another safety restriction blocks it.
- Whether human approval is required.
- Which component owns the requested operation.

Contradictory, incomplete, or unverifiable proposals must not be silently converted into actions.

## 9. Tool authorization and execution

Tool calls follow the approved authorization path:

1. An agent requests a tool through AgentManager.
2. AgentManager validates the `ToolRequest` structure, registered tool identity, contract version, and applicable request constraints.
3. The Orchestrator evaluates authorization and platform policies.
4. The Orchestrator evaluates applicable lifecycle and Emergency Stop restrictions.
5. Trusted platform code creates an `AuthorizedToolInvocation` containing the original request, execution context, and authorization decision reference.
6. ToolManager locates and executes the authorized tool.
7. ToolManager validates the exact tool contract and input/output schemas.
8. ToolManager returns a normalized `ToolResult`.
9. AgentManager returns the result to the agent so its work can continue.

`ToolManager` executes tools but does not make authorization decisions.

AgentManager cannot bypass Orchestrator authorization.

The `authorization_decision_id` is an audit and traceability reference. It is not independently a permission or capability.

Each tool has a declarative, versioned `ToolDefinition`, including:

- Tool identifier and contract version.
- Argument and output schemas.
- Category (`READ`, `WRITE`, or `EXECUTE`).
- Required permissions.
- Target resources.
- Security constraints.
- Asynchronous support.
- Idempotency characteristics.

`required_permissions` and `target_resources` inform the authorization process. ToolManager must not independently decide whether they authorize an invocation.

Sensitive tools and services may perform additional checks, such as resource ownership, target scope, artifact version, and current state. These checks provide defense in depth and do not replace central authorization.

### 9.1 Tool execution and technical execution

Tool execution and generated-code execution are related but distinct.

- ToolManager executes one authorized tool invocation.
- ExecutionController manages technical processes and isolated execution environments.
- A tool adapter may delegate a supported operation to an appropriate application or infrastructure component through its approved contract.
- No agent or tool adapter may bypass Orchestrator authorization or the responsible component's interface.

A tool categorized as `EXECUTE` does not automatically authorize arbitrary process execution.

### 9.2 Asynchronous tool operations

For asynchronous tools, the initial `ToolResult` may include an operation identifier and an initial status.

The operation's later state is tracked separately through ToolManager's operation interface.

The original `ToolResult` is immutable.

A timeout or unknown outcome does not prove that the underlying operation stopped. The Orchestrator must not initiate a potentially duplicative operation until the responsible component has reconciled the original outcome.

## 10. Execution control and agent lifecycle

`AgentManager` and `ExecutionController` manage different kinds of execution.

- **AgentManager** manages the logical lifecycle of agent invocations: context, LLM calls, tool requests, result validation, and agent-specific limits.
- **ExecutionController** manages technical processes and isolated environments, especially generated-code execution, dependency installation, and tests in Docker.

Not every agent invocation requires a Docker container. Agent invocation and generated-code execution are separate mechanisms.

### 10.1 Execution coordination

A typical technical execution flow is:

1. WorkflowCoordinator determines that a task is ready.
2. The Orchestrator evaluates the request's authorization and operational admissibility.
3. ExecutionController validates execution-specific preconditions.
4. ExecutionController coordinates resource reservation through `ResourceManagerPort`.
5. ExecutionController coordinates workspace preparation and access through `WorkspaceManagerPort`.
6. ExecutionController prepares any required secret delivery through its dedicated trusted integration.
7. ExecutionController starts the technical process through its execution adapter.
8. ExecutionController monitors the process and records its state.
9. ExecutionController obtains trusted termination evidence when available.
10. ExecutionController coordinates safe resource release, workspace finalization, and secret-delivery cleanup through the responsible interfaces.
11. WorkflowCoordinator receives the outcome and coordinates the next workflow step.

ExecutionController does not invoke agents directly.

### 10.2 Resource ownership

ResourceManager owns resource budgets, reservations, accounting, and recovery.

ExecutionController coordinates resource use through its narrow `ResourceManagerPort`.

The Orchestrator may authorize a use case that requires resources, but it does not:

- Reserve resources directly.
- Release reservations directly.
- Modify resource accounting.
- Infer that a reservation is available from a previous result.
- Treat reservation acceptance as confirmed allocation.

A confirmed resource reservation does not by itself prove that Docker enforced the requested limits.

ExecutionController remains responsible for coordinating infrastructure enforcement.

### 10.3 Workspace ownership

WorkspaceManager owns workspace creation, isolation, storage, access references, retention, and cleanup.

ExecutionController coordinates workspace use through its approved `WorkspaceManagerPort`.

The Orchestrator does not:

- Create or delete workspaces directly.
- Access physical workspace paths.
- Manage workspace locks or Git access.
- Infer that a workspace is safe to reuse or clean from an execution timeout.

ExecutionController obtains trusted termination evidence before requesting workspace finalization when required by the workspace contract.

### 10.4 Uncertain execution outcomes

An execution outcome may be `UNKNOWN` when the platform cannot establish the underlying process state.

In such cases:

- ExecutionController owns reconciliation of the technical execution.
- ResourceManager owns reservation reconciliation and accounting.
- WorkspaceManager owns workspace reconciliation and cleanup safety.
- SecretManager owns secret-delivery reconciliation.
- The Orchestrator preserves operational restrictions and coordinates intervention.

The Orchestrator must not manufacture successful termination, release, cleanup, or recovery outcomes.

## 11. Project request coordination

`submit_project_request` is coordinated as a recoverable multi-step operation:

1. The Orchestrator receives the request and validates its admissibility.
2. AuthorizationService verifies that the actor may create a project.
3. PlatformAdmissionController verifies that the platform currently permits project creation.
4. ProjectService registers the project.
5. WorkflowCoordinator initializes the project's workflow.
6. TaskService registers initial tasks when required by the workflow.
7. The Orchestrator returns an `ACCEPTED` result with the `project_id` and `correlation_id`.

The operation does not rely on one global database transaction across all services.

Each service manages its local transaction. The overall coordination is persisted and recoverable.

If a later step fails, the system records progress and resumes or compensates only where a safe compensation exists.

Acceptance means the request was accepted for processing; it does not mean the project workflow has completed or will necessarily complete successfully.

## 12. Idempotency and concurrency

### 12.1 Idempotency

Commands with a material risk of duplicated effects support an `idempotency_key`.

For a given key:

- Repeating the same operation with the same data returns the previously recorded result.
- Reusing the key with different data is rejected.
- The responsible application service persists the key and associated result.
- The Orchestrator coordinates the operation but does not own every service's idempotency records.

For `submit_project_request`, ProjectService owns persistence and enforcement of the idempotency key.

Approval decisions use ApprovalService's own idempotency and operation semantics.

Configuration, secret, resource, workspace, Git, tool, and execution operations use the idempotency contracts of their respective owning components.

The Orchestrator must not introduce competing idempotency records that replace component-owned guarantees.

### 12.2 Optimistic concurrency

Entities use version information where concurrent modification is possible.

The responsible service checks the current version before committing a change.

A version conflict is explicit; the system must not silently overwrite a newer state.

The Orchestrator coordinates conflict handling and may request a new Director assessment when appropriate.

## 13. Task retry and recovery

A task retry is a new execution associated with the original task. It does not erase or overwrite previous execution history.

Responsibilities are separated:

- `TaskService` validates whether the task may be retried and records the retry/new execution association.
- `WorkflowCoordinator` reintegrates the task into the workflow and checks workflow dependencies.
- `ExecutionController` verifies that an earlier execution is not still active or in an uncertain state that would make retry unsafe.
- `ResourceManager` and `WorkspaceManager` reconcile their respective state when required.
- `SecretManager` reconciles any affected secret delivery.
- The Orchestrator evaluates authorization and operational admissibility before allowing the retry to proceed.

A timeout or lost response does not prove that an external process has stopped.

Potentially duplicative operations must not be retried automatically until their state and safety have been checked.

Cancellation does not automatically reverse effects that have already occurred.

## 14. Emergency-stop flow

Emergency Stop is distinct from ordinary project or execution pause and from platform lifecycle shutdown.

At a high level:

1. An authorized human requests Emergency Stop.
2. AuthorizationService validates the request.
3. EmergencyStopController activates the global stop condition.
4. New prohibited work is blocked.
5. Active work is stopped or cancelled through the responsible execution and agent controls.
6. Uncertain operations are inspected and recorded.
7. History and artifacts are preserved.
8. Recovery and safety checks are performed.
9. An authorized human explicitly confirms resumption.
10. EmergencyStopController clears the global condition only after the required checks succeed.

ExecutionController performs technical stopping and state verification for processes under its control.

AgentManager coordinates agent invocation cancellation according to its own contract.

ResourceManager, WorkspaceManager, and SecretManager retain ownership of their respective recovery and cleanup operations.

EmergencyStopController remains responsible for the global condition and coordination.

PlatformLifecycleManager may independently report `STOPPING`, `RECOVERING`, `DEGRADED`, or another lifecycle state. None of these states automatically clears Emergency Stop.

## 15. Results, errors, and traceability

Commands return operation-specific result contracts.

Common result statuses include:

- `ACCEPTED`: validated and accepted for processing.
- `REJECTED`: rejected before processing begins.
- `COMPLETED`: synchronous operation completed successfully.

An `ACCEPTED` result is not a claim that asynchronous work has started or completed successfully.

Subsequent execution failures are recorded against the relevant execution, operation, task, or workflow.

Queries return query-specific DTOs and do not modify business state.

Errors use the common `PlatformError` contract and stable error codes.

Validation, authorization, business, and technical errors are distinguished.

User-facing messages must not expose secrets, sensitive context, or unrestricted stack traces.

`ExecutionContext` and `correlation_id` are propagated through the relevant components. Causation and entity identifiers are included where applicable.

Authorization decisions, lifecycle restrictions, workflow transitions, executions, tool calls, configuration operations, secret operations, and events remain traceable through their identifiers.

### 15.1 Unknown outcomes

The Orchestrator must preserve the distinction between:

- Confirmed success.
- Confirmed rejection.
- Confirmed failure.
- Accepted asynchronous operation.
- Timeout.
- Unknown outcome requiring reconciliation.

A timeout is not equivalent to failure.

An authorization decision is not proof that an operation was executed.

A successful request to cancel is not proof that execution stopped.

A successful resource reservation is not proof of infrastructure enforcement.

A successful secret revocation request is not proof that previously delivered material disappeared.

The responsible component owns reconciliation and authoritative state.

The Orchestrator coordinates the next safe action only after the relevant evidence is available.

## 16. Related components and documents

This design relies on the following platform components and contracts:

- ProjectService, TaskService, ApprovalService, WorkflowService.
- WorkflowCoordinator.
- PlatformLifecycleManager.
- AgentManager, AgentRegistry, ContextBuilder, LLMService.
- ModelRegistry and ModelSelector.
- ToolManager and versioned ToolDefinition contracts.
- ExecutionController.
- ResourceManager.
- WorkspaceManager.
- GitService.
- Configuration Management.
- SecretManager.
- Event Infrastructure and Transactional Outbox.
- AuthorizationService and EmergencyStopController.
- AgentTask, AgentContext, AgentResult, ExecutionContext, ToolRequest, ToolResult, AuthorizedToolInvocation, and PlatformError.

Relevant specifications include:

- `docs/04-specifications/orchestrator-interface.md`
- `docs/04-specifications/platform-lifecycle-manager-interface.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/04-specifications/tool-manager-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/secret-manager-interface.md`
- `docs/04-specifications/configuration-management-interface.md`
- `docs/04-specifications/event-infrastructure-interface.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/agent-contracts.md`

Relevant architecture decisions include:

- `ADR-001-centralized-orchestration.md`
- `ADR-002-layered-architecture-and-dependency-inversion.md`
- `ADR-005-tool-authorization-and-execution.md`
- `ADR-006-persistence-events-and-outbox.md`

## 17. Implementation decisions still open

The following details are intentionally not fixed by this design and must be resolved during implementation or a later specification:

- Exact Python interfaces, method signatures, and DTO schemas for internal collaborators.
- Concrete Command and Query handler registration mechanism.
- Transaction boundaries and persistence schemas for each service.
- Exact workflow persistence and recovery representation.
- Retry, timeout, backoff, and retention values.
- Detailed authorization policy syntax and evaluation implementation.
- Exact event subscription and consumer registration mechanism.
- Asynchronous operation polling and notification details.
- Exact idempotency-key format, retention, and conflict response contract.
- Detailed compensation strategies for individual multi-step use cases.
- Concrete persistence and concurrency strategy for the Orchestrator's operational admission restrictions.
- Exact mapping of capability restrictions to supported Commands and Queries.
- Trusted platform entry-point implementation for startup, recovery, and shutdown.
- Detailed Emergency Stop coordination and resumption implementation.
- Exact configuration administration operations and their user-facing presentation.
- Final integration contract for ExecutionController and container secret delivery.
- Exact mechanism for trusted authorization-decision references passed to ToolManager.

These decisions must remain consistent with the approved responsibilities and invariants in this document and the related component contracts.

## 18. Design summary

The Orchestrator is a small public façade and central coordination authority, not a monolithic business service.

Dispatchers route Commands and Queries; handlers coordinate use cases; application services own business rules; WorkflowCoordinator manages process progression; AuthorizationService evaluates permissions; PlatformAdmissionController applies lifecycle-derived admission restrictions; EmergencyStopController enforces the global Emergency Stop; AgentManager manages agent invocations; ToolManager executes authorized tools; and ExecutionController manages technical execution.

PlatformLifecycleManager owns platform startup, recovery, readiness, and shutdown coordination. ResourceManager owns resource accounting. WorkspaceManager owns workspace lifecycle. SecretManager owns secret values and delivery. Configuration Management owns configuration versions and activation. Event Infrastructure owns event persistence and delivery processing.

The Orchestrator coordinates these components without replacing their responsibilities.

This separation keeps decision-making, authorization, business rules, agent reasoning, tool execution, technical process control, and platform lifecycle management distinct while preserving centralized governance and end-to-end traceability.

---

**End of document**