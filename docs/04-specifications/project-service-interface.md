# ProjectService Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `project-service-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial specification proposal  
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

## 3. Contract Conventions

### 3.1. Language and types

The examples use Python typing conventions and immutable dataclasses.

They are conceptual interface definitions. Concrete implementations may use equivalent structures if they preserve the specified semantics.

### 3.2. Immutability

Public request and result contracts must be immutable.

Mappings and collections exposed through contracts must also be protected against unintended mutation.

A frozen dataclass containing a mutable dictionary is not sufficient by itself.

Implementations must use immutable representations or defensive copies.

### 3.3. Identifiers

Project identifiers are represented as strings.

They must be stable, unique, and independent of project names.

### 3.4. Timestamps

Timestamps use timezone-aware `datetime` values.

All persisted timestamps must use a consistent timezone convention. UTC is recommended.

### 3.5. Optional information

Optional attributes must distinguish between:

- Information not supplied.
- Information explicitly set to an empty value.
- Information not available.

The implementation must not interpret missing information as permission to delete or reset existing data.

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

Configuration and repository references are updated through dedicated operations to preserve their validation and traceability requirements.

The request must contain at least one actual change.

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
- Avoid skipping or duplicating records during pagination under the documented consistency model.
- Treat cursors as opaque values.

### 5.7. ProjectListResult

```python
@dataclass(frozen=True)
class ProjectListResult:
    projects: tuple[ProjectSnapshot, ...]
    next_cursor: str | None
```

An absent `next_cursor` indicates that no additional results are available for the current query.

## 6. Project Selection Contracts

Project selection is independent of lifecycle state.

It identifies the project currently selected as the context for new user-facing operations.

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
- `REJECTED` and `FAILED` must provide an appropriate error.
- `UNKNOWN` must not be interpreted as a failed operation.
- `operation_id` must identify the logical operation.
- An operation result must not be rewritten to represent a later state change.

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

Idempotency records must be retained for a period sufficient to prevent unsafe duplicate creation.

The exact retention policy is a platform configuration decision.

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
- Publishes the appropriate domain event through the existing event infrastructure.
- Returns the created project or a controlled operation outcome.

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
- Publishes the corresponding event.

`update_project_reference`:

- Updates one supported project reference.
- Validates its type and structure.
- Checks `expected_version`.
- Does not execute Git or artifact operations.

`get_current_project`:

- Returns the selected project, if any.
- Returns `None` if there is no current selection.
- Does not infer selection from project lifecycle status.

`get_project_selection`:

- Returns the selection state and its version.
- Allows consumers to distinguish no selection from a missing project.

`select_project`:

- Changes or clears the current selection.
- Validates project existence when a project is supplied.
- Uses optimistic concurrency.
- Does not alter lifecycle state.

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
    ) -> bool:
        ...
```

### 10.3. Repository semantics

`create`:

- Persists a new project.
- Rejects duplicate project identifiers.
- Enforces applicable uniqueness constraints.

`get_by_id`:

- Returns the authoritative persisted project snapshot.
- Returns `None` when no project exists.

`list`:

- Provides deterministic ordering and pagination.
- Does not expose infrastructure-specific cursor representations.

`update`:

- Applies an update only when the current persisted version matches `expected_version`.
- Increments the persisted version on success.
- Returns `False` when the expected version is stale.
- Must not silently overwrite a newer version.

The repository must not implement project authorization or lifecycle transition rules.

## 11. Project Selection Repository

Project selection is persisted independently from project lifecycle state.

The implementation may use a separate repository interface or include these operations in the project persistence adapter.

The logical contract is:

```python
class ProjectSelectionRepository(Protocol):

    def get_selection(
        self
    ) -> ProjectSelectionSnapshot:
        ...

    def update_selection(
        self,
        project_id: str | None,
        expected_version: int
    ) -> bool:
        ...
