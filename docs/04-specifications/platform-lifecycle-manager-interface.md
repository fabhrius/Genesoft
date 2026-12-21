# PlatformLifecycleManager — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/platform-lifecycle-manager-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Related architecture:** `docs/03-architecture/platform-lifecycle-manager-design.md`

---

## 1. Purpose

This document defines the public interfaces, internal contracts and principal data structures of `PlatformLifecycleManager`.

It translates the approved architectural design into implementation-oriented contracts.

The specification establishes:

- Platform lifecycle operations.
- Platform lifecycle states and transitions.
- Component lifecycle contracts.
- Component registration and dependency declarations.
- Startup coordination.
- Recovery coordination.
- Readiness evaluation.
- Degraded operation reporting.
- Controlled shutdown.
- Emergency Stop integration.
- Lifecycle persistence and recovery.
- Event publication.
- Error handling, concurrency and idempotency.
- Integration boundaries with other platform components.

The initial implementation targets Python and SQLite.

The contracts must preserve dependency inversion and must not expose database, filesystem or infrastructure-specific implementation details.

## 2. Scope and Ownership

### 2.1 PlatformLifecycleManager responsibilities

PlatformLifecycleManager owns:

- Platform startup coordination.
- Platform recovery coordination.
- Platform lifecycle state.
- Component lifecycle registration.
- Dependency-aware initialization and shutdown ordering.
- Readiness evaluation.
- Degraded capability reporting.
- Controlled platform shutdown.
- Lifecycle operation tracking.
- Platform lifecycle diagnostics.

### 2.2 Explicit exclusions

| Responsibility | Authoritative owner |
|---|---|
| User and agent authorization | Orchestrator |
| Emergency Stop activation and recovery | Orchestrator / EmergencyStopController |
| Admission and authorization of operational requests | Orchestrator |
| Project lifecycle | WorkflowService / WorkflowCoordinator |
| Task lifecycle | TaskService |
| Technical execution lifecycle | ExecutionController |
| Resource accounting and reservations | ResourceManager |
| Workspace lifecycle and cleanup | WorkspaceManager |
| Secret storage, delivery and recovery | SecretManager |
| Event persistence and delivery | Event Infrastructure |
| Configuration resolution and validation | Configuration Management |
| Provider request lifecycle | LLMService |
| Agent invocation lifecycle | AgentManager |
| Artifact persistence and recovery | ArtifactRepository |
| Git operations and recovery | GitService |

PlatformLifecycleManager coordinates these components exclusively through defined contracts.

It must not access their repositories or databases directly.

## 3. Common Contract Conventions

Unless explicitly stated otherwise:

1. Contract objects are immutable.
2. Identifiers are opaque, non-empty strings.
3. Timestamps are timezone-aware `datetime` values.
4. Collections are immutable tuples or read-only mappings.
5. Public methods return structured results.
6. Infrastructure exceptions must not leak through public interfaces.
7. Asynchronous operations use `async` methods.
8. Read-only queries over persisted local information may be synchronous where appropriate.
9. Every lifecycle operation preserves its operation and correlation identifiers.
10. Unknown outcomes remain explicit.
11. A timeout does not prove that an operation or process has terminated.
12. A lifecycle result does not replace the authoritative state of the component involved.

A frozen dataclass alone does not guarantee immutability of nested mappings or collections. Implementations must enforce effective immutability.

## 4. Domain Enumerations

### 4.1 PlatformLifecycleState

Represents the current operational lifecycle state of the platform.

```python
from enum import Enum


class PlatformLifecycleState(str, Enum):
    STOPPED = "STOPPED"
    STARTING = "STARTING"
    RECOVERING = "RECOVERING"
    READY = "READY"
    DEGRADED = "DEGRADED"
    STOPPING = "STOPPING"
    FAILED = "FAILED"
```

Emergency Stop is deliberately excluded. It is an independent safety condition owned by Orchestrator.

### 4.2 LifecycleOperationType

Identifies the type of platform lifecycle operation.

```python
class LifecycleOperationType(str, Enum):
    STARTUP = "STARTUP"
    RECOVERY = "RECOVERY"
    SHUTDOWN = "SHUTDOWN"
```

### 4.3 LifecycleOperationStatus

Represents the outcome of a platform lifecycle operation.

```python
class LifecycleOperationStatus(str, Enum):
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    COMPLETED = "COMPLETED"
    DEGRADED = "DEGRADED"
    FAILED = "FAILED"
    INCOMPLETE = "INCOMPLETE"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `PENDING`: The operation has been registered but has not started.
- `RUNNING`: The operation is being processed.
- `COMPLETED`: The requested lifecycle operation completed successfully.
- `DEGRADED`: The operation completed with explicitly restricted capabilities.
- `FAILED`: A confirmed critical failure prevents successful completion.
- `INCOMPLETE`: The operation did not satisfy its completion conditions.
- `UNKNOWN`: The operation outcome cannot currently be established.

`INCOMPLETE` and `UNKNOWN` must not be interpreted as successful completion.

### 4.4 LifecycleStage

Identifies the current stage of a lifecycle operation.

```python
class LifecycleStage(str, Enum):
    NOT_STARTED = "NOT_STARTED"

    VALIDATING_CONFIGURATION = "VALIDATING_CONFIGURATION"
    VERIFYING_INFRASTRUCTURE = "VERIFYING_INFRASTRUCTURE"
    INITIALIZING_COMPONENTS = "INITIALIZING_COMPONENTS"

    RECOVERING_COMPONENTS = "RECOVERING_COMPONENTS"
    EVALUATING_READINESS = "EVALUATING_READINESS"

    STOPPING_NEW_WORK = "STOPPING_NEW_WORK"
    HANDLING_ACTIVE_OPERATIONS = "HANDLING_ACTIVE_OPERATIONS"
    PERSISTING_STATE = "PERSISTING_STATE"
    CLOSING_COMPONENTS = "CLOSING_COMPONENTS"

    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
