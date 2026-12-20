# ProjectService Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `project-service-interface.md`  
**Version:** 0.2  
**Date:** 2026-12-20  
**Status:** Revised specification proposal  
**Location:** `docs/04-specifications/project-service-interface.md`

---

## 1. Purpose

This document defines the public and internal interfaces of `ProjectService`.

It translates the architectural responsibilities established in `project-service-design.md` into explicit contracts.

It defines:

- Project data structures.
- Project creation and update requests.
- Project retrieval and listing operations.
- Project selection operations.
- Repository contracts.
- Validation requirements.
- Error semantics.
- Idempotency and concurrency behavior.
- Event integration requirements.

The specification is implementation-oriented but does not prescribe a specific validation library, ORM, database implementation, or serialization framework.

## 2. Design Principles

All contracts must follow these principles:

1. Contracts must be explicit and versionable.
2. Contract instances must be immutable after construction.
3. Mutable collections must not be exposed as mutable internal state.
4. Project identity must remain stable.
5. Project lifecycle state must not be duplicated.
6. ProjectService must not implement lifecycle transition rules.
7. Persistence must be accessed through repository interfaces.
8. Authorization remains controlled by the Orchestrator.
9. Operations must support traceability and safe recovery.
10. Concurrent updates must not silently overwrite newer information.
11. Missing information must be represented explicitly.
12. Errors must use the established platform error contract.
13. A successful operation must have unambiguous persistence semantics.
14. Operations that do not change state must not create artificial version increments or domain events.

## 3. Contract Conventions

### 3.1. Language and types

The examples use Python typing conventions and immutable dataclasses.

They are conceptual interface definitions. Concrete implementations may use equivalent structures if they preserve the specified semantics.

### 3.2. Immutability

Public request and result contracts must be immutable.

Mappings and collections exposed through contracts must also be protected against unintended mutation.

A frozen dataclass containing a mutable dictionary is not sufficient by itself.

Implementations must use immutable representations or defensive copies.

Nested structures must be protected as well. A shallow copy is insufficient when nested dictionaries or collections remain externally mutable.

### 3.3. Identifiers

Project identifiers are represented as strings.

They must be stable, unique, and independent of project names.

Project identifiers must not be reused after deletion or archival if those capabilities are introduced in a later version.

### 3.4. Timestamps

Timestamps use timezone-aware `datetime` values.

All persisted timestamps must use a consistent timezone convention. UTC is recommended.

A timestamp must not be generated independently by different persistence operations if doing so could produce inconsistent ordering or history.

### 3.5. Optional information

Optional attributes must distinguish between:

- Information not supplied.
- Information explicitly set to an empty value.
- Information not available.

The implementation must not interpret missing information as permission to delete or reset existing data.

For update requests, `None` means that the corresponding field is not being modified unless a contract explicitly defines a different meaning.

For snapshots, `None` represents the absence of the corresponding value.

### 3.6. Version numbers

Project administrative versions and project-selection versions are independent.

A project administrative update must not increment the selection version.

A selection update must not increment a project's administrative version.

Versions are monotonically increasing integers within their respective aggregate or persisted record.

The initial project version is `1`.

The initial project-selection version is `0`.

## 4. Enumerations

### 4.1. ProjectReferenceType

Defines the categories of external or internal references associated with a project.

```python
from enum import Enum


class ProjectReferenceType(str, Enum):
    CONFIGURATION = "CONFIGURATION"
    GIT_REPOSITORY = "GIT_REPOSITORY"
    ARTIFACT_COLLECTION = "ARTIFACT_COLLECTION"
```

Additional reference types may be introduced through compatible contract evolution.

### 4.2. ProjectOperationStatus

This enumeration describes the result of an administrative operation, not the project's lifecycle status.

```python
class ProjectOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` means that the operation's final outcome cannot currently be established.

It must not be interpreted as failure.

### 4.3. RepositoryUpdateStatus

Defines the outcome of a conditional repository update.

```python
class RepositoryUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    NOT_FOUND = "NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `UPDATED`: the target existed, its expected version matched, and a state change was persisted.
- `UNCHANGED`: the target existed and the requested resulting state was already present. No state change was persisted.
- `NOT_FOUND`: the target project does not exist.
- `VERSION_MISMATCH`: the target exists, but its current version differs from the expected version.

`UNCHANGED` must not increment the version, update the modification timestamp, or produce a state-change event.

`NOT_FOUND` and `VERSION_MISMATCH` must not modify persisted state.

The repository must determine these outcomes atomically with the conditional update. It must not rely on a non-atomic read followed by an independent write.

## 5. Project Data Contracts

### 5.1. ProjectReference

Represents a reference to a resource associated with a project.

```python
from dataclasses import dataclass
from typing import Mapping


@dataclass(frozen=True)
class ProjectReference:
    reference_type: ProjectReferenceType
    reference_id: str
    version: str | None = None
    metadata: Mapping[str, object] | None = None
```

Invariants:

- `reference_type` must be supported.
- `reference_id` must be non-empty.
- `version` identifies a specific version when required.
- Metadata must not contain credentials or secrets.
- The reference does not transfer ownership of the referenced resource to ProjectService.
- Metadata must be immutable from the consumer's perspective.
- Reference identifiers must be interpreted according to the owning component's contract.

### 5.2. ProjectSnapshot

Represents an immutable view of project administrative information.

```python
from dataclasses import dataclass
from datetime import datetime
from typing import Mapping


@dataclass(frozen=True)
class ProjectSnapshot:
    project_id: str
    name: str
    description: str
    objectives: tuple[str, ...]
    restrictions: tuple[str, ...]
    preferences: Mapping[str, object]
    configuration_ref: ProjectReference | None
    repository_ref: ProjectReference | None
    artifact_collection_ref: ProjectReference | None
    created_at: datetime
    updated_at: datetime
    version: int
```

Invariants:

- `project_id` is stable and non-empty.
- `name` is non-empty.
- `version` is positive.
- `created_at` cannot be later than `updated_at`.
- Collection and mapping attributes must be immutable from the consumer's perspective.
- References must identify valid resources according to their respective contracts.
- `created_at` remains unchanged throughout the project's administrative updates.
- `updated_at` changes only when an effective administrative change is persisted.

The snapshot deliberately excludes:

- Project lifecycle phase.
- Project operational status.
- Task state.
- Approval state.
- Execution state.

These values belong to their respective authoritative components.

### 5.3. ProjectCreationRequest

Defines the information required to create a project.

```python
@dataclass(frozen=True)
class ProjectCreationRequest:
    name: str
    description: str
    objectives: tuple[str, ...]
    restrictions: tuple[str, ...]
    preferences: Mapping[str, object]
    configuration_ref: ProjectReference | None = None
```

The project identifier is generated by the trusted application implementation.

The caller must not choose an identifier that could collide with an existing project.

Initial repository and artifact references may be established later through their corresponding operations.

The request must not contain project lifecycle state or attempt to initialize lifecycle transitions directly.

### 5.4. ProjectUpdateRequest

Defines an administrative project update.

```python
@dataclass(frozen=True)
class ProjectUpdateRequest:
    project_id: str
    expected_version: int
    name: str | None = None
    description: str | None = None
    objectives: tuple[str, ...] | None = None
    restrictions: tuple[str, ...] | None = None
    preferences: Mapping[str, object] | None = None
```

Semantics:

- `project_id` identifies the target project.
- `expected_version` is mandatory.
- A field set to `None` means that the field is not being modified.
- An empty tuple explicitly replaces the corresponding collection with an empty collection.
- An empty string is not valid for `name`.
- Updating `preferences` replaces the supplied preference structure according to the documented update semantics; it must not silently perform an undefined merge.
- Unspecified fields remain unchanged.

Configuration and repository references are updated through dedicated operations to preserve their validation and traceability requirements.

The request must contain at least one supplied change.

If the supplied values are equal to the persisted values, the operation is valid but has no effective change. The service must return the existing project state without incrementing its version or publishing a state-change event.

### 5.5. ProjectReferenceUpdateRequest

Defines an update to an associated project reference.

```python
@dataclass(frozen=True)
class ProjectReferenceUpdateRequest:
    project_id: str
    expected_version: int
    reference: ProjectReference
```

The reference type determines which project relationship is updated.

Only supported reference types may be used.

The operation must validate the reference according to the owning component's contract.

This request supports association or replacement of a reference. It does not define reference removal.

Reference removal requires a separate explicit contract and must not be inferred from `None`.

If the supplied reference is already associated with the project and no effective change is required, the operation must not increment the project version or publish a state-change event.

### 5.6. ProjectListQuery

Defines project listing parameters.

```python
@dataclass(frozen=True)
class ProjectListQuery:
    limit: int = 50
    cursor: str | None = None
```

The implementation must:

- Enforce a configurable maximum limit.
- Return deterministic ordering.
- Use `project_id` as the stable ordering key.
- Treat cursors as opaque values.
- Validate cursor structure and reject malformed cursors safely.
- Apply a documented pagination consistency model.

MVP pagination does not require a global snapshot spanning multiple requests.

Each page is evaluated against the data available when that page is requested. Projects created or otherwise changed between requests may therefore affect later pages.

The implementation must still use deterministic ordering and a cursor that identifies the continuation position. It must not promise snapshot isolation that it does not implement.

### 5.7. ProjectListResult

```python
@dataclass(frozen=True)
class ProjectListResult:
    projects: tuple[ProjectSnapshot, ...]
    next_cursor: str | None
```

An absent `next_cursor` indicates that no additional results are available for the current query.

The returned collection must preserve the ordering defined by `ProjectListQuery`.

## 6. Project Selection Contracts

Project selection is independent of lifecycle state.

It identifies the project currently selected as the context for new user-facing operations.

Selection is a single platform-level selection in the MVP.

### 6.1. ProjectSelectionSnapshot

```python
@dataclass(frozen=True)
class ProjectSelectionSnapshot:
    project_id: str | None
    updated_at: datetime | None
    version: int
```

A `None` project identifier means that no project is currently selected.

The selection version supports concurrency control.

Initial state:

- `project_id = None`
- `updated_at = None`
- `version = 0`

A selection change increments the version by one.

A request that leaves the selection unchanged does not increment the version and does not modify `updated_at`.

`updated_at` records the time of the last effective selection change. It remains `None` until the first effective change.

### 6.2. ProjectSelectionRequest

```python
@dataclass(frozen=True)
class ProjectSelectionRequest:
    project_id: str | None
    expected_version: int
```

A `None` identifier explicitly clears the current selection.

The operation must verify that a non-null project identifier exists.

The operation must not change project lifecycle phase or operational status.

### 6.3. Selection invariants

The MVP must guarantee:

1. At most one project is selected.
2. Selection references an existing project.
3. Selection changes are persisted atomically.
4. Concurrent selection updates are controlled.
5. Selection does not imply that the project is operationally `ACTIVE`.
6. Selection does not resume a paused project.
7. Selection does not initiate execution.
8. A nonexistent project cannot become the selected project.
9. A request that does not change the selected project does not increment the selection version.
10. Selection version is independent of project administrative versions.

If a selection request refers to a nonexistent project, it must return a controlled `NOT_FOUND` repository outcome or corresponding service error. The existing selection and its version must remain unchanged.

## 7. Operation Result Contracts

### 7.1. ProjectOperationResult

Represents the result of an administrative operation.

```python
@dataclass(frozen=True)
class ProjectOperationResult:
    status: ProjectOperationStatus
    project: ProjectSnapshot | None
    error: "PlatformError | None"
    operation_id: str
```

Invariants:

- `SUCCESS` must include the resulting project when the operation modifies or creates a project.
- A successful operation with no effective change must include the current project snapshot.
- `REJECTED` and `FAILED` must provide an appropriate error.
- `UNKNOWN` must not be interpreted as a failed operation.
- `operation_id` must identify the logical operation.
- An operation result must not be rewritten to represent a later state change.
- A successful no-op must not be represented as a failure or rejection.

For operations where no project snapshot is returned, a more specific result contract may be introduced rather than assigning misleading semantics to this structure.

### 7.2. ProjectSelectionResult

```python
@dataclass(frozen=True)
class ProjectSelectionResult:
    status: ProjectOperationStatus
    selection: ProjectSelectionSnapshot | None
    error: "PlatformError | None"
    operation_id: str
```

The result describes the selection operation only.

It does not represent a lifecycle transition.

A successful request that leaves the selection unchanged returns `SUCCESS` with the existing selection snapshot. It does not increment the selection version or publish a selection-change event.

A rejected request involving a nonexistent project returns an appropriate error and must not return a fabricated selection snapshot as though the requested change had occurred.

### 7.3. Result consistency

The following combinations are valid:

| Status | Snapshot | Error | Meaning |
|---|---|---|---|
| `SUCCESS` | Present | None | Operation completed; state is known. |
| `REJECTED` | Optional | Present | Request was not accepted. |
| `FAILED` | Optional | Present | Operation failed with a known outcome. |
| `UNKNOWN` | Optional | Present or None | Final outcome cannot currently be established. |

A result must not claim `SUCCESS` when persistence has not been confirmed.

An `UNKNOWN` outcome must retain its `operation_id` for reconciliation.

## 8. Request Metadata and Idempotency

### 8.1. ProjectRequestMetadata

Operations requiring correlation and idempotency information use explicit request metadata.

```python
@dataclass(frozen=True)
class ProjectRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str | None
```

`correlation_id` links the operation to the wider platform interaction.

`causation_id` identifies the preceding operation or event when applicable.

`idempotency_key` identifies a logical request that must not be executed more than once.

This metadata does not grant authorization.

The identity of the requesting actor and authorization context must be established through the platform's existing execution and authorization contracts, not inferred from arbitrary request fields.

### 8.2. Idempotency semantics

Project creation must support idempotent execution.

For a given idempotency key:

- The first valid request establishes the logical operation.
- Repeated equivalent requests must return the established outcome.
- Reuse with incompatible request content must be rejected.
- A request with an uncertain outcome must be reconciled before a new project is created.
- Concurrent equivalent requests must not create multiple projects.

The idempotency scope must include the appropriate caller or authorization context so that unrelated actors cannot unintentionally share an operation identity.

The implementation must use a stable representation or fingerprint of the logical request. Object identity or process-local memory must not be used as the sole mechanism.

The idempotency record, project creation and required outbox record must be persisted atomically when they belong to the same creation transaction.

Idempotency records must be retained for a period sufficient to prevent unsafe duplicate creation.

The exact retention policy is a platform configuration decision.

The interface explicitly guarantees creation idempotency. It does not imply that every update operation has a general request-level idempotency guarantee.

## 9. Public ProjectService Interface

### 9.1. Interface definition

```python
from typing import Protocol


class ProjectService(Protocol):

    def create_project(
        self,
        request: ProjectCreationRequest,
        metadata: ProjectRequestMetadata
    ) -> ProjectOperationResult:
        ...

    def get_project(
        self,
        project_id: str
    ) -> ProjectSnapshot | None:
        ...

    def list_projects(
        self,
        query: ProjectListQuery
    ) -> ProjectListResult:
        ...

    def update_project(
        self,
        request: ProjectUpdateRequest,
        metadata: ProjectRequestMetadata
    ) -> ProjectOperationResult:
        ...

    def update_project_reference(
        self,
        request: ProjectReferenceUpdateRequest,
        metadata: ProjectRequestMetadata
    ) -> ProjectOperationResult:
        ...

    def get_current_project(
        self
    ) -> ProjectSnapshot | None:
        ...

    def get_project_selection(
        self
    ) -> ProjectSelectionSnapshot:
        ...

    def select_project(
        self,
        request: ProjectSelectionRequest,
        metadata: ProjectRequestMetadata
    ) -> ProjectSelectionResult:
        ...
```

### 9.2. Interface semantics

`create_project`:

- Validates the creation request.
- Enforces idempotency.
- Generates a stable project identifier.
- Persists the project.
- Persists the idempotency operation record as part of the same logical transaction.
- Publishes the appropriate domain event through the existing event infrastructure.
- Returns the created project or a controlled operation outcome.
- Does not directly initialize or transition project lifecycle state.

`get_project`:

- Returns the project snapshot when found.
- Returns `None` when the identifier does not exist.
- Does not return lifecycle information as an authoritative part of the project snapshot.

`list_projects`:

- Returns administrative project snapshots.
- Uses deterministic pagination.
- Does not expose unrelated operational data.

`update_project`:

- Validates the requested administrative changes.
- Checks `expected_version`.
- Persists the update using optimistic concurrency.
- Publishes the corresponding event only when an effective change is persisted.
- Does not increment the version for an update that produces no effective change.

`update_project_reference`:

- Updates one supported project reference.
- Validates its type and structure.
- Checks `expected_version`.
- Does not execute Git or artifact operations.
- Does not publish a state-change event when the reference is already identical.

`get_current_project`:

- Returns the selected project, if any.
- Returns `None` if there is no current selection.
- Does not infer selection from project lifecycle status.
- Must report an inconsistent persisted selection as a controlled consistency problem rather than silently inventing a project.

`get_project_selection`:

- Returns the selection state and its version.
- Allows consumers to distinguish no selection from a missing project.
- Returns the initialized empty selection snapshot when no project has been selected.

`select_project`:

- Changes or clears the current selection.
- Validates project existence when a project is supplied.
- Uses optimistic concurrency.
- Does not alter lifecycle state.
- Does not increment the selection version for an unchanged selection.
- Does not publish a selection-change event when no effective change occurs.

### 9.3. Lifecycle information

ProjectService does not expose lifecycle transitions.

When lifecycle information is required, consumers use the authoritative WorkflowService contract.

The conceptual read operation already referenced by WorkflowCoordinator is:

```python
class WorkflowService(Protocol):

    def get_workflow_state(
        self,
        project_id: str
    ) -> "WorkflowStateSnapshot":
        ...
```

This specification does not redefine the complete WorkflowService interface.

The conceptual operation above is included only to clarify the boundary. Its exact contract must be established in the WorkflowService specification.

## 10. ProjectRepository Interface

### 10.1. Purpose

ProjectRepository provides persistence access for project administrative information.

It must not expose database-specific details.

### 10.2. Interface

```python
class ProjectRepository(Protocol):

    def create(
        self,
        project: ProjectSnapshot
    ) -> None:
        ...

    def get_by_id(
        self,
        project_id: str
    ) -> ProjectSnapshot | None:
        ...

    def list(
        self,
        query: ProjectListQuery
    ) -> ProjectListResult:
        ...

    def update(
        self,
        project: ProjectSnapshot,
        expected_version: int
    ) -> RepositoryUpdateStatus:
        ...
```

### 10.3. Repository semantics

`create`:

- Persists a new project.
- Rejects duplicate project identifiers.
- Enforces applicable uniqueness constraints.
- Must not silently replace an existing project.

`get_by_id`:

- Returns the authoritative persisted project snapshot.
- Returns `None` when no project exists.

`list`:

- Provides deterministic ordering by `project_id`.
- Uses opaque continuation cursors.
- Applies the pagination consistency model defined in section 5.6.
- Does not expose infrastructure-specific cursor representations.

`update`:

- Applies an update only when the current persisted version matches `expected_version`.
- Increments the persisted version on `UPDATED`.
- Returns `UNCHANGED` when the resulting