# WorkflowService — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** WorkflowService Interface Specification  
**Version:** 0.3  
**Date:** 2026-12-22  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-interface.md`

---

## 1. Purpose

This document defines the consolidated public interfaces, internal contracts, data structures, operation semantics, persistence interfaces, dependency boundaries, and error-handling requirements of the `WorkflowService` component.

It incorporates the approved decisions from:

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-service-lifecycle-policies.md`
- `docs/03-architecture/workflow-service-lifecycle-policies-amendment.md`
- `docs/04-specifications/workflow-service-interface-amendment.md`
- `docs/04-specifications/workflow-service-lifecycle-policy-interface-amendment.md`

The two interface amendments remain in the repository as historical decision records. Their applicable requirements are fully incorporated into this consolidated specification.

WorkflowService is the sole authoritative owner of project lifecycle state.

It owns:

- Project lifecycle phase and operational status.
- Lifecycle initialization and policy assignment.
- Lifecycle transition validation and application.
- Phase-specific prerequisite evaluation.
- Lifecycle evidence evaluation and snapshot references.
- Project-level lifecycle blockers.
- Cross-dimensional lifecycle invariants.
- Lifecycle versioning and history.
- Lifecycle operation records and idempotency.
- Controlled lifecycle corrections.
- Explicit lifecycle policy migration.
- Lifecycle recovery within its own persistence boundary.

This specification is the authoritative implementation contract for WorkflowService.

## 2. Design Principles

The contracts follow these principles:

1. **Single ownership:** WorkflowService is the sole authoritative owner of project lifecycle state.
2. **Explicit contracts:** Every public operation has defined inputs, outputs, and semantics.
3. **Immutability:** Public data contracts and historical records are immutable.
4. **Independent dimensions:** Project phase and operational status are independent lifecycle dimensions.
5. **Business-rule ownership:** Lifecycle transition policies belong to WorkflowService.
6. **No duplicated authority:** Other components must not maintain competing lifecycle state or transition rules.
7. **Authorization separation:** Orchestrator remains responsible for effective authorization.
8. **Optimistic concurrency:** Lifecycle mutations require an expected lifecycle version.
9. **Idempotency:** Side-effecting operations support safe duplicate-request handling.
10. **Traceability:** Operations preserve project, actor, correlation, causation, policy, evidence, and operation references.
11. **Explicit outcomes:** Success, rejection, known failure, and uncertain outcome are distinguishable.
12. **No implicit success:** Missing, stale, unavailable, inconsistent, or unknown evidence is never treated as satisfaction.
13. **Transactional consistency:** Local lifecycle state, history, operation records, and publication intent are persisted consistently.
14. **Recoverability:** Incomplete operations remain inspectable after restart.
15. **Dependency inversion:** Application contracts do not expose infrastructure-specific details.
16. **No global transaction:** Cross-component operations do not assume a distributed transaction.
17. **Versioned policies:** Historical lifecycle decisions retain the policy version that governed them.
18. **Controlled exceptions:** Corrections and policy migrations are explicit, authorized, auditable operations.

## 3. Contract Conventions

### 3.1 Language and Types

The examples use Python 3.11+ type annotations.

Contracts are conceptual Python interfaces and data structures. Implementation may use a validation library or equivalent structures, provided documented semantics and invariants are preserved.

### 3.2 Immutability

Public data contracts use frozen dataclasses.

Collections must use immutable representations where appropriate:

- `tuple` instead of mutable lists.
- Immutable mappings or defensive copies instead of exposed mutable dictionaries.
- Immutable enumerations for controlled values.

A frozen dataclass containing a mutable dictionary is not sufficient to guarantee immutability.

### 3.3 Identifiers

Identifiers are opaque strings unless a more specific platform contract exists.

Relevant identifiers include:

- `project_id`
- `operation_id`
- `idempotency_key`
- `actor_id`
- `correlation_id`
- `causation_id`
- `event_id`
- `history_record_id`
- `policy_id`
- `evidence_snapshot_id`
- `blocker_id`

The component responsible for initiating an operation establishes its operation identity and propagates it through the authorized application path.

### 3.4 Timestamps

Timestamps use timezone-aware UTC `datetime` values.

Naive timestamps must be rejected at contract boundaries.

### 3.5 Optional and Unknown Values

`None` represents explicitly absent information.

It must not represent an unknown or unavailable outcome when that distinction is important.

Unknown, unavailable, unsatisfied, and inapplicable conditions require explicit representations.

### 3.6 Error Representation

Errors use the established platform error contract.

WorkflowService-specific error codes are defined in section 18.

### 3.7 Authorization Context

Business requests must not establish their own authorization by supplying arbitrary actor information.

Authenticated actor identity and effective authorization information are supplied through trusted platform execution context.

### 3.8 Request Metadata and Trusted Context

WorkflowService operations use two distinct information sources.

**Request metadata** belongs to the operation request or associated operation record. Depending on the operation, it includes:

- `operation_id`
- `correlation_id`
- `causation_id`
- `expected_version`
- `idempotency_key`

These values are not authorization credentials.

**Trusted execution context** is supplied by the trusted platform boundary. It carries authenticated actor identity and effective authorization information established by Orchestrator and the platform's trusted execution infrastructure.

WorkflowService must not construct or trust this context from arbitrary request fields.

The two structures must not duplicate the same fields merely to make them available through multiple access paths.

For state-changing operations, operation identity and correlation identity are mandatory. Expected lifecycle version is mandatory for ordinary transitions, correction, and policy migration. Initialization follows its own concurrency semantics.

## 4. Enumerations

### 4.1 ProjectPhase

```python
class ProjectPhase(str, Enum):
    INITIATION = "INITIATION"
    REQUIREMENTS = "REQUIREMENTS"
    ARCHITECTURE = "ARCHITECTURE"
    IMPLEMENTATION = "IMPLEMENTATION"
    VALIDATION = "VALIDATION"
    DELIVERY = "DELIVERY"
```

### 4.2 ProjectOperationalStatus

```python
class ProjectOperationalStatus(str, Enum):
    ACTIVE = "ACTIVE"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    BLOCKED = "BLOCKED"
    PAUSED = "PAUSED"
    COMPLETED = "COMPLETED"
    CANCELLED = "CANCELLED"
```

### 4.3 LifecycleDimension

```python
class LifecycleDimension(str, Enum):
    PHASE = "PHASE"
    OPERATIONAL_STATUS = "OPERATIONAL_STATUS"
```

### 4.4 LifecycleOperationStatus

```python
class LifecycleOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` must never be interpreted as failure or rollback.

### 4.5 LifecycleEvaluationStatus

```python
class LifecycleEvaluationStatus(str, Enum):
    PERMITTED = "PERMITTED"
    NOT_PERMITTED = "NOT_PERMITTED"
    PREREQUISITE_UNSATISFIED = "PREREQUISITE_UNSATISFIED"
    PREREQUISITE_UNAVAILABLE = "PREREQUISITE_UNAVAILABLE"
    STATE_INCONSISTENT = "STATE_INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

Evaluation does not reserve lifecycle state or authorize a later transition.

### 4.6 PrerequisiteStatus

```python
class PrerequisiteStatus(str, Enum):
    SATISFIED = "SATISFIED"
    NOT_SATISFIED = "NOT_SATISFIED"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

### 4.7 PrerequisiteRequirementType

```python
class PrerequisiteRequirementType(str, Enum):
    MANDATORY = "MANDATORY"
    CONDITIONAL = "CONDITIONAL"
```

### 4.8 PrerequisiteApplicability

```python
class PrerequisiteApplicability(str, Enum):
    REQUIRED = "REQUIRED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` must not be interpreted as `NOT_APPLICABLE`.

### 4.9 LifecyclePolicyStatus

```python
class LifecyclePolicyStatus(str, Enum):
    DRAFT = "DRAFT"
    APPROVED = "APPROVED"
    ACTIVE = "ACTIVE"
    SUPERSEDED = "SUPERSEDED"
    RETIRED = "RETIRED"
```

Semantics:

| Status | Meaning |
|---|---|
| DRAFT | Policy is being prepared and cannot govern transitions. |
| APPROVED | Policy has received the required approval but is not necessarily active. |
| ACTIVE | Policy version may be assigned according to activation rules. |
| SUPERSEDED | A newer policy version has replaced it for new assignments. |
| RETIRED | Policy is unavailable for new assignments. Historical references remain valid. |

A project already assigned to a policy version retains that assignment even when the version later becomes SUPERSEDED or RETIRED.

### 4.10 LifecycleBlockerStatus

```python
class LifecycleBlockerStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"
```

### 4.11 LifecycleOperationState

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

### 4.12 LifecycleHistoryRecordType

```python
class LifecycleHistoryRecordType(str, Enum):
    INITIALIZED = "INITIALIZED"
    PHASE_CHANGED = "PHASE_CHANGED"
    STATUS_CHANGED = "STATUS_CHANGED"
    CONTROLLED_CORRECTION = "CONTROLLED_CORRECTION"
    POLICY_MIGRATED = "POLICY_MIGRATED"
```

### 4.13 LifecyclePolicyCompatibilityStatus

```python
class LifecyclePolicyCompatibilityStatus(str, Enum):
    COMPATIBLE = "COMPATIBLE"
    INCOMPATIBLE = "INCOMPATIBLE"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    UNKNOWN = "UNKNOWN"
```

These statuses describe the result of evaluating a proposed migration between lifecycle policy versions.

Their meanings and operational consequences are defined in section 16.

### 4.14 WorkflowServiceErrorCode

Defines the stable, typed error identifiers specific to WorkflowService.

```python
class WorkflowServiceErrorCode(str, Enum):
    PROJECT_NOT_FOUND = "PROJECT_NOT_FOUND"
    WORKFLOW_NOT_INITIALIZED = "WORKFLOW_NOT_INITIALIZED"
    WORKFLOW_ALREADY_INITIALIZED = "WORKFLOW_ALREADY_INITIALIZED"
    INVALID_PROJECT_ID = "INVALID_PROJECT_ID"
    INVALID_OPERATION_CONTEXT = "INVALID_OPERATION_CONTEXT"
    UNSUPPORTED_PHASE = "UNSUPPORTED_PHASE"
    UNSUPPORTED_STATUS = "UNSUPPORTED_STATUS"
    INVALID_TRANSITION = "INVALID_TRANSITION"
    PHASE_PREREQUISITE_UNSATISFIED = "PHASE_PREREQUISITE_UNSATISFIED"
    PREREQUISITE_UNAVAILABLE = "PREREQUISITE_UNAVAILABLE"
    PREREQUISITE_INCONSISTENT = "PREREQUISITE_INCONSISTENT"
    LIFECYCLE_INVARIANT_VIOLATED = "LIFECYCLE_INVARIANT_VIOLATED"
    TERMINAL_STATE_RESTRICTION = "TERMINAL_STATE_RESTRICTION"
    WORKFLOW_VERSION_MISMATCH = "WORKFLOW_VERSION_MISMATCH"
    DUPLICATE_OPERATION = "DUPLICATE_OPERATION"
    IDEMPOTENCY_CONFLICT = "IDEMPOTENCY_CONFLICT"
    OPERATION_IN_PROGRESS = "OPERATION_IN_PROGRESS"
    OPERATION_OUTCOME_UNKNOWN = "OPERATION_OUTCOME_UNKNOWN"
    DEPENDENCY_UNAVAILABLE = "DEPENDENCY_UNAVAILABLE"
    PERSISTENCE_ERROR = "PERSISTENCE_ERROR"
    EVENT_PUBLICATION_PENDING = "EVENT_PUBLICATION_PENDING"
    LIFECYCLE_STATE_INCONSISTENT = "LIFECYCLE_STATE_INCONSISTENT"
    HISTORY_QUERY_INVALID = "HISTORY_QUERY_INVALID"
    LIFECYCLE_POLICY_NOT_FOUND = "LIFECYCLE_POLICY_NOT_FOUND"
    LIFECYCLE_POLICY_NOT_APPROVED = "LIFECYCLE_POLICY_NOT_APPROVED"
    LIFECYCLE_POLICY_NOT_ACTIVE = "LIFECYCLE_POLICY_NOT_ACTIVE"
    LIFECYCLE_POLICY_ASSIGNMENT_MISMATCH = "LIFECYCLE_POLICY_ASSIGNMENT_MISMATCH"
    LIFECYCLE_POLICY_MIGRATION_REJECTED = "LIFECYCLE_POLICY_MIGRATION_REJECTED"
    PREREQUISITE_NOT_APPLICABLE = "PREREQUISITE_NOT_APPLICABLE"
    EVIDENCE_STALE = "EVIDENCE_STALE"
    EVIDENCE_VERSION_MISMATCH = "EVIDENCE_VERSION_MISMATCH"
    EVIDENCE_CONSISTENCY_UNAVAILABLE = "EVIDENCE_CONSISTENCY_UNAVAILABLE"
    EVIDENCE_SNAPSHOT_NOT_FOUND = "EVIDENCE_SNAPSHOT_NOT_FOUND"
    BLOCKER_NOT_FOUND = "BLOCKER_NOT_FOUND"
    BLOCKER_STILL_ACTIVE = "BLOCKER_STILL_ACTIVE"
    BLOCKER_EVIDENCE_INVALID = "BLOCKER_EVIDENCE_INVALID"
    LIFECYCLE_CORRECTION_REJECTED = "LIFECYCLE_CORRECTION_REJECTED"
    LIFECYCLE_CORRECTION_EVIDENCE_INVALID = "LIFECYCLE_CORRECTION_EVIDENCE_INVALID"
    TERMINAL_CORRECTION_REQUIRES_ELEVATED_AUTHORIZATION = "TERMINAL_CORRECTION_REQUIRES_ELEVATED_AUTHORIZATION"
    COMPLETION_PREREQUISITE_UNSATISFIED = "COMPLETION_PREREQUISITE_UNSATISFIED"
    INTERNAL_ERROR = "INTERNAL_ERROR"
```

Requirements:

1. Every enumeration value must correspond to a stable error code defined in section 18.
2. The string value must exactly match the corresponding code in section 18.
3. Codes are identifiers for programmatic classification and must not depend on human-readable error messages.
4. New codes require an explicit specification update.
5. The enumeration supplements the common platform error contract. It does not introduce a separate error hierarchy or replace `PlatformError`.



## 5. Core Data Contracts

### 5.1 LifecyclePolicyReference

Identifies one immutable lifecycle policy definition.

```python
@dataclass(frozen=True)
class LifecyclePolicyReference:
    policy_id: str
    policy_version: str
```

The reference is not an authorization capability.

### 5.2 LifecyclePolicyAssignment

```python
@dataclass(frozen=True)
class LifecyclePolicyAssignment:
    project_id: str
    policy_reference: LifecyclePolicyReference
    assigned_at: datetime
    assignment_operation_id: str
```

Every initialized project must have exactly one effective lifecycle policy assignment.

Ordinary lifecycle operations cannot change the assignment. Policy migration is required.

### 5.3 WorkflowStateSnapshot

Represents the authoritative current lifecycle state.

```python
@dataclass(frozen=True)
class WorkflowStateSnapshot:
    project_id: str

    current_phase: ProjectPhase
    operational_status: ProjectOperationalStatus

    version: int

    policy_reference: LifecyclePolicyReference

    created_at: datetime
    updated_at: datetime
```

Invariants:

1. `project_id` is non-empty.
2. `version` is a positive integer.
3. Timestamps are timezone-aware UTC values.
4. `updated_at` must not precede `created_at`.
5. Phase and operational status are valid enumeration values.
6. The phase/status combination satisfies applicable lifecycle invariants.
7. The policy reference identifies the policy assigned to the project.

The snapshot deliberately excludes project administration, task state, approval state, artifact state, agent invocation state, technical execution state, and platform lifecycle state. Those values belong to their respective authoritative components.

### 5.4 WorkflowStateReference

```python
@dataclass(frozen=True)
class WorkflowStateReference:
    project_id: str
    version: int
```

### 5.5 LifecycleValue

```python
LifecycleValue: TypeAlias = (
    ProjectPhase | ProjectOperationalStatus
)
```

The dimension determines which enumeration is valid.

### 5.6 LifecycleTransition

```python
@dataclass(frozen=True)
class LifecycleTransition:
    dimension: LifecycleDimension
    previous_value: LifecycleValue
    new_value: LifecycleValue
```

Both values must belong to the enumeration associated with the dimension. Previous and new values must differ.

### 5.7 LifecycleTransitionResult

Represents the outcome of an ordinary phase or operational-status transition.

```python
@dataclass(frozen=True)
class LifecycleTransitionResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    transition: LifecycleTransition | None
    error: PlatformError | None
```

The result must preserve the distinction between a confirmed transition, a valid no-op, a rejected operation, a known failure, and an outcome that cannot currently be established.

The following consistency rules apply:

| Status | Workflow state | Transition | Error |
|---|---|---|---|
| SUCCESS, effective transition | Required | Required | None |
| SUCCESS, valid no-op | Required | None | None |
| REJECTED | Optional | None | Required |
| FAILED | Optional | None | Required |
| UNKNOWN | Optional | Optional | Optional |

Additional requirements:

1. `operation_id` must identify the operation represented by the result.
2. A successful effective transition must return the committed authoritative snapshot and the transition applied.
3. A successful no-op may return the existing authoritative snapshot with no transition and no error.
4. A rejected operation must not claim that a transition was applied.
5. A failed operation must not fabricate a committed transition.
6. `UNKNOWN` means the effective outcome cannot currently be established. It is not evidence of rollback or failure.
7. A result with `UNKNOWN` must be reconciled using persisted operation, state, and history information before retry.
8. An optional snapshot returned for `REJECTED`, `FAILED`, or `UNKNOWN` is informational and must not be interpreted as proof that the requested transition was applied.

This result is the common typed result for `request_phase_transition` and `request_status_transition`.

## 6. Lifecycle Transition Policies

### 6.1 Phase Transition Matrix

Ordinary phase progression is strictly sequential:

```text
INITIATION
    |
    v
REQUIREMENTS
    |
    v
ARCHITECTURE
    |
    v
IMPLEMENTATION
    |
    v
VALIDATION
    |
    v
DELIVERY
```

Ordinary backward transitions, repeated phase entry, and skipped phases are prohibited.

An error discovered in a later phase does not cause an automatic return to an earlier phase. Affected artifacts must be corrected through controlled artifact revision, versioning, approval, and relevant revalidation procedures while the project remains in its current phase.

A future exception mechanism requires a separately approved policy and explicit authorization.

### 6.2 Operational-Status Transition Matrix

| Current status | Permitted target statuses |
|---|---|
| ACTIVE | WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| WAITING_APPROVAL | ACTIVE, BLOCKED, PAUSED, CANCELLED |
| BLOCKED | ACTIVE, PAUSED, CANCELLED |
| PAUSED | ACTIVE, CANCELLED |
| COMPLETED | None |
| CANCELLED | None |

The matrix defines permitted candidates, not automatic authorization.

Every transition must also satisfy applicable business conditions, evidence requirements, cross-dimensional invariants, and trusted authorization requirements.

Direct ordinary transitions between `WAITING_APPROVAL` and `BLOCKED` are prohibited in both directions.

### 6.3 Terminal Statuses

`COMPLETED` and `CANCELLED` are terminal through ordinary operations.

Ordinary phase and status transition operations must reject changes from either terminal status.

Exceptional correction is possible only through the controlled correction contract in section 15, with stricter authorization and audit requirements.

### 6.4 Cross-Dimensional Invariants

The invariant validator must enforce:

- `WAITING_APPROVAL` requires at least one pending approval that actually blocks workflow progression.
- `BLOCKED` requires at least one active, verified blocker.
- `PAUSED` prevents initiation of new ordinary workflow activities.
- `COMPLETED` requires phase `DELIVERY` and satisfaction of all completion conditions.
- `CANCELLED` prohibits ordinary workflow progression.

A task-level blocker does not automatically imply a project-level blocker.

A paused or cancelled project does not imply that technical executions have terminated.

### 6.5 Transition Policy Contracts

```python
@dataclass(frozen=True)
class TransitionPolicyDecision:
    permitted: bool
    rejection_code: str | None
    required_prerequisites: tuple[str, ...]
    policy_reference: LifecyclePolicyReference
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

Policies own their respective transition rules. They do not persist lifecycle state, perform authorization, modify other component state, or publish events.

### 6.6 LifecycleInvariantValidator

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

The validator checks cross-dimensional and general lifecycle invariants. It must not duplicate the phase or status transition matrices.

## 7. Initialization Contracts

### 7.1 LifecycleInitializationRequest

```python
@dataclass(frozen=True)
class LifecycleInitializationRequest:
    project_id: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None
```

The caller cannot choose arbitrary initial phase and status values.

### 7.2 Initial Lifecycle State

The approved initial state is:

```python
initial_phase = ProjectPhase.INITIATION
initial_status = ProjectOperationalStatus.ACTIVE
```

Initialization must resolve and persist the applicable approved policy reference.

### 7.3 LifecycleInitializationResult

```python
@dataclass(frozen=True)
class LifecycleInitializationResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None
```

A duplicate initialization must not create another initial state or duplicate history.

### 7.4 Initialization Requirements

Initialization must:

1. Verify project existence through `ProjectExistenceQueryPort`.
2. Reject duplicate initialization.
3. Resolve the applicable approved and active policy.
4. Establish `INITIATION` and `ACTIVE`.
5. Validate the initial lifecycle state.
6. Persist the policy assignment.
7. Create lifecycle state at version 1.
8. Create an immutable `INITIALIZED` history record.
9. Persist operation identity and outcome.
10. Persist event publication intent through the common EventPublisher infrastructure.

Project creation remains owned by ProjectService.

### 7.5 Initialization Policy Contract

```python
@dataclass(frozen=True)
class LifecycleInitializationDecision:
    initial_phase: ProjectPhase
    initial_status: ProjectOperationalStatus
    policy_reference: LifecyclePolicyReference
```

The initialization policy must not persist lifecycle state.

## 8. Lifecycle Retrieval Contracts

### 8.1 WorkflowStateQueryResult

```python
@dataclass(frozen=True)
class WorkflowStateQueryResult:
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None
```

The result must distinguish:

| Condition | Result |
|---|---|
| Project exists and lifecycle is initialized | Snapshot present, no error |
| Project exists but lifecycle is not initialized | Snapshot absent, `WORKFLOW_NOT_INITIALIZED` |
| Project does not exist | Snapshot absent, `PROJECT_NOT_FOUND` |
| Persistence or consistency failure | Snapshot absent, corresponding structured error |
| Required dependency unavailable | Snapshot absent, corresponding dependency error |

The service must not fabricate a default or partially populated snapshot.

### 8.2 Public Query Operation

```python
def get_workflow_state(
    project_id: str
) -> WorkflowStateQueryResult:
    ...
```

Consumers must inspect the result before using lifecycle state.

WorkflowCoordinator must not interpret an absent snapshot as an initial lifecycle state. TaskService must not infer lifecycle eligibility when lifecycle state is unavailable.

## 9. Transition Request Contracts

### 9.1 LifecycleTransitionRequest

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

### 9.4 Transition Semantics

The target must belong to the correct lifecycle dimension.

The expected version must match the current persisted lifecycle version.

The transition must be validated against the current authoritative state, policy assignment, prerequisites, evidence, cross-dimensional invariants, and terminal restrictions.

A successful transition must be committed atomically.

The public transition methods return `LifecycleTransitionResult` as defined in section 5.7.

A successful no-op is a valid operation outcome and must not increment the lifecycle version or create a false transition history record.

An uncertain outcome must remain `UNKNOWN` until reconciliation establishes what was committed.

## 10. Transition Evaluation Contracts

### 10.1 LifecycleTransitionEvaluationRequest

```python
@dataclass(frozen=True)
class LifecycleTransitionEvaluationRequest:
    project_id: str
    dimension: LifecycleDimension
    target_value: LifecycleValue
    expected_version: int
    reason: str
```

### 10.2 PrerequisiteEvaluation

```python
@dataclass(frozen=True)
class PrerequisiteEvaluation:
    prerequisite_code: str
    requirement_type: PrerequisiteRequirementType
    applicability: PrerequisiteApplicability
    status: PrerequisiteStatus
    description: str
    evidence_references: tuple["LifecycleEvidenceReference", ...]
    policy_reference: LifecyclePolicyReference
    evaluated_at: datetime
```

### 10.3 LifecycleTransitionEvaluationResult

```python
@dataclass(frozen=True)
class LifecycleTransitionEvaluationResult:
    status: LifecycleEvaluationStatus
    project_id: str
    dimension: LifecycleDimension
    target_value: LifecycleValue
    evaluated_version: int
    policy_reference: LifecyclePolicyReference
    prerequisites: tuple[PrerequisiteEvaluation, ...]
    evidence_snapshot_id: str | None
    evaluated_at: datetime
    error: PlatformError | None
```

Evaluation is informational. It does not change lifecycle state, increment its version, reserve state, or authorize a later transition.

The effective transition must repeat the necessary validations against current state and evidence.

## 11. Prerequisite Definition and Evaluation Contracts

### 11.1 PrerequisiteDefinition

```python
@dataclass(frozen=True)
class PrerequisiteDefinition:
    prerequisite_code: str
    target_dimension: LifecycleDimension
    target_value: LifecycleValue
    requirement_type: PrerequisiteRequirementType
    evidence_source: str
    policy_reference: LifecyclePolicyReference
```

Definitions identify business conditions and authoritative evidence sources. They do not contain executable agent instructions.

### 11.2 Applicability Rules

- `MANDATORY` prerequisites always apply to the relevant transition.
- `CONDITIONAL` prerequisites apply when the assigned policy and permitted project configuration determine that they apply.
- Agents cannot select, remove, or waive prerequisites.
- Project configuration cannot override mandatory platform restrictions.
- `UNKNOWN` applicability must not be interpreted as `NOT_APPLICABLE`.

### 11.3 Phase-Specific Prerequisite Categories

| Transition | Required evidence categories |
|---|---|
| INITIATION → REQUIREMENTS | Initial project information and mandatory initiation tasks |
| REQUIREMENTS → ARCHITECTURE | Requirements artifacts, mandatory requirements tasks, applicable approvals |
| ARCHITECTURE → IMPLEMENTATION | Architecture artifacts, mandatory architecture tasks, applicable approvals |
| IMPLEMENTATION → VALIDATION | Completed implementation and integration work, required artifacts, mandatory implementation tasks |
| VALIDATION → DELIVERY | Successful mandatory validations, resolved blocking defects, required evidence, applicable approvals |

Exact mandatory and conditional definitions belong to the approved lifecycle policy catalogue. They must not be hardcoded as undocumented assumptions.

### 11.4 PrerequisiteQuery

```python
@dataclass(frozen=True)
class PrerequisiteQuery:
    project_id: str
    prerequisite_code: str
    lifecycle_dimension: LifecycleDimension
    target_value: LifecycleValue
    expected_workflow_version: int
    policy_reference: LifecyclePolicyReference
```

### 11.5 PrerequisiteEvidence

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

A caller-provided assertion without verifiable source information is insufficient.

### 11.6 PrerequisiteEvaluator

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

The evaluator resolves definitions, queries authoritative information, validates evidence identity and relevance, and preserves evidence references and versions.

It does not modify source-component state.

## 12. Evidence Freshness and Consistency

### 12.1 LifecycleEvidenceReference

```python
@dataclass(frozen=True)
class LifecycleEvidenceReference:
    evidence_id: str
    source_component: str
    source_object_id: str
    source_version: str | None
    observed_at: datetime
```

The reference identifies evidence owned by another component. WorkflowService stores references and evaluation metadata, not copies of complete source artifacts.

### 12.2 EvidenceEvaluationRecord

```python
@dataclass(frozen=True)
class EvidenceEvaluationRecord:
    prerequisite_code: str
    requirement_type: PrerequisiteRequirementType
    applicability: PrerequisiteApplicability
    status: PrerequisiteStatus
    evidence_references: tuple[LifecycleEvidenceReference, ...]
```

### 12.3 LifecycleEvidenceSnapshot

```python
@dataclass(frozen=True)
class LifecycleEvidenceSnapshot:
    evidence_snapshot_id: str
    project_id: str
    evaluated_lifecycle_version: int
    policy_reference: LifecyclePolicyReference
    evaluations: tuple[EvidenceEvaluationRecord, ...]
    created_at: datetime
```

Every effective lifecycle transition must preserve an immutable reference to the evidence snapshot used to authorize it.

### 12.4 Evidence Freshness Requirements

Before applying a transition, WorkflowService must establish that:

1. Required evidence still exists.
2. Its identity and source are verifiable.
3. Exact artifact versions match required versions.
4. Approval decisions apply to those exact versions.
5. Validation results apply to the versions being delivered.
6. No known subsequent modification invalidates the evidence.
7. Required dependencies remain available.

Evidence invalidation must be selective and based on explicit dependencies.

A new artifact version does not inherit approval from an earlier version.

### 12.5 Consistency Boundary

WorkflowService cannot assume a global transaction across independent components.

Evidence adapters must preserve source versions and support source-version verification or an equivalent consistency mechanism where available.

If a required source cannot establish the necessary consistency, WorkflowService must not claim that the evidence is current.

A previously successful evaluation is not permanent authorization to transition.

## 13. Approval and Blocker Contracts

### 13.1 Approval Ownership

ApprovalService remains authoritative for:

- Approval request identity.
- Approval request status.
- Exact artifact version.
- Approval decision.
- Approval history.

WorkflowService must not create or decide approvals.

### 13.2 WAITING_APPROVAL Conditions

A project may enter `WAITING_APPROVAL` only when:

1. The request exists in ApprovalService.
2. It references an exact artifact version.
3. The applicable policy requires the approval.
4. The pending decision prevents a required workflow action.

The existence of any pending approval is insufficient.

A project remains `WAITING_APPROVAL` while at least one required approval still blocks progression.

Resolving one request does not permit return to `ACTIVE` while another required approval remains pending.

### 13.3 Approval Outcomes

| Approval outcome | Required behavior |
|---|---|
| APPROVED | Reevaluate remaining blocking approvals and prerequisites |
| REJECTED | Permit corrective work without authorizing the rejected artifact version |
| CHANGES_REQUESTED | Permit corrections without treating the previous version as approved |
| PENDING | Maintain WAITING_APPROVAL while the request remains blocking |

A pending request that is no longer applicable must be explicitly resolved or cancelled through ApprovalService. Its history remains preserved.

### 13.4 LifecycleBlockerRecord

```python
@dataclass(frozen=True)
class LifecycleBlockerRecord:
    blocker_id: str
    project_id: str
    category: str
    description: str
    evidence_reference: LifecycleEvidenceReference
    status: LifecycleBlockerStatus
    created_at: datetime
    resolved_at: datetime | None
    resolution_reference: str | None
```

Blockers are independent records, not additional project operational statuses.

Multiple blockers may coexist.

### 13.5 Blocker Rules

A project may enter `BLOCKED` only when at least one active blocker prevents ordinary progression and is supported by authoritative evidence.

An agent report alone is insufficient.

A blocker is resolved only when the authoritative source provides sufficient resolution evidence.

Resolving one blocker does not automatically return the project to `ACTIVE`. All progression-blocking blockers must be resolved and remaining workflow conditions reevaluated.

A task-level blocker does not automatically become a project-level blocker.

WorkflowService persists project-level blocker records but does not acquire ownership of the underlying task, artifact, execution, or dependency.

### 13.6 Simultaneous Approval and Blocker Conditions

The approved transition matrix prohibits direct transitions between `WAITING_APPROVAL` and `BLOCKED`.

When an independent blocker appears while a project is `WAITING_APPROVAL`, WorkflowService must preserve the blocker evidence and prevent unsafe progression.

The exact operational-status resolution strategy remains an implementation clarification. It must not be implemented by silently changing the approved transition matrix.

This clarification does not authorize treating a pending approval as resolved or an active blocker as resolved.

## 14. PAUSED, COMPLETED, and CANCELLED

### 14.1 PAUSED

A transition to `PAUSED` requires a trusted and authorized request.

An agent may recommend a pause but cannot authorize or apply it.

While paused:

- No new ordinary workflow tasks may be initiated.
- No new ordinary agent invocations may be initiated.
- No new ordinary project actions may be authorized.
- Explicitly authorized diagnostic and recovery operations remain possible.

### 14.2 Execution Independence

`PAUSED` does not prove that technical executions have terminated.

ExecutionController manages ongoing executions under its own contract.

Unknown execution outcomes remain unknown.

WorkflowService must not report technical termination without authoritative evidence.

### 14.3 Resumption

Only these ordinary transitions are permitted:

- `PAUSED → ACTIVE`
- `PAUSED → CANCELLED`

Resumption requires authorization and reevaluation of lifecycle consistency, platform safety, dependencies, evidence freshness, and task eligibility.

Previous technical executions are not resumed automatically.

### 14.4 COMPLETED Conditions

A transition to `COMPLETED` requires all of the following:

1. Current phase is `DELIVERY`.
2. All mandatory tasks are `COMPLETED`.
3. All mandatory delivery artifacts exist and have identifiable versions.
4. Required approvals correspond to final artifact versions.
5. Mandatory validations completed successfully.
6. No blocking defect remains unresolved.
7. No active blocker prevents delivery.
8. No relevant technical execution has an unresolved uncertain outcome.
9. The applicable delivery procedure is satisfied.

Optional tasks and non-mandatory recommendations do not automatically prevent completion.

A known non-blocking defect may remain only when its acceptance is explicitly authorized and documented.

Completion does not imply production deployment.

### 14.5 CANCELLED

Cancellation requires an authorized operation.

It must:

- Prevent new ordinary project activities.
- Preserve project artifacts and history.
- Preserve task and approval history.
- Preserve blocker records.
- Coordinate technical execution termination through ExecutionController.
- Coordinate workspace and resource handling through their responsible components.

Cancellation does not imply technical termination or data deletion.

Cancellation history must preserve the requesting actor, authorization decision reference, reason, previous phase and status, timestamp, and related termination and cleanup operation references.

## 15. Controlled Lifecycle Correction

### 15.1 Purpose

A controlled correction repairs an incorrect lifecycle state.

It is not an ordinary phase transition and must not be used to bypass the approved transition matrix.

### 15.2 LifecycleCorrectionRequest

```python
@dataclass(frozen=True)
class LifecycleCorrectionRequest:
    project_id: str
    expected_version: int
    correction_operation_id: str
    corrected_phase: ProjectPhase | None
    corrected_status: ProjectOperationalStatus | None
    reason: str
    evidence_references: tuple[LifecycleEvidenceReference, ...]
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
```

At least one corrected lifecycle dimension must be supplied.

### 15.3 LifecycleCorrectionResult

```python
@dataclass(frozen=True)
class LifecycleCorrectionResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    history_record_id: str | None
    error: PlatformError | None
```

### 15.4 Correction Requirements

A correction must:

1. Be initiated through an explicitly authorized platform operation.
2. Pass Orchestrator authorization.
3. Verify the expected lifecycle version.
4. Validate supporting evidence.
5. Preserve the previous state.
6. Create a new immutable history record.
7. Record the authorization decision reference.
8. Preserve reason and evidence references.
9. Be idempotent.
10. Preserve uncertain outcomes for recovery.

A correction must never falsify an approval, artifact version, validation result, or historical event.

A correction affecting `COMPLETED` or `CANCELLED` requires stricter authorization and controls. It must not be represented as an ordinary reopening operation.

## 16. Lifecycle Policy Migration

### 16.1 LifecyclePolicyMigrationRequest

```python
@dataclass(frozen=True)
class LifecyclePolicyMigrationRequest:
    project_id: str
    expected_lifecycle_version: int
    current_policy_reference: LifecyclePolicyReference
    target_policy_reference: LifecyclePolicyReference
    reason: str
    migration_operation_id: str
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
```

### 16.2 LifecyclePolicyCompatibilityIssue

```python
@dataclass(frozen=True)
class LifecyclePolicyCompatibilityIssue:
    code: str
    description: str
    affected_area: str
```

Each issue identifies a concrete compatibility concern affecting the proposed migration.

`code` must be a stable machine-readable identifier. `description` provides an explanatory summary. `affected_area` identifies the relevant lifecycle concern, such as current state, prerequisites, tasks, approvals, artifacts, evidence, or policy assignment.

### 16.3 LifecyclePolicyCompatibilityResult

```python
@dataclass(frozen=True)
class LifecyclePolicyCompatibilityResult:
    status: LifecyclePolicyCompatibilityStatus
    issues: tuple[LifecyclePolicyCompatibilityIssue, ...]
```

The compatibility result is a typed assessment, not an authorization decision.

The following semantics apply:

| Status | Meaning | Migration consequence |
|---|---|---|
| COMPATIBLE | The evaluated target policy is compatible with the current project state and evaluated migration scope. | May proceed to the remaining authorization and migration checks. |
| INCOMPATIBLE | The evaluation establishes one or more conditions that make the proposed migration unsafe or invalid. | Migration must be rejected. |
| REQUIRES_REVIEW | Compatibility cannot be accepted automatically and requires explicit human or authorized policy review. | Must not proceed automatically. |
| UNKNOWN | The evaluation could not establish compatibility because information was unavailable, inconsistent, or insufficient. | Must preserve uncertainty and must not be treated as compatible. |

Additional requirements:

1. An empty `issues` tuple does not independently establish compatibility. The `status` remains authoritative.
2. `COMPATIBLE` is not authorization to migrate.
3. `REQUIRES_REVIEW` does not grant permission to migrate.
4. `UNKNOWN` must never be converted into `COMPATIBLE` by default.
5. An incomplete compatibility evaluation must not be reported as successful.
6. Exact compatibility rules between policy versions remain an implementation clarification.
7. Compatibility evaluation must preserve the target and current policy references used in the assessment.

### 16.4 LifecyclePolicyMigrationResult

```python
@dataclass(frozen=True)
class LifecyclePolicyMigrationResult:
    status: LifecycleOperationStatus
    operation_id: str
    previous_policy_reference: LifecyclePolicyReference
    new_policy_reference: LifecyclePolicyReference | None
    compatibility_result: LifecyclePolicyCompatibilityResult
    error: PlatformError | None
```

The result preserves the typed compatibility assessment even when migration is rejected or cannot be completed.

A populated `new_policy_reference` identifies the policy assignment only when migration has been confirmed successful. It must not be interpreted as proof of migration for `UNKNOWN` outcomes.

### 16.5 Migration Requirements

Migration must:

1. Verify the current policy assignment.
2. Verify that the target policy is approved and eligible for migration.
3. Evaluate compatibility with current lifecycle state.
4. Evaluate effects on outstanding tasks, approvals, artifacts, and evidence.
5. Identify prerequisites that would change.
6. Reject unsafe or ambiguous migrations.
7. Require explicit authorization.
8. Preserve previous assignment and migration history.
9. Apply the new assignment atomically within WorkflowService persistence.
10. Preserve exact policy references used by historical transitions.

Migration must not silently reinterpret previously approved transitions.

It must not automatically invalidate historical evidence or transfer approvals to new artifact versions.

The exact compatibility rules between policy versions remain an implementation clarification.

## 17. Lifecycle History Contracts

### 17.1 LifecycleHistoryRecord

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

    policy_reference: LifecyclePolicyReference
    evidence_snapshot_id: str | None

    authorization_decision_reference: str | None

    correction_operation_id: str | None
    policy_migration_operation_id: str | None

    correlation_id: str
    causation_id: str | None

    recorded_at: datetime
```

History records are immutable.

A correction or policy migration creates a new record rather than modifying previous records.

History must allow reconstruction of the lifecycle state before and after an operation, the governing policy version, evidence used, actor and authorization decision, and operation identity.

### 17.2 LifecycleHistoryQuery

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

Pagination must be deterministic. The stable ordering uses recorded timestamp and history record identifier.

### 17.3 LifecycleHistoryPage

```python
@dataclass(frozen=True)
class LifecycleHistoryPage:
    items: tuple[LifecycleHistoryRecord, ...]
    next_cursor: str | None
```

History retention and archival are governed by platform-wide retention policy.

## 18. Error Contracts

WorkflowService must use stable error identifiers.

The following codes supplement the existing platform error hierarchy.

| Code | Meaning |
|---|---|
| `PROJECT_NOT_FOUND` | Project does not exist |
| `WORKFLOW_NOT_INITIALIZED` | Project has no initialized lifecycle state |
| `WORKFLOW_ALREADY_INITIALIZED` | Lifecycle initialization already exists |
| `INVALID_PROJECT_ID` | Project identifier is invalid |
| `INVALID_OPERATION_CONTEXT` | Required trusted context is missing or invalid |
| `UNSUPPORTED_PHASE` | Requested phase is unsupported |
| `UNSUPPORTED_STATUS` | Requested status is unsupported |
| `INVALID_TRANSITION` | Transition is not permitted |
| `PHASE_PREREQUISITE_UNSATISFIED` | Required phase prerequisite is not satisfied |
| `PREREQUISITE_UNAVAILABLE` | Required prerequisite information cannot be obtained |
| `PREREQUISITE_INCONSISTENT` | Prerequisite evidence is inconsistent |
| `LIFECYCLE_INVARIANT_VIOLATED` | Requested state violates an invariant |
| `TERMINAL_STATE_RESTRICTION` | Operation violates terminal-state restrictions |
| `WORKFLOW_VERSION_MISMATCH` | Lifecycle version differs from expected version |
| `DUPLICATE_OPERATION` | Operation identity has already been used |
| `IDEMPOTENCY_CONFLICT` | Idempotency key reused with different request content |
| `OPERATION_IN_PROGRESS` | Logical operation is still being processed |
| `OPERATION_OUTCOME_UNKNOWN` | Final outcome cannot currently be established |
| `DEPENDENCY_UNAVAILABLE` | Required dependency is unavailable |
| `PERSISTENCE_ERROR` | Known persistence failure occurred |
| `EVENT_PUBLICATION_PENDING` | State committed but event publication remains pending |
| `LIFECYCLE_STATE_INCONSISTENT` | Persisted lifecycle information is inconsistent |
| `HISTORY_QUERY_INVALID` | Lifecycle history query is invalid |
| `LIFECYCLE_POLICY_NOT_FOUND` | Referenced policy version does not exist |
| `LIFECYCLE_POLICY_NOT_APPROVED` | Policy has not received required approval |
| `LIFECYCLE_POLICY_NOT_ACTIVE` | Policy is not eligible for new assignment |
| `LIFECYCLE_POLICY_ASSIGNMENT_MISMATCH` | Project policy assignment differs from expected reference |
| `LIFECYCLE_POLICY_MIGRATION_REJECTED` | Policy migration is not permitted or compatible |
| `PREREQUISITE_NOT_APPLICABLE` | Conditional prerequisite does not apply |
| `EVIDENCE_STALE` | Evidence no longer represents the required source version |
| `EVIDENCE_VERSION_MISMATCH` | Evidence references a different version |
| `EVIDENCE_CONSISTENCY_UNAVAILABLE` | Required evidence consistency cannot be established |
| `EVIDENCE_SNAPSHOT_NOT_FOUND` | Required evidence snapshot cannot be retrieved |
| `BLOCKER_NOT_FOUND` | Referenced blocker does not exist |
| `BLOCKER_STILL_ACTIVE` | Progression-blocking blockers remain active |
| `BLOCKER_EVIDENCE_INVALID` | Blocker evidence is missing or invalid |
| `LIFECYCLE_CORRECTION_REJECTED` | Controlled correction is not permitted |
| `LIFECYCLE_CORRECTION_EVIDENCE_INVALID` | Correction evidence is insufficient or inconsistent |
| `TERMINAL_CORRECTION_REQUIRES_ELEVATED_AUTHORIZATION` | Terminal-state correction requires stricter authorization |
| `COMPLETION_PREREQUISITE_UNSATISFIED` | Mandatory completion conditions are not satisfied |
| `INTERNAL_ERROR` | Unexpected internal failure occurred |

Errors must distinguish business rejection, invalid request, authorization-context failure, dependency failure, persistence failure, concurrency conflict, and uncertain outcome.

Consumers classify errors using stable codes, not human-readable messages.

UNKNOWN must be inspected before retry. Version mismatch requires a fresh state read and a new decision. Invalid transitions must not be retried without changed request or business state.

## 19. Operation and Idempotency Contracts

### 19.1 LifecycleOperationRecord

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

The request fingerprint represents relevant immutable request content and must not contain secret values.

### 19.2 Idempotency Rules

The service must distinguish:

1. Repeated delivery of the same request.
2. Reuse of an operation identifier with different request content.
3. Reuse of an idempotency key with different request content.
4. A new request targeting the current value.
5. A request based on a stale lifecycle version.

### 19.3 Duplicate Request Behavior

- A completed operation returns its recorded result.
- A rejected operation returns its recorded rejection where the idempotency contract requires it.
- An operation still in progress returns an explicit in-progress or unresolved outcome.
- An uncertain operation is inspected before retry.
- A conflicting request using the same identity is rejected.

The service must not execute a second effective transition.

### 19.4 Typed Operation Inspection

Operation inspection must return a result whose type is determined by the operation being inspected.

The operation result is not an arbitrary object.

```python
LifecycleOperationOutcome: TypeAlias = (
    LifecycleInitializationResult
    | LifecycleTransitionResult
    | LifecycleCorrectionResult
    | LifecyclePolicyMigrationResult
)
```

```python
@dataclass(frozen=True)
class LifecycleOperationQuery:
    operation_id: str
```

```python
@dataclass(frozen=True)
class LifecycleOperationQueryResult:
    operation: LifecycleOperationRecord | None
    result: LifecycleOperationOutcome | None
    error: PlatformError | None
```

Consistency requirements:

1. When `operation` is absent, `result` must be absent. The query may return a structured error explaining why the operation cannot be found or inspected.
2. When an operation is known but its outcome is not yet established, `operation` must be present and `result` may be absent. The operation record must preserve its explicit state, including `UNKNOWN` where applicable.
3. When a final typed result is available, `result` must correspond to the operation type recorded in `operation.operation_type`.
4. An implementation must reject or report an inconsistent persisted result rather than coercing it into another result type.
5. A query must not initiate, retry, or otherwise mutate the inspected lifecycle operation.
6. The query must not fabricate a final result from incomplete operation metadata.
7. An operation with an uncertain outcome must remain inspectable until reconciliation establishes its outcome or records that it remains unresolved.

The union is intentionally limited to lifecycle operations that have a defined public result contract. New lifecycle operation types must extend this union explicitly.

## 20. Public WorkflowService Interface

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

    def correct_lifecycle_state(
        self,
        request: LifecycleCorrectionRequest,
        context: TrustedExecutionContext
    ) -> LifecycleCorrectionResult:
        ...

    def migrate_lifecycle_policy(
        self,
        request: LifecyclePolicyMigrationRequest,
        context: TrustedExecutionContext
    ) -> LifecyclePolicyMigrationResult:
        ...
```

The public interface remains focused on lifecycle operations.

Internal policies, repositories, evaluators, and recovery mechanisms are not exposed as public application operations.

## 21. Persistence Interfaces

### 21.1 LifecycleRepository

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

The version check and update must be atomic.

### 21.2 LifecycleHistoryRepository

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

### 21.3 LifecycleOperationRepository

```python
class LifecycleOperationRepository(Protocol):

    def create(self, operation: LifecycleOperationRecord) -> None:
        ...

    def get(self, operation_id: str) -> LifecycleOperationRecord | None:
        ...

    def update(self, operation: LifecycleOperationRecord) -> None:
        ...

    def find_by_idempotency_key(
        self,
        idempotency_key: str
    ) -> LifecycleOperationRecord | None:
        ...
```

Operation updates must preserve identity and request fingerprint.

### 21.4 Policy, Evidence, and Blocker Persistence

WorkflowService owns its policy-assignment records, lifecycle evidence snapshot metadata, and project-level blocker records.

These records must be persisted through internal repository contracts.

WorkflowService must not use these repositories to modify policy definitions or underlying evidence owned by other components.

### 21.5 LifecycleHistoryQueryPort

The history query capability is defined as a read-only internal contract.

```python
class LifecycleHistoryQueryPort(Protocol):

    def get_history(
        self,
        query: LifecycleHistoryQuery
    ) -> LifecycleHistoryPage:
        ...
```

Requirements:

1. The port provides read-only access to lifecycle history.
2. It does not create, update, or delete history records.
3. It does not introduce a second history owner or an independent history store.
4. The existing `LifecycleHistoryRepository` adapter may implement this port directly.
5. If the repository itself is used as the query port, the implementation must preserve the same read-only contract for consumers.
6. The port must not expose database-specific details or persistence mechanisms.

The purpose of this contract is to make the history query dependency explicit without introducing another authoritative component.

### 21.6 WorkflowUnitOfWork

WorkflowService requires a local transaction boundary for lifecycle operations.

The internal Unit of Work contract is:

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

    def __exit__(
        self,
        exc_type,
        exc,
        traceback
    ) -> None:
        ...
```

The Unit of Work coordinates the persistence operations participating in one local WorkflowService transaction.

Its transactional scope includes, as applicable:

- Lifecycle state creation or update.
- Lifecycle version changes.
- Immutable lifecycle history records.
- Lifecycle operation records and outcomes.
- Policy assignment changes.
- Evidence snapshot metadata and references.
- Project-level blocker record changes.
- Transactional Outbox publication intent.

The repositories shown in the protocol identify the minimum core repository dependencies. Policy-assignment, evidence, and blocker repositories may be exposed through additional internal Unit of Work attributes or coordinated by the same transaction implementation.

The concrete composition is an internal implementation detail.

The following requirements apply:

1. The Unit of Work must ensure that all participating local persistence operations share the same transaction boundary.
2. A successful `commit()` confirms that the local transaction was committed.
3. A rollback may be used only when the implementation can establish that the transaction was not committed.
4. If commit outcome cannot be established, the operation must preserve `UNKNOWN` and use recovery rather than assume rollback.
5. A transaction must not be reported as committed before the persistence mechanism confirms the commit.
6. `__exit__` must not silently convert an uncertain commit outcome into a confirmed rollback.
7. Outbox publication intent must participate in the same local transaction as the corresponding lifecycle changes.
8. The Unit of Work does not provide a distributed transaction across other platform components.

The Unit of Work is internal to WorkflowService. It is not exposed through the public `WorkflowService` interface or to WorkflowCoordinator and other consuming components.

### 21.7 Transaction Boundary

Each effective lifecycle operation must atomically persist, as applicable:

1. Current lifecycle state.
2. Incremented lifecycle version.
3. Immutable history record.
4. Operation outcome.
5. Policy assignment changes.
6. Evidence snapshot references.
7. Blocker record changes.
8. Outbox publication intent.

The concrete repository composition uses `WorkflowUnitOfWork` or an equivalent transaction abstraction that preserves all the semantics defined above.

## 22. Dependency Interfaces

### 22.1 ProjectExistenceQueryPort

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

For `EXISTS` and `NOT_FOUND`, `error` must be `None`.

For `UNAVAILABLE` and `INCONSISTENT`, `error` must contain a structured error.

An unavailable dependency must never be translated into `NOT_FOUND`.

### 22.2 TaskLifecycleQueryPort

Provides authoritative task-related prerequisite information.

It must not expose task mutation operations.

### 22.3 ApprovalLifecycleQueryPort

Provides authoritative approval information.

It must not create or decide approvals.

### 22.4 ArtifactLifecycleQueryPort

Provides authoritative artifact and version information.

It must not modify artifact records.

### 22.5 Evidence Consistency Query Ports

Narrow read-only adapters must support source-version verification or an equivalent consistency mechanism where required.

They must not expose source-component internal repositories or persistence structures.

### 22.6 Blocker Integration

Authoritative components may provide blocker evidence and resolution information through trusted integration contracts.

WorkflowService owns project-level blocker records and lifecycle consequences.

The originating component remains authoritative for the underlying business state.

### 22.7 EventPublisher

WorkflowService uses the existing platform EventPublisher abstraction and common Transactional Outbox infrastructure.

It must not introduce a separate event infrastructure.

### 22.8 TrustedExecutionContext

The established trusted platform execution context is reused.

WorkflowService must not construct it from arbitrary request data.

### 22.9 Dependency Direction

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
    +--> Evidence Consistency Ports
    |
    +--> EventPublisher
    |
    +--> WorkflowUnitOfWork
```

TaskService may independently consume a read-only WorkflowService lifecycle query.

The dependency graph must avoid direct circular application-service dependencies.

## 23. Event Integration Contracts

WorkflowService must use the existing EventPublisher abstraction.

The initial event catalogue should support:

- `WorkflowInitialized`
- `ProjectPhaseChanged`
- `ProjectOperationalStatusChanged`
- `LifecyclePolicyMigrated`
- `LifecycleCorrected`

Additional diagnostic or recovery events may be introduced when justified.

Lifecycle events must identify:

- Event identifier.
- Project identifier.
- Lifecycle operation identifier.
- Lifecycle dimension where applicable.
- Previous and new values where applicable.
- Lifecycle version.
- Occurrence timestamp.
- Correlation identifier.
- Causation reference.
- Applicable policy reference.
- Evidence snapshot reference where applicable.

Events must not contain secret values or unnecessary personal information.

Lifecycle state changes and outbox publication intent must be persisted consistently.

Events do not authorize operations.

Consumers process events idempotently using `event_id`, preserve lifecycle version information, and detect stale or out-of-order updates.

## 24. Recovery Contracts

### 24.1 Recovery Responsibility

WorkflowService owns inspection and reconciliation of incomplete lifecycle operations.

Recovery is based on persisted state, history, operation records, policy assignments, evidence snapshot references, and outbox information.

### 24.2 LifecycleRecoveryQuery

```python
@dataclass(frozen=True)
class LifecycleRecoveryQuery:
    project_id: str | None = None
    operation_id: str | None = None
    page_size: int = 100
```

### 24.3 LifecycleRecoveryItem

```python
@dataclass(frozen=True)
class LifecycleRecoveryItem:
    operation_id: str
    project_id: str
    state: LifecycleOperationState
    requires_reconciliation: bool
    reason: str
```

### 24.4 LifecycleRecoveryResult

```python
@dataclass(frozen=True)
class LifecycleRecoveryResult:
    inspected_count: int
    reconciled_count: int
    unresolved_count: int
    unresolved_items: tuple[LifecycleRecoveryItem, ...]
```

### 24.5 Recovery Rules

Recovery must:

1. Inspect incomplete operation records.
2. Inspect current lifecycle state.
3. Inspect lifecycle history.
4. Inspect idempotency records.
5. Inspect policy assignment.
6. Inspect evidence snapshot references.
7. Inspect event publication state.
8. Reconcile only when persisted evidence establishes the outcome.
9. Preserve UNKNOWN when the outcome cannot be established.
10. Avoid duplicate history records and transitions.
11. Report unresolved inconsistencies.

A timeout does not establish rollback.

Recovery must not automatically convert an inconsistent lifecycle state into `ACTIVE`.

An unresolved technical execution must not be treated as terminated.

WorkflowService recovers its own data and operations. PlatformLifecycleManager coordinates platform-wide recovery but does not modify WorkflowService persistence directly.

## 25. Authorization and Security Requirements

WorkflowService is not an authorization service.

Orchestrator remains responsible for effective authorization.

State-changing operations require trusted execution context preserving:

- Authenticated actor identity.
- Authorized operation identity.
- Project scope.
- Correlation information.
- Relevant authorization decision reference.

Agents and Director may propose lifecycle changes. They must not establish their own actor identity, supply trusted authorization context, bypass Orchestrator validation, or apply lifecycle transitions directly.

Lifecycle requests, results, history, and events must not contain secret values, encryption keys, credentials, or unnecessary sensitive personal information.

Emergency Stop restrictions cannot be bypassed.

## 26. Transaction and Consistency Semantics

### 26.1 Local Atomicity

Within WorkflowService, each effective lifecycle operation must atomically persist the applicable state, version, history, operation outcome, policy assignment changes, evidence snapshot references, blocker changes, and outbox publication intent.

The operation must not expose a partially committed lifecycle transition.

The transaction is coordinated through `WorkflowUnitOfWork` or an equivalent internal abstraction satisfying section 21.6.

### 26.2 External Evidence

No global transaction is assumed across WorkflowService and other application components.

External evidence is evaluated through authoritative query ports and source-version references.

Where a source supports conditional validation or version pinning, the adapter must use that capability.

Where the source cannot establish required consistency, WorkflowService must preserve uncertainty and avoid claiming that evidence is current.

### 26.3 Concurrency

Ordinary lifecycle transitions, correction, and policy migration use optimistic concurrency.

A concurrent lifecycle update must prevent an operation from applying against an obsolete lifecycle snapshot.

A successful non-mutating evaluation does not reserve state.

### 26.4 Version Semantics

The lifecycle version starts at 1 after initialization.

Each effective lifecycle state change increments the version by exactly one.

A valid no-op does not increment the version.

A rejected operation does not increment the version.

A confirmed non-committed failure does not increment the version.

An UNKNOWN operation must be reconciled before its version effect can be determined.

Policy version and lifecycle version are independent.

### 26.5 No Global Compensation

A committed lifecycle transition is not automatically reversed because a later component operation fails.

Recovery inspects persisted state and authoritative evidence.

Unknown outcomes must not trigger blind retries.

## 27. Operational Limits and Query Constraints

The implementation must define bounded limits for:

- Lifecycle history page size.
- Operation inspection page size.
- Recovery inspection batch size.
- Reason and description lengths.
- Query time ranges.
- Dependency query timeouts.

Limits are configurable through Configuration Management.

Configuration must not silently modify lifecycle business rules.

## 28. Architectural Constraints

The following constraints are mandatory:

1. WorkflowService is the sole authoritative owner of project lifecycle state.
2. Phase and operational status are independent dimensions.
3. ProjectService owns project identity and administrative information.
4. WorkflowCoordinator coordinates progression but does not own lifecycle rules.
5. TaskService owns task state and task transition rules.
6. ApprovalService owns approval decisions.
7. Orchestrator owns effective authorization and central operational authority.
8. WorkflowService validates and applies lifecycle transitions.
9. Lifecycle mutations require optimistic concurrency.
10. Lifecycle history is immutable.
11. Local state, history, operation records, and outbox intent are persisted consistently.
12. Cross-component operations do not assume a global transaction.
13. Unknown outcomes remain explicit until reconciled.
14. No prerequisite is satisfied without authoritative evidence.
15. No agent directly applies lifecycle transitions.
16. No component accesses WorkflowService persistence directly.
17. WorkflowService reuses common EventPublisher and Transactional Outbox infrastructure.
18. WorkflowService does not introduce competing authorization or event infrastructure.
19. No circular application-service dependency is introduced.
20. Emergency Stop restrictions cannot be bypassed.
21. Controlled corrections and policy migrations require explicit authorization.
22. Historical lifecycle decisions retain their policy and evidence references.
23. Lifecycle transition operations return the typed `LifecycleTransitionResult`.
24. Lifecycle operation inspection uses the explicit `LifecycleOperationOutcome` union.
25. Local persistence operations use one consistent transaction boundary, implemented through `WorkflowUnitOfWork` or an equivalent abstraction.
26. History query access remains read-only and does not introduce a second history owner.
27. Policy migration compatibility is represented by a typed result and must not be inferred from an unstructured string.

## 29. Open Implementation Clarifications

The approved lifecycle policies are not reopened by the following implementation clarifications.

### 29.1 Simultaneous Approval and Blocker Conditions

The exact operational-status resolution strategy for a project already in `WAITING_APPROVAL` when an independent blocker appears must be defined.

The approved transition matrix remains unchanged.

### 29.2 Evidence Consistency Mechanism

Source-version validation, conditional reads, or version-pinning mechanisms must be defined for each relevant evidence adapter.

The implementation must not claim atomic cross-component consistency where none exists.

### 29.3 Conditional Prerequisite Configuration

The exact schema, validation, precedence, and activation rules for project-level conditional prerequisite configuration must align with Configuration Management.

Agents must not modify the effective prerequisite set directly.

### 29.4 Blocker Registration and Resolution Integration

Trusted integration contracts through which authoritative components submit blocker evidence and resolution information must be defined.

Underlying business state remains owned by the source component.

### 29.5 Approval and Blocker Reconciliation

The event/query strategy for reconciling pending approvals and active blockers must be defined without direct service-database access or duplicated business ownership.

### 29.6 Policy Migration Compatibility

Precise compatibility rules between policy versions must be defined.

Migration must fail safely when compatibility cannot be established.

The compatibility contract is now explicitly typed. The detailed compatibility algorithm, issue catalogue, and policy-version comparison rules remain implementation clarifications.

### 29.7 Lifecycle Initialization Coordination

The exact coordination and recovery flow between ProjectService creation and WorkflowService initialization must be finalized consistently with the existing ownership boundaries.

### 29.8 History Retention

History retention, archival, and export remain subject to platform-wide retention policy.

### 29.9 Unit of Work Implementation

The concrete repository composition, transaction lifecycle, and persistence adapter implementation for `WorkflowUnitOfWork` must be defined consistently with the platform persistence architecture.

The internal contract and atomicity requirements are established by this specification. This clarification does not permit multiple independent commits for one effective lifecycle operation.

### 29.10 Operation Outcome Serialization

The persistence representation and reconstruction mechanism for the `LifecycleOperationOutcome` union must be defined.

The implementation must preserve operation type, result type, and schema/version compatibility. It must not persist an untyped arbitrary object as the authoritative operation result.

## 30. Implementation Readiness

Before WorkflowService implementation begins, the following documentation must be aligned:

1. This consolidated interface specification.
2. The WorkflowService architecture design.
3. The WorkflowService test strategy.
4. The WorkflowCoordinator interface.
5. The evidence-consistency mechanism.
6. Conditional prerequisite configuration contracts.
7. Blocker integration contracts.
8. Correction and policy migration authorization paths.
9. Existing persistence, Outbox, idempotency, and recovery contracts.

No implementation may introduce competing lifecycle authority in WorkflowCoordinator, Orchestrator, TaskService, or another component.

The implementation must also preserve the typed contracts and transaction semantics defined in this specification.

## 31. Conclusion

This specification establishes the consolidated public and internal contracts required to implement WorkflowService as the authoritative owner of project lifecycle state.

It incorporates the approved lifecycle policies WP-01 through WP-17 and the previous interface clarifications.

The central contract boundary is:

**WorkflowCoordinator requests and coordinates lifecycle progression. WorkflowService validates and applies lifecycle changes. Orchestrator authorizes and controls the operation.**

The resulting contracts preserve the separation between project administration, lifecycle state, task state, approval decisions, artifact versions, logical workflow coordination, technical execution, and platform operational authority.

The specification also establishes explicit typed outcomes for lifecycle transitions, operation inspection, and policy migration compatibility, together with a defined internal transaction boundary and read-only history query contract.

Implementation must follow the approved policies and must not infer success from missing, unavailable, stale, inconsistent, or uncertain evidence.