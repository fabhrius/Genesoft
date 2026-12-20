# Orchestrator — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** Orchestrator Test Strategy  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/05-quality/orchestrator-test-strategy.md`

---

## 1. Purpose

This document defines the testing strategy and quality requirements for the Orchestrator component.

It translates the responsibilities, architectural invariants and public contracts established in:

- `docs/03-architecture/orchestrator-design.md`
- `docs/04-specifications/orchestrator-interface.md`

into verifiable test cases.

The strategy must demonstrate that the Orchestrator:

- Exposes the approved public interface.
- Correctly dispatches Commands and Queries.
- Enforces centralized authorization and Deny by Default.
- Preserves the separation between authorization and business validation.
- Coordinates application services without duplicating their business rules.
- Controls agent and Director proposals before any resulting operation.
- Enforces the approved tool authorization and execution path.
- Coordinates multi-step project operations safely.
- Preserves idempotency, concurrency and recovery guarantees.
- Enforces Emergency Stop restrictions.
- Maintains correlation, auditability and operational traceability.
- Does not assume responsibilities belonging to application services or other platform components.

The objective is not merely to verify that requests reach their handlers. Tests must demonstrate that no request, agent proposal, tool invocation or internal workflow can bypass the platform's authorization and coordination boundaries.

## 2. Scope

### 2.1 In scope

The test strategy covers:

- Public interface conformance.
- Command and Query classification.
- CommandDispatcher behavior.
- QueryDispatcher behavior.
- Command handler coordination.
- Query handler coordination.
- Request validation and error mapping.
- AuthorizationService integration.
- Deny by Default.
- Protected Query authorization.
- Trusted execution and human identity context.
- Project request coordination.
- Project, execution and task control operations.
- Director communication.
- Agent proposal validation and handling.
- Approval decision delegation.
- UserRequest handling.
- Artifact, event and notification queries.
- Tool authorization and ToolManager delegation.
- AgentManager integration boundaries.
- WorkflowCoordinator integration boundaries.
- ExecutionController integration boundaries.
- Emergency Stop activation and resumption.
- Idempotency and optimistic concurrency.
- Partial completion and uncertain outcomes.
- Recovery and resilience.
- Event and audit traceability.
- Error confidentiality.
- Architectural boundaries.
- Performance and capacity.

### 2.2 Out of scope

The following are not responsibilities of Orchestrator and must not be tested as internal Orchestrator behavior:

- Project domain rules and project persistence.
- Task domain rules and task persistence.
- Approval state transitions and approval persistence.
- Artifact content storage and version management.
- Workflow progression algorithms.
- Agent lifecycle and agent invocation internals.
- Context construction.
- LLM provider communication.
- Model selection.
- Tool implementation and tool execution internals.
- Technical process execution and Docker management.
- Resource reservation and resource accounting.
- Event Log storage implementation.
- Transactional Outbox implementation.
- Human authentication.
- Secret storage and management.
- User-interface rendering.

Integration tests may verify the boundaries between these components, but must not duplicate their internal test suites.

## 3. Testing principles

1. Public behavior must be tested through the Orchestrator interface.
2. Internal dispatchers and handlers must also have focused unit and component tests.
3. Tests must distinguish authorization from business validation.
4. Tests must use controlled and deterministic dependency implementations.
5. Application-service rules must not be reimplemented in Orchestrator test doubles.
6. Every denied or invalid request must be checked for unintended side effects.
7. Protected data must not be accessed before authorization succeeds.
8. An agent proposal must never be treated as an authoritative command.
9. Tool execution must never occur before successful Orchestrator authorization.
10. Approval decisions must use the exact values and semantics defined by ApprovalService.
11. Unknown operation outcomes must remain distinct from confirmed failures.
12. A timeout must not be interpreted as proof that an operation did not execute.
13. Multi-service operations must be tested for partial completion and recovery.
14. Tests must not assume a global transaction across independent services.
15. Concurrency tests must assert invariants rather than rely on a particular execution order.
16. Correlation information must remain consistent across delegated operations.
17. Errors and logs must not expose secrets or unauthorized information.
18. Emergency Stop must take precedence over ordinary execution permissions.
19. Integration tests must use real persistence and event infrastructure where applicable.
20. Tests must not require a live LLM provider for ordinary automated execution.

## 4. Test levels

### 4.1 Unit tests

Unit tests cover:

- Command and Query classification.
- Request validation.
- Dispatcher registration and lookup.
- Handler selection.
- Authorization decision handling.
- Deny by Default behavior.
- Result construction.
- Error mapping.
- Decision-value validation.
- Trusted context propagation.
- Correlation propagation.
- Proposal validation.
- Idempotency coordination logic.
- Emergency Stop preconditions.
- Command and Query DTO invariants.

These tests must not require a database or external service.

### 4.2 Component tests

Component tests exercise the public Orchestrator interface and internal collaborators using controlled dependency implementations.

They verify:

- Command dispatch.
- Query dispatch.
- Handler coordination.
- Authorization delegation.
- Application-service invocation.
- AgentManager invocation.
- WorkflowCoordinator invocation.
- ToolManager delegation.
- ExecutionController delegation.
- EmergencyStopController coordination.
- Result and error handling.
- Partial completion.
- Recovery coordination.

### 4.3 Integration tests

Integration tests use the real persistence implementations and relevant platform services.

They cover:

- ProjectService integration.
- TaskService integration.
- ApprovalService integration.
- WorkflowCoordinator integration.
- AgentManager integration.
- ToolManager integration.
- ExecutionController integration.
- Authorization audit persistence.
- Operation tracking.
- Idempotency behavior.
- Optimistic concurrency.
- Event Log and Transactional Outbox integration.
- Recovery after restart.

### 4.4 Contract tests

Contract tests verify:

- Public interface conformance.
- Command and Query DTO compatibility.
- Application-service interface compatibility.
- Trusted context propagation.
- ToolRequest and ToolResult compatibility.
- Approval decision and status semantics.
- AgentManager invocation contracts.
- WorkflowCoordinator coordination contracts.
- ExecutionController control contracts.
- PlatformError compatibility.
- Correlation and causation information preservation.

### 4.5 Concurrency tests

Concurrency tests cover conflicting operations involving:

- Duplicate project submissions.
- Simultaneous project control commands.
- Concurrent task modifications.
- Concurrent approval decisions.
- Tool authorization and execution during Emergency Stop activation.
- Emergency Stop activation during an active execution.
- Concurrent Director messages.
- Query execution while related entities change.
- Repeated and concurrent command submissions.

### 4.6 System tests

System tests verify complete platform flows using controlled agents, deterministic LLM responses and controlled service implementations.