```

The stage identifies coordination progress. It does not replace the internal state of an individual component.

### 4.5 ComponentLifecycleState

Represents the state reported by a registered component.

```python
class ComponentLifecycleState(str, Enum):
    NOT_INITIALIZED = "NOT_INITIALIZED"
    INITIALIZING = "INITIALIZING"
    INITIALIZED = "INITIALIZED"

    RECOVERING = "RECOVERING"
    RECOVERED = "RECOVERED"

    READY = "READY"
    DEGRADED = "DEGRADED"

    STOPPING = "STOPPING"
    STOPPED = "STOPPED"

    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

These values describe the component's lifecycle report. The component remains authoritative for its actual internal state.

### 4.6 ComponentRecoveryStatus

```python
class ComponentRecoveryStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DEGRADED = "DEGRADED"
    INTERVENTION_REQUIRED = "INTERVENTION_REQUIRED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` means that the component cannot currently establish the outcome of its recovery operation.

`INTERVENTION_REQUIRED` means that safe automatic recovery cannot proceed without an external decision or action.

### 4.7 ComponentShutdownStatus

```python
class ComponentShutdownStatus(str, Enum):
    NOT_STARTED = "NOT_STARTED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    INCOMPLETE = "INCOMPLETE"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

A component must not report `COMPLETED` when its shutdown conditions remain unverified.

### 4.8 ReadinessStatus

```python
class ReadinessStatus(str, Enum):
    NOT_EVALUATED = "NOT_EVALUATED"
    NOT_READY = "NOT_READY"
    READY = "READY"
    DEGRADED = "DEGRADED"
```

### 4.9 LifecycleErrorCode

```python
class LifecycleErrorCode(str, Enum):
    INVALID_LIFECYCLE_REQUEST = "INVALID_LIFECYCLE_REQUEST"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"

    OPERATION_ALREADY_RUNNING = "OPERATION_ALREADY_RUNNING"
    OPERATION_NOT_FOUND = "OPERATION_NOT_FOUND"
    OPERATION_OUTCOME_UNKNOWN = "OPERATION_OUTCOME_UNKNOWN"

    CONFIGURATION_INVALID = "CONFIGURATION_INVALID"
    INFRASTRUCTURE_UNAVAILABLE = "INFRASTRUCTURE_UNAVAILABLE"

    COMPONENT_NOT_FOUND = "COMPONENT_NOT_FOUND"
    COMPONENT_INITIALIZATION_FAILED = "COMPONENT_INITIALIZATION_FAILED"
    COMPONENT_RECOVERY_FAILED = "COMPONENT_RECOVERY_FAILED"
    COMPONENT_SHUTDOWN_FAILED = "COMPONENT_SHUTDOWN_FAILED"

    DEPENDENCY_NOT_SATISFIED = "DEPENDENCY_NOT_SATISFIED"
    READINESS_NOT_SATISFIED = "READINESS_NOT_SATISFIED"

    EMERGENCY_STOP_ACTIVE = "EMERGENCY_STOP_ACTIVE"
    INTERVENTION_REQUIRED = "INTERVENTION_REQUIRED"

    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"

    INTERNAL_ERROR = "INTERNAL_ERROR"
```

Errors use the platform's common `PlatformError` representation.

Error codes identify failure categories. Consumers must not classify failures by parsing descriptive messages.

## 5. Core Data Contracts

### 5.1 LifecycleOperationMetadata

Provides metadata shared by lifecycle operations.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class LifecycleOperationMetadata:
    operation_id: str
    idempotency_key: str
    correlation_id: str
    requested_at: datetime
```

Semantics:

- `operation_id` identifies the lifecycle operation.
- `idempotency_key` identifies a logical request.
- `correlation_id` connects related lifecycle actions and diagnostics.
- `requested_at` records the request timestamp.

The identity of a repeated request must be evaluated together with its effective request data.

Reusing an idempotency key with different request data must be rejected.

### 5.2 LifecycleOperationSnapshot

Represents a persisted lifecycle operation.

```python
@dataclass(frozen=True)
class LifecycleOperationSnapshot:
    metadata: LifecycleOperationMetadata
    operation_type: LifecycleOperationType
    status: LifecycleOperationStatus
    stage: LifecycleStage
    platform_state: PlatformLifecycleState

    started_at: datetime | None
    completed_at: datetime | None

    component_outcomes: tuple["ComponentLifecycleOutcome", ...]
    errors: tuple["PlatformError", ...]
    unresolved_requirements: tuple["RecoveryRequirement", ...]
```

A snapshot is an observation of the lifecycle operation. It does not grant permission to repeat or resume that operation.

### 5.3 ComponentLifecycleOutcome

Records the outcome reported by one component.

