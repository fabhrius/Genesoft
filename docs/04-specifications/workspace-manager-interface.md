# WorkspaceManager — Public Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workspace-manager-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the public interfaces and principal data contracts of `WorkspaceManager`.

It translates the architectural responsibilities established in:

- `docs/03-architecture/workspace-manager-design.md`

It also defines the dependency contract required by:

- `docs/04-specifications/execution-controller-interface.md`

The specification establishes:

- Workspace domain types and lifecycle states.
- Workspace creation and query contracts.
- Execution preparation and finalization contracts.
- Workspace access references.
- Retention and cleanup operations.
- Persistence and recovery requirements.
- Idempotency and concurrency semantics.
- Error handling.
- Integration boundaries with other platform components.

The initial implementation targets Python 3.12+, SQLite and local filesystem storage, while preserving the possibility of alternative storage implementations.

## 2. Design Principles

The public interface follows these principles:

1. **Explicit ownership:** Every workspace belongs to one project and has an explicit purpose.
2. **Stable identity:** Workspace identity is independent of its physical storage location.
3. **Immutable contracts:** Public requests, snapshots and results are immutable.
4. **Controlled access:** Execution processes receive controlled workspace access references, never unrestricted host paths.
5. **Exclusive use:** The MVP permits only one active execution per workspace.
6. **Safe finalization:** Workspace use is finalized only after execution termination has been confirmed.
7. **Explicit uncertainty:** Unknown execution or filesystem outcomes must remain distinguishable from confirmed outcomes.
8. **Safe cleanup:** Workspace data is deleted only when ownership, execution and retention conditions have been verified.
9. **Idempotency:** Mutating operations must support safe repetition and recovery.
10. **Traceability:** Workspace operations preserve project, task, execution, correlation and operation references.
11. **No duplicated authority:** WorkspaceManager does not authorize agent operations, manage execution processes, or own artifact versions.
12. **Infrastructure independence:** Public contracts do not expose filesystem-specific paths, Docker objects or Git implementation details.

## 3. Contract Conventions

### 3.1 Language and types

The specification uses Python 3.12+ typing conventions.

Examples use:

- `dataclass(frozen=True)` for immutable contracts.
- `Enum` for controlled values.
- `Protocol` for interfaces.
- `Mapping` for read-only mapping contracts.
- `tuple` for immutable collections.
- Timezone-aware `datetime` values normalized to UTC.

The examples define logical contracts and do not prescribe the internal module organization.

### 3.2 Immutability

Public request, snapshot and result contracts must be immutable.

A frozen dataclass containing a mutable dictionary is not considered deeply immutable.

Mappings must therefore be normalized into immutable representations at the contract boundary.

### 3.3 Identifiers

The following identifiers represent distinct concepts:

| Identifier | Meaning |
|---|---|
| `workspace_id` | Stable logical workspace identity |
| `project_id` | Associated project identity |
| `task_id` | Associated logical task identity, when applicable |
| `execution_id` | Technical execution currently using the workspace |
| `operation_id` | Identity of a workspace operation |
| `idempotency_key` | Identity used to recognize repeated equivalent requests |
| `correlation_id` | Identifier used to trace related operations |
| `causation_id` | Identifier of the preceding operation or event |

Identifiers are opaque to consumers.

Consumers must not derive filesystem paths, database keys or authorization decisions from identifier values.

### 3.4 Timestamps

All timestamps use timezone-aware `datetime` values.

Persisted timestamps must be normalized to UTC.

A timestamp supplied by an agent must not replace a platform-generated persistence timestamp.

### 3.5 Operation semantics

Mutating operations use explicit request and result contracts.

The following operation statuses are defined:

```python
from enum import Enum, auto


class WorkspaceOperationStatus(Enum):
    PENDING = auto()
    COMPLETED = auto()
    FAILED = auto()
    UNKNOWN = auto()
```

Their meanings are:

- `PENDING`: The operation has been accepted but has not reached a confirmed outcome.
- `COMPLETED`: The requested operation completed successfully.
- `FAILED`: The operation failed with a known outcome.
- `UNKNOWN`: The operation outcome cannot currently be established.

`UNKNOWN` must not be interpreted as either successful completion or confirmed failure.

A repeated request must not execute a potentially destructive operation again merely because its previous outcome is unknown.

## 4. Workspace Domain Types

### 4.1 WorkspacePurpose

Identifies the purpose of a workspace.

```python
class WorkspacePurpose(Enum):
    TASK = auto()
    PROJECT = auto()
```

The MVP supports:

- `TASK`: A workspace associated with one logical task.
- `PROJECT`: A workspace associated with a project operation that does not require a specific task association.

The following invariants apply:

1. Every workspace has exactly one purpose.
2. A `TASK` workspace requires a non-empty `task_id`.
3. A `PROJECT` workspace has no task association.
4. Purpose cannot be changed after creation in the MVP.
5. Future purpose types require an explicit contract extension.

### 4.2 WorkspaceStatus

Represents the current known lifecycle state.

```python
class WorkspaceStatus(Enum):
    CREATING = auto()
    READY = auto()
    IN_USE = auto()
    CLEANUP_PENDING = auto()
    CLEANED = auto()
    FAILED = auto()
    UNKNOWN = auto()
```

