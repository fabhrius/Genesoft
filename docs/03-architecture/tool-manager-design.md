# Tool Manager Design

**Project:** AI-Software-Development-Team  
**Document:** Tool Manager Design  
**Version:** 0.1  
**Date:** 2026-12-19  
**Status:** Initial design baseline

---

## 1. Purpose

The ToolManager is the platform component responsible for locating and executing registered tools after the Orchestrator has authorized their invocation.

It provides a controlled execution boundary between the platform's agents and the capabilities exposed by the platform.

The ToolManager is responsible for:

- Resolving a tool by its exact identifier and contract version.
- Locating the corresponding implementation.
- Executing individual authorized tool invocations.
- Validating execution inputs and outputs against the registered contract.
- Normalizing execution outcomes into `ToolResult`.
- Managing asynchronous operation tracking.
- Supporting operation status queries and cancellation requests.
- Persisting asynchronous execution state when required.
- Providing execution diagnostics and observability.

The ToolManager does not make authorization decisions. That responsibility belongs to the Orchestrator.

## 2. Architectural Position

The ToolManager is part of the platform's application layer.

It acts as a facade over the internal mechanisms required to resolve and execute tools.

### 2.1 Execution flow

The expected execution flow is:

1. An Agent proposes a tool invocation.
2. AgentManager validates the request structure, tool identifier, contract version and input schema.
3. The Orchestrator evaluates the invocation and performs the required authorization.
4. Once authorized, the Orchestrator delegates the individual invocation to the ToolManager.
5. The ToolManager resolves the tool definition and implementation.
6. The ToolManager executes the invocation.
7. The execution outcome is normalized into a `ToolResult`.
8. The result is returned through AgentManager to the appropriate agent.

The ToolManager receives an authorized invocation from trusted platform code. It does not independently authorize the agent or decide whether an invocation should be permitted.

### 2.2 Responsibility boundaries

| Component | Responsibility |
|---|---|
| Agent | Proposes tool invocations |
| AgentManager | Validates agent requests and manages the agent execution lifecycle |
| Orchestrator | Evaluates authorization and controls execution delegation |
| ToolManager | Resolves and executes individual authorized invocations |
| ToolRegistry | Internally resolves tool definitions and implementations |
| ToolAdapter | Bridges a tool definition to its actual implementation |
| Application services | Own application and business rules |
| Infrastructure | Provides technical integrations and external access |

These boundaries must remain explicit.

## 3. Design Principles

The ToolManager follows these principles:

- **No authorization ownership:** authorization decisions belong exclusively to the Orchestrator.
- **Single invocation boundary:** the public execution interface accepts one authorized invocation at a time.
- **Contract-driven execution:** every tool invocation must match a registered definition and exact contract version.
- **No duplicated business rules:** adapters delegate business behavior to the appropriate application services.
- **Controlled infrastructure access:** tools do not expose unrestricted infrastructure capabilities to agents.
- **Explicit asynchronous execution:** long-running operations have identifiable and queryable operation state.
- **No blind retries:** uncertain execution outcomes must not be automatically repeated.
- **Version consistency:** an invocation must use the exact contract version requested.
- **Observable execution:** relevant operations must produce structured diagnostics without exposing secrets.

## 4. Scope and Responsibilities

### 4.1 Responsibilities

The ToolManager is responsible for:

1. Resolving registered tool definitions.
2. Resolving the implementation associated with a definition.
3. Checking execution inputs against the tool contract.
4. Invoking the appropriate adapter.
5. Enforcing technical execution constraints declared by the tool definition.
6. Validating outputs against the declared output contract.
7. Normalizing errors and execution outcomes.
8. Managing asynchronous operation tracking.
9. Supporting status queries and cancellation requests.
10. Persisting operation information required for recovery.
11. Producing execution telemetry and structured logs.

### 4.2 Explicit exclusions

The ToolManager must not:

- Decide whether an agent is authorized to invoke a tool.
- Replace the Orchestrator's authorization process.
- Implement approval policies or request human approval independently.
- Evaluate the agent's intentions or reasoning.
- Communicate directly with an LLM.
- Construct or interpret LLM-specific messages such as `role=tool`.
- Manage the agent lifecycle.
- Implement application business rules that belong to application services.
- Execute batches of tool invocations as a single transaction.
- Automatically repeat an invocation when its outcome is uncertain.
- Grant additional permissions based on the presence of an authorization decision identifier.

## 5. Internal Architecture

The ToolManager is a facade that coordinates a small number of internal responsibilities.

### 5.1 ToolRegistry

The ToolRegistry is an internal responsibility of the ToolManager, not an independent platform subsystem.

