# ArtifactRepository — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/artifact-repository-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal

---

## 1. Purpose

This document defines the public and internal interfaces of `ArtifactRepository`.

It translates the architectural responsibilities established in `artifact-repository-design.md` into explicit Python contracts.

The specification defines:

- Artifact and artifact-version data structures.
- Supported artifact types.
- Creation and update requests.
- Version creation and retrieval.
- Artifact listing and pagination.
- Content retrieval.
- Operation metadata and idempotency.
- Operation tracking and recovery.
- Repository protocols.
- Application-service interfaces.
- Event contracts.
- Error semantics.
- Concurrency and persistence requirements.
- Integration contracts with other platform components.

The specification must remain compatible with the existing platform contracts, especially:

- `ArtifactReference` in `agent-contracts.md`.
- `ProjectReference` and `ProjectSnapshot` in `project-service-interface.md`.
- The artifact-version read requirement in `approval-service-interface.md`.
- The existing `PlatformError`, EventPublisher, Event Log and Transactional Outbox contracts.

## 2. Design Principles

### 2.1. Stable artifact identity

An artifact has one stable identity throughout its lifetime.

Creating a new version must not create a new artifact identity.

### 2.2. Immutable versions

Persisted artifact versions are immutable.

Any accepted content modification creates a new version.

### 2.3. Explicit version references

Operations requiring historical accuracy must identify an exact artifact version.

The interface must not silently replace an explicit version with the current version.

### 2.4. Separation of metadata and content

Artifact metadata and content are separate concerns.

The public interface exposes logical references, not physical filesystem paths.

### 2.5. Dependency inversion

Application contracts must not depend on SQLite, filesystem paths or a particular storage implementation.

### 2.6. Optimistic concurrency

Operations modifying metadata or establishing a new current version must detect stale state.

### 2.7. Idempotency and recovery

Mutating operations must support safe reconciliation after interrupted or uncertain execution.

Unknown outcomes must not be interpreted as confirmed failures.

### 2.8. Centralized authorization

The Orchestrator remains responsible for central authorization.

ArtifactRepository performs validation and defense-in-depth checks but does not independently grant permissions.

### 2.9. Contract compatibility

The interface must preserve the semantics of existing artifact references.

It must not introduce an alternative approval mechanism or duplicate artifact state in other components.

## 3. Contract Conventions

### 3.1. Language and types

The specification uses Python 3.12+ typing conventions.

Examples use:

- `dataclass(frozen=True)` for immutable data contracts.
- `Enum` for controlled values.
- `Protocol` for interfaces.
- `Mapping` for read-only mapping contracts.
- `tuple` for immutable collections.
- `bytes` for content in the initial implementation.

The examples define logical contracts. They do not prescribe the internal class organization.

### 3.2. Immutability

Public request, snapshot and result contracts must be immutable.

A frozen dataclass containing a mutable dictionary is not considered deeply immutable.

Metadata fields must therefore use immutable mappings or be normalized into immutable representations at the contract boundary.

### 3.3. Identifiers

The following identifiers are distinct:

- `project_id`: identifies a project.
- `artifact_id`: identifies a logical artifact.
- `artifact_version`: identifies an immutable version of an artifact.
- `operation_id`: identifies a mutating operation.
- `correlation_id`: groups related operations.
- `causation_id`: identifies a preceding operation or event.

Identifiers are opaque to consumers.

Consumers must not infer filesystem locations or database keys from their values.

### 3.4. Timestamps

Timestamps use timezone-aware `datetime` values.

Persisted timestamps must be normalized to UTC.

A timestamp supplied by an untrusted agent must not replace a platform-generated persistence timestamp.

### 3.5. Version numbers

Two different version concepts are used:

- `version_number`: sequential number of an artifact content version.
- `metadata_version`: optimistic concurrency version of the artifact metadata record.

They must not be confused.

`version_number` starts at 1 and increases when a new artifact content version is successfully created.

`metadata_version` increases when artifact metadata or the current-version reference is effectively modified.

The exact immutable content version is identified by `artifact_version`, not by assuming that a sequential number is globally unique.

### 3.6. Content representation

The initial public contract uses `bytes` for artifact content.

This provides a straightforward contract for the MVP and avoids exposing storage-specific paths.

The implementation must enforce configurable size limits before accepting content.

Streaming interfaces may be introduced in a later compatible extension if the platform requires large artifacts.

## 4. Enumerations

### 4.1. ArtifactType

Defines the recognized categories of artifacts.

```python
from enum import Enum


class ArtifactType(str, Enum):
    DOCUMENT = "DOCUMENT"
    SOURCE_CODE = "SOURCE_CODE"
    TEST = "TEST"
    CONFIGURATION = "CONFIGURATION"
    REPORT = "REPORT"
    BUILD_OUTPUT = "BUILD_OUTPUT"
    OTHER = "OTHER"
```

Semantics:

- `DOCUMENT`: requirements, architecture, design and technical documentation.
- `SOURCE_CODE`: source-code files or source-code packages.
- `TEST`: test definitions and test-related resources.
- `CONFIGURATION`: project or application configuration resources.
- `REPORT`: analysis, review, validation or execution reports.
- `BUILD_OUTPUT`: generated build products.
- `OTHER`: supported resources that do not fit the preceding categories.

The catalogue is explicit in the MVP.

Adding a new type requires compatible contract evolution.

An artifact type does not establish approval, validation or delivery status.

### 4.2. ArtifactOperationStatus

Describes the outcome of a public mutating operation.

```python
class ArtifactOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `SUCCESS`: the operation completed and its resulting state is confirmed.
- `REJECTED`: the request was not applied because a business, validation, authorization or concurrency condition prevented it.
- `FAILED`: the operation failed and its non-application or failure outcome is confirmed.
- `UNKNOWN`: the final outcome cannot currently be established.

`UNKNOWN` must not be treated as `FAILED`.

### 4.3. ArtifactRepositoryUpdateStatus

Describes the result of a conditional metadata update.

```python
class ArtifactRepositoryUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    NOT_FOUND = "NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `UPDATED`: the target existed, the expected metadata version matched and a state change was persisted.
- `UNCHANGED`: the target existed and already had the requested resulting state.
- `NOT_FOUND`: the target artifact does not exist.
- `VERSION_MISMATCH`: the target exists, but its current metadata version differs from the expected version.

`UNCHANGED` must not increment `metadata_version`, update `updated_at` or produce an artifact metadata-change event.

`NOT_FOUND` and `VERSION_MISMATCH` must not modify persisted state.

### 4.4. ArtifactOperationType

Identifies supported operation categories.

```python
class ArtifactOperationType(str, Enum):
    CREATE_ARTIFACT = "CREATE_ARTIFACT"
    UPDATE_ARTIFACT = "UPDATE_ARTIFACT"
    CREATE_VERSION = "CREATE_VERSION"
```

Read operations do not require an operation record in the MVP.

### 4.5. ArtifactOperationState

Describes the persisted lifecycle of an operation.

```python
class ArtifactOperationState(str, Enum):
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` indicates that reconciliation is required.

A completed operation must retain its original result.

A failed operation must have a confirmed failure outcome.

An operation in `IN_PROGRESS` must not be treated as safe to execute again without checking its existing state.

## 5. Core Data Contracts

### 5.1. ArtifactSnapshot

Represents the authoritative persisted metadata of a logical artifact.

```python
from dataclasses import dataclass
from datetime import datetime
from types import MappingProxyType
from typing import Mapping


@dataclass(frozen=True)
class ArtifactSnapshot:
    artifact_id: str
    project_id: str
    artifact_type: ArtifactType
    name: str
    description: str | None
    created_at: datetime
    updated_at: datetime
    current_version: str | None
    metadata: Mapping[str, object]
    metadata_version: int
```

Invariants:

1. `artifact_id` and `project_id` are required and non-empty.
2. `artifact_type` must be a supported `ArtifactType`.
3. `name` must be non-empty.
4. `description` may be absent.
5. `created_at` and `updated_at` must be timezone-aware.
6. `updated_at` must not precede `created_at`.
7. `current_version` is `None` when no content version exists.
8. When `current_version` is not `None`, it must identify a persisted version belonging to this artifact.
9. `metadata_version` is positive.
10. Metadata must be immutable from the consumer's perspective.
11. The snapshot must not expose physical content-storage paths.
12. The snapshot must not expose mutable internal persistence objects.

An artifact may be registered without initial content. In that case, `current_version` is `None`.

Such an artifact has no retrievable content until its first version is created.

### 5.2. ArtifactVersionReference

Identifies one exact version of an artifact.

```python
@dataclass(frozen=True)
class ArtifactVersionReference:
    artifact_id: str
    artifact_version: str
```

Invariants:

1. Both identifiers are required and non-empty.
2. The reference identifies one exact persisted version.
3. `artifact_version` is opaque to consumers.
4. The reference does not grant authorization.
5. The reference does not imply approval or technical validation.

### 5.3. ArtifactVersionSnapshot

Represents the authoritative metadata of one immutable artifact version.

```python
@dataclass(frozen=True)
class ArtifactVersionSnapshot:
    artifact_id: str
    project_id: str
    artifact_version: str
    version_number: int
    artifact_type: ArtifactType
    content_digest: str
    digest_algorithm: str
    content_size: int
    created_at: datetime
    created_by: str
    source_reference: str | None
    metadata: Mapping[str, object]
```

Invariants:

1. `artifact_id`, `project_id` and `artifact_version` are required.
2. `version_number` must be positive.
3. `artifact_type` must match the parent artifact's type.
4. `content_digest` must be non-empty.
5. `digest_algorithm` must identify the algorithm used.
6. `content_size` must be zero or greater.
7. `created_at` must be timezone-aware.
8. `created_by` must identify the trusted originating actor or component.
9. `source_reference` may be absent.
10. Version-specific metadata must be immutable.
11. The snapshot must not expose a physical storage path.
12. The snapshot represents a specific immutable content version.

A version snapshot does not include the artifact content itself.

### 5.4. ArtifactContent

Represents the content retrieved for one exact version.

```python
@dataclass(frozen=True)
class ArtifactContent:
    reference: ArtifactVersionReference
    content: bytes
    content_digest: str
    digest_algorithm: str
    content_size: int
```

Invariants:

1. `reference` identifies one exact artifact version.
2. `content` contains the bytes associated with that version.
3. `content_digest` and `digest_algorithm` correspond to the persisted version metadata.
4. `content_size` equals the actual byte length.
5. The implementation must verify integrity before returning successful content.
6. Content retrieval must not silently return a different version.

### 5.5. ArtifactCreationRequest

Represents a request to register a new artifact.

```python
@dataclass(frozen=True)
class ArtifactCreationRequest:
    project_id: str
    artifact_type: ArtifactType
    name: str
    description: str | None = None
    metadata: Mapping[str, object] = MappingProxyType({})
    initial_content: bytes | None = None
    source_reference: str | None = None
```

Invariants:

1. `project_id`, `artifact_type` and `name` are required.
2. `name` must not be empty.
3. `description` may be absent.
4. Metadata must be immutable at the application boundary.
5. `initial_content` may be absent.
6. When `initial_content` is supplied, the operation creates the first immutable version.
7. When `initial_content` is absent, the artifact is registered without a content version.
8. `source_reference` is optional and must refer to a recognized source when supplied.
9. The request must not supply the resulting `artifact_id`, `created_at` or `updated_at`.
10. The request must not supply a physical storage path.
11. Content-size and artifact-type validation must be applied before persistence.

### 5.6. ArtifactUpdateRequest

Represents a conditional metadata update.

```python
@dataclass(frozen=True)
class ArtifactUpdateRequest:
    artifact_id: str
    expected_metadata_version: int
    name: str | None = None
    description: str | None = None
    metadata: Mapping[str, object] | None = None
```

Invariants:

1. `artifact_id` is required.
2. `expected_metadata_version` must be positive.
3. At least one mutable field must be supplied.
4. `name`, when supplied, must not be empty.
5. `description=None` means no update to description in this request.
6. Clearing an existing optional description must use an explicit update representation defined by the application implementation, not an ambiguous omitted value.
7. Metadata must be immutable at the application boundary.
8. The request cannot change `project_id`, `artifact_type`, `artifact_id` or historical version content.
9. The request must not directly set `current_version`.
10. The expected version must be checked atomically with persistence.

The implementation must distinguish omitted fields from explicit clearing of optional metadata values. If necessary, it may use an explicit field-update wrapper in the concrete Python implementation.

### 5.7. ArtifactVersionCreationRequest

Represents a request to create a new immutable version.

```python
@dataclass(frozen=True)
class ArtifactVersionCreationRequest:
    artifact_id: str
    expected_current_version: str | None
    content: bytes
    metadata: Mapping[str, object] = MappingProxyType({})
    source_reference: str | None = None
```

Invariants:

1. `artifact_id` is required.
2. `expected_current_version` identifies the current version observed by the caller.
3. `expected_current_version=None` is valid only when the artifact currently has no version.
4. `content` must be supplied, including when its length is zero.
5. Metadata must be immutable at the application boundary.
6. `source_reference` is optional.
7. The request cannot assign `artifact_version` or `version_number`.
8. The request cannot modify an existing version.
9. The request must not provide a physical storage path.
10. The current-version comparison must be atomic with the successful version establishment.

A stale expected current version must produce a controlled concurrency outcome.

### 5.8. ArtifactListQuery

Defines criteria for listing artifacts belonging to a project.

```python
@dataclass(frozen=True)
class ArtifactListQuery:
    project_id: str
    artifact_types: tuple[ArtifactType, ...] = ()
    name_contains: str | None = None
    limit: int = 50
    cursor: str | None = None
```

Semantics:

- `project_id`: mandatory project scope.
- `artifact_types`: optional type filter.
- `name_contains`: optional case-insensitive name filter.
- `limit`: maximum number of results requested.
- `cursor`: opaque pagination position.

Invariants:

1. `project_id` is required.
2. `limit` must be positive.
3. The implementation must enforce a configurable maximum page size.
4. `artifact_types` must not contain duplicates.
5. An empty `artifact_types` tuple means no type filter.
6. `name_contains`, when supplied, must not be empty.
7. `cursor` is opaque to callers.
8. Results must not include artifacts from another project.
9. The query must not modify artifact state.

### 5.9. ArtifactListResult

Represents one page of artifact metadata.

```python
@dataclass(frozen=True)
class ArtifactListResult:
    artifacts: tuple[ArtifactSnapshot, ...]
    next_cursor: str | None
```

Invariants:

1. `artifacts` is immutable.
2. Every result must satisfy the query filters.
3. Results use stable ordering by `artifact_id`.
4. `next_cursor=None` means no additional results are available.
5. The cursor must not expose internal database details.
6. Each page is evaluated against data available when that page is queried.
7. Separate requests do not imply a global snapshot across all pages.

### 5.10. ArtifactVersionListQuery

Defines criteria for listing versions of one artifact.

```python
@dataclass(frozen=True)
class ArtifactVersionListQuery:
    artifact_id: str
    limit: int = 50
    cursor: str | None = None
```

Invariants:

1. `artifact_id` is required.
2. `limit` must be positive and subject to the configured maximum.
3. `cursor` is opaque.
4. Results must belong to the requested artifact.
5. The query does not modify state.

The initial ordering is `version_number` descending, followed by `artifact_version` as a deterministic tie-breaker.

### 5.11. ArtifactVersionListResult

```python
@dataclass(frozen=True)
class ArtifactVersionListResult:
    versions: tuple[ArtifactVersionSnapshot, ...]
    next_cursor: str | None
```

Invariants:

1. `versions` is immutable.
2. All versions belong to the requested artifact.
3. Ordering is stable.
4. `next_cursor` is `None` when no additional results exist.

### 5.12. ArtifactRequestMetadata

Provides correlation and idempotency information for mutating operations.

```python
@dataclass(frozen=True)
class ArtifactRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
```

Invariants:

1. `correlation_id` is required and non-empty.
2. `causation_id` may be absent.
3. `idempotency_key` is required and non-empty.
4. Metadata does not grant authorization.
5. Actor identity is obtained from trusted platform context.
6. Metadata must be propagated to persisted operation records and corresponding events.
7. Reuse of an idempotency key with incompatible request content must be rejected.

### 5.13. ArtifactOperationResult

Represents the outcome of a mutating operation.

```python
@dataclass(frozen=True)
class ArtifactOperationResult:
    status: ArtifactOperationStatus
    artifact: ArtifactSnapshot | None
    artifact_version: ArtifactVersionSnapshot | None
    error: "PlatformError | None"
    operation_id: str
```

Invariants:

1. `operation_id` is required.
2. `SUCCESS` must include the authoritative resulting artifact snapshot.
3. For a successful version-creation operation, `artifact_version` must also be present.
4. For successful metadata-only artifact creation, `artifact_version` is `None`.
5. `REJECTED` and confirmed `FAILED` results must not claim an unpersisted artifact or version.
6. `UNKNOWN` must preserve the operation identity and must not claim that the operation failed.
7. `error` must be present when the status is not `SUCCESS`.
8. The error must not expose sensitive storage or persistence details.

### 5.14. ArtifactOperationSnapshot

Represents the persisted state of a mutating operation.

```python
@dataclass(frozen=True)
class ArtifactOperationSnapshot:
    operation_id: str
    operation_type: ArtifactOperationType
    state: ArtifactOperationState
    artifact_id: str | None
    artifact_version: str | None
    idempotency_key: str
    request_fingerprint: str
    created_at: datetime
    updated_at: datetime
    error: "PlatformError | None"
```

Invariants:

1. `operation_id` is unique and stable.
2. `operation_type` identifies the operation category.
3. `state` represents the authoritative persisted operation state.
4. `artifact_id` may be absent before identity creation is confirmed.
5. `artifact_version` may be absent when the operation does not create a version.
6. `idempotency_key` is required.
7. `request_fingerprint` is required.
8. Timestamps must be timezone-aware.
9. A completed operation must preserve its resulting identifiers.
10. An unknown operation must remain available for reconciliation.
11. Operation snapshots are immutable.

## 6. Public ArtifactRepository Interface

### 6.1. Interface definition

The public application interface is:

```python
from typing import Protocol


class ArtifactRepositoryService(Protocol):

    def create_artifact(
        self,
        request: ArtifactCreationRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def get_artifact(
        self,
        artifact_id: str,
    ) -> ArtifactSnapshot | None:
        ...

    def list_project_artifacts(
        self,
        query: ArtifactListQuery,
    ) -> ArtifactListResult:
        ...

    def update_artifact(
        self,
        request: ArtifactUpdateRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def create_artifact_version(
        self,
        request: ArtifactVersionCreationRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def get_artifact_version(
        self,
        reference: ArtifactVersionReference,
    ) -> ArtifactVersionSnapshot | None:
        ...

    def get_artifact_version_content(
        self,
        reference: ArtifactVersionReference,
    ) -> ArtifactContent | None:
        ...

    def list_artifact_versions(
        self,
        query: ArtifactVersionListQuery,
    ) -> ArtifactVersionListResult:
        ...

    def get_operation(
        self,
        operation_id: str,
    ) -> ArtifactOperationSnapshot | None:
        ...

    def recover_operation(
        self,
        operation_id: str,
    ) -> ArtifactOperationResult:
        ...
```

The name `ArtifactRepositoryService` identifies the public application boundary.

The internal persistence protocol is separately named `ArtifactRepository`.

### 6.2. create_artifact

Creates a new artifact identity and optionally its initial content version.

The operation must:

1. Validate the request.
2. Verify that the project exists through the established ProjectService contract.
3. Validate the trusted actor and operation authorization through the established platform path.
4. Validate artifact type and metadata.
5. Enforce content-size constraints when initial content is supplied.
6. Establish the operation record.
7. Persist the artifact identity.
8. Persist an initial immutable version when content is supplied.
9. Persist the corresponding event through the existing Transactional Outbox.
10. Record the confirmed operation outcome.

A successful metadata-only creation returns an artifact with `current_version=None`.

A repeated equivalent request with the same idempotency identity must return the original operation result.

### 6.3. get_artifact

Retrieves one artifact by its stable identifier.

Returns:

- `ArtifactSnapshot` when the artifact exists and is accessible.
- `None` when it does not exist.

The operation must not return physical storage paths or artifact contents.

Authorization and project scope must be enforced by the established application execution path.

### 6.4. list_project_artifacts

Retrieves a page of artifacts for one project.

The operation must:

1. Validate the query.
2. Validate project existence and access.
3. Apply type and name filters.
4. Apply stable pagination.
5. Return immutable snapshots.

It must not return artifacts belonging to another project.

### 6.5. update_artifact

Updates mutable artifact metadata.

The operation must:

1. Validate the target artifact.
2. Validate the expected metadata version.
3. Determine whether the requested resulting state differs from the persisted state.
4. Apply the conditional update atomically.
5. Record an operation outcome.
6. Publish `ARTIFACT_UPDATED` only when an effective change is persisted.

The operation cannot change artifact identity, project ownership, artifact type or historical version content.

A stale expected version must not be automatically replaced with the current version.

### 6.6. create_artifact_version

Creates a new immutable version for an existing artifact.

The operation must:

1. Validate the artifact.
2. Validate the expected current version.
3. Verify project and operation authorization.
4. Validate content and metadata.
5. Establish an operation record.
6. Persist content through the controlled content-storage implementation.
7. Calculate and verify the content digest.
8. Establish the new version record.
9. Atomically update the artifact's current-version reference.
10. Persist `ARTIFACT_VERSION_CREATED` through the existing Outbox.
11. Record the confirmed operation result.

The operation must never overwrite an existing version.

If the expected current version is stale, the operation must return a controlled concurrency rejection.

If the final outcome cannot be determined, it must return `UNKNOWN` and require reconciliation.

Creating a new version with content identical to an existing version is still a distinct logical operation unless a future explicit deduplication policy changes this behavior.

### 6.7. get_artifact_version

Retrieves metadata for one exact version.

Returns:

- `ArtifactVersionSnapshot` when the exact version exists.
- `None` when the artifact or requested version does not exist.

The method must verify that the requested version belongs to the specified artifact.

It must not substitute the current version.

This method is the authoritative read capability required by ApprovalService.

### 6.8. get_artifact_version_content

Retrieves content for one exact version.

Returns:

- `ArtifactContent` when the version exists, is available and passes integrity verification.
- `None` when the artifact or version does not exist.

A missing or corrupted content object must not be represented as an ordinary missing artifact version.

A storage or integrity problem must produce an explicit controlled error through the application's error-handling contract.

The operation must never return content from a different version.

### 6.9. list_artifact_versions

Retrieves the version history of one artifact.

The operation must:

- Validate artifact existence and access.
- Return immutable version snapshots.
- Use stable ordering.
- Support opaque pagination.
- Preserve historical version metadata.

It must not return content unless the caller explicitly requests content through `get_artifact_version_content`.

### 6.10. get_operation

Retrieves the persisted state of a mutating operation.

Returns `None` when the operation does not exist.

It allows callers and recovery procedures to inspect operations whose outcome was uncertain.

### 6.11. recover_operation

Reconciles an incomplete or uncertain operation.

The operation must inspect:

- Persisted operation state.
- Artifact metadata.
- Version records.
- Content availability.
- Content digest and integrity.
- Relevant persisted event information.

Possible outcomes:

- Confirmed `SUCCESS`.
- Confirmed `FAILED`.
- `UNKNOWN` when the available information is insufficient to establish a safe outcome.

Recovery must be idempotent.

It must not create a second artifact or version when the original operation already succeeded.

It must not delete content that may be referenced by a persisted version or another active operation.

Recovery of unrelated project, task, workflow or execution state is outside this interface.

## 7. ApprovalService Integration

### 7.1. Required read contract

ApprovalService currently defines a conceptual artifact-version reader.

The following protocol provides the corresponding authoritative contract:

```python
class ArtifactVersionReader(Protocol):

    def get_artifact_version(
        self,
        reference: ArtifactVersionReference,
    ) -> ArtifactVersionSnapshot | None:
        ...
```

This protocol is a read-only dependency.

It does not create a second artifact repository.

The public `ArtifactRepositoryService` implements this capability.

### 7.2. Approval validation

Before creating an approval request, ApprovalService must verify:

1. The artifact exists.
2. The exact artifact version exists.
3. The artifact belongs to the requested project.
4. The version is available for review according to the artifact contract.

ApprovalService stores the exact `artifact_id` and `artifact_version`.

It must not replace the version with the current version during approval creation.

### 7.3. Snapshot compatibility

ApprovalService may use the following fields from `ArtifactVersionSnapshot`:

- `artifact_id`
- `project_id`
- `artifact_version`
- `artifact_type`
- `content_digest`
- `content_size`
- `created_at`

The artifact content itself is not required to create an approval record.

If a future approval workflow needs a rendered preview, it must use the explicit content retrieval capability through an authorized application path.

### 7.4. Exact-version invariant

If version `V1` is submitted for approval and version `V2` is later created:

- The approval remains associated with `V1`.
- The approval record must not be modified to refer to `V2`.
- The existence of `V2` does not inherit the approval of `V1`.
- ApprovalService must create a new approval request when approval of `V2` is required.

## 8. ProjectService Integration

### 8.1. Project validation

ArtifactRepository depends on ProjectService for authoritative project existence and identity.

It must not maintain a duplicate project database.

Before creating an artifact, the application layer must validate the project through the existing ProjectService public contract.

### 8.2. Project ownership

Every artifact belongs to exactly one project.

The `project_id` is immutable after artifact creation in the MVP.

Moving an artifact between projects is not supported by this interface.

If cross-project transfer is required in the future, it must be specified as an explicit operation with its own authorization, history and reference semantics.

### 8.3. Project artifact references

ProjectService may maintain an `ARTIFACT_COLLECTION` reference as defined in its own interface.

That reference does not make ProjectService the owner of artifact content or version history.

## 9. Internal Component Interfaces

### 9.1. ArtifactApplicationService

Coordinates application operations.

```python
class ArtifactApplicationService(Protocol):

    def create_artifact(
        self,
        request: ArtifactCreationRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def update_artifact(
        self,
        request: ArtifactUpdateRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def create_artifact_version(
        self,
        request: ArtifactVersionCreationRequest,
        metadata: ArtifactRequestMetadata,
    ) -> ArtifactOperationResult:
        ...

    def recover_operation(
        self,
        operation_id: str,
    ) -> ArtifactOperationResult:
        ...
```

The public application service may expose the complete `ArtifactRepositoryService` interface.

This internal protocol highlights its mutating coordination responsibilities.

### 9.2. ArtifactValidator

Validates requests and domain invariants.

```python
class ArtifactValidator(Protocol):

    def validate_creation(
        self,
        request: ArtifactCreationRequest,
    ) -> None:
        ...

    def validate_update(
        self,
        request: ArtifactUpdateRequest,
    ) -> None:
        ...

    def validate_version_creation(
        self,
        request: ArtifactVersionCreationRequest,
    ) -> None:
        ...
```

Validation failures must be translated into controlled platform errors.

The validator does not perform central authorization.

### 9.3. ArtifactVersionManager

Coordinates version-related business rules.

```python
class ArtifactVersionManager(Protocol):

    def create_version(
        self,
        artifact: ArtifactSnapshot,
        request: ArtifactVersionCreationRequest,
        actor_id: str,
    ) -> ArtifactVersionSnapshot:
        ...
```

Responsibilities include:

- Checking the expected current version.
- Establishing version identity.
- Establishing sequential version number.
- Preserving immutable version metadata.
- Coordinating atomic current-version updates.

It must not overwrite historical content.

### 9.4. ArtifactContentManager

Controls physical content operations.

```python
class ArtifactContentManager(Protocol):

    def store_content(
        self,
        operation_id: str,
        content: bytes,
    ) -> "StoredArtifactContent":
        ...

    def retrieve_content(
        self,
        reference: ArtifactVersionReference,
    ) -> ArtifactContent | None:
        ...

    def verify_content(
        self,
        reference: ArtifactVersionReference,
    ) -> bool:
        ...

    def reconcile_content(
        self,
        operation_id: str,
    ) -> "ContentReconciliationResult":
        ...
```

The internal `StoredArtifactContent` and `ContentReconciliationResult` types must not expose physical paths outside the trusted infrastructure implementation.

The content manager must prevent path traversal and uncontrolled filesystem access.

### 9.5. ArtifactRepository

Defines the persistence boundary for artifact metadata and version records.

```python
class ArtifactRepository(Protocol):

    def create(
        self,
        artifact: ArtifactSnapshot,
    ) -> None:
        ...

    def get_by_id(
        self,
        artifact_id: str,
    ) -> ArtifactSnapshot | None:
        ...

    def list_by_project(
        self,
        query: ArtifactListQuery,
    ) -> ArtifactListResult:
        ...

    def update(
        self,
        request: ArtifactUpdateRequest,
    ) -> ArtifactRepositoryUpdateStatus:
        ...

    def get_version(
        self,
        reference: ArtifactVersionReference,
    ) -> ArtifactVersionSnapshot | None:
        ...

    def list_versions(
        self,
        query: ArtifactVersionListQuery,
    ) -> ArtifactVersionListResult:
        ...

    def create_version_and_update_current(
        self,
        artifact_id: str,
        expected_current_version: str | None,
        version: ArtifactVersionSnapshot,
    ) -> ArtifactRepositoryUpdateStatus:
        ...
```

Repository semantics:

1. Persistence methods must be atomic within their supported transaction boundary.
2. `create` must reject duplicate artifact identities.
3. `update` must use optimistic concurrency.
4. `create_version_and_update_current` must atomically validate the expected current version, persist the new version record and update the current-version reference.
5. A failed conditional operation must not leave a partially established current-version reference.
6. Historical version records must not be modified.
7. The repository must not expose SQLite-specific types.
8. Filesystem content persistence is not performed by this metadata repository.

The implementation may use additional private methods without expanding the public contract.

### 9.6. ArtifactOperationRepository

Persists idempotency and recovery information.

```python
class ArtifactOperationRepository(Protocol):

    def create_operation(
        self,
        operation: ArtifactOperationSnapshot,
    ) -> None:
        ...

    def get_operation(
        self,
        operation_id: str,
    ) -> ArtifactOperationSnapshot | None:
        ...

    def find_by_idempotency_key(
        self,
        idempotency_key: str,
    ) -> ArtifactOperationSnapshot | None:
        ...

    def update_operation(
        self,
        operation: ArtifactOperationSnapshot,
        expected_state: ArtifactOperationState,
    ) -> bool:
        ...
```

The implementation must guarantee uniqueness within the defined idempotency scope.

An operation update must detect conflicting concurrent state changes.

### 9.7. ArtifactHistoryRepository

Preserves relevant artifact history.

```python
class ArtifactHistoryRepository(Protocol):

    def append(
        self,
        entry: "ArtifactHistoryEntry",
    ) -> None:
        ...

    def list_by_artifact(
        self,
        artifact_id: str,
        limit: int,
        cursor: str | None = None,
    ) -> "ArtifactHistoryResult":
        ...
```

`ArtifactHistoryEntry` must be immutable and include at least:

- History entry identifier.
- Project identifier.
- Artifact identifier.
- Optional artifact version.
- Operation type.
- Actor identity.
- Timestamp.
- Correlation identifier.
- Relevant non-sensitive summary.

History must not contain complete artifact contents or secrets.

A dedicated history table or an equivalent persistence implementation may be used.

### 9.8. EventPublisher

ArtifactRepository reuses the existing platform event infrastructure.

The interface must not introduce a new EventPublisher contract.

Mutating operations must persist the relevant event through the existing Transactional Outbox in the same SQLite transaction as the corresponding metadata change.

## 10. Event Contracts

### 10.1. ArtifactEventType

The MVP supports:

```python
class ArtifactEventType(str, Enum):
    ARTIFACT_CREATED = "ARTIFACT_CREATED"
    ARTIFACT_UPDATED = "ARTIFACT_UPDATED"
    ARTIFACT_VERSION_CREATED = "ARTIFACT_VERSION_CREATED"
```

Future events such as archival or content-integrity failure must be introduced through compatible evolution.

### 10.2. ArtifactEvent

```python
@dataclass(frozen=True)
class ArtifactEvent:
    event_id: str
    event_type: ArtifactEventType
    project_id: str
    artifact_id: str
    artifact_version: str | None
    operation_id: str
    correlation_id: str
    causation_id: str | None
    occurred_at: datetime
    actor_id: str
```

Invariants:

1. All mandatory identifiers must be non-empty.
2. `artifact_version` is present for `ARTIFACT_VERSION_CREATED`.
3. `artifact_version` is absent when no version is created.
4. `occurred_at` is timezone-aware.
5. The event must correspond to a confirmed persisted state change.
6. Event payloads must not contain complete artifact content.
7. Events must not expose physical storage paths or secrets.

### 10.3. Event publication consistency

The following changes require events:

| Operation | Event |
|---|---|
| Create artifact identity | `ARTIFACT_CREATED` |
| Create artifact identity and initial version | `ARTIFACT_CREATED` and `ARTIFACT_VERSION_CREATED` |
| Update artifact metadata effectively | `ARTIFACT_UPDATED` |
| Create a new artifact version | `ARTIFACT_VERSION_CREATED` |

No event is emitted for an `UNCHANGED` metadata update.

The artifact metadata/version change and its corresponding Outbox event must be persisted atomically.

A repeated delivery must be handled by the existing event-consumer idempotency mechanism.

## 11. Error Handling

### 11.1. Error contract

Errors must use the existing `PlatformError` contract defined in `agent-contracts.md`.

ArtifactRepository must not create a parallel platform-wide error structure.

The following catalogue identifies artifact-specific error codes.

### 11.2. Error codes

| Code | Meaning |
|---|---|
| `ARTIFACT_INVALID_REQUEST` | Request structure or values are invalid |
| `ARTIFACT_PROJECT_NOT_FOUND` | Project does not exist |
| `ARTIFACT_NOT_FOUND` | Artifact does not exist |
| `ARTIFACT_VERSION_NOT_FOUND` | Exact version does not exist |
| `ARTIFACT_PROJECT_MISMATCH` | Artifact does not belong to the requested project |
| `ARTIFACT_UNSUPPORTED_TYPE` | Artifact type is not supported |
| `ARTIFACT_INVALID_CONTENT` | Content is invalid for the requested operation |
| `ARTIFACT_CONTENT_TOO_LARGE` | Content exceeds configured limits |
| `ARTIFACT_CONTENT_UNAVAILABLE` | Version exists but its content cannot be retrieved |
| `ARTIFACT_CONTENT_INTEGRITY_FAILED` | Stored content does not match its expected digest |
| `ARTIFACT_VERSION_MISMATCH` | Expected current version differs from persisted state |
| `ARTIFACT_METADATA_VERSION_MISMATCH` | Expected metadata version is stale |
| `ARTIFACT_DUPLICATE_OPERATION` | Idempotency key was reused with incompatible request data |
| `ARTIFACT_UNAUTHORIZED_OPERATION` | Operation was not authorized by the established platform path |
| `ARTIFACT_OPERATION_NOT_FOUND` | Operation does not exist |
| `ARTIFACT_OPERATION_IN_PROGRESS` | Operation cannot yet be safely reconciled |
| `ARTIFACT_OPERATION_OUTCOME_UNKNOWN` | Final operation outcome cannot be established |
| `ARTIFACT_RECOVERY_REQUIRED` | Recovery or intervention is required |
| `ARTIFACT_DEPENDENCY_UNAVAILABLE` | Required platform dependency is unavailable |
| `ARTIFACT_PERSISTENCE_FAILURE` | Metadata persistence failed |
| `ARTIFACT_STORAGE_FAILURE` | Content storage failed |
| `ARTIFACT_INTERNAL_ERROR` | Unexpected internal failure |

### 11.3. Error semantics

- A missing artifact must not be confused with a missing content object.
- A missing version must not result in fallback to the current version.
- A concurrency conflict must not modify persisted state.
- An unknown operation outcome must not be reported as a confirmed failure.
- A storage-integrity failure must not return unverified content.
- Error details must not expose internal filesystem paths, SQL statements, credentials or sensitive content.

### 11.4. Retry semantics

A caller may retry an operation only under the idempotency rules.

The same idempotency key and equivalent request must reconcile with the original operation.

A request with the same key but incompatible content must be rejected.

An operation with `UNKNOWN` outcome must be reconciled before a new logical operation is created.

## 12. Idempotency and Concurrency

### 12.1. Idempotency scope

Idempotency is scoped by the operation identity and its trusted application context.

The implementation must prevent unrelated actors or projects from accidentally sharing an idempotency namespace.

The effective uniqueness scope must be documented in the concrete persistence design.

### 12.2. Request fingerprint

The implementation must calculate a deterministic request fingerprint.

For content-bearing requests, the fingerprint must include the content digest and all semantically relevant request fields.

It must not include transient values such as timestamps generated during processing.

The fingerprint must not expose raw content.

### 12.3. Repeated requests

For the same idempotency key:

- Equivalent request: return or reconcile the original operation.
- Incompatible request: return `ARTIFACT_DUPLICATE_OPERATION`.
- Existing `IN_PROGRESS` operation: do not create a second operation.
- Existing `COMPLETED` operation: return the original result.
- Existing `UNKNOWN` operation: reconcile before allowing another execution.

### 12.4. Metadata concurrency

Metadata updates use `expected_metadata_version`.

A mismatch produces `ARTIFACT_METADATA_VERSION_MISMATCH`.

No implicit overwrite or automatic merge is permitted.

### 12.5. Version concurrency

Version creation uses `expected_current_version`.

The repository must atomically compare the expected current version with the persisted current version.

Only one concurrent operation may successfully establish a new current version against the same expected state.

A rejected concurrent operation must not create a version record that is presented as the accepted current version.

### 12.6. Historical preservation

Historical versions are immutable.

A new version does not alter previous version metadata or content.

The MVP does not automatically delete historical versions.

## 13. Persistence and Recovery

### 13.1. Persistence boundary

The initial implementation uses:

- SQLite for artifact metadata, versions, operations, history and Outbox records.
- Controlled filesystem storage for artifact content.

The public contracts must not expose these technologies.

### 13.2. Content and metadata consistency

The implementation must account for the fact that SQLite transactions do not automatically include independent filesystem operations.

The operation lifecycle must therefore coordinate:

1. Operation registration.
2. Temporary content persistence.
3. Digest calculation and verification.
4. Final content publication.
5. Version metadata persistence.
6. Current-version update.
7. Outbox event persistence.
8. Operation completion.

The exact low-level algorithm belongs to the implementation design.

### 13.3. Recovery rules

Recovery must reconcile operation state, content and metadata.

Examples:

| Situation | Required behavior |
|---|---|
| Temporary content exists, no version persisted | Determine whether safe cleanup is possible |
| Final content exists, no version metadata | Reconcile with operation record before cleanup |
| Version metadata exists, content missing | Mark integrity/availability problem; do not report successful content retrieval |
| Version metadata and content exist, operation incomplete | Verify and reconcile the original operation |
| Operation completed, request repeated | Return original result |
| Outcome cannot be determined | Preserve `UNKNOWN` and require further recovery |

Recovery must not silently delete content that may be referenced by a valid version.

### 13.4. No cross-component transaction

ArtifactRepository does not create a distributed transaction across ProjectService, ApprovalService, WorkflowCoordinator or other components.

It validates dependencies and persists its own state.

Cross-component coordination is performed through established application services and events.

## 14. Security and Authorization

### 14.1. Central authorization

The Orchestrator remains the authority for effective operation authorization.

ArtifactRepository must not interpret the presence of an `ArtifactRequestMetadata` object as proof of authorization.

The trusted application boundary must provide the actor identity and authorization context.

### 14.2. Trusted actor identity

The internal application operation receives actor identity from the trusted platform context.

It must not trust an arbitrary `created_by` value supplied in an agent request.

The identity persisted in artifact provenance must be derived from the validated execution context.

### 14.3. Project isolation

Artifact queries and operations must be scoped to authorized projects.

An artifact identifier must not permit access to content belonging to another project.

### 14.4. Filesystem security

The content-storage implementation must:

- Use a controlled root directory.
- Prevent path traversal.
- Reject unsafe path resolution.
- Prevent symlink escapes.
- Avoid accepting arbitrary storage paths.
- Restrict read and write permissions.
- Avoid exposing physical paths in public results or errors.

### 14.5. Content handling

Content must be treated as untrusted data.

Persistence must not execute or interpret arbitrary content.

Logs and events must not contain full artifact contents or secrets.

## 15. Observability

### 15.1. Structured logging

Relevant log fields include:

- `operation_id`
- `artifact_id`
- `artifact_version`
- `project_id`
- `operation_type`
- `operation_status`
- `correlation_id`
- `causation_id`
- `duration`
- `error_code`

Logs must not contain complete content or credentials.

### 15.2. Metrics

The implementation should expose local metrics for:

- Artifact creation.
- Metadata updates.
- Version creation.
- Content retrieval.
- Storage failures.
- Integrity failures.
- Concurrency conflicts.
- Unknown operations.
- Recovery outcomes.
- Content-storage consumption.

No separate distributed monitoring infrastructure is required for the MVP.

## 16. MVP Scope

The MVP must implement:

1. Artifact identity creation.
2. Optional initial content version creation.
3. Artifact retrieval.
4. Project-scoped artifact listing.
5. Artifact metadata updates.
6. Immutable version creation.
7. Exact-version metadata retrieval.
8. Exact-version content retrieval.
9. Version history listing.
10. Content digest calculation and verification.
11. Optimistic concurrency.
12. Idempotency and operation tracking.
13. Recovery of interrupted artifact operations.
14. SQLite metadata persistence.
15. Controlled filesystem content storage.
16. Transactional Outbox integration.
17. ProjectService validation.
18. ApprovalService exact-version read compatibility.

The MVP excludes:

- Distributed object storage.
- Cloud storage providers.
- Advanced content deduplication.
- Automatic Git synchronization.
- Git branch and merge operations.
- Artifact approval state.
- General-purpose artifact dependency graphs.
- Automatic archival and retention.
- Distributed locking.
- Dynamic artifact-type plugins.
- Large-content streaming API.

## 17. Acceptance Criteria

The interface specification is ready for implementation when:

1. Every artifact has a stable identity.
2. Every persisted content version has an immutable identity.
3. Version creation never overwrites historical content.
4. Current-version changes are protected by optimistic concurrency.
5. Metadata changes are protected by optimistic concurrency.
6. Artifact and version retrieval distinguish missing records from unavailable content.
7. Content retrieval verifies integrity.
8. Artifact listing is project-scoped and paginated.
9. Mutating operations support idempotency.
10. Unknown outcomes can be reconciled without duplicate creation.
11. Event persistence is consistent with successful state changes.
12. ApprovalService can validate exact artifact versions through the defined read contract.
13. Existing `ArtifactReference` semantics remain intact.
14. No public contract exposes physical storage paths.
15. No component duplicates artifact ownership or version history.
16. Authorization remains under the established Orchestrator-controlled path.

## 18. Related Documents

- `docs/03-architecture/artifact-repository-design.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/workflow-coordinator-interface.md`

---

**End of document**