The meanings are:

| Status | Meaning |
|---|---|
| `CREATING` | Workspace creation or initialization is in progress |
| `READY` | Workspace exists, is valid and is available for use |
| `IN_USE` | An execution holds exclusive workspace ownership for technical use |
| `CLEANUP_PENDING` | Cleanup has been requested but is not confirmed |
| `CLEANED` | Managed workspace storage has been safely removed |
| `FAILED` | A known workspace lifecycle operation failed |
| `UNKNOWN` | The physical or operational workspace state cannot currently be established |

`UNKNOWN` is not an available state and must not permit execution preparation or automatic cleanup.

`CLEANED` is terminal for the workspace identity. A new workspace requires a new `workspace_id`.

### 4.3 WorkspaceAccessMode

Defines the access mode requested for a technical execution.

```python
class WorkspaceAccessMode(Enum):
    READ_ONLY = auto()
    READ_WRITE = auto()
```

The access mode must be consistent with the authorized execution operation.

WorkspaceManager validates that the requested access mode is supported by the workspace and applicable platform policy.

A request for `READ_WRITE` must not be inferred merely from the fact that an execution uses a workspace.

### 4.4 WorkspaceSourceReference

Represents the source material used to initialize a workspace.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceSourceReference:

    provider_id: str

    reference: str

    revision: str
```

Semantics:

- `provider_id` identifies the registered source provider.
- `reference` identifies the source resource.
- `revision` identifies the exact source revision.

All fields are required and non-empty.

The reference is opaque to WorkspaceManager.

The Git implementation must delegate Git operations to GitService.

The source provider must not silently replace an unavailable revision with a different revision or an implicit latest version.

The exact mapping to GitService contracts will be established when its integration interface is finalized.

### 4.5 WorkspaceRetentionPolicy

Defines whether a workspace must be preserved or may become eligible for explicit cleanup.

```python
class WorkspaceRetentionPolicy(Enum):
    DEFAULT = auto()
    RETAIN = auto()
    CLEANUP_ELIGIBLE = auto()
```

Semantics:

- `DEFAULT`: Apply the configured platform retention policy.
- `RETAIN`: Preserve the workspace until an authorized operation changes the policy.
- `CLEANUP_ELIGIBLE`: The workspace may be considered for cleanup when all safety conditions are satisfied.

`CLEANUP_ELIGIBLE` does not itself delete the workspace.

No retention policy authorizes deletion while an execution may still be using the workspace.

### 4.6 WorkspaceSnapshot

Represents an immutable view of a workspace at a particular point in time.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WorkspaceSnapshot:

    workspace_id: str

    project_id: str

    task_id: str | None

    purpose: WorkspacePurpose

    status: WorkspaceStatus

    workspace_version: int

    storage_reference: str

    source_reference: WorkspaceSourceReference | None

    active_execution_id: str | None

    retention_policy: WorkspaceRetentionPolicy

    retention_reason: str | None

    created_at: datetime

    updated_at: datetime

    correlation_id: str
```

Invariants:

1. `workspace_id` and `project_id` are required.
2. `task_id` is required for `TASK` purpose and absent for `PROJECT` purpose.
3. `workspace_version` is a positive integer and increases on effective workspace metadata or lifecycle changes.
4. `storage_reference` is an opaque platform-managed reference, not a filesystem path.
5. `active_execution_id` is present while an execution association remains active or unresolved.
6. An `IN_USE` workspace must have an active execution association.
7. An `UNKNOWN` workspace may retain an execution association when its outcome is uncertain.
8. A `READY` workspace must not have an active execution association.
9. A `CLEANED` workspace must not expose an active storage reference as usable workspace access.
10. `retention_reason` is required when the policy is `RETAIN`.
11. Historical snapshots must not be silently rewritten.

The storage reference is internal platform metadata. It must not be returned to an agent as a host filesystem path or used as an authorization token.

### 4.7 WorkspaceExecutionAccess

Represents the controlled access information required by execution infrastructure.

```python
@dataclass(frozen=True)
class WorkspaceExecutionAccess:

    workspace_id: str

    execution_id: str

    access_reference: str

    access_mode: WorkspaceAccessMode

    workspace_version: int
```

Invariants:

1. All identifiers and references are required.
2. `access_reference` is an opaque, platform-managed reference.
3. It must not contain or reveal an unrestricted host filesystem path.
4. It is valid only for the specified workspace and execution association.
5. It does not grant authorization independently of the established platform execution path.
6. The execution infrastructure must resolve it through a trusted adapter.
7. Access must be revoked or invalidated when the execution association is safely finalized.

The concrete adapter must enforce the requested access mode when mounting workspace storage.

### 4.8 WorkspaceExecutionEvidence

Represents evidence that an execution has terminated.

```python
@dataclass(frozen=True)
class WorkspaceExecutionEvidence:

    evidence_reference: str

    evidence_type: str

    observed_at: datetime

    execution_status: str
```

Invariants:

1. All fields are required.
2. `evidence_reference` identifies evidence produced by a trusted execution or infrastructure component.
3. `evidence_type` identifies the evidence category.
4. `observed_at` is timezone-aware.
5. `execution_status` identifies the observed execution outcome.
6. The evidence must establish that the underlying process can no longer modify the workspace.
7. A timeout observation alone is not sufficient evidence.
8. An `UNKNOWN` execution outcome is never sufficient evidence.
9. A caller-provided string without trusted verification is not proof of termination.

The exact evidence catalogue and verification mechanism must be aligned with ExecutionController and its execution adapter.

## 5. Workspace Creation Contracts

### 5.1 WorkspaceCreationRequest

Represents a request to create a new workspace.

```python
@dataclass(frozen=True)
class WorkspaceCreationRequest:

    project_id: str

    purpose: WorkspacePurpose

    task_id: str | None

    source_reference: WorkspaceSourceReference | None

    retention_policy: WorkspaceRetentionPolicy

    retention_reason: str | None

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. `project_id`, `purpose`, `idempotency_key` and `correlation_id` are required.
2. `task_id` must be present for `TASK` purpose.
3. `task_id` must be absent for `PROJECT` purpose.
4. `source_reference` may be absent when an empty workspace is explicitly permitted.
5. If a source reference is provided, its exact revision must be preserved.
6. `RETAIN` requires a non-empty `retention_reason`.
7. The request does not grant authorization.
8. Project and task references must be validated through their respective application contracts.

### 5.2 WorkspaceCreationResult

Represents the result of a workspace creation request.

```python
@dataclass(frozen=True)
class WorkspaceCreationResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

Consistency rules:

| Status | Workspace | Error |
|---|---|---|
| `PENDING` | May contain a `CREATING` snapshot | Normally `None` |
| `COMPLETED` | Required, status `READY` | `None` |
| `FAILED` | May contain a failed snapshot | Required |
| `UNKNOWN` | May contain the last known snapshot | May be present |

A successful creation result must identify the new workspace.

An uncertain result must not cause a second workspace to be created automatically.

The operation must be reconciled using its original idempotency identity or `operation_id`.

## 6. Workspace Query Contracts

### 6.1 WorkspaceListQuery

Defines filters for listing workspaces.

```python
@dataclass(frozen=True)
class WorkspaceListQuery:

    project_id: str | None = None

    task_id: str | None = None

    purpose: WorkspacePurpose | None = None

    status: WorkspaceStatus | None = None

    page_size: int = 50

    cursor: str | None = None
```

Rules:

1. `page_size` must be positive and respect a configured maximum.
2. `cursor` is opaque.
3. Filters are applied together using AND semantics.
4. Results are ordered deterministically by `workspace_id`.
5. Pagination must not depend on mutable filesystem ordering.
6. Each page reflects the persisted state available when that query is executed.

### 6.2 WorkspaceListResult

```python
@dataclass(frozen=True)
class WorkspaceListResult:

    items: tuple[WorkspaceSnapshot, ...]

    next_cursor: str | None
```

`next_cursor=None` indicates that no additional page is currently available.

### 6.3 WorkspaceQueryResult

A direct workspace query returns:

```python
WorkspaceSnapshot | None
```

`None` means that no workspace exists for the supplied identifier.

A cleaned workspace remains queryable as a historical logical record.

Its storage is not accessible through execution preparation.

## 7. Execution Coordination Contracts

### 7.1 WorkspacePreparationRequest

Represents a request to prepare an existing workspace for an execution.

```python
@dataclass(frozen=True)
class WorkspacePreparationRequest:

    workspace_id: str

    execution_id: str

    project_id: str

    task_id: str | None

    access_mode: WorkspaceAccessMode

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. All identifiers and `idempotency_key` are required, except `task_id` where the workspace purpose permits its absence.
2. The project and task associations must match the persisted workspace.
3. The workspace must be in `READY`.
4. The workspace must not have another active execution association.
5. The requested access mode must be permitted.
6. The workspace storage and isolation boundaries must be verified.
7. The operation must be idempotent.
8. Preparation does not start a process or container.

A repeated equivalent request for the same execution must return the existing preparation outcome rather than create another association.

A different execution cannot take ownership of an `IN_USE` workspace.

### 7.2 WorkspacePreparationResult

```python
@dataclass(frozen=True)
class WorkspacePreparationResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    access: WorkspaceExecutionAccess | None

    error: "PlatformError | None"

    operation_id: str | None
```

Consistency rules:

- `COMPLETED` requires a workspace in `IN_USE` and a valid access descriptor.
- `PENDING` must not expose usable access before preparation is confirmed.
- `FAILED` must not expose usable access.
- `UNKNOWN` must not be interpreted as permission to start an execution.

ExecutionController must not start the technical process until preparation has completed successfully.

### 7.3 WorkspaceFinalizationRequest

Represents a request to finalize workspace use after an execution.

```python
@dataclass(frozen=True)
class WorkspaceFinalizationRequest:

    workspace_id: str

    execution_id: str

    termination_evidence: WorkspaceExecutionEvidence

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. The workspace must be associated with the supplied execution.
2. The execution must have terminated.
3. Termination evidence must be verifiable through a trusted platform boundary.
4. A timeout without confirmed termination is insufficient.
5. An uncertain execution outcome is insufficient.
6. Finalization must revoke or invalidate the execution access reference.
7. Finalization must preserve workspace contents.
8. Finalization must not automatically integrate artifacts or delete workspace data.
9. The operation must be idempotent.

