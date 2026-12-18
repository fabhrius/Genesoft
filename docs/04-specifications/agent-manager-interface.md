# AgentManager — Interface Specification

- **Project:** AI-Software-Development-Team
- **Document:** AgentManager Interface Specification
- **Version:** 0.2
- **Date:** 2026-12-18
- **Status:** Approved design baseline

## 1. Purpose and conventions

This document specifies the initial contracts and interface responsibilities for AgentManager. It consolidates the existing `agent-manager-interface.md` (version 0.1) with the approved architecture decisions. It retains the singular filename to avoid creating a duplicate specification.

The signatures below are language-neutral conceptual contracts. Exact Python typing, serialization format, transport, and persistence schema are implementation decisions unless explicitly constrained here.

All public contracts are versioned. Identifiers such as `execution_id`, `agent_id`, `context_id`, `correlation_id`, and operation identifiers are opaque identifiers. Timestamps use a consistent timezone-aware representation.

## 2. Public AgentManager API

### 2.1 `execute_agent`

Accepts an execution request, validates it, and asynchronously creates an execution.

Conceptual input:
- `agent_id`
- `task`
- caller/tenant/project context as required by platform security contracts
- optional permitted execution configuration overrides
- `correlation_id`
- request/contract version

Conceptual output:
- `execution_id`
- accepted/requested status
- creation timestamp
- effective request reference

The operation does not wait for the agent's complete work. It rejects invalid requests, incompatible contracts, or disallowed limit overrides before execution proceeds.

### 2.2 Query operations

- `get_execution(execution_id)`: returns execution metadata and current state.
- `get_execution_status(execution_id)`: returns status and `execution_version`.
- `get_execution_result(execution_id)`: returns available partial result while active, or final immutable result when complete.

These operations are read-only. Access is subject to platform authorization and execution ownership/visibility rules.

### 2.3 Control operations

- `cancel_execution(execution_id, request_metadata)`: records an idempotent cancellation request.
- `suspend_execution(execution_id, reason, request_metadata)`: requests controlled suspension.
- `resume_execution(execution_id, request_metadata)`: requests resumption only when the execution is non-terminal, its blocking condition is resolved, preconditions hold, and required authority has approved continuation.

Approval decisions are delivered by Orchestrator. Callers cannot use `resume_execution` to bypass a pending approval.

## 3. Agent contract

An agent implementation is stateless and exposes an asynchronous operation conceptually equivalent to:

`execute(task, context, runtime) -> AgentResult`

One invocation represents one unit of work within one AgentManager-controlled iteration. AgentManager may invoke the same implementation again using updated, validated context and confirmed results.

The agent:
- Performs role-specific reasoning and work.
- Uses only AgentRuntime capabilities.
- Returns a structured AgentResult.
- Does not own the execution loop or global workflow.
- Cannot change limits, permissions, selected model, or execution policy.
- Cannot access ToolManager, ExecutionController, provider credentials, or repositories directly unless a separately approved contract explicitly grants a narrowly scoped capability.

## 4. AgentRuntime contract

AgentRuntime is execution-scoped and exposes only controlled capabilities.

### 4.1 `request_llm`

Conceptual responsibility:
- Accept a versioned LLM request from the agent.
- Associate it with `execution_id`, iteration identity, and correlation metadata.
- Route it through LLMService.
- Enforce request schema and permitted model/capability constraints.
- Account for the LLM call against execution limits.
- Return a structured LLMResponse or a typed technical failure.

AgentRuntime does not connect to a provider directly and does not own provider-level retry policy. LLMService owns the technical request lifecycle and retries.

### 4.2 `propose_action`

Conceptual responsibility:
- Accept a structured action proposal from the agent.
- Associate it with execution and iteration identifiers.
- Return a proposal acknowledgement/reference, not a tool execution result.
- Allow AgentManager to validate schema, limits, policy constraints, and execution state before forwarding the proposal set to Orchestrator.

The operation never executes a tool. Orchestrator decides authorization, approval, dependency, ordering, and coordination. ToolManager executes authorized tools.

### 4.3 AgentRuntime restrictions

AgentRuntime does not expose:
- direct provider or credential access;
- direct ToolManager or ExecutionController invocation;
- authorization decisions or permission escalation;
- limit/configuration mutation;
- access to another execution's private data;
- arbitrary repository access.

Calls are rejected when the execution is not in a state that permits the operation, including waiting for approval, suspended, cancelling, or terminal states.

## 5. AgentResult

AgentResult represents the result of one `Agent.execute()` invocation, not the whole execution.

Required conceptual fields:
- contract version
- invocation identifier
- status
- optional structured output
- optional action proposal references
- optional continuation indication
- errors/diagnostics metadata
- start and completion timestamps

