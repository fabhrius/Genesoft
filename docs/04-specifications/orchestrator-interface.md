# Orchestrator Interface

**Document:** `orchestrator-interface.md`  
**Version:** 0.2  
**Date:** 2026-12-20  
**Status:** Approved  
**Destination:** `docs/04-specifications/orchestrator-interface.md`

---

## 1. Purpose and scope

This document defines the high-level interface exposed by the Orchestrator to users and authorized platform callers. It identifies the supported operations, classifies them as Commands or Queries, and specifies their response, synchronous/asynchronous, authorization, and error conventions.

The interface is organized by use case. It does not expose internal service methods, repository operations, agent implementation details, or infrastructure APIs.

The methods and DTO names in this document establish the conceptual contract. Exact Python signatures, serialization formats, and detailed field schemas remain implementation decisions unless explicitly stated.

This version preserves the initial interface structure and operations while aligning approval decisions with the approved ApprovalService contract.

## 2. Interface principles

1. **Use-case oriented:** public methods represent explicit user or platform actions.
2. **Typed operations:** use explicit methods and operation-specific request/response contracts; do not expose a generic `execute(command)` method.
3. **Central control:** requests pass through the Orchestrator and applicable authorization and business validations.
4. **Commands and Queries:** state-changing or action-starting requests are Commands; read-only requests are Queries.
5. **Asynchronous long-running work:** acceptance is distinct from completion.
6. **Traceability:** operation results include `correlation_id` where applicable.
7. **No direct agent access:** users and agents do not bypass the Orchestrator's controls.
8. **No implicit approval:** a successful request or agent result does not itself approve an artifact or proposal.
9. **Trusted identity:** identity used for authorization and human decisions comes from the trusted platform execution context, not arbitrary request fields or agent-generated content.
10. **Service ownership:** the Orchestrator coordinates operations but does not take ownership of the business rules or persistence of the application services it invokes.

## 3. Command, Query, and Communication organization

The interface is grouped into three functional areas:

- **Commands:** operations that change state, initiate work, or request a controlled action.
- **Queries:** read-only operations that retrieve status, details, or history.
- **Communication:** user interaction with the Director and responses to agent-generated UserRequests.

Communication is an organizational grouping, not a third CQRS category. Each communication operation is still a Command or Query.

The Orchestrator presents a unified high-level interface and delegates operations internally to specialized handlers and application services.

## 4. Public operations

### 4.1 Project operations

| Method | Category | Purpose |
|---|---|---|
| `submit_project_request(request, idempotency_key)` | Command | Submit a new software-development project request. |
| `pause_project(project_id)` | Command | Request a controlled pause of a project. |
| `resume_project(project_id)` | Command | Request resumption of a paused project after checks. |
| `cancel_project(project_id)` | Command | Request project cancellation. |
| `get_project_status(project_id)` | Query | Retrieve the project's lifecycle phase, operational status, and available progress information. |

`submit_project_request` returns an acceptance result containing the `project_id` and `correlation_id` when accepted. Project creation and workflow initialization are coordinated as a recoverable multi-step process.

A repeated submission with the same `idempotency_key` and same request data returns the previously recorded result. Reuse of the same key with different data is rejected. ProjectService owns persistence and enforcement of this key.

Project phase and operational status are distinct concepts. A project lifecycle phase (for example `REQUIREMENTS` or `IMPLEMENTATION`) must not be confused with an operational status (for example `ACTIVE`, `PAUSED`, or `BLOCKED`).

### 4.2 Execution operations

| Method | Category | Purpose |
|---|---|---|
| `get_execution_status(execution_id)` | Query | Retrieve the status and details of a specific technical execution. |
| `pause_execution(execution_id)` | Command | Request a pause when the execution supports safe pausing. |
| `resume_execution(execution_id)` | Command | Request resumption after validating state, dependencies, resources, and safety. |
| `cancel_execution(execution_id)` | Command | Request controlled cancellation of a specific execution. |
| `get_project_executions(project_id, filters=None)` | Query | List project executions using optional filters. |

Execution operations concern a particular execution, not the overall project lifecycle. Cancelling an execution does not cancel its project and does not automatically reverse effects already produced.

A pause is only accepted when the execution type supports a safe pause. Resume is subject to state and safety checks. Control operations may be asynchronous when coordination or technical stopping takes time.

### 4.3 Director communication