### 7.4 WorkspaceFinalizationResult

```python
@dataclass(frozen=True)
class WorkspaceFinalizationResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

A completed finalization normally returns a workspace in `READY`.

If retention or another explicit lifecycle policy requires a different subsequent state, that policy must be applied through a separate controlled operation.

A failed or uncertain finalization must not make the workspace available for another execution.

### 7.5 WorkspaceExecutionUncertaintyRequest

Represents a report that the execution outcome cannot currently be established.

```python
@dataclass(frozen=True)
class WorkspaceExecutionUncertaintyRequest:

    workspace_id: str

    execution_id: str

    reason_code: str

    idempotency_key: str

    correlation_id: str
```

The request must identify the associated workspace and execution.

It must not claim that the process has terminated.

### 7.6 WorkspaceExecutionUncertaintyResult

```python
@dataclass(frozen=True)
class WorkspaceExecutionUncertaintyResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

A completed uncertainty report places the workspace in `UNKNOWN`, preserving the execution association.

An `UNKNOWN` workspace:

- Cannot be prepared for another execution.
- Cannot be cleaned up automatically.
- Cannot be considered available.
- Requires reconciliation with ExecutionController and relevant infrastructure.

## 8. Retention Contracts

### 8.1 WorkspaceRetentionRequest

Represents a request to modify workspace retention policy.

```python
@dataclass(frozen=True)
class WorkspaceRetentionRequest:

    workspace_id: str

    retention_policy: WorkspaceRetentionPolicy

    retention_reason: str | None

    expected_workspace_version: int

    idempotency_key: str

    correlation_id: str
```

Rules:

1. `workspace_id` and `idempotency_key` are required.
2. `expected_workspace_version` must match the current workspace version.
3. `RETAIN` requires a non-empty reason.
4. `DEFAULT` and `CLEANUP_ELIGIBLE` do not require a retention reason.
5. A retention update does not delete or otherwise modify workspace contents.
6. A stale version must be rejected with a concurrency conflict.
7. Authorization must be established through the platform's normal path.

### 8.2 WorkspaceRetentionResult

```python
@dataclass(frozen=True)
class WorkspaceRetentionResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

Changing retention policy does not bypass cleanup safety conditions.

## 9. Cleanup Contracts

### 9.1 WorkspaceCleanupRequest

Represents a request to remove a workspace and its managed physical storage.

```python
@dataclass(frozen=True)
class WorkspaceCleanupRequest:

    workspace_id: str

    expected_workspace_version: int

    idempotency_key: str

    correlation_id: str
```

Cleanup preconditions:

1. The workspace exists.
2. The expected workspace version is current.
3. The workspace is not `IN_USE`.
4. The workspace is not `UNKNOWN`.
5. No execution may still be using its storage.
6. Retention policy permits cleanup.
7. Required artifacts and results are not dependent on temporary workspace storage.
8. The storage adapter has verified the workspace's physical boundary.
9. The operation has passed the platform authorization path.

A request that violates a safety precondition must be rejected.

### 9.2 WorkspaceCleanupResult

```python
@dataclass(frozen=True)
class WorkspaceCleanupResult:

    status: WorkspaceOperationStatus

    workspace: WorkspaceSnapshot | None

    error: "PlatformError | None"

    operation_id: str | None
```

Consistency rules:

- `PENDING`: Cleanup was accepted but is not confirmed.
- `COMPLETED`: The physical workspace storage was safely removed and the logical workspace is `CLEANED`.
- `FAILED`: Cleanup failed with a known outcome.
- `UNKNOWN`: The physical deletion outcome cannot be established.

An `UNKNOWN` cleanup outcome must be reconciled before another destructive operation is attempted.

Cleanup must be idempotent.

A missing physical directory does not automatically prove that a previous cleanup operation completed successfully. The operation history and ownership evidence must be checked.

### 9.3 Cleanup scope

Cleanup applies only to storage owned by the specified workspace.

It must not delete:

- Shared project directories.
- Git repositories outside the managed workspace boundary.
- Persisted ArtifactRepository content.
- Other workspace storage.
- Platform configuration or secrets.
- Unrelated filesystem content.

## 10. Public WorkspaceManager Interface

### 10.1 WorkspaceManager

The public facade exposes the following operations:

```python
from typing import Protocol


