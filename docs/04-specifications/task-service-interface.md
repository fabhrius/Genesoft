# TaskService — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** TaskService Interface Specification  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial specification proposal  
**Destination:** `docs/04-specifications/task-service-interface.md`

---

## 1. Purpose

This document defines the public and internal interfaces, data contracts, enumerations, operation semantics, and persistence contracts of the `TaskService` component.

It translates the responsibilities established in `task-service-design.md` into explicit software contracts.

TaskService is the authoritative application service for task information, task dependencies, assignments, priorities, and task lifecycle state.

The specification must be interpreted consistently with:

- `docs/03-architecture/task-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/agent-contracts.md`

TaskService must not duplicate contracts or responsibilities already owned by other components.

## 2. Design Principles

The interfaces defined here follow these principles:

1. **Explicit contracts:** Every public operation has defined inputs, outputs, and semantics.
2. **Immutability:** Public data contracts are immutable from the consumer's perspective.
3. **Single ownership:** TaskService owns authoritative task business state.
4. **Version control:** State-changing operations use optimistic concurrency.
5. **Traceability:** Operations preserve task, project, correlation, causation, and operation identifiers.
6. **Idempotency:** Operations with side effects support safe duplicate-request handling according to their defined guarantees.
7. **Explicit outcomes:** Success, rejection, known failure, and uncertain outcome are distinguishable.
8. **No implicit authorization:** Request metadata does not grant permissions.
9. **No duplicated lifecycle:** Task state is distinct from project lifecycle and technical execution state.
10. **Contract evolution:** Incompatible changes require a new contract version.

## 3. Contract Conventions

### 3.1 Language and Types

The examples use Python 3.11+ type annotations.

The contracts are conceptual Python interfaces and data structures. The final implementation may use a validation library or other compatible representation, provided the documented semantics and invariants are preserved.

### 3.2 Immutability

Public data contracts use frozen dataclasses.

Collections are represented using immutable types such as:

- `tuple`
- `frozenset`
- Read-only mappings or equivalent deeply immutable structures.

A frozen dataclass containing a mutable nested dictionary is not considered deeply immutable.

Nested mappings must be normalized or wrapped in an immutable representation before being exposed.

### 3.3 Identifiers

Identifiers are non-empty strings unless explicitly stated otherwise.

The following identifiers have distinct meanings:

- `task_id`: stable identity of a logical task.
- `project_id`: identity of the owning project.
- `assignment_id`: identity of an assignment record.
- `dependency_id`: identity of a dependency relationship.
- `operation_id`: identity of a logical operation.
- `correlation_id`: identifier linking related platform operations.
- `causation_id`: identifier of the preceding operation or event, when applicable.
- `idempotency_key`: identifier used to recognize repeated delivery of a logical request.

Identifiers must not be interchangeable merely because they share the same underlying representation.

### 3.4 Timestamps

Timestamps use timezone-aware `datetime` values.

All persisted timestamps must use a consistent platform convention, preferably UTC.

A timestamp must not be used as a substitute for a version or stable operation identifier.

### 3.5 Optional Information

An optional field uses `None` only when the information is genuinely absent or not applicable.

An empty string must not be used to represent missing information.

### 3.6 Version Numbers

Task versions are positive integers.

A newly persisted task starts at version `1`.

Every effective update to the task aggregate increments its version by exactly one.

A no-op operation does not increment the version.

Dependency and assignment changes that modify the task aggregate must participate in its concurrency control.

### 3.7 Aggregate Boundaries

The task aggregate includes:

- Core task information.
- Current task status.
- Current priority.
- Current assignment.
- Task dependency relationships.
- Task version.

Historical records may be stored separately, but their updates must preserve aggregate consistency.

Agent invocations, technical executions, artifacts, and project lifecycle records are not part of the TaskService aggregate.

## 4. Enumerations

### 4.1 TaskStatus

Represents the authoritative business state of a task.

```python
from enum import Enum


class TaskStatus(str, Enum):
    PENDING = "PENDING"
    READY = "READY"
    ACTIVE = "ACTIVE"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"
```

Semantics:

| Status | Meaning |
|---|---|
| `PENDING` | The task exists but is not yet eligible for activation. |
| `READY` | The task's prerequisites are satisfied and it may be considered for activation. |
| `ACTIVE` | The task has been activated and is available for work. |
| `BLOCKED` | A condition prevents the task from proceeding. |
| `COMPLETED` | The task's acceptance conditions have been satisfied and completion has been confirmed. |
| `FAILED` | The current task attempt has failed and requires an explicit next action. |
| `CANCELLED` | The task has been explicitly cancelled. |

`READY` does not mean that an agent has been assigned or that technical execution has started.

`ACTIVE` does not imply that an agent invocation or technical execution is currently running.

### 4.2 TaskPriority

Uses the platform's established priority levels.

```python
class TaskPriority(str, Enum):
    LOW = "LOW"
    NORMAL = "NORMAL"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"
```

Priority influences planning and scheduling but does not override authorization, approvals, project lifecycle restrictions, Emergency Stop, dependencies, or resource limits.

### 4.3 TaskType

Identifies the general nature of the work.

```python
class TaskType(str, Enum):
    ANALYSIS = "ANALYSIS"
    DESIGN = "DESIGN"
    IMPLEMENTATION = "IMPLEMENTATION"
    REVIEW = "REVIEW"
    TESTING = "TESTING"
    DOCUMENTATION = "DOCUMENTATION"
    INTEGRATION = "INTEGRATION"
    MAINTENANCE = "MAINTENANCE"
```

The initial catalogue is controlled.

Additional values may be introduced through compatible contract evolution.

Task type does not automatically select an agent or authorize an operation.

### 4.4 TaskOperationStatus

Represents the outcome of a TaskService operation.

```python
class TaskOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `SUCCESS`: The operation completed and its resulting state is known.
- `REJECTED`: The request was not accepted because a business or contract condition was not satisfied.
- `FAILED`: The operation failed and the failure outcome is known.
- `UNKNOWN`: The final outcome cannot currently be established.

`UNKNOWN` must not be interpreted as `FAILED`.

### 4.5 TaskRepositoryUpdateStatus

Defines the result of a conditional repository update.

```python
class TaskRepositoryUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    NOT_FOUND = "NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `UPDATED`: The task existed, the expected version matched, and the update was persisted.
- `UNCHANGED`: The task existed and the requested resulting state was already present.
- `NOT_FOUND`: The task does not exist.
- `VERSION_MISMATCH`: The task exists, but its current version differs from the expected version.