| Method | Category | Purpose |
|---|---|---|
| `send_director_message(project_id, message)` | Command | Submit a user message for the project's Director conversation. |
| `get_director_conversation(project_id)` | Query | Retrieve the persisted Director conversation for a project. |

The user-facing communication path is handled through the public Orchestrator interface. The Orchestrator coordinates context construction and the invocation through AgentManager.

Internal Director invocations initiated by a workflow are separate from this user-facing method. They are coordinated internally by the platform and do not use the public user-message operation as a shortcut.

The conversation is persisted and associated with its project. It retains relationships to relevant proposals and decisions; it is not merely transient LLM chat history.

Director responses and proposals are not authoritative operations. The Orchestrator validates them and coordinates any permitted follow-up.

### 4.4 Approval operations

| Method | Category | Purpose |
|---|---|---|
| `submit_approval_decision(approval_id, decision, comments)` | Command | Submit a human decision for a pending approval. |
| `get_pending_approvals(project_id)` | Query | Retrieve approvals awaiting a decision for a project. |

#### 4.4.1 Decision values

The `decision` argument must use the decision values defined by ApprovalService:

- `APPROVE`
- `REJECT`
- `REQUEST_CHANGES`

These values represent the requested decision, not the resulting approval status.

The mapping is:

| Submitted decision | Resulting ApprovalService status |
|---|---|
| `APPROVE` | `APPROVED` |
| `REJECT` | `REJECTED` |
| `REQUEST_CHANGES` | `CHANGES_REQUESTED` |

The Orchestrator must preserve this distinction. It must not accept resulting status values as substitutes for decision values.

The Orchestrator does not independently implement this mapping as a separate business rule. ApprovalService remains authoritative for recording the decision and resulting status.

#### 4.4.2 Decision processing

An approval decision is delegated to ApprovalService after the Orchestrator has established that the requester is authorized to make the decision.

The decision must refer to the exact approval request and therefore to the exact artifact and artifact version associated with that request.

ApprovalService validates:

- That the approval exists.
- That the approval is still pending.
- That the requested decision is supported.
- That the approval version is current.
- That the trusted decision context is valid.
- That the operation can be recorded consistently.

Only one final decision can be recorded for a given approval request. A new review cycle requires a new approval request.

The operation must preserve the distinction between:

- Authorization to submit a decision.
- Business validation of the approval state.
- Persistence of the decision and its resulting status.

The Orchestrator must not report a decision as successfully recorded until the authoritative service confirms the outcome.

#### 4.4.3 Trusted decision identity

The public method does not accept an arbitrary `actor_id` or `decision_maker_id` supplied by the caller.

The identity of the human decision-maker is obtained from the trusted authentication and authorization context propagated through the platform.

The Orchestrator is responsible for authorization. ApprovalService receives the trusted `ApprovalDecisionContext` and records the decision-maker identity.

An agent or Director recommendation is not a human decision and cannot be converted into one by calling this operation.

#### 4.4.4 Decision outcomes

The operation response must distinguish:

- A confirmed decision and its resulting approval status.
- A rejected request that did not record a decision.
- A technical failure with a known non-committed outcome.
- An unknown outcome requiring reconciliation.

A timeout or communication failure must not be interpreted as proof that the decision was not persisted.

Approval history is retained. The Orchestrator does not modify or replace historical decisions.

Approval decisions are distinct from responses to an agent's UserRequest. A Director or another agent cannot approve an artifact on behalf of the user.

### 4.5 User-request operations

| Method | Category | Purpose |
|---|---|---|
| `submit_user_response(request_id, response)` | Command | Submit a response to a pending agent-generated UserRequest. |
| `get_pending_user_requests(project_id)` | Query | Retrieve pending UserRequests for a project. |

Agents do not communicate directly with the user. The Orchestrator presents UserRequests and records user responses.

A response is validated against the request's type and allowed response format. A missing response is not an approval or an implicit choice. A required unanswered request may block the affected task or workflow step, without necessarily blocking the entire project.

UserRequests do not replace formal ApprovalService workflows.

### 4.6 Task operations

| Method | Category | Purpose |
|---|---|---|
| `get_project_tasks(project_id, filters=None)` | Query | List project tasks using optional filters. |
| `get_task_details(task_id)` | Query | Retrieve details for one task. |
| `reassign_task(task_id, agent_id)` | Command | Request reassignment to another agent. |
| `change_task_priority(task_id, priority)` | Command | Request a priority change. |
| `cancel_task(task_id)` | Command | Request controlled cancellation of a task. |
| `retry_task(task_id)` | Command | Request a new execution attempt for a task. |