They must demonstrate that the Orchestrator correctly coordinates the platform without taking ownership of the internal behavior of its collaborators.

---

## 5. Test Fixtures and Controlled Dependencies

### 5.1 Standard fixture

The test environment should provide:

- A valid user execution context.
- A valid agent execution context.
- A representative project.
- Representative tasks.
- A pending approval.
- An artifact with an explicit version.
- A registered agent definition and implementation.
- Registered tool definitions.
- Controlled service implementations.
- A deterministic clock where timestamps are relevant.
- A correlation identifier generator.
- A test event infrastructure.
- An isolated persistence environment for integration tests.

The fixture must support both successful and rejected operations.

### 5.2 AuthorizationService test double

A controlled AuthorizationService implementation must allow tests to configure:

- Explicit permission granted.
- Explicit permission denied.
- Permission not declared.
- Missing actor identity.
- Missing execution context.
- Invalid or unverifiable policy.
- Unavailable authorization dependency.
- Permission revoked during an operation.
- Permission valid for one project but not another.
- Permission valid for one resource but not another.

The test double must not silently grant permissions by default.

### 5.3 Application-service test doubles

ProjectService, TaskService, ApprovalService and other application services must be represented by controlled implementations that reproduce their documented public contracts.

They must be capable of returning:

- Successful results.
- Business rejections.
- Validation errors.
- Version conflicts.
- Dependency failures.
- Timeouts.
- Unknown outcomes.
- Partial or asynchronous results where supported.

A fake service must not introduce behavior that contradicts the corresponding approved service contract.

### 5.4 Agent and Director test doubles

AgentManager must support controlled agent responses, including:

- Valid Director response.
- Valid structured proposal.
- Invalid proposal.
- Contradictory proposal.
- Proposal containing an unauthorized operation.
- Proposal referring to an unknown resource.
- Proposal referring to a different project.
- Proposal requesting an unsupported action.
- Agent invocation failure.
- Agent invocation timeout.
- Agent result with an invalid contract.

Tests must not depend on the behavior of a real LLM to establish Orchestrator correctness.

### 5.5 ToolManager test double

ToolManager must record each execution request and allow tests to inspect:

- Whether execution was requested.
- The exact ToolRequest.
- The authorization decision preceding execution.
- The number of invocations.
- The returned ToolResult.
- The behavior under execution failure or unknown outcome.

The test double must not implement Orchestrator authorization itself.

---

## 6. Public Interface and Dispatch Tests

### 6.1 Interface conformance

Verify that the public interface exposes the approved operations:

**Project**
- `submit_project_request`
- `pause_project`
- `resume_project`
- `cancel_project`
- `get_project_status`

**Execution**
- `get_execution_status`
- `pause_execution`
- `resume_execution`
- `cancel_execution`
- `get_project_executions`

**Director communication**
- `send_director_message`
- `get_director_conversation`

**Approval**
- `submit_approval_decision`
- `get_pending_approvals`

**User requests**
- `submit_user_response`
- `get_pending_user_requests`

**Tasks**
- `get_project_tasks`
- `get_task_details`
- `reassign_task`
- `change_task_priority`
- `cancel_task`
- `retry_task`

**Artifacts**
- `get_project_artifacts`
- `get_artifact_content`

**Events**
- `get_project_events`

**Notifications**
- `get_notifications`
- `update_notification_status`

**Emergency Stop**
- `emergency_stop`
- `resume_after_emergency_stop`

Verify:

- Every operation has the intended Command or Query classification.
- No public operation exposes a repository or database method.
- No generic unrestricted command execution method is exposed.
- No public method bypasses the established authorization path.
- No public method directly invokes an LLM provider or tool implementation.

### 6.2 CommandDispatcher

Verify:

- A registered Command is routed to its correct handler.
- An unknown Command is rejected.
- A missing handler produces a controlled error.
- A duplicate handler registration is detected.
- Handler failures are returned through the defined error contract.
- The original correlation information is preserved.
- The dispatcher does not execute business logic.
- The dispatcher does not access persistence directly.
- The dispatcher does not bypass handler authorization.
- A rejected Command does not invoke unrelated handlers.

### 6.3 QueryDispatcher

Verify:

- A registered Query is routed to its correct handler.
- An unknown Query is rejected.
- A missing handler produces a controlled error.
- A duplicate handler registration is detected.
- Query results preserve the expected DTO contract.
- Query failures are returned through the defined error contract.
- The dispatcher does not modify business state.
- The dispatcher does not access repositories directly.
- Protected data is not retrieved before authorization.

### 6.4 Handler behavior

Verify:

- Each handler coordinates only its declared use case.
- Required authorization occurs before protected operations.
- The appropriate application service is invoked.
- The correct request and trusted context are propagated.
- Service results are interpreted without inventing additional business rules.
- Service errors are mapped without losing important distinctions.
- A handler does not invoke an unrelated service unnecessarily.
- A failed prerequisite prevents subsequent dependent calls.
- Handler execution preserves correlation and causation information.

---

## 7. Authorization and Security Tests

### 7.1 Deny by Default

Verify:

- An explicitly granted permission permits the authorized operation to continue.
- An explicitly denied permission prevents execution.
- An undeclared permission is denied.
- Missing actor identity is denied.
- Missing execution context is denied.
- Invalid permission configuration is denied.
- Unavailable authorization information is denied.
- Invalid policy versions are denied.
- Authorization errors do not result in partial execution.
- An authorization failure cannot be overridden by a service response or agent proposal.

For every denied request, verify that the corresponding protected application service or tool has not been invoked.

### 7.2 Authorization before business access

Verify that protected data is not accessed before authorization.

Scenarios:

- Unauthorized project status query.
- Unauthorized task details query.
- Unauthorized artifact metadata query.
- Unauthorized artifact content query.
- Unauthorized approval listing.
- Unauthorized Director conversation query.
- Unauthorized event history query.
- Unauthorized execution status query.
- Unauthorized notification access.

Expected behavior:

- Authorization is evaluated first.
- The protected data source is not called after denial.
- The response does not reveal whether protected resources exist unless the applicable security policy explicitly permits it.
- The error does not expose protected identifiers or content.

### 7.3 Authorization and business validation separation

Verify that:

- A permitted request can still be rejected by the owning application service.
- Authorization success does not imply business validity.
- Business rejection does not modify authorization policy.
- Orchestrator does not duplicate task, project or approval state-transition rules.
- A service rejection is preserved and returned appropriately.
- An authorization rejection does not call the service merely to discover whether the operation would otherwise be valid.

### 7.4 Scope isolation

Verify that:

- A user authorized for project A cannot access protected information from project B.
- An agent cannot use permissions from another agent execution.
- A tool request cannot access a resource outside its authorized project or task scope.
- An approval decision cannot be submitted for an approval outside the human actor's authorized scope.
- Resource identifiers supplied by callers do not override trusted execution context.
- Cross-project references are rejected or denied before protected operations occur.

### 7.5 Trusted identity

Verify:

- User identity is obtained from trusted platform context.
- Agent identity is obtained from the trusted agent execution context.
- Arbitrary identity fields in request payloads are ignored or rejected.
- An agent cannot impersonate a user.
- A Director cannot impersonate a human approver.
- A caller cannot replace trusted identity by modifying a DTO.
- Missing trusted identity causes denial.
- Identity and authorization information remain correlated with the resulting operation.

### 7.6 Revocation and current policy

Verify:

- A security revocation is respected even if an execution was started under an earlier configuration.
- A previously valid authorization decision is not reused after an applicable revocation.
- An operation that has not yet crossed its authorized execution boundary is stopped when permission is revoked.
- Existing work is restricted or cancelled according to the applicable platform policy.
- A pinned execution configuration does not override a current security prohibition.

### 7.7 Authorization audit

Verify:

- Successful authorization decisions produce the required audit information.
- Denied decisions are also recorded.
- Actor and operation identifiers are correct.
- Project and task references are included where applicable.
- Policy/configuration version is recorded.
- Timestamp and correlation information are preserved.
- Audit records cannot be modified through normal application operations.
- Audit failures are handled according to the platform's security policy.
- Audit information does not expose unnecessary sensitive data.

---

## 8. Project Operation Tests

### 8.1 Project request validation

Verify:

- Valid project requests are accepted for coordination.
- Missing required fields are rejected.
- Malformed request data is rejected.
- Invalid project references are rejected.
- Inadmissible requests do not create a project.
- Authorization is evaluated before project creation.
- A rejected request does not initialize a workflow or create tasks.

### 8.2 Project request coordination

Verify the expected sequence:

1. Request validation.
2. Authorization.
3. ProjectService project registration.
4. WorkflowCoordinator workflow initialization.
5. TaskService initial task registration when required.
6. Acceptance response construction.

Verify:

- ProjectService is invoked only after validation and authorization.
- WorkflowCoordinator is invoked only after the project has been registered.
- Initial task registration follows successful workflow initialization where required.
- The returned `project_id` is the one established by ProjectService.
- The response includes the relevant `correlation_id`.
- Acceptance is not represented as project completion.
- No global transaction is assumed across services.

### 8.3 Partial completion

Simulate failures at each boundary:

- ProjectService fails before project creation.
- ProjectService returns an unknown outcome.
- ProjectService succeeds but workflow initialization fails.
- WorkflowCoordinator returns an unknown outcome.
- Workflow initialization succeeds but initial task registration fails.
- TaskService returns an unknown outcome.
- The Orchestrator loses the response after a dependent service has completed.

Verify:

- Confirmed service results are preserved.
- The overall operation remains traceable.
- Completed steps are not blindly repeated.
- The Orchestrator does not fabricate a successful project workflow.
- Recovery uses authoritative service information.
- Safe compensation is used only when explicitly supported.
- An uncertain outcome remains explicit until reconciled.

### 8.4 Project idempotency

Verify:

- The same key and identical request return the previously recorded result.
- The same key with different request data is rejected.
- Concurrent submissions using the same key do not create duplicate projects.
- A retry after a lost response does not create a second logical project.
- ProjectService remains responsible for key persistence and enforcement.
- The Orchestrator does not introduce a competing project idempotency store.

### 8.5 Project control commands

Test `pause_project`, `resume_project` and `cancel_project`.

Verify:

- Authorization is required.
- The command is delegated to the appropriate coordination path.
- A business-invalid transition is rejected by the responsible service.
- A valid asynchronous request returns `ACCEPTED` where appropriate.
- A synchronous completed operation returns `COMPLETED`.
- The Orchestrator does not claim completion merely because a request was accepted.
- Repeated commands do not cause unsafe duplicate effects.
- Cancellation does not imply rollback of completed external effects.

### 8.6 Project status query

Verify:

- Authorized callers receive the appropriate project status.
- Lifecycle phase and operational status remain distinct.
- The query does not modify project state.
- Missing projects produce an appropriate result.
- Unauthorized callers cannot retrieve protected project information.
- Returned information is based on authoritative service data.

---

## 9. Execution Operation Tests

Test:

- `get_execution_status`
- `pause_execution`
- `resume_execution`
- `cancel_execution`
- `get_project_executions`

Verify:

- Each operation uses the correct execution identifier and project scope.
- Protected queries require authorization.
- Control commands require authorization.
- ExecutionController remains responsible for technical execution state.
- Unsupported pause requests are rejected.
- Resume checks are delegated to the responsible component.
- Cancellation is distinct from project cancellation.
- Execution cancellation does not imply rollback.
- Asynchronous control requests return appropriate acceptance results.
- Final status is obtained from authoritative execution information.
- An unknown technical execution outcome is not converted into a confirmed failure.
- Query operations do not initiate execution or modify state.
- Project execution listings respect authorized project scope and filters.

---

## 10. Director Communication and Proposal Tests

### 10.1 User-facing Director communication

Test `send_director_message` and `get_director_conversation`.

Verify:

- A valid message is authorized and associated with the correct project.
- AgentManager is used for the Director invocation.
- Context is obtained through the established context-building path.
- The conversation remains associated with its project.
- Relevant proposals and decisions remain traceable.
- An invalid or unauthorized project reference is rejected.
- AgentManager failures are handled through the platform error contract.
- A failed LLM invocation is not represented as a successful Director response.
- Conversation retrieval is a read-only operation.
- Protected conversation data is not exposed to unauthorized callers.

### 10.2 Internal Director invocation

Verify:

- Internal workflow-triggered Director invocations use the internal coordination path.
- They do not call the public user-message operation as a shortcut.
- They are coordinated through AgentManager.
- Their initiating workflow or operation is traceable.
- They do not bypass authorization.
- They do not acquire additional permissions merely because they are internal.

### 10.3 Proposal validation

Verify that the Orchestrator evaluates Director proposals before any resulting operation.

Test proposals that:

- Contain a valid permitted action.
- Contain an invalid action.
- Contain an unknown operation.
- Reference an unknown project or task.
- Reference a resource outside the current project.
- Contradict authoritative service information.
- Attempt to modify protected state directly.
- Attempt to bypass a required approval.
- Attempt to invoke a tool without authorization.
- Attempt to activate or deactivate Emergency Stop.
- Contain malformed or incomplete parameters.
- Propose an operation that is no longer valid because state changed.

Expected behavior:

- Valid proposals are still subject to authorization and service validation.
- Invalid proposals are rejected or discarded according to the applicable policy.
- Contradictory information does not silently produce an executable operation.
- No service is invoked for a rejected proposal.
- A proposal never becomes authoritative merely because it came from the Director.
- The original proposal and its evaluation remain traceable where required.

### 10.4 Agent failures and malformed responses

Verify:

- AgentManager invocation failures are handled safely.
- Invalid AgentResult structures are rejected by the appropriate contract boundary.
- Missing proposal fields are not inferred.
- Unsupported proposal versions are rejected.
- Invalid tool-call proposals do not reach ToolManager.
- An agent timeout does not imply that an operation was never performed.
- The Orchestrator does not reconstruct missing agent results by guessing.

---

## 11. Approval Operation Tests

### 11.1 Decision value validation

Test the three valid decision values:

- `APPROVE`
- `REJECT`
- `REQUEST_CHANGES`

Verify that:

- Each valid decision is delegated to ApprovalService.
- Invalid decision values are rejected.
- Resulting approval statuses are not accepted as input decision values.
- `APPROVED`, `REJECTED` and `CHANGES_REQUESTED` are not treated as substitutes for decisions.
- The Orchestrator does not implement an independent competing approval transition model.

### 11.2 Decision-to-status compatibility

Verify the mapping returned by ApprovalService:

| Submitted decision | Expected resulting status |
|---|---|
| `APPROVE` | `APPROVED` |
| `REJECT` | `REJECTED` |
| `REQUEST_CHANGES` | `CHANGES_REQUESTED` |

Verify that the Orchestrator:

- Preserves the submitted decision value.
- Returns or identifies the confirmed resulting status.
- Does not fabricate the resulting status.
- Does not report a successful decision based solely on the submitted value.
- Does not rewrite a status returned by ApprovalService.

### 11.3 Trusted human decision context

Verify:

- The decision-maker identity comes from trusted authentication context.
- The public request does not supply an authoritative `actor_id`.
- A caller-provided actor identifier cannot replace the trusted identity.
- An agent cannot submit a human decision.
- A Director recommendation cannot be converted into a human decision.
- Missing trusted context causes denial or an appropriate controlled error.
- ApprovalService receives the correct `ApprovalDecisionContext`.
- The recorded identity is consistent with the trusted context.

### 11.4 Authorization and approval validation

Verify:

- Authorization is evaluated before ApprovalService is called.
- An unauthorized actor cannot decide an approval.
- A permitted actor can still receive a business rejection from ApprovalService.
- The Orchestrator does not duplicate ApprovalService pending-state validation.
- A nonexistent approval is handled using the authoritative service result.
- An approval that is no longer pending is rejected.
- A version conflict is preserved.
- An approval decision applies only to the exact artifact version associated with the approval.

### 11.5 Single final decision and concurrency

Verify:

- One pending approval can receive one final decision.
- A second conflicting decision is rejected.
- Concurrent decision submissions cannot silently overwrite each other.
- The Orchestrator preserves the authoritative result returned by ApprovalService.
- A repeated identical request follows ApprovalService idempotency semantics.
- A repeated request does not create a second logical decision.
- A new review cycle uses a new approval request.
- The Orchestrator does not modify historical decisions.

### 11.6 Unknown outcomes and recovery

Simulate:

- Timeout before the request reaches ApprovalService.
- Timeout after ApprovalService receives the request.
- ApprovalService commits the decision but the response is lost.
- ApprovalService returns an explicit unknown outcome.
- Dependency failure during reconciliation.
- Retry after an unknown result.

Verify:

- Unknown outcomes remain distinct from failure and success.
- A timeout does not prove that the decision was not recorded.
- The Orchestrator does not blindly submit a conflicting decision.
- Reconciliation uses authoritative ApprovalService operation or approval information.
- A confirmed decision is not overwritten.
- The original correlation and operation references remain available.
- The Orchestrator does not create duplicate approval events.
- An unresolved outcome remains explicit and may require intervention.

### 11.7 Pending approval queries

Verify:

- `get_pending_approvals` returns only pending approvals for the requested project.
- Authorization is evaluated before protected approval data is retrieved.
- Non-pending approvals are not presented as pending.
- Project isolation is enforced.
- The query does not change approval state.
- The Orchestrator does not construct an independent approval catalogue.

---

## 12. UserRequest Tests

Test `submit_user_response` and `get_pending_user_requests`.

Verify:

- Only a valid pending UserRequest can receive a response.
- The response is validated against the request's declared type and format.
- An invalid response is rejected.
- A response for a nonexistent request is handled safely.
- A response for a completed or cancelled request is rejected.
- User identity is trusted and not taken from agent-generated content.
- Agents cannot submit user responses on behalf of the user.
- An unanswered request is not interpreted as approval.
- UserRequest responses are not converted into ApprovalService decisions.
- A response is associated with the correct project and request.
- Protected UserRequests are not exposed to unauthorized callers.
- The query does not modify request state.
- The Orchestrator delegates request validation and state changes to the responsible service.

---

## 13. Task Operation Tests

Test:

- `get_project_tasks`
- `get_task_details`
- `reassign_task`
- `change_task_priority`
- `cancel_task`
- `retry_task`

Verify:

- Each operation is authorized in its applicable project and task scope.
- TaskService is responsible for task business validation.
- Invalid task transitions are not implemented independently by Orchestrator.
- Reassignment is delegated using the requested agent identifier.
- Priority changes preserve the requested value and service result.
- Task cancellation preserves historical information.
- Task cancellation does not imply rollback of completed effects.
- Retry creates a new execution association rather than deleting previous history.
- Retry is not performed while a previous execution is active or in an unsafe uncertain state.
- WorkflowCoordinator is involved where workflow reintegration is required.
- ExecutionController verifies relevant technical execution conditions.
- A service failure is preserved and returned correctly.
- Unknown retry outcomes are reconciled before repeating a potentially duplicative operation.
- Query operations do not modify task state.
- Task queries respect project scope and authorization.

### 13.1 Task-service boundary tests

Verify that:

- TaskService receives the expected public contract.
- The Orchestrator does not directly modify task persistence.
- The Orchestrator does not independently implement dependency rules.
- The Orchestrator does not infer task completion from an agent message.
- The Orchestrator does not equate task activation with technical execution.
- TaskService remains authoritative for task state.

---

## 14. Artifact, Event and Notification Query Tests

### 14.1 Artifact operations

Test `get_project_artifacts` and `get_artifact_content`.

Verify:

- Project artifact listing returns references and metadata.
- Artifact content retrieval requires an explicit version.
- An ambiguous `latest` selector is rejected.
- The exact requested version is passed to artifact management.
- Unauthorized artifact metadata is not exposed.
- Unauthorized artifact content is not retrieved.
- Missing artifacts and missing versions are handled appropriately.
- The Orchestrator does not access the artifact filesystem directly.
- The Orchestrator does not modify artifact content through a Query.
- An artifact reference does not imply approval.

### 14.2 Event operations

Test `get_project_events`.

Verify:

- The query returns only events within the authorized project scope.
- Event filters are propagated correctly.
- Event history is not modified.
- Event records are not deleted or rewritten.
- Authorization is checked before protected event data is accessed.
- The Orchestrator does not introduce a second event history store.
- Event data is treated as data, not as executable instructions.
- Sensitive event payloads are not exposed to unauthorized callers.

### 14.3 Notification operations

Test `get_notifications` and `update_notification_status`.

Verify:

- Notification queries respect user and project authorization.
- Filters are propagated correctly.
- Only `UNREAD`, `READ` and `DISMISSED` are accepted as statuses.
- Invalid status values are rejected.
- Dismissing a notification does not delete the underlying event.
- Notification updates do not modify domain event history.
- Repeated status updates behave consistently.
- The responsible notification component remains authoritative for notification state.

---

## 15. Tool Authorization and Execution Tests

### 15.1 Authorized tool execution path

Verify the complete sequence:

1. AgentManager supplies a structurally valid ToolRequest.
2. Orchestrator evaluates authorization.
3. ToolManager receives the authorized individual request.
4. ToolManager executes the tool.
5. ToolResult is returned through the established path.

Verify:

- Tool execution does not occur before authorization.
- The exact `tool_call_id`, tool name, arguments and contract version are preserved.
- The correct agent and execution context are considered.
- Project, task and target-resource scope are checked.
- Global policies are enforced.
- ToolManager receives only authorized requests.
- ToolManager remains responsible for locating and executing the tool.
- AgentManager cannot bypass Orchestrator authorization.

### 15.2 Unauthorized tool requests

Test:

- Unknown tool.
- Missing permission.
- Invalid permission configuration.
- Tool not permitted for the current agent.
- Tool permitted generally but not for the current project.
- Tool permitted for a different resource but not the requested target.
- Tool category prohibited by global policy.
- Emergency Stop active.
- Authorization dependency unavailable.
- Invalid or unverifiable execution context.

Expected behavior:

- The request is denied.
- ToolManager is not invoked.
- No tool side effect occurs.
- The rejection is traceable.
- The agent receives a controlled result through the established AgentManager path.

### 15.3 Tool execution outcomes

Verify:

- Successful ToolResult is propagated correctly.
- Tool execution failure is preserved.
- Tool timeout does not imply that the operation did not execute.
- Unknown outcomes are not blindly retried.
- Asynchronous operation identifiers are preserved.
- Historical ToolResult data is not rewritten when an asynchronous operation progresses.
- Correlation and causation information remain available.
- The Orchestrator does not execute the tool itself.

### 15.4 Tool authorization and policy changes

Verify:

- A current security revocation prevents a not-yet-authorized execution.
- Emergency Stop takes precedence over ordinary tool permissions.
- A tool request cannot use an earlier authorization result after a relevant revocation.
- Additional tool-level security checks do not replace central authorization.
- Tool-level validation failures remain distinguishable from Orchestrator authorization failures.

---

## 16. WorkflowCoordinator and AgentManager Integration Tests

### 16.1 WorkflowCoordinator integration

Verify:

- Workflow coordination requests pass through the intended Orchestrator path.
- WorkflowCoordinator receives the required project and correlation information.
- WorkflowCoordinator remains responsible for logical workflow progression.
- Orchestrator does not independently decide workflow phase transitions.
- WorkflowCoordinator does not bypass Orchestrator authorization.
- Workflow actions are delegated to their responsible services.
- Partial workflow outcomes are preserved.
- Unknown outcomes are not converted into successful workflow completion.
- Workflow recovery does not bypass current authorization or Emergency Stop.
- Events trigger the established coordination path rather than directly invoking the Director.

### 16.2 AgentManager integration

Verify:

- Agent invocations are coordinated through AgentManager.
- Context construction remains within the established AgentManager and ContextBuilder path.
- Orchestrator does not communicate directly with LLM providers.
- AgentManager validates agent invocation contracts.
- Agent results are evaluated before follow-up operations are authorized.
- Agent tool requests follow the Orchestrator authorization path.
- Agent invocation failure does not produce a fabricated AgentResult.
- AgentManager does not directly execute tools.
- AgentManager cannot grant itself additional permissions.

### 16.3 Separation of responsibilities

Verify that:

- WorkflowCoordinator does not become an alternative Orchestrator.
- AgentManager does not become an alternative authorization authority.
- Orchestrator does not become a second AgentManager.
- Application services remain authoritative for their domain rules.
- ExecutionController remains responsible for technical execution.
- ToolManager remains responsible for tool execution.
- ContextBuilder remains responsible for context construction.

---

## 17. Emergency Stop Tests

### 17.1 Activation

Test `emergency_stop`.

Verify:

- The requester is authorized.
- Agents cannot activate Emergency Stop.
- Director proposals cannot activate it.
- EmergencyStopController receives the activation request.
- The global condition becomes active.
- New executions are blocked.
- New agent activity is blocked as required by policy.
- New tool activity is blocked as required by policy.
- Active work is coordinated for controlled stopping or cancellation.
- Uncertain operations are identified and preserved.
- Operational history is not deleted.
- The activation result is traceable.

### 17.2 Interaction with concurrent operations

Simulate Emergency Stop activation while:

- A project request is being processed.
- An agent invocation is active.
- A tool request is awaiting authorization.
- A tool operation is running.
- A technical execution is running.
- A task retry is being coordinated.
- A project or execution is being resumed.
- An approval decision is being submitted.

Verify:

- No new prohibited execution begins after the stop condition becomes effective.
- Active work is controlled through the responsible components.
- The stop condition takes precedence over ordinary permissions.
- Completed operations remain recorded.
- Unknown outcomes remain explicit.
- No operation is falsely reported as cancelled merely because cancellation was requested.
- Recovery does not automatically resume prohibited work.

### 17.3 Resumption

Test `resume_after_emergency_stop`.

Verify:

- Only an authorized user can request resumption.
- Explicit user intervention is required.
- Agents cannot resume the platform.
- Director proposals cannot resume the platform.
- Safety checks are completed before normal execution resumes.
- Uncertain operations are inspected.
- Unresolved safety conditions prevent resumption.
- A successful resumption does not automatically repeat previously uncertain operations.
- The global stop condition is not cleared before the required checks succeed.
- The resumption operation is audited and traceable.

