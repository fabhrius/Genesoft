# WorkflowService — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** WorkflowService Interface Specification  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-interface.md`

---

## 1. Purpose

This document defines the public interfaces, internal contracts, data structures, operation semantics, persistence interfaces, and error handling requirements of the `WorkflowService` component.

It translates the responsibilities established in:

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/03-architecture/project-service-design.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/03-architecture/task-service-design.md`
- `docs/04-specifications/task-service-interface.md`

into implementation-oriented contracts.

WorkflowService is the authoritative application service for project lifecycle state.

It owns:

- Project lifecycle phase.
- Project operational status.
- Lifecycle initialization.
- Lifecycle transition validation.
- Phase-specific prerequisite evaluation.
- Cross-dimensional lifecycle invariants.
- Lifecycle versioning.
- Lifecycle history.
- Lifecycle operation records.
- Lifecycle domain events.

The specification establishes:

1. Public WorkflowService operations.
2. Lifecycle enumerations and state snapshots.
3. Initialization contracts.
4. Transition request and result contracts.
5. Transition evaluation contracts.
6. Prerequisite evidence contracts.
7. Lifecycle history contracts.
8. Operation identity and idempotency.
9. Repository interfaces.
10. Dependencies on other application components.
11. Event integration.
12. Recovery and consistency requirements.
13. Error definitions.
14. Testing and architectural constraints.

The specification is intended for an initial Python implementation using SQLite, while preserving the platform's dependency inversion and component ownership principles.

## 2. Design Principles

The contracts follow these principles:

1. **Single ownership:** WorkflowService is the sole authoritative owner of project lifecycle state.
2. **Explicit contracts:** Every public operation has defined inputs, outputs, and semantics.
3. **Immutability:** Public contract objects are immutable.
4. **Independent dimensions:** Project phase and operational status are represented independently.
5. **Business-rule ownership:** Lifecycle transition policies belong to WorkflowService.
6. **No duplicated authority:** Other components must not maintain competing lifecycle state or transition rules.
7. **Authorization separation:** The Orchestrator remains responsible for effective authorization.
8. **Optimistic concurrency:** Lifecycle updates require an expected lifecycle version.
9. **Idempotency:** Side-effecting operations support safe duplicate-request handling.
10. **Traceability:** Operations preserve project, actor, correlation, causation, and operation references.
11. **Explicit outcomes:** Success, rejection, known failure, and uncertain outcome are distinguishable.
12. **No implicit success:** Missing or uncertain evidence is never treated as satisfaction of a prerequisite.
13. **Transactional consistency:** Lifecycle state, history, operation records, and publication intent are persisted consistently.
14. **Recoverability:** Incomplete operations remain inspectable after restart.
15. **Dependency inversion:** Application contracts do not expose infrastructure-specific details.
16. **No global transaction:** Cross-component operations do not assume a distributed transaction.
17. **Contract evolution:** Incompatible public contract changes require a new contract version.

## 3. Contract Conventions

### 3.1 Language and Types

The examples use Python 3.11+ type annotations.

Contracts are conceptual Python interfaces and data structures.

The implementation may use a validation library or equivalent structures, provided that the documented semantics and invariants are preserved.

### 3.2 Immutability

Public data contracts use frozen dataclasses.

Collections must use immutable representations where appropriate:

- `tuple` instead of mutable lists.
- Immutable mappings or defensive copies instead of exposed mutable dictionaries.
- Immutable enumerations for controlled values.

A frozen dataclass containing a mutable dictionary is not sufficient to guarantee immutability.

### 3.3 Identifiers

Identifiers are opaque strings unless a more specific type is established by an existing platform contract.

Relevant identifiers include:

- `project_id`
- `operation_id`
- `idempotency_key`
- `actor_id`
- `correlation_id`
- `causation_id`
- `event_id`
- `history_record_id`

Identifiers must not be generated independently by multiple components for the same logical operation.

The component responsible for initiating an operation establishes its operation identity and propagates it through the authorized application path.

### 3.4 Timestamps

Timestamps use timezone-aware UTC `datetime` values.

Naive timestamps must be rejected at contract boundaries.

### 3.5 Optional Values

`None` must represent explicitly absent information.

It must not be used to represent an unknown or unavailable outcome when that distinction is important.

Unknown, unavailable, and unsatisfied conditions must have explicit representations.

### 3.6 Error Representation

Errors must use the established platform error contract.

The examples use a conceptual `PlatformError` reference where appropriate.

WorkflowService-specific error codes are defined in section 18.

### 3.7 Authorization Context

Public business requests must not establish their own authorization by supplying arbitrary actor information.

The authenticated actor and authorization context are supplied through trusted application execution context.

The exact shared platform context type must be reused where already defined.

This specification does not introduce a competing authorization contract.

## 4. Enumerations

### 4.1 ProjectPhase

Represents the project's authoritative development lifecycle phase.

```python
from enum import Enum


class ProjectPhase(str, Enum):
    INITIATION = "INITIATION"
    REQUIREMENTS = "REQUIREMENTS"
    ARCHITECTURE = "ARCHITECTURE"
    IMPLEMENTATION = "IMPLEMENTATION"
    VALIDATION = "VALIDATION"
    DELIVERY = "DELIVERY"
```

These values correspond to the established project lifecycle.

The enumeration defines supported values, not the permitted transition graph.

### 4.2 ProjectOperationalStatus

Represents the project's authoritative operational condition.

```python
class ProjectOperationalStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    BLOCKED = "BLOCKED"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
```

These values correspond to the established operational statuses.

The enumeration does not imply that every status can transition to every other status.

### 4.3 LifecycleDimension

Identifies which lifecycle dimension is being evaluated or changed.

```python
class LifecycleDimension(str, Enum):
    PHASE = "PHASE"
    OPERATIONAL_STATUS = "OPERATIONAL_STATUS"
```

The two dimensions have independent transition policies.

### 4.4 LifecycleOperationStatus

Represents the outcome of a lifecycle operation.

```python
class LifecycleOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

| Status | Meaning |
|---|---|
| SUCCESS | The operation completed and its outcome is known. |
| REJECTED | The request was not accepted because of a business, contract, concurrency, or authorization-context validation condition. |
| FAILED | The operation failed with a known outcome. |
| UNKNOWN | The final outcome cannot currently be established. |

`UNKNOWN` must never be interpreted as failure.

A technical timeout does not establish that a persistence operation was rolled back.

### 4.5 LifecycleEvaluationStatus

Represents the result of evaluating a proposed transition without applying it.

```python
class LifecycleEvaluationStatus(str, Enum):
    PERMITTED = "PERMITTED"
    NOT_PERMITTED = "NOT_PERMITTED"
    PREREQUISITE_UNSATISFIED = "PREREQUISITE_UNSATISFIED"
    PREREQUISITE_UNAVAILABLE = "PREREQUISITE_UNAVAILABLE"
    STATE_INCONSISTENT = "STATE_INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

The evaluation result is informational.

It does not reserve the current state or authorize a later transition.

### 4.6 PrerequisiteStatus

Represents the outcome of evaluating one prerequisite.

```python
class PrerequisiteStatus(str, Enum):
    SATISFIED = "SATISFIED"
    NOT_SATISFIED = "NOT_SATISFIED"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

### 4.7 LifecycleOperationState

Represents the persisted processing state of an operation.

```python
class LifecycleOperationState(str, Enum):
    RECEIVED = "RECEIVED"
    VALIDATING = "VALIDATING"
    APPLYING = "APPLYING"
    COMPLETED = "COMPLETED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

This enumeration is internal operation tracking.

It is not a replacement for the public operation result.

### 4.8 LifecycleHistoryRecordType

```python
class LifecycleHistoryRecordType(str, Enum):
    INITIALIZED = "INITIALIZED"
    PHASE_CHANGED = "PHASE_CHANGED"
    STATUS_CHANGED = "STATUS_CHANGED"
    CONTROLLED_CORRECTION = "CONTROLLED_CORRECTION"
```

History record types identify effective lifecycle changes.

A rejected request does not create a successful transition history record.

Operational diagnostics may separately record rejected requests where required.

## 5. Core Data Contracts

### 5.1 WorkflowStateSnapshot

Represents the authoritative current lifecycle state of a project.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class WorkflowStateSnapshot:
    project_id: str

    current_phase: ProjectPhase
    operational_status: ProjectOperationalStatus

    version: int

    created_at: datetime
    updated_at: datetime
```

Invariants:

1. `project_id` is non-empty.
2. `version` is a positive integer.
3. `created_at` and `updated_at` are timezone-aware UTC timestamps.
4. `updated_at` must not precede `created_at`.
5. The phase and operational status must be valid enumeration values.
6. The combination must satisfy the lifecycle invariants applicable to the persisted state.

The snapshot deliberately excludes:

- Project name and description.
- Project administrative version.
- Task state.
- Approval state.
- Artifact state.
- Agent invocation state.
- Technical execution state.
- Platform lifecycle state.

Those values belong to their respective authoritative components.

### 5.2 WorkflowStateReference

A compact reference to a particular lifecycle state.

```python
@dataclass(frozen=True)
class WorkflowStateReference:
    project_id: str
    version: int
```

Used for causal references and operation tracking.

It does not replace the complete state snapshot.

### 5.3 LifecycleValue

A typed representation of a lifecycle value.

```python
from typing import TypeAlias

LifecycleValue: TypeAlias = (
    ProjectPhase | ProjectOperationalStatus
)
```

The dimension determines which enumeration is valid.

A PHASE operation must use a `ProjectPhase`.

An OPERATIONAL_STATUS operation must use a `ProjectOperationalStatus`.

The implementation must validate this relationship explicitly.

### 5.4 LifecycleTransition

Represents the effective change between two lifecycle values.

```python
@dataclass(frozen=True)
class LifecycleTransition:
    dimension: LifecycleDimension

    previous_value: LifecycleValue
    new_value: LifecycleValue
```

Invariants:

- Both values must belong to the enumeration associated with `dimension`.
- Previous and new values must differ.
- A no-op is not represented as an effective transition.

## 6. Trusted Operation Context

### 6.1 Purpose

Lifecycle operations require trusted information about their execution context.

The context must be supplied through the authorized application path.

It must not be constructed from arbitrary agent-provided identity fields.


### 6.2 Separation of Request Metadata and Trusted Context

WorkflowService operations use two distinct information sources.

**A. Request metadata**

The request carries operation-specific information required to identify and process the requested operation.

Depending on the operation, this includes:

- `operation_id`
- `correlation_id`
- `causation_id`
- `expected_version`
- `idempotency_key`

These values belong to the operation request or its associated operation record.

They are not authorization credentials.

**B. Trusted execution context**

The `TrustedExecutionContext` is supplied by the trusted platform boundary.

It carries authenticated actor identity and effective authorization information established by the Orchestrator and the platform's trusted execution infrastructure.

It may also carry shared tracing information according to the established platform contract.

WorkflowService must not construct or trust this context from arbitrary request fields.

The `TrustedExecutionContext` is not a replacement for operation-specific request metadata.

The two structures have different responsibilities and must not duplicate the same fields merely to make them available through multiple access paths.

### 6.3 Operation Metadata Requirements

For state-changing operations:

- `operation_id` is mandatory.
- `correlation_id` is mandatory.
- `expected_version` is mandatory for ordinary lifecycle transitions.
- `idempotency_key` is required where the operation contract defines idempotency-key handling.
- `causation_id` is optional when there is no preceding operation or event.

Initialization has its own concurrency semantics and does not require an existing lifecycle version.

For non-mutating transition evaluation, `expected_version` identifies the lifecycle snapshot being evaluated.

The request contract is the authoritative source for these operation-specific values.

### 6.4 Request and Trusted Context Validation

WorkflowService must validate request metadata, including:

- Missing operation identity where required.
- Invalid correlation identity.
- Invalid expected version.
- Malformed idempotency key.
- Missing or invalid required request fields.

It must also validate that a trusted execution context has been supplied where the operation requires one.

The trusted execution context must originate from the established platform boundary.

WorkflowService must not accept actor identity, authorization decisions, or equivalent security claims merely because they appear in a request payload.

A supplied operation identity does not grant authorization.

A valid request does not establish that the requesting actor is authorized.


## 7. Initialization Contracts

### 7.1 LifecycleInitializationRequest

Initializes lifecycle state for an existing project.

```python
@dataclass(frozen=True)
class LifecycleInitializationRequest:
    project_id: str
    operation_id: str

    correlation_id: str
    causation_id: str | None = None

    idempotency_key: str | None = None
```

The request deliberately does not allow the caller to choose arbitrary initial phase and status values.

Initial values must be established through the approved lifecycle initialization policy.

This prevents WorkflowCoordinator or an agent from creating an invalid initial lifecycle state.

### 7.2 LifecycleInitializationPolicy

Defines the initial lifecycle values and their initialization conditions.

```python
@dataclass(frozen=True)
class LifecycleInitializationDecision:
    initial_phase: ProjectPhase
    initial_status: ProjectOperationalStatus

    policy_version: str
```

```python
class LifecycleInitializationPolicy(Protocol):

    def evaluate_initialization(
        self,
        project_id: str,
        context: "TrustedExecutionContext"
    ) -> LifecycleInitializationDecision:
        ...
```

The policy must not persist state.

The initial values and policy version must be explicitly approved before implementation.

This specification does not silently establish the initial phase or status.

### 7.3 LifecycleInitializationResult

```python
@dataclass(frozen=True)
class LifecycleInitializationResult:
    status: LifecycleOperationStatus

    operation_id: str

    workflow_state: WorkflowStateSnapshot | None

    error: PlatformError | None
```

Result semantics:

- SUCCESS: initial state is committed and available.
- REJECTED: initialization was not accepted.
- FAILED: initialization failed with a known non-committed outcome.
- UNKNOWN: initialization outcome cannot currently be established.

A duplicate initialization request must not create a second initial state or duplicate history record.

### 7.4 Initialization Invariants

Initialization must:

1. Verify that the project exists through the established project-query boundary.
2. Reject duplicate initialization.
3. Resolve initial values through the approved initialization policy.
4. Validate the initial state combination.
5. Create lifecycle state at version 1.
6. Create an immutable INITIALIZED history record.
7. Persist the operation identity.
8. Persist event publication intent through the common EventPublisher infrastructure.
9. Commit the operation consistently.

Project creation itself remains owned by ProjectService.

WorkflowService must not create project records.

Before initialization proceeds, WorkflowService must call the read-only `ProjectExistenceQueryPort`.

The result must be interpreted as follows:

**EXISTS**

Initialization may continue to lifecycle policy validation and the remaining initialization checks.

**NOT_FOUND**

Initialization must be rejected with `PROJECT_NOT_FOUND`.

No lifecycle state, initialization history, or successful initialization event may be created.

**UNAVAILABLE**

Initialization must not proceed.

WorkflowService must return or propagate a structured dependency failure according to the established service error convention.

It must not classify the project as nonexistent.

**INCONSISTENT**

Initialization must not proceed.

WorkflowService must report the inconsistency and preserve sufficient diagnostic information for investigation.

It must not create lifecycle state based on an indeterminate project identity.

An unavailable dependency must never be translated into a confirmed negative project-existence result.

### 7.5 WorkflowService Initialization Operation

```python
class WorkflowService(Protocol):

    def initialize_workflow(
        self,
        request: LifecycleInitializationRequest,
        context: "TrustedExecutionContext"
    ) -> LifecycleInitializationResult:
        ...
```

The operation must be idempotent according to its defined operation identity.

If the project already has initialized lifecycle state, the operation must return a controlled duplicate or existing-state outcome without creating another initial state.

## 8. Lifecycle Retrieval Contracts

### 8.1 GetWorkflowStateRequest

```python
@dataclass(frozen=True)
class GetWorkflowStateRequest:
    project_id: str
```

### 8.2 WorkflowStateQueryResult

```python
@dataclass(frozen=True)
class WorkflowStateQueryResult:
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None
```

Semantics:

- A known initialized project returns its snapshot.
- A project without initialized lifecycle state returns an explicit lifecycle-not-initialized result.
- A nonexistent project returns a project-not-found result.
- A persistence or consistency problem returns a structured error.

The service must not fabricate a default state.

### 8.3 Public Query Operation

```python
class WorkflowService(Protocol):

    def get_workflow_state(
        self,
        project_id: str
    ) -> WorkflowStateQueryResult:
        ...
```

The operation must return an explicit query result.

It must not fabricate a default lifecycle state or use an exception-free default snapshot to represent an absent lifecycle record.

The result must distinguish the following outcomes:

| Condition | Result |
|---|---|
| Project exists and lifecycle is initialized | Snapshot present, no error |
| Project exists but lifecycle is not initialized | Snapshot absent, `WORKFLOW_NOT_INITIALIZED` |
| Project does not exist | Snapshot absent, `PROJECT_NOT_FOUND` |
| Persistence or consistency failure | Snapshot absent, corresponding structured error |
| Dependency unavailable when required | Snapshot absent, corresponding dependency error |

The service must not return a partially populated snapshot as a substitute for an error.

The `WorkflowStateQueryResult` defined in Section 8.2 is the authoritative result contract.

Consumers must explicitly inspect the query result before using lifecycle state.

In particular:

- WorkflowCoordinator must not interpret an absent snapshot as an initial lifecycle state.
- TaskService must not infer lifecycle eligibility when lifecycle state is unavailable.
- Recovery procedures must distinguish an uninitialized workflow from an unavailable or inconsistent persistence state.
- An error must not be silently converted into a default lifecycle snapshot.

The exact exception adaptation, if required by an implementation convention, belongs to the application-service adapter. It must preserve the semantic distinctions established by this result contract.



## 9. Transition Request Contracts

### 9.1 LifecycleTransitionRequest

Defines the common information required for a lifecycle transition.

```python
@dataclass(frozen=True)
class LifecycleTransitionRequest:
    project_id: str

    expected_version: int

    reason: str

    operation_id: str
    correlation_id: str
    causation_id: str | None = None

    idempotency_key: str | None = None
```

Invariants:

- `project_id` must be non-empty.
- `expected_version` must be positive.
- `reason` must be non-empty and bounded in length.
- `operation_id` must be non-empty.
- `correlation_id` must be non-empty.

The reason provides business context.

It is not an authorization credential.

### 9.2 PhaseTransitionRequest

```python
@dataclass(frozen=True)
class PhaseTransitionRequest:
    project_id: str

    target_phase: ProjectPhase

    expected_version: int

    reason: str

    operation_id: str
    correlation_id: str
    causation_id: str | None = None

    idempotency_key: str | None = None
```

### 9.3 OperationalStatusTransitionRequest

```python
@dataclass(frozen=True)
class OperationalStatusTransitionRequest:
    project_id: str

    target_status: ProjectOperationalStatus

    expected_version: int

    reason: str

    operation_id: str
    correlation_id: str
    causation_id: str | None = None

    idempotency_key: str | None = None
```

### 9.4 Transition Request Semantics

The target value must belong to the correct lifecycle dimension.

The expected version must match the current persisted lifecycle version.

The transition must be validated against the current authoritative state.

The service must evaluate all applicable:

- Transition policies.
- Phase-specific prerequisites.
- Cross-dimensional invariants.
- Terminal-state restrictions.
- Required external evidence.

A successful transition must be committed atomically.

## 10. Transition Evaluation Contracts

### 10.1 Purpose

WorkflowCoordinator may need to evaluate whether a transition appears eligible before deciding to request it.

WorkflowService therefore provides a non-mutating transition evaluation capability.

Evaluation is not a reservation and does not guarantee that a subsequent application operation will succeed.

### 10.2 LifecycleTransitionEvaluationRequest

```python
@dataclass(frozen=True)
class LifecycleTransitionEvaluationRequest:
    project_id: str

    dimension: LifecycleDimension
    target_value: LifecycleValue

    expected_version: int

    reason: str
```

The expected version identifies the lifecycle state against which evaluation is performed.

### 10.3 PrerequisiteEvaluation

```python
@dataclass(frozen=True)
class PrerequisiteEvaluation:
    prerequisite_code: str

    status: PrerequisiteStatus

    description: str

    evidence_reference: str | None

    evaluated_at: datetime
```

`prerequisite_code` is a stable identifier for the applicable business condition.

`evidence_reference` identifies authoritative supporting information where available.

Sensitive information and secret values must never be embedded in this contract.

### 10.4 LifecycleTransitionEvaluationResult

```python
@dataclass(frozen=True)
class LifecycleTransitionEvaluationResult:
    status: LifecycleEvaluationStatus

    project_id: str

    dimension: LifecycleDimension
    target_value: LifecycleValue

    evaluated_version: int

    prerequisites: tuple[PrerequisiteEvaluation, ...]

    evaluated_at: datetime

    error: PlatformError | None
```

Semantics:

- PERMITTED: all known business conditions are satisfied.
- NOT_PERMITTED: the transition violates an explicit transition rule.
- PREREQUISITE_UNSATISFIED: one or more required conditions are not satisfied.
- PREREQUISITE_UNAVAILABLE: required information could not be obtained.
- STATE_INCONSISTENT: lifecycle state or supporting evidence is inconsistent.
- UNKNOWN: the evaluation outcome cannot be established.

An evaluation result must not be reused as proof that the transition is still permitted.

### 10.5 Evaluation Operation

```python
class WorkflowService(Protocol):

    def evaluate_transition(
        self,
        request: LifecycleTransitionEvaluationRequest,
        context: "TrustedExecutionContext"
    ) -> LifecycleTransitionEvaluationResult:
        ...
```

The operation must not:

- Change lifecycle state.
- Increment lifecycle version.
- Create transition history.
- Publish a successful state-change event.
- Reserve the lifecycle state.

Diagnostic evaluation records may be retained separately if explicitly required.

## 11. Transition Operation Results

### 11.1 LifecycleTransitionResult

```python
@dataclass(frozen=True)
class LifecycleTransitionResult:
    status: LifecycleOperationStatus

    operation_id: str

    workflow_state: WorkflowStateSnapshot | None

    transition: LifecycleTransition | None

    error: PlatformError | None
```

### 11.2 Result Consistency

| Status | Snapshot | Transition | Error | Meaning |
|---|---|---|---|---|
| SUCCESS | Present | Present or None for valid no-op | None | Operation completed with known outcome. |
| REJECTED | Optional | None | Present | Request was not accepted. |
| FAILED | Optional | None | Present | Operation failed with known outcome. |
| UNKNOWN | Optional | Optional | Present or None | Final outcome cannot currently be established. |

A successful no-op may return the existing snapshot with no transition.

A rejected or failed request must not return a fabricated snapshot as though the requested transition occurred.

An UNKNOWN result must not be interpreted as a rollback.

### 11.3 Public Transition Operations

```python
class WorkflowService(Protocol):

    def request_phase_transition(
        self,
        request: PhaseTransitionRequest,
        context: "TrustedExecutionContext"
    ) -> LifecycleTransitionResult:
        ...

    def request_status_transition(
        self,
        request: OperationalStatusTransitionRequest,
        context: "TrustedExecutionContext"
    ) -> LifecycleTransitionResult:
        ...
```

The method names preserve the conceptual operations already referenced by WorkflowCoordinator.

Their complete request and result contracts are now defined by this specification.

## 12. Transition Policy Contracts

### 12.1 PhaseTransitionPolicy

```python
@dataclass(frozen=True)
class TransitionPolicyDecision:
    permitted: bool

    rejection_code: str | None

    required_prerequisites: tuple[str, ...]

    policy_version: str
```

```python
class PhaseTransitionPolicy(Protocol):

    def evaluate(
        self,
        current_phase: ProjectPhase,
        target_phase: ProjectPhase,
        workflow_state: WorkflowStateSnapshot
    ) -> TransitionPolicyDecision:
        ...
```

The policy owns phase transition rules.

It must not:

- Persist lifecycle state.
- Modify project administrative information.
- Modify task or approval state.
- Perform authorization.
- Publish events.

### 12.2 OperationalStatusPolicy

```python
class OperationalStatusPolicy(Protocol):

    def evaluate(
        self,
        current_status: ProjectOperationalStatus,
        target_status: ProjectOperationalStatus,
        workflow_state: WorkflowStateSnapshot
    ) -> TransitionPolicyDecision:
        ...
```

The policy owns operational-status transition rules.

It must enforce terminal-state restrictions and all approved operational-status invariants.

### 12.3 LifecycleInvariantValidator

```python
@dataclass(frozen=True)
class LifecycleInvariantViolation:
    code: str
    description: str


@dataclass(frozen=True)
class LifecycleInvariantResult:
    valid: bool

    violations: tuple[LifecycleInvariantViolation, ...]
```

```python
class LifecycleInvariantValidator(Protocol):

    def validate(
        self,
        workflow_state: WorkflowStateSnapshot
    ) -> LifecycleInvariantResult:
        ...
```

The validator checks cross-dimensional and general lifecycle invariants.

It must not duplicate the phase or status transition matrix.

### 12.4 Policy Versioning

Each effective transition decision must preserve the applicable policy version or versions.

This allows the platform to identify which approved business rules governed a historical transition.

The policy version must not be confused with the lifecycle state version.

## 13. Prerequisite Evaluation Contracts

### 13.1 Purpose

Phase-specific lifecycle prerequisites may depend on authoritative information owned by other components.

WorkflowService must evaluate these conditions without taking ownership of the underlying data.

### 13.2 PrerequisiteQuery

```python
@dataclass(frozen=True)
class PrerequisiteQuery:
    project_id: str

    prerequisite_code: str

    lifecycle_dimension: LifecycleDimension

    target_value: LifecycleValue

    expected_workflow_version: int
```

### 13.3 PrerequisiteEvidence

```python
@dataclass(frozen=True)
class PrerequisiteEvidence:
    prerequisite_code: str

    status: PrerequisiteStatus

    source_component: str

    source_reference: str | None

    source_version: str | None

    observed_at: datetime

    description: str | None = None
```

Evidence must identify its source and, where available, the version or revision of the authoritative information.

A caller-provided assertion without verifiable source information is not sufficient evidence.

### 13.4 PrerequisiteQueryPort

WorkflowService should use narrow read-only query ports for external prerequisite information.

Examples:

```python
class TaskLifecycleQueryPort(Protocol):

    def evaluate_task_prerequisite(
        self,
        query: PrerequisiteQuery
    ) -> PrerequisiteEvidence:
        ...
```

```python
class ApprovalLifecycleQueryPort(Protocol):

    def evaluate_approval_prerequisite(
        self,
        query: PrerequisiteQuery
    ) -> PrerequisiteEvidence:
        ...
```

```python
class ArtifactLifecycleQueryPort(Protocol):

    def evaluate_artifact_prerequisite(
        self,
        query: PrerequisiteQuery
    ) -> PrerequisiteEvidence:
        ...
```

Additional narrow query ports may be introduced when justified by an explicit lifecycle prerequisite.

These ports must not expose the source component's internal repositories or persistence structures.

### 13.5 Dependency Boundaries

WorkflowService must not directly depend on the complete TaskService, ApprovalService, or ArtifactRepository implementations merely to obtain prerequisite information.

The composition layer may provide adapters implementing these narrow ports.

This is particularly important because TaskService itself depends on WorkflowService for authoritative project lifecycle information.

A direct synchronous service dependency in both directions would create an undesirable circular dependency.

The dependency graph must remain explicit and controlled.

### 13.6 PrerequisiteEvaluator

```python
@dataclass(frozen=True)
class PrerequisiteEvaluationResult:
    evaluations: tuple[PrerequisiteEvaluation, ...]

    overall_status: PrerequisiteStatus
```

```python
class PrerequisiteEvaluator(Protocol):

    def evaluate(
        self,
        query: PrerequisiteQuery
    ) -> PrerequisiteEvaluationResult:
        ...
```

The evaluator must:

- Resolve the required prerequisite definitions.
- Query the appropriate authoritative information.
- Validate evidence identity and relevance.
- Preserve evidence references and versions.
- Distinguish unsatisfied conditions from unavailable information.
- Report inconsistent evidence explicitly.

It must not modify source-component state.

### 13.7 Evidence Freshness

Evidence used to evaluate a transition must be sufficiently current for the applicable business rule.

The implementation must not assume that a previously retrieved snapshot remains valid indefinitely.

Where the source component supports versioned reads, the evidence should preserve the relevant source version.

Where freshness cannot be established, the evaluator must report the appropriate unavailable or unknown result.

### 13.8 No Circular Business Ownership

WorkflowService owns lifecycle decisions.

TaskService owns task decisions.

ApprovalService owns approval decisions.

ArtifactRepository owns artifact information.

A prerequisite query must retrieve evidence from its authoritative owner.

WorkflowService must not reinterpret or modify that underlying state.

## 14. Lifecycle History Contracts

### 14.1 LifecycleHistoryRecord

```python
@dataclass(frozen=True)
class LifecycleHistoryRecord:
    history_record_id: str

    project_id: str

    record_type: LifecycleHistoryRecordType

    previous_phase: ProjectPhase | None
    new_phase: ProjectPhase | None

    previous_status: ProjectOperationalStatus | None
    new_status: ProjectOperationalStatus | None

    lifecycle_version_before: int | None
    lifecycle_version_after: int

    operation_id: str

    actor_id: str

    reason: str

    phase_policy_version: str | None
    status_policy_version: str | None

    correlation_id: str
    causation_id: str | None

    recorded_at: datetime
```

Invariants:

- INITIALIZED records have no previous phase or status.
- PHASE_CHANGED records identify a phase change.
- STATUS_CHANGED records identify an operational-status change.
- A controlled correction must explicitly identify the corrected information and its justification.
- The lifecycle version relationship must be valid.
- Actor identity must come from trusted execution context.
- Historical records are immutable.

### 14.2 LifecycleHistoryQuery

```python
@dataclass(frozen=True)
class LifecycleHistoryQuery:
    project_id: str

    page_size: int

    cursor: str | None = None

    dimension: LifecycleDimension | None = None

    from_timestamp: datetime | None = None
    to_timestamp: datetime | None = None
```

Pagination must be deterministic.

The stable ordering should use recorded timestamp and history record identifier.

The cursor must be opaque to consumers.

### 14.3 LifecycleHistoryPage

```python
@dataclass(frozen=True)
class LifecycleHistoryPage:
    items: tuple[LifecycleHistoryRecord, ...]

    next_cursor: str | None
```

### 14.4 LifecycleHistoryQueryPort

```python
class LifecycleHistoryQueryPort(Protocol):

    def get_history(
        self,
        query: LifecycleHistoryQuery
    ) -> LifecycleHistoryPage:
        ...
```

The public WorkflowService interface may expose this capability directly or through the platform's established query convention.

### 14.5 History Immutability

Historical records must not be updated or deleted as part of ordinary lifecycle operations.

A correction must be represented through a new controlled record.

History retention and archival policy remain subject to the platform's data-retention decisions.

## 15. Operation and Idempotency Contracts

### 15.1 LifecycleOperationRecord

```python
@dataclass(frozen=True)
class LifecycleOperationRecord:
    operation_id: str

    project_id: str

    operation_type: str

    state: LifecycleOperationState

    idempotency_key: str | None

    request_fingerprint: str

    result_status: LifecycleOperationStatus | None

    lifecycle_version_before: int | None
    lifecycle_version_after: int | None

    created_at: datetime
    updated_at: datetime
```

The request fingerprint must represent the relevant immutable request content.

It must not contain secret values.

### 15.2 Idempotency Rules

The same logical request must not create duplicate lifecycle effects.

The service must distinguish:

1. Repeated delivery of the same request.
2. Reuse of an operation identifier with different request content.
3. Reuse of an idempotency key with different request content.
4. A new request that happens to target the current value.
5. A request based on a stale lifecycle version.

An idempotency key must be scoped sufficiently to prevent unrelated operations from colliding.

### 15.3 Duplicate Request Behavior

If the same operation is received again:

- A completed operation returns its recorded result.
- A rejected operation returns its recorded rejection where the idempotency contract requires it.
- An operation still in progress returns an explicit in-progress or unresolved outcome.
- An uncertain operation is inspected before any retry.
- A conflicting request using the same identity is rejected.

The service must not execute a second effective transition.

### 15.4 LifecycleOperationQuery

```python
@dataclass(frozen=True)
class LifecycleOperationQuery:
    operation_id: str
```

### 15.5 LifecycleOperationQueryResult

```python
@dataclass(frozen=True)
class LifecycleOperationQueryResult:
    operation: LifecycleOperationRecord | None

    result: LifecycleTransitionResult | None

    error: PlatformError | None
```

The operation query must not initiate a new lifecycle change.

### 15.6 Public Operation Inspection

```python
class WorkflowService(Protocol):

    def get_operation(
        self,
        operation_id: str
    ) -> LifecycleOperationQueryResult:
        ...
```

This capability is required for safe recovery of uncertain outcomes.

## 16. Public WorkflowService Interface

The public interface groups lifecycle operations behind one application-service boundary.

```python
class WorkflowService(Protocol):

    def initialize_workflow(
        self,
        request: LifecycleInitializationRequest,
        context: TrustedExecutionContext
    ) -> LifecycleInitializationResult:
        ...

    def get_workflow_state(
        self,
        project_id: str
    ) -> WorkflowStateQueryResult:
        ...

    def evaluate_transition(
        self,
        request: LifecycleTransitionEvaluationRequest,
        context: TrustedExecutionContext
    ) -> LifecycleTransitionEvaluationResult:
        ...

    def request_phase_transition(
        self,
        request: PhaseTransitionRequest,
        context: TrustedExecutionContext
    ) -> LifecycleTransitionResult:
        ...

    def request_status_transition(
        self,
        request: OperationalStatusTransitionRequest,
        context: TrustedExecutionContext
    ) -> LifecycleTransitionResult:
        ...

    def get_history(
        self,
        query: LifecycleHistoryQuery
    ) -> LifecycleHistoryPage:
        ...

    def get_operation(
        self,
        operation_id: str
    ) -> LifecycleOperationQueryResult:
        ...
```

The public interface must remain focused on lifecycle operations.

Internal policies, repositories, evaluators, and recovery mechanisms must not be exposed as public application operations.

## 17. Persistence Interfaces

### 17.1 LifecycleRepository

Owns persistence access for the current authoritative lifecycle state.

```python
class LifecycleRepository(Protocol):

    def get(
        self,
        project_id: str
    ) -> WorkflowStateSnapshot | None:
        ...

    def create(
        self,
        workflow_state: WorkflowStateSnapshot
    ) -> None:
        ...

    def update_if_version_matches(
        self,
        workflow_state: WorkflowStateSnapshot,
        expected_version: int
    ) -> bool:
        ...
```

`update_if_version_matches` must perform the version check and update atomically.

A false result indicates that the expected version did not match.

The repository must not implement lifecycle transition policies.

### 17.2 LifecycleHistoryRepository

```python
class LifecycleHistoryRepository(Protocol):

    def append(
        self,
        record: LifecycleHistoryRecord
    ) -> None:
        ...

    def get_history(
        self,
        query: LifecycleHistoryQuery
    ) -> LifecycleHistoryPage:
        ...
```

History append operations must be immutable and consistent with the lifecycle transaction.

### 17.3 LifecycleOperationRepository

```python
class LifecycleOperationRepository(Protocol):

    def create(
        self,
        operation: LifecycleOperationRecord
    ) -> None:
        ...

    def get(
        self,
        operation_id: str
    ) -> LifecycleOperationRecord | None:
        ...

    def update(
        self,
        operation: LifecycleOperationRecord
    ) -> None:
        ...

    def find_by_idempotency_key(
        self,
        idempotency_key: str
    ) -> LifecycleOperationRecord | None:
        ...
```

Operation updates must preserve identity and request fingerprint.

### 17.4 Transaction Boundary

The implementation must ensure that the following changes are committed consistently within the WorkflowService persistence boundary:

1. Current lifecycle state.
2. Lifecycle history.
3. Operation outcome.
4. Event publication intent through the established Transactional Outbox.

The concrete repository composition may use a Unit of Work or equivalent transaction abstraction.

### 17.5 UnitOfWork

Conceptually:

```python
class WorkflowUnitOfWork(Protocol):

    lifecycle_repository: LifecycleRepository

    history_repository: LifecycleHistoryRepository

    operation_repository: LifecycleOperationRepository

    def commit(self) -> None:
        ...

    def rollback(self) -> None:
        ...

    def __enter__(self) -> "WorkflowUnitOfWork":
        ...

    def __exit__(self, exc_type, exc, traceback) -> None:
        ...
```

This is an internal persistence abstraction.

It must not be exposed to WorkflowCoordinator or other application-service consumers.

## 18. Error Contracts

### 18.1 WorkflowErrorCode

WorkflowService must use stable error identifiers.

The initial error catalogue is:

| Code | Meaning |
|---|---|
| `PROJECT_NOT_FOUND` | The project does not exist. |
| `WORKFLOW_NOT_INITIALIZED` | The project has no initialized lifecycle state. |
| `WORKFLOW_ALREADY_INITIALIZED` | Lifecycle initialization already exists. |
| `INVALID_PROJECT_ID` | Project identifier is invalid. |
| `INVALID_OPERATION_CONTEXT` | Required trusted operation context is missing or invalid. |
| `UNSUPPORTED_PHASE` | The requested phase is unsupported. |
| `UNSUPPORTED_STATUS` | The requested operational status is unsupported. |
| `INVALID_TRANSITION` | The requested lifecycle transition is not permitted. |
| `PHASE_PREREQUISITE_UNSATISFIED` | A required phase prerequisite is not satisfied. |
| `PREREQUISITE_UNAVAILABLE` | Required prerequisite information cannot be obtained. |
| `PREREQUISITE_INCONSISTENT` | Prerequisite evidence is inconsistent. |
| `LIFECYCLE_INVARIANT_VIOLATED` | The requested state violates a lifecycle invariant. |
| `TERMINAL_STATE_RESTRICTION` | The operation violates terminal-state restrictions. |
| `WORKFLOW_VERSION_MISMATCH` | The lifecycle state has changed since the expected version. |
| `DUPLICATE_OPERATION` | The operation identity has already been used. |
| `IDEMPOTENCY_CONFLICT` | An idempotency key was reused with different request content. |
| `OPERATION_IN_PROGRESS` | The logical operation is still being processed. |
| `OPERATION_OUTCOME_UNKNOWN` | The final operation outcome cannot currently be established. |
| `DEPENDENCY_UNAVAILABLE` | A required application dependency is unavailable. |
| `PERSISTENCE_ERROR` | A known persistence failure occurred. |
| `EVENT_PUBLICATION_PENDING` | State is committed but event publication remains pending. |
| `LIFECYCLE_STATE_INCONSISTENT` | Persisted lifecycle information is inconsistent. |
| `HISTORY_QUERY_INVALID` | A lifecycle history query is invalid. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

The exact mapping to the shared platform error hierarchy must follow the existing platform contract.

### 18.2 Error Classification

Errors must distinguish:

- Business rejection.
- Invalid request.
- Authorization-context failure.
- Dependency failure.
- Persistence failure.
- Concurrency conflict.
- Uncertain outcome.

Consumers must classify errors using stable error codes, not human-readable messages.

### 18.3 Retryability

A retryable technical failure does not imply that the original operation should automatically be repeated.

In particular:

- UNKNOWN must be inspected before retry.
- Version mismatch requires a fresh state read and a new decision.
- Unmet prerequisites require the relevant condition to change.
- Invalid transitions must not be retried without a changed request or business state.

## 19. Event Integration Contracts

### 19.1 EventPublisher Dependency

WorkflowService must use the existing platform EventPublisher abstraction.

The event infrastructure contract is owned by the platform event infrastructure.

This specification does not redefine it.

### 19.2 Candidate Lifecycle Events

The initial event catalogue should support:

- `WorkflowInitialized`
- `ProjectPhaseChanged`
- `ProjectOperationalStatusChanged`

Additional diagnostic or recovery events may be introduced when justified.

Exact event payload contracts must be defined consistently with the established Event Infrastructure.

### 19.3 Lifecycle Event Data

A lifecycle state-change event must identify:

- Event identifier.
- Project identifier.
- Lifecycle operation identifier.
- Lifecycle dimension.
- Previous value.
- New value.
- Lifecycle version.
- Occurrence timestamp.
- Correlation identifier.
- Causation reference.
- Applicable policy version.

Events must not include secret values or unnecessary personal information.

### 19.4 Event Consistency

The lifecycle state change and outbox publication intent must be persisted consistently.

An event must not be published as a successful transition before the corresponding state change is committed.

A pending event publication does not invalidate an already committed lifecycle transition.

### 19.5 Consumer Semantics

Consumers must:

- Process events idempotently using `event_id`.
- Preserve lifecycle version information.
- Detect stale or out-of-order lifecycle updates.
- Avoid treating an event as authorization.
- Query authoritative lifecycle state when necessary.

WorkflowService must not assume that all consumers have processed an event merely because it was published.

## 20. Recovery Contracts

### 20.1 Recovery Responsibility

WorkflowService owns the inspection and reconciliation of incomplete lifecycle operations.

Recovery must be based on persisted state, history, operation records, and outbox information.

It must not depend on in-memory state surviving a restart.

### 20.2 LifecycleRecoveryQuery

```python
@dataclass(frozen=True)
class LifecycleRecoveryQuery:
    project_id: str | None = None

    operation_id: str | None = None

    page_size: int = 100
```

### 20.3 LifecycleRecoveryItem

```python
@dataclass(frozen=True)
class LifecycleRecoveryItem:
    operation_id: str

    project_id: str

    state: LifecycleOperationState

    requires_reconciliation: bool

    reason: str
```

### 20.4 LifecycleRecoveryResult

```python
@dataclass(frozen=True)
class LifecycleRecoveryResult:
    inspected_count: int

    reconciled_count: int

    unresolved_count: int

    unresolved_items: tuple[LifecycleRecoveryItem, ...]
```

### 20.5 Recovery Operation

Recovery is an internal application lifecycle responsibility.

It must not be exposed as an ordinary WorkflowCoordinator transition request.

The platform's recovery orchestration may invoke a narrow internal recovery interface during startup or controlled operation.

### 20.6 Recovery Rules

Recovery must:

1. Inspect incomplete operation records.
2. Inspect current lifecycle state.
3. Inspect lifecycle history.
4. Inspect idempotency records.
5. Inspect event publication state.
6. Reconcile only when the persisted evidence establishes the outcome.
7. Preserve UNKNOWN when the outcome cannot be established.
8. Avoid duplicate history records.
9. Avoid duplicate lifecycle transitions.
10. Report unresolved inconsistencies.

A timeout does not establish that an operation was rolled back.

### 20.7 Recovery Port

```python
class WorkflowRecoveryPort(Protocol):

    def inspect_incomplete_operations(
        self,
        query: LifecycleRecoveryQuery
    ) -> LifecycleRecoveryResult:
        ...
```

This is an internal integration contract for platform recovery.

It does not grant PlatformLifecycleManager permission to modify project lifecycle state directly.

## 21. Authorization and Security Requirements

WorkflowService is not an authorization service.

The Orchestrator remains responsible for effective authorization.

### 21.1 Trusted Context

State-changing operations require trusted execution context.

The context must preserve:

- Authenticated actor identity.
- Authorized operation identity.
- Project scope.
- Correlation information.
- Relevant authorization decision reference.

The authorization decision reference is traceability information, not an independent capability.

### 21.2 No Agent-Supplied Authority

Agents and the Director may propose lifecycle changes.

They must not:

- Establish their own actor identity.
- Supply trusted authorization context.
- Bypass Orchestrator validation.
- Apply lifecycle transitions directly.

### 21.3 Sensitive Information

Lifecycle requests, results, history, and events must not contain:

- Secret values.
- Encryption keys.
- Credentials.
- Unnecessary sensitive personal information.

Diagnostic information must follow the platform's established structured logging and redaction policies.

## 22. Dependency Interfaces

### 22.1 ProjectExistenceQueryPort

WorkflowService requires confirmation that a project exists before initializing its lifecycle.

The query must distinguish a confirmed absence from an inability to establish project existence.

```python
class ProjectExistenceStatus(str, Enum):
    EXISTS = "EXISTS"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
```

```python
@dataclass(frozen=True)
class ProjectExistenceQueryResult:
    status: ProjectExistenceStatus

    error: PlatformError | None
```

```python
class ProjectExistenceQueryPort(Protocol):

    def get_project_existence(
        self,
        project_id: str
    ) -> ProjectExistenceQueryResult:
        ...
```

The result semantics are:

| Status | Meaning |
|---|---|
| `EXISTS` | The authoritative source confirms that the project exists. |
| `NOT_FOUND` | The authoritative source confirms that the project does not exist. |
| `UNAVAILABLE` | The project existence query could not be completed because the dependency or its persistence was unavailable. |
| `INCONSISTENT` | The query returned contradictory or invalid project identity information. |

For `EXISTS` and `NOT_FOUND`, `error` must be `None`.

For `UNAVAILABLE` and `INCONSISTENT`, `error` must contain a structured error describing the failure.

The adapter must not translate an unavailable dependency into `NOT_FOUND`.

This is a narrow read-only query contract. It does not permit WorkflowService to create or modify project records.


### 22.2 TaskLifecycleQueryPort

Provides authoritative task-related prerequisite information.

It must not expose task mutation operations.

### 22.3 ApprovalLifecycleQueryPort

Provides authoritative approval information.

It must not create or decide approvals.

### 22.4 ArtifactLifecycleQueryPort

Provides authoritative artifact and version information.

It must not modify artifact records.

### 22.5 EventPublisher

Uses the existing platform contract.

### 22.6 TrustedExecutionContext

Reuses the existing trusted platform execution context.

### 22.7 Dependency Direction

The intended dependency structure is:

```text
Orchestrator
    |
    v
WorkflowService
    |
    +--> ProjectExistenceQueryPort
    |
    +--> TaskLifecycleQueryPort
    |
    +--> ApprovalLifecycleQueryPort
    |
    +--> ArtifactLifecycleQueryPort
    |
    +--> EventPublisher
    |
    +--> WorkflowUnitOfWork
```

TaskService may independently consume a read-only WorkflowService lifecycle query.

The dependency graph must avoid direct circular application-service dependencies.

Composition and adapter wiring belong to the platform composition layer.

## 23. Transaction and Consistency Semantics

### 23.1 Initialization Transaction

Initialization must atomically persist:

- Initial lifecycle state.
- Initial lifecycle history record.
- Operation record.
- Outbox publication intent.

### 23.2 Transition Transaction

An effective transition must atomically persist:

- Updated lifecycle state.
- Incremented lifecycle version.
- Immutable history record.
- Completed operation outcome.
- Outbox publication intent.

### 23.3 Version Semantics

The lifecycle version starts at 1 after initialization.

Each effective lifecycle change increments the version by exactly one.

A valid no-op does not increment the version.

A rejected request does not increment the version.

A failed operation with a confirmed non-committed outcome does not increment the version.

An UNKNOWN operation must be reconciled before its version effect can be determined.

### 23.4 Cross-Component Consistency

No global transaction is assumed across WorkflowService and other application services.

Prerequisite evidence may become stale between evaluation and transition application.

Where the business rule requires stronger consistency, the relevant source evidence must be revalidated or protected through an explicitly defined version/reference contract.

WorkflowService must not silently assume that a previously evaluated prerequisite remains satisfied.

### 23.5 No Automatic Compensation

A committed lifecycle transition must not be automatically reversed because a later workflow action fails.

A compensating lifecycle change requires an explicit authorized request and normal lifecycle validation.

## 24. Operational Limits and Query Constraints

The implementation must define bounded limits for:

- Lifecycle history page size.
- Operation inspection page size.
- Recovery inspection batch size.
- Reason and description lengths.
- Query time ranges.
- Dependency query timeouts.

Limits must be configurable through the established Configuration Management component.

Configuration must not silently modify lifecycle business rules.

## 25. Testing Requirements

The interface must support the following testing categories.

### 25.1 Contract Tests

Verify:

- Enumeration values.
- Immutable contract behavior.
- Required field validation.
- Type consistency between lifecycle dimension and target value.
- Timestamp validation.
- Error representation.
- Snapshot invariants.

### 25.2 Initialization Tests

Verify:

- Successful initialization.
- Missing project.
- Duplicate initialization.
- Initialization policy failure.
- Invalid initial state.
- Idempotent duplicate delivery.
- Transactional persistence.
- Interrupted initialization.
- Recovery of uncertain initialization.

### 25.3 Query Tests

Verify:

- Existing workflow state.
- Uninitialized project.
- Nonexistent project.
- Persistence failure.
- Inconsistent persisted state.
- History pagination.
- Operation inspection.

### 25.4 Transition Tests

Verify:

- Valid phase transitions.
- Invalid phase transitions.
- Valid operational-status transitions.
- Invalid operational-status transitions.
- Unsupported target values.
- Expected version match.
- Expected version mismatch.
- No-op behavior.
- Terminal-state restrictions.
- Cross-dimensional invariants.

The exact transition test cases must be derived from the approved transition policies.

### 25.5 Prerequisite Tests

Verify:

- Satisfied prerequisite.
- Unsatisfied prerequisite.
- Unavailable dependency.
- Inconsistent evidence.
- Stale evidence.
- Unknown evidence.
- Multiple prerequisites.
- Dependency timeout.
- Correct error classification.

### 25.6 Idempotency Tests

Verify:

- Repeated identical request.
- Reused operation ID with different content.
- Reused idempotency key with different content.
- Duplicate request during processing.
- Duplicate request after successful completion.
- Duplicate request after rejection.
- Uncertain operation inspection.

### 25.7 Persistence Tests

Verify:

- Atomic lifecycle state and history.
- Atomic operation records.
- Atomic outbox intent.
- Optimistic concurrency.
- Concurrent transition attempts.
- Transaction rollback.
- Database interruption.
- Persistence recovery.

### 25.8 Event Tests

Verify:

- Correct event construction.
- No event for a valid no-op.
- No successful event for a rejected transition.
- Event publication pending after committed state change.
- Event recovery.
- Event idempotency.
- Lifecycle version preservation.

### 25.9 Architectural Tests

Verify:

- WorkflowService owns lifecycle state.
- ProjectService does not persist lifecycle state.
- WorkflowCoordinator does not implement lifecycle transition policies.
- TaskService does not modify project lifecycle state.
- No direct database access to other components.
- No circular application-service dependency.
- Orchestrator authorization remains mandatory.
- Common EventPublisher is reused.

The dedicated WorkflowService test strategy will define the complete test catalogue.

## 26. Contract Evolution

This document defines version 0.1 of the WorkflowService interface.

Compatible additions may be introduced without changing established semantics.

Incompatible changes require a new contract version.

Examples include:

- Changing lifecycle enumeration semantics.
- Changing transition request meaning.
- Changing lifecycle version behavior.
- Changing idempotency guarantees.
- Changing operation result semantics.
- Changing authoritative state ownership.
- Changing the initialization contract.

Lifecycle policy changes must be versioned independently of the public interface where possible.

Historical transitions must preserve the policy versions that governed them.

## 27. Architectural Constraints

The following constraints are mandatory:

1. WorkflowService is the sole authoritative owner of project lifecycle state.
2. Phase and operational status are independent lifecycle dimensions.
3. ProjectService owns project identity and administrative information.
4. WorkflowCoordinator coordinates progression but does not own lifecycle rules.
5. TaskService owns task state and task transition rules.
6. ApprovalService owns approval decisions.
7. Orchestrator owns effective authorization and central operational authority.
8. WorkflowService validates and applies lifecycle transitions.
9. Lifecycle state changes require optimistic concurrency.
10. Lifecycle history is immutable.
11. Lifecycle state, history, operation records, and event publication intent must be persisted consistently.
12. Cross-component operations do not assume a global transaction.
13. Unknown outcomes must remain explicit until reconciled.
14. No prerequisite may be considered satisfied without authoritative evidence.
15. No agent may directly apply lifecycle transitions.
16. No component may access WorkflowService persistence directly.
17. WorkflowService must reuse the common EventPublisher and Transactional Outbox.
18. WorkflowService must not introduce a competing authorization or event infrastructure.
19. No circular application-service dependency may be introduced.
20. Emergency Stop restrictions cannot be bypassed.

## 28. Open Decisions and Implementation Prerequisites

The following decisions remain subject to explicit approval.

This specification deliberately does not invent business rules that have not yet been established.

### 28.1 Initial Lifecycle Values

The initial phase and operational status must be approved.

The initialization policy must have an explicit version.

### 28.2 Phase Transition Matrix

The permitted transitions between INITIATION, REQUIREMENTS, ARCHITECTURE, IMPLEMENTATION, VALIDATION, and DELIVERY must be established.

Backward transitions and skipped phases must be explicitly considered.

### 28.3 Operational-Status Transition Matrix

The permitted transitions between ACTIVE, WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, and CANCELLED must be established.

The conditions for resuming, completing, and cancelling a project must be explicit.

### 28.4 Cross-Dimensional Invariants

The permitted combinations of phase and operational status must be established.

The rules for invalid combinations discovered during recovery must be defined.

### 28.5 Phase-Specific Prerequisites

The required tasks, artifacts, approvals, and validation outcomes for each phase transition must be defined.

Each prerequisite must identify its authoritative source.

### 28.6 Prerequisite Evidence Freshness

The acceptable freshness and versioning requirements for external evidence must be established.

### 28.7 Lifecycle Initialization Coordination

The exact coordination and recovery flow between ProjectService creation and WorkflowService initialization must be defined.

### 28.8 Controlled Lifecycle Corrections

The conditions and authorization requirements for administrative correction of inconsistent lifecycle state must be established.

Corrections must remain auditable.

### 28.9 Policy Version Retention

The retention and interpretation of historical lifecycle policy versions must be defined.

### 28.10 History Retention

History retention, export, and archival requirements must be aligned with the platform's general retention policies.

---

## 29. Conclusion

This specification establishes the public and internal contracts required to implement WorkflowService as the authoritative owner of project lifecycle state.

It preserves the separation between:

- Project administrative information.
- Project lifecycle state.
- Task business state.
- Approval state.
- Logical workflow coordination.
- Technical execution.
- Platform operational authority.

The central contract boundary is:

**WorkflowCoordinator requests and coordinates lifecycle progression. WorkflowService validates and applies lifecycle changes. The Orchestrator authorizes and controls the operation.**

The public lifecycle query returns an explicit `WorkflowStateQueryResult`, preserving the distinction between initialized state, uninitialized lifecycle, nonexistent projects, and unavailable or inconsistent dependencies.

Operation-specific metadata remains in the corresponding request contracts. Trusted actor identity and effective authorization information are supplied exclusively through the trusted platform execution context.

Project existence verification uses a four-outcome query contract, ensuring that dependency failures are never misrepresented as confirmed project absence.

The remaining business decisions concerning transition matrices, initial lifecycle values, cross-dimensional invariants, and phase-specific prerequisites must be explicitly approved before implementation.

The dedicated test strategy is available at:

`docs/05-quality/workflow-service-test-strategy.md`

Implementation must not begin until the outstanding lifecycle policies and the required implementation prerequisites have been resolved.