TaskService validates task state, agent capabilities, dependencies, permissions, and applicable limits. WorkflowCoordinator coordinates the task's place in the overall workflow.

A retry creates a new execution associated with the original task. Previous executions and their results remain available. Before retrying, the platform checks prerequisites and verifies that a previous execution is not active or in an uncertain state that could make repeating the operation unsafe.

Task cancellation preserves history and any partial results. It does not automatically reverse external or already completed effects.

### 4.7 Artifact operations

| Method | Category | Purpose |
|---|---|---|
| `get_project_artifacts(project_id, filters=None)` | Query | Retrieve artifact references and metadata for a project. |
| `get_artifact_content(artifact_id, version)` | Query | Retrieve the content of one explicitly identified artifact version. |

`get_project_artifacts` returns references and metadata; it does not necessarily return artifact content.

`get_artifact_content` requires an explicit version. The interface does not use an ambiguous `latest` version selector. Artifact access is subject to project and artifact permissions.

### 4.8 Event operations

| Method | Category | Purpose |
|---|---|---|
| `get_project_events(project_id, filters=None)` | Query | Retrieve project event history using optional filters. |

The Project Event Log is append-only from the perspective of normal application operations. This query does not modify or delete events. Authorization and project access restrictions apply.

### 4.9 Notification operations

| Method | Category | Purpose |
|---|---|---|
| `get_notifications(filters=None)` | Query | Retrieve notifications using optional filters. |
| `update_notification_status(notification_id, status)` | Command | Update a notification to a permitted status. |

Supported notification statuses are:

- `UNREAD`
- `READ`
- `DISMISSED`

Dismissing a notification does not delete the underlying event or its history.

### 4.10 Emergency-stop operations

| Method | Category | Purpose |
|---|---|---|
| `emergency_stop()` | Command | Request activation of the global emergency stop. |
| `resume_after_emergency_stop()` | Command | Request resumption after explicit user intervention and safety checks. |

Emergency stop has priority over ordinary operations. It blocks new executions and coordinates controlled stopping or cancellation of active work. It preserves history and requires inspection of uncertain operations.

Only an authorized user may activate or deactivate the emergency stop. Agents cannot perform either operation. Resumption is not automatic and must pass explicit safety checks.

## 5. Command and Query response contracts

### 5.1 Command results

Commands use operation-specific response DTOs. They may share common fields, but the interface must not force all operations into one generic response object.

A Command response communicates one of these high-level outcomes:

| Status | Meaning |
|---|---|
| `ACCEPTED` | The request was validated and accepted for processing. |
| `REJECTED` | The request was rejected before processing began. |
| `COMPLETED` | A synchronous operation completed successfully. |

Operation-specific response DTOs may include:

- Operation-specific identifiers, such as `project_id`, `execution_id`, or `operation_id`.
- Initial state, where relevant.
- `correlation_id`.
- A structured error or rejection reason when applicable.
- Additional operation-specific result data.

`ACCEPTED` does not imply that asynchronous processing has started or completed successfully. Subsequent failures are recorded against the corresponding execution or workflow and are retrieved through status/history queries or notifications.

A control operation such as pause, resume, or cancel may initially return `ACCEPTED` while the system coordinates the transition. The final state is verified through the corresponding status query.

For `submit_approval_decision`, a response indicating `COMPLETED` must include or identify the confirmed resulting approval status. It must not merely echo the submitted decision and imply that it was persisted.

An unknown outcome must be represented distinctly from a confirmed rejection or failure. The caller must be able to identify that reconciliation is required.

### 5.2 Query results

Queries return DTOs specific to the requested information. They:

- Do not change business state.
- Do not initiate workflow actions.
- Do not produce business side effects.
- Include only data the caller is authorized to access.

A Query response may include pagination or filtering metadata where required by implementation. Exact pagination conventions are not fixed in this version.

### 5.3 Asynchronous operations

Long-running operations are asynchronous. The initial response confirms acceptance and returns the relevant identifier so the caller can query progress later.

Examples include:

- Project request processing.
- Project and execution pause/resume/cancellation when coordination takes time.
- Agent-driven workflow steps.
- Tool operations that run asynchronously.
- Emergency-stop coordination.

The acceptance response is not a completion guarantee. Final status and errors belong to the execution, operation, task, or project record appropriate to the use case.

Queries are normally synchronous and return the current persisted view available to the application.

## 6. Authorization

