# WorkflowService — Interface Specification: Lifecycle Policy Consolidation Amendment

**Project:** AI-Software-Development-Team  
**Document type:** Interface Specification Amendment  
**Version:** 0.1  
**Date:** 2026-12-22  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-lifecycle-policy-interface-amendment.md`

---

## 1. Purpose

This document consolidates the approved lifecycle policies WP-01 through WP-17 into the existing WorkflowService interface specification.

It supplements:

- `docs/04-specifications/workflow-service-interface.md`
- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-service-lifecycle-policies.md`
- `docs/03-architecture/workflow-service-lifecycle-policies-amendment.md`

The existing interface specification remains the primary contract document.

This amendment does not replace or shorten the existing specification. It introduces the additional contracts and normative clarifications required to implement the approved lifecycle policies.

Where this amendment conflicts with the original interface specification, this amendment takes precedence for the affected contract.

## 2. Scope and Decision Status

The following approved decisions are incorporated:

| Decision | Subject | Status |
|---|---|---|
| WP-01 | Initial lifecycle state | APPROVED |
| WP-02 | Forward phase transitions | APPROVED |
| WP-03 | Backward and repeated phase transitions | APPROVED |
| WP-04 | Skipped phase transitions | APPROVED |
| WP-05 | Operational-status transition matrix | APPROVED |
| WP-06 | Terminal status semantics | APPROVED |
| WP-07 | Cross-dimensional invariants | APPROVED |
| WP-08 | Phase-specific prerequisites | APPROVED |
| WP-09 | Prerequisite evidence freshness | APPROVED |
| WP-10 | WAITING_APPROVAL semantics | APPROVED |
| WP-11 | BLOCKED semantics | APPROVED |
| WP-12 | PAUSED semantics | APPROVED |
| WP-13 | COMPLETED conditions | APPROVED |
| WP-14 | CANCELLED conditions | APPROVED |
| WP-15 | Controlled lifecycle corrections | APPROVED |
| WP-16 | Policy version activation and retention | APPROVED |
| WP-17 | Recovery of inconsistent lifecycle state | APPROVED |

The amendment defines interface-level consequences of these decisions.

It does not invent detailed prerequisite definitions, approval requirements, or project-specific policies that have not been approved.

## 3. Existing Contract Sections Affected

The following sections of `workflow-service-interface.md` must be consolidated with this amendment.

| Existing section | Required consolidation |
|---|---|
| 4. Enumerations | Confirm approved lifecycle values and add policy and blocker enums. |
| 5. Core Data Contracts | Extend lifecycle snapshots and transition history references. |
| 7. Initialization Contracts | Require explicit policy assignment. |
| 9. Transition Request Contracts | Clarify ordinary transition restrictions. |
| 10. Transition Evaluation Contracts | Include policy and evidence snapshot information. |
| 12. Transition Policy Contracts | Define approved policy version semantics. |
| 13. Prerequisite Evaluation Contracts | Add mandatory/conditional definitions and evidence freshness contracts. |
| 14. Lifecycle History Contracts | Preserve evidence and correction references. |
| 16. Public WorkflowService Interface | Add policy migration and controlled correction operations. |
| 18. Error Contracts | Add policy, evidence, blocker, and correction errors. |
| 20. Recovery Contracts | Align recovery with the approved uncertainty rules. |
| 22. Dependency Interfaces | Add narrow evidence-consistency and blocker integration contracts. |
| 23. Transaction and Consistency Semantics | Clarify cross-component evidence consistency. |
| 28. Open Decisions | Close approved decisions and retain only genuinely unresolved implementation details. |

The existing contracts for project existence, trusted execution context, idempotency, EventPublisher, and local persistence remain applicable.

## 4. Lifecycle Transition Policies

### 4.1 Phase Transition Matrix

The ordinary forward progression is strictly sequential:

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

A future exception mechanism would require a separately approved policy and explicit authorization.

### 4.2 Operational-Status Transition Matrix

The approved matrix is:

| Current status | Permitted target statuses |
|---|---|
| ACTIVE | WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| WAITING_APPROVAL | ACTIVE, BLOCKED, PAUSED, CANCELLED |
| BLOCKED | ACTIVE, PAUSED, CANCELLED |
| PAUSED | ACTIVE, CANCELLED |
| COMPLETED | None |
| CANCELLED | None |

The matrix defines permitted candidates, not automatic authorization.

Every transition must additionally satisfy its applicable business conditions, evidence requirements, and trusted authorization context.

Direct ordinary transitions between `WAITING_APPROVAL` and `BLOCKED` are prohibited in both directions.

### 4.3 Terminal Statuses

`COMPLETED` and `CANCELLED` are terminal.

Ordinary phase and status transition operations must reject changes from either terminal status.

Exceptional correction is permitted only through the dedicated controlled correction contract in section 12.

### 4.4 Cross-Dimensional Invariants

The lifecycle invariant validator must enforce:

- `WAITING_APPROVAL` requires at least one pending approval that actually blocks workflow progression.
- `BLOCKED` requires at least one active, verified blocker.
- `PAUSED` prevents initiation of new ordinary workflow activities.
- `COMPLETED` requires phase `DELIVERY` and satisfaction of all completion conditions.
- `CANCELLED` prohibits ordinary workflow progression.

A task-level blocker does not automatically imply a project-level blocker.

A paused or cancelled project does not imply that technical executions have terminated.

## 5. Lifecycle Policy Version Contracts

### 5.1 LifecyclePolicyStatus

Add the following enumeration:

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

An immutable policy version must never be modified after publication.

A change requires a new version.

### 5.2 LifecyclePolicyReference

```python
@dataclass(frozen=True)
class LifecyclePolicyReference:
    policy_id: str
    policy_version: str
```

This identifies one immutable policy definition.

The policy reference is not an authorization capability.

### 5.3 LifecyclePolicyAssignment

```python
@dataclass(frozen=True)
class LifecyclePolicyAssignment:
    project_id: str

    policy_reference: LifecyclePolicyReference

    assigned_at: datetime

    assignment_operation_id: str
```

Every initialized project must have exactly one effective lifecycle policy assignment.

The assignment is immutable during ordinary project operation.

Changing the assignment requires the explicit migration operation described in section 13.

### 5.4 LifecycleStateSnapshot Extension

The existing `WorkflowStateSnapshot` must include:

```python
policy_reference: LifecyclePolicyReference
```

This identifies the policy version governing the project's lifecycle.

The lifecycle state version and policy version are independent:

- Lifecycle version changes when an effective lifecycle state change occurs.
- Policy version identifies the rules governing the project.

A policy migration must be explicitly recorded and must not silently rewrite historical lifecycle decisions.

### 5.5 Initialization

The initial state remains:

```python
initial_phase = ProjectPhase.INITIATION
initial_status = ProjectOperationalStatus.ACTIVE
```

Initialization must resolve and persist the applicable approved policy reference.

An uninitialized project has no effective lifecycle policy assignment.

An initialization failure must not leave a partially initialized project represented as successfully initialized.

## 6. Prerequisite Definition Contracts

### 6.1 PrerequisiteRequirementType

```python
class PrerequisiteRequirementType(str, Enum):
    MANDATORY = "MANDATORY"
    CONDITIONAL = "CONDITIONAL"
```

- `MANDATORY`: always required for the applicable transition.
- `CONDITIONAL`: required when the assigned policy and permitted project configuration determine that it applies.

Agents cannot select, remove, or waive prerequisites.

Project configuration cannot override mandatory platform restrictions.

### 6.2 PrerequisiteDefinition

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

The definition identifies the business condition, its target transition, its requirement type, and its authoritative evidence source.

It does not contain executable agent instructions.

The policy evaluator resolves whether a conditional prerequisite applies.

### 6.3 PrerequisiteApplicability

```python
class PrerequisiteApplicability(str, Enum):
    REQUIRED = "REQUIRED"
    NOT_APPLICABLE = "NOT_APPLICABLE"
    UNKNOWN = "UNKNOWN"
```

A conditional prerequisite must resolve to one of these outcomes.

`UNKNOWN` must not be interpreted as `NOT_APPLICABLE`.

### 6.4 PrerequisiteEvaluation Extension

The existing `PrerequisiteEvaluation` contract must additionally preserve:

```python
requirement_type: PrerequisiteRequirementType

applicability: PrerequisiteApplicability

policy_reference: LifecyclePolicyReference
```

The existing `PrerequisiteStatus` remains:

- `SATISFIED`
- `NOT_SATISFIED`
- `UNAVAILABLE`
- `INCONSISTENT`
- `UNKNOWN`

An inapplicable conditional prerequisite does not block the transition.

An applicable prerequisite must be satisfied.

Unavailable, inconsistent, and unknown results must never be treated as satisfaction.

### 6.5 Phase-Specific Prerequisites

The policy catalogue must support the approved candidate matrix:

| Transition | Required evidence categories |
|---|---|
| INITIATION → REQUIREMENTS | Initial project information and mandatory initiation tasks. |
| REQUIREMENTS → ARCHITECTURE | Requirements artifacts, mandatory requirements tasks, applicable approvals. |
| ARCHITECTURE → IMPLEMENTATION | Architecture artifacts, mandatory architecture tasks, applicable architecture approvals. |
| IMPLEMENTATION → VALIDATION | Completed implementation and integration work, required artifacts, mandatory implementation tasks. |
| VALIDATION → DELIVERY | Successful mandatory validations, resolved blocking defects, required evidence, applicable approvals. |

The exact mandatory and conditional definitions belong to the approved lifecycle policy catalogue.

They must not be hardcoded as undocumented assumptions in WorkflowService.

## 7. Evidence Freshness and Transition Evidence

### 7.1 EvidenceReference

```python
@dataclass(frozen=True)
class LifecycleEvidenceReference:
    evidence_id: str

    source_component: str

    source_object_id: str

    source_version: str | None

    observed_at: datetime
```

The reference identifies evidence owned by another component.

WorkflowService stores references and evaluation metadata, not copies of complete source artifacts.

### 7.2 EvidenceEvaluationRecord

```python
@dataclass(frozen=True)
class EvidenceEvaluationRecord:
    prerequisite_code: str

    requirement_type: PrerequisiteRequirementType

    applicability: PrerequisiteApplicability

    status: PrerequisiteStatus

    evidence_references: tuple[LifecycleEvidenceReference, ...]
```

### 7.3 LifecycleEvidenceSnapshot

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

The snapshot must identify:

- Applicable policy version.
- Evaluated lifecycle version.
- Evidence references.
- Exact source versions when available.
- Prerequisite evaluation outcomes.
- Evaluation timestamp.

### 7.4 Evidence Freshness Rules

Before applying a transition, WorkflowService must establish that:

1. Required evidence still exists.
2. Its identity and source are verifiable.
3. Exact artifact versions match the required versions.
4. Approval decisions apply to those exact versions.
5. Validation results apply to the versions being delivered.
6. No known subsequent modification invalidates the evidence.
7. Required dependencies remain available.

Evidence invalidation must be selective and based on explicit dependencies.

A new artifact version does not inherit approval from an earlier version.

A changed artifact invalidates only evidence that depends on the affected version or information.

### 7.5 Evidence Consistency Boundary

WorkflowService cannot assume a global transaction across independent components.

The evidence integration contract must therefore support source-version verification and conditional consistency.

Where a source component supports versioned evidence, its adapter must preserve the source version and provide a way to establish whether the evidence remains valid for the transition.

If a required source cannot establish the required consistency, WorkflowService must not claim that the evidence is current.

The transition must be rejected or returned as unavailable/unknown according to the actual outcome.

A previously successful evaluation must never be treated as a permanent authorization to transition.

The exact adapter mechanism for conditional validation or version pinning remains an implementation contract to be finalized with the respective source components.

## 8. Approval Evidence and WAITING_APPROVAL

### 8.1 Approval Evidence Ownership

ApprovalService remains the authoritative owner of:

- Approval request identity.
- Approval request status.
- Exact artifact version.
- Approval decision.
- Approval history.

WorkflowService must not create or decide approvals.

### 8.2 Blocking Approval Evaluation

A pending approval causes `WAITING_APPROVAL` only when:

1. The request exists in ApprovalService.
2. The request references an exact artifact version.
3. The applicable policy requires that approval.
4. The pending decision prevents a required workflow action.

The existence of any pending approval request is insufficient.

### 8.3 Multiple Pending Approvals

A project remains `WAITING_APPROVAL` while at least one required approval still blocks progression.

Resolving one request does not permit a return to `ACTIVE` if another required approval remains pending.

### 8.4 Approval Outcomes

| Approval outcome | Required workflow behavior |
|---|---|
| APPROVED | Reevaluate all remaining blocking approvals and prerequisites. |
| REJECTED | Permit corrective work without authorizing the rejected artifact version. |
| CHANGES_REQUESTED | Permit requested corrections without treating the previous version as approved. |
| PENDING | Maintain WAITING_APPROVAL while the request remains blocking. |

A pending request that is no longer applicable must be explicitly resolved or cancelled through ApprovalService.

Its history must remain preserved.

### 8.5 Simultaneous Approval and Blocker Conditions

The approved transition matrix prohibits direct transitions between `WAITING_APPROVAL` and `BLOCKED`.

The interface must not introduce an implicit exception.

When an independent blocker appears while a project is `WAITING_APPROVAL`, WorkflowService must preserve the blocker evidence and prevent unsafe progression.

The exact operational-status resolution strategy remains an explicit implementation clarification. It must not be implemented by silently changing the approved transition matrix.

## 9. Blocker Contracts

### 9.1 LifecycleBlockerStatus

```python
class LifecycleBlockerStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"
```

### 9.2 LifecycleBlockerRecord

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

A task-level blocker must not automatically become a project-level blocker.

### 9.3 Blocker Rules

A project may enter `BLOCKED` only when at least one active blocker prevents ordinary progression and is supported by authoritative evidence.

An agent report alone is insufficient.

A blocker is resolved only when the authoritative source provides sufficient resolution evidence.

Resolving one blocker does not automatically return the project to `ACTIVE`.

The project may return to `ACTIVE` only when all blockers preventing progression have been resolved and the remaining workflow conditions have been reevaluated.

### 9.4 Blocker Persistence

Blocker records and their history must be persisted by WorkflowService through its own repository boundary.

WorkflowService does not acquire ownership of the underlying task, artifact, execution, or dependency that caused the blocker.

The originating component remains the authoritative source of the evidence.

## 10. PAUSED and CANCELLED Operations

### 10.1 PAUSED

A transition to `PAUSED` requires a trusted and authorized request.

An agent may recommend a pause but cannot authorize or apply it.

While paused:

- No new ordinary workflow tasks may be initiated.
- No new ordinary agent invocations may be initiated.
- No new ordinary project actions may be authorized.
- Explicitly authorized diagnostic and recovery operations remain possible.

### 10.2 Execution Independence

The `PAUSED` state does not prove that technical executions have terminated.

ExecutionController must evaluate ongoing executions and manage their interruption or completion under its own contract.

Uncertain execution outcomes remain uncertain.

WorkflowService must not report technical termination without authoritative evidence.

### 10.3 Resumption

Only these ordinary transitions are permitted:

- `PAUSED → ACTIVE`
- `PAUSED → CANCELLED`

Resumption requires authorization and reevaluation of lifecycle consistency, platform safety, dependencies, evidence freshness, and task eligibility.

Previous technical executions are not resumed automatically.

### 10.4 CANCELLED

Cancellation requires an authorized operation.

It must:

- Prevent new ordinary project activities.
- Preserve project artifacts and history.
- Preserve task and approval history.
- Preserve blocker records.
- Coordinate technical execution termination through ExecutionController.
- Coordinate workspace and resource handling through their responsible components.

Cancellation does not imply technical termination or data deletion.

The cancellation history must preserve:

- Requesting actor.
- Authorization decision reference.
- Reason.
- Previous phase.
- Previous operational status.
- Cancellation timestamp.
- References to related termination and cleanup operations.

## 11. COMPLETED Conditions

A transition to `COMPLETED` must satisfy all of the following:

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

The completion operation must preserve references to the final artifacts, approvals, validation evidence, prerequisite evaluation, and policy version.

## 12. Controlled Lifecycle Correction Contracts

### 12.1 Purpose

A controlled correction is an exceptional operation that repairs an incorrect lifecycle state.

It is not an ordinary phase transition and must not be used to bypass the approved transition matrix.

### 12.2 LifecycleCorrectionRequest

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

The request must identify sufficient evidence to justify the correction.

### 12.3 LifecycleCorrectionResult

```python
@dataclass(frozen=True)
class LifecycleCorrectionResult:
    status: LifecycleOperationStatus

    operation_id: str

    workflow_state: WorkflowStateSnapshot | None

    history_record_id: str | None

    error: PlatformError | None
```

### 12.4 Correction Rules

A correction must:

1. Be initiated through an explicitly authorized platform operation.
2. Pass Orchestrator authorization.
3. Verify the expected lifecycle version.
4. Validate the supporting evidence.
5. Preserve the previous state.
6. Create a new immutable history record.
7. Record the authorization decision reference.
8. Preserve the reason and evidence references.
9. Be idempotent.
10. Preserve the result of uncertain operations for recovery.

A correction must never falsify an approval, artifact version, validation result, or historical event.

A correction affecting `COMPLETED` or `CANCELLED` requires stricter authorization and controls.

It must not be represented as an ordinary reopening operation.

### 12.5 Public Operation

Add the following operation to the WorkflowService application contract:

```python
def correct_lifecycle_state(
    request: LifecycleCorrectionRequest,
    context: TrustedExecutionContext
) -> LifecycleCorrectionResult:
    ...
```

The operation is available only through the authorized platform path.

WorkflowCoordinator does not receive independent authority to invoke it.

## 13. Lifecycle Policy Migration Contracts

### 13.1 Purpose

A project retains its assigned lifecycle policy version during ordinary operation.

Migration to a newer policy requires an explicit authorized operation.

### 13.2 LifecyclePolicyMigrationRequest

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

### 13.3 LifecyclePolicyMigrationResult

```python
@dataclass(frozen=True)
class LifecyclePolicyMigrationResult:
    status: LifecycleOperationStatus

    operation_id: str

    previous_policy_reference: LifecyclePolicyReference

    new_policy_reference: LifecyclePolicyReference | None

    compatibility_result: str

    error: PlatformError | None
```

### 13.4 Migration Requirements

Migration must:

1. Verify the current policy assignment.
2. Verify that the target policy is approved and eligible for activation or migration.
3. Evaluate compatibility with the current lifecycle state.
4. Evaluate effects on outstanding tasks, approvals, artifacts, and evidence.
5. Identify prerequisites that would change.
6. Reject unsafe or ambiguous migrations.
7. Require explicit authorization.
8. Preserve the previous assignment and migration history.
9. Apply the new assignment atomically within WorkflowService persistence.
10. Preserve the exact policy references used by historical transitions.

Migration must not silently reinterpret previously approved transitions.

A migration must not automatically invalidate historical evidence or transfer approvals to new artifact versions.

### 13.5 Public Operation

Add:

```python
def migrate_lifecycle_policy(
    request: LifecyclePolicyMigrationRequest,
    context: TrustedExecutionContext
) -> LifecyclePolicyMigrationResult:
    ...
```

Policy migration is a controlled administrative operation.

It is not a normal workflow action initiated by an agent.

## 14. Lifecycle History Extensions

The existing `LifecycleHistoryRecord` must preserve the following additional information where applicable:

```python
policy_reference: LifecyclePolicyReference

evidence_snapshot_id: str | None

authorization_decision_reference: str | None

correction_operation_id: str | None

policy_migration_operation_id: str | None
```

History records remain immutable.

A correction or policy migration creates a new record rather than modifying previous records.

The existing phase and status policy version fields may be retained for compatibility, but their semantics must be aligned with the immutable project policy assignment.

History must allow reconstruction of:

- The lifecycle state before and after an effective operation.
- The policy version governing the decision.
- The evidence snapshot used.
- The trusted actor and authorization decision.
- The operation that caused the change.

History retention and archival policy remain governed by the platform's general retention decisions.

## 15. Public WorkflowService Interface

The existing public methods remain:

- `initialize_workflow`
- `get_workflow_state`
- `evaluate_transition`
- `request_phase_transition`
- `request_status_transition`
- `get_history`
- `get_operation`

The following methods are added:

```python
class WorkflowService(Protocol):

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

Internal policy repositories, evidence evaluators, blocker repositories, and recovery mechanisms remain internal implementation contracts.

They must not become general-purpose public operations.

The existing generic phase and status transition methods remain the normal mechanism for ordinary transitions.

They must enforce the approved transition matrix and must not be used to bypass correction or policy migration controls.

## 16. Error Contract Extensions

Add the following stable error codes to the existing `WorkflowErrorCode` catalogue:

| Code | Meaning |
|---|---|
| `LIFECYCLE_POLICY_NOT_FOUND` | Referenced policy version does not exist. |
| `LIFECYCLE_POLICY_NOT_APPROVED` | Policy has not received required approval. |
| `LIFECYCLE_POLICY_NOT_ACTIVE` | Policy is not eligible for the requested assignment. |
| `LIFECYCLE_POLICY_ASSIGNMENT_MISMATCH` | Project policy assignment differs from the expected reference. |
| `LIFECYCLE_POLICY_MIGRATION_REJECTED` | Policy migration is not permitted or compatible. |
| `PREREQUISITE_NOT_APPLICABLE` | A conditional prerequisite does not apply. |
| `EVIDENCE_STALE` | Required evidence no longer represents the required source version. |
| `EVIDENCE_VERSION_MISMATCH` | Evidence references a different version from the required version. |
| `EVIDENCE_CONSISTENCY_UNAVAILABLE` | Required evidence consistency cannot be established. |
| `EVIDENCE_SNAPSHOT_NOT_FOUND` | Required evidence snapshot cannot be retrieved. |
| `BLOCKER_NOT_FOUND` | Referenced blocker does not exist. |
| `BLOCKER_STILL_ACTIVE` | One or more progression-blocking blockers remain active. |
| `BLOCKER_EVIDENCE_INVALID` | Blocker evidence is missing or invalid. |
| `LIFECYCLE_CORRECTION_REJECTED` | Controlled correction is not permitted. |
| `LIFECYCLE_CORRECTION_EVIDENCE_INVALID` | Correction evidence is insufficient or inconsistent. |
| `TERMINAL_CORRECTION_REQUIRES_ELEVATED_AUTHORIZATION` | Terminal-state correction requires stricter authorization. |
| `COMPLETION_PREREQUISITE_UNSATISFIED` | One or more mandatory completion conditions are not satisfied. |

These codes supplement rather than replace existing error identifiers.

The mapping to the shared platform error hierarchy remains unchanged.

## 17. Transaction and Consistency Semantics

### 17.1 Local Atomicity

Within WorkflowService, each effective lifecycle operation must atomically persist:

- Updated lifecycle state.
- Incremented lifecycle version.
- Immutable history record.
- Operation outcome.
- Policy assignment changes, when applicable.
- Evidence snapshot references.
- Outbox publication intent.

The operation must not expose a partially committed lifecycle transition.

### 17.2 External Evidence

No global transaction is assumed across WorkflowService and other application components.

External evidence must be evaluated through authoritative query ports and source-version references.

Where the source supports conditional validation or version pinning, the adapter must use that capability.

Where the source cannot establish the required consistency, WorkflowService must preserve the uncertainty and avoid claiming that the evidence is current.

### 17.3 Concurrency

Ordinary lifecycle transitions continue to require `expected_version`.

Policy migration and controlled correction must also use optimistic concurrency.

A concurrent lifecycle update must prevent the operation from applying against an obsolete lifecycle snapshot.

A successful non-mutating evaluation does not reserve the state.

The effective transition must repeat the required validations against the current state.

### 17.4 No Global Compensation

A committed lifecycle transition is not automatically reversed because a later component operation fails.

Recovery must inspect persisted state and authoritative evidence.

Unknown outcomes must not trigger blind retries.

## 18. Recovery Contract Alignment

The existing recovery contracts remain valid with these additional requirements:

1. Policy assignment must be recoverable independently from the current lifecycle state.
2. Evidence snapshot references must remain immutable.
3. A correction operation with an unknown outcome must be inspected before retry.
4. A policy migration with an unknown outcome must be inspected before retry.
5. Blocker resolution must be based on authoritative evidence.
6. An unresolved execution must not be treated as terminated.
7. Recovery must not automatically convert an inconsistent lifecycle state into `ACTIVE`.
8. Historical policy assignments and lifecycle decisions must remain reconstructable.

WorkflowService recovers its own data and operations.

PlatformLifecycleManager coordinates platform-wide recovery but does not modify WorkflowService persistence directly.

## 19. Responsibility Boundaries

| Component | Responsibility |
|---|---|
| WorkflowService | Lifecycle state, policy evaluation, transition rules, blocker records, evidence snapshots, lifecycle history and controlled correction. |
| WorkflowCoordinator | Logical workflow coordination and reactions to persisted events. |
| Orchestrator | Central operational authority and effective authorization. |
| ProjectService | Project identity and administrative information. |
| TaskService | Task state and task transition rules. |
| ApprovalService | Approval requests and decisions. |
| ArtifactRepository | Artifact identity, versions, and integrity. |
| ExecutionController | Technical execution lifecycle and termination evidence. |
| ResourceManager | Resource accounting and reservations. |
| WorkspaceManager | Workspace lifecycle and cleanup. |
| PlatformLifecycleManager | Platform startup, recovery coordination, readiness, and shutdown. |

WorkflowService must use narrow read-only query ports for evidence owned by other components.

It must not directly access their databases or mutate their records.

No event or agent proposal grants lifecycle authority.

## 20. Open Implementation Clarifications

The approved lifecycle policies are not reopened by the following implementation clarifications.

They must be resolved in the corresponding implementation contracts.

### 20.1 Simultaneous Approval and Blocker Conditions

The exact resolution strategy for a project that is already `WAITING_APPROVAL` when an independent blocker appears must be defined.

The approved transition matrix remains unchanged.

### 20.2 Evidence Consistency Mechanism

The source-version validation, conditional read, or version-pinning mechanism must be defined for each relevant evidence adapter.

The implementation must not claim atomic cross-component consistency where none exists.

### 20.3 Conditional Prerequisite Configuration

The exact schema, validation, precedence, and activation rules for project-level conditional prerequisite configuration must be aligned with Configuration Management.

Agents must not modify the effective prerequisite set directly.

### 20.4 Blocker Registration and Resolution Integration

The trusted integration contracts through which authoritative components submit blocker evidence and resolution information must be defined.

The underlying business state remains owned by the source component.

### 20.5 Approval and Blocker Reconciliation

The event/query strategy for reconciling pending approvals and active blockers must be defined without introducing direct service-database access or duplicated business ownership.

### 20.6 Policy Migration Compatibility

The precise compatibility rules between policy versions must be defined.

Migration must fail safely when compatibility cannot be established.

### 20.7 History Retention

History retention, archival, and export remain subject to the platform-wide retention policy.

## 21. Consolidation of the Original Open Decisions

The following original interface specification decisions are now resolved by approved policies:

| Original interface section | Resolution |
|---|---|
| 28.1 Initial lifecycle values | Resolved by WP-01. |
| 28.2 Phase transition matrix | Resolved by WP-02, WP-03 and WP-04. |
| 28.3 Operational-status transition matrix | Resolved by WP-05 and WP-06. |
| 28.4 Cross-dimensional invariants | Resolved by WP-07. |
| 28.5 Phase-specific prerequisites | Resolved at policy level by WP-08. |
| 28.6 Prerequisite evidence freshness | Resolved by WP-09. |
| 28.7 Lifecycle initialization coordination | Existing ownership boundaries retained; implementation details remain subject to the established initialization contract. |
| 28.8 Controlled lifecycle corrections | Resolved by WP-15. |
| 28.9 Policy version retention | Resolved by WP-16. |
| 28.10 History retention | Remains subject to platform-wide retention policy. |

The existing section 28 must be updated accordingly when this amendment is incorporated.

Approved policy decisions must no longer be described as undecided.

## 22. Implementation Readiness

Before WorkflowService implementation begins, the following documentation must be aligned:

1. The main interface specification must incorporate this amendment.
2. The WorkflowService test strategy must cover every approved lifecycle policy.
3. The WorkflowCoordinator interface must be checked for consistency with the finalized WorkflowService contracts.
4. The evidence-consistency mechanism must be specified sufficiently to prevent stale evidence from authorizing transitions.
5. The conditional prerequisite configuration contract must align with Configuration Management.
6. The blocker integration contracts must preserve component ownership.
7. Correction and policy migration authorization paths must be explicit.
8. The existing persistence, Outbox, idempotency, and recovery contracts must remain consistent.

No implementation may introduce competing lifecycle authority in WorkflowCoordinator, Orchestrator, TaskService, or another component.

## 23. Conclusion

This amendment translates the approved lifecycle policies WP-01 through WP-17 into additional WorkflowService interface requirements.

It preserves the existing public service boundary while completing the contracts required for:

- Immutable policy assignment.
- Sequential phase progression.
- Operational-status restrictions.
- Mandatory and conditional prerequisites.
- Version-specific evidence.
- Evidence freshness and consistency.
- Approval and blocker evaluation.
- Pause, completion, and cancellation.
- Controlled lifecycle correction.
- Explicit policy migration.
- Auditable recovery.

WorkflowService remains the sole authoritative owner of project lifecycle state.

WorkflowCoordinator coordinates logical progression but does not implement lifecycle business rules or mutate lifecycle state.

Orchestrator retains effective authorization authority.

The resulting contracts must preserve the separation between lifecycle state, artifact versions, approval decisions, task state, technical execution, and platform operations.

Implementation must follow the approved policies and must not infer success from missing, unavailable, stale, inconsistent, or uncertain evidence.