```

The persistence implementation must guarantee that no more than one project is selected.

A selection update and its corresponding event must be committed atomically when the event is required.

The implementation must not introduce a second selection store that can disagree with the authoritative persisted selection.

## 12. Validation Requirements

### 12.1. Project creation validation

The service must validate:

- Non-empty project name.
- Valid description representation.
- Valid objectives.
- Valid restrictions.
- Valid preference structure.
- Supported configuration reference.
- Valid request metadata.
- Idempotency key requirements.

Project names need not be globally unique unless an explicit product rule establishes that requirement.

The stable project identifier is the primary uniqueness constraint.

### 12.2. Project update validation

The service must validate:

- Existing project identity.
- At least one actual change.
- Valid expected version.
- Valid replacement values.
- Valid project configuration data.
- Supported update semantics.

### 12.3. Reference validation

The service must validate:

- Supported reference type.
- Non-empty reference identifier.
- Valid version representation where applicable.
- Compatible metadata structure.

Validation of the referenced resource's internal contents remains the responsibility of its owning component.

### 12.4. Selection validation

The service must validate:

- The selected project exists.
- The selection version is current.
- The selection operation is permitted by the applicable platform policy.

Selection must not implicitly activate or resume a project.

## 13. Error Contract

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
| `CONCURRENT_MODIFICATION` | Persisted version differs from the expected version. |
| `IDEMPOTENCY_CONFLICT` | An idempotency key was reused with incompatible content. |
| `DEPENDENCY_UNAVAILABLE` | A required component is unavailable. |
| `OPERATION_OUTCOME_UNKNOWN` | The final operation outcome cannot be established. |
| `RECOVERY_REQUIRED` | Reconciliation is required before continuing. |
| `PERSISTENCE_ERROR` | Persistence failed. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

These codes must be reconciled with the central error catalogue before implementation.

ProjectService must not introduce a competing error hierarchy.

## 14. Event Integration

### 14.1. Existing infrastructure

ProjectService uses the platform's existing `EventPublisher`, Project Event Log, and Transactional Outbox infrastructure.

It must not introduce a separate event repository or event delivery mechanism.

### 14.2. Domain events

The following event types are proposed:

- `PROJECT_CREATED`
- `PROJECT_INFORMATION_UPDATED`
- `PROJECT_CONFIGURATION_UPDATED`
- `PROJECT_REPOSITORY_LINKED`
- `PROJECT_ARTIFACT_COLLECTION_LINKED`
- `PROJECT_SELECTED`

The final event catalogue must establish the canonical names and payload schemas.

### 14.3. Event payload

A project event should contain the applicable information:

- Event identifier.
- Project identifier.
- Event type.
- Timestamp.
- Origin.
- Correlation identifier.
- Causation identifier, when applicable.
- Resulting project version.
- Relevant change information.

Events must not include secrets or unnecessary project configuration contents.

### 14.4. Atomicity

When an operation changes project state and produces a domain event, both the state change and the corresponding outbox record must be persisted atomically where applicable.

Event delivery is handled by the existing event-processing infrastructure.

A delivery failure must not cause the project update to be repeated.

## 15. Concurrency and Idempotency

### 15.1. Project updates

Every update must include the expected project version.

A stale version results in `CONCURRENT_MODIFICATION`.

The service must not automatically overwrite or merge conflicting changes without an explicit merge policy.

### 15.2. Project selection

Selection updates use an independent selection version.

Concurrent changes must be rejected or reconciled through the established concurrency mechanism.

### 15.3. Creation retries

A repeated creation request with the same idempotency key and equivalent content must return the established logical outcome.

A repeated request with different content must return `IDEMPOTENCY_CONFLICT`.

### 15.4. Uncertain outcomes

When an operation returns `UNKNOWN`, the service must preserve its operation identity and allow reconciliation.

It must not blindly execute a second creation or update.

## 16. Security and Authorization

ProjectService operates within the platform's existing authorization architecture.

The public contracts do not grant permissions.

The service must:

- Receive operations through the authorized application path.
- Validate project identifiers and references.
- Avoid exposing platform secrets.
- Avoid exposing unrestricted filesystem or network locations.
- Preserve project isolation.
- Reject invalid or inconsistent data.
- Avoid direct agent access to persistence.

Authorization decisions remain the responsibility of the Orchestrator and the established authorization mechanisms.

Internal validation is permitted as defense in depth.

## 17. Observability

ProjectService operations must support structured logging.

Relevant fields include:

- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Operation type.
- Previous version.
- Resulting version.
- Operation status.
- Error code.
- Timestamp.

Sensitive configuration contents and credentials must never be logged.

## 18. Contract Compatibility and Versioning

This specification is version 0.1.

Incompatible changes to public contracts require a new contract version.

Compatible additions may be introduced without changing existing field semantics.

Implementations must not depend on undocumented fields or implicit behavior.

Changes to project lifecycle ownership must be reflected in the relevant architecture and WorkflowService contracts rather than introduced indirectly through ProjectService.

## 19. Acceptance Criteria

The interface is considered ready for implementation when:

1. Project creation has an explicit request and result contract.
2. Project identity is stable and independent of its name.
3. Project retrieval has defined missing-project behavior.
4. Project listing supports deterministic pagination.
5. Administrative updates use optimistic concurrency.
6. Project references have explicit types and validation.
7. Project selection is independent of lifecycle state.
8. Project selection supports concurrency control.
9. Project creation supports idempotency.
10. Uncertain outcomes are represented explicitly.
11. Repository contracts are independent of infrastructure.
12. Events use the established platform infrastructure.
13. Errors use the platform error contract.
14. ProjectService does not duplicate WorkflowService responsibilities.
15. Contracts preserve immutability and traceability.

## 20. Relationship with Other Documents

This specification depends on:

- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/agent-contracts.md`
- The established platform error, event, and persistence contracts.

The next document should be:

`docs/05-quality/project-service-test-strategy.md`

It will define the test levels, test doubles, functional cases, persistence tests, concurrency tests, idempotency tests, event tests, recovery scenarios, and architectural boundary tests.

---

**End of document**