```python
@dataclass(frozen=True)
class ComponentLifecycleOutcome:
    component_id: str
    component_state: ComponentLifecycleState

    recovery_status: ComponentRecoveryStatus | None
    shutdown_status: ComponentShutdownStatus | None

    started_at: datetime | None
    completed_at: datetime | None

    error: "PlatformError | None"
    diagnostic_reference: str | None
```

The outcome must identify the component and the lifecycle action being reported.

`diagnostic_reference` identifies sanitized diagnostic information. It must not expose internal database identifiers or sensitive infrastructure details.

### 5.4 RecoveryRequirement

Represents a condition that prevents full recovery or normal readiness.

```python
@dataclass(frozen=True)
class RecoveryRequirement:
    requirement_id: str
    component_id: str
    category: str
    description: str

    capability_ids: tuple[str, ...]
    requires_human_intervention: bool

    detected_at: datetime
    diagnostic_reference: str | None
```

The description must be sanitized.

A recovery requirement is a coordination record, not an independent authorization or recovery instruction.

### 5.5 CapabilityRestriction

Describes a capability that is unavailable or restricted.

```python
@dataclass(frozen=True)
class CapabilityRestriction:
    capability_id: str
    reason_code: str
    affected_components: tuple[str, ...]
    recovery_requirement_ids: tuple[str, ...]
    detected_at: datetime
```

The restriction identifies the result of readiness evaluation.

It does not replace Orchestrator authorization or its operational policies.

### 5.6 ReadinessAssessment

```python
@dataclass(frozen=True)
class ReadinessAssessment:
    status: ReadinessStatus
    evaluated_at: datetime

    available_capabilities: tuple[str, ...]
    restricted_capabilities: tuple[CapabilityRestriction, ...]

    blocking_requirements: tuple[RecoveryRequirement, ...]
    emergency_stop_active: bool
```

Semantics:

- `NOT_READY`: Mandatory readiness conditions are not satisfied.
- `READY`: Required platform conditions are satisfied.
- `DEGRADED`: The platform can safely operate with explicit capability restrictions.

An active Emergency Stop remains an independent operational restriction. A `READY` assessment must never override it.

### 5.7 LifecycleOperationResult

Represents the immediate result of requesting a lifecycle operation.

```python
@dataclass(frozen=True)
class LifecycleOperationResult:
    operation_id: str
    status: LifecycleOperationStatus
    platform_state: PlatformLifecycleState

    accepted: bool
    readiness: ReadinessAssessment | None

    errors: tuple["PlatformError", ...]
    correlation_id: str
```

`accepted=True` means that the request was accepted for processing. It does not imply successful completion.

The result may represent an operation still in progress.

## 6. Component Lifecycle Contracts

### 6.1 Design principles

Components have different initialization, recovery and shutdown requirements.

The common contract must support this variation without requiring every component to implement artificial operations.

PlatformLifecycleManager must depend on a narrow adapter that exposes the lifecycle capabilities actually supported by each registered component.

The adapter coordinates component-owned operations. It must not implement their internal recovery rules.

### 6.2 ComponentLifecyclePort

The common lifecycle adapter contract is:

```python
from abc import ABC, abstractmethod


class ComponentLifecyclePort(ABC):

    @property
    @abstractmethod
    def component_id(self) -> str:
        ...

    @abstractmethod
    async def initialize(
        self,
        context: "ComponentLifecycleContext"
    ) -> "ComponentInitializationResult":
        ...

    @abstractmethod
    async def recover(
        self,
        context: "ComponentLifecycleContext"
    ) -> "ComponentRecoveryResult":
        ...

    @abstractmethod
    async def get_readiness(
        self
    ) -> "ComponentReadinessReport":
        ...

    @abstractmethod
    async def shutdown(
        self,
        context: "ComponentShutdownContext"
    ) -> "ComponentShutdownResult":
        ...
```

These operations are asynchronous because initialization, recovery and shutdown may involve I/O, infrastructure inspection or waiting for other operations.

A component that does not require recovery must return `NOT_REQUIRED` through its recovery result rather than inventing a recovery procedure.

A component that does not require special initialization must still provide an explicit successful initialization result.

The lifecycle adapter must not expose component repositories or internal implementation objects.

### 6.3 ComponentLifecycleContext

```python
@dataclass(frozen=True)
class ComponentLifecycleContext:
    operation_id: str
    correlation_id: str
    operation_type: LifecycleOperationType

    environment: str
    requested_at: datetime

    deadline: datetime | None
```

The context provides lifecycle coordination information.

It must not contain:

- Secret values.
- Encryption keys.
- Arbitrary authorization grants.
- Direct database connections.
- Physical workspace paths.
- Mutable access to PlatformLifecycleManager internals.

Components obtain their own configuration and security context through their established interfaces.

### 6.4 ComponentInitializationResult

```python
@dataclass(frozen=True)
class ComponentInitializationResult:
    component_id: str
    state: ComponentLifecycleState

    initialized: bool
    error: "PlatformError | None"
    diagnostic_reference: str | None
```

Semantics:

- `initialized=True` confirms successful initialization.
- `initialized=False` means initialization did not complete successfully.
- `state=UNKNOWN` preserves uncertainty when the result cannot be established.

A component must not report successful initialization merely because its initialization method returned without an exception.

### 6.5 ComponentRecoveryResult