Both Commands and Queries are subject to authorization.

- Commands are authorized because they can modify state or initiate actions.
- Queries are authorized when the requested data is protected or access-restricted.
- Public or unrestricted queries may use a simpler access policy.
- Authorization is evaluated before protected data is accessed or an operation is executed.

For agent-originated requests, effective authorization combines the agent's approved static permissions, the concrete execution context, and global platform policies. The effective permission set is their intersection.

The system applies Deny by Default. An absent, invalid, or unverifiable permission results in denial.

Authorization is distinct from business validation. For example, permission to request task cancellation does not mean that the task is currently cancellable. TaskService validates the latter.

For approval decisions, authorization must establish that the authenticated human may decide the specified approval in its applicable project and security scope. The human identity used by ApprovalService must be derived from the trusted platform context.

The Orchestrator must not trust:

- An actor identity included in an ordinary request payload.
- Identity claims generated by an agent or Director.
- A proposed decision as evidence of authorization.
- A previous authorization result when the applicable security policy has since been revoked.

Authorization decisions are persistently audited with actor, operation, relevant project/task identifiers, outcome, policy/configuration version, reason, timestamp, and `correlation_id` as applicable.

## 7. Error model

Errors use the common `PlatformError` contract:

- `code`
- `message`
- `component`
- `correlation_id`
- `retryable`
- `details`

The error categories are:

1. **Validation errors:** request data or contract is invalid.
2. **Business errors:** the requested operation is not permitted by current business rules or entity state.
3. **Technical errors:** persistence, resources, LLM provider, tools, execution environment, or other infrastructure failed.

Error codes are stable and documented. Codes may use component-oriented prefixes such as `LLM_*`, `AGENT_*`, `TOOL_*`, `RESOURCE_*`, `PERSISTENCE_*`, and `EXECUTION_*`.

Approval-related failures must preserve the distinctions established by ApprovalService. Examples include:

- Approval not found.
- Approval is no longer pending.
- Invalid decision.
- Missing or invalid trusted decision context.
- Approval version mismatch.
- Duplicate operation with incompatible request content.
- Unknown operation outcome.
- Dependency unavailable.

The Orchestrator may translate internal errors into stable public error representations, but must not erase distinctions needed by the caller to understand whether a decision was recorded.

The `retryable` flag describes technical recoverability; it is not an instruction to retry automatically. The responsible component determines whether retry is safe and applies configured limits. An uncertain operation must not be retried automatically if doing so could duplicate effects.

User-facing responses must not expose secrets, sensitive context, or unrestricted internal stack traces. Diagnostic details remain available only through appropriately protected operational records.

## 8. Correlation and idempotency

### 8.1 Correlation

Commands and other operations carry a `correlation_id` so related actions, events, executions, tool calls, and errors can be traced. `causation_id` and specific project/task/execution identifiers are included where applicable.

A caller-visible response includes `correlation_id` where applicable. The value remains stable across the related workflow.

For approval decisions, the correlation information must connect the public command, authorization decision, ApprovalService operation, persisted decision, and resulting domain event.

### 8.2 Idempotency

Commands with a material risk of duplicate side effects support an `idempotency_key`.

For `submit_project_request`:

- The key and request result are persisted by ProjectService.
- Repeating the same key with identical data returns the previously recorded result.
- Reusing the same key with different data is rejected.

Other Commands may adopt idempotency keys according to their side-effect and retry characteristics. The responsible application service owns the key's persistence and enforcement; the Orchestrator coordinates the request.

For approval decisions, the Orchestrator must use the idempotency and operation semantics defined by ApprovalService. It must not introduce a separate approval-decision persistence mechanism.

A repeated decision request must not create a second logical decision. A conflicting decision for an approval that has already received a final decision must be rejected according to ApprovalService's authoritative state and concurrency rules.

If the outcome of a decision operation is unknown, the Orchestrator must coordinate reconciliation rather than blindly submit a new decision.

## 9. Internal routing and delegation

The public interface is a façade. It does not expose internal service APIs.

- Commands are routed through CommandDispatcher to use-case handlers.
- Queries are routed through QueryDispatcher to query handlers.
- Handlers coordinate authorization and application-service calls.
- Application services own business rules and persistence transactions.
- WorkflowCoordinator coordinates multi-step workflow progression and recovery.
- Agent invocations are performed through AgentManager.
- Tool execution is performed by ToolManager only after Orchestrator authorization.
- Technical process execution is managed by ExecutionController.

