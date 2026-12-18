# AgentManager — Architecture Design

- **Project:** AI-Software-Development-Team
- **Document:** AgentManager Architecture Design
- **Version:** 0.2
- **Date:** 2026-12-18
- **Status:** Approved design baseline

## 1. Purpose

AgentManager coordinates the lifecycle of an agent execution. It controls the execution loop, iterations, limits, state transitions, persistence, cancellation, suspension, and result assembly.

AgentManager does not plan the platform's global work, authorize actions, execute tools, execute generated code, build agent context, or manage LLM provider internals. Those responsibilities remain with their owning components.

This document consolidates the previously approved AgentManager design with the decisions made during the 2026-12-17/18 design review. It supersedes version 0.1 while retaining compatible concepts and boundaries.

## 2. Architectural principles

1. **Control flow is outside the LLM.** AgentManager controls iterations and lifecycle transitions. An LLM response cannot extend limits, grant permissions, or take control of the workflow.
2. **Agents are specialized, stateless implementations.** An agent performs one unit of work per `Agent.execute()` invocation and uses only the capabilities exposed by `AgentRuntime`.
3. **Authority is explicit.** Orchestrator authorizes and coordinates actions; ToolManager executes authorized tools; ExecutionController handles isolated code/process execution.
4. **Single ownership of data.** Each component owns its state and repository. AgentManager stores its own execution state and references external records rather than duplicating them.
5. **Immutable execution inputs.** An execution uses a fixed snapshot of its agent definition, implementation, contracts, model selection, effective configuration, limits, policy references, and context reference. Current authorization and security revocations always take precedence.
6. **Uncertainty is not success or failure.** An operation with an unknown outcome is reconciled; it is never blindly repeated.
7. **Asynchronous lifecycle.** A caller receives an `execution_id` and can query, cancel, suspend, or resume the execution through the public API.

## 3. Scope and responsibilities

### 3.1 AgentManager owns

- Accepting and validating execution requests.
- Resolving the selected agent definition and implementation through AgentRegistry.
- Coordinating context construction through ContextBuilder.
- Fixing the execution snapshot.
- Creating and coordinating an `AgentRuntime` for the execution.
- Invoking `Agent.execute()` for each unit of work.
- Controlling iterations and counting LLM calls, actions, tool calls, invalid-response corrections, elapsed time, and output size.
- Validating agent results and structured LLM responses against versioned contracts.
- Submitting validated action proposals to Orchestrator.
- Tracking action outcomes returned through Orchestrator.
- Managing execution states, checkpoints, cancellation, suspension, and authorized resumption.
- Persisting execution-owned data and assembling partial/final results.
- Publishing lifecycle events through Transactional Outbox.
- Providing read-only execution diagnostics.

### 3.2 AgentManager does not own

- Global project planning, task dependency planning, or global scheduling.
- Authorization or policy decisions for actions.
- Tool execution.
- Generated-code execution, process isolation, or Docker lifecycle.
- LLM provider connections, provider retries, or provider-specific internals.
- Context construction or context persistence.
- Global platform lifecycle or global resource budgeting.
- Business-level locking or conflict resolution for projects, tasks, and artifacts.
- Automatic replay of operations with `UNKNOWN` outcomes.

## 4. Relationships with platform components

| Component | Responsibility and interaction |
|---|---|
| AgentRegistry | Maintains separate registries for AgentDefinition and versioned Agent implementations; resolves compatible versions. |
| ContextBuilder | Builds and owns the validated AgentContext. AgentManager stores the resulting context reference and snapshot metadata. |
| LLMService | Executes LLM requests and owns provider-level retries and technical request lifecycle. |
| Orchestrator | Authorizes and coordinates action proposals, dependencies, ordering, approval, and execution decisions. |
| ToolManager | Executes tools after authorization through Orchestrator. It does not authorize actions. |
| ExecutionController | Executes generated code and processes in isolated environments. |
| ResourceManager | Owns global budgets, reservations, availability, and resource reconciliation. |
| PlatformLifecycleManager | Coordinates platform startup, shutdown, and global recovery. |
| Event infrastructure | Provides Transactional Outbox and event delivery guarantees. |

