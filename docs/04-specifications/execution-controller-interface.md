# ExecutionController — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/execution-controller-interface.md`  
**Version:** 0.2  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the public interfaces and principal data contracts of the `ExecutionController` component.

It translates the responsibilities described in `execution-controller-design.md` into implementation-oriented contracts.

The specification establishes:

- ExecutionController's public API.
- Execution request and result structures.
- Execution lifecycle and status contracts.
- Scheduling and cancellation interfaces.
- ResourceManager coordination.
- WorkspaceManager coordination.
- Execution adapter contracts.
- Monitoring and recovery interfaces.
- Persistence requirements.
- Termination evidence handling.
- Error handling expectations.

The interfaces support an initial implementation using Python, SQLite and Docker, while preserving the possibility of alternative execution adapters.

This version aligns the ResourceManager and WorkspaceManager dependency contracts with their approved public specifications.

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
9. **Adapter isolation:** Docker-specific details must remain outside public ExecutionController contracts.
10. **Resource safety:** An execution must not start before its mandatory resource reservation is confirmed.
11. **Workspace isolation:** An execution must not start before workspace preparation is confirmed.
12. **Evidence-based finalization:** Resources and workspace access must be released only through the corresponding approved contracts and sufficient evidence.
13. **Explicit uncertainty:** `TIMED_OUT` and `UNKNOWN` do not establish that a process has stopped.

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

Terminal outcomes:

- `SUCCEEDED`
- `FAILED`
- `CANCELLED`
- `TIMED_OUT`

`UNKNOWN` represents an execution whose actual outcome cannot currently be established.

Although `TIMED_OUT` is a terminal execution outcome from the scheduling and reporting perspective, it does not necessarily establish process termination.

Neither `TIMED_OUT` nor `UNKNOWN` is sufficient evidence for resource release or workspace finalization.

### 3.2 ExecutionType

```python
class ExecutionType(Enum):
    COMMAND = auto()
    BUILD = auto()
    TEST = auto()
    INSTALL = auto()
    SCRIPT = auto()
```

The execution type identifies the kind of technical operation being requested.

It does not define authorization policy.

### 3.3 ExecutionPriority

```python
class ExecutionPriority(Enum):
    LOW = auto()
    NORMAL = auto()
    HIGH = auto()
    CRITICAL = auto()
```

Priority influences scheduling decisions but never overrides:

- Authorization.
- Approval requirements.
- Emergency Stop restrictions.
- Resource limits.
- Workspace isolation requirements.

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

    resource_requirements: "ResourceRequirements"

    correlation_id: str

    previous_execution_id: str | None = None
```

Notes:

- `task_id` identifies the logical task associated with the execution.
- `project_id` identifies the project.
- `workspace_id` identifies the workspace managed by WorkspaceManager.
- `command` and `arguments` describe the requested operation.
- `environment` contains execution-specific environment variables, subject to configuration and secret-handling policies.
- `resource_requirements` uses the typed contract defined by ResourceManager.
- `correlation_id` enables tracing across platform components.
- `previous_execution_id` links a new execution attempt to a previous execution when applicable.

The request must not contain credentials or secrets in plain text.

Secret resolution must use the platform's secret-management mechanisms.

The request is an execution input, not an authorization grant.

Authorization and application-level business validation must be performed by their responsible components before execution begins.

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

    resource_reservation_id: str | None

    previous_execution_id: str | None

    operation_reference: str | None

    exit_code: int | None

    error_code: str | None

    correlation_id: str
```

`resource_reservation_id` identifies the reservation associated with this execution.

It is populated when ResourceManager confirms a reservation.

It must remain available for recovery and safe release coordination.

`operation_reference` identifies the underlying process or container when available.

Its value is an infrastructure reference, not a public identifier to be interpreted by other business components.

Snapshots are historical observations.

Updating an execution creates a new persisted state; previously recorded lifecycle events must not be silently rewritten.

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

- `PENDING` → `RESERVED`
- `RESERVED` → `PREPARING`
- `PREPARING` → `RUNNING`
- `RUNNING` → `SUCCEEDED`
- `RUNNING` → `FAILED`
- `RUNNING` → `CANCEL_REQUESTED`
- `CANCEL_REQUESTED` → `CANCELLING`
- `CANCELLING` → `CANCELLED`
- `RUNNING` → `TIMED_OUT`
- A state with an unrecoverable observation gap → `UNKNOWN`, when appropriate.