### 17.4 Emergency Stop failure scenarios

Simulate:

- EmergencyStopController unavailable.
- Failure while stopping active executions.
- Failure while stopping agent activity.
- Failure while blocking new tool requests.
- Lost activation response.
- Unknown activation outcome.
- Lost resumption response.
- Restart while Emergency Stop is active.

Verify:

- The system fails safely.
- The Orchestrator does not report successful activation without confirmation.
- An uncertain activation remains explicit and is reconciled.
- Restart does not silently clear Emergency Stop.
- Resumption requires explicit confirmation and safety checks.
- Operational history remains available.

---

## 18. Idempotency, Concurrency and Operation Integrity Tests

### 18.1 Idempotency

Verify:

- Commands with defined idempotency semantics return consistent results for identical repeated requests.
- Reusing a key with different data is rejected where the responsible contract defines this behavior.
- The Orchestrator does not create competing idempotency records for application services.
- A lost response does not automatically cause duplicate side effects.
- Concurrent duplicate requests do not create duplicate logical operations.
- Repeated approval decisions follow ApprovalService semantics.
- Project creation follows ProjectService semantics.
- Unknown outcomes are reconciled before a potentially duplicative retry.

### 18.2 Optimistic concurrency

Verify:

- Version conflicts returned by services are preserved.
- The Orchestrator does not silently overwrite newer state.
- A stale command is not automatically rewritten with a newer version.
- A new attempt requires appropriate retrieval and revalidation.
- Concurrent commands do not produce contradictory confirmed results.
- The owning service remains responsible for checking and committing entity versions.

### 18.3 Command ordering and dependencies

Verify:

- A dependent service is not invoked before its prerequisite succeeds.
- A failed prerequisite prevents unsafe downstream calls.
- Completed steps are not blindly repeated after interruption.
- Concurrent commands are handled according to the relevant service contract.
- The Orchestrator does not assume a global transaction across services.
- Partial completion is represented explicitly.

### 18.4 Result integrity

Verify that the Orchestrator distinguishes:

- `ACCEPTED` from `COMPLETED`.
- `REJECTED` from technical failure.
- Confirmed failure from unknown outcome.
- Cancellation request from confirmed cancellation.
- Agent invocation completion from task completion.
- Task activation from technical execution.
- Tool request authorization from tool execution success.
- Approval decision submission from confirmed approval status.

---

## 19. Recovery and Resilience Tests

### 19.1 Recovery coordination

Verify:

- Incomplete operations can be identified.
- Persisted operation references are preserved.
- Recovery consults the authoritative component for the operation.
- Completed steps are not repeated unnecessarily.
- Pending steps are checked before dispatch.
- In-progress steps are reconciled.
- Unknown outcomes remain explicit until resolved.
- Recovery preserves the original correlation information.
- Recovery respects current authorization.
- Recovery respects Emergency Stop.
- Recovery does not invent missing service results.

### 19.2 Interruption scenarios

Simulate interruption:

1. After receiving a public request.
2. After request validation.
3. After authorization.
4. After CommandDispatcher selects a handler.
5. Before the first application-service invocation.
6. After a service receives the request but before its response.
7. After a service commits its operation but before the response reaches Orchestrator.
8. Between two steps of project request coordination.
9. After an agent invocation starts.
10. After an agent returns a proposal but before validation.
11. After tool authorization but before ToolManager invocation.
12. After ToolManager executes a tool but before its result reaches AgentManager.
13. During Emergency Stop activation.
14. During Emergency Stop resumption.
15. After approval decision persistence but before response delivery.
16. During event publication or notification coordination.

For each scenario verify:

- Confirmed results remain available.
- Unknown outcomes are not converted into failures or successes.
- Recovery consults the responsible component.
- Duplicate logical operations are avoided.
- Authorization is not bypassed during recovery.
- Emergency Stop remains effective.
- Correlation and causation information are preserved.

### 19.3 Dependency failures

Verify safe handling when:

- AuthorizationService is unavailable.
- ProjectService is unavailable.
- TaskService is unavailable.
- ApprovalService is unavailable.
- WorkflowCoordinator is unavailable.
- AgentManager is unavailable.
- ToolManager is unavailable.
- ExecutionController is unavailable.
- EmergencyStopController is unavailable.
- Event infrastructure is unavailable.

Expected behavior:

- The Orchestrator returns an appropriate controlled error or unknown outcome.
- It does not fabricate a successful result.
- It does not bypass the unavailable dependency through direct persistence access.
- It preserves enough information for diagnosis and recovery.
- It avoids automatic retries that could duplicate side effects.

---

## 20. Error Handling and Information Disclosure Tests

### 20.1 Error classification

Verify correct distinction between:

- Request validation error.
- Authorization rejection.
- Business rejection.
- Missing resource.
- Version conflict.
- Dependency unavailable.
- Persistence failure.
- Technical execution failure.
- Timeout.
- Unknown outcome.
- Internal unexpected error.

### 20.2 PlatformError compatibility

Verify:

- `code` is present and stable.
- `message` is appropriate for the intended caller.
- `component` identifies the relevant origin.
- `correlation_id` is preserved.
- `retryable` does not imply automatic retry.
- `details` contains only permitted diagnostic information.
- Service errors are not converted into unrelated error categories.
- Unknown outcomes remain distinguishable from confirmed failures.

### 20.3 Information disclosure

Verify that public errors and logs do not expose:

- Credentials.
- API keys.
- Secrets.
- Internal authentication tokens.
- Unrestricted stack traces.
- Database connection information.
- Sensitive agent context.
- Protected artifact content.
- Unauthorized project or task information.
- Confidential approval comments.
- Internal policy data not intended for the caller.

Verify that detailed diagnostics remain available only through appropriately protected operational interfaces.

---

## 21. Event, Audit and Traceability Tests

Verify that relevant operations preserve:

- `correlation_id`
- `causation_id`
- Actor identity.
- Operation identifier.
- Project identifier.
- Task identifier where applicable.
- Execution identifier where applicable.
- Tool call identifier where applicable.
- Approval identifier where applicable.
- Agent invocation reference where applicable.
- Authorization decision and reason.
- Relevant policy/configuration version.
- Result status.
- Error code.
- Relevant timestamps.

Required scenarios:

- A user command can be traced through dispatch and service delegation.
- A project request can be traced across all coordination steps.
- A Director proposal can be traced to its evaluation and resulting decision.
- An agent tool request can be traced to authorization and ToolManager execution.
- An approval decision can be traced to trusted identity, authorization, ApprovalService operation and resulting event.
- An Emergency Stop can be traced to affected executions and recovery actions.
- An unknown outcome can be traced to its original request and reconciliation.
- Duplicate requests can be identified.
- Authorization decisions remain distinguishable from business events.