AgentManager may coordinate with these components through direct calls when an immediate response is required and through events for asynchronous state changes. Events communicate facts; they never grant authority.

## 5. Agent definition, implementation, and runtime

### 5.1 AgentRegistry

AgentRegistry maintains two logically separate registries:

- **AgentDefinition:** declarative role, responsibilities, capabilities, configuration, and constraints.
- **Agent implementation:** executable implementation, identifier, version, and supported contract versions.

AgentRegistry validates compatibility between the selected definition and implementation. AgentManager fixes the resolved identifiers and versions in the execution snapshot. Registry updates do not alter active executions.

### 5.2 Agent contract

An agent is a specialized, stateless implementation exposing an asynchronous operation conceptually equivalent to:

`execute(task, context, runtime) -> AgentResult`

Each invocation performs one unit of work within an AgentManager-controlled iteration. AgentManager may invoke the same implementation repeatedly, passing the appropriate context and confirmed results from previous work.

The agent does not own the global iteration loop and cannot change execution limits or invoke platform tools directly.

### 5.3 AgentRuntime

AgentRuntime is a restricted capability interface associated with one execution. Its initial public operations are:

- `request_llm(...)`: submit an LLM request through LLMService.
- `propose_action(...)`: submit a structured action proposal for AgentManager validation.

`propose_action` does not execute a tool. AgentManager validates the proposal and forwards it to Orchestrator. Orchestrator makes authorization and coordination decisions; ToolManager executes authorized tools.

AgentRuntime does not expose provider credentials, direct ToolManager access, direct ExecutionController access, authorization bypasses, or methods to modify execution limits and policies. Each operation is bound to the execution identity and is subject to AgentManager accounting and validation.

## 6. Execution control flow

### 6.1 High-level flow

1. A caller invokes `execute_agent`.
2. AgentManager validates the request and obtains the agent definition and implementation from AgentRegistry.
3. AgentManager requests context construction from ContextBuilder.
4. AgentManager obtains required resources from ResourceManager.
5. AgentManager creates and persists the immutable execution snapshot and initial state.
6. ExecutionCoordinator starts an iteration and invokes `Agent.execute(task, context, runtime)`.
7. The agent uses `runtime.request_llm` and/or `runtime.propose_action`.
8. LLMService returns a structured, versioned LLMResponse. AgentManager accounts for calls and validates the response.
9. AgentManager validates action proposals and submits the complete proposal set to Orchestrator.
10. Orchestrator authorizes, rejects, orders, schedules, or requests approval for proposals. ToolManager executes authorized tools; ExecutionController is used for isolated code/process execution when appropriate.
11. AgentManager records individual outcomes and confirmed results.
12. ExecutionCoordinator decides whether to begin another iteration, wait, suspend, or finish.
13. ExecutionResultAssembler builds partial or final results. State changes and events are persisted consistently.

### 6.2 LLM response types

`LLMResponse` uses an explicit, versioned discriminator. The initial types are:

- `FINAL_RESPONSE`: a candidate final response for the agent's unit of work.
- `ACTION_PROPOSAL`: one or more structured action proposals.
- `CONTINUE`: more reasoning or another step is required.
- `ERROR`: the LLM interaction returned an error representation.

The discriminator is never inferred from free-form text. Schema, required fields, version, and allowed values are validated. Technical LLM failures are distinguished from malformed or contract-invalid responses. A response cannot modify authorization, configuration, or limits.

`LLMResponse`, `AgentResult`, and `AgentExecutionResult` represent three different levels and must not be conflated.

### 6.3 Action outcomes

Each action proposal has an individual outcome:

- `COMPLETED`
- `REJECTED`
- `FAILED`
- `WAITING_APPROVAL`
- `NOT_EXECUTED`
- `UNKNOWN`