Status vocabulary retained from the previous interface:
- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

A `SUCCESS` result means the invocation completed successfully; it does not imply AgentManager's overall execution is complete.

## 6. LLMRequest and LLMResponse

### 6.1 LLMRequest

A versioned request contains the information required by LLMService, such as:
- request identifier and contract version;
- model selection reference or permitted model constraint;
- structured messages/input reference;
- response format/schema reference;
- bounded generation parameters permitted by the execution configuration;
- execution, iteration, and correlation identifiers.

Secrets and provider credentials are not part of the agent-facing request contract.

### 6.2 LLMResponse

A versioned response has an explicit discriminator:

- `FINAL_RESPONSE`
- `ACTION_PROPOSAL`
- `CONTINUE`
- `ERROR`

The response includes request correlation, contract version, and the payload appropriate to its discriminator. The discriminator is not inferred from free-form text. Invalid schemas are classified as `INVALID_RESPONSE`; technical provider/request failures are classified as `LLM_ERROR` or the appropriate typed technical error.

`ACTION_PROPOSAL` contains structured proposal data. It does not authorize or execute the proposed action.

## 7. Action proposal and outcome contracts

Each proposal has a stable proposal identifier, execution and iteration references, action type/name, versioned arguments/schema, and correlation metadata. Sensitive values must be referenced securely rather than copied into events or ordinary logs.

Each proposal outcome is one of:
- `COMPLETED`
- `REJECTED`
- `FAILED`
- `WAITING_APPROVAL`
- `NOT_EXECUTED`
- `UNKNOWN`

Outcome records should include the proposal identifier, owning operation reference where available, status, controlled error metadata, and timestamps.

Rules:
- Partial success is supported.
- A rejected or failed proposal does not automatically fail the entire execution.
- `WAITING_APPROVAL` blocks further reasoning and substitute proposals until Orchestrator resolves the approval.
- `UNKNOWN` requires reconciliation and cannot be automatically replayed.
- AgentManager does not decide authorization or directly execute the action.

## 8. AgentExecutionSnapshot

The immutable snapshot records:
- AgentDefinition identifier/version.
- Agent implementation identifier/version.
- contract versions.
- selected model and relevant capabilities.
- effective configuration.
- effective limits.
- policy references/versions.
- ContextBuilder context identifier/version.
- snapshot identity and creation metadata.

Snapshot immutability supports reproducibility. It does not preserve revoked permissions or override current security policies. Current authorization is checked at action time.

## 9. Execution limits

The initial execution limit contract includes:

- `max_iterations`
- `max_llm_calls`
- `max_actions`
- `max_execution_time`
- `max_tool_calls`
- `max_invalid_response_corrections`
- `max_output_size`

Platform configuration supplies defaults and absolute maxima. Execution-specific overrides may only be within the permitted range and cannot be increased by an agent or LLM response.

`max_actions` counts proposals/actions according to the platform's defined counting point; `max_tool_calls` counts concrete tool-call requests. These are separate counters. The implementation must document whether rejected proposals consume `max_actions`; the policy must be deterministic and tested.

On a limit:
- if the work is already successfully complete, final status may be `COMPLETED`;
- otherwise final status is `LIMIT_REACHED`, with partial results retained.

## 10. Execution status and state transitions

### 10.1 Status vocabulary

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

Terminal states are `COMPLETED`, `FAILED`, `LIMIT_REACHED`, and `CANCELLED`. `UNKNOWN` requires reconciliation and must not be treated as a known successful outcome.

### 10.2 Transition constraints

- `WAITING_APPROVAL`: no new LLM requests or substitute action proposals.
- `WAITING_RESOURCE`: may resume after ResourceManager confirms availability and required preconditions hold.
- `SUSPENDED`: non-terminal; resumption requires resolved conditions and authorization where applicable.
- Terminal states: cannot be resumed.
- `UNKNOWN`: no blind replay; reconciliation is required.
- `CANCELLED`: only after a consistent cancellation outcome is established.

Every state mutation carries an expected `execution_version`; stale writes are rejected.

## 11. AgentExecutionResult

AgentExecutionResult represents the complete execution and is immutable once final.

Fields:
- `execution_id`
- final `status`
- optional `final_response`
- `partial_results`
- structured `execution_summary`
- iteration count
- LLM call summary
- action summary
- error records
- snapshot/configuration reference
- `context_id`
- lifecycle timestamps
- result contract version

While an execution is active, `get_execution_result` may return a clearly marked partial view. The final result is assembled from persisted structured records without an additional LLM call.

## 12. Error contract

