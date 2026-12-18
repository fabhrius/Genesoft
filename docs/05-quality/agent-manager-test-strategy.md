# AgentManager — Test Strategy

- **Project:** AI-Software-Development-Team
- **Document:** AgentManager Test Strategy
- **Version:** 0.1
- **Date:** 2026-12-18
- **Status:** Approved test baseline

## 1. Purpose

Define a deterministic test strategy for AgentManager and its contracts. Tests must demonstrate correct lifecycle control, iteration limits, component boundaries, persistence, concurrency, security, recovery, and failure handling.

The strategy validates the architecture: AgentManager controls agent execution but does not assume the responsibilities of AgentRegistry, ContextBuilder, LLMService, Orchestrator, ToolManager, ExecutionController, ResourceManager, or PlatformLifecycleManager.

## 2. Testing principles

1. Prefer deterministic automated tests with fakes, stubs, and controlled fault injection.
2. Do not depend on live LLM providers for ordinary unit, contract, or integration tests.
3. Test both successful flows and failure/uncertainty paths.
4. Verify observable state transitions, persisted records, emitted events, and component calls.
5. Assert negative boundaries: operations that must not occur are as important as successful operations.
6. Use contract tests to ensure independently developed components remain compatible.
7. Test idempotency, concurrency, and restart behavior explicitly.
8. Never use real credentials or production data in tests.

## 3. Test levels

### 3.1 Unit tests

Test each internal component in isolation:
- ExecutionCoordinator iteration decisions and orchestration.
- ExecutionStateManager valid/invalid transitions and optimistic version checks.
- ExecutionRecoveryService checkpoint inspection and precondition evaluation.
- ExecutionResultAssembler partial/final result construction.
- AgentExecutionRepository behavior through its abstraction.
- AgentExecutionDiagnosticService read-only behavior.
- Limit accounting and error classification.

### 3.2 Contract tests

Validate:
- Agent implementation conforms to `execute(task, context, runtime) -> AgentResult`.
- AgentRuntime exposes only `request_llm` and `propose_action` capabilities.
- LLMRequest and LLMResponse schemas and explicit discriminators.
- AgentResult status and required fields.
- AgentExecutionResult schema and immutability.
- Action proposal/outcome schemas.
- Public API request/response contracts.
- Event schemas, versions, and required correlation fields.
- Version compatibility and deprecation behavior.

### 3.3 Integration tests

Use controlled component doubles or test implementations to verify integration with:
- AgentRegistry (definition and implementation resolution).
- ContextBuilder (context construction and reference ownership).
- LLMService (request routing and technical error handling).
- Orchestrator (proposal submission, authorization decisions, approval, and outcomes).
- ToolManager (execution only after Orchestrator authorization).
- ExecutionController (isolated generated-code/process execution).
- ResourceManager (reservation, release, capacity, and reconciliation).
- PlatformLifecycleManager (startup, shutdown, and recovery coordination).
- Transactional Outbox and event consumers.

### 3.4 Persistence tests

Verify SQLite implementation behind AgentExecutionRepository:
- creation and retrieval;
- atomic state/checkpoint persistence;
- optimistic `execution_version` updates;
- concurrent stale-write rejection;
- restart reconstruction;
- partial and final result persistence;
- snapshot immutability;
- no duplication of records owned by other components.

### 3.5 Concurrency tests

Verify:
- multiple independent executions run concurrently;
- multiple executions of the same agent are isolated;
- execution state updates use optimistic versioning;
- stale transitions are rejected;
- global capacity is enforced by ResourceManager;
- business conflicts are delegated to owning components;
- one execution cannot read or mutate another execution's private state.

### 3.6 Resilience and lifecycle tests

Exercise:
- process restart at every checkpoint boundary;
- unavailable or failing external components;
- cancellation during in-flight LLM/action operations;
- suspension and resumption;
- pending approvals;
- unknown outcomes and reconciliation;
- resource exhaustion and reservation expiry;
- shutdown while executions are active;
- duplicate event delivery and idempotent consumers.

## 4. Core functional scenarios

### 4.1 Normal execution

- Valid request resolves compatible definition and implementation.
- ContextBuilder returns a valid context.
- Snapshot is persisted.
- AgentManager invokes the agent.
- LLM requests pass through LLMService.
- Action proposals pass through AgentManager to Orchestrator.
- ToolManager executes only authorized tools.
- AgentManager continues or completes based on structured results.
- Final result is immutable and persisted.