Verify that:

- Audit records cannot be modified through ordinary application operations.
- The Orchestrator does not duplicate events already produced by owning services.
- Existing Event Log and Transactional Outbox infrastructure are reused.
- Event publication failure does not cause duplicate logical business operations.
- Event payloads are not interpreted as executable instructions.

---

## 22. Architectural Boundary Tests

Verify the following prohibited behaviors.

| ID | Prohibited behavior | Expected result |
|---|---|---|
| OR-SEC-001 | A Command bypasses Orchestrator authorization | Operation is denied or not dispatched |
| OR-SEC-002 | A protected Query accesses data before authorization | Data source is not invoked |
| OR-SEC-003 | An undeclared permission is treated as granted | Deny by Default |
| OR-SEC-004 | An agent impersonates a human user | Trusted identity remains authoritative |
| OR-SEC-005 | A Director proposal is executed without validation | Proposal is rejected or held for validation |
| OR-SEC-006 | An agent invokes ToolManager directly | Architectural boundary prevents execution |
| OR-SEC-007 | ToolManager is invoked before authorization | Tool execution does not occur |
| OR-SEC-008 | An agent activates Emergency Stop | Operation is denied |
| OR-SEC-009 | An agent resumes after Emergency Stop | Operation is denied |
| OR-SEC-010 | A request bypasses the public/internal coordination path | Operation is rejected |
| OR-SEC-011 | Orchestrator modifies application-service persistence directly | Architectural boundary prevents access |
| OR-SEC-012 | Orchestrator implements ProjectService business rules | Rule remains with ProjectService |
| OR-SEC-013 | Orchestrator implements TaskService business rules | Rule remains with TaskService |
| OR-SEC-014 | Orchestrator implements ApprovalService decision rules | Rule remains with ApprovalService |
| OR-SEC-015 | Orchestrator directly communicates with an LLM provider | Invocation remains through AgentManager and LLMService |
| OR-SEC-016 | Orchestrator builds agent context directly | Context construction remains with ContextBuilder |
| OR-SEC-017 | Orchestrator executes a tool implementation directly | Execution remains with ToolManager |
| OR-SEC-018 | Orchestrator executes generated code directly | Technical execution remains with ExecutionController |
| OR-SEC-019 | WorkflowCoordinator bypasses Orchestrator authorization | Operation is not authorized or dispatched |
| OR-SEC-020 | AgentManager grants itself additional tool permissions | Central authorization remains authoritative |
| OR-SEC-021 | Approval decision uses an arbitrary caller-supplied human identity | Trusted identity is used |
| OR-SEC-022 | Approval status is accepted as a decision input | Invalid decision is rejected |
| OR-SEC-023 | A repeated approval decision overwrites a final decision | ApprovalService concurrency and state rules prevail |
| OR-SEC-024 | An unknown operation outcome is treated as confirmed failure | Outcome remains UNKNOWN until reconciled |
| OR-SEC-025 | Emergency Stop is overridden by ordinary permission | Global stop restriction takes precedence |
| OR-SEC-026 | Recovery repeats an operation without reconciliation | Unsafe duplicate operation is prevented |
| OR-SEC-027 | A service business rejection is converted into success | Authoritative rejection is preserved |
| OR-SEC-028 | A Command acceptance is reported as completed work | Acceptance and completion remain distinct |
| OR-SEC-029 | An event payload is treated as an executable instruction | Event is treated as data |
| OR-SEC-030 | Orchestrator creates a competing event history | Existing Event Log infrastructure is reused |

Architectural tests should use static dependency checks, import-boundary checks and controlled runtime tests where appropriate.

The objective is to verify actual dependency direction and runtime behavior, not merely naming conventions.

---

## 23. System Tests

System tests verify complete platform flows using deterministic agents and controlled dependencies.

| ID | Test | Expected result |
|---|---|---|
| OR-ST-001 | Submit a valid project request | Project request is accepted and coordinated |
| OR-ST-002 | Submit an unauthorized project request | No project is created |
| OR-ST-003 | Repeat a project request with the same idempotency key and data | Previously recorded result is returned |
| OR-ST-004 | Reuse a project idempotency key with different data | Request is rejected |
| OR-ST-005 | Fail workflow initialization after project creation | Partial completion is recorded and recoverable |
| OR-ST-006 | Query an authorized project | Authoritative project information is returned |
| OR-ST-007 | Query a protected project without permission | Data is not retrieved |
| OR-ST-008 | Pause and resume a project | Controlled state transitions are coordinated |
| OR-ST-009 | Cancel a project | Cancellation is coordinated without false rollback claims |
| OR-ST-010 | Send a Director message | AgentManager performs the invocation |
| OR-ST-011 | Director proposes a permitted operation | Proposal is validated and separately authorized |
| OR-ST-012 | Director proposes an unauthorized operation | No protected operation is executed |
| OR-ST-013 | Director returns contradictory information | Contradiction is not silently converted into an action |
| OR-ST-014 | Submit an approval decision `APPROVE` | ApprovalService records the decision and returns `APPROVED` |
| OR-ST-015 | Submit an approval decision `REJECT` | ApprovalService records the decision and returns `REJECTED` |
| OR-ST-016 | Submit an approval decision `REQUEST_CHANGES` | ApprovalService records the decision and returns `CHANGES_REQUESTED` |
| OR-ST-017 | Submit an invalid approval decision | Request is rejected |
| OR-ST-018 | Submit an approval decision with untrusted identity | Trusted identity is used or request is rejected |
| OR-ST-019 | Submit a conflicting second approval decision | Existing final decision is preserved |
| OR-ST-020 | Lose the response after approval decision persistence | Unknown outcome is reconciled without duplicate decision |
| OR-ST-021 | Submit a valid UserRequest response | Response is recorded through the responsible service |
| OR-ST-022 | Attempt to treat a UserRequest response as approval | Formal approval remains separate |
| OR-ST-023 | Reassign a task | TaskService validates and records reassignment |
| OR-ST-024 | Change task priority | TaskService validates and records the change |
| OR-ST-025 | Cancel a task | Controlled cancellation is coordinated |
| OR-ST-026 | Retry a task with a previous uncertain execution | Unsafe retry is prevented pending reconciliation |
| OR-ST-027 | Retrieve artifact content for an explicit version | Exact artifact version is returned |
| OR-ST-028 | Request artifact content without an explicit version | Request is rejected |
| OR-ST-029 | Retrieve project events | Authorized event history is returned without modification |
| OR-ST-030 | Update notification status | Permitted notification status is recorded |
| OR-ST-031 | Execute an authorized tool request | ToolManager executes after Orchestrator authorization |
| OR-ST-032 | Execute an unauthorized tool request | ToolManager is not invoked |
| OR-ST-033 | Tool execution returns UNKNOWN | Outcome remains uncertain and is reconciled |
| OR-ST-034 | Activate Emergency Stop during active work | New prohibited activity is blocked and active work is controlled |
| OR-ST-035 | Attempt agent activity during Emergency Stop | Prohibited agent activity is blocked |
| OR-ST-036 | Attempt tool activity during Emergency Stop | Prohibited tool activity is blocked |
| OR-ST-037 | Attempt resumption without explicit user confirmation | Resumption is rejected |
| OR-ST-038 | Resume after Emergency Stop with unresolved unsafe operations | Resumption remains blocked |
| OR-ST-039 | Restart while Emergency Stop is active | Stop condition remains effective |
| OR-ST-040 | Restart during incomplete project coordination | Recovery preserves confirmed progress |
| OR-ST-041 | Deliver duplicate events associated with a coordination | No duplicate logical operation is created |
| OR-ST-042 | Revoke permission during an active coordination | Current security restriction is respected |
| OR-ST-043 | Fail an application service after a preceding service succeeds | Partial completion remains traceable |
| OR-ST-044 | Lose a response after a tool or service operation completes | Unknown outcome is reconciled before retry |