```python
@dataclass(frozen=True)
class ComponentRecoveryResult:
    component_id: str
    status: ComponentRecoveryStatus

    recovered_at: datetime | None

    unresolved_requirements: tuple[RecoveryRequirement, ...]
    error: "PlatformError | None"
    diagnostic_reference: str | None
```

Semantics:

| Status | Meaning |
|---|---|
| `NOT_REQUIRED` | No recovery procedure is necessary. |
| `PENDING` | Recovery is required but has not started. |
| `IN_PROGRESS` | Recovery is still running. |
| `COMPLETED` | Component recovery completed successfully. |
| `DEGRADED` | Recovery completed with explicit restrictions. |
| `INTERVENTION_REQUIRED` | External intervention is necessary. |
| `FAILED` | Recovery failed with a confirmed failure. |
| `UNKNOWN` | Recovery outcome cannot be established. |

`COMPLETED` refers to the component's recovery procedure. It does not imply that interrupted business operations should resume.

### 6.6 ComponentReadinessReport

```python
@dataclass(frozen=True)
class ComponentReadinessReport:
    component_id: str
    state: ComponentLifecycleState

    ready: bool
    available_capabilities: tuple[str, ...]
    unavailable_capabilities: tuple[str, ...]

    unresolved_requirements: tuple[RecoveryRequirement, ...]
    error: "PlatformError | None"
    evaluated_at: datetime
```

The component reports its technical readiness and capability availability.

PlatformLifecycleManager combines these reports with dependency and platform-level policies.

A component cannot authorize its own operations by reporting readiness.

### 6.7 ComponentShutdownContext

```python
@dataclass(frozen=True)
class ComponentShutdownContext:
    operation_id: str
    correlation_id: str
    requested_at: datetime
    deadline: datetime | None
```

The deadline is a coordination constraint, not proof of termination.

A component must preserve recoverability if it cannot complete shutdown within the deadline.

### 6.8 ComponentShutdownResult

```python
@dataclass(frozen=True)
class ComponentShutdownResult:
    component_id: str
    status: ComponentShutdownStatus

    completed_at: datetime | None

    unresolved_operations: tuple[str, ...]
    error: "PlatformError | None"
    diagnostic_reference: str | None
```

The component remains responsible for deciding whether its shutdown conditions are satisfied.

A timeout must not automatically produce `COMPLETED`.

## 7. Component Registration and Dependencies

### 7.1 ComponentLifecycleDescriptor

Defines the lifecycle characteristics of a registered component.

```python
@dataclass(frozen=True)
class ComponentLifecycleDescriptor:
    component_id: str

    mandatory: bool
    supported_capabilities: tuple[str, ...]

    initialization_dependencies: tuple[str, ...]
    recovery_dependencies: tuple[str, ...]
    shutdown_dependencies: tuple[str, ...]

    lifecycle_port: ComponentLifecyclePort
```

Semantics:

- `component_id` must be unique.
- `mandatory` identifies whether component availability is mandatory for the platform's baseline operating mode.
- `supported_capabilities` identifies the capabilities the component provides.
- Dependency fields identify the components that must satisfy the corresponding lifecycle conditions first.
- `lifecycle_port` provides the component's lifecycle adapter.

The dependency graph must be validated at registration or platform initialization.

Unknown dependencies and circular dependencies must prevent the registry from becoming operational.

### 7.2 ComponentLifecycleRegistry

```python
class ComponentLifecycleRegistry(ABC):

    @abstractmethod
    def register(
        self,
        descriptor: ComponentLifecycleDescriptor
    ) -> None:
        ...

    @abstractmethod
    def get(
        self,
        component_id: str
    ) -> ComponentLifecycleDescriptor | None:
        ...

    @abstractmethod
    def list_components(
        self
    ) -> tuple[ComponentLifecycleDescriptor, ...]:
        ...

    @abstractmethod
    def get_initialization_order(
        self
    ) -> tuple[str, ...]:
        ...

    @abstractmethod
    def get_recovery_order(
        self
    ) -> tuple[str, ...]:
        ...

    @abstractmethod
    def get_shutdown_order(
        self
    ) -> tuple[str, ...]:
        ...

    @abstractmethod
    def validate_dependencies(
        self
    ) -> "ComponentDependencyValidationResult":
        ...
```

The registry uses explicit component registrations.

Dynamic plugin discovery is outside MVP scope.

The registry must reject duplicate component identifiers and invalid dependency graphs.

### 7.3 ComponentDependencyValidationResult

```python
@dataclass(frozen=True)
class ComponentDependencyValidationResult:
    valid: bool
    errors: tuple["PlatformError", ...]
    validated_at: datetime
```

A valid result confirms that all declared dependencies exist and that the relevant dependency graphs are acyclic.

## 8. Public PlatformLifecycleManager API

### 8.1 Interface definition