The public user-facing Director conversation operation is distinct from internal Director invocations initiated by workflows. Both use AgentManager, but internal workflow invocations do not call the public user-message method.

Approval decisions follow this delegation boundary:

1. The public command handler receives the approval identifier, decision, and comments.
2. The handler obtains the trusted requester identity and execution context from the platform boundary.
3. AuthorizationService evaluates whether the actor may decide the approval.
4. The handler delegates the decision to ApprovalService using its public contract and trusted decision context.
5. ApprovalService validates the approval state, decision value, concurrency, and operation semantics.
6. ApprovalService persists the decision and resulting status, history, operation outcome, and event intent according to its transaction boundary.
7. The handler returns the confirmed result or an explicit failure/unknown outcome.

The Orchestrator must not directly update approval persistence, construct an alternative approval history, or publish duplicate approval events.

## 10. Operation-specific notes

### 10.1 Project creation

Project request processing is a recoverable multi-service flow:

1. Validate the request and authorization.
2. Register the project through ProjectService.
3. Initialize the workflow through WorkflowCoordinator.
4. Register initial tasks through TaskService when required.
5. Return acceptance and identifiers.

There is no global transaction across these steps. Each service manages its local transaction and the overall process is recoverable.

### 10.2 Retry

`retry_task` requests a new execution, not a reset or deletion of previous execution history. TaskService validates and registers the retry; WorkflowCoordinator restores the task to the appropriate workflow position; ExecutionController checks for active or uncertain previous execution state.

### 10.3 Cancellation

Project, task, and execution cancellation are separate operations. Each applies to its own scope. Cancellation is controlled and recorded; it does not imply rollback of completed or external side effects.

### 10.4 Artifact versions

Artifact queries identify explicit versions. A returned artifact reference does not imply review, approval, or integration. Approval is a separate operation and is bound to the exact artifact version.

### 10.5 Approval decision lifecycle

An approval request has its own lifecycle managed by ApprovalService.

The Orchestrator exposes the decision command but does not own the approval status transition.

The following distinctions must remain explicit:

- `APPROVE`, `REJECT`, and `REQUEST_CHANGES` are submitted decision values.
- `APPROVED`, `REJECTED`, and `CHANGES_REQUESTED` are resulting ApprovalService statuses.
- A decision recommendation from an agent is not a submitted human decision.
- A successful authorization check is not proof that the approval decision was persisted.
- An accepted asynchronous operation is not proof that a final decision was recorded.

A `REQUEST_CHANGES` decision is a final decision for the current approval request. If the artifact is revised and submitted for another review cycle, the platform creates a new approval request referencing the applicable exact artifact version.

## 11. Implementation details still open

This version intentionally leaves the following for implementation or later specifications:

- Exact Python method signatures and request/response DTO field definitions.
- Concrete serialization format and API transport (console/local interface initially).
- Pagination, sorting, and filter syntax.
- Exact `idempotency_key` format, scope, and retention.
- Exact synchronous/asynchronous thresholds and polling conventions.
- Whether some control operations return a separate operation identifier.
- Detailed status DTO schemas for projects, tasks, and executions.
- Detailed notification delivery and refresh behavior.
- Exact authorization policy representation and user identity model.
- Exact error-code catalog and user-facing error mapping.
- Formal schema versions for each operation-specific DTO.

For approval decisions, the public interface is aligned with the existing ApprovalService contract. The exact Python representation and serialization of `ApprovalDecisionContext` remain dependent on the platform's final trusted authentication-context specification. This must not weaken the requirement that the decision-maker identity originates from a trusted platform boundary.

These details must preserve the responsibilities, security rules, and behavioral distinctions defined in this document.

## 12. Interface summary

The Orchestrator exposes explicit project, execution, Director communication, approval, user-request, task, artifact, event, notification, and emergency-stop operations.

Commands initiate or change state and return operation-specific results. Queries retrieve authorized information without changing state. Long-running work is asynchronous and returns identifiers for subsequent status checks.

Authorization applies to both Commands and protected Queries. Application services remain responsible for business rules, while the Orchestrator retains central coordination and traceability.

Approval decisions use the ApprovalService decision values `APPROVE`, `REJECT`, and `REQUEST_CHANGES`, with resulting statuses `APPROVED`, `REJECTED`, and `CHANGES_REQUESTED`. Human decision identity is supplied through trusted platform context. ApprovalService remains authoritative for decision validation, persistence, history, and resulting status.

---

**End of document**