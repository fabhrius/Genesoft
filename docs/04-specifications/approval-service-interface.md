# ApprovalService Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** ApprovalService Interface Specification  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial specification proposal  
**Destination:** `docs/04-specifications/approval-service-interface.md`

---

## 1. Purpose

This document defines the public interfaces, internal contracts, data structures and operational semantics of the `ApprovalService` component.

It translates the responsibilities established in `approval-service-design.md` into implementation-oriented contracts.

The specification defines:

- Approval request and decision models.
- Approval lifecycle and status transitions.
- Public ApprovalService operations.
- Request metadata and idempotency.
- Trusted requester and decision-maker contexts.
- Approval queries and pagination.
- Internal repositories and application components.
- Artifact-version validation dependencies.
- Event contracts and publication requirements.
- Error handling, concurrency and recovery.
- Integration boundaries with the other platform components.

The initial implementation targets Python and SQLite, using the existing Event Log and Transactional Outbox infrastructure.

### 1.1 Scope

ApprovalService is the authoritative owner of approval requests and their human decisions.

It does not own:

- Artifact content or artifact version creation.
- Project lifecycle state.
- Task lifecycle state.
- Workflow progression.
- User authentication.
- Platform-wide authorization policies.

The interfaces must preserve these boundaries.

---

## 2. Design Principles

The contracts follow these principles:

1. **Explicit contracts:** Every operation has defined inputs and outputs.
2. **Single ownership:** ApprovalService is the authoritative source of approval state.
3. **Exact version binding:** Every approval request identifies one exact artifact version.
4. **Human decision integrity:** Only an authorized human decision can determine an approval outcome.
5. **Centralized authorization:** Privileged operations follow the Orchestrator-controlled authorization path.
6. **Immutable records:** Requests and confirmed decisions preserve their historical meaning.
7. **Optimistic concurrency:** Updates require the expected approval version.
8. **Idempotency:** Repeated logical operations must not create duplicate requests or decisions.
9. **Recoverability:** Uncertain operations must be inspectable and reconcilable.
10. **No inferred success:** Missing or uncertain outcomes must never be interpreted as confirmed decisions.
11. **Dependency inversion:** ApprovalService depends on abstractions rather than infrastructure implementations.
12. **Traceability:** Approval operations preserve correlation, causation and operation references.

---

## 3. Enumerations

### 3.1 ApprovalStatus

Represents the lifecycle status of an approval request.

```python
from enum import Enum


class ApprovalStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    CHANGES_REQUESTED = "CHANGES_REQUESTED"
```

Semantics:

- `PENDING`: The approval request has been created and has not received a final human decision.
- `APPROVED`: The requested artifact version was approved.
- `REJECTED`: The requested artifact version was rejected.
- `CHANGES_REQUESTED`: The human decision requires modifications before the artifact can be considered again.

The three decision statuses are terminal for an individual approval request.

A new review cycle requires a new approval request.

ApprovalService does not support reopening a decided request in the MVP.

### 3.2 ApprovalDecision

Represents the decision submitted by an authorized human.

```python
class ApprovalDecision(str, Enum):
    APPROVE = "APPROVE"
    REJECT = "REJECT"
    REQUEST_CHANGES = "REQUEST_CHANGES"
```

Mapping to resulting status:

| Decision | Resulting status |
|---|---|
| `APPROVE` | `APPROVED` |
| `REJECT` | `REJECTED` |
| `REQUEST_CHANGES` | `CHANGES_REQUESTED` |

A decision must be applied only to an approval request in `PENDING` status.

### 3.3 ApprovalOperationStatus

Represents the outcome of an ApprovalService operation.

```python
class ApprovalOperationStatus(str, Enum):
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

An operation with an unknown outcome must retain its operation identifier for reconciliation.

### 3.4 ApprovalRepositoryUpdateStatus

Defines the result of a conditional approval repository update.

```python
class ApprovalRepositoryUpdateStatus(str, Enum):
    UPDATED = "UPDATED"
    UNCHANGED = "UNCHANGED"
    NOT_FOUND = "NOT_FOUND"
    VERSION_MISMATCH = "VERSION_MISMATCH"
```

Semantics:

- `UPDATED`: The approval existed, its expected version matched and the requested change was persisted.
- `UNCHANGED`: The approval existed and already had the requested resulting state. No state change was persisted.
- `NOT_FOUND`: The approval does not exist.
- `VERSION_MISMATCH`: The approval exists, but its current version differs from the expected version.

`UNCHANGED` must not increment the approval version, update its modification timestamp or produce a state-change event.

`NOT_FOUND` and `VERSION_MISMATCH` must not modify persisted state.

The repository must determine these outcomes atomically with the conditional update.

### 3.5 ApprovalOperationType

Identifies the type of operation tracked for idempotency and recovery.

```python
class ApprovalOperationType(str, Enum):
    CREATE_REQUEST = "CREATE_REQUEST"
    RECORD_DECISION = "RECORD_DECISION"
```

The MVP does not require a general-purpose operation framework specific to ApprovalService.

---

## 4. Core Data Contracts

### 4.1 ApprovalSnapshot

Represents the authoritative persisted state of an approval request.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class ApprovalSnapshot:
    approval_id: str
    project_id: str
    artifact_id: str
    artifact_version: str
    reason: str
    summary: str
    requested_by: str
    requested_at: datetime
    status: ApprovalStatus
    decision: ApprovalDecision | None
    decided_by: str | None
    decided_at: datetime | None
    comments: str | None
    version: int
```

Field semantics:

- `approval_id`: Unique identifier of the approval request.
- `project_id`: Project to which the approval belongs.
- `artifact_id`: Identifier of the artifact under review.
- `artifact_version`: Exact version of the artifact under review.
- `reason`: Explanation of why approval is required.
- `summary`: Concise description of the material being reviewed.
- `requested_by`: Identity of the requesting platform actor or component.
- `requested_at`: Creation timestamp.
- `status`: Current authoritative approval status.
- `decision`: Final human decision, if one has been recorded.
- `decided_by`: Trusted identity of the human who made the decision.
- `decided_at`: Timestamp of the confirmed decision.
- `comments`: Comments associated with the final decision, when supplied.
- `version`: Optimistic concurrency version.

Invariants:

1. `approval_id`, `project_id`, `artifact_id` and `artifact_version` are required and non-empty.
2. `reason`, `summary` and `requested_by` are required.
3. `version` is positive.
4. `PENDING` means that `decision`, `decided_by` and `decided_at` are all `None`.
5. A decided status requires a corresponding `decision`.
6. A decided status requires a non-empty `decided_by`.
7. A decided status requires `decided_at`.
8. The decision must correspond to the status according to the mapping in section 3.2.
9. The artifact version is immutable after creation.
10. A decision must not change the project or artifact references.
11. A snapshot represents one persisted state and must not be modified after being returned.
12. A later approval request must not overwrite this request or its decision history.

The snapshot contains references to the artifact, not its content.

### 4.2 ApprovalCreationRequest

Represents a request to create an approval record.

```python
@dataclass(frozen=True)
class ApprovalCreationRequest:
    project_id: str
    artifact_id: str
    artifact_version: str
    reason: str
    summary: str
```

Invariants:

1. All fields are required and must not be empty.
2. The artifact version must be explicit.
3. The request must identify one project and one artifact version.
4. The request must not contain artifact content.
5. The request must not contain a proposed decision.
6. The request cannot assign the identity of a human decision-maker.
7. The project and artifact references must be validated before persistence.

The requesting actor is supplied separately through the trusted request context.

### 4.3 ApprovalDecisionRequest

Represents a request to record a human decision.

```python
@dataclass(frozen=True)
class ApprovalDecisionRequest:
    approval_id: str
    expected_version: int
    decision: ApprovalDecision
    comments: str | None = None
```

Invariants:

1. `approval_id` is required and non-empty.
2. `expected_version` must be positive.
3. `decision` must be one of the supported decisions.
4. `comments` may be absent.
5. The request must target an existing approval in `PENDING` status.
6. The request must not contain a decision-maker identity.
7. The request must not change the artifact or project reference.
8. A decision request must be validated against the current persisted approval version.

The identity of the human decision-maker is supplied through a separate trusted context.

### 4.4 ApprovalListQuery

Defines the criteria for listing approval requests.

```python
@dataclass(frozen=True)
class ApprovalListQuery:
    project_id: str | None = None
    artifact_id: str | None = None
    statuses: tuple[ApprovalStatus, ...] = (
        ApprovalStatus.PENDING,
    )
    requested_by: str | None = None
    limit: int = 50
    cursor: str | None = None
```

Semantics:

- `project_id`: Restricts results to one project when supplied.
- `artifact_id`: Restricts results to one artifact when supplied.
- `statuses`: Restricts results to the specified approval statuses.
- `requested_by`: Restricts results to a requesting actor when supplied.
- `limit`: Maximum number of results requested.
- `cursor`: Opaque pagination position returned by a previous query.

Invariants:

1. `limit` must be positive.
2. The implementation must enforce a configurable maximum page size.
3. `statuses` must not contain duplicate values.
4. An empty `statuses` tuple means no status filter.
5. `cursor` is opaque to callers.
6. Invalid or incompatible filters must be rejected.
7. A query must not expose approval records outside the caller's authorized scope.
8. The query does not modify approval state.

The default query returns pending approvals.

### 4.5 ApprovalListResult

Represents a page of approval records.

```python
@dataclass(frozen=True)
class ApprovalListResult:
    approvals: tuple[ApprovalSnapshot, ...]
    next_cursor: str | None
```

Invariants:

1. `approvals` is immutable.
2. Every returned approval must satisfy the query filters.
3. `next_cursor` is `None` when no further page is available.
4. When additional results exist, `next_cursor` identifies the next page.
5. Pagination must use a stable ordering.
6. The cursor must not expose internal database identifiers or implementation details.

The initial ordering is:

1. `requested_at` ascending.
2. `approval_id` ascending as a deterministic tie-breaker.

Each page is evaluated against the data available when that query is executed. Separate page requests do not imply a global database snapshot.

### 4.6 ApprovalRequestMetadata

Provides correlation and idempotency information for mutating operations.

```python
@dataclass(frozen=True)
class ApprovalRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
```

Semantics:

- `correlation_id`: Groups the operation with the wider platform interaction.
- `causation_id`: Identifies the preceding operation or event when applicable.
- `idempotency_key`: Identifies the logical request that must not be applied more than once.

Invariants:

1. `correlation_id` is required and non-empty.
2. `causation_id` is optional.
3. `idempotency_key` is required and non-empty for the mutating operations defined in this specification.
4. Metadata does not grant authorization.
5. Actor identity and authorization context are obtained through established platform execution and authorization contracts.
6. Components must propagate the received correlation identifier.
7. Reuse of an idempotency key with incompatible request content must be rejected.

The metadata is used for both approval creation and decision recording.

### 4.7 ApprovalRequesterContext

Represents the trusted identity of the actor requesting an approval.

```python
@dataclass(frozen=True)
class ApprovalRequesterContext:
    requester_id: str
```

Invariants:

1. `requester_id` is required and non-empty.
2. The identity is supplied by the authorized platform invocation path.
3. It must not be accepted as an unverified identity supplied by an agent.
4. It identifies the requester, not the decision-maker.
5. It does not independently grant authorization.

The requester may be an authorized platform component or agent operating through the Orchestrator.

### 4.8 ApprovalDecisionContext

Represents the trusted identity and authorization reference associated with a human decision.

```python
@dataclass(frozen=True)
class ApprovalDecisionContext:
    human_actor_id: str
    authorization_reference: str
```

Invariants:

1. `human_actor_id` is required and non-empty.
2. `authorization_reference` is required and non-empty.
3. The context must be created or populated by the trusted authentication and authorization boundary.
4. The context must not be constructed from an agent-generated identity claim.
5. The Orchestrator-controlled path must establish authorization before the decision reaches ApprovalService.
6. ApprovalService records the identity supplied in this context.
7. The context does not permit changing the target approval or its artifact version.
8. ApprovalService must reject a missing or structurally invalid decision context.

This context is not an authentication mechanism. It carries the result of the trusted platform path into the application-service operation.

`ExecutionContext` continues to provide technical tracing metadata. It must not be used as a substitute for `ApprovalDecisionContext`, because it does not define a human actor identity.

### 4.9 ApprovalOperationResult

Represents the result of an ApprovalService operation.

```python
@dataclass(frozen=True)
class ApprovalOperationResult:
    status: ApprovalOperationStatus
    approval: ApprovalSnapshot | None
    error: "PlatformError | None"
    operation_id: str
```

Invariants:

1. `operation_id` is required and identifies the logical operation.
2. `SUCCESS` must include the resulting approval snapshot.
3. `REJECTED` must include an appropriate `PlatformError`.
4. `FAILED` must include an appropriate `PlatformError`.
5. `UNKNOWN` must preserve the operation identifier for reconciliation.
6. `UNKNOWN` must not be interpreted as a confirmed failure or decision.
7. A successful no-op caused by an idempotent duplicate returns the established approval snapshot.
8. An operation result represents the outcome of that operation and must not be rewritten to represent a later approval update.
9. A result must not claim `SUCCESS` when the required persistence outcome has not been confirmed.

Valid combinations:

| Status | Approval | Error | Meaning |
|---|---|---|---|
| `SUCCESS` | Present | None | Operation completed; resulting approval state is known. |
| `REJECTED` | Optional | Present | Request was not accepted. |
| `FAILED` | Optional | Present | Operation failed with a known outcome. |
| `UNKNOWN` | Optional | Present or None | Final outcome cannot currently be established. |

A later decision does not modify a previously returned operation result.

### 4.10 ApprovalOperationSnapshot

Represents the persisted state of an approval operation.

```python
@dataclass(frozen=True)
class ApprovalOperationSnapshot:
    operation_id: str
    operation_type: ApprovalOperationType
    idempotency_key: str
    approval_id: str | None
    status: ApprovalOperationStatus
    created_at: datetime
    updated_at: datetime
    error_code: str | None
```

Invariants:

1. `operation_id` and `idempotency_key` are required.
2. `operation_type` identifies the logical operation.
3. `approval_id` may be absent before approval creation has been confirmed.
4. `status` represents the latest known operation outcome.
5. An uncertain operation remains identifiable for reconciliation.
6. An operation snapshot must not be used as a substitute for the authoritative approval snapshot.

---

## 5. Public ApprovalService Interface

### 5.1 Interface Definition

The primary public interface is:

```python
from typing import Protocol


class ApprovalService(Protocol):

    def create_approval(
        self,
        request: ApprovalCreationRequest,
        requester: ApprovalRequesterContext,
        metadata: ApprovalRequestMetadata
    ) -> ApprovalOperationResult:
        """Create an approval request for an exact artifact version."""
        ...

    def get_approval(
        self,
        approval_id: str
    ) -> ApprovalSnapshot | None:
        """Retrieve an approval request."""
        ...

    def list_approvals(
        self,
        query: ApprovalListQuery
    ) -> ApprovalListResult:
        """List approval requests matching the supplied filters."""
        ...

    def record_decision(
        self,
        request: ApprovalDecisionRequest,
        decision_context: ApprovalDecisionContext,
        metadata: ApprovalRequestMetadata
    ) -> ApprovalOperationResult:
        """Record an authorized human decision."""
        ...

    def get_operation(
        self,
        operation_id: str
    ) -> ApprovalOperationSnapshot | None:
        """Retrieve the persisted state of an approval operation."""
        ...

    def recover_operation(
        self,
        operation_id: str
    ) -> ApprovalOperationResult:
        """Reconcile an incomplete or uncertain approval operation."""
        ...
```

### 5.2 create_approval

`create_approval` creates a pending approval request.

The operation must:

1. Validate the creation request.
2. Validate the trusted requester context.
3. Validate the project reference.
4. Validate the artifact and exact artifact version.
5. Verify that the artifact belongs to the specified project.
6. Verify that the artifact version is available for review.
7. Resolve the idempotency identity.
8. Create the approval record in `PENDING` status.
9. Persist the operation record.
10. Persist the `APPROVAL_REQUESTED` event intent through the existing Transactional Outbox.
11. Return the confirmed approval snapshot or a controlled operation outcome.

The operation must not:

- Modify the artifact.
- Change project lifecycle state.
- Change task state.
- Make an approval decision.
- Infer that a request is unnecessary because another version was approved.

A repeated equivalent request with the same idempotency identity must return the established operation outcome.

### 5.3 get_approval

`get_approval` retrieves one approval request.

Semantics:

- Returns the authoritative snapshot when the approval exists.
- Returns `None` when the identifier does not exist.
- Does not modify approval state.
- Does not infer or calculate a decision.
- Must respect the caller's authorized access scope.

### 5.4 list_approvals

`list_approvals` retrieves approval records matching the supplied filters.

Semantics:

- Applies all supported filters.
- Uses the stable ordering defined in section 4.5.
- Enforces the maximum page size.
- Returns an opaque cursor when additional results exist.
- Does not modify approval state.
- Must not expose records outside the caller's authorized scope.

The default query returns pending approvals.

The operation must not imply that a returned approval remains pending indefinitely. Consumers must use the current authoritative snapshot when making a subsequent decision or workflow evaluation.

### 5.5 record_decision

`record_decision` records a human decision.

The operation must:

1. Validate the decision request.
2. Validate the trusted decision context.
3. Verify that the Orchestrator-controlled authorization path has established the required authorization.
4. Retrieve the target approval.
5. Verify that its status is `PENDING`.
6. Verify the expected approval version.
7. Resolve the decision idempotency identity.
8. Apply the decision-to-status mapping.
9. Record the human identity and decision timestamp.
10. Persist the updated approval and decision history.
11. Persist the corresponding domain event intent through the Transactional Outbox.
12. Return the confirmed snapshot or a controlled operation outcome.

The operation must not:

- Accept an arbitrary agent identity as the human decision-maker.
- Accept a decision for a nonexistent approval.
- Apply a decision to a previously decided request.
- Change the artifact version associated with the request.
- Modify artifact content.
- Advance the project lifecycle.
- Activate or complete tasks.
- Treat an agent recommendation as a human decision.

### 5.6 get_operation

`get_operation` retrieves the persisted state of a previously registered operation.

Semantics:

- Returns the operation snapshot when found.
- Returns `None` when the operation identifier does not exist.
- Does not modify the operation or approval state.
- Provides the information required to inspect an uncertain outcome.

### 5.7 recover_operation

`recover_operation` reconciles an incomplete or uncertain operation.

The operation must:

1. Retrieve the persisted operation record.
2. Identify the operation type.
3. Inspect the associated approval state.
4. Inspect the idempotency record.
5. Determine whether the intended state change was persisted.
6. Verify whether the required event publication intent exists.
7. Reconcile the operation without duplicating the logical effect.
8. Return the confirmed result or preserve `UNKNOWN` when the outcome cannot be established.

Recovery must not:

- Invent a decision.
- Change a confirmed decision.
- Reapply a decision blindly.
- Create a second approval request for an operation whose creation outcome remains uncertain.
- Publish a duplicate logical event outside the established event-delivery semantics.

A recovery operation must preserve the original operation identity.

---

## 6. Application-Service Dependencies

### 6.1 ProjectService

ApprovalService uses ProjectService to validate project existence and retrieve authoritative project information.

Conceptually:

```python
class ProjectService(Protocol):

    def get_project(
        self,
        project_id: str
    ) -> "ProjectSnapshot | None":
        ...
```

This is a dependency reference, not a redefinition of the complete ProjectService contract.

ApprovalService must not maintain a duplicate project model.

### 6.2 Artifact Management

ApprovalService requires an authoritative way to verify artifact references and versions.

The artifact-management interface is not redefined here. The following is the minimum conceptual dependency required by ApprovalService:

```python
@dataclass(frozen=True)
class ArtifactVersionReference:
    project_id: str
    artifact_id: str
    artifact_version: str


@dataclass(frozen=True)
class ArtifactVersionSnapshot:
    project_id: str
    artifact_id: str
    artifact_version: str
    available_for_review: bool


class ArtifactVersionReader(Protocol):

    def get_artifact_version(
        self,
        reference: ArtifactVersionReference
    ) -> ArtifactVersionSnapshot | None:
        ...
```

This abstraction defines only the information ApprovalService needs.

It does not establish that an implementation with this exact name or signature already exists in the repository.

The authoritative artifact component remains responsible for:

- Artifact identity.
- Artifact content.
- Artifact version history.
- Artifact ownership.
- Artifact availability.

ApprovalService uses the returned information to validate the request and stores the exact artifact reference.

The interface must be aligned with the definitive ArtifactRepository or artifact-management contract when that component is specified.

### 6.3 Orchestrator

The Orchestrator remains the platform's centralized authorization and coordination authority.

ApprovalService operations must be invoked through the authorized application-service path.

For decision recording:

- The Orchestrator-controlled path establishes whether the human may decide the approval.
- The trusted authentication boundary supplies the human identity.
- ApprovalService validates the business state and records the decision.
- ApprovalService does not independently implement the platform authorization policy.

The `ApprovalDecisionContext` is an internal trusted contract, not an authorization mechanism exposed to agents.

### 6.4 WorkflowCoordinator

WorkflowCoordinator may:

- Retrieve individual approval requests.
- List pending approvals.
- Evaluate approval conditions.
- React to approval-related events.
- Request creation of an approval through the authorized application-service command path.

WorkflowCoordinator must not:

- Record human decisions directly.
- Modify approval state.
- Maintain a duplicate approval repository.
- Infer approval from an agent recommendation.
- Treat an approval for another artifact version as valid.

The existing conceptual read operations in `workflow-coordinator-interface.md` must be implemented through the corresponding ApprovalService public operations.

### 6.5 WorkflowService

WorkflowService owns project lifecycle state and transition rules.

It may consult ApprovalService information to determine whether a required approval condition has been satisfied.

ApprovalService does not advance project phases or change operational status.

### 6.6 User Interface

The user interface:

- Displays approval requests.
- Presents the exact artifact version under review.
- Collects the human decision.
- Collects optional decision comments.
- Submits the decision through the authorized application-service path.

The user interface must not:

- Write directly to ApprovalRepository.
- Modify approval status locally as though the decision were persisted.
- Supply an unverified decision-maker identity.
- Reuse a previous approval decision for a new artifact version.

The interface must display the exact artifact and version identifiers clearly enough to avoid ambiguity during review.

---

## 7. Internal Component Interfaces

### 7.1 ApprovalApplicationService

The application-service entry point.

```python
class ApprovalApplicationService(Protocol):

    def create_approval(
        self,
        request: ApprovalCreationRequest,
        requester: ApprovalRequesterContext,
        metadata: ApprovalRequestMetadata
    ) -> ApprovalOperationResult:
        ...

    def record_decision(
        self,
        request: ApprovalDecisionRequest,
        decision_context: ApprovalDecisionContext,
        metadata: ApprovalRequestMetadata
    ) -> ApprovalOperationResult:
        ...
```

Responsibilities:

- Expose the public mutating operations.
- Coordinate request validation.
- Coordinate artifact and project checks.
- Manage transaction boundaries.
- Coordinate approval lifecycle transitions.
- Resolve idempotency.
- Coordinate history persistence.
- Coordinate Outbox publication intent.
- Translate internal outcomes into public operation results.

The public read operations may be implemented by this component or by a dedicated query service behind the public ApprovalService interface.

### 7.2 ApprovalValidator

Validates requests and business conditions.

```python
class ApprovalValidator(Protocol):

    def validate_creation(
        self,
        request: ApprovalCreationRequest,
        requester: ApprovalRequesterContext
    ) -> None:
        ...

    def validate_decision(
        self,
        request: ApprovalDecisionRequest,
        decision_context: ApprovalDecisionContext,
        current: ApprovalSnapshot
    ) -> None:
        ...
```

Responsibilities:

- Validate required fields.
- Validate project and artifact references.
- Validate exact artifact version availability.
- Validate requester and decision contexts.
- Validate decision type.
- Validate pending status.
- Validate expected version.
- Validate comments and configured length restrictions.

It must not make approval decisions or implement platform-wide authorization policies.

### 7.3 ApprovalLifecycleManager

Coordinates valid approval state transitions.

```python
class ApprovalLifecycleManager(Protocol):

    def create_pending(
        self,
        request: ApprovalCreationRequest,
        requester: ApprovalRequesterContext
    ) -> ApprovalSnapshot:
        ...

    def apply_decision(
        self,
        current: ApprovalSnapshot,
        request: ApprovalDecisionRequest,
        decision_context: ApprovalDecisionContext,
        decided_at: datetime
    ) -> ApprovalSnapshot:
        ...
```

Responsibilities:

- Create pending approval records.
- Apply the decision-to-status mapping.
- Enforce terminal decision states.
- Preserve the exact artifact reference.
- Record the human decision-maker.
- Preserve historical decision information.

The lifecycle manager must not independently authorize users or persist data directly.

### 7.4 ApprovalRepository

Provides persistence operations for approval records.

```python
class ApprovalRepository(Protocol):

    def create(
        self,
        approval: ApprovalSnapshot
    ) -> None:
        ...

    def get_by_id(
        self,
        approval_id: str
    ) -> ApprovalSnapshot | None:
        ...

    def list(
        self,
        query: ApprovalListQuery
    ) -> ApprovalListResult:
        ...

    def update(
        self,
        approval: ApprovalSnapshot,
        expected_version: int
    ) -> ApprovalRepositoryUpdateStatus:
        ...
```

Repository requirements:

- Enforce unique approval identifiers.
- Preserve immutable approval references.
- Support stable pagination.
- Enforce optimistic concurrency atomically.
- Preserve consistent status and decision information.
- Avoid exposing database-specific structures through the public contract.

The repository does not implement application authorization or workflow progression.

### 7.5 ApprovalHistoryRepository

Preserves the historical record of approval operations and decisions.

```python
@dataclass(frozen=True)
class ApprovalHistoryEntry:
    history_id: str
    approval_id: str
    operation_id: str
    previous_status: ApprovalStatus | None
    resulting_status: ApprovalStatus
    decision: ApprovalDecision | None
    actor_id: str
    occurred_at: datetime
    comments: str | None


class ApprovalHistoryRepository(Protocol):

    def append(
        self,
        entry: ApprovalHistoryEntry
    ) -> None:
        ...

    def list_by_approval(
        self,
        approval_id: str
    ) -> tuple[ApprovalHistoryEntry, ...]:
        ...
```

Requirements:

1. History entries are append-only.
2. A confirmed decision must have a corresponding history entry.
3. The history must identify the operation that produced the transition.
4. The decision-maker identity must be preserved.
5. History must not be rewritten to reflect subsequent operations.
6. History persistence must participate in the same logical transaction as the corresponding approval update.

The physical implementation may use a compatible persistence model within ApprovalRepository. A separate database is not required.

### 7.6 ApprovalOperationRepository

Tracks operations that require idempotency and recovery.

```python
class ApprovalOperationRepository(Protocol):

    def create(
        self,
        operation: ApprovalOperationSnapshot
    ) -> None:
        ...

    def get_by_id(
        self,
        operation_id: str
    ) -> ApprovalOperationSnapshot | None:
        ...

    def get_by_idempotency_key(
        self,
        operation_type: ApprovalOperationType,
        idempotency_key: str
    ) -> ApprovalOperationSnapshot | None:
        ...

    def update(
        self,
        operation: ApprovalOperationSnapshot,
        expected_version: int
    ) -> ApprovalRepositoryUpdateStatus:
        ...

    def find_incomplete(
        self,
        limit: int
    ) -> tuple[ApprovalOperationSnapshot, ...]:
        ...
```

The repository must:

- Prevent duplicate logical operations.
- Preserve operation identifiers.
- Support reconciliation.
- Enforce uniqueness of the applicable idempotency identity.
- Avoid treating an unknown outcome as a confirmed failure.

The exact internal persistence representation may be adjusted during implementation, provided these semantics remain intact.

### 7.7 ApprovalQueryService

A dedicated query service is optional.

If used, it is responsible for:

- Retrieving approval snapshots.
- Applying supported query filters.
- Enforcing stable pagination.
- Applying authorized access scope.
- Returning immutable results.

It must not change approval state or make decisions.

---

## 8. Request Metadata and Idempotency

### 8.1 Idempotency scope

Idempotency must distinguish different logical operations.

The identity must include at least:

- Operation type.
- Idempotency key.
- Applicable trusted caller or authorization scope.

The implementation must use a stable representation of the logical request.

Process-local memory or object identity must not be the sole mechanism.

### 8.2 Approval creation

For a given creation idempotency identity:

1. The first valid request establishes the logical operation.
2. Repeated equivalent requests return the established outcome.
3. Reuse with incompatible request content is rejected.
4. Concurrent equivalent requests must not create multiple approval records.
5. An uncertain creation outcome must be reconciled before another approval is created.

The request fingerprint must include the relevant project, artifact, exact version, reason and summary.

A new legitimate review cycle must use a new idempotency identity.

### 8.3 Decision recording

Decision idempotency must distinguish:

- A duplicate submission of the same logical decision.
- A conflicting decision.
- A decision submitted against a stale approval version.
- An operation whose outcome is unknown.

A repeated equivalent decision with the same idempotency identity must return the established operation outcome.

A conflicting decision must be rejected.

A different idempotency key does not permit a second decision on an already decided approval.

The approval's pending status and expected version remain mandatory business conditions.

### 8.4 Idempotency persistence

The following information must be persisted:

- Operation type.
- Idempotency key.
- Stable request fingerprint.
- Operation identifier.
- Associated approval identifier, when known.
- Operation outcome.
- Relevant timestamps.

The idempotency record and corresponding approval change must be persisted consistently.

For approval creation, the approval record, operation record, history entry and Outbox event intent must be committed atomically when they belong to the same transaction.

For decision recording, the approval update, decision history, operation outcome and Outbox event intent must be committed atomically.

### 8.5 Retention

Idempotency records must be retained for a period sufficient to prevent unsafe duplicate operations.

The retention policy must not delete records for operations whose outcomes remain uncertain.

The MVP does not require a configurable distributed idempotency service.

---

## 9. Concurrency and State Transitions

### 9.1 Optimistic concurrency

Every approval snapshot has a positive version.

Creation establishes the initial version as `1`.

A successful state-changing decision increments the version by one.

`record_decision` must include `expected_version`.

The repository must compare the expected version and apply the update atomically.

### 9.2 Version mismatch

When the repository reports `VERSION_MISMATCH`:

1. The operation must not overwrite the newer approval state.
2. ApprovalService must retrieve the current snapshot.
3. It must determine whether the original request remains applicable.
4. It must return a controlled concurrency error or reconcile an already established idempotent operation.
5. It must not silently apply the decision to the newer version.

### 9.3 Concurrent decisions

Only one decision may successfully transition an approval from `PENDING` to a terminal status.

If two different decisions are submitted concurrently:

- At most one may be persisted.
- The other must be rejected or reported as a version conflict.
- The losing operation must not modify the confirmed decision.
- The history must contain only the confirmed transition.

### 9.4 No-op updates

The MVP does not expose a general approval update operation.

A repeated equivalent decision is handled through idempotency, not by applying a second state transition.

A decision request with a different operation identity against an already decided approval is rejected, even when it proposes the same decision.

### 9.5 State-transition matrix

| Current status | Requested operation | Result |
|---|---|---|
| Not existing | Create | `PENDING` |
| `PENDING` | `APPROVE` | `APPROVED` |
| `PENDING` | `REJECT` | `REJECTED` |
| `PENDING` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` |
| `APPROVED` | Any new decision | Rejected |
| `REJECTED` | Any new decision | Rejected |
| `CHANGES_REQUESTED` | Any new decision | Rejected |

A new review cycle requires a new approval request, even if the artifact identifier remains the same.

---

## 10. Artifact Version Integrity

### 10.1 Creation validation

Before creating an approval request, ApprovalService must verify:

1. The project exists.
2. The artifact exists.
3. The artifact belongs to the specified project.
4. The exact artifact version exists.
5. The version is available for review.

The artifact-management component remains authoritative for these facts.

### 10.2 Immutable reference

The following fields are immutable after approval creation:

- `project_id`
- `artifact_id`
- `artifact_version`

A decision cannot change the version under review.

### 10.3 New artifact versions

A new artifact version does not inherit an earlier approval.

For example:

- Approval of artifact version `3` applies only to version `3`.
- Version `4` requires a new approval request when human approval is required.
- A decision for version `3` must not be interpreted as a decision for version `4`.

ApprovalService must not automatically update an existing request when the artifact changes.

### 10.4 Artifact availability after creation

ApprovalService preserves the exact reference even if the artifact later becomes unavailable.

The historical approval record must remain queryable.

A later inability to retrieve artifact content does not erase a previously confirmed decision.

Consumers must distinguish between:

- The historical fact that a decision was recorded.
- The current availability of the referenced artifact.

---

## 11. Trusted Identity and Authorization

### 11.1 Requester identity

The requester identity is supplied through `ApprovalRequesterContext`.

It identifies the actor or component that initiated the approval request.

The identity must originate from the trusted platform execution path.

It must not be inferred from arbitrary agent-generated text.

### 11.2 Decision-maker identity

The decision-maker identity is supplied through `ApprovalDecisionContext`.

It must originate from the trusted authentication and authorization boundary.

ApprovalService records the supplied identity but does not authenticate the user.

### 11.3 Authorization responsibility

The Orchestrator remains responsible for determining whether the operation is authorized.

ApprovalService remains responsible for validating the approval's business state.

These are separate responsibilities:

- Authorization determines whether the actor may perform the operation.
- ApprovalService determines whether the requested operation is valid for the current approval state.

### 11.4 Agent restrictions

Agents and the Director may:

- Recommend approval.
- Recommend rejection.
- Request changes.
- Explain the reasons for a recommendation.
- Prepare material for human review.

They may not:

- Record a human decision.
- Supply or impersonate the human decision-maker.
- Modify the trusted decision context.
- Bypass the authorized command path.
- Convert a recommendation into an approval decision.

### 11.5 Defense in depth

ApprovalService must reject:

- Missing requester context when required.
- Missing decision context.
- Empty or malformed trusted identities.
- Decisions for nonexistent approvals.
- Decisions for approvals that are no longer pending.
- Decisions using stale versions.
- Invalid decision values.

These checks protect component integrity without duplicating the Orchestrator's authorization policies.

---

## 12. Event Contracts

ApprovalService publishes domain events through the existing EventPublisher, Event Log and Transactional Outbox infrastructure.

It must not introduce a separate event broker or event-consumer tracking system.

### 12.1 ApprovalEvent

The conceptual event contract is:

```python
@dataclass(frozen=True)
class ApprovalEvent:
    event_id: str
    event_type: str
    approval_id: str
    project_id: str
    artifact_id: str
    artifact_version: str
    operation_id: str
    correlation_id: str
    causation_id: str | None
    occurred_at: datetime
    actor_id: str
    resulting_status: ApprovalStatus
```

Invariants:

1. `event_id` uniquely identifies the event.
2. `event_type` belongs to the approval event catalogue.
3. The event identifies the exact approval and artifact version.
4. `operation_id` identifies the operation that produced the event.
5. `correlation_id` is propagated from the originating operation.
6. `causation_id` identifies the immediate causal operation or event when applicable.
7. `actor_id` identifies the requester or human decision-maker according to the event type.
8. `resulting_status` identifies the confirmed resulting approval status.
9. Event payloads must not contain unnecessary artifact content or sensitive information.

This is a conceptual domain-event contract. The final envelope and common event metadata remain owned by the platform event infrastructure.

### 12.2 Event catalogue

The initial events are:

| Event | Meaning |
|---|---|
| `APPROVAL_REQUESTED` | A new approval request was persisted. |
| `APPROVAL_APPROVED` | A human approved the requested artifact version. |
| `APPROVAL_REJECTED` | A human rejected the requested artifact version. |
| `APPROVAL_CHANGES_REQUESTED` | A human requested changes to the artifact. |

Each decision event must identify the confirmed human decision-maker.

### 12.3 Event publication consistency

The approval operation and event publication intent must be persisted consistently.

For approval creation, the creation transaction includes the `APPROVAL_REQUESTED` event intent.

For decision recording, the decision transaction includes the corresponding decision event intent.

Event delivery may occur more than once.

Consumers must use the existing event identity and idempotent-consumer mechanisms.

### 12.4 WorkflowCoordinator integration

WorkflowCoordinator is a relevant consumer of approval events.

When it receives an approval event, it may request reevaluation of the affected project.

The event is a trigger for reevaluation, not a replacement for the authoritative ApprovalService state.

WorkflowCoordinator must retrieve current approval information before relying on it for a subsequent workflow action.

---

## 13. Error Handling

### 13.1 Error contract

ApprovalService uses the existing platform-wide `PlatformError` contract.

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

ApprovalService must not introduce an incompatible error structure.

Error codes must be registered in the platform error catalogue.

### 13.2 Error codes

The initial ApprovalService error catalogue should include:

| Error code | Meaning |
|---|---|
| `APPROVAL_INVALID_REQUEST` | The request structure or required fields are invalid. |
| `APPROVAL_PROJECT_NOT_FOUND` | The referenced project does not exist. |
| `APPROVAL_ARTIFACT_NOT_FOUND` | The referenced artifact does not exist. |
| `APPROVAL_ARTIFACT_VERSION_NOT_FOUND` | The exact artifact version does not exist. |
| `APPROVAL_ARTIFACT_PROJECT_MISMATCH` | The artifact does not belong to the specified project. |
| `APPROVAL_ARTIFACT_NOT_AVAILABLE` | The artifact version is not available for review. |
| `APPROVAL_NOT_FOUND` | The approval identifier does not exist. |
| `APPROVAL_NOT_PENDING` | The approval has already received a decision. |
| `APPROVAL_INVALID_DECISION` | The requested decision is not supported. |
| `APPROVAL_DECISION_CONTEXT_MISSING` | The trusted decision context is missing or invalid. |
| `APPROVAL_UNAUTHORIZED_OPERATION` | The authorized platform path rejected the operation. |
| `APPROVAL_VERSION_MISMATCH` | The approval version changed before the update. |
| `APPROVAL_DUPLICATE_OPERATION` | An idempotency key was reused with incompatible request content. |
| `APPROVAL_OPERATION_OUTCOME_UNKNOWN` | The final operation outcome cannot currently be established. |
| `APPROVAL_RECOVERY_REQUIRED` | The operation requires reconciliation before continuing. |
| `APPROVAL_DEPENDENCY_UNAVAILABLE` | A required application dependency is unavailable. |
| `APPROVAL_PERSISTENCE_FAILURE` | A known persistence failure occurred. |
| `APPROVAL_INTERNAL_ERROR` | An unexpected internal error occurred. |

These codes are proposals for registration in the platform-wide catalogue. They do not establish a separate error catalogue owned exclusively by ApprovalService.

### 13.3 Error semantics

A version conflict must be distinguishable from an approval that has already received a decision.

An unknown operation outcome must be distinguishable from a confirmed rejection or failure.

A technical timeout must not be interpreted as proof that the decision was not persisted.

### 13.4 Retry semantics

`retryable=True` means a retry may be technically possible.

It does not authorize automatic retry.

Before repeating a mutating operation, ApprovalService must establish that repeating it is safe through idempotency and operation reconciliation.

Unknown outcomes must not be blindly retried.

### 13.5 Sensitive information

Errors and diagnostic details must not expose:

- Credentials.
- Secrets.
- Internal database structures.
- Sensitive authorization information.
- Unnecessary artifact content.
- Confidential user information.

---

## 14. Persistence and Transaction Boundaries

### 14.1 Persistence model

ApprovalService must persist:

- Approval request data.
- Exact artifact references.
- Requester identity.
- Request timestamp.
- Approval status.
- Human decision.
- Decision-maker identity.
- Decision timestamp.
- Comments.
- Approval version.
- Operation metadata.
- Idempotency information.
- Historical transitions.

The initial implementation uses the platform's existing SQLite persistence strategy.

### 14.2 Creation transaction

The logical creation transaction includes:

1. Approval record creation.
2. Operation record creation or update.
3. Idempotency record persistence.
4. Initial history entry.
5. Transactional Outbox event intent.

The operation must not report `SUCCESS` unless the required transaction is confirmed.

### 14.3 Decision transaction

The logical decision transaction includes:

1. Conditional approval update.
2. Decision-maker identity and timestamp.
3. Decision history entry.
4. Operation outcome update.
5. Transactional Outbox event intent.

These changes must be atomic within the persistence boundary.

A decision must not become visible as successfully recorded if the required history or Outbox intent was not persisted.

### 14.4 Historical preservation

The history must preserve the original request and its final decision.

A later approval request must not modify an earlier approval record.

A later artifact version must not modify the artifact version associated with an earlier request.

### 14.5 No distributed transaction

ApprovalService must not introduce a distributed transaction across ProjectService, artifact management, WorkflowService or WorkflowCoordinator.

Reference validation occurs before the local approval transaction.

If a dependency becomes unavailable or a required reference cannot be validated, the approval creation request must not be accepted.

The local transaction remains responsible for consistent approval persistence and event publication intent.

---

## 15. Recovery

### 15.1 Recovery objectives

Recovery must establish the outcome of incomplete approval operations without inventing decisions or duplicating logical effects.

### 15.2 Incomplete operations

The implementation must be able to identify operations that:

- Were started but not confirmed.
- Have an unknown outcome.
- Have an incomplete event-publication state.
- Were interrupted during application shutdown or restart.

### 15.3 Reconciliation rules

For approval creation:

- If the approval and operation records exist consistently, recovery confirms the creation outcome.
- If the operation exists but the approval cannot be established, recovery must inspect the transaction and persistence state.
- It must not create a second approval blindly.

For decision recording:

- If the approval contains the requested decision and the corresponding operation/history records are consistent, recovery confirms the decision.
- If the approval remains pending and there is reliable evidence that no decision was committed, the operation may be safely resolved according to the persisted operation state.
- If the state is inconsistent or cannot be established, recovery preserves `UNKNOWN` and requests intervention where necessary.

For event publication:

- The existing Transactional Outbox mechanism is responsible for delivering persisted event intents.
- ApprovalService must not create a second logical event merely because delivery was delayed.

### 15.4 Recovery safety

Recovery must preserve:

- The original operation identifier.
- The original idempotency identity.
- The exact approval and artifact references.
- Any confirmed human decision.
- Historical operation information.

A confirmed decision must never be overwritten by recovery.

---

## 16. Observability

### 16.1 Structured logging

Relevant fields include:

- `approval_id`
- `project_id`
- `artifact_id`
- `artifact_version`
- `operation_id`
- `operation_type`
- `correlation_id`
- `causation_id`
- `requester_id`
- `human_actor_id`, where appropriate
- Previous status.
- Resulting status.
- Error code.
- Timestamp.

Logs must not contain credentials, secrets or unnecessary artifact content.

### 16.2 Metrics

Initial metrics may include:

- Approval requests created.
- Pending approvals.
- Approvals approved.
- Approvals rejected.
- Change requests recorded.
- Time spent waiting for human decisions.
- Duplicate operations detected.
- Conflicting decisions rejected.
- Optimistic concurrency conflicts.
- Unknown operation outcomes.
- Recovery operations.
- Artifact-validation failures.
- Dependency failures.

The MVP uses the platform's existing local metrics and diagnostic mechanisms.

External monitoring infrastructure is not required.

### 16.3 Traceability

Every mutating operation must preserve enough information to reconstruct:

1. Why the approval was requested.
2. Which exact artifact version was submitted.
3. Which actor or component requested the approval.
4. Which human made the final decision.
5. Which operation recorded the decision.
6. Which event was produced.
7. Whether recovery or intervention was necessary.

---

## 17. Configuration

ApprovalService uses the platform's existing configuration system.

Potential configuration parameters include:

- Maximum page size.
- Maximum summary length.
- Maximum reason length.
- Maximum comments length.
- Operation recovery batch size.
- Relevant persistence and transaction settings.

Configuration must be validated during platform initialization.

ApprovalService must not define independent environment or secret-management mechanisms.

The MVP does not automatically expire pending approvals.

---

## 18. Security and Data Integrity

The implementation must enforce the following rules:

1. All mutating operations follow the Orchestrator-controlled authorization path.
2. Requester identity comes from trusted platform context.
3. Decision-maker identity comes from trusted human authentication context.
4. Agents cannot impersonate human decision-makers.
5. Approval records cannot be modified directly by the user interface.
6. Artifact references must be validated against authoritative artifact information.
7. Decisions apply only to the exact artifact version requested.
8. Approval snapshots and history are immutable after being returned or persisted.
9. Concurrent decisions cannot silently overwrite one another.
10. Idempotency keys cannot be reused with incompatible request content.
11. Unknown outcomes cannot be interpreted as successful decisions.
12. ApprovalService must not expose unauthorized approval records.
13. Event payloads must not grant permissions or override platform policies.
14. Historical decisions must remain traceable.

---

## 19. Testing Requirements

The detailed strategy will be defined in:

`docs/05-quality/approval-service-test-strategy.md`

At interface level, tests must cover:

- Creation request validation.
- Requester context validation.
- Project existence validation.
- Artifact existence and ownership validation.
- Exact artifact version validation.
- Approval creation.
- Approval retrieval.
- Filtered approval listing.
- Stable pagination.
- Decision context validation.
- Decision-to-status mapping.
- Rejection of decisions for non-pending approvals.
- Optimistic concurrency.
- Concurrent decision attempts.
- Idempotent approval creation.
- Idempotent decision recording.
- Conflicting idempotency-key reuse.
- Immutable artifact references.
- Immutable confirmed decisions.
- History persistence.
- Event publication through the Outbox.
- Unknown operation reconciliation.
- Recovery after interruption.
- Authorization boundary enforcement.
- Integration with ProjectService.
- Integration with artifact management.
- Integration with Orchestrator.
- Integration with WorkflowCoordinator.
- Integration with WorkflowService.

Tests must verify that ApprovalService does not implement responsibilities belonging to other components.

---

## 20. MVP Scope

The initial implementation must support:

- Approval request creation.
- Approval retrieval.
- Filtered approval listing.
- Pending approval listing.
- Human decision recording.
- `APPROVE`, `REJECT` and `REQUEST_CHANGES`.
- Exact artifact-version binding.
- Trusted requester context.
- Trusted human decision context.
- Decision history.
- Optimistic concurrency.
- Idempotent creation and decision operations.
- SQLite persistence.
- Existing Transactional Outbox integration.
- Approval-related domain events.
- Structured logs and local metrics.
- Operation inspection and recovery.
- Integration with the Orchestrator authorization path.
- Integration with WorkflowCoordinator.
- Integration with ProjectService and the artifact-management abstraction.

The MVP does not require:

- Multiple simultaneous approvers.
- Approval quorum policies.
- Approval delegation.
- Approval escalation.
- Automatic approval expiration.
- Scheduled reminders.
- External approval providers.
- Digital signatures.
- Advanced electronic-signature compliance.
- Multi-tenant approval administration.
- Approval templates.
- Configurable approval chains.
- Dynamic approval workflows.
- Independent approval user management.
- A separate distributed event infrastructure.

These capabilities may be considered in future versions.

---

## 21. Architectural Invariants

The following invariants must always hold:

1. Every approval request identifies exactly one project, artifact and artifact version.
2. An approval decision applies only to the artifact version identified by its request.
3. A later artifact version does not inherit an earlier approval.
4. ApprovalService is the authoritative owner of approval requests and decisions.
5. Only an authorized human decision can produce a final approval decision.
6. Agent and Director recommendations are not approval decisions.
7. Requester identity and decision-maker identity are distinct.
8. Human identity comes from the trusted authentication and authorization path.
9. ApprovalService does not authenticate users or duplicate platform authorization policies.
10. Privileged operations follow the Orchestrator-controlled path.
11. ApprovalService does not own artifact content.
12. ApprovalService does not own project lifecycle state.
13. ApprovalService does not advance workflow phases.
14. ApprovalService does not activate, complete or cancel tasks.
15. Confirmed decisions are immutable.
16. Concurrent decisions cannot silently overwrite one another.
17. Duplicate operations cannot create duplicate logical decisions.
18. Unknown outcomes must be reconciled before retry.
19. Approval history must remain traceable.
20. Approval events use the existing Event Log and Transactional Outbox infrastructure.
21. WorkflowCoordinator consults authoritative approval information.
22. WorkflowService remains responsible for lifecycle transition validation.
23. A new review cycle requires a new approval request.
24. No component may infer approval from silence, absence of rejection or an agent recommendation.

---

## 22. Open Points for Implementation

The following details must be resolved when implementing the component or when the corresponding platform contracts become available:

1. The definitive artifact-management interface and its exact method signatures.
2. The platform's final trusted authentication context and how it is propagated to `ApprovalDecisionContext`.
3. The platform-wide error catalogue registration for the proposed ApprovalService error codes.
4. The exact common event envelope used by the Event Log.
5. The definitive persistence representation for approval history and operation records.
6. The stable idempotency fingerprint algorithm.
7. The authorized query-scope mechanism for approval retrieval and listing.
8. The precise recovery policy for inconsistent or partially persisted operation records.

These implementation details must not change the ownership and authorization boundaries established by this specification.

---

**End of document**