```python
class PlatformLifecycleManager(ABC):

    @abstractmethod
    async def start(
        self,
        request: "PlatformStartupRequest"
    ) -> LifecycleOperationResult:
        ...

    @abstractmethod
    async def recover(
        self,
        request: "PlatformRecoveryRequest"
    ) -> LifecycleOperationResult:
        ...

    @abstractmethod
    async def shutdown(
        self,
        request: "PlatformShutdownRequest"
    ) -> LifecycleOperationResult:
        ...

    @abstractmethod
    def get_platform_status(
        self
    ) -> "PlatformLifecycleSnapshot":
        ...

    @abstractmethod
    def get_operation(
        self,
        operation_id: str
    ) -> LifecycleOperationSnapshot | None:
        ...

    @abstractmethod
    def get_readiness(
        self
    ) -> ReadinessAssessment:
        ...

    @abstractmethod
    def get_diagnostics(
        self,
        query: "LifecycleDiagnosticQuery"
    ) -> "LifecycleDiagnosticSnapshot":
        ...
```

The interface exposes explicit lifecycle use cases.

It does not expose generic commands that allow callers to set arbitrary platform states or directly invoke internal coordinators.

### 8.2 PlatformStartupRequest

```python
@dataclass(frozen=True)
class PlatformStartupRequest:
    metadata: LifecycleOperationMetadata
    environment: str
```

The environment must correspond to the platform's active environment.

The request must not permit a caller to override mandatory platform configuration or bypass configuration validation.

### 8.3 PlatformRecoveryRequest

```python
@dataclass(frozen=True)
class PlatformRecoveryRequest:
    metadata: LifecycleOperationMetadata
    reason: str
    target_components: tuple[str, ...] | None
```

Semantics:

- `reason` identifies why recovery was requested.
- `target_components=None` means that the platform should identify all components requiring recovery.
- A non-empty `target_components` tuple requests a scoped recovery evaluation.

A scoped recovery request must still evaluate dependencies and safety conditions outside the explicitly selected components when those conditions affect the requested recovery.

The caller cannot force a component to report successful recovery or bypass its own recovery policy.

### 8.4 PlatformShutdownRequest

```python
@dataclass(frozen=True)
class PlatformShutdownRequest:
    metadata: LifecycleOperationMetadata
    reason: str
    deadline: datetime | None
```

The shutdown request identifies the reason and optional deadline.

It does not instruct components to ignore their safety conditions or abandon unresolved operations.

### 8.5 PlatformLifecycleSnapshot

```python
@dataclass(frozen=True)
class PlatformLifecycleSnapshot:
    state: PlatformLifecycleState

    current_operation_id: str | None
    last_operation_id: str | None

    readiness: ReadinessAssessment
    emergency_stop_active: bool

    updated_at: datetime
    correlation_id: str | None
```

The snapshot describes the latest known platform lifecycle condition.

It must not be interpreted as proof that every external process or container is in the state previously reported by the platform.

## 9. Lifecycle Operation Semantics

### 9.1 Startup

`start(request)` coordinates the initial startup procedure.

The expected sequence is:

1. Validate the request and idempotency identity.
2. Verify that no conflicting lifecycle operation is running.
3. Persist the lifecycle operation.
4. Enter `STARTING`.
5. Prevent admission of new operational work through the established Orchestrator control path.
6. Coordinate configuration validation.
7. Verify mandatory infrastructure dependencies.
8. Validate component registration and dependency graphs.
9. Initialize components in dependency order.
10. Enter `RECOVERING` when recovery is required.
11. Coordinate component recovery.
12. Evaluate platform readiness.
13. Enter `READY`, `DEGRADED` or `FAILED` according to the assessment.
14. Persist the final operation outcome and publish applicable events.

The method may return an accepted operation that is still in progress.

Startup must not clear an active Emergency Stop.

### 9.2 Recovery

`recover(request)` coordinates recovery of previously interrupted platform operations.

The expected sequence is:

1. Validate the request.
2. Verify that no conflicting lifecycle operation is active.
3. Persist the recovery operation.
4. Enter `RECOVERING`.
5. Prevent new operational work from being admitted.
6. Identify components requiring recovery.
7. Resolve the applicable recovery dependency order.
8. Invoke component-owned recovery procedures.
9. Collect component outcomes and unresolved requirements.
10. Evaluate capability restrictions.
11. Reevaluate readiness.
12. Persist the result and publish applicable events.

Recovery must not automatically:

- Resume project workflows.
- Activate tasks.
- Restart interrupted agent invocations.
- Repeat uncertain provider requests.
- Restart uncertain technical executions.
- Release uncertain resource reservations.
- Delete uncertain workspaces.
- Treat uncertain secret deliveries as cleaned.

Any such action must follow the responsible component's established contract and Orchestrator authorization procedures.

### 9.3 Shutdown

`shutdown(request)` coordinates controlled platform shutdown.

The expected sequence is:

1. Validate the request.
2. Verify that no conflicting lifecycle operation is active.
3. Persist the shutdown operation.
4. Enter `STOPPING`.
5. Stop admission of new work through the Orchestrator control path.
6. Coordinate the handling of active operations.
7. Request components to persist and reconcile their state.
8. Close components in dependency-safe order.
9. Collect shutdown results.
10. Verify shutdown completion conditions.
11. Enter `STOPPED` only when those conditions are satisfied.
12. Persist the final operation outcome and publish applicable events.

If shutdown cannot be completed safely, the operation must remain `INCOMPLETE` or `UNKNOWN`, as appropriate.

The platform must not claim a clean shutdown merely because a deadline expired.

## 10. Readiness Evaluation

### 10.1 ReadinessEvaluator

