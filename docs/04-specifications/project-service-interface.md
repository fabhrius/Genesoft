# ProjectService Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `project-service-interface.md`  
**Version:** 0.3  
**Date:** 2026-12-31  
**Status:** Approved  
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
- Idempotency persistence contracts.
- Unit of Work and transaction participation.
- Validation requirements.
- Error semantics.
- Concurrency and recovery behavior.
- Event integration requirements.
- Trusted execution context requirements.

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
15. Project state, idempotency records, Event Log records and Outbox intent must participate in the same transaction when required by an operation.
16. An uncertain transaction outcome must remain explicitly uncertain until reconciled.
17. ProjectService must use the established TrustedExecutionContext contract and must not infer authorization from request metadata.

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

Defines the outcome of a conditional project repository update.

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

### 4.4. ProjectSelectionUpdateStatus

Defines the outcome of a conditional project-selection update.

```python
class ProjectSelectionUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    PROJECT_NOT_FOUND = "PROJECT_NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `UPDATED`: the requested selection was persisted and the selection version was incremented.
- `UNCHANGED`: the requested selection already matched the persisted selection.
- `PROJECT_NOT_FOUND`: the requested non-null project identifier does not exist.
- `VERSION_MISMATCH`: the current selection version differs from the expected version.

`UNCHANGED`, `PROJECT_NOT_FOUND` and `VERSION_MISMATCH` must not modify the persisted selection.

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

If a selection request refers to a nonexistent project, it must return `PROJECT_NOT_FOUND` or the corresponding service error. The existing selection and its version must remain unchanged.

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

The identity of the requesting actor and authorization context must be established through the platform's TrustedExecutionContext and authorization contracts, not inferred from arbitrary request fields.

### 8.2. Idempotency semantics

Project creation must support idempotent execution.

For a given idempotency scope and key:

- The first valid request establishes the logical operation.
- Repeated equivalent requests must return the established outcome.
- Reuse with incompatible request content must be rejected.
- A request with an uncertain outcome must be reconciled before a new project is created.
- Concurrent equivalent requests must not create multiple projects.

The idempotency scope must include the appropriate trusted caller and operation context so that unrelated actors or operations cannot unintentionally share an operation identity.

The implementation must use a stable representation or fingerprint of the logical request. Object identity or process-local memory must not be used as the sole mechanism.

The idempotency record, project creation and required Outbox record must be persisted atomically when they belong to the same creation transaction.

Idempotency records must be retained for a period sufficient to prevent unsafe duplicate creation.

The exact retention policy is a platform configuration decision.

The interface explicitly guarantees creation idempotency. It does not imply that every update operation has a general request-level idempotency guarantee.

### 8.3. Creation idempotency key requirement

A creation request must provide a non-empty `idempotency_key` in `ProjectRequestMetadata`.

Although the metadata field is optional for reuse by other operations, it is mandatory for `create_project`.

A missing or empty key must be rejected before project persistence begins.

### 8.4. Idempotency scope

The creation idempotency scope is derived from trusted context.

It includes:

- `actor_id`
- `authorized_operation`

It does not include `authorization_decision_reference`.

The authorization decision reference identifies the decision that admitted a particular invocation. It is not part of the logical identity of a retried creation request.

The scope must never be derived from untrusted request metadata.

## 9. Public ProjectService Interface

### 9.1. Interface definition

```python
from typing import Protocol


class ProjectService(Protocol):

    def create_project(
        self,
        request: ProjectCreationRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def get_project(
        self,
        project_id: str,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSnapshot | None:
        ...

    def list_projects(
        self,
        query: ProjectListQuery,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectListResult:
        ...

    def update_project(
        self,
        request: ProjectUpdateRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def update_project_reference(
        self,
        request: ProjectReferenceUpdateRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectOperationResult:
        ...

    def get_current_project(
        self,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSnapshot | None:
        ...

    def get_project_selection(
        self,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSelectionSnapshot:
        ...

    def select_project(
        self,
        request: ProjectSelectionRequest,
        metadata: ProjectRequestMetadata,
        trusted_context: TrustedExecutionContext,
    ) -> ProjectSelectionResult:
        ...
```

All application-service operations receive the trusted execution context explicitly.

The context must not be reconstructed from request metadata, agent context, or persistent session state.

### 9.2. Interface semantics

`create_project`:

- Validates the creation request.
- Validates the trusted execution context.
- Enforces creation idempotency.
- Generates a stable project identifier.
- Persists the project.
- Persists the idempotency operation record as part of the same transaction.
- Publishes the appropriate domain event through the existing event infrastructure.
- Returns the created project or a controlled operation outcome.
- Does not directly initialize or transition project lifecycle state.

`get_project`:

- Returns the project snapshot when found.
- Returns `None` when the identifier does not exist.
- Does not return lifecycle information as an authoritative part of the project snapshot.
- Validates that the trusted context is bound to the requested project.

`list_projects`:

- Returns administrative project snapshots.
- Uses deterministic pagination.
- Does not expose unrelated operational data.
- Requires a platform-scoped trusted execution context.

`update_project`:

- Validates the requested administrative changes.
- Validates the trusted execution context against the target project and operation.
- Checks `expected_version`.
- Persists the update using optimistic concurrency.
- Publishes the corresponding event only when an effective change is persisted.
- Does not increment the version for an update that produces no effective change.

`update_project_reference`:

- Updates one supported project reference.
- Validates its type and structure.
- Validates the trusted execution context against the target project and operation.
- Checks `expected_version`.
- Does not execute Git or artifact operations.
- Does not publish a state-change event when the reference is already identical.

`get_current_project`:

- Returns the selected project, if any.
- Returns `None` if there is no current selection.
- Does not infer selection from project lifecycle status.
- Must report an inconsistent persisted selection as a controlled consistency problem rather than silently inventing a project.
- Requires a platform-scoped trusted execution context.

`get_project_selection`:

- Returns the selection state and its version.
- Allows consumers to distinguish no selection from a missing project.
- Returns the initialized empty selection snapshot when no project has been selected.
- Requires a platform-scoped trusted execution context.

`select_project`:

- Changes or clears the current selection.
- Validates the trusted execution context for the platform-level selection operation.
- Validates project existence when a project is supplied.
- Uses optimistic concurrency.
- Does not alter lifecycle state.
- Does not increment the selection version for an unchanged selection.
- Does not publish a selection-change event when no effective change occurs.

### 9.3. Trusted context scope rules

The following scope rules apply:

| Operation | Required trusted context scope |
|---|---|
| `create_project` | Platform-scoped; `project_id` is `None`. |
| `get_project` | `project_id` matches the requested project. |
| `list_projects` | Platform-scoped; `project_id` is `None`. |
| `update_project` | `project_id` matches the request project. |
| `update_project_reference` | `project_id` matches the request project. |
| `get_current_project` | Platform-scoped; `project_id` is `None`. |
| `get_project_selection` | Platform-scoped; `project_id` is `None`. |
| `select_project` | Platform-scoped; `project_id` is `None`. |

The `authorized_operation` must match the canonical operation being invoked according to the Orchestrator operation contract.

ProjectService validates the binding. It does not calculate permissions or independently authorize the operation.

### 9.4. Lifecycle information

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
- Returns `UNCHANGED` when the resulting state is already present.
- Returns `NOT_FOUND` when the project does not exist.
- Returns `VERSION_MISMATCH` when the expected version is stale.
- Must not silently overwrite a newer version.
- Must not update `updated_at` or create a state-change event when the result is `UNCHANGED`.

The repository must not implement project authorization or lifecycle transition rules.

## 11. Project Selection Repository

Project selection is persisted independently from project lifecycle state.

The selection repository participates in the same transaction as the project repository when an operation needs to validate project existence and update the selection atomically.

### 11.1. ProjectSelectionRepositoryResult

Represents the result of a conditional selection update.

```python
@dataclass(frozen=True)
class ProjectSelectionRepositoryResult:
    status: ProjectSelectionUpdateStatus
    selection: ProjectSelectionSnapshot
```

The returned selection is the authoritative persisted selection after the attempted operation.

For `UNCHANGED`, `PROJECT_NOT_FOUND` and `VERSION_MISMATCH`, it represents the unchanged current selection.

The repository must not fabricate a selection representing a change that was not persisted.

### 11.2. ProjectSelectionRepository interface

```python
class ProjectSelectionRepository(Protocol):

    def get_selection(
        self,
    ) -> ProjectSelectionSnapshot:
        ...

    def update_selection(
        self,
        project_id: str | None,
        expected_version: int,
        updated_at: datetime,
    ) -> ProjectSelectionRepositoryResult:
        ...
```

### 11.3. Repository semantics

`get_selection`:

- Returns the authoritative persisted selection.
- Returns the initialized empty selection when no project has been selected.
- Must not infer selection from project lifecycle state.

`update_selection`:

- Checks the expected selection version.
- Validates that a non-null project identifier exists.
- Performs the project-existence validation and selection update within the same transaction.
- Increments the selection version only for an effective change.
- Uses the supplied timestamp only when an effective change is persisted.
- Returns `UNCHANGED` when the requested selection already matches the current selection.
- Returns `PROJECT_NOT_FOUND` when the requested project does not exist.
- Returns `VERSION_MISMATCH` when the expected selection version is stale.
- Must not modify the selection on a non-success outcome.

The implementation must guarantee that no more than one project is selected.

A selection update and its corresponding event must be committed atomically when the event is required.

The implementation must not introduce a second selection store that can disagree with the authoritative persisted selection.

## 12. Project Creation Idempotency Repository

The creation idempotency repository stores the durable identity and result of a successfully completed logical creation operation.

It participates in the same transaction as project creation and the required event persistence.

### 12.1. ProjectCreationIdempotencyRecord

```python
@dataclass(frozen=True)
class ProjectCreationIdempotencyRecord:
    scope: str
    idempotency_key: str
    request_fingerprint: str
    operation_id: str
    result: ProjectOperationResult
    created_at: datetime
```

Invariants:

- `scope` must be non-empty.
- `idempotency_key` must be non-empty.
- `request_fingerprint` must be non-empty.
- `operation_id` must be non-empty.
- `result` must represent the established creation outcome.
- `created_at` must be timezone-aware.
- The record must be immutable after persistence.

The record stores the original logical result. It must not be rewritten to represent a later project state.

### 12.2. ProjectCreationIdempotencyRepository interface

```python
class ProjectCreationIdempotencyRepository(Protocol):

    def get(
        self,
        scope: str,
        idempotency_key: str,
    ) -> ProjectCreationIdempotencyRecord | None:
        ...

    def create(
        self,
        record: ProjectCreationIdempotencyRecord,
    ) -> None:
        ...
```

### 12.3. Repository semantics

`get`:

- Returns the persisted record for the exact scope and idempotency key.
- Returns `None` when no record exists.

`create`:

- Persists a new idempotency record.
- Enforces uniqueness of `(scope, idempotency_key)`.
- Must not silently replace an existing record.
- Must use a persistent uniqueness constraint rather than an in-memory check alone.

The uniqueness constraint must remain effective across application restarts and concurrent requests.

### 12.4. Fingerprint semantics

The request fingerprint represents the semantic content of the creation request.

It includes:

- Project name.
- Project description.
- Objectives.
- Restrictions.
- Preferences.
- Configuration reference.

It excludes:

- Correlation identifier.
- Causation identifier.
- Idempotency key.
- Authorization decision reference.
- Generated project identifier.
- Generated operation identifier.
- Generated timestamps.

The fingerprint must be based on a deterministic canonical representation.

It must not rely on object identity, mapping insertion order, process-local hashing, or unstable representations such as arbitrary object `repr()` output.

The canonical representation must remain stable across application restarts.

### 12.5. Duplicate request behavior

For an existing `(scope, idempotency_key)`:

- If the fingerprint matches, the service returns the original stored operation result.
- If the fingerprint differs, the service returns `IDEMPOTENCY_CONFLICT`.
- The service must not create another project.
- The service must not overwrite the original record.

A concurrent equivalent request must not create a duplicate project even if both requests initially observe no idempotency record.

The persistent uniqueness constraint and transaction boundary must resolve the race safely.

Only a confirmed successful creation is stored as a completed creation record.

Requests rejected before creation, including structurally invalid requests, do not create a successful creation record.

## 13. Project Unit of Work

### 13.1. Purpose

ProjectUnitOfWork owns the local transaction boundary for ProjectService operations that require multiple related persistence changes.

It is an internal application/infrastructure contract.

It is not exposed through the public ProjectService interface.

### 13.2. Interface

```python
class ProjectUnitOfWork(Protocol):

    project_repository: ProjectRepository
    selection_repository: ProjectSelectionRepository
    idempotency_repository: ProjectCreationIdempotencyRepository
    transaction_context: TransactionContext

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...

    def __enter__(self) -> "ProjectUnitOfWork":
        ...

    def __exit__(
        self,
        exc_type,
        exc,
        traceback,
    ) -> None:
        ...
```

`TransactionContext` is the opaque contract defined by the Event Infrastructure Interface Specification.

It must not expose SQLite connections, database cursors, SQL statements, physical database paths, or infrastructure-specific transaction handles.

### 13.3. Transaction ownership

The Unit of Work owns the technical transaction boundary.

Its implementation must:

- Begin one local transaction.
- Supply the same transaction context to participating repositories.
- Commit or roll back the transaction.
- Release resources according to the established outcome.
- Prevent independent repository transaction completion.
- Prevent participating repositories from writing after transaction completion.

The application operation owns the decision to commit after successful validation and persistence preparation.

The Unit of Work owns the technical execution of that commit.

### 13.4. Repository participation

All repositories participating in one effective ProjectService operation must use the same underlying transaction.

Depending on the operation, participating repositories include:

- `ProjectRepository`
- `ProjectSelectionRepository`
- `ProjectCreationIdempotencyRepository`
- Event Log persistence.
- Outbox persistence through EventPublisher.

Repository adapters must not independently commit or roll back the shared transaction.

The concrete transaction handle must remain internal to infrastructure adapters.

It must not be returned through public application contracts.

### 13.5. Commit semantics

The existing Unit of Work convention is retained:

```python
def commit(self) -> None:
    ...
```

Its semantics are:

- Normal return means the local transaction commit is confirmed.
- An established non-commit outcome must be reported as a persistence failure.
- An outcome that cannot be established must be represented through the existing operation outcome and recovery semantics as `UNKNOWN`.
- A commit failure must not automatically be interpreted as a confirmed rollback.

The Unit of Work must not report a successful commit merely because individual repository operations returned successfully.

### 13.6. Rollback semantics

Rollback is permitted only when the implementation can establish that the transaction has not committed.

Rollback must not:

- Undo an already confirmed commit.
- Erase previously committed history.
- Delete a committed idempotency record.
- Remove an Outbox record belonging to a committed operation.
- Convert an uncertain commit into a confirmed non-commit.

A rollback failure must be surfaced through the applicable persistence and recovery semantics.

### 13.7. Context manager semantics

The required behavior is:

1. `__enter__` establishes the transaction scope.
2. Participating repositories use the established transaction.
3. The application operation explicitly invokes `commit()` after successful processing.
4. An exception before commit may trigger rollback when non-commit is established.
5. An uncertain commit outcome remains uncertain.
6. `__exit__` must not silently convert an unknown outcome into a confirmed rollback.
7. The context manager must not suppress relevant transaction exceptions.

Implicit commit on successful block exit is not part of the MVP contract.

### 13.8. Transaction completion and reuse

A Unit of Work represents one transaction.

After confirmed commit or rollback:

- It cannot be reused.
- Its participating repositories cannot continue writing through its transaction context.
- Its transaction resources must be released.

The implementation must prevent multiple effective commits or rollbacks from changing the recorded operation outcome.

Independent nested transactions are not supported for one effective ProjectService operation.

Internal savepoints are permitted only when they do not weaken complete-operation atomicity.

## 14. Validation Requirements

### 14.1. Project creation validation

The service must validate:

- Non-empty project name.
- Valid description representation.
- Valid objectives.
- Valid restrictions.
- Valid preference structure.
- Supported configuration reference.
- Valid request metadata.
- Non-empty creation idempotency key.
- Valid TrustedExecutionContext.
- Platform-level trusted context scope.
- Authorized operation binding.

Project names need not be globally unique unless an explicit product rule establishes that requirement.

The stable project identifier is the primary uniqueness constraint.

### 14.2. Project update validation

The service must validate:

- Existing project identity.
- At least one supplied change.
- Valid expected version.
- Valid replacement values.
- Valid project configuration data.
- Supported update semantics.
- Trusted context project scope.
- Authorized operation binding.

### 14.3. Reference validation

The service must validate:

- Supported reference type.
- Non-empty reference identifier.
- Valid version representation where applicable.
- Compatible metadata structure.
- Trusted context project scope.
- Authorized operation binding.

Validation of the referenced resource's internal contents remains the responsibility of its owning component.

### 14.4. Selection validation

The service must validate:

- The selected project exists when a non-null identifier is supplied.
- The selection version is current.
- The selection operation is permitted by the applicable platform policy.
- The trusted context is platform-scoped.
- The authorized operation matches the selection operation.

Selection must not implicitly activate or resume a project.

### 14.5. Trusted execution context validation

All ProjectService application operations must validate the supplied TrustedExecutionContext.

At minimum:

1. The context is present.
2. The context has the expected contract type.
3. `actor_id` is valid.
4. `authorized_operation` matches the invoked operation.
5. The scope matches the target entity or platform-level operation.
6. `authorization_decision_reference` is valid and non-empty.

ProjectService validates the context binding but does not independently calculate effective permissions.

## 15. Error Contract

ProjectService must use the platform-wide `PlatformError` structure.

The following error codes are relevant to its public operations:

| Error code | Meaning |
|---|---|
| `INVALID_REQUEST` | Request structure or required metadata is invalid. |
| `PROJECT_NOT_FOUND` | Requested project does not exist. |
| `PROJECT_ALREADY_EXISTS` | Project identity conflicts with an existing record. |
| `INVALID_PROJECT_DATA` | Project information violates a domain invariant. |
| `INVALID_CONFIGURATION` | Configuration reference or data is invalid. |
| `INVALID_PROJECT_REFERENCE` | A project reference is invalid or unsupported. |
| `UNAUTHORIZED_OPERATION` | The operation is not authorized. |
| `INVALID_TRUSTED_CONTEXT` | Trusted execution context is missing or invalid. |
| `TRUSTED_CONTEXT_SCOPE_MISMATCH` | Trusted context does not match the target project or operation scope. |
| `CONCURRENT_MODIFICATION` | Persisted version differs from the expected version. |
| `IDEMPOTENCY_CONFLICT` | An idempotency key was reused with incompatible content. |
| `DEPENDENCY_UNAVAILABLE` | A required component is unavailable. |
| `OPERATION_OUTCOME_UNKNOWN` | The final operation outcome cannot be established. |
| `RECOVERY_REQUIRED` | Reconciliation is required before continuing. |
| `PERSISTENCE_ERROR` | Persistence failed. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

These codes must be reconciled with the central error catalogue before implementation.

ProjectService must not introduce a competing error hierarchy.

The service must distinguish a known rejection, a confirmed persistence failure, and an uncertain outcome.

## 16. Event Integration

### 16.1. Existing infrastructure

ProjectService uses the platform's existing:

- `EventPublisher`
- Project Event Log
- Transactional Outbox
- Event Infrastructure contracts

It must not introduce a separate event repository or event delivery mechanism.

### 16.2. EventPublisher contract

ProjectService uses the existing producer-facing interface:

```python
class EventPublisher(Protocol):

    def record(
        self,
        event: EventDraft,
        transaction: TransactionContext,
    ) -> EventPublicationResult:
        ...
```

`EventDraft`, `TransactionContext` and `EventPublicationResult` are defined by the Event Infrastructure Interface Specification.

EventPublisher records the event and corresponding Outbox intent within the supplied transaction.

It must not:

- Commit the producer transaction.
- Roll back the producer transaction.
- Open an independent transaction for the same publication intent.
- Report transaction commit merely because event persistence succeeded.
- Report that consumers have processed the event.

### 16.3. Domain events

The ProjectService event catalogue includes the following event types:

- `PROJECT_CREATED`
- `PROJECT_INFORMATION_UPDATED`
- `PROJECT_CONFIGURATION_UPDATED`
- `PROJECT_REPOSITORY_LINKED`
- `PROJECT_ARTIFACT_COLLECTION_LINKED`
- `PROJECT_SELECTION_CHANGED`

`PROJECT_SELECTION_CHANGED` is the canonical selection event for V0.3. It replaces the earlier proposed `PROJECT_SELECTED` name because the selection operation can both select and clear a project.

The final event catalogue must define the canonical event versions and payload schemas.

### 16.4. Event payload

A project event should contain the applicable information:

- Project identifier, when the event concerns a specific project.
- Event-specific change information.
- Previous and resulting project version, when applicable.
- Selection version, for selection changes.
- Previous and resulting selected project identifiers, for selection changes.

The event envelope supplies the corresponding event identity, event type, producer, aggregate reference, occurrence timestamp, correlation identifier, causation identifier and operation identifier according to the Event Infrastructure contract.

Events must not include secrets or unnecessary project configuration contents.

The event payload must not duplicate complete project snapshots when a smaller change description is sufficient.

### 16.5. Event identity

The producer supplies a stable event identity.

When an event persistence outcome is uncertain, the producer must preserve the same `event_id` when reconciling or retrying the persistence request.

It must not generate a new event identity merely because a previous response was lost.

### 16.6. Event mapping

The following mapping applies:

| ProjectService operation | Event type |
|---|---|
| Successful project creation | `PROJECT_CREATED` |
| Effective administrative information update | `PROJECT_INFORMATION_UPDATED` |
| Effective configuration reference update | `PROJECT_CONFIGURATION_UPDATED` |
| Effective Git repository reference update | `PROJECT_REPOSITORY_LINKED` |
| Effective artifact collection reference update | `PROJECT_ARTIFACT_COLLECTION_LINKED` |
| Effective project selection or clearing | `PROJECT_SELECTION_CHANGED` |

The event catalogue remains responsible for exact event version, aggregate identity and payload schema.

### 16.7. Atomicity

When an operation changes project state and produces a domain event, the following must be persisted atomically where they belong to the same local transaction:

1. The project or selection state change.
2. The Event Log record.
3. The Outbox publication-intent record.
4. The creation idempotency record, when applicable.

Event delivery is handled by the existing event-processing infrastructure.

A delivery failure must not cause the project operation to be repeated.

An operation must not be reported as successful when mandatory event persistence has failed or when the transaction commit has not been confirmed.

### 16.8. No-op operations

An operation that produces no effective state change must not publish a state-change event.

This includes:

- Updating project information with values identical to the persisted values.
- Updating a reference to the same reference.
- Selecting the project that is already selected.
- Clearing a selection that is already empty.

### 16.9. Event failure semantics

ProjectService must distinguish:

- Validation rejection.
- Confirmed event persistence failure.
- Event already recorded with equivalent content.
- Uncertain event persistence outcome.
- Confirmed transaction commit.
- Uncertain transaction commit outcome.

An `EventPublicationResult` indicating that an event was recorded does not prove that the producer transaction committed.

The Unit of Work remains responsible for transaction completion.

## 17. Concurrency, Idempotency and Recovery

### 17.1. Project updates

Every project update must include the expected project version.

A stale version results in `CONCURRENT_MODIFICATION` or the corresponding controlled operation result.

The service must not automatically overwrite or merge conflicting changes without an explicit merge policy.

### 17.2. Project selection

Selection updates use an independent selection version.

Concurrent changes must be rejected or reconciled through the established concurrency mechanism.

The project selection update and project existence validation must be atomic.

### 17.3. Creation retries

A repeated creation request with the same idempotency scope, key and equivalent content must return the established logical outcome.

A repeated request with different content must return `IDEMPOTENCY_CONFLICT`.

Concurrent equivalent requests must not create multiple projects.

### 17.4. Uncertain outcomes

When an operation returns `UNKNOWN`, the service must preserve its operation identity and allow reconciliation.

It must not blindly execute a second creation or update.

For creation, the authoritative idempotency record is the primary durable evidence of a completed logical creation.

The absence of an idempotency record alone is not sufficient evidence of rollback while the original transaction may still be unresolved.

A retry is safe only after the original transaction outcome has been established and authoritative persistence evidence confirms that the creation did not commit.

### 17.5. Recovery

Recovery must be based on persisted project information, operation identity, idempotency records and event/outbox state.

Examples include:

- Project persisted but event delivery pending.
- Project creation completed but the caller did not receive its response.
- A project update committed but the caller did not receive its response.
- A current-project selection update was interrupted.
- Event persistence succeeded but the producer transaction outcome is uncertain.
- The producer transaction committed but Outbox publication remains pending.

Recovery must resume or reconcile the incomplete operation without duplicating already completed effects.

### 17.6. No global transaction

ProjectService transactions are local transactions.

The architecture does not assume one global transaction spanning:

- ProjectService.
- WorkflowService.
- TaskService.
- ApprovalService.
- ArtifactRepository.
- GitService.
- Event consumers.
- External providers.

Cross-component completion must be coordinated through the established application, event and recovery contracts.

ProjectService must not attempt to roll back an already committed operation owned by another component.

## 18. Security and Authorization

ProjectService operates within the platform's existing authorization architecture.

The public contracts do not grant permissions.

The service must:

- Receive operations through the authorized application path.
- Require an explicit TrustedExecutionContext.
- Validate project identifiers and references.
- Validate actor, operation and scope binding.
- Avoid exposing platform secrets.
- Avoid exposing unrestricted filesystem or network locations.
- Preserve project isolation.
- Reject invalid or inconsistent data.
- Avoid direct agent access to persistence.
- Respect applicable platform admission and safety restrictions.

Authorization decisions remain the responsibility of the Orchestrator and the established authorization mechanisms.

Internal validation is permitted as defense in depth.

A valid TrustedExecutionContext does not override Emergency Stop or other applicable safety restrictions.

ProjectService must not:

- Create a TrustedExecutionContext.
- Reconstruct a context from agent-visible information.
- Accept an external context as proof of authorization without trusted-boundary validation.
- Infer authorization from actor identity alone.
- Treat request metadata or idempotency keys as authorization evidence.
- Reuse a context for a different operation or project scope.

## 19. Observability

ProjectService operations must support structured logging.

Relevant fields include:

- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Operation type.
- Actor reference, where permitted by the platform logging policy.
- Previous version.
- Resulting version.
- Operation status.
- Error code.
- Idempotency scope reference, without exposing sensitive key material.
- Event identifier, when applicable.
- Timestamp.

Sensitive configuration contents, credentials and secret values must never be logged.

Logs must distinguish:

- Confirmed success.
- No-op success.
- Rejection.
- Confirmed failure.
- Unknown outcome.
- Recovery or reconciliation activity.

## 20. Contract Compatibility and Versioning

This specification is version 0.3.

Incompatible changes to public contracts require a new contract version.

Compatible additions may be introduced without changing existing field semantics.

Implementations must not depend on undocumented fields or implicit behavior.

Changes to project lifecycle ownership must be reflected in the relevant architecture and WorkflowService contracts rather than introduced indirectly through ProjectService.

The following existing contracts remain authoritative dependencies:

- `PlatformError`
- `TrustedExecutionContext`
- `TransactionContext`
- `EventDraft`
- `EventPublicationResult`
- `EventPublisher`

This specification does not redefine those shared contracts.

## 21. Acceptance Criteria

The interface is considered ready for implementation when:

1. Project creation has an explicit request and result contract.
2. Project identity is stable and independent of its name.
3. Project retrieval has defined missing-project behavior.
4. Project listing supports deterministic pagination.
5. Administrative updates use optimistic concurrency.
6. Project references have explicit types and validation.
7. Project selection is independent of lifecycle state.
8. Project selection supports concurrency control.
9. Project creation supports durable idempotency.
10. Concurrent equivalent creation requests cannot create duplicate projects.
11. Uncertain outcomes are represented explicitly.
12. Idempotency records are persisted atomically with successful creation.
13. Project and selection repositories participate in the appropriate transaction.
14. Event Log and Outbox intent participate in the producer transaction.
15. EventPublisher does not own transaction completion.
16. No-op operations do not increment versions or publish state-change events.
17. Trusted execution context is passed explicitly and validated.
18. Repository contracts are independent of infrastructure.
19. Errors use the platform error contract.
20. ProjectService does not duplicate WorkflowService responsibilities.
21. Contracts preserve immutability and traceability.
22. Recovery does not assume rollback when a transaction outcome is uncertain.
23. No global transaction across independent application services is introduced.

## 22. Relationship with Other Documents

This specification depends on:

- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/04-specifications/platform-error-contract.md`
- `docs/04-specifications/trusted-execution-context.md`
- `docs/04-specifications/event-infrastructure-interface.md`
- `docs/04-specifications/workflow-service-unit-of-work-implementation-interface-amendment.md`
- The established platform persistence contracts.

The next document should be:

`docs/05-quality/project-service-test-strategy.md`

It will define the test levels, test doubles, functional cases, persistence tests, transaction tests, concurrency tests, idempotency tests, event tests, recovery scenarios, trusted-context tests and architectural boundary tests.

---

## Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial ProjectService interface specification. |
| 0.2 | 2026-12-23 | Revised project contracts, versioning, pagination, result semantics, concurrency and idempotency. |
| 0.3 | 2026-12-31 | Consolidated complete specification; clarified repository outcomes, durable creation idempotency, selection persistence, Unit of Work, Transactional Outbox participation and TrustedExecutionContext integration. |

---

**End of document**