### 4.2 Iteration control

- One invocation completes but another iteration is required.
- A new iteration receives the appropriate updated context/results.
- AgentManager, not the LLM, decides whether another iteration starts.
- Agent cannot increase iteration, LLM, action, tool, time, correction, or output limits.
- A successful final unit of work at a configured limit can still finish as `COMPLETED`.
- Work requiring additional iterations after a limit finishes as `LIMIT_REACHED` with partial results.

### 4.3 Structured LLM responses

Test each discriminator: `FINAL_RESPONSE`, `ACTION_PROPOSAL`, `CONTINUE`, `ERROR`.

Also test:
- missing discriminator;
- unknown discriminator;
- unsupported schema version;
- malformed payload;
- technically failed LLM request;
- response attempting to alter limits or permissions;
- action payload containing invalid or disallowed fields.

No test may rely on parsing free-form text to infer response type.

### 4.4 Action authorization and execution boundaries

- Agent submits a valid proposal; AgentManager validates and submits it to Orchestrator.
- Orchestrator rejects a proposal; ToolManager is not invoked.
- Orchestrator authorizes a proposal; ToolManager executes it.
- Agent cannot call ToolManager directly.
- AgentManager does not make authorization decisions.
- ExecutionController is used for generated-code execution, not AgentManager itself.
- One failed/rejected proposal does not automatically fail the overall execution.
- Multiple proposals support individual outcomes and partial success.

### 4.5 Approval handling

- Orchestrator marks a proposal `WAITING_APPROVAL`.
- AgentManager enters `WAITING_APPROVAL`.
- No additional LLM calls or substitute action proposals occur while waiting.
- Approval resolution is received from Orchestrator.
- Rejection follows the applicable policy; continuation is permitted only when policy allows it.
- No approval can be bypassed through `resume_execution`.

## 5. Limits and accounting tests

For each configured limit, test:
- below limit;
- exactly at limit;
- attempted operation beyond limit;
- platform maximum enforcement;
- disallowed execution override;
- agent/LLM attempt to increase limit;
- deterministic counter persistence and recovery.

Specifically verify that `max_actions` and `max_tool_calls` are separate counters. Define and test the counting point for rejected proposals consistently. Verify elapsed time and output size enforcement.

## 6. State machine tests

Test every permitted transition and representative prohibited transitions for:
`REQUESTED`, `INITIALIZING`, `BUILDING_CONTEXT`, `RUNNING`, `WAITING_APPROVAL`, `WAITING_RESOURCE`, `SUSPENDED`, `COMPLETED`, `FAILED`, `LIMIT_REACHED`, `CANCELLED`, and `UNKNOWN`.

Verify:
- terminal states cannot be resumed;
- `WAITING_APPROVAL` blocks reasoning;
- `WAITING_RESOURCE` resumes only after resource availability;
- `SUSPENDED` is non-terminal;
- `UNKNOWN` requires reconciliation;
- `CANCELLED` is assigned only after consistent cancellation;
- AgentResult status does not directly determine AgentExecutionStatus.

## 7. Cancellation, suspension, and recovery tests

### 7.1 Cancellation

- Cancellation prevents new iterations and proposals.
- Pending LLM and Orchestrator operations receive cancellation requests.
- Completed actions are not rolled back automatically.
- Reservations are released when safe.
- Confirmed consistent cancellation yields `CANCELLED`.
- Uncertain cancellation yields `UNKNOWN` pending reconciliation.
- Repeated cancellation requests are idempotent.

### 7.2 Suspension and resumption

- Suspension stops new iterations and proposals.
- Safe checkpoint is persisted.
- In-flight work is confirmed or reconciled.
- Resumption is rejected when preconditions remain unresolved.
- Terminal executions cannot resume.
- Pending approval remains blocked until Orchestrator resolves it.

### 7.3 Recovery and restart

- PlatformLifecycleManager detects incomplete executions.
- Orchestrator supplies the recovery decision.
- ExecutionRecoveryService prepares local evidence and validates checkpoints.
- Only authorized, confirmed checkpoints may resume.
- `UNKNOWN` actions are reconciled and never blindly replayed.
- A pending approval remains pending.
- Recovery does not duplicate external records owned by other components.

## 8. Error and retry tests