It provides:

- Tool definition lookup.
- Exact contract version resolution.
- Tool implementation resolution.
- Registry consistency validation.

The registry must resolve tools using both:

- `tool_name`
- `contract_version`

There must be no implicit fallback to another version.

The initial implementation will use an explicitly configured registry. Dynamic plugin discovery and runtime installation are outside the MVP scope.

### 5.2 ToolDefinition

ToolDefinition describes the contract and execution characteristics of a registered tool.

It includes:

- Tool identifier.
- Contract version.
- Description.
- Input schema.
- Output schema.
- Category: `READ`, `WRITE` or `EXECUTE`.
- Required permissions.
- Target resources.
- Security constraints.
- Asynchronous execution support.
- Cancellation support.
- Execution timeout.
- Idempotency characteristics.
- Adapter identifier.

The definition is descriptive and declarative. It does not itself grant authorization.

### 5.3 ToolAdapter

A ToolAdapter connects a registered tool definition to its actual implementation.

An adapter may delegate to:

- An application service.
- A platform service.
- An infrastructure integration.
- Another explicitly supported execution boundary.

Adapters must not become an alternative location for application business rules.

They may perform additional technical and security validations as defense in depth.

For example, an adapter may validate that an external resource identifier is well formed, while the application service remains responsible for checking ownership and business constraints.

### 5.4 ToolExecutionService

ToolExecutionService coordinates the execution lifecycle.

Its responsibilities include:

1. Receiving an authorized invocation.
2. Resolving the exact tool definition.
3. Resolving the corresponding adapter.
4. Validating the input.
5. Applying technical execution constraints.
6. Invoking the adapter.
7. Validating the output.
8. Normalizing the outcome.
9. Recording execution information.
10. Returning a `ToolResult` or the corresponding operation information.

The service must not make authorization decisions.

### 5.5 ToolExecutionRepository

ToolExecutionRepository persists the information needed to track asynchronous operations.

It supports:

- Saving a new operation.
- Retrieving an operation by identifier.
- Updating operation state.
- Detecting concurrent updates.
- Finding non-terminal operations during recovery.

The repository is an infrastructure boundary. The ToolManager must not depend directly on a particular database implementation.

## 6. Authorized Invocation Boundary

The ToolManager receives an internal platform object representing an invocation that has already been authorized.

The proposed structure is:

```python
@dataclass(frozen=True)
class AuthorizedToolInvocation:
    request: ToolRequest
    execution_context: ExecutionContext
    authorization_decision_id: str
```

The object combines:

- The original `ToolRequest`.
- The execution context associated with the request.
- A reference to the Orchestrator's authorization decision.

`authorization_decision_id` is an audit and traceability reference. It is not a bearer token and does not independently grant permissions.

The object must be created and passed by trusted platform code. Agents must not be able to construct or modify it directly.

The existing `ToolRequest` and `ExecutionContext` contracts remain authoritative. This document does not redefine them.

## 7. Execution Model

### 7.1 Individual invocation

The public ToolManager execution boundary accepts one `AuthorizedToolInvocation` per call.

The Orchestrator owns batch validation and authorization.

If a batch is rejected because of a batch-level constraint, no invocation from that batch is delegated to the ToolManager.

Once a batch is accepted, the Orchestrator delegates individual invocations.

The resulting executions are independent operations. The ToolManager does not promise:

- A global transaction across the batch.
- Automatic rollback of previously completed invocations.
- Atomic execution across multiple tools.

### 7.2 Synchronous execution

For a synchronous tool:

1. The ToolManager resolves the definition and adapter.
2. The input is validated.
3. The adapter is invoked.
4. The output is validated.
5. A normalized `ToolResult` is returned.

The caller receives the result through the normal AgentManager execution flow.

### 7.3 Asynchronous execution

For a long-running tool:

1. The ToolManager creates and persists an operation.
2. The operation enters `PENDING`.
3. Execution begins and the operation enters `RUNNING`.
4. The caller receives the initial execution outcome, including the `operation_id` when applicable.
5. The operation can subsequently be queried.
6. Its final outcome is recorded independently of the original response.

Asynchronous execution must remain traceable across process restarts.

The ToolManager must distinguish between the original invocation result and the evolving operation state.

Historical `ToolResult` instances are immutable. A later operation update does not rewrite an earlier result.

### 7.4 Timeouts and uncertain outcomes

A timeout does not prove that an operation has stopped.

An execution may have completed externally even if the platform did not receive its response.

Consequently:

- `TIMEOUT` must not automatically be interpreted as confirmed failure.
- An uncertain outcome must be represented explicitly.
- The operation may require reconciliation.
- The ToolManager must not automatically repeat a potentially non-idempotent operation.

The same principle applies after unexpected process termination.

### 7.5 Cancellation

Cancellation is a request, not a guarantee.

The ToolManager must distinguish between:

- Cancellation requested.
- Cancellation accepted by the execution mechanism.
- Cancellation confirmed.
- Cancellation unsupported.
- Cancellation outcome unknown.

An accepted cancellation request does not prove that the underlying operation has stopped.

## 8. Idempotency

Tool definitions declare their idempotency characteristics:

- `IDEMPOTENT`
- `NON_IDEMPOTENT`
- `CONDITIONAL`

The ToolManager uses this information to apply appropriate execution and recovery behavior.

However, declaring a tool idempotent does not automatically authorize unlimited retries.

The implementation must respect the idempotency guarantees of the underlying application service and external system.

For operations with relevant side effects, operation identifiers and idempotency mechanisms must be used where appropriate.

Uncertain outcomes must be reconciled before any retry decision.

## 9. Error Handling

The ToolManager normalizes technical execution errors into the platform's existing error model.

Expected error categories include:

- `TOOL_NOT_FOUND`
- `TOOL_VERSION_UNSUPPORTED`
- `TOOL_IMPLEMENTATION_UNAVAILABLE`
- `TOOL_INPUT_INVALID`
- `TOOL_OUTPUT_INVALID`
- `TOOL_EXECUTION_FAILED`
- `TOOL_TIMEOUT`
- `TOOL_OPERATION_NOT_FOUND`
- `TOOL_OPERATION_STATE_UNKNOWN`
- `TOOL_CANCELLATION_UNSUPPORTED`
- `TOOL_CONCURRENCY_CONFLICT`

Errors must not expose secrets, credentials, internal infrastructure details or sensitive information.

The existing `PlatformError` contract must be reused.

## 10. Security

The ToolManager operates within the authorization boundary established by the Orchestrator.

Security requirements include:

- No direct tool access from agents.
- No authorization decisions inside adapters.
- Exact tool and contract version resolution.
- Input and output validation.
- Restricted access to execution context information.
- Safe handling of external integrations.
- No exposure of credentials or secrets in logs.
- Controlled operation status and cancellation access.
- Defense-in-depth validation at appropriate execution boundaries.

The ToolManager must not treat a tool's `READ`, `WRITE` or `EXECUTE` category as a substitute for authorization.

## 11. Observability

Every execution should be traceable through relevant identifiers:

- `tool_call_id`
- `tool_name`
- `contract_version`
- `operation_id`, when applicable
- `correlation_id`
- `authorization_decision_id`

Structured logs should capture:

- Execution start and completion.
- Execution duration.
- Result status.
- Error category.
- Timeout and cancellation events.
- Operation state transitions.
- Recovery actions.

Logs must not include sensitive arguments or secret values.

The ToolManager should integrate with the platform's existing observability mechanisms rather than introduce an independent monitoring subsystem.

## 12. Recovery

After a process restart, the ToolManager must inspect persisted non-terminal operations.

Recovery must not blindly restart every interrupted operation.

For each operation, the recovery mechanism must determine whether it can:

- Safely resume execution.
- Confirm that execution completed.
- Confirm that execution failed.
- Reconcile an uncertain external outcome.
- Mark the operation as requiring intervention.

The decision depends on the tool's execution characteristics and the guarantees provided by its adapter and underlying service.

Operations whose outcomes cannot be determined must remain explicitly uncertain until reconciled.

## 13. Testing

The ToolManager requires testing at several levels:

- Unit tests for resolution, validation and execution coordination.
- Contract tests for tool definitions and adapters.
- Integration tests for application services and persistence.
- System tests for the complete agent-to-tool execution flow.
- Security tests for execution boundary enforcement.
- Recovery tests for interrupted and uncertain operations.

The detailed test strategy is defined in `tool-manager-test-strategy.md`.

## 14. Evolution

The initial implementation should remain deliberately simple.

Future extensions may include:

- Additional execution adapters.
- More advanced scheduling.
- Distributed execution.
- Additional observability integrations.
- More sophisticated recovery policies.

Such extensions must preserve the responsibility boundaries defined in this document.

The ToolManager must remain an execution component, not become a second Orchestrator.

## 15. Related Documents

- `components.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `agent-manager-design.md`
- `agent-contracts.md`
- `ADR-005-tool-authorization-and-execution.md`
- `tool-manager-interface.md`
- `tool-manager-test-strategy.md`

## 16. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-19 | Initial design baseline |