class WorkspaceManager(Protocol):

    def create_workspace(
        self,
        request: WorkspaceCreationRequest
    ) -> WorkspaceCreationResult:
        """Create and initialize an isolated workspace."""
        ...

    def get_workspace(
        self,
        workspace_id: str
    ) -> WorkspaceSnapshot | None:
        """Retrieve the latest persisted workspace snapshot."""
        ...

    def list_workspaces(
        self,
        query: WorkspaceListQuery
    ) -> WorkspaceListResult:
        """List workspaces matching the supplied filters."""
        ...

    def prepare_for_execution(
        self,
        request: WorkspacePreparationRequest
    ) -> WorkspacePreparationResult:
        """Prepare a workspace for exclusive execution use."""
        ...

    def finalize_execution(
        self,
        request: WorkspaceFinalizationRequest
    ) -> WorkspaceFinalizationResult:
        """Finalize workspace use after confirmed execution termination."""
        ...

    def mark_execution_uncertain(
        self,
        request: WorkspaceExecutionUncertaintyRequest
    ) -> WorkspaceExecutionUncertaintyResult:
        """Preserve the workspace as unavailable when execution outcome is uncertain."""
        ...

    def update_retention(
        self,
        request: WorkspaceRetentionRequest
    ) -> WorkspaceRetentionResult:
        """Update the explicit retention policy of a workspace."""
        ...

    def cleanup(
        self,
        request: WorkspaceCleanupRequest
    ) -> WorkspaceCleanupResult:
        """Safely remove a workspace and its managed storage."""
        ...
```

The public facade does not expose:

- Physical filesystem paths.
- SQLite repositories.
- Docker containers.
- Git command execution.
- Internal lifecycle services.
- Internal storage adapter implementations.
- Direct mutation of workspace metadata.

### 10.2 Operation responsibilities

| Operation | Responsibility |
|---|---|
| `create_workspace` | Create identity, storage and initial content |
| `get_workspace` | Retrieve current workspace information |
| `list_workspaces` | Query workspaces with stable pagination |
| `prepare_for_execution` | Establish exclusive execution use and controlled access |
| `finalize_execution` | Release execution association after verified termination |
| `mark_execution_uncertain` | Preserve workspace isolation when execution outcome is unknown |
| `update_retention` | Modify explicit retention policy |
| `cleanup` | Safely delete managed workspace storage |

## 11. ExecutionController Integration Contract

### 11.1 WorkspaceManagerPort

ExecutionController requires a narrow dependency on WorkspaceManager.

Its port must expose only the operations needed to coordinate execution use.

The conceptual interface currently present in `execution-controller-interface.md` is superseded by the following contract:

```python
class WorkspaceManagerPort(Protocol):

    def prepare_for_execution(
        self,
        request: WorkspacePreparationRequest
    ) -> WorkspacePreparationResult:
        """Prepare the workspace and return controlled execution access."""
        ...

    def finalize_execution(
        self,
        request: WorkspaceFinalizationRequest
    ) -> WorkspaceFinalizationResult:
        """Finalize workspace use after confirmed process termination."""
        ...

    def mark_execution_uncertain(
        self,
        request: WorkspaceExecutionUncertaintyRequest
    ) -> WorkspaceExecutionUncertaintyResult:
        """Keep the workspace unavailable when execution outcome is uncertain."""
        ...
```

ExecutionController does not require access to workspace creation, retention administration or cleanup operations through this port.

Those operations belong to the public WorkspaceManager application interface and their authorized callers.

### 11.2 Execution preparation sequence

The expected interaction is:

1. ExecutionController admits an execution.
2. It obtains the required resource reservation from ResourceManager.
3. It requests workspace preparation from WorkspaceManager.
4. WorkspaceManager validates workspace ownership, availability and isolation.
5. WorkspaceManager establishes exclusive execution association.
6. WorkspaceManager returns a `WorkspaceExecutionAccess` descriptor.
7. ExecutionController passes the controlled access reference to its execution adapter.
8. The adapter resolves the reference through a trusted infrastructure boundary.
9. The adapter mounts the workspace using the specified access mode.
10. ExecutionController starts and supervises the process.

The execution process must not start if workspace preparation fails or remains uncertain.

### 11.3 Execution finalization sequence

After execution:

1. ExecutionController observes the technical outcome.
2. It establishes whether the underlying process has terminated.
3. If termination is confirmed, it obtains trusted termination evidence.
4. It requests workspace finalization.
5. WorkspaceManager invalidates the execution access reference and releases the exclusive association.
6. The workspace becomes available or remains subject to its applicable lifecycle policy.

Workspace finalization does not automatically delete workspace contents.

### 11.4 Uncertain execution outcome

If ExecutionController cannot establish process termination:

1. It must not report successful finalization.
2. It must not provide fabricated termination evidence.
3. It reports execution uncertainty to WorkspaceManager.
4. WorkspaceManager preserves the execution association and marks the workspace `UNKNOWN`.
5. The workspace remains unavailable for new executions and cleanup.
6. Recovery reconciles the execution and workspace states.

A `TIMED_OUT` execution must follow this procedure unless termination is independently confirmed.

### 11.5 Required alignment with ExecutionController specification

The existing `WorkspaceManagerPort` in `execution-controller-interface.md` is conceptual and currently returns `None` for both preparation and finalization.

The following alignment is required:

- Preparation must return `WorkspacePreparationResult`, including controlled access information.
- Finalization must receive `WorkspaceFinalizationRequest` with trusted termination evidence.
- An uncertainty-reporting operation must be available.
- The execution adapter must consume an opaque access reference rather than an unrestricted host path.

This alignment changes the dependency contract, not ExecutionController's ownership of technical process lifecycle.

## 12. Internal Interfaces

The following internal interfaces are proposed to preserve dependency inversion.

They are implementation-facing contracts and are not exposed as the public WorkspaceManager API.

### 12.1 WorkspaceStorageAdapter

```python
class WorkspaceStorageAdapter(Protocol):

    def create(
        self,
        workspace_id: str
    ) -> str:
        """Create managed physical storage and return an opaque storage reference."""
        ...

    def inspect(
        self,
        storage_reference: str
    ) -> "WorkspaceStorageInspection":
        """Inspect managed storage without exposing its physical path."""
        ...

    def delete(
        self,
        storage_reference: str,
        operation_id: str
    ) -> "WorkspaceStorageOperationResult":
        """Safely delete the managed physical storage."""
        ...

    def create_access_reference(
        self,
        storage_reference: str,
        execution_id: str,
        access_mode: WorkspaceAccessMode
    ) -> str:
        """Create a controlled execution access reference."""
        ...

    def revoke_access_reference(
        self,
        access_reference: str
    ) -> None:
        """Revoke a previously issued execution access reference."""
        ...
```

The adapter must:

- Enforce managed storage boundaries.
- Prevent path traversal.
- Validate storage ownership.
- Handle symbolic links safely.
- Avoid exposing host paths to untrusted callers.
- Report partial and uncertain operations.
- Ensure that deletion cannot escape the workspace boundary.

The returned strings are opaque infrastructure references, not filesystem paths.

### 12.2 WorkspaceSourceProvider

```python
class WorkspaceSourceProvider(Protocol):

    def initialize(
        self,
        source_reference: WorkspaceSourceReference,
        storage_reference: str,
        operation_id: str
    ) -> "WorkspaceSourceOperationResult":
        """Initialize workspace storage from an exact source revision."""
        ...
```

The implementation must:

- Resolve the exact requested revision.
- Delegate Git operations to GitService when applicable.
- Avoid implicit latest-version behavior.
- Preserve source initialization failures.
- Never expose credentials in results or logs.

### 12.3 WorkspaceRepository

```python
class WorkspaceRepository(Protocol):

    def create(
        self,
        snapshot: WorkspaceSnapshot
    ) -> None:
        """Persist a new workspace snapshot."""
        ...

    def get(
        self,
        workspace_id: str
    ) -> WorkspaceSnapshot | None:
        """Retrieve the latest workspace snapshot."""
        ...

    def update(
        self,
        snapshot: WorkspaceSnapshot,
        expected_version: int
    ) -> WorkspaceSnapshot:
        """Persist an optimistic-concurrency-protected update."""
        ...

    def list(
        self,
        query: WorkspaceListQuery
    ) -> WorkspaceListResult:
        """List persisted workspaces."""
        ...
```

The repository owns workspace metadata persistence.

It does not own physical workspace content.

### 12.4 WorkspaceOperationRepository

```python
class WorkspaceOperationRepository(Protocol):

    def get_by_idempotency_key(
        self,
        idempotency_key: str
    ) -> "WorkspaceOperationSnapshot | None":
        """Retrieve an existing operation by its idempotency identity."""
        ...

    def save(
        self,
        operation: "WorkspaceOperationSnapshot"
    ) -> None:
        """Persist an operation snapshot."""
        ...

    def get(
        self,
        operation_id: str
    ) -> "WorkspaceOperationSnapshot | None":
        """Retrieve an operation by its identifier."""
        ...
```

The operation repository must preserve:

- Operation identity.
- Operation type.
- Idempotency identity.
- Request fingerprint.
- Operation status.
- Result reference.
- Error information.
- Creation and update timestamps.
- Correlation information.

An operation with an uncertain outcome must remain distinguishable from a confirmed failure.

### 12.5 ExecutionControllerRecoveryPort

Workspace recovery requires a trusted way to inspect associated execution outcomes.

The narrow dependency is:

```python
class ExecutionControllerRecoveryPort(Protocol):

    def get_execution(
        self,
        execution_id: str
    ) -> "ExecutionSnapshot | None":
        """Retrieve the latest known execution state."""
        ...

    def reconcile_execution(
        self,
        execution_id: str
    ) -> "ExecutionSnapshot":
        """Reconcile the execution against its underlying infrastructure."""
        ...
```

WorkspaceManager uses this dependency only to establish whether an associated execution may still use the workspace.

It does not start, cancel or otherwise control the execution.

The returned execution state must not be interpreted as termination evidence when its semantics do not establish that the underlying process has stopped.

## 13. Persistence and Transactional Consistency

### 13.1 Persistence model

The MVP uses SQLite for workspace metadata and operation records.

Physical workspace contents are stored separately through WorkspaceStorageAdapter.

Persistence must preserve:

- Workspace identity.
- Project and task associations.
- Workspace purpose.
- Lifecycle state.
- Workspace version.
- Storage reference.
- Source reference.
- Active execution association.
- Retention policy.
- Operation records.
- Idempotency information.
- Correlation and causation information.
- Timestamps.

### 13.2 Optimistic concurrency

Workspace metadata updates use `workspace_version`.

A mutating request that includes `expected_workspace_version` must be rejected if the persisted version has changed.

Concurrent preparation attempts must be serialized or protected by an atomic conditional update.

Only one execution may acquire a workspace successfully.

### 13.3 Transactional Outbox

Workspace lifecycle changes that publish domain events must use the existing EventPublisher and Transactional Outbox infrastructure.

The following must be persisted atomically where applicable:

- Workspace metadata changes.
- Operation state changes.
- Corresponding Outbox event records.

WorkspaceManager must not create an independent Event Log or Outbox implementation.

### 13.4 Filesystem and database consistency

SQLite and filesystem operations cannot be assumed to participate in one atomic transaction.

The implementation must use explicit operation states and recovery to handle interruptions between physical storage changes and metadata persistence.

Examples include:

- Physical storage created but workspace metadata not finalized.
- Metadata created but source initialization incomplete.
- Cleanup requested but physical deletion interrupted.
- Physical deletion completed but the final metadata update not persisted.
- Access reference created but execution preparation not confirmed.

Such cases must be reconciled rather than silently treated as successful.

## 14. Idempotency

All mutating public operations must define idempotency behavior.

The following operations require idempotency keys:

- `create_workspace`
- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`
- `update_retention`
- `cleanup`

Rules:

1. Equivalent requests with the same key must return the existing operation outcome.
2. The same key with materially different request content must produce an idempotency conflict.
3. An uncertain operation must be reconciled using its original identity.
4. Repeated cleanup must not cause deletion outside the managed workspace.
5. Repeated preparation for the same execution must not create duplicate ownership associations.
6. Preparation for a different execution must be rejected while another execution owns the workspace.
7. A completed finalization must not be applied to a different execution.
8. The request fingerprint must include all fields that materially affect the operation.

The exact fingerprint algorithm and canonical serialization format will be established during implementation.

## 15. Event Contracts

WorkspaceManager uses the existing EventPublisher and Transactional Outbox.

The following event types are defined as the initial proposal:

| Event | Meaning |
|---|---|
| `WORKSPACE_CREATED` | Workspace creation completed |
| `WORKSPACE_CREATION_FAILED` | Workspace creation failed |
| `WORKSPACE_PREPARATION_STARTED` | Preparation began |
| `WORKSPACE_PREPARED` | Workspace is ready for the specified execution |
| `WORKSPACE_EXECUTION_FINALIZED` | Execution use was safely finalized |
| `WORKSPACE_EXECUTION_UNKNOWN` | Execution outcome is uncertain |
| `WORKSPACE_CLEANUP_REQUESTED` | Cleanup was accepted |
| `WORKSPACE_CLEANED` | Physical cleanup was confirmed |
| `WORKSPACE_CLEANUP_FAILED` | Cleanup failed with a known outcome |
| `WORKSPACE_STATE_UNKNOWN` | Workspace state cannot be established |
| `WORKSPACE_RECOVERY_REQUIRED` | Reconciliation is required |
| `WORKSPACE_RECOVERY_COMPLETED` | Reconciliation completed |
| `WORKSPACE_RETENTION_CHANGED` | Retention policy changed |

Event payloads must preserve relevant identifiers, versions and operation references.

They must not expose physical filesystem paths, secrets, credentials or unrestricted environment data.

Event schemas must be versioned under the platform's established event contract conventions.

## 16. Error Handling

WorkspaceManager uses the existing `PlatformError` contract.

It must not introduce an unrelated error hierarchy.

Representative error codes include:

| Error code | Meaning |
|---|---|
| `WORKSPACE_NOT_FOUND` | Workspace identifier does not exist |
| `WORKSPACE_REQUEST_INVALID` | Workspace request is structurally invalid |
| `WORKSPACE_ALREADY_EXISTS` | Workspace identity conflicts with an existing workspace |
| `WORKSPACE_PROJECT_MISMATCH` | Workspace belongs to another project |
| `WORKSPACE_TASK_MISMATCH` | Workspace belongs to another task |
| `WORKSPACE_NOT_READY` | Workspace cannot currently be used |
| `WORKSPACE_ALREADY_IN_USE` | Another execution owns the workspace |
| `WORKSPACE_EXECUTION_MISMATCH` | Execution does not match the workspace association |
| `WORKSPACE_ACCESS_DENIED` | Requested workspace access is not permitted |
| `WORKSPACE_SOURCE_UNAVAILABLE` | Required source material cannot be obtained |
| `WORKSPACE_SOURCE_REVISION_NOT_FOUND` | Exact requested source revision is unavailable |
| `WORKSPACE_STORAGE_ERROR` | Physical storage operation failed |
| `WORKSPACE_ISOLATION_VIOLATION` | Requested operation violates isolation requirements |
| `WORKSPACE_CLEANUP_NOT_SAFE` | Cleanup preconditions are not satisfied |
| `WORKSPACE_RETENTION_REQUIRED` | Workspace must be retained |
| `WORKSPACE_EXECUTION_NOT_TERMINATED` | Termination has not been confirmed |
| `WORKSPACE_STATE_UNKNOWN` | Actual workspace state cannot be established |
| `WORKSPACE_RECOVERY_REQUIRED` | Workspace requires reconciliation |
| `WORKSPACE_CONCURRENCY_CONFLICT` | Concurrent update or preparation conflict |
| `WORKSPACE_VERSION_CONFLICT` | Expected workspace version is stale |
| `WORKSPACE_IDEMPOTENCY_CONFLICT` | Idempotency key was reused with different content |
| `WORKSPACE_OPERATION_UNKNOWN` | Operation outcome cannot be established |

Error rules:

1. `code` is the stable classification identifier.
2. `message` is descriptive and must not be used for programmatic classification.
3. `component` identifies `WorkspaceManager` or the responsible infrastructure boundary.
4. `correlation_id` is preserved.
5. `details` contains structured diagnostic information without secrets.
6. `retryable=True` does not authorize automatic repetition.
7. Unknown outcomes must not be assumed safe to repeat.

The final catalogue must remain compatible with the platform's error contracts.

## 17. Security Requirements

The public contracts and implementation must enforce:

1. Workspace identifiers are not authorization tokens.
2. Host filesystem paths are not exposed to agents.
3. Storage references are opaque.
4. Access references are scoped to a workspace and execution.
5. Workspace ownership is validated on every mutating operation.
6. Project and task associations cannot be silently changed.
7. Path traversal and unsafe symbolic-link access are prevented.
8. Cleanup cannot escape the managed workspace boundary.
9. Execution access mode is explicit.
10. Execution access is revoked after safe finalization.
11. Unknown execution outcomes preserve workspace isolation.
12. Retention restrictions cannot be bypassed by cleanup requests.
13. Credentials and secrets are never included in workspace snapshots or events.
14. Authorization remains centralized through Orchestrator and the established platform path.

## 18. Recovery Requirements

WorkspaceRecoveryService is responsible for reconciling persistent workspace metadata with physical storage and execution state.

Recovery must:

1. Identify workspaces left in transitional states.
2. Inspect the latest persisted workspace snapshot.
3. Inspect physical storage through WorkspaceStorageAdapter.
4. Reconcile active execution associations with ExecutionController.
5. Preserve `UNKNOWN` when evidence is insufficient.
6. Prevent reuse while an execution may still be active.
7. Prevent cleanup while execution or storage state is uncertain.
8. Detect orphaned physical directories.
9. Detect metadata records whose storage is missing.
10. Avoid deleting data without verified ownership.
11. Persist reconciliation outcomes.
12. Be idempotent.

Recovery is an internal operational capability. It must not be exposed as an unrestricted agent operation.

## 19. ResourceManager Integration

WorkspaceManager may report storage usage and workspace storage requirements.

It must not maintain an independent global storage budget.

The architectural design leaves open whether workspace storage requires a ResourceManager reservation.

The MVP interface therefore does not define an automatic storage reservation operation.

If implementation establishes that workspace creation must reserve global storage capacity, the integration must use the approved ResourceManager contracts and be documented explicitly.

WorkspaceManager must not directly modify ResourceManager accounting.

## 20. Contract Compatibility and Implementation Boundaries

The implementation must preserve compatibility with:

- `WorkspaceManager` architectural responsibilities.
- `ExecutionController` execution lifecycle.
- `ResourceManager` global resource accounting.
- `ProjectService` project identity.
- `TaskService` task identity and business state.
- `ArtifactRepository` artifact identity and version history.
- `GitService` source-control operations.
- Existing `PlatformError` contracts.
- Existing EventPublisher, Event Log and Transactional Outbox contracts.

The interface must not introduce:

- A second execution lifecycle.
- A second artifact repository.
- A second Git implementation.
- A second global resource accounting mechanism.
- An alternative authorization system.
- A separate event infrastructure.

## 21. Open Implementation Considerations

The following details remain open and must be resolved before or during implementation:

1. Exact workspace identifier generation strategy.
2. Exact source provider catalogue and GitService mapping.
3. Exact access-reference representation and secure resolution mechanism.
4. Exact termination evidence catalogue and verification process.
5. Exact storage adapter operations for partial creation and deletion.
6. Exact SQLite schema and transaction boundaries.
7. Exact idempotency fingerprint and canonical serialization algorithm.
8. Exact event payload schemas and versions.
9. Exact cleanup scheduling mechanism.
10. Exact default retention policy.
11. Exact filesystem permissions and symbolic-link handling.
12. Exact workspace size limits, if configured.
13. Whether storage capacity must be reserved through ResourceManager.
14. Exact recovery behavior for orphaned physical directories.
15. Exact recovery behavior for missing physical storage.
16. Exact policy for source initialization failure.
17. Exact access-reference revocation behavior after uncertain execution outcomes.
18. Exact module organization and validation implementation.

These details must preserve the invariants and responsibility boundaries defined in the approved architecture.

## 22. Status and Change Control

This document is version `0.1` and is submitted for review.

It becomes the approved interface baseline only after user review and acceptance.

Changes that alter public contract semantics or introduce incompatible structures require a new document version.

Implementation details may be refined without changing the agreed responsibilities, lifecycle invariants or safety requirements.