Partial success is supported. A rejected or failed proposal does not automatically fail the whole execution; AgentManager evaluates whether the agent can continue under the applicable policy. `WAITING_APPROVAL` suspends reasoning: no new LLM calls or substitute actions are started until Orchestrator supplies the approval decision. `UNKNOWN` requires reconciliation and is never automatically replayed.

## 7. Execution limits

The platform provides defaults and maximum permitted values. An execution may use more restrictive values or permitted overrides within platform maxima. Neither the agent nor the LLM may increase them.

| Limit | Meaning |
|---|---|
| `max_iterations` | Maximum AgentManager-controlled iterations. |
| `max_llm_calls` | Maximum LLM requests attributed to the execution. |
| `max_actions` | Maximum action proposals processed/accepted for processing under the execution policy. |
| `max_execution_time` | Maximum elapsed execution duration. |
| `max_tool_calls` | Maximum concrete tool-call requests. |
| `max_invalid_response_corrections` | Maximum corrective attempts for contract-invalid responses. |
| `max_output_size` | Maximum permitted output size. |

`max_actions` and `max_tool_calls` are distinct: a proposal need not become a tool call. Counters and precise counting points must be defined in the interface specification.

If a limit is reached and the agent has already completed successfully, the execution may finish as `COMPLETED`. If further work is required, it finishes as `LIMIT_REACHED` and retains available partial results.

## 8. State model

### 8.1 Execution states

- `REQUESTED`
- `INITIALIZING`
- `BUILDING_CONTEXT`
- `RUNNING`
- `WAITING_APPROVAL`
- `WAITING_RESOURCE`
- `SUSPENDED`
- `COMPLETED`
- `FAILED`
- `LIMIT_REACHED`
- `CANCELLED`
- `UNKNOWN`

Terminal states: `COMPLETED`, `FAILED`, `LIMIT_REACHED`, `CANCELLED`. `UNKNOWN` requires reconciliation and is not treated as a safely completed terminal outcome. `WAITING_APPROVAL` prohibits further LLM reasoning. `WAITING_RESOURCE` may resume when ResourceManager confirms availability. `SUSPENDED` is non-terminal.

### 8.2 Invocation result versus execution state

`AgentResult` describes one `Agent.execute()` invocation. Its existing status vocabulary is preserved:

- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

`AgentExecutionStatus` describes the complete AgentManager execution. A successful AgentResult does not imply that the overall execution is complete; further iterations may be required. AgentManager alone determines the global execution status.

### 8.3 State consistency

State transitions are validated and persisted with optimistic versioning using `execution_version`. Invalid or stale transitions are rejected. A state change and its corresponding event are committed through the Transactional Outbox pattern.

## 9. Snapshot, context, and persistence

### 9.1 AgentExecutionSnapshot

The immutable snapshot contains, at minimum:

- AgentDefinition identifier and version.
- Agent implementation identifier and version.
- Required contract versions.
- Selected model and relevant capability information.
- Effective agent/execution configuration.
- Effective execution limits.
- Policy references and versions.
- Context identifier and version from ContextBuilder.
- Relevant timestamps and snapshot identity.

The snapshot supports reproducibility but does not freeze authorization. Current permissions and security revocations always apply.

### 9.2 AgentExecutionRepository

AgentManager owns `AgentExecutionRepository`, an abstraction for execution-owned persistence. SQLite is the initial implementation, not a dependency of the domain or application contracts.

Persist execution identity and state, `execution_version`, snapshot references/data, iteration records, confirmed checkpoints, invocation results, consumed counters, suspension/cancellation requests, error metadata, references to external operation records, and timestamps.

AgentManager does not duplicate ContextBuilder contexts, LLMService request records, Orchestrator authorization/operation records, or ToolManager execution records. It stores identifiers and references needed to query the owning component.

## 10. Checkpoints and recovery

### 10.1 Checkpoint points

Persist explicit, versioned checkpoints at relevant boundaries:

1. Execution initialization: initial state and snapshot.
2. Iteration start: iteration identity and state.
3. Agent invocation completion: AgentResult.
4. Action submission: proposal identifiers and correlation references.
5. Action outcome receipt: individual confirmed outcomes.
6. Execution completion: final result and terminal state.