`UNCHANGED` must not increment the task version, update `updated_at`, or produce a state-change event.

`NOT_FOUND` and `VERSION_MISMATCH` must not modify persisted state.

The repository must determine these outcomes atomically with the conditional update.

### 4.6 TaskDependencyUpdateStatus

Defines the result of a conditional dependency update.

```python
class TaskDependencyUpdateStatus(str, Enum):
    ADDED = "ADDED"
    REMOVED = "REMOVED"
    UNCHANGED = "UNCHANGED"
    TASK_NOT_FOUND = "TASK_NOT_FOUND"
    DEPENDENCY_TASK_NOT_FOUND = "DEPENDENCY_TASK_NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `ADDED`: The dependency relationship was persisted.
- `REMOVED`: The dependency relationship was removed.
- `UNCHANGED`: The requested relationship already had the requested state.
- `TASK_NOT_FOUND`: The dependent task does not exist.
- `DEPENDENCY_TASK_NOT_FOUND`: The prerequisite task does not exist.
- `VERSION_MISMATCH`: The dependent task has a different current version.

Cycle detection and cross-project validation are performed before persistence.

A dependency update must not partially modify the graph.

## 5. Core Task Data Contracts

### 5.1 TaskAssignment

Represents the current assignment of a task.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class TaskAssignment:
    assignment_id: str
    assignee_id: str
    assignee_type: str
    assigned_at: datetime
    assigned_by: str
```

Invariants:

1. All identifiers are required and non-empty.
2. `assignee_id` identifies an agent or another recognized platform responsibility.
3. `assignee_type` belongs to a controlled catalogue.
4. `assigned_at` is timezone-aware.
5. `assigned_by` identifies the actor or authorized component responsible for the assignment.
6. An assignment does not authorize agent invocation.
7. An assignment does not imply that work has started.
8. Assignment history is preserved when reassignment occurs.

`assignee_type` initially supports:

- `AGENT`
- `ROLE`

A role assignment identifies a logical responsibility rather than a concrete agent implementation.

AgentManager remains responsible for validating agent compatibility and invocation eligibility.

### 5.2 TaskDependency

Represents a prerequisite relationship.

```python
@dataclass(frozen=True)
class TaskDependency:
    dependency_id: str
    prerequisite_task_id: str
    created_at: datetime
```

Invariants:

1. All identifiers are required and non-empty.
2. `prerequisite_task_id` identifies an existing task.
3. The prerequisite and dependent task belong to the same project.
4. A task cannot depend on itself.
5. Duplicate prerequisite relationships are not allowed.
6. `created_at` is timezone-aware.
7. The relationship is directional.
8. Dependency satisfaction is determined from the authoritative prerequisite task state.

The containing `TaskSnapshot` identifies the dependent task.

A dependency is satisfied when its prerequisite task reaches `COMPLETED`.

`FAILED` and `CANCELLED` do not satisfy a dependency automatically.

### 5.3 TaskBlocker

Represents a recorded reason preventing task progression.

```python
@dataclass(frozen=True)
class TaskBlocker:
    blocker_id: str
    category: str
    description: str
    source_ref: str | None
    created_at: datetime
```

Invariants:

1. `blocker_id`, `category`, and `description` are required.
2. `source_ref` identifies the authoritative source when one exists.
3. `created_at` is timezone-aware.
4. The category belongs to a controlled catalogue.
5. A blocker does not grant permission to modify the referenced source.
6. A blocker must not be removed merely because an agent claims that the underlying condition has disappeared.

Initial blocker categories may include:

- `DEPENDENCY`
- `APPROVAL`
- `INFORMATION`
- `ARCHITECTURE`
- `EXTERNAL_RESOURCE`
- `EXECUTION`
- `USER_INTERVENTION`
- `OTHER`

The exact category catalogue may evolve.

### 5.4 TaskSnapshot

Represents an immutable view of a task at a particular persisted version.

```python
@dataclass(frozen=True)
class TaskSnapshot:
    task_id: str
    project_id: str
    title: str
    description: str
    objectives: tuple[str, ...]
    constraints: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    task_type: TaskType
    priority: TaskPriority
    status: TaskStatus
    dependencies: tuple[TaskDependency, ...]
    assignment: TaskAssignment | None
    blockers: tuple[TaskBlocker, ...]
    artifact_refs: tuple[str, ...]
    created_at: datetime
    updated_at: datetime
    version: int
```

Invariants:

1. `task_id` and `project_id` are stable and non-empty.
2. `title` and `description` are non-empty.
3. `task_type`, `priority`, and `status` are valid enumerations.
4. Collection fields are immutable.
5. `version` is positive.
6. `created_at` cannot be later than `updated_at`.
7. `created_at` remains unchanged throughout the task lifetime.
8. `updated_at` changes only when an effective task aggregate update is persisted.
9. `artifact_refs` contains no duplicate references.
10. Dependency identifiers and prerequisite task identifiers are unique within the snapshot.
11. `blockers` must be consistent with the task status.
12. A `BLOCKED` task must contain at least one active blocker.
13. A task in a non-blocked state must not expose active blockers as though they still prevent progression.
14. An assignment does not imply that an agent invocation is running.
15. Artifact references identify resources owned by the appropriate artifact-management component.

The snapshot deliberately excludes:

- Project phase.
- Project operational status.
- Agent invocation status.
- Technical execution status.
- Approval decisions.
- LLM provider information.
- Runtime process information.

These values belong to their respective authoritative components.

### 5.5 TaskCreationRequest

Defines the information required to create a task.

```python
@dataclass(frozen=True)
class TaskCreationRequest:
    project_id: str
    title: str
    description: str
    objectives: tuple[str, ...]
    constraints: tuple[str, ...]
    acceptance_criteria: tuple[str, ...]
    task_type: TaskType
    priority: TaskPriority
    dependency_task_ids: tuple[str, ...]
    artifact_refs: tuple[str, ...]
```

Invariants:

1. `project_id`, `title`, and `description` are required.
2. Collection fields are present even when empty.
3. `task_type` and `priority` must be supported.
4. `dependency_task_ids` contains no duplicates.
5. A task cannot depend on itself; the newly created task identifier is generated by TaskService.
6. All dependency tasks must belong to the same project.
7. The resulting dependency graph must not contain a cycle.
8. Artifact references must be structurally valid.
9. The request must not contain an initial task status; TaskService determines it.
10. The request must not contain an arbitrary task identifier supplied by the caller.

The initial task status is determined by TaskService:

- `PENDING` when one or more prerequisites remain incomplete.
- `READY` when all prerequisites are satisfied and the task is otherwise eligible.

Task creation does not activate the task or invoke an agent.

### 5.6 TaskUpdateRequest

Defines an administrative update to task information.

```python
@dataclass(frozen=True)
class TaskUpdateRequest:
    task_id: str
    expected_version: int
    title: str | None = None
    description: str | None = None
    objectives: tuple[str, ...] | None = None
    constraints: tuple[str, ...] | None = None
    acceptance_criteria: tuple[str, ...] | None = None
    task_type: TaskType | None = None
    artifact_refs: tuple[str, ...] | None = None
```

Invariants:

1. `task_id` is required.
2. `expected_version` is positive.
3. At least one mutable field must be supplied.
4. `None` means that the field is not being changed.
5. An empty tuple means that a collection is intentionally being cleared.
6. The request cannot directly modify `project_id`, `status`, `priority`, `assignment`, or `dependencies`.
7. The request cannot modify `created_at`, `updated_at`, or `version`.
8. Updating task information must preserve all unrelated fields.
9. Changes must be validated against the current task state.

Priority, assignment, dependencies, and lifecycle state have dedicated operations.

### 5.7 TaskListQuery

Defines task retrieval filters and pagination.

```python
@dataclass(frozen=True)
class TaskListQuery:
    project_id: str
    statuses: tuple[TaskStatus, ...] = ()
    priorities: tuple[TaskPriority, ...] = ()
    task_types: tuple[TaskType, ...] = ()
    assignee_id: str | None = None
    limit: int = 50
    cursor: str | None = None
```

Invariants:

1. `project_id` is required.
2. Filter collections contain no duplicates.
3. `limit` must be positive and cannot exceed the configured maximum.
4. `cursor` is opaque to callers.
5. Filters are combined using AND semantics between filter categories.
6. Values within one filter category use OR semantics.
7. Results are restricted to the specified project.
8. The query does not modify task state.

### 5.8 TaskListResult

```python
@dataclass(frozen=True)
class TaskListResult:
    tasks: tuple[TaskSnapshot, ...]
    next_cursor: str | None
```

Invariants:

1. `tasks` is immutable.
2. Every task belongs to the requested project.
3. Results follow a stable ordering by `task_id`.
4. `next_cursor` is `None` when no further page is available.
5. Pagination does not promise a global snapshot across multiple requests.
6. Each page is evaluated against the persisted data available when that page is queried.

## 6. Task Operation Contracts

### 6.1 TaskOperationResult

Represents the outcome of a TaskService operation.

```python
@dataclass(frozen=True)
class TaskOperationResult:
    status: TaskOperationStatus
    task: TaskSnapshot | None
    error: "PlatformError | None"
    operation_id: str
```

Invariants:

1. `operation_id` is required and identifies the logical operation.
2. `SUCCESS` must include the resulting task snapshot.
3. `REJECTED` and `FAILED` must include an appropriate `PlatformError`.
4. `UNKNOWN` must preserve the operation identifier for reconciliation.
5. `UNKNOWN` must not be treated as a confirmed failure.
6. A successful no-op returns the current task snapshot.
7. A result is an observation of the operation outcome and must not be rewritten to represent a later task update.

Valid combinations:

| Status | Task | Error | Meaning |
|---|---|---|---|
| `SUCCESS` | Present | None | Operation completed; resulting task state is known. |
| `REJECTED` | Optional | Present | Request was not accepted. |
| `FAILED` | Optional | Present | Operation failed with a known outcome. |
| `UNKNOWN` | Optional | Present or None | Final outcome cannot currently be established. |

### 6.2 TaskRequestMetadata

Operations requiring correlation and idempotency information use explicit request metadata.

```python
@dataclass(frozen=True)
class TaskRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str | None
```

Semantics:

- `correlation_id` links the operation to the wider platform interaction.
- `causation_id` identifies the preceding operation or event when applicable.
- `idempotency_key` identifies a logical request that must not be executed more than once.

Invariants:

1. `correlation_id` is required and non-empty.
2. `causation_id` is optional.
3. `idempotency_key` is optional only for operations whose contract does not require it.
4. Metadata does not grant authorization.
5. Actor identity and authorization context are obtained through the established platform execution and authorization contracts.
6. Components must propagate the received correlation identifier.

### 6.3 TaskPriorityUpdateRequest

```python
@dataclass(frozen=True)
class TaskPriorityUpdateRequest:
    task_id: str
    expected_version: int
    priority: TaskPriority
```

Invariants:

1. `task_id` is required.
2. `expected_version` is positive.
3. `priority` must be supported.
4. The request does not modify task status.
5. A no-op priority update does not increment the task version or publish a change event.

### 6.4 TaskAssignmentRequest

```python
@dataclass(frozen=True)
class TaskAssignmentRequest:
    task_id: str
    expected_version: int
    assignee_id: str
    assignee_type: str
```

Invariants:

1. All identifiers are required and non-empty.
2. `expected_version` is positive.
3. `assignee_type` belongs to the supported assignment catalogue.
4. The assignment must be compatible with the task and project restrictions.
5. An assignment does not authorize agent invocation.
6. Reassignment preserves the previous assignment in task history.
7. An active invocation is not silently changed by reassignment.

### 6.5 TaskUnassignmentRequest

```python
@dataclass(frozen=True)
class TaskUnassignmentRequest:
    task_id: str
    expected_version: int
    reason: str
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. The operation must be permitted in the current task state.
4. Previous assignment information is preserved in history.
5. Unassignment does not cancel an already running agent invocation.

### 6.6 TaskDependencyRequest

```python
@dataclass(frozen=True)
class TaskDependencyRequest:
    task_id: str
    prerequisite_task_id: str
    expected_version: int
```

Invariants:

1. Both task identifiers are required and non-empty.
2. The identifiers must refer to different tasks.
3. Both tasks must belong to the same project.
4. `expected_version` refers to the dependent task.
5. The resulting dependency graph must remain acyclic.
6. The operation must not modify the prerequisite task.
7. Dependency changes must be atomic with the dependent task aggregate update.

### 6.7 TaskActivationRequest

```python
@dataclass(frozen=True)
class TaskActivationRequest:
    task_id: str
    expected_version: int
    reason: str
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. The task must be in `READY`.
4. All dependencies must be satisfied.
5. The project must permit activation.
6. Required assignment and approval conditions must be satisfied when applicable.
7. The operation does not invoke an agent or start technical execution.

### 6.8 TaskBlockRequest

```python
@dataclass(frozen=True)
class TaskBlockRequest:
    task_id: str
    expected_version: int
    blocker: TaskBlocker
```

Invariants:

1. `task_id` is required.
2. `expected_version` is positive.
3. `blocker` must be valid.
4. Blocking an already blocked task must not create duplicate active blockers.
5. The operation preserves existing task information and history.

### 6.9 TaskUnblockRequest

```python
@dataclass(frozen=True)
class TaskUnblockRequest:
    task_id: str
    expected_version: int
    blocker_ids: tuple[str, ...]
    reason: str
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. `blocker_ids` contains at least one identifier and no duplicates.
4. Every specified blocker must exist and be active.
5. The operation must establish that the corresponding blocking conditions have been resolved or explicitly superseded through an authorized process.
6. The task becomes `READY` only if all other prerequisites are satisfied.
7. Otherwise, the task returns to `PENDING`.
8. Removing a blocker must not imply that an unrelated approval or dependency has been satisfied.

### 6.10 TaskCompletionRequest

```python
@dataclass(frozen=True)
class TaskCompletionRequest:
    task_id: str
    expected_version: int
    evidence_refs: tuple[str, ...]
    reason: str
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. `evidence_refs` contains no duplicate references.
4. Evidence must identify verifiable information relevant to the task's acceptance criteria.
5. Required approvals must already have been obtained through ApprovalService.
6. TaskService validates the presence and structural consistency of required evidence.
7. TaskService does not independently perform code review or testing.
8. The operation must not infer functional success from a technical execution result alone.
9. A successful operation changes the task status to `COMPLETED`.

### 6.11 TaskFailureRequest

```python
@dataclass(frozen=True)
class TaskFailureRequest:
    task_id: str
    expected_version: int
    reason: str
    evidence_refs: tuple[str, ...]
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. `evidence_refs` contains no duplicates.
4. The reason must describe the known failure condition.
5. Relevant agent invocation or execution references may be included as evidence.
6. Technical execution status remains owned by ExecutionController.
7. Previous results are preserved.
8. A successful operation changes the task status to `FAILED`.

### 6.12 TaskCancellationRequest

```python
@dataclass(frozen=True)
class TaskCancellationRequest:
    task_id: str
    expected_version: int
    reason: str
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. Cancellation is an explicit operation.
4. A cancelled task cannot be activated or retried without a separately defined authorized process.
5. Cancellation does not prove that an associated agent invocation or technical execution has stopped.
6. Required cancellation coordination with other components must occur through the authorized platform path.
7. A successful operation changes the task status to `CANCELLED`.

### 6.13 TaskRetryRequest

```python
@dataclass(frozen=True)
class TaskRetryRequest:
    task_id: str
    expected_version: int
    reason: str
    previous_attempt_ref: str | None
```

Invariants:

1. `task_id` and `reason` are required.
2. `expected_version` is positive.
3. `previous_attempt_ref` identifies a relevant previous task attempt or operation when available.
4. The task must be in a state eligible for retry.
5. A retry must preserve the logical task identity.
6. Previous attempt history must not be overwritten.
7. The operation must not retry an uncertain operation without reconciliation.
8. Technical execution retry decisions remain subject to ExecutionController.
9. The operation must respect configured retry limits.
10. A successful retry registration returns the task to `PENDING` or `READY`, according to its current prerequisites.

Task retry is not equivalent to technical execution retry.

The retry record does not create or modify an `ExecutionSnapshot`.

## 7. Task Lifecycle Contract

### 7.1 Allowed State Transitions

The initial transition model is:

| Current status | Allowed next status | Operation |
|---|---|---|
| `PENDING` | `READY` | Eligibility evaluation |
| `PENDING` | `BLOCKED` | Block |
| `PENDING` | `CANCELLED` | Cancel |
| `READY` | `ACTIVE` | Activate |
| `READY` | `PENDING` | Prerequisite becomes unsatisfied |
| `READY` | `BLOCKED` | Block |
| `READY` | `CANCELLED` | Cancel |
| `ACTIVE` | `BLOCKED` | Block |
| `ACTIVE` | `COMPLETED` | Complete |
| `ACTIVE` | `FAILED` | Fail |
| `ACTIVE` | `CANCELLED` | Cancel |
| `BLOCKED` | `READY` | Unblock, prerequisites satisfied |
| `BLOCKED` | `PENDING` | Unblock, prerequisites unsatisfied |
| `BLOCKED` | `CANCELLED` | Cancel |
| `FAILED` | `PENDING` | Register retry |
| `FAILED` | `CANCELLED` | Cancel |

No other transition is permitted in the MVP.

A transition must be applied through the corresponding TaskService operation.

### 7.2 Terminal States

`COMPLETED` and `CANCELLED` are terminal for the MVP.

A completed task cannot be reopened through an ordinary update operation.

A cancelled task cannot be reactivated through an ordinary activation operation.

If future requirements introduce reopening or superseding tasks, these must be explicit operations with historical traceability.

`FAILED` is not terminal because a controlled retry may be permitted.

### 7.3 READY State

`READY` indicates that the task's prerequisites have been satisfied.

TaskService is responsible for maintaining this state consistently.

When a prerequisite task is completed, the dependent tasks must be reevaluated.

This reevaluation may occur through idempotent event processing or an explicit reconciliation operation.

TaskService must not assume that event delivery is immediate or ordered globally.

Before activation, TaskService must verify the current authoritative dependency state rather than relying exclusively on a previous readiness evaluation.

### 7.4 BLOCKED State

A task in `BLOCKED` must have at least one active blocker.

When the final active blocker is removed:

- The task transitions to `READY` if all dependencies and other prerequisites are satisfied.
- Otherwise, it transitions to `PENDING`.

### 7.5 Completion

Completion requires a valid request and sufficient evidence for the applicable acceptance criteria.

TaskService records the completion outcome.

The completion operation does not automatically advance the project phase or complete the project.

WorkflowCoordinator evaluates the resulting workflow consequences.

## 8. Public TaskService Interface

### 8.1 Interface Definition

```python
from typing import Protocol


class TaskService(Protocol):

    def create_task(
        self,
        request: TaskCreationRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def get_task(
        self,
        task_id: str
    ) -> TaskSnapshot | None:
        ...

    def list_project_tasks(
        self,
        query: TaskListQuery
    ) -> TaskListResult:
        ...

    def update_task(
        self,
        request: TaskUpdateRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def update_priority(
        self,
        request: TaskPriorityUpdateRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def assign_task(
        self,
        request: TaskAssignmentRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def unassign_task(
        self,
        request: TaskUnassignmentRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def add_dependency(
        self,
        request: TaskDependencyRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def remove_dependency(
        self,
        request: TaskDependencyRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def request_activation(
        self,
        request: TaskActivationRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def block_task(
        self,
        request: TaskBlockRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def unblock_task(
        self,
        request: TaskUnblockRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def complete_task(
        self,
        request: TaskCompletionRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def fail_task(
        self,
        request: TaskFailureRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def cancel_task(
        self,
        request: TaskCancellationRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...

    def retry_task(
        self,
        request: TaskRetryRequest,
        metadata: TaskRequestMetadata
    ) -> TaskOperationResult:
        ...
```

### 8.2 Interface Semantics

`create_task`:

- Validates the request.
- Verifies that the project exists.
- Validates dependency references.
- Validates the resulting dependency graph.
- Generates a stable task identifier.
- Determines the initial task status.
- Persists the task and required event information atomically.
- Supports idempotent creation.

`get_task`:

- Returns the latest persisted task snapshot.
- Returns `None` when the task does not exist.
- Does not modify task state.

`list_project_tasks`:

- Returns tasks belonging to the specified project.
- Applies the requested filters.
- Uses stable pagination.
- Does not modify task state.

`update_task`:

- Applies permitted administrative changes.
- Requires the expected version.
- Preserves unrelated task information.
- Does not modify lifecycle status, priority, assignment, or dependencies.

`update_priority`:

- Applies a validated priority change.
- Does not modify task lifecycle status.
- Does not guarantee immediate execution.

`assign_task`:

- Validates the assignment.
- Records the new assignment.
- Preserves previous assignment history.
- Does not invoke an agent.

`unassign_task`:

- Removes the current assignment when permitted.
- Preserves assignment history.
- Does not cancel an active invocation.

`add_dependency`:

- Validates both task identities and project ownership.
- Rejects self-dependencies and cycles.
- Persists the relationship atomically.

`remove_dependency`:

- Removes the specified relationship when permitted.
- Preserves task and dependency history.
- Recalculates task eligibility when necessary.

`request_activation`:

- Validates the current task state and prerequisites.
- Changes `READY` to `ACTIVE`.
- Does not invoke an agent or create an execution.

`block_task`:

- Records an active blocker.
- Changes the task status to `BLOCKED`.
- Preserves existing task information.

`unblock_task`:

- Validates that the specified blockers have been resolved or superseded.
- Removes the active blockers.
- Recalculates eligibility.
- Changes the task status to `READY` or `PENDING`.

`complete_task`:

- Validates completion prerequisites and evidence.
- Records the completion outcome.
- Changes the task status to `COMPLETED`.

`fail_task`:

- Records a known failure outcome.
- Changes the task status to `FAILED`.
- Preserves previous results and references.

`cancel_task`:

- Validates cancellation eligibility.
- Records the reason.
- Changes the task status to `CANCELLED`.
- Does not claim that associated technical work has stopped.

`retry_task`:

- Validates retry eligibility.
- Checks retry limits and relevant previous outcomes.
- Records a new logical task attempt.
- Preserves previous attempt history.
- Returns the task to `PENDING` or `READY`, depending on its prerequisites.

### 8.3 Relationship with WorkflowCoordinator

The WorkflowCoordinator interface specification contains a conceptual TaskService interface with:

```python
def get_task(task_id: str) -> TaskSnapshot | None:
    ...

def list_project_tasks(
    project_id: str
) -> tuple[TaskSnapshot, ...]:
    ...

def request_activation(
    task_id: str,
    reason: str
) -> TaskOperationResult:
    ...
```

The authoritative TaskService contract is defined in this document.

The conceptual WorkflowCoordinator interface must be aligned with it:

- `get_task` retains the same semantics.
- `list_project_tasks` uses `TaskListQuery` and returns `TaskListResult`.
- `request_activation` uses `TaskActivationRequest` and `TaskRequestMetadata`.

This alignment must be reflected in the next compatible revision of `workflow-coordinator-interface.md`.

The change does not alter WorkflowCoordinator's responsibility or grant it direct access to TaskService persistence.

## 9. Internal Component Interfaces

The following interfaces describe the principal internal responsibilities of TaskService.

They are not independently exposed as public platform APIs.

### 9.1 TaskValidator

Validates task information and business invariants.

```python
class TaskValidator(Protocol):

    def validate_creation(
        self,
        request: TaskCreationRequest
    ) -> None:
        ...

    def validate_update(
        self,
        current: TaskSnapshot,
        request: TaskUpdateRequest
    ) -> None:
        ...

    def validate_transition(
        self,
        current: TaskSnapshot,
        target_status: TaskStatus
    ) -> None:
        ...

    def validate_assignment(
        self,
        task: TaskSnapshot,
        request: TaskAssignmentRequest
    ) -> None:
        ...

    def validate_retry(
        self,
        task: TaskSnapshot,
        request: TaskRetryRequest
    ) -> None:
        ...
```

The validator does not perform authorization or persistence.

### 9.2 TaskDependencyService

Manages dependency relationships and graph integrity.

```python
class TaskDependencyService(Protocol):

    def add_dependency(
        self,
        request: TaskDependencyRequest
    ) -> TaskDependencyUpdateStatus:
        ...

    def remove_dependency(
        self,
        request: TaskDependencyRequest
    ) -> TaskDependencyUpdateStatus:
        ...

    def get_dependencies(
        self,
        task_id: str
    ) -> tuple[TaskDependency, ...]:
        ...

    def get_dependents(
        self,
        task_id: str
    ) -> tuple[str, ...]:
        ...

    def are_dependencies_satisfied(
        self,
        task_id: str
    ) -> bool:
        ...
```

The implementation must ensure that graph validation and dependency persistence are consistent under concurrent changes.

A dependency update must not be accepted using a stale graph snapshot.

### 9.3 TaskAssignmentService

Manages task assignment operations.

```python
class TaskAssignmentService(Protocol):

    def assign(
        self,
        task: TaskSnapshot,
        request: TaskAssignmentRequest
    ) -> TaskOperationResult:
        ...

    def unassign(
        self,
        task: TaskSnapshot,
        request: TaskUnassignmentRequest
    ) -> TaskOperationResult:
        ...

    def get_assignment(
        self,
        task_id: str
    ) -> TaskAssignment | None:
        ...
```

Assignment history is persisted through the appropriate repository.

### 9.4 TaskLifecycleManager

Coordinates task lifecycle transitions.

```python
class TaskLifecycleManager(Protocol):

    def activate(
        self,
        task: TaskSnapshot,
        request: TaskActivationRequest
    ) -> TaskOperationResult:
        ...

    def block(
        self,
        task: TaskSnapshot,
        request: TaskBlockRequest
    ) -> TaskOperationResult:
        ...

    def unblock(
        self,
        task: TaskSnapshot,
        request: TaskUnblockRequest
    ) -> TaskOperationResult:
        ...

    def complete(
        self,
        task: TaskSnapshot,
        request: TaskCompletionRequest
    ) -> TaskOperationResult:
        ...

    def fail(
        self,
        task: TaskSnapshot,
        request: TaskFailureRequest
    ) -> TaskOperationResult:
        ...

    def cancel(
        self,
        task: TaskSnapshot,
        request: TaskCancellationRequest
    ) -> TaskOperationResult:
        ...
```

The lifecycle manager must validate permitted transitions and coordinate atomic persistence.

It does not implement project lifecycle transitions.

### 9.5 TaskHistoryRepository

Provides historical task information.

```python
class TaskHistoryRepository(Protocol):

    def record_assignment(
        self,
        task_id: str,
        assignment: TaskAssignment,
        operation_id: str
    ) -> None:
        ...

    def record_state_change(
        self,
        task_id: str,
        previous_status: TaskStatus,
        resulting_status: TaskStatus,
        operation_id: str,
        reason: str
    ) -> None:
        ...

    def record_retry(
        self,
        task_id: str,
        retry_request: TaskRetryRequest,
        operation_id: str
    ) -> None:
        ...

    def get_history(
        self,
        task_id: str
    ) -> tuple["TaskHistoryEntry", ...]:
        ...
```

The history repository must preserve the order and identity of historical operations.

The exact `TaskHistoryEntry` contract will be finalized during implementation or a subsequent detailed specification if needed.

### 9.6 TaskOperationRepository

Persists operation information required for idempotency and recovery.

```python
class TaskOperationRepository(Protocol):

    def get_operation(
        self,
        operation_id: str
    ) -> "TaskOperationRecord | None":
        ...

    def get_by_idempotency_key(
        self,
        scope: str,
        idempotency_key: str
    ) -> "TaskOperationRecord | None":
        ...

    def record_operation(
        self,
        record: "TaskOperationRecord"
    ) -> None:
        ...

    def update_operation(
        self,
        record: "TaskOperationRecord"
    ) -> None:
        ...

    def list_incomplete_operations(
        self
    ) -> tuple["TaskOperationRecord", ...]:
        ...
```

Operation records must preserve the logical operation identity and its final known outcome.

The implementation must use the platform's established operation persistence conventions where available.

### 9.7 TaskRepository

Provides persistence operations for task aggregates.

```python
class TaskRepository(Protocol):

    def create(
        self,
        task: TaskSnapshot
    ) -> bool:
        ...

    def get_by_id(
        self,
        task_id: str
    ) -> TaskSnapshot | None:
        ...

    def list(
        self,
        query: TaskListQuery
    ) -> TaskListResult:
        ...

    def update(
        self,
        task: TaskSnapshot,
        expected_version: int
    ) -> TaskRepositoryUpdateStatus:
        ...

    def get_by_project(
        self,
        project_id: str
    ) -> tuple[TaskSnapshot, ...]:
        ...
```

Repository semantics:

1. `create` must reject duplicate task identifiers.
2. `get_by_id` returns the latest persisted snapshot.
3. `list` applies the specified filters and pagination.
4. `update` performs an atomic conditional update.
5. `update` increments the persisted version exactly once when the state changes.
6. `UNCHANGED` does not increment the version.
7. `VERSION_MISMATCH` does not modify persisted state.
8. Dependency and assignment changes must be persisted consistently with the task aggregate.
9. Repository methods do not implement authorization.
10. Repository methods do not publish domain events independently of the application's transaction boundary.

The boolean returned by `create` indicates whether the new task was persisted. More detailed failure classification is handled by the application layer and its error mapping.

## 10. Application-Service Dependencies

### 10.1 ProjectService

TaskService uses ProjectService to verify project existence and retrieve relevant administrative information.

Conceptually:

```python
class ProjectService(Protocol):

    def get_project(
        self,
        project_id: str
    ) -> "ProjectSnapshot | None":
        ...
```

TaskService does not create, update, or select projects through this dependency.

### 10.2 WorkflowService

TaskService requires authoritative project lifecycle information when validating operations affected by project phase or operational status.

Conceptually:

```python
class WorkflowService(Protocol):

    def get_workflow_state(
        self,
        project_id: str
    ) -> "WorkflowStateSnapshot | None":
        ...
```

`WorkflowStateSnapshot` is a conceptual reference to the existing workflow state contract.

This excerpt does not redefine the complete WorkflowService interface.

### 10.3 ApprovalService

Where task operations depend on human approval, TaskService uses the authoritative approval information supplied by ApprovalService or by the authorized application-service coordination path.

TaskService must not create or decide approvals through this dependency.

### 10.4 EventPublisher

TaskService uses the existing EventPublisher abstraction to publish task domain events.

The concrete event publisher contract is owned by the platform event infrastructure and is not redefined here.

### 10.5 Orchestrator

The Orchestrator remains the authorization and coordination authority.

TaskService does not expose an authorization bypass through its internal interfaces.

The application-service boundary must receive requests only through the established authorized execution path.

## 11. Event Contracts

### 11.1 TaskEvent

TaskService publishes task-related domain events through the existing event infrastructure.

The conceptual event data is:

```python
@dataclass(frozen=True)
class TaskEvent:
    event_type: str
    task_id: str
    project_id: str
    task_version: int
    operation_id: str
    correlation_id: str
    causation_id: str | None
    occurred_at: datetime
    payload: Mapping[str, object]
```

This is the task-specific event data.

It does not replace or duplicate the platform's existing event envelope, Event Log, or Transactional Outbox contracts.

### 11.2 Event Types

The initial event catalogue includes:

- `TASK_CREATED`
- `TASK_UPDATED`
- `TASK_ASSIGNED`
- `TASK_UNASSIGNED`
- `TASK_REASSIGNED`
- `TASK_PRIORITY_CHANGED`
- `TASK_DEPENDENCY_ADDED`
- `TASK_DEPENDENCY_REMOVED`
- `TASK_ACTIVATED`
- `TASK_BLOCKED`
- `TASK_UNBLOCKED`
- `TASK_COMPLETED`
- `TASK_FAILED`
- `TASK_CANCELLED`
- `TASK_RETRY_REGISTERED`

Only effective, persisted changes produce state-change events.

A successful no-op does not produce a state-change event.

### 11.3 Event Invariants

1. Every event identifies the affected task and project.
2. `task_version` identifies the resulting persisted aggregate version.
3. `operation_id` identifies the operation that produced the event.
4. `correlation_id` preserves the wider interaction context.
5. `causation_id` identifies the preceding operation or event when applicable.
6. Event payloads must not contain credentials or secrets.
7. Events are immutable once persisted.
8. Duplicate delivery must not cause duplicate logical effects in consumers.
9. Event processing must not assume global ordering.
10. Consumers must validate event versions and reconcile against authoritative state when necessary.

### 11.4 Dependency-Related Events

When a task is completed, TaskService must ensure that dependent tasks are reevaluated.

This may be initiated through the `TASK_COMPLETED` event.

TaskService must not assume that every dependent task becomes immediately ready.

Each dependent task must be evaluated against all its current prerequisites.

The reevaluation process must be idempotent and recoverable.

## 12. Idempotency and Concurrency

### 12.1 General Idempotency Semantics

Operations that create tasks or produce meaningful state changes must support the platform's idempotency conventions.

For a given idempotency scope and key:

1. The first valid request establishes the logical operation.
2. Equivalent repeated requests return the established outcome.
3. Reuse with incompatible request content is rejected.
4. Concurrent equivalent requests must not produce duplicate logical effects.
5. An uncertain operation must be reconciled before a potentially duplicating operation is repeated.

The idempotency scope must include the appropriate caller or authorization context.

The implementation must use a stable request representation or fingerprint.

Process-local memory or object identity must not be the sole mechanism.

### 12.2 Operation Guarantees

The following operations require idempotent request handling:

- `create_task`
- `assign_task`
- `unassign_task`
- `add_dependency`
- `remove_dependency`
- `request_activation`
- `block_task`
- `unblock_task`
- `complete_task`
- `fail_task`
- `cancel_task`
- `retry_task`

Administrative update operations must at minimum use optimistic concurrency and deterministic no-op semantics.

Where an update uses an idempotency key, its behavior must follow the same request-equivalence and outcome-reconciliation rules.

### 12.3 Optimistic Concurrency

All state-changing operations must verify the relevant expected task version.

A stale version must produce a controlled conflict result.

The application layer must not silently reload a newer version and apply a state-changing request that was explicitly based on an older version.

The caller may retrieve the current snapshot and submit a new request after reevaluating the operation.

### 12.4 Dependency Concurrency

Dependency graph validation must account for concurrent changes.

Two concurrent dependency updates must not independently validate against stale graph states and together create a cycle.

The implementation must serialize or otherwise coordinate conflicting graph modifications within the relevant project scope.

The consistency guarantee must be maintained by persistence-level transactions or an equivalent concurrency mechanism.

### 12.5 Assignment Concurrency

Concurrent assignment and reassignment operations must use the task version.

Only one update based on a given version may succeed.

A losing operation must return a version conflict and must not overwrite the winning assignment.

### 12.6 Uncertain Outcomes

When persistence may have succeeded but the response was lost:

- The operation is represented as `UNKNOWN`.
- Its `operation_id` remains available.
- The task must not be modified by an unsafe duplicate operation.
- Recovery inspects the operation record and authoritative task state.
- The historical result is not rewritten to represent a later operation.

## 13. Error Handling

### 13.1 Error Contract

TaskService uses the platform's existing `PlatformError` contract.

Conceptually:

```python
@dataclass(frozen=True)
class PlatformError:
    code: str
    message: str
    component: str
    correlation_id: str
    retryable: bool
    details: Mapping[str, object]
```

TaskService must not introduce an incompatible error structure.

### 13.2 Task Error Catalogue

The initial error codes include:

| Error code | Meaning |
|---|---|
| `TASK_NOT_FOUND` | The requested task does not exist. |
| `PROJECT_NOT_FOUND` | The associated project does not exist. |
| `INVALID_TASK_DATA` | Task information is invalid. |
| `INVALID_TASK_STATE` | The operation is not permitted in the current task state. |
| `INVALID_TASK_TRANSITION` | The requested transition is not allowed. |
| `TASK_DEPENDENCY_INVALID` | The dependency relationship is invalid. |
| `TASK_DEPENDENCY_CYCLE` | The resulting dependency graph contains a cycle. |
| `TASK_DEPENDENCY_UNSATISFIED` | A required dependency is not satisfied. |
| `TASK_ASSIGNMENT_INVALID` | The requested assignment is invalid. |
| `TASK_RETRY_NOT_ALLOWED` | The task is not eligible for retry. |
| `TASK_RETRY_LIMIT_EXCEEDED` | The configured retry limit has been reached. |
| `TASK_VERSION_MISMATCH` | The task has changed since the supplied version. |
| `PROJECT_OPERATION_NOT_ALLOWED` | The project lifecycle or policy prevents the operation. |
| `APPROVAL_REQUIRED` | A required approval has not been obtained. |
| `OPERATION_OUTCOME_UNKNOWN` | The operation outcome cannot currently be established. |
| `DEPENDENCY_UNAVAILABLE` | A required application component is unavailable. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

Error codes are stable identifiers.

Consumers must classify errors by `code`, not by parsing the human-readable message.

### 13.3 Retryable Errors

`retryable=True` means that a technical retry may be possible.

It is not an instruction to retry automatically.

A retry must consider:

- Current task state.
- Current task version.
- Operation idempotency.
- Previous operation outcome.
- Dependency state.
- Approval requirements.
- Retry limits.

An uncertain outcome must not be repeated merely because an error is marked retryable.

### 13.4 Error Details

Error details must be structured and serializable.

They must not contain:

- Credentials.
- Secrets.
- Unnecessary personal information.
- Confidential project content.
- Unrestricted stack traces intended for LLM consumption.

More detailed diagnostics may be retained in protected platform logs.

## 14. Security and Authorization

### 14.1 Authorization Boundary

TaskService does not independently authorize actors.

The Orchestrator performs effective authorization before an operation is allowed to proceed.

TaskService performs business-level validation and defense-in-depth checks.

### 14.2 Project Isolation

Every task operation must preserve project ownership.

A task cannot be associated with a dependency from another project.

Task retrieval and mutation must respect the authorized project context.

### 14.3 Agent Restrictions

An agent cannot:

- Directly change its own task status.
- Assign tasks to itself without an authorized operation.
- Change task priority without authorization.
- Modify dependency relationships without authorization.
- Mark its own work completed merely by returning a successful response.
- Bypass required review or approval conditions.

Agent proposals are evaluated through the Orchestrator and executed through authorized application services.

### 14.4 Input Validation

All public request data must be validated.

Validation includes:

- Required identifiers.
- Supported enumerations.
- String lengths and collection limits.
- Reference structure.
- Project ownership.
- Version numbers.
- Dependency integrity.
- State transition eligibility.

Input validation does not replace authorization.

## 15. Observability and Traceability

TaskService operations must preserve:

- `task_id`
- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Task version.
- Operation type.
- Previous and resulting status.
- Assignment changes.
- Dependency changes.
- Retry registration.
- Error code.
- Operation duration.

Logs must use the platform's established structured logging conventions.

TaskService must not create an independent observability subsystem.

## 16. Persistence and Recovery Contracts

### 16.1 Persistence Consistency

Task aggregate changes and their corresponding outbox events must be persisted consistently.

Where they belong to the same transaction, they must be committed atomically.

TaskService must use the existing SQLite and Transactional Outbox infrastructure.

### 16.2 Historical Records

Task history must preserve:

- State transitions.
- Assignment changes.
- Dependency changes.
- Retry registration.
- Relevant operation references.
- Reasons and evidence references.

Historical records must not be silently overwritten.

### 16.3 Recovery

Recovery must identify incomplete operations and inspect their persisted state.

The recovery mechanism must distinguish:

- Operation not started.
- Operation completed and persisted.
- Operation rejected.
- Operation failed with a known outcome.
- Operation outcome unknown.

An unknown outcome must remain unresolved until authoritative information is available.

Recovery must not automatically retry a potentially non-idempotent operation.

### 16.4 Event Recovery

If a task update was committed but event delivery was interrupted, the existing outbox mechanism must support eventual publication.

Consumers must be idempotent.

TaskService must not create duplicate task state changes to compensate for delayed event delivery.

## 17. MVP Contract Scope

The initial implementation must support:

1. Task creation.
2. Task retrieval.
3. Task listing and filtering.
4. Task information updates.
5. Priority updates.
6. Assignment and unassignment.
7. Dependency addition and removal.
8. Dependency cycle detection.
9. Task activation.
10. Task blocking and unblocking.
11. Task completion and failure.
12. Task cancellation.
13. Task retry registration.
14. Optimistic concurrency.
15. Idempotent operation handling.
16. Structured operation results and errors.
17. Task history.
18. Event publication through the existing event infrastructure.
19. Recovery of incomplete operations.
20. SQLite persistence.

## 18. Out of Scope

The following are not part of the TaskService interface:

- Agent invocation.
- LLM provider selection.
- Agent context construction.
- Tool execution.
- Technical process execution.
- Execution scheduling.
- Resource reservation.
- Workspace management.
- Project phase transitions.
- Project operational-status transitions.
- Human approval creation or decisions.
- Artifact content management.
- Git operations.
- Workflow planning.
- Automatic dependency waiver.
- Distributed task scheduling.

## 19. Architectural Constraints

The implementation must preserve the following boundaries:

1. TaskService is the sole authoritative owner of task business state.
2. WorkflowCoordinator coordinates logical workflow progression.
3. ExecutionController manages technical execution lifecycle.
4. AgentManager manages agent invocation lifecycle.
5. ProjectService owns project administrative information.
6. WorkflowService owns project lifecycle rules and transitions.
7. ApprovalService owns human approval requests and decisions.
8. Orchestrator owns effective authorization and central coordination.
9. EventPublisher and Event Log provide the existing event infrastructure.
10. TaskService must not introduce duplicate state or infrastructure owned by these components.

Internal interfaces may be refactored without changing public contract semantics.

## 20. Interface Evolution and Change Control

This document defines version `0.1` of the TaskService interface.

Changes must preserve compatibility where possible.

Incompatible changes require a new contract version.

Examples include:

- Removing or renaming public operations.
- Changing the meaning of an existing status.
- Changing required fields.
- Changing the semantics of task completion or retry.
- Changing concurrency guarantees.
- Changing the meaning of operation results.
- Changing dependency satisfaction rules.

New optional fields or compatible enumeration extensions may be introduced under the platform's established versioning policy.

Persisted task records and events must retain the contract version required to interpret them.

## 21. Relationship with Other Specifications

This specification is authoritative for TaskService contracts.

The following documents must remain aligned:

- `task-service-design.md`: architectural responsibilities and component boundaries.
- `workflow-coordinator-interface.md`: TaskService consumption and coordination contracts.
- `execution-controller-interface.md`: technical execution references and retry boundaries.
- `agent-contracts.md`: task information supplied to agent invocations.
- `project-service-interface.md`: project identity and administrative information.

Any change to TaskService semantics that affects these contracts must be reviewed for cross-component compatibility.

---

**End of document**