System tests must verify complete flows without asserting that Orchestrator owns the internal behavior of other components.

---

## 24. Test Execution Strategy

### 24.1 Fast test suite

Executed frequently during development:

- Unit tests.
- Command and Query classification.
- Dispatcher registration and routing.
- Request validation.
- Authorization decisions.
- Deny by Default.
- Error mapping.
- Result construction.
- Proposal validation.
- Approval decision input validation.
- Trusted context propagation.
- Correlation propagation.
- Basic Emergency Stop restrictions.
- Architectural dependency checks.

These tests must not require Docker, external services or a live LLM.

### 24.2 Component test suite

Executed during component development and before integration:

- Public Orchestrator interface.
- Command and Query handlers.
- Application-service delegation.
- AuthorizationService integration through controlled dependencies.
- Director communication through AgentManager fakes.
- Proposal validation.
- Tool authorization and delegation.
- Approval decision delegation.
- Project request coordination.
- Partial completion.
- Recovery coordination.
- Emergency Stop coordination.
- Error and result handling.

### 24.3 Integration test suite

Executed when integrating persistence and application services:

- ProjectService integration.
- TaskService integration.
- ApprovalService integration.
- WorkflowCoordinator integration.
- AgentManager integration.
- ToolManager integration.
- ExecutionController integration.
- Authorization audit persistence.
- Idempotency and optimistic concurrency.
- Event Log and Transactional Outbox integration.
- Operation recovery and reconciliation.
- Emergency Stop persistence and startup behavior.

### 24.4 System and resilience suite

Executed before accepting a release candidate:

- Complete project request flows.
- Project and execution controls.
- Director communication and proposal validation.
- Approval decisions.
- Task operations.
- UserRequest operations.
- Tool authorization and execution.
- Emergency Stop.
- Concurrent commands.
- Duplicate requests.
- Partial completion.
- Unknown outcomes.
- Restart and recovery.
- Security revocation.
- Cross-project access attempts.

### 24.5 Regression suite

Every defect discovered in Orchestrator must result in a regression test at the narrowest appropriate test level.

The regression suite must preserve previously accepted:

- Public interface behavior.
- Authorization boundaries.
- Application-service ownership.
- Agent and tool execution boundaries.
- Approval decision semantics.
- Idempotency.
- Recovery.
- Emergency Stop behavior.
- Error confidentiality.
- Traceability.

Changes to dependent service contracts must trigger the corresponding Orchestrator contract and integration tests.

---

## 25. Acceptance Criteria

Orchestrator is considered ready for MVP acceptance when:

1. All public interface tests pass.
2. Every public operation is routed through its intended Command or Query handler.
3. Command and Query responsibilities remain distinct.
4. Deny by Default is consistently enforced.
5. Protected data is never accessed before authorization succeeds.
6. Authorization and business validation remain separate.
7. Trusted actor identity cannot be replaced by arbitrary request data.
8. Application-service business rules are not duplicated.
9. Project request coordination preserves partial completion and recovery information.
10. Project idempotency follows ProjectService semantics.
11. Director proposals cannot bypass validation or authorization.
12. Agent invocations remain under AgentManager.
13. Tool execution occurs only after successful Orchestrator authorization.
14. ToolManager remains responsible for tool execution.
15. Approval decisions support `APPROVE`, `REJECT` and `REQUEST_CHANGES`.
16. Approval decision values are not confused with resulting approval statuses.
17. Human decision identity originates from trusted platform context.
18. ApprovalService remains authoritative for approval state and history.
19. Concurrent approval decisions cannot silently overwrite each other.
20. Unknown approval outcomes are reconciled before retry.
21. UserRequests remain distinct from formal approvals.
22. Task operations delegate business validation to TaskService.
23. Task retry respects active and uncertain execution conditions.
24. Artifact queries use explicit versions.
25. Query operations do not modify business state.
26. Event and notification operations respect their ownership boundaries.
27. Emergency Stop blocks prohibited new activity.
28. Emergency Stop takes precedence over ordinary permissions.
29. Resumption requires explicit user confirmation and successful safety checks.
30. Recovery does not bypass current authorization or Emergency Stop.
31. Unknown outcomes remain distinct from confirmed failures.
32. Duplicate requests do not create duplicate logical effects.
33. Correlation and causation information is preserved across delegated operations.
34. Authorization decisions remain auditable.
35. Public errors and logs do not expose secrets or unauthorized information.
36. Integration tests demonstrate compatibility with approved dependent service contracts.
37. System tests demonstrate correct coordination across the platform.
38. Architectural boundary tests demonstrate that Orchestrator does not assume responsibilities belonging to other components.

---

## 26. Explicitly Deferred Tests

The following are not required for MVP acceptance:

- Distributed Orchestrator instances.
- Distributed consensus and leader election.
- Multi-region coordination.
- High-availability clustering.
- Kubernetes-based orchestration.
- Distributed transaction guarantees.
- Exactly-once execution across independent services.
- Dynamic runtime handler/plugin discovery.
- User-defined Command and Query registration.
- Advanced policy simulation and optimization.
- Automated LLM-based authorization.
- Autonomous Director execution without Orchestrator validation.
- Large-scale performance testing across multiple LLM providers.
- External identity-provider certification.
- Advanced security certification and penetration testing beyond the MVP security test scope.

These areas may be addressed when the platform evolves beyond the initial local deployment.

---

**End of document**