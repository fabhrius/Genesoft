# ExecutionController Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** ExecutionController Interface Specification  
**Version:** 0.1  
**Status:** Proposed  
**Date:** 2026-12-20

---

## 1. Purpose

This document defines the public interfaces and principal data contracts of the ExecutionController component.

It translates the architectural responsibilities described in `execution-controller-design.md` into implementation-oriented contracts.

The specification establishes:

- ExecutionController's public API.
- Execution request and result structures.
- Execution lifecycle and status contracts.
- Scheduling and cancellation interfaces.
- Resource and workspace coordination.
- Monitoring and recovery interfaces.
- Error handling expectations.

The interfaces are intended to support an initial implementation using Python, SQLite and Docker, while preserving the possibility of alternative execution adapters in the future.

## 2. Design Principles

The interfaces follow these principles:

1. **Single responsibility:** Each interface exposes a clearly defined responsibility.
2. **Dependency inversion:** ExecutionController depends on abstractions rather than infrastructure implementations.
3. **Explicit lifecycle:** Execution state transitions must be explicit and validated.
4. **Immutable contracts:** Request and result objects should be immutable wherever practical.
5. **Traceability:** Every execution must have a unique identifier.
6. **Safe cancellation:** A cancellation request must not be interpreted as confirmed termination.
7. **Safe recovery:** Uncertain execution outcomes must not trigger automatic retries.
8. **No duplicated authority:** ExecutionController does not replace the responsibilities of Orchestrator, ResourceManager or WorkspaceManager.
9. **Adapter isolation:** Docker-specific details must remain outside the public ExecutionController contracts.

## 3. Core Domain Types

### 3.1 ExecutionStatus

```python
from enum import Enum, auto


class ExecutionStatus(Enum):
    PENDING = auto()
    RESERVED = auto()
    PREPARING = auto()
    RUNNING = auto()
    CANCEL_REQUESTED = auto()
    CANCELLING = auto()
    SUCCEEDED = auto()
    FAILED = auto()
    CANCELLED = auto()
    TIMED_OUT = auto()
    UNKNOWN = auto()
```

Terminal statuses:

- SUCCEEDED
- FAILED
- CANCELLED
- TIMED_OUT

`UNKNOWN` represents an execution whose actual outcome cannot currently be established. It must not be treated as a confirmed terminal state for resource-release or retry decisions.

### 3.2 ExecutionType

```python
class ExecutionType(Enum):
    COMMAND = auto()
    BUILD = auto()
    TEST = auto()
    INSTALL = auto()
    SCRIPT = auto()
```

The execution type identifies the kind of technical operation being requested. It does not define authorization policy.

### 3.3 ExecutionPriority

```python
class ExecutionPriority(Enum):
    LOW = auto()
    NORMAL = auto()
    HIGH = auto()
    CRITICAL = auto()
```

Priority influences scheduling decisions but never overrides authorization, approval requirements, emergency stop restrictions or resource limits.

### 3.4 ExecutionRequest

Represents a request to create a new technical execution.

```python
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ExecutionRequest:
    task_id: str
    project_id: str
    execution_type: ExecutionType
    command: str
    arguments: tuple[str, ...]
    environment: Mapping[str, str]
    workspace_id: str
    priority: ExecutionPriority
    timeout_seconds: int
    resource_requirements: Mapping[str, object]
    correlation_id: str
    previous_execution_id: str | None = None
```

Notes:

- `task_id` identifies the logical task associated with the execution.
- `project_id` identifies the project.
- `workspace_id` identifies the workspace managed by WorkspaceManager.
- `command` and `arguments` describe the requested operation.
- `environment` contains execution-specific environment variables, subject to configuration and secret-handling policies.
- `resource_requirements` describes the requested resources. ResourceManager remains responsible for interpreting and granting reservations.
- `correlation_id` enables tracing across platform components.
- `previous_execution_id` links a new execution attempt to a previous execution when applicable.

The request must not contain credentials or secrets in plain text. Secret resolution must use the platform's secret-management mechanisms.

The request is an execution input, not an authorization grant. Authorization and admission checks must be performed by their responsible components before execution begins.