Checkpoints store structured metadata and references, not indiscriminate full LLM conversations.

### 10.2 Recovery authority

- PlatformLifecycleManager detects incomplete executions during platform recovery.
- Orchestrator decides whether an execution should be resumed, reinvoked, left waiting, or sent for intervention.
- AgentManager executes only the authorized recovery decision.
- ExecutionRecoveryService inspects local persisted state, validates checkpoints and preconditions, identifies uncertainty, and prepares evidence. It does not decide global recovery.

Automatic resumption is allowed only for confirmed checkpoints whose preconditions remain valid and when authorized by the platform recovery decision. `UNKNOWN` operations require reconciliation. Pending approvals remain waiting until Orchestrator resolves them.

## 11. Cancellation, suspension, and resumption

### 11.1 Cancellation

`cancel_execution` records an idempotent cancellation request, prevents new iterations and proposals, requests cancellation from LLMService and Orchestrator for pending operations, waits for confirmations where possible, reconciles uncertain outcomes, and releases execution reservations. `CANCELLED` is assigned only when the execution state is consistent. Otherwise, the execution remains/reports `UNKNOWN` pending reconciliation. Completed actions are not automatically rolled back.

### 11.2 Suspension and resumption

Suspension stops new iterations and proposals and persists a safe checkpoint. In-flight operations must reach a known state or be reconciled. `SUSPENDED` is non-terminal.

Resumption is allowed only when the blocking condition is resolved, required resources and preconditions are available, and the applicable authority has approved continuation. A `WAITING_APPROVAL` execution resumes only after the decision is received from Orchestrator. Terminal executions cannot be resumed.

## 12. Concurrency and resources

Each execution has its own `execution_id`, context reference, snapshot, counters, and state. Multiple executions of the same agent are allowed subject to ResourceManager limits.

Optimistic concurrency uses `execution_version`. ResourceManager owns global budgets, availability, reservations, expiry, and reservation reconciliation. Reservations are associated with `execution_id`, acquired for required phases, and released when no longer needed. Resources not required during a prolonged approval wait are released; no permanent reservation is held solely because approval is pending.

AgentManager does not implement global business locks. Components owning projects, tasks, and artifacts detect and resolve their own conflicts.

## 13. Errors and retry policy

### 13.1 Error categories

- `CONFIGURATION_ERROR`
- `CONTEXT_ERROR`
- `LLM_ERROR`
- `INVALID_RESPONSE`
- `ORCHESTRATION_ERROR`
- `EXECUTION_ERROR`
- `RESOURCE_ERROR`
- `INTERNAL_ERROR`

Errors identify category, originating component, controlled technical details, and recovery classification without exposing secrets or unnecessary sensitive content.

An **operation error** affects an individual operation; the overall execution may continue. An **execution error** prevents the overall execution from continuing and may result in `FAILED`, unless `UNKNOWN`, `LIMIT_REACHED`, or another more accurate status applies. AgentManager does not repair errors owned by other components.

### 13.2 Retry ownership

- Technical retries belong to the component performing the operation, such as LLMService or ContextBuilder.
- A new reasoning iteration belongs to AgentManager and is not equivalent to repeating a previous action.
- Re-execution of an action is governed by Orchestrator and the owning application service, including idempotency and reconciliation.
- `UNKNOWN` outcomes are never automatically retried.
- Invalid-response corrections are bounded by `max_invalid_response_corrections`.
- All retries and new iterations remain subject to execution time, call, action, and resource limits.

## 14. Security and isolation

Each execution is isolated by `execution_id`. One execution cannot access another execution's private context, results, or resources. Operations retain the originating identity and authorization context. Permissions are checked at action time; revocations prevent subsequent operations that rely on revoked permissions. AgentManager uses central authorization mechanisms and does not implement a duplicate authorization system.

Prompts, complete private model messages, credentials, and secrets are excluded from ordinary events and logs. `execution_id` and `correlation_id` support traceability. AgentManager's logical isolation does not replace ExecutionController's process/container isolation.

## 15. Events and observability