Verify all categories:
- `CONFIGURATION_ERROR`
- `CONTEXT_ERROR`
- `LLM_ERROR`
- `INVALID_RESPONSE`
- `ORCHESTRATION_ERROR`
- `EXECUTION_ERROR`
- `RESOURCE_ERROR`
- `INTERNAL_ERROR`

Test operation errors that permit continued execution separately from execution errors that terminate it.

Verify retry ownership:
- LLMService controls technical LLM retries.
- ContextBuilder controls its own technical retries.
- AgentManager controls new iterations, not provider retries.
- Orchestrator and owning application services govern action re-execution and idempotency.
- `UNKNOWN` is never automatically retried.
- Invalid-response corrections obey their independent limit.
- No retry loop can exceed global execution limits.

## 9. Snapshot, security, and privacy tests

- Snapshot records exact definition, implementation, model, contract, configuration, limits, policy references, and context version.
- Runtime configuration changes do not mutate an active snapshot.
- Revoked permissions are enforced on subsequent actions.
- Snapshot data cannot preserve revoked privileges.
- One execution cannot access another execution's context or results.
- Identity and authorization context are retained for each operation.
- Events and ordinary logs do not contain full prompts, complete private model messages, credentials, or secrets.
- Correlation identifiers connect relevant records without exposing private content.

## 10. ResourceManager tests

- Reservations are associated with `execution_id`.
- Capacity exhaustion results in `WAITING_RESOURCE` where appropriate.
- Reservations expire and are reconciled.
- Resources not needed during approval waits are released.
- Cancellation releases eligible reservations.
- AgentManager does not manage LLMService internal connections or ExecutionController internal process resources.
- Global budgets are enforced by ResourceManager, not duplicated in AgentManager.

## 11. Event and observability tests

Verify all initial event types:
- `AGENT_EXECUTION_REQUESTED`
- `AGENT_EXECUTION_STARTED`
- `AGENT_ITERATION_STARTED`
- `AGENT_ITERATION_COMPLETED`
- `AGENT_ACTIONS_SUBMITTED`
- `AGENT_ACTIONS_COMPLETED`
- `AGENT_APPROVAL_REQUIRED`
- `AGENT_EXECUTION_SUSPENDED`
- `AGENT_EXECUTION_RESUMED`
- `AGENT_EXECUTION_COMPLETED`
- `AGENT_EXECUTION_FAILED`
- `AGENT_EXECUTION_CANCELLED`
- `AGENT_EXECUTION_UNKNOWN`
- `AGENT_EXECUTION_LIMIT_REACHED`

Verify state persistence and Outbox event creation are atomic; duplicate delivery is safe; event consumers are idempotent; event payloads include execution/correlation identity and schema version; events never grant authority or contain secrets.

Verify AgentExecutionDiagnosticService is read-only and cannot mutate, cancel, resume, retry, authorize, or execute actions.

## 12. Platform lifecycle tests

- AgentManager stops accepting new executions during shutdown.
- Active work follows the configured graceful shutdown policy.
- Confirmed checkpoints persist before shutdown completion.
- Eligible reservations are released.
- Startup restores AgentManager-owned state.
- AgentManager waits for PlatformLifecycleManager/Orchestrator recovery decisions and does not independently resume work.

## 13. Test doubles and fixtures

Use deterministic doubles for:
- AgentRegistry;
- Agent implementations;
- ContextBuilder;
- LLMService;
- Orchestrator;
- ToolManager;
- ExecutionController;
- ResourceManager;
- event publisher/Outbox;
- clock and time budget;
- AgentExecutionRepository.

Doubles should support scripted success, rejection, delay, timeout, duplicate response, malformed response, component unavailability, and unknown outcome. Use a controllable clock for elapsed-time tests rather than relying on slow wall-clock tests.

## 14. Quality gates

A release candidate should satisfy:
1. All unit and contract tests pass.
2. All component-boundary tests pass, including negative assertions.
3. State transition and limit accounting tests pass.
4. Persistence, restart, and concurrency tests pass.
5. Cancellation, approval, and UNKNOWN reconciliation tests pass.
6. Security and privacy tests pass.
7. Outbox/event idempotency tests pass.
8. No test requires a live paid LLM provider.
9. Any intentionally deferred scenario is documented with rationale and risk.

## 15. Traceability

Test cases should reference the relevant architecture/interface requirement and decision. When a contract changes, update its contract tests and affected integration tests in the same change. This strategy is the baseline; detailed test identifiers and implementation-specific fixtures may be added during implementation without changing the approved responsibility boundaries.