```python
class ReadinessEvaluator(ABC):

    @abstractmethod
    async def evaluate(
        self,
        component_reports: tuple[ComponentReadinessReport, ...],
        recovery_requirements: tuple[RecoveryRequirement, ...],
        emergency_stop_active: bool
    ) -> ReadinessAssessment:
        ...
```

The evaluator combines component reports, dependency requirements and unresolved recovery conditions.

It does not make authorization decisions.

### 10.2 Readiness rules

The implementation must apply the following rules:

1. Every mandatory component must satisfy its required readiness conditions.
2. A capability must not be advertised as available if a mandatory dependency for that capability is unavailable.
3. Unresolved recovery requirements must be evaluated according to their affected capabilities.
4. An unknown component state must not be interpreted as ready.
5. A component's readiness report does not override platform-level safety restrictions.
6. An active Emergency Stop must remain independently enforced by Orchestrator.
7. A degraded platform must identify the exact capabilities that remain unavailable.

### 10.3 Degraded operation

A platform may enter `DEGRADED` when:

- Its remaining capabilities can operate safely.
- Mandatory safety dependencies for those capabilities are satisfied.
- The affected capabilities are explicitly restricted.
- The restrictions and reasons are persisted and observable.

Examples:

| Condition | Expected restriction |
|---|---|
| Docker unavailable | Block capabilities requiring container execution. |
| GitService unavailable | Block Git-dependent operations. |
| SecretManager unavailable | Block operations requiring secret delivery. |
| Event Infrastructure unavailable | Restrict operations requiring event publication or processing guarantees. |
| ResourceManager unavailable | Block resource-consuming executions that require managed reservations. |

These examples do not define a universal policy for every operation. The effective capability requirements must be declared and validated.

## 11. Emergency Stop Integration

### 11.1 Ownership

Emergency Stop remains exclusively owned by Orchestrator and `EmergencyStopController`.

PlatformLifecycleManager must not expose methods to activate, deactivate or clear Emergency Stop.

### 11.2 EmergencyStopStatusPort

PlatformLifecycleManager may observe the condition through a read-only interface.

```python
class EmergencyStopStatusPort(ABC):

    @abstractmethod
    async def get_status(
        self
    ) -> "EmergencyStopStatusSnapshot":
        ...
```

```python
@dataclass(frozen=True)
class EmergencyStopStatusSnapshot:
    active: bool
    activated_at: datetime | None
    reason_code: str | None
    correlation_id: str | None
```

The snapshot is informational and does not grant permission to bypass the condition.

### 11.3 Operational restrictions

PlatformLifecycleManager must coordinate with Orchestrator when startup, recovery or shutdown changes platform admission conditions.

It must not directly modify the Emergency Stop state.

If Emergency Stop is active:

- Startup must not clear it.
- Recovery must preserve its restrictions.
- Readiness evaluation must report the condition.
- No interrupted work may resume automatically.
- Recovery from Emergency Stop requires the established Orchestrator procedure and explicit user confirmation.

## 12. Internal Coordination Interfaces

### 12.1 StartupCoordinator

```python
class StartupCoordinator(ABC):

    @abstractmethod
    async def execute(
        self,
        context: ComponentLifecycleContext
    ) -> "StartupCoordinationResult":
        ...
```

Coordinates configuration validation, infrastructure checks and component initialization.

It does not implement component-specific initialization logic.

### 12.2 RecoveryCoordinator

```python
class RecoveryCoordinator(ABC):

    @abstractmethod
    async def execute(
        self,
        context: ComponentLifecycleContext,
        target_components: tuple[str, ...] | None
    ) -> "RecoveryCoordinationResult":
        ...
```

Coordinates component recovery and aggregates the results.

It does not inspect component databases or independently reconcile their state.

### 12.3 ShutdownCoordinator

```python
class ShutdownCoordinator(ABC):

    @abstractmethod
    async def execute(
        self,
        context: ComponentShutdownContext
    ) -> "ShutdownCoordinationResult":
        ...
```

Coordinates the shutdown process and collects component outcomes.

### 12.4 PlatformAdmissionControlPort

The platform must prevent new work from being admitted during startup, recovery and shutdown.

The admission decision remains under Orchestrator authority.

PlatformLifecycleManager therefore uses a narrow coordination port:

```python
class PlatformAdmissionControlPort(ABC):

    @abstractmethod
    async def request_admission_restriction(
        self,
        operation_id: str,
        reason: str
    ) -> "AdmissionControlResult":
        ...

    @abstractmethod
    async def report_lifecycle_readiness(
        self,
        assessment: ReadinessAssessment
    ) -> "AdmissionControlResult":
        ...
```

Orchestrator remains responsible for applying the restrictions and enforcing authorization.

This interface must not provide a method to clear Emergency Stop or bypass its restrictions.

### 12.5 Coordination result contracts

```python
@dataclass(frozen=True)
class StartupCoordinationResult:
    completed: bool
    component_outcomes: tuple[ComponentLifecycleOutcome, ...]
    errors: tuple["PlatformError", ...]


@dataclass(frozen=True)
class RecoveryCoordinationResult:
    status: LifecycleOperationStatus
    component_outcomes: tuple[ComponentLifecycleOutcome, ...]
    unresolved_requirements: tuple[RecoveryRequirement, ...]


@dataclass(frozen=True)
class ShutdownCoordinationResult:
    status: LifecycleOperationStatus
    component_outcomes: tuple[ComponentLifecycleOutcome, ...]
    unresolved_operations: tuple[str, ...]
```

