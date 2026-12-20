# Tool Manager Interface Specification

**Project:** AI-Software-Development-Team  
**Document ID:** SPEC-TM-001  
**Version:** 0.1  
**Date:** 2026-12-19  
**Status:** Initial specification

---

## 1. Purpose

This document defines the public and internal interfaces required by the ToolManager.

It establishes the contracts for:

- Authorized tool invocation.
- Tool definition and registration.
- Tool resolution.
- Tool execution.
- Asynchronous operation tracking.
- Cancellation requests.
- Execution persistence.

The specification reuses the existing platform contracts wherever possible.

It does not redefine `ToolRequest`, `ToolResult`, `ExecutionContext` or `PlatformError`.

## 2. Existing Contracts

The following contracts are already defined in `agent-contracts.md` and remain authoritative.

### 2.1 ToolRequest

```python
@dataclass(frozen=True)
class ToolRequest:
    tool_call_id: str
    tool_name: str
    arguments: Mapping[str, object]
    contract_version: str
```

`ExecutionContext` provides the identity and execution context of the agent. This information must not be duplicated in `ToolRequest`.

### 2.2 ToolResult

```python
@dataclass(frozen=True)
class ToolResult:
    tool_call_id: str
    status: ToolExecutionStatus
    output: object | None
    error: PlatformError | None
    operation_id: str | None
```

The existing `ToolExecutionStatus` values are:

- `PENDING`
- `RUNNING`
- `SUCCESS`
- `FAILED`
- `CANCELLED`
- `TIMEOUT`

A `TIMEOUT` result does not prove that the underlying operation stopped.

The original result remains immutable. Subsequent asynchronous operation updates are obtained through the operation tracking interface.

## 3. AuthorizedToolInvocation

The ToolManager must receive an invocation that has already passed the Orchestrator's authorization process.

```python
@dataclass(frozen=True)
class AuthorizedToolInvocation:
    request: ToolRequest
    execution_context: ExecutionContext
    authorization_decision_id: str
```

### Contract requirements

- `request` contains the original tool invocation.
- `execution_context` identifies the execution context.
- `authorization_decision_id` references the authorization decision.
- The object is created by trusted platform code.
- Agents cannot supply or alter the authorization decision identifier.
- The identifier does not independently grant permissions.

## 4. Tool Categories

The platform defines three tool categories:

```python
class ToolCategory(Enum):
    READ = "READ"
    WRITE = "WRITE"
    EXECUTE = "EXECUTE"
```

These categories describe the nature of the tool's operation.

They do not replace the Orchestrator's authorization process.

In particular, `WRITE` and `EXECUTE` must not be interpreted as automatic approval requirements or automatic authorization grants.

## 5. Idempotency Characteristics

```python
class IdempotencyCharacteristic(Enum):
    IDEMPOTENT = "IDEMPOTENT"
    NON_IDEMPOTENT = "NON_IDEMPOTENT"
    CONDITIONAL = "CONDITIONAL"
```

These values describe the guarantees provided by the tool implementation.

- `IDEMPOTENT`: repeated execution with equivalent input does not produce additional effects beyond the original operation.
- `NON_IDEMPOTENT`: repeated execution may produce additional effects.
- `CONDITIONAL`: idempotency depends on explicit conditions, such as an idempotency key or external service guarantee.

The ToolManager must not infer that retrying is safe solely because an operation timed out.

## 6. ToolOperationStatus

Asynchronous operations require a status model independent of the original `ToolResult`.

```python
class ToolOperationStatus(Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCEL_REQUESTED = "CANCEL_REQUESTED"
    CANCELLED = "CANCELLED"
    TIMED_OUT = "TIMED_OUT"
    UNKNOWN = "UNKNOWN"
```

### Status semantics

| Status | Meaning |
|---|---|
| PENDING | Operation has been accepted but execution has not started |
| RUNNING | Execution is in progress |
| COMPLETED | Execution completed successfully |
| FAILED | Execution failed with a known outcome |
| CANCEL_REQUESTED | Cancellation has been requested |
| CANCELLED | Cancellation has been confirmed |
| TIMED_OUT | The operation exceeded its execution time limit |
| UNKNOWN | The actual execution outcome cannot currently be determined |

A timeout or unknown status must not be treated as proof that external execution has stopped.