Initial categories:
- `CONFIGURATION_ERROR`
- `CONTEXT_ERROR`
- `LLM_ERROR`
- `INVALID_RESPONSE`
- `ORCHESTRATION_ERROR`
- `EXECUTION_ERROR`
- `RESOURCE_ERROR`
- `INTERNAL_ERROR`

An error record should identify category, source component, stable error code, controlled technical message, recovery classification, and correlation metadata. It must not expose credentials, secrets, or unnecessary private content.

An operation error may be recorded while the overall execution continues. An execution error prevents further work and normally results in `FAILED`, unless the more accurate state is `UNKNOWN`, `LIMIT_REACHED`, or another defined state.

## 13. Cancellation, suspension, and recovery contracts

### 13.1 Cancellation request

Cancellation is idempotent. It blocks new iterations and proposals, requests cancellation of pending LLM/orchestration operations, waits for confirmations where possible, reconciles uncertain operations, and releases eligible reservations. Completed actions are not automatically rolled back.

### 13.2 Suspension request

Suspension prevents new iterations/proposals and persists a safe checkpoint. In-flight work must become known or be reconciled. Suspension is non-terminal.

### 13.3 Recovery

PlatformLifecycleManager detects incomplete executions. Orchestrator decides the global recovery action. AgentManager's ExecutionRecoveryService inspects local checkpoints, validates preconditions, identifies uncertainty, and carries out only the authorized local recovery. Pending approvals remain pending until resolved by Orchestrator. Unknown operations are reconciled, not repeated.

## 14. Persistence and concurrency

AgentExecutionRepository is owned by AgentManager and abstracts persistence. SQLite is the initial implementation.

Persist execution-owned state, optimistic `execution_version`, snapshot, iteration/checkpoint metadata, invocation results, counters, control requests, error metadata, external operation references, and timestamps.

Do not duplicate ContextBuilder, LLMService, Orchestrator, or ToolManager-owned records. Each execution is isolated by `execution_id`. Multiple executions of the same agent are permitted subject to ResourceManager. Business conflicts are handled by the components owning the affected projects, tasks, or artifacts.

## 15. ResourceManager interface responsibilities

AgentManager requests and releases reservations associated with `execution_id`. ResourceManager owns global budgets, availability, reservation expiry, and reconciliation. Reservations are acquired for required phases and released when no longer needed. An execution waiting for approval does not retain resources it does not need.

AgentManager does not manage LLMService's internal connections or ExecutionController's internal process/container resources.

## 16. Event contracts

Initial event names:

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

Events are emitted through Transactional Outbox after the associated state is persisted. Include event identity, event schema version, `execution_id`, `correlation_id`, and relevant execution version. Consumers are idempotent. Events contain facts only; they never grant authority. Do not include full prompts, complete model messages, secrets, or unnecessary sensitive data.

## 17. Diagnostic interface

AgentExecutionDiagnosticService is read-only and may expose:
- current state and state history;
- iteration and invocation history;
- LLM request metadata and outcomes;
- action proposal/outcome metadata;
- limit/resource consumption;
- errors;
- approval status;
- checkpoint/recovery metadata;
- snapshot references and timing.

It must not mutate state, cancel, suspend, resume, retry, authorize, or execute actions.

## 18. Platform lifecycle interface

AgentManager participates in PlatformLifecycleManager startup and shutdown coordination. During shutdown it stops accepting new executions, safely suspends/cancels active work according to policy, persists checkpoints, releases eligible reservations, and reports readiness. During recovery it restores its own records but waits for authorized recovery decisions. It does not independently resume incomplete executions.

## 19. Contract versioning and compatibility

Agent, AgentRuntime, AgentResult, LLMRequest, LLMResponse, AgentExecutionResult, public API, events, and persistence-facing schemas are versioned. Implementations declare supported versions. AgentRegistry validates definition/implementation compatibility and AgentManager validates required contracts before execution. Breaking changes require a new major version. Deprecated versions are marked `DEPRECATED` and are not automatically deleted. Active executions retain the versions fixed in their snapshots.

## 20. Compatibility with existing interfaces

This version retains the previous `Agent.execute(task, context, runtime)` model, `AgentRuntime` capability boundary, `AgentDefinition`/implementation separation, AgentRegistry's dual registries, ToolManager execution responsibility, ExecutionController's isolated code execution responsibility, and PlatformLifecycleManager/Orchestrator recovery authority.

The new AgentManager-controlled iteration model is layered around repeated agent invocations; it does not replace the agent contract with direct LLM calls from AgentManager. `request_tool` is superseded conceptually by `propose_action` to make clear that agents submit proposals rather than execute tools.