Use direct calls where an immediate result is required and asynchronous events for lifecycle facts. Publish through Transactional Outbox after the associated state change is persisted. Consumers must be idempotent. Events include `execution_id`, `correlation_id`, event identity, schema version, and relevant state/version metadata. They must not contain full prompts, complete LLM messages, secrets, or unnecessary sensitive data.

Initial event catalogue:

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

`AgentExecutionDiagnosticService` is read-only. It exposes status, iteration history, LLM call metadata, action outcomes, consumed limits/resources, errors, pending approvals, checkpoints, snapshot metadata, and timing. It cannot mutate state, cancel, retry, resume, or execute actions.

## 16. Public API

The initial asynchronous public API is:

- `execute_agent`
- `get_execution`
- `get_execution_status`
- `get_execution_result`
- `cancel_execution`
- `suspend_execution`
- `resume_execution`

`execute_agent` returns an `execution_id` without waiting for the full execution. Query operations are read-only. Control operations validate state and are idempotent where applicable. Terminal executions cannot be resumed. Approval resolution is received through Orchestrator, not by bypassing it through AgentManager's public API.

## 17. Internal organization

AgentManager is the public facade. Its initial internal components are:

- **ExecutionCoordinator:** coordinates the execution loop, invocations, iterations, and interactions with external components.
- **ExecutionStateManager:** validates and manages state transitions and optimistic versions.
- **ExecutionRecoveryService:** inspects local state and coordinates authorized local recovery.
- **ExecutionResultAssembler:** assembles partial and final structured results without another LLM call.
- **AgentExecutionRepository:** persists and retrieves AgentManager-owned execution data.
- **AgentExecutionDiagnosticService:** provides read-only diagnostics.

Do not introduce additional internal components without a demonstrated need. Dependencies should be expressed through interfaces to support independent testing and implementation substitution.

## 18. AgentExecutionResult

`AgentExecutionResult` is immutable once the execution reaches a final result. It contains:

- `execution_id`
- `status`
- `final_response`, when available
- `partial_results`
- structured `execution_summary`
- iteration count
- LLM call summary
- action summary
- errors
- configuration/snapshot reference
- `context_id`
- lifecycle timestamps

Partial results may be queried during an active execution but are not represented as a final result until execution completion. ExecutionResultAssembler builds the summary from persisted structured data; it does not invoke an LLM.

## 19. Platform lifecycle integration

PlatformLifecycleManager coordinates global startup, shutdown, and recovery. During shutdown, AgentManager stops accepting new executions, handles active executions according to the shutdown policy, persists confirmed checkpoints, releases eligible reservations, and reports when it reaches a safe state. During startup/recovery, it restores local execution state and awaits authorized recovery decisions. It does not independently resume incomplete executions.

## 20. Contract versioning and compatibility

Public contracts are explicitly versioned. Agent implementations declare supported contract versions. AgentRegistry validates definition/implementation compatibility; AgentManager validates required versions before execution. Active executions retain the versions fixed in their snapshot. Breaking changes require a new major contract version. Deprecated versions are marked `DEPRECATED` and are not selected for new executions under the applicable policy; they are not automatically deleted.

This applies at minimum to Agent, AgentRuntime, AgentResult, LLMResponse, AgentExecutionResult, and public API request/response contracts.

## 21. Decisions retained from version 0.1

The following previously approved concepts remain valid: AgentDefinition is separate from implementation; AgentRegistry maintains both; AgentRuntime mediates agent capabilities; Orchestrator authorizes actions; ToolManager executes tools; ExecutionController handles generated code and isolated processes; AgentManager does not own global recovery decisions; PlatformLifecycleManager coordinates platform lifecycle; execution limits, concurrency, cancellation, timeouts, and structured results are enforced; and AgentManager remains separate from global project planning.

## 22. Out of scope for this baseline

The following are not specified as implementation choices by this document: a distributed multi-node execution engine, a dynamic plugin system for agents, automatic replay of uncertain operations, a global business-lock manager, or a particular database beyond the initial SQLite implementation behind the repository abstraction.