## 7. ToolDefinition

ToolDefinition describes the contract and execution characteristics of a registered tool.

```python
@dataclass(frozen=True)
class ToolDefinition:
    tool_name: str
    contract_version: str
    description: str
    input_schema: Mapping[str, object]
    output_schema: Mapping[str, object]
    category: ToolCategory
    required_permissions: frozenset[str]
    target_resources: tuple[str, ...]
    supports_async: bool
    supports_cancellation: bool
    timeout_seconds: float | None
    idempotency: IdempotencyCharacteristic
    adapter_id: str
```

### Field semantics

| Field | Description |
|---|---|
| `tool_name` | Unique tool identifier |
| `contract_version` | Exact version of the tool contract |
| `description` | Human-readable tool description |
| `input_schema` | Input validation schema |
| `output_schema` | Output validation schema |
| `category` | READ, WRITE or EXECUTE |
| `required_permissions` | Permissions associated with the tool definition |
| `target_resources` | Resource types potentially affected |
| `supports_async` | Indicates asynchronous execution support |
| `supports_cancellation` | Indicates cancellation support |
| `timeout_seconds` | Optional execution timeout |
| `idempotency` | Declared idempotency characteristics |
| `adapter_id` | Identifier of the implementation adapter |

`required_permissions` and `target_resources` are descriptive inputs to the platform's authorization process. The ToolManager must not independently decide whether they authorize an invocation.

## 8. Public ToolManager Interface

The ToolManager exposes an asynchronous interface.

```python
class ToolManager(Protocol):

    async def execute(
        self,
        invocation: AuthorizedToolInvocation
    ) -> ToolResult:
        ...

    async def get_operation(
        self,
        operation_id: str,
        execution_context: ExecutionContext
    ) -> ToolOperationSnapshot:
        ...

    async def request_cancellation(
        self,
        operation_id: str,
        execution_context: ExecutionContext
    ) -> ToolCancellationResult:
        ...
```

### 8.1 execute

Executes one authorized invocation.

Requirements:

- Accepts exactly one invocation.
- Does not perform batch authorization.
- Does not make authorization decisions.
- Resolves the exact tool identifier and contract version.
- Validates input and output contracts.
- Returns a normalized `ToolResult`.
- Does not automatically repeat uncertain executions.

The interface is asynchronous even when the underlying tool executes synchronously. This provides a unified interface for the platform.

### 8.2 get_operation

Returns the current persisted snapshot of an asynchronous operation.

The method must validate that the supplied execution context is permitted to access the operation.

This is an access-control check on the operation resource, not a new tool authorization decision.

### 8.3 request_cancellation

Requests cancellation of an existing operation.

The response indicates whether the cancellation request was accepted.

Acceptance does not imply that execution has stopped.

## 9. ToolOperationSnapshot

The operation snapshot provides the current state of an asynchronous operation.

```python
@dataclass(frozen=True)
class ToolOperationSnapshot:
    operation_id: str
    tool_call_id: str
    tool_name: str
    contract_version: str
    status: ToolOperationStatus
    execution_context: ExecutionContext
    version: int
    created_at: datetime
    updated_at: datetime
    result: ToolResult | None
```

### Requirements

- `operation_id` uniquely identifies the operation.
- `tool_call_id` links the operation to the original request.
- `contract_version` identifies the exact contract used.
- `status` represents the current operation state.
- `version` supports optimistic concurrency control.
- `result` contains the immutable outcome when available.

The snapshot itself may change as the operation progresses. Previously returned snapshots remain historical representations of the state observed at that time.

## 10. ToolCancellationResult

```python
@dataclass(frozen=True)
class ToolCancellationResult:
    operation_id: str
    accepted: bool
    status: ToolOperationStatus
    error: PlatformError | None
```

Requirements:

- `accepted=True` means the cancellation request was accepted by the execution mechanism.
- It does not prove that execution has stopped.
- A final `CANCELLED` state requires confirmation.
- Unsupported cancellation must be represented explicitly.
- An uncertain cancellation outcome must not be reported as confirmed cancellation.

## 11. Internal Interfaces

The following interfaces are internal to the ToolManager implementation.

### 11.1 ToolRegistry

```python
class ToolRegistry(Protocol):

    def resolve_definition(
        self,
        tool_name: str,
        contract_version: str
    ) -> ToolDefinition:
        ...

    def resolve_adapter(
        self,
        definition: ToolDefinition
    ) -> ToolAdapter:
        ...
```

The registry must perform exact resolution.

It must not silently substitute a different contract version.

### 11.2 ToolAdapter

```python
class ToolAdapter(Protocol):

    async def execute(
        self,
        invocation: AuthorizedToolInvocation,
        definition: ToolDefinition
    ) -> ToolResult:
        ...

    async def get_operation(
        self,
        operation_id: str
    ) -> ToolOperationSnapshot:
        ...

    async def request_cancellation(
        self,
        operation_id: str
    ) -> ToolCancellationResult:
        ...
```

An adapter is responsible for bridging the ToolManager to the actual implementation.

It must delegate application behavior to the appropriate service.

The adapter must not become an alternative authorization component.

### 11.3 ToolExecutionRepository

```python
class ToolExecutionRepository(Protocol):

    async def save(
        self,
        operation: ToolOperationSnapshot
    ) -> None:
        ...

    async def get(
        self,
        operation_id: str
    ) -> ToolOperationSnapshot | None:
        ...

    async def update(
        self,
        operation: ToolOperationSnapshot,
        expected_version: int
    ) -> None:
        ...

    async def find_non_terminal(
        self
    ) -> Sequence[ToolOperationSnapshot]:
        ...
```

The repository must support optimistic concurrency control.

An update using an outdated version must fail with a controlled concurrency error.

The repository implementation must not be exposed directly to agents.

## 12. Error Catalogue

The ToolManager uses the existing `PlatformError` contract.

The following error codes are proposed:

| Error code | Description |
|---|---|
| TOOL_NOT_FOUND | Tool identifier is not registered |
| TOOL_VERSION_UNSUPPORTED | Requested contract version is unavailable |
| TOOL_IMPLEMENTATION_UNAVAILABLE | No usable adapter implementation is available |
| TOOL_INPUT_INVALID | Input does not satisfy the tool schema |
| TOOL_OUTPUT_INVALID | Output does not satisfy the declared schema |
| TOOL_EXECUTION_FAILED | Execution failed with a known error |
| TOOL_TIMEOUT | Execution exceeded its configured time limit |
| TOOL_OPERATION_NOT_FOUND | Operation identifier does not exist |
| TOOL_OPERATION_STATE_UNKNOWN | Operation outcome cannot be determined |
| TOOL_CANCELLATION_UNSUPPORTED | Cancellation is not supported |
| TOOL_CONCURRENCY_CONFLICT | Operation update conflicts with a newer version |

Errors must provide enough information for diagnosis without exposing secrets or sensitive internal data.

## 13. Responsibility Matrix

| Responsibility | Owner |
|---|---|
| Agent request validation | AgentManager |
| Tool contract compatibility validation | AgentManager |
| Authorization decision | Orchestrator |
| Batch admissibility and authorization | Orchestrator |
| Tool definition resolution | ToolManager / ToolRegistry |
| Adapter resolution | ToolManager / ToolRegistry |
| Individual execution | ToolManager |
| Business rules | Application services |
| Infrastructure integration | Adapters and infrastructure |
| Operation persistence | ToolExecutionRepository |
| LLM tool-message serialization | AgentManager / LLM communication layer |

## 14. Security and Access Requirements

- Only trusted platform components may invoke `execute`.
- Agents must not access ToolManager internals.
- ToolManager must not accept an agent-provided authorization decision.
- Operation queries and cancellation requests must validate execution context.
- Inputs and outputs must be validated.
- Secrets must not be included in errors or logs.
- Adapters must apply appropriate defense-in-depth checks.
- The tool category must not be used as an authorization substitute.

## 15. Versioning

Tool definitions are versioned independently.

A tool invocation must resolve the exact version specified by `ToolRequest.contract_version`.

If the version is unavailable, execution must fail with `TOOL_VERSION_UNSUPPORTED`.

Automatic fallback, silent contract substitution and implicit migration are not permitted.

## 16. Related Documents

- `agent-contracts.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `agent-manager-design.md`
- `tool-manager-design.md`
- `tool-manager-test-strategy.md`
- `ADR-005-tool-authorization-and-execution.md`

## 17. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-19 | Initial interface specification |