### 3.5 ExecutionSnapshot

Represents the persisted state of an execution at a particular point in time.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ExecutionSnapshot:
    execution_id: str
    task_id: str
    project_id: str
    execution_type: ExecutionType
    status: ExecutionStatus
    priority: ExecutionPriority
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None
    timeout_seconds: int
    workspace_id: str
    previous_execution_id: str | None
    operation_reference: str | None
    exit_code: int | None
    error_code: str | None
    correlation_id: str
```

`operation_reference` identifies the underlying process or container when available. Its value is an infrastructure reference, not a public identifier to be interpreted by other business components.

Snapshots are historical observations. Updating an execution creates a new persisted state; previously recorded lifecycle events must not be silently rewritten.

### 3.6 ExecutionResult

Represents the result of a completed or observed execution.

```python
@dataclass(frozen=True)
class ExecutionResult:
    execution_id: str
    status: ExecutionStatus
    exit_code: int | None
    output_reference: str | None
    error_code: str | None
    started_at: datetime | None
    completed_at: datetime | None
```

The result may be incomplete when the execution outcome is uncertain.

A `TIMED_OUT` or `UNKNOWN` result does not prove that the underlying process has stopped.

Execution output should be referenced through a controlled storage mechanism rather than embedded without limits in the result object.

## 4. Public ExecutionController Interface

### 4.1 ExecutionController

This is the primary public interface exposed by the component.

```python
from typing import Protocol


class ExecutionController(Protocol):

    def submit(
        self,
        request: ExecutionRequest
    ) -> str:
        """Submit a new execution and return its execution_id."""
        ...

    def get_execution(
        self,
        execution_id: str
    ) -> ExecutionSnapshot | None:
        """Retrieve the latest persisted execution snapshot."""
        ...

    def get_result(
        self,
        execution_id: str
    ) -> ExecutionResult | None:
        """Retrieve the available execution result."""
        ...

    def cancel(
        self,
        execution_id: str
    ) -> None:
        """Request cancellation of an execution."""
        ...

    def list_executions(
        self,
        task_id: str | None = None,
        project_id: str | None = None,
        status: ExecutionStatus | None = None,
    ) -> list[ExecutionSnapshot]:
        """List executions matching the supplied filters."""
        ...
```

#### Contract expectations

**submit**

- Creates a new execution identity.
- Performs the component's admission checks.
- Registers the execution for scheduling.
- Does not synchronously execute the underlying process.
- Returns the generated `execution_id`.
- Does not imply that the execution has started.

**get_execution**

- Returns the latest known persisted state.
- Returns `None` when the identifier does not exist.

**get_result**

- Returns the available result.
- May return `None` while the execution is still in progress or before a result is available.
- Must not manufacture a successful or failed result when the outcome is unknown.

**cancel**

- Requests cancellation.
- Does not guarantee immediate termination.
- Does not release resources merely because the request was accepted.
- Must be idempotent for repeated requests where possible.

**list_executions**

- Returns persisted execution snapshots.
- Applies all supplied filters.
- Must not expose infrastructure-specific process details.

## 5. Scheduling Interfaces

### 5.1 ExecutionScheduler

Responsible for selecting eligible executions and coordinating their dispatch.

```python
class ExecutionScheduler(Protocol):

    def schedule_pending(self) -> int:
        """Schedule eligible pending executions and return the number scheduled."""
        ...

    def pause(self) -> None:
        """Pause scheduling of new executions."""
        ...

    def resume(self) -> None:
        """Resume scheduling when platform conditions permit."""
        ...
```

The scheduler must consider:

- Execution priority.
- Task dependencies and workflow readiness.
- Global and per-project concurrency limits.
- Resource availability.
- Approval requirements already resolved by responsible components.
- Emergency Stop and platform lifecycle restrictions.

The scheduler does not independently authorize executions or override Orchestrator decisions.

Pausing scheduling does not automatically cancel executions that are already running.

### 5.2 ExecutionAdmissionService

Responsible for checking whether an execution can enter the scheduling process.

```python
class ExecutionAdmissionService(Protocol):

    def validate(
        self,
        request: ExecutionRequest
    ) -> None:
        """Validate whether an execution request can be admitted."""
        ...
```

Validation includes:

- Required fields and supported execution type.
- Valid timeout and resource requirements.
- Project and workspace references.
- Command structure and execution constraints.
- Consistency with the current platform lifecycle state.
- Applicable execution limits.

Admission validation is not a substitute for Orchestrator authorization.

## 6. Lifecycle Interfaces

### 6.1 ExecutionLifecycleManager

Responsible for coordinating valid execution state transitions.

```python
class ExecutionLifecycleManager(Protocol):

    def transition(
        self,
        execution_id: str,
        new_status: ExecutionStatus
    ) -> ExecutionSnapshot:
        """Apply a valid lifecycle transition."""
        ...

    def get_status(
        self,
        execution_id: str
    ) -> ExecutionStatus | None:
        """Retrieve the current execution status."""
        ...
```

The implementation must validate allowed state transitions.

Examples:

- PENDING → RESERVED
- RESERVED → PREPARING
- PREPARING → RUNNING
- RUNNING → SUCCEEDED
- RUNNING → FAILED
- RUNNING → CANCEL_REQUESTED
- CANCEL_REQUESTED → CANCELLING
- CANCELLING → CANCELLED
- RUNNING → TIMED_OUT
- Any state with an unrecoverable observation gap → UNKNOWN, when appropriate.

This list is illustrative. The implementation must define the complete transition matrix.

A transition to `CANCELLED` requires confirmation that the underlying execution has terminated.

A transition to `TIMED_OUT` records the timeout outcome, but does not necessarily confirm process termination.

## 7. Execution Adapter Interface

### 7.1 ExecutionAdapter

Abstracts the infrastructure used to execute technical operations.

```python
class ExecutionAdapter(Protocol):

    def start(
        self,
        request: ExecutionRequest,
        execution_id: str
    ) -> str:
        """Start an execution and return its infrastructure reference."""
        ...

    def inspect(
        self,
        operation_reference: str
    ) -> "AdapterExecutionState":
        """Inspect the underlying execution."""
        ...

    def request_termination(
        self,
        operation_reference: str
    ) -> None:
        """Request termination of the underlying execution."""
        ...

    def collect_result(
        self,
        operation_reference: str
    ) -> "AdapterExecutionResult":
        """Collect the available execution result."""
        ...
```

The adapter must:

- Encapsulate infrastructure-specific operations.
- Enforce the configured execution isolation.
- Return a stable operation reference.
- Report process state without interpreting platform-level business policies.
- Distinguish confirmed termination from uncertain outcomes.

The initial implementation will use a Docker-based adapter.

Alternative adapters may be introduced later without changing the public ExecutionController interface.

### 7.2 AdapterExecutionState

```python
class AdapterExecutionStatus(Enum):
    CREATED = auto()
    RUNNING = auto()
    SUCCEEDED = auto()
    FAILED = auto()
    STOPPING = auto()
    STOPPED = auto()
    NOT_FOUND = auto()
    UNKNOWN = auto()
```

```python
@dataclass(frozen=True)
class AdapterExecutionState:
    status: AdapterExecutionStatus
    exit_code: int | None
    observed_at: datetime
```

`NOT_FOUND` does not necessarily prove successful termination. The adapter or recovery process must determine whether the underlying operation can be safely considered stopped.

### 7.3 AdapterExecutionResult

```python
@dataclass(frozen=True)
class AdapterExecutionResult:
    status: AdapterExecutionStatus
    exit_code: int | None
    output_reference: str | None
    error_code: str | None
```

Adapter-specific status values must be mapped to platform execution statuses by the ExecutionController implementation.

## 8. Resource Coordination Interface

ExecutionController must coordinate resource allocation through ResourceManager.

It must not implement an independent resource budget or maintain a competing resource reservation authority.

The following is a conceptual dependency contract. The concrete method signatures must remain aligned with the approved ResourceManager specification.

```python
class ResourceManagerPort(Protocol):

    def reserve(
        self,
        execution_id: str,
        requirements: Mapping[str, object]
    ) -> str:
        """Reserve resources and return a reservation identifier."""
        ...

    def release(
        self,
        reservation_id: str
    ) -> None:
        """Release a confirmed reservation."""
        ...

    def get_reservation_status(
        self,
        reservation_id: str
    ) -> "ReservationStatus":
        """Retrieve the reservation status."""
        ...
```

ExecutionController is responsible for coordinating reservation requests and associating reservations with executions.

ResourceManager remains responsible for:

- Global resource budgets.
- Resource availability.
- Reservation consistency.
- Resource limits.
- Reservation lifecycle.

Resources must not be released while an execution may still be consuming them, unless ResourceManager and the relevant infrastructure reconciliation process establish that release is safe.

## 9. Workspace Coordination Interface

ExecutionController depends on WorkspaceManager for workspace preparation and lifecycle coordination.

It must not create an independent workspace-management implementation.

The following represents the conceptual dependency required by ExecutionController:

```python
class WorkspaceManagerPort(Protocol):

    def prepare_for_execution(
        self,
        workspace_id: str,
        execution_id: str
    ) -> None:
        """Prepare an existing workspace for an execution."""
        ...

    def finalize_execution(
        self,
        workspace_id: str,
        execution_id: str
    ) -> None:
        """Finalize workspace-specific execution handling."""
        ...
```

WorkspaceManager remains responsible for:

- Workspace creation and deletion.
- Isolation.
- Workspace ownership and lifecycle.
- Filesystem and project boundaries.
- Workspace-specific cleanup policies.

The exact contract must be reconciled with the approved WorkspaceManager interfaces before implementation.

## 10. Monitoring Interface

### 10.1 ExecutionMonitor

Responsible for observing active executions and reporting their state.

```python
class ExecutionMonitor(Protocol):

    def inspect_active_executions(self) -> int:
        """Inspect active executions and return the number inspected."""
        ...

    def inspect_execution(
        self,
        execution_id: str
    ) -> ExecutionSnapshot:
        """Inspect and update the observed execution state."""
        ...
```

Monitoring must support:

- Detecting completed processes.
- Detecting failed processes.
- Detecting timeout conditions.
- Detecting unexpected process termination.
- Identifying uncertain execution outcomes.
- Recording lifecycle changes.

Monitoring must not assume that an execution has stopped simply because it has stopped responding.

## 11. Recovery Interface

### 11.1 ExecutionRecoveryService

Responsible for reconciling persisted execution records with the actual infrastructure state after interruptions or platform restarts.

```python
class ExecutionRecoveryService(Protocol):

    def recover(self) -> int:
        """Reconcile persisted executions and return the number inspected."""
        ...

    def reconcile_execution(
        self,
        execution_id: str
    ) -> ExecutionSnapshot:
        """Reconcile one execution against its underlying infrastructure state."""
        ...
```

Recovery must:

1. Identify executions that were active when the platform stopped.
2. Inspect their underlying operation references.
3. Reconcile persisted and observed states.
4. Preserve uncertain outcomes as `UNKNOWN`.
5. Avoid automatic retries when the previous outcome is uncertain.
6. Coordinate resource reservation reconciliation with ResourceManager.
7. Coordinate workspace reconciliation with WorkspaceManager.

Recovery must not blindly restart a process because the platform did not persist its completion.

## 12. Persistence Interfaces

### 12.1 ExecutionRepository

Responsible for persisting execution records and retrieving their current state.

```python
class ExecutionRepository(Protocol):

    def save(
        self,
        snapshot: ExecutionSnapshot
    ) -> None:
        """Persist an execution snapshot."""
        ...

    def get(
        self,
        execution_id: str
    ) -> ExecutionSnapshot | None:
        """Retrieve an execution snapshot."""
        ...

    def list(
        self,
        task_id: str | None = None,
        project_id: str | None = None,
        status: ExecutionStatus | None = None,
    ) -> list[ExecutionSnapshot]:
        """Retrieve execution snapshots matching the filters."""
        ...
```

The repository must support:

- Durable execution state.
- Execution history.
- Retrieval by execution identifier.
- Filtering by task, project and status.
- Consistent persistence of lifecycle changes.

The implementation must prevent concurrent state updates from silently overwriting newer execution states.

The repository does not own resource reservations or workspace state.

## 13. Error Handling

ExecutionController operations must expose controlled platform errors.

The implementation must use the platform's established error contracts rather than introducing an unrelated error hierarchy.

Representative error conditions include:

| Condition | Expected behavior |
|---|---|
| Invalid execution request | Reject admission |
| Unsupported execution type | Reject admission |
| Unknown execution identifier | Return not found or controlled error, according to the operation contract |
| Resource reservation failure | Do not start execution |
| Workspace preparation failure | Do not start execution |
| Adapter startup failure | Record execution failure |
| Cancellation failure | Preserve the actual observed state |
| Timeout | Record timeout and inspect termination |
| Infrastructure observation failure | Preserve uncertainty |
| Persistence failure | Prevent unsafe continuation where state durability is required |

Errors must contain sufficient diagnostic information without exposing secrets, credentials or sensitive environment data.

## 14. Execution Lifecycle and Retry Semantics

Each call to `submit` creates a new technical execution with a unique `execution_id`.

A logical task may have multiple execution attempts.

When a retry is accepted:

- A new execution is created.
- `previous_execution_id` links it to the previous attempt.
- The previous execution record remains immutable as historical evidence.
- The task and workflow components retain responsibility for deciding whether another attempt is appropriate.

ExecutionController must verify that the previous execution is no longer active or uncertain before allowing a potentially duplicating execution to start.

ExecutionController does not independently decide whether a task should be retried.

A timeout, cancellation request or unknown outcome must not be interpreted as permission to repeat the operation.

## 15. Dependencies and Ownership

| Component | Responsibility | ExecutionController interaction |
|---|---|---|
| Orchestrator | Authorization and coordination | Receives authorized execution requests through the platform flow |
| WorkflowCoordinator | Logical workflow progression | Provides task readiness and workflow coordination |
| AgentManager | Agent invocation lifecycle | Coordinates agent execution when required by the workflow |
| ToolManager | Individual authorized tool execution | Remains responsible for tool invocation |
| ResourceManager | Resource budgets and reservations | Requests and reconciles reservations |
| WorkspaceManager | Workspace lifecycle and isolation | Requests workspace preparation and finalization |
| ExecutionAdapter | Infrastructure execution | Starts, inspects and terminates technical processes |
| ExecutionRepository | Execution persistence | Stores execution state and history |

ExecutionController must not bypass these ownership boundaries.

## 16. MVP Implementation Scope

The initial implementation must provide:

- ExecutionController public interface.
- Execution admission validation.
- Pending execution scheduling.
- Execution lifecycle management.
- Docker execution adapter.
- ResourceManager coordination.
- WorkspaceManager coordination.
- Execution monitoring.
- Cancellation requests.
- Timeout handling.
- Persistent execution state.
- Startup recovery and reconciliation.
- Execution history and result retrieval.

The following are outside the initial scope:

- Kubernetes orchestration.
- Distributed scheduling.
- Dynamic adapter discovery.
- Automatic horizontal scaling.
- Multi-host execution coordination.
- Advanced scheduling optimization.
- Automatic retry of uncertain operations.

## 17. Interface Evolution

All public contracts must evolve under the platform's contract-versioning policy.

Changes to public interfaces must consider:

- Existing component dependencies.
- Persisted execution records.
- Backward compatibility.
- Migration requirements.
- Test coverage.
- Documentation updates.

Infrastructure-specific changes must not unnecessarily propagate into public domain contracts.

Changes affecting execution lifecycle semantics require particular care because they influence recovery, resource safety and retry behavior.

## 18. Open Implementation Considerations

The following details should be resolved during implementation design without changing the established architectural boundaries:

1. Exact resource requirement structure and reservation contract alignment.
2. Exact WorkspaceManager preparation and finalization contract.
3. Complete execution state transition matrix.
4. Output and log storage strategy.
5. Docker operation reference format and reconciliation behavior.
6. Concurrency control and persistence transaction boundaries.
7. Execution event publication and integration with the platform Event Log.

These details must be resolved against the corresponding component specifications rather than independently redefining shared contracts.

---

**End of document**