This list is illustrative.

The implementation must define the complete transition matrix, including startup failures, preparation failures and recovery transitions.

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
        execution_id: str,
        workspace_access: "WorkspaceExecutionAccess"
    ) -> str:
        """Start an execution using controlled workspace access."""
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

    def get_termination_evidence(
        self,
        operation_reference: str
    ) -> "AdapterTerminationEvidence | None":
        """Return trusted evidence when process termination is confirmed."""
        ...
```

The adapter must:

- Encapsulate infrastructure-specific operations.
- Enforce the configured execution isolation.
- Return a stable operation reference.
- Report process state without interpreting platform-level business policies.
- Distinguish confirmed termination from uncertain outcomes.
- Resolve workspace access through a trusted infrastructure boundary.
- Enforce the requested workspace access mode.
- Never accept an unrestricted host filesystem path as a substitute for the workspace access descriptor.
- Produce termination evidence only when the underlying process is confirmed stopped.

The initial implementation will use a Docker-based adapter.

Alternative adapters may be introduced later without changing the public ExecutionController interface.

### 7.2 AdapterExecutionStatus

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

### 7.3 AdapterExecutionState

```python
@dataclass(frozen=True)
class AdapterExecutionState:

    status: AdapterExecutionStatus

    exit_code: int | None

    observed_at: datetime
```

`NOT_FOUND` does not necessarily prove successful termination.

The adapter or recovery process must determine whether the underlying operation can be safely considered stopped.

### 7.4 AdapterExecutionResult

```python
@dataclass(frozen=True)
class AdapterExecutionResult:

    status: AdapterExecutionStatus

    exit_code: int | None

    output_reference: str | None

    error_code: str | None
```

Adapter-specific status values must be mapped to platform execution statuses by the ExecutionController implementation.

### 7.5 AdapterTerminationEvidence

Represents evidence produced by the trusted execution infrastructure when termination is confirmed.

```python
@dataclass(frozen=True)
class AdapterTerminationEvidence:

    evidence_reference: str

    evidence_type: str

    observed_at: datetime

    execution_status: ExecutionStatus
```

Invariants:

1. All fields are required.
2. `evidence_reference` identifies evidence produced by a trusted adapter or infrastructure boundary.
3. `evidence_type` identifies an explicitly supported evidence category.
4. `observed_at` is timezone-aware.
5. `execution_status` must represent an observed execution outcome.
6. The evidence must establish that the underlying process can no longer consume execution resources or modify the workspace.
7. `TIMED_OUT` alone is not sufficient.
8. `UNKNOWN` is never sufficient.
9. `NOT_FOUND` at the infrastructure boundary is not sufficient without additional reconciliation.
10. Caller-provided strings must never be treated as trusted termination evidence.

The exact evidence catalogue and verification mechanism must be finalized with the execution adapter implementation and the corresponding ResourceManager and WorkspaceManager integrations.

ExecutionController is responsible for translating verified adapter evidence into the specific evidence contracts required by those components.

It must not fabricate evidence or change its meaning during translation.

## 8. Resource Coordination Interface

ExecutionController coordinates resource allocation through ResourceManager.

It must not implement an independent resource budget or maintain a competing resource reservation authority.

The concrete dependency contract uses the approved ResourceManager domain types.

### 8.1 ResourceManagerPort

```python
class ResourceManagerPort(Protocol):

    def reserve(
        self,
        request: "ResourceReservationRequest"
    ) -> "ResourceReservationResult":
        """Request an atomic resource reservation."""
        ...

    def release(
        self,
        request: "ResourceReleaseRequest"
    ) -> "ResourceReleaseResult":
        """Request safe release of a reservation."""
        ...

    def get_reservation_status(
        self,
        query: "ResourceReservationStatusQuery"
    ) -> "ResourceReservationStatusResult":
        """Retrieve the current reservation status."""
        ...
```

The port uses the exact contracts defined in:

`docs/04-specifications/resource-manager-interface.md`

It intentionally exposes only the operations required by ExecutionController.

It does not expose budget configuration or internal resource accounting.

### 8.2 Reservation coordination

ExecutionController must:

1. Build a `ResourceReservationRequest` using the exact execution identity.
2. Include the project identifier and typed `ResourceRequirements`.
3. Submit the request through ResourceManagerPort.
4. Persist the returned reservation identifier when a reservation is confirmed.
5. Avoid process startup until mandatory resource allocation is confirmed.
6. Preserve the reservation reference during execution recovery.
7. Request release using the exact reservation and execution identities.
8. Preserve uncertainty when reservation or release outcomes are not confirmed.

The following distinctions must be maintained:

- A reservation request being accepted is not the same as a confirmed reservation.
- A reservation being confirmed is not proof that Docker successfully enforced the required limits.
- A release request being accepted is not the same as a confirmed release.

### 8.3 Safe release

A release request must use `ResourceReleaseRequest` and its associated `ResourceReleaseEvidence`.

ExecutionController must obtain trusted evidence from its execution infrastructure or an authorized reconciliation process.

It must not:

- Release resources merely because cancellation was requested.
- Release resources merely because a timeout was recorded.
- Release resources while a process may still be consuming them.
- Treat an unknown reservation outcome as released.
- Repeat an uncertain release operation with a new identity.

ResourceManager remains responsible for the final reservation lifecycle and accounting decision.

### 8.4 Resource enforcement

ExecutionController coordinates application of the relevant resource limits through its execution adapter.

A confirmed reservation does not prove that the infrastructure applied the required limits.

If enforcement cannot be confirmed, execution startup must be prevented or the execution must enter the appropriate controlled failure or uncertainty state.

## 9. Workspace Coordination Interface

ExecutionController depends on WorkspaceManager for workspace preparation and lifecycle coordination.

It must not create an independent workspace-management implementation.

The concrete dependency contract uses the exact contracts defined in:

`docs/04-specifications/workspace-manager-interface.md`

### 9.1 WorkspaceManagerPort

```python
class WorkspaceManagerPort(Protocol):

    def prepare_for_execution(
        self,
        request: "WorkspacePreparationRequest"
    ) -> "WorkspacePreparationResult":
        """Prepare a workspace and return controlled execution access."""
        ...

    def finalize_execution(
        self,
        request: "WorkspaceFinalizationRequest"
    ) -> "WorkspaceFinalizationResult":
        """Finalize workspace use after confirmed execution termination."""
        ...

    def mark_execution_uncertain(
        self,
        request: "WorkspaceExecutionUncertaintyRequest"
    ) -> "WorkspaceExecutionUncertaintyResult":
        """Preserve the workspace as unavailable when execution outcome is uncertain."""
        ...
```

The port intentionally exposes only the operations required by ExecutionController.

It does not expose:

- Workspace creation.
- Workspace listing.
- Retention administration.
- Workspace cleanup.
- Physical storage operations.

Those operations remain part of the public WorkspaceManager application interface and their authorized callers.

### 9.2 Preparation

ExecutionController must:

1. Submit a `WorkspacePreparationRequest` containing the exact workspace and execution identities.
2. Include the project identifier and task identifier.
3. Specify the requested access mode.
4. Include an idempotency key and correlation identifier.
5. Wait for a confirmed `COMPLETED` result.
6. Verify that the result contains a valid workspace snapshot and `WorkspaceExecutionAccess`.
7. Pass the access descriptor to the execution adapter.
8. Start the process only after all other execution prerequisites are satisfied.

The following results must prevent process startup:

- `PENDING`
- `FAILED`
- `UNKNOWN`

An uncertain preparation must be reconciled through the original operation identity.

ExecutionController must not request another preparation using a new identity merely because the first result was uncertain.

### 9.3 Workspace access

`WorkspaceExecutionAccess` is the approved access descriptor returned by WorkspaceManager.

It identifies:

- Workspace.
- Execution.
- Opaque access reference.
- Access mode.
- Workspace version.

ExecutionController passes this descriptor to the trusted execution adapter.

It must not:

- Resolve the descriptor into a host filesystem path itself.
- Expose the access reference to an agent as an unrestricted storage location.
- Replace the descriptor with a manually constructed path.
- Reuse the descriptor for another execution.
- Modify its access mode.

The adapter is responsible for resolving the reference through the trusted infrastructure boundary and enforcing the specified access mode.

### 9.4 Finalization

After process termination is confirmed, ExecutionController:

1. Obtains trusted `AdapterTerminationEvidence`.
2. Maps the verified evidence into `WorkspaceExecutionEvidence`.
3. Creates a `WorkspaceFinalizationRequest`.
4. Includes the exact workspace and execution identities.
5. Includes the evidence, idempotency key and correlation identifier.
6. Requests finalization through WorkspaceManagerPort.
7. Reconciles pending or unknown outcomes without making the workspace available prematurely.

The workspace must not be considered available merely because the process returned an exit code or the execution record became terminal.

WorkspaceManager remains responsible for invalidating access references and releasing the exclusive workspace association.

### 9.5 Uncertain execution outcome

If ExecutionController cannot establish process termination:

1. It must not request successful workspace finalization.
2. It must not provide fabricated termination evidence.
3. It submits a `WorkspaceExecutionUncertaintyRequest`.
4. It preserves the original workspace and execution identities.
5. It reconciles the result using the original operation identity.
6. It prevents another execution from using the workspace until safe reconciliation completes.

A `TIMED_OUT` execution must follow this procedure unless termination is independently confirmed.

### 9.6 Responsibility boundary

WorkspaceManager remains responsible for:

- Workspace creation and deletion.
- Isolation.
- Workspace ownership and lifecycle.
- Filesystem and project boundaries.
- Workspace-specific retention and cleanup policies.
- Access-reference creation and revocation.

ExecutionController remains responsible for:

- Technical process lifecycle.
- Execution scheduling.
- Resource coordination.
- Process termination observation.
- Supplying trusted termination evidence.
- Coordinating the workspace's use by the execution.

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
- Obtaining termination evidence when available.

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
2. Inspect their persisted state.
3. Inspect their underlying operation references.
4. Reconcile persisted and observed states.
5. Preserve uncertain outcomes as `UNKNOWN`.
6. Avoid automatic retries when the previous outcome is uncertain.
7. Coordinate resource reservation reconciliation with ResourceManager.
8. Coordinate workspace reconciliation with WorkspaceManager.
9. Preserve reservation identifiers and workspace associations.
10. Obtain trusted termination evidence before requesting resource release or workspace finalization.
11. Avoid repeating uncertain operations with new idempotency identities.
12. Persist reconciliation results.

Recovery must not blindly restart a process because the platform did not persist its completion.

### 11.2 Resource recovery

Recovery must inspect the reservation associated with the execution through `ResourceManagerPort`.

It must preserve uncertainty when:

- Reservation creation outcome is unknown.
- Release outcome is unknown.
- Infrastructure termination cannot be established.

ResourceManager remains responsible for reservation reconciliation and accounting.

ExecutionController must not modify ResourceManager's internal accounting.

### 11.3 Workspace recovery

Recovery must inspect the workspace association through the WorkspaceManager integration.

It must preserve uncertainty when:

- Preparation outcome is unknown.
- Finalization outcome is unknown.
- Process termination cannot be established.
- The workspace access state cannot be established.

WorkspaceManager remains responsible for workspace reconciliation and physical storage safety.

ExecutionController must not directly modify workspace metadata or physical storage.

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
- Persistence of the associated resource reservation identifier.
- Preservation of workspace and execution associations.

The implementation must prevent concurrent state updates from silently overwriting newer execution states.

The repository does not own resource reservations or workspace state.

### 12.2 Reservation reference persistence

The confirmed `reservation_id` must be persisted before process startup.

The reference must survive:

- Execution lifecycle transitions.
- Platform restart.
- Monitoring failures.
- Cancellation.
- Recovery.
- Final result persistence.

The reference is historical execution metadata. It does not grant permission to modify or release a reservation independently of ResourceManager.

### 12.3 Workspace access persistence

The access descriptor is an execution-scoped capability and must not be treated as a permanent workspace property.

The implementation must not expose or persist it as unrestricted filesystem access.

If persistence is necessary for infrastructure recovery, it must follow the platform's security and secret-handling requirements.

A new execution must obtain its own access descriptor through WorkspaceManager.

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
| Resource reservation unknown | Preserve uncertainty; do not start execution |
| Resource enforcement failure | Do not start execution |
| Workspace preparation failure | Do not start execution |
| Workspace preparation unknown | Preserve uncertainty; do not start execution |
| Invalid workspace access descriptor | Reject execution startup |
| Adapter startup failure | Record execution failure and reconcile acquired dependencies |
| Cancellation failure | Preserve the actual observed state |
| Timeout | Record timeout and inspect termination |
| Infrastructure observation failure | Preserve uncertainty |
| Resource release failure | Preserve reservation state and reconcile |
| Workspace finalization failure | Preserve workspace association and reconcile |
| Persistence failure | Prevent unsafe continuation where state durability is required |

Errors must contain sufficient diagnostic information without exposing secrets, credentials, access references or sensitive environment data.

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

A retry is a new technical execution, not a continuation or mutation of the previous execution record.

## 15. Dependencies and Ownership

| Component | Responsibility | ExecutionController interaction |
|---|---|---|
| Orchestrator | Authorization and coordination | Receives authorized execution requests through the platform flow |
| WorkflowCoordinator | Logical workflow progression | Provides task readiness and workflow coordination |
| AgentManager | Agent invocation lifecycle | Coordinates agent execution when required by the workflow |
| ToolManager | Individual authorized tool execution | Remains responsible for tool invocation |
| ResourceManager | Resource budgets and reservations | Requests, queries and reconciles reservations through approved contracts |
| WorkspaceManager | Workspace lifecycle and isolation | Requests preparation, finalization and uncertainty reporting through approved contracts |
| ExecutionAdapter | Infrastructure execution | Starts, inspects and terminates technical processes |
| ExecutionRepository | Execution persistence | Stores execution state, reservation references and history |

ExecutionController must not bypass these ownership boundaries.

## 16. MVP Implementation Scope

The initial implementation must provide:

- ExecutionController public interface.
- Execution admission validation.
- Pending execution scheduling.
- Execution lifecycle management.
- Docker execution adapter.
- ResourceManager coordination using approved typed contracts.
- WorkspaceManager coordination using approved typed contracts.
- Controlled workspace access descriptor handling.
- Trusted termination evidence handling.
- Execution monitoring.
- Cancellation requests.
- Timeout handling.
- Persistent execution state.
- Reservation reference persistence.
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

Changes to ResourceManager or WorkspaceManager contracts must be reflected in the corresponding dependency ports without redefining their domain types.

## 18. Open Implementation Considerations

The following details should be resolved during implementation design without changing the established architectural boundaries:

1. Exact execution state transition matrix.
2. Exact resource requirement validation and mapping from execution configuration.
3. Exact termination evidence catalogue shared with ResourceManager and WorkspaceManager.
4. Exact verification mechanism for termination evidence.
5. Exact Docker operation reference format and reconciliation behavior.
6. Exact workspace access-reference resolution mechanism inside the adapter.
7. Exact Docker volume or mount configuration for `READ_ONLY` and `READ_WRITE`.
8. Exact handling of reservation release when execution startup fails before a process is created.
9. Exact ordering and recovery protocol for workspace finalization and resource release.
10. Output and log storage strategy.
11. Concurrency control and persistence transaction boundaries.
12. Execution event publication and integration with the platform Event Log.
13. Exact persistence and security policy for execution-scoped access descriptors.
14. Exact handling of partial failures after resource reservation or workspace preparation.

These details must be resolved against the corresponding component specifications rather than independently redefining shared contracts.

## 19. Related Documents

- `docs/03-architecture/components.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/05-quality/execution-controller-test-strategy.md`
- `docs/03-architecture/resource-manager-design.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- Platform error contracts.
- Platform configuration contracts.
- Transactional Outbox and Event Log specifications.

## 20. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial interface specification |
| 0.2 | 2026-12-21 | Aligned ResourceManager and WorkspaceManager dependency contracts; introduced controlled workspace access, reservation reference persistence and termination evidence handling |