These results describe coordination outcomes, not component-owned domain state.

## 13. Persistence Interfaces

### 13.1 LifecycleStateRepository

```python
class LifecycleStateRepository(ABC):

    @abstractmethod
    def get_current_state(
        self
    ) -> PlatformLifecycleSnapshot:
        ...

    @abstractmethod
    def save_operation(
        self,
        operation: LifecycleOperationSnapshot
    ) -> None:
        ...

    @abstractmethod
    def get_operation(
        self,
        operation_id: str
    ) -> LifecycleOperationSnapshot | None:
        ...

    @abstractmethod
    def get_active_operation(
        self
    ) -> LifecycleOperationSnapshot | None:
        ...

    @abstractmethod
    def update_operation(
        self,
        operation: LifecycleOperationSnapshot
    ) -> None:
        ...

    @abstractmethod
    def update_platform_state(
        self,
        snapshot: PlatformLifecycleSnapshot
    ) -> None:
        ...
```

The repository owns platform lifecycle metadata only.

It must not persist duplicate copies of:

- Execution state.
- Resource reservations.
- Workspace state.
- Secret delivery state.
- Event consumer state.
- Project or task lifecycle state.

### 13.2 Transaction boundaries

A platform lifecycle operation spans multiple components and cannot assume a global transaction.

Each component persists its own state.

PlatformLifecycleManager persists its coordination progress and the outcomes reported by components.

Partial completion must be represented explicitly.

### 13.3 Concurrency control

Only one conflicting platform lifecycle operation may be active at a time.

The implementation must protect lifecycle transitions and operation creation against concurrent requests.

The persistence mechanism must support atomic enforcement of this rule.

A process-local lock alone is insufficient to protect against interrupted operations or multiple application processes.

### 13.4 Recovery after restart

When the platform restarts:

1. Load the last persisted lifecycle operation.
2. Determine whether it completed.
3. Identify operations left incomplete or with unknown outcomes.
4. Preserve unresolved component requirements.
5. Coordinate component-owned recovery.
6. Reevaluate readiness before accepting work.

Persisted lifecycle state is not proof that external processes, containers or deliveries have terminated.

## 14. Event Infrastructure Integration

### 14.1 Event publication

PlatformLifecycleManager uses the shared Event Infrastructure and its established `EventPublisher` contract.

It must not create another Event Log, Outbox or independent event-processing mechanism.

Lifecycle events are informational and traceability-oriented.

They do not authorize operations or replace authoritative lifecycle state.

### 14.2 Proposed event types

The following event types are defined by the architecture:

- `PLATFORM_STARTUP_STARTED`
- `PLATFORM_STARTUP_COMPLETED`
- `PLATFORM_STARTUP_FAILED`
- `PLATFORM_RECOVERY_STARTED`
- `PLATFORM_RECOVERY_COMPLETED`
- `PLATFORM_RECOVERY_REQUIRED`
- `PLATFORM_READINESS_CHANGED`
- `PLATFORM_DEGRADED`
- `PLATFORM_SHUTDOWN_STARTED`
- `PLATFORM_SHUTDOWN_COMPLETED`
- `PLATFORM_SHUTDOWN_INCOMPLETE`

Exact schemas and versions must be registered through the existing event contract mechanism.

### 14.3 Event payload requirements

Lifecycle events should include, where applicable:

- Event identity and contract version.
- Lifecycle operation identity.
- Lifecycle operation type.
- Platform state.
- Lifecycle stage.
- Correlation identifier.
- Timestamp.
- Component identity where relevant.
- Sanitized outcome information.

Events must not include:

- Secret values.
- Credentials.
- Encryption keys.
- Decrypted material.
- Sensitive physical paths.
- Unrestricted authorization material.

### 14.4 Publication failure

Failure to publish a lifecycle event must not silently alter the authoritative lifecycle operation outcome.

The shared Event Infrastructure owns publication persistence and recovery.

PlatformLifecycleManager must preserve the distinction between lifecycle completion and event publication completion.

## 15. Diagnostics Interface

### 15.1 LifecycleDiagnosticQuery

```python
@dataclass(frozen=True)
class LifecycleDiagnosticQuery:
    operation_id: str | None
    component_id: str | None
    include_component_outcomes: bool
    include_recovery_requirements: bool
```

### 15.2 LifecycleDiagnosticSnapshot

```python
@dataclass(frozen=True)
class LifecycleDiagnosticSnapshot:
    platform: PlatformLifecycleSnapshot

    operation: LifecycleOperationSnapshot | None

    component_outcomes: tuple[ComponentLifecycleOutcome, ...]
    recovery_requirements: tuple[RecoveryRequirement, ...]

    generated_at: datetime
```

Diagnostics must expose enough information to understand lifecycle failures, restrictions and unresolved recovery requirements.

They must not expose sensitive component internals or secret material.

## 16. Error Handling and Idempotency

### 16.1 Structured errors

All public operations must return structured errors through the established `PlatformError` contract.

Infrastructure exceptions must be translated into safe platform errors.

Error messages must not reveal credentials, secrets, internal filesystem paths or sensitive implementation details.

### 16.2 Idempotency

Lifecycle requests must support idempotent behavior.

For the same idempotency key and equivalent request data:

- An active operation returns its existing operation identity and current status.
- A completed operation returns its persisted result.
- A failed operation returns its recorded outcome unless an explicit new lifecycle operation is requested.
- An unknown operation must be inspected before a potentially conflicting operation is started.

Reusing an idempotency key with different request data must be rejected.

### 16.3 Retry semantics

A failed coordination attempt may be retried only when its outcome and component state permit a safe retry.

PlatformLifecycleManager must not independently retry uncertain component operations.

The responsible component owns the retry and recovery policy for its internal operations.

### 16.4 Timeout semantics

Timeouts must be represented explicitly.

A timeout may leave the operation in `INCOMPLETE` or `UNKNOWN`.

It must never be interpreted as proof that:

- A component stopped.
- An execution terminated.
- A container was removed.
- A workspace is safe to clean.
- A resource reservation can be released.
- A secret delivery was revoked or cleaned.

## 17. Security Requirements

The following requirements are mandatory:

1. Only trusted platform entry points may request privileged lifecycle operations.
2. Agents must not directly invoke startup, recovery or shutdown.
3. PlatformLifecycleManager must not grant authorization.
4. Emergency Stop authority must remain with Orchestrator.
5. Component lifecycle adapters must not receive unnecessary secret material.
6. Lifecycle persistence and diagnostics must not contain secrets or encryption keys.
7. Component outcomes must be obtained through trusted interfaces.
8. Unknown outcomes must preserve safety restrictions.
9. Lifecycle state transitions must be validated.
10. Concurrent conflicting lifecycle operations must be rejected or safely coordinated.
11. Readiness must never be used as a substitute for operation-level authorization.

## 18. MVP Implementation Scope

The MVP implementation must include:

- Platform lifecycle enumerations and immutable contracts.
- Public `PlatformLifecycleManager` interface.
- Component lifecycle adapter contract.
- Explicit component lifecycle registry.
- Dependency graph validation and ordering.
- Startup coordination.
- Recovery coordination.
- Controlled shutdown.
- Readiness evaluation.
- Explicit degraded capability reporting.
- Read-only Emergency Stop status integration.
- Orchestrator admission-control integration.
- SQLite lifecycle metadata persistence.
- Concurrency control and idempotency.
- Shared Event Infrastructure integration.
- Structured lifecycle diagnostics.
- Recovery after process restart.

The MVP does not require:

- Distributed lifecycle coordination.
- Multi-node platform management.
- Kubernetes integration.
- Dynamic plugin discovery.
- Automatic repair of arbitrary infrastructure failures.
- Automatic resumption of interrupted work.
- A separate event broker.
- Distributed tracing infrastructure.
- Automatic resolution of unknown external operations.
- A general-purpose backup and disaster-recovery subsystem.

## 19. Architectural Invariants

The implementation must preserve the following invariants:

1. PlatformLifecycleManager owns platform lifecycle coordination, not component domain state.
2. Each component owns its internal initialization, recovery and shutdown rules.
3. Startup does not imply readiness.
4. Recovery does not imply automatic resumption of work.
5. Unknown outcomes remain uncertain until reconciled by the responsible component.
6. Readiness is capability-specific.
7. Degraded operation must be explicit and safe.
8. Emergency Stop remains independent of platform lifecycle state.
9. Only Orchestrator can authorize Emergency Stop recovery.
10. PlatformLifecycleManager cannot bypass Orchestrator authorization.
11. Lifecycle operations must be idempotent and restart-tolerant.
12. Conflicting lifecycle operations must not execute concurrently.
13. No global transaction is assumed across components.
14. The shared Event Infrastructure is used for lifecycle events.
15. Lifecycle metadata must not duplicate component-owned persistent state.
16. A timeout does not prove termination or cleanup.
17. Platform readiness must not be treated as authorization to perform an operation.

## 20. Open Implementation Decisions

The architecture and interface establish the initial contracts. The following details should be finalized during implementation planning:

1. The exact mandatory component set for the first executable platform.
2. The complete dependency graph and capability declarations.
3. The concrete configuration validation adapter.
4. The infrastructure health-check contracts.
5. The concrete Orchestrator admission-control integration.
6. The persistence-level concurrency mechanism.
7. The exact lifecycle operation polling and diagnostic retention policy.
8. The shutdown deadline policy and treatment of active operations.
9. The event schemas and contract versions.
10. The component-specific lifecycle adapter implementations.

These decisions must not weaken the architectural invariants defined above.

---

## 21. Interface Decisions Summary

The initial interface specification establishes:

1. A public API with explicit startup, recovery, shutdown and query operations.
2. A common component lifecycle adapter supporting initialization, recovery, readiness and shutdown.
3. Explicit component registration and dependency declarations.
4. Structured and immutable lifecycle results.
5. Separate component recovery and shutdown outcome models.
6. Capability-specific readiness evaluation.
7. Explicit degraded operation reporting.
8. Read-only Emergency Stop observation.
9. Orchestrator-owned admission restrictions and authorization.
10. SQLite-backed platform lifecycle metadata.
11. Idempotent lifecycle requests and persistent concurrency control.
12. Integration with the existing Event Infrastructure.
13. Safe handling of unknown outcomes and timeouts.
14. No automatic resumption of interrupted work.

This specification establishes the initial implementation contract for `PlatformLifecycleManager` and provides the basis for its test strategy.