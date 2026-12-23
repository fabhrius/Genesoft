# WorkflowService Test Strategy

**Document:** `docs/05-quality/workflow-service-test-strategy.md`  
**Version:** 0.2  
**Date:** 2026-12-22  
**Status:** Approved  
**Component:** WorkflowService  
**Related interface:** `docs/04-specifications/workflow-service-interface.md` v0.3  
**Related design:** `docs/03-architecture/workflow-service-design.md` v0.1

---

## 1. Purpose

This document defines the test strategy for WorkflowService.

Its purpose is to verify that WorkflowService:

- Correctly owns and enforces project lifecycle state.
- Applies the approved lifecycle phases and status transitions.
- Evaluates prerequisites using approved policies and configuration.
- Maintains evidence freshness and exact artifact-version references.
- Handles approvals, blockers, pauses, completion, and cancellation consistently.
- Supports controlled lifecycle corrections and policy migrations.
- Preserves consistency across lifecycle state, history, operations, policy assignments, evidence references, blockers, and Outbox intent.
- Handles concurrency, idempotency, failures, and uncertain outcomes safely.
- Recovers its own persisted state without unsafe retries or fabricated certainty.
- Exposes the public contracts defined in the WorkflowService interface.

This strategy is aligned with the approved lifecycle decisions WP-01 through WP-17.

It does not introduce new lifecycle rules or modify component ownership.

## 2. Scope

### 2.1 In scope

Testing covers:

1. Initial lifecycle state.
2. Ordinary phase progression.
3. Prohibited backward transitions and phase re-entry.
4. Skipped-phase restrictions.
5. Status transition matrix.
6. Terminal lifecycle statuses.
7. Cross-dimensional phase/status invariants.
8. Phase-specific prerequisites.
9. Evidence freshness and invalidation.
10. Approval-dependent lifecycle transitions.
11. Blocker management.
12. Pause and resumption behavior.
13. Completion conditions.
14. Cancellation behavior.
15. Controlled lifecycle corrections.
16. Lifecycle policy versioning and migration.
17. Recovery and uncertain outcomes.
18. Public interface contracts.
19. Transaction boundaries and persistence consistency.
20. Concurrency and idempotency.
21. Event publication and Outbox integration.
22. Authorization and security boundaries.
23. Integration and system behavior.

### 2.2 Out of scope

The following responsibilities are not owned by WorkflowService and must not be tested as if they were its responsibilities:

- Project identity and administrative information owned by ProjectService.
- Task lifecycle and task transition rules owned by TaskService.
- Approval decisions owned by ApprovalService.
- Technical execution lifecycle owned by ExecutionController.
- Agent invocation lifecycle owned by AgentManager.
- Workflow progression coordination owned by WorkflowCoordinator.
- Effective authorization owned by Orchestrator.
- Event delivery and consumer processing owned by the event infrastructure.
- Artifact creation, versioning, and storage owned by ArtifactRepository.
- Resource reservation and accounting owned by ResourceManager.
- Workspace lifecycle and isolation owned by WorkspaceManager.
- Platform-wide startup, readiness, and shutdown owned by PlatformLifecycleManager.

WorkflowService tests may use fakes or contract-compatible test implementations of these dependencies to verify its own behavior.

They must not duplicate the internal tests of those components.

## 3. Ownership and dependency boundaries

### 3.1 WorkflowService authority

WorkflowService is the sole authoritative owner of:

- Project lifecycle phase.
- Project lifecycle status.
- Valid lifecycle transitions.
- Lifecycle prerequisites.
- Lifecycle history.
- Lifecycle version.
- Lifecycle policy assignment.
- Lifecycle evidence snapshots and references.
- Project-level blockers.
- Controlled lifecycle corrections.
- Lifecycle policy migration.
- Its own persistence consistency and recovery.

Tests must verify that no other component can directly modify these records.

### 3.2 WorkflowCoordinator boundary

WorkflowCoordinator coordinates workflow progression and delegates operations to the appropriate components.

Tests must verify that WorkflowService does not:

- Implement workflow orchestration.
- Directly activate or execute tasks.
- Invoke agents.
- Execute tools.
- Control technical executions.
- Make approval decisions.
- Perform actions belonging to other components.

### 3.3 Orchestrator boundary

Orchestrator retains effective authorization authority.

WorkflowService must only accept operations supported by the trusted execution and authorization context defined in its interface.

Tests must verify that:

- An agent cannot directly authorize a lifecycle operation.
- A request cannot obtain additional privileges by modifying its public fields.
- A caller cannot impersonate another actor by supplying arbitrary identity information.
- Authorization evidence is associated with the operation being evaluated.
- Missing, invalid, inconsistent, or unavailable trusted context is handled safely.

### 3.4 Dependency isolation

Tests must use the public ports and interfaces.

No test should require WorkflowService to access another component's database or internal repository.

A test that succeeds only through direct database access across component boundaries is invalid.

## 4. Test principles

The following principles apply to all test levels.

### 4.1 Determinism

Tests must produce deterministic results.

External dependencies must be replaced with controlled test doubles wherever practical.

Time, identifiers, policy versions, artifact versions, and failure conditions must be controllable.

### 4.2 Explicit evidence

Tests must distinguish between:

- Evidence that a condition is satisfied.
- Evidence that a condition is not satisfied.
- Evidence that is missing.
- Evidence that is unavailable.
- Evidence that is inconsistent.
- Evidence whose outcome is unknown.

Missing or unavailable evidence must never be interpreted as proof of satisfaction.

### 4.3 No fabricated outcomes

Tests must verify that WorkflowService does not report a successful transition when the actual outcome cannot be established.

An uncertain operation must remain explicitly uncertain until recovery or authoritative evidence establishes its outcome.

### 4.4 Immutable history

Tests must verify that historical lifecycle records are not silently overwritten or deleted by ordinary operations.

Corrections must produce auditable records.

### 4.5 No unsafe automatic recovery

Tests must verify that recovery does not:

- Blindly repeat non-idempotent operations.
- Infer success from a timeout.
- Infer rollback from a missing response.
- Replace unknown state with an assumed state.
- Automatically restore a project to ACTIVE.
- Discard conflicting evidence.

### 4.6 Contract-first testing

Public interface tests must verify the exact types, semantics, and constraints defined by:

`docs/04-specifications/workflow-service-interface.md` v0.3.

Internal implementation details must not become accidental public contracts.

## 5. Test levels

### 5.1 Unit tests

Verify individual domain rules and application-service behavior.

Examples:

- Initial state construction.
- Transition validation.
- Prerequisite evaluation.
- Evidence freshness.
- Status invariants.
- Policy compatibility evaluation.
- Idempotency checks.
- Lifecycle version validation.

Unit tests should avoid real persistence and external services.

### 5.2 Contract tests

Verify:

- Public request and response types.
- Result status and payload consistency.
- Typed operation outcomes.
- Query-port semantics.
- Trusted execution context requirements.
- Policy compatibility result semantics.
- Unit of Work behavior.
- Error representation and uncertainty semantics.

### 5.3 Persistence tests

Verify:

- Repository correctness.
- Atomic persistence.
- Optimistic concurrency.
- Lifecycle history immutability.
- Operation tracking.
- Policy assignment consistency.
- Evidence-reference consistency.
- Blocker consistency.
- Outbox intent persistence.
- Recovery after interruption.

Persistence tests must use the actual persistence implementation, including SQLite when applicable.

### 5.4 Integration tests

Verify WorkflowService together with contract-compatible implementations of:

- ProjectExistenceQueryPort.
- LifecycleRepository.
- LifecycleHistoryRepository.
- LifecycleOperationRepository.
- LifecyclePolicyRepository.
- Evidence and prerequisite query ports.
- Approval query ports.
- Blocker persistence.
- WorkflowUnitOfWork.
- EventPublisher or its transactional integration.

External components may be represented by controlled fakes.

### 5.5 System tests

Verify complete lifecycle scenarios through the public WorkflowService interface.

System tests must include realistic combinations of:

- Phases.
- Statuses.
- Prerequisites.
- Approvals.
- Evidence.
- Blockers.
- Policy versions.
- Concurrent requests.
- Failures and recovery.

### 5.6 Non-functional tests

Verify relevant performance, reliability, concurrency, security, and recovery characteristics.

These tests must remain within the MVP architecture and must not introduce external infrastructure as a prerequisite.

## 6. Test fixtures and controlled dependencies

### 6.1 Project fixtures

Provide projects with:

- Valid project identifiers.
- Existing and non-existing project records.
- Consistent and inconsistent query results.
- Unavailable ProjectService responses.

### 6.2 Lifecycle fixtures

Support construction of workflow states with configurable:

- Phase.
- Status.
- Lifecycle version.
- Assigned policy version.
- Evidence references.
- Active blockers.
- Lifecycle history.

Fixtures must be capable of representing valid and deliberately inconsistent states for recovery tests.

### 6.3 Policy fixtures

Provide immutable policy versions with:

- Mandatory prerequisites.
- Conditional prerequisites.
- Required approvals.
- Required evidence.
- Phase progression rules.
- Completion conditions.
- Applicable migration rules.

Tests must distinguish DRAFT, APPROVED, ACTIVE, SUPERSEDED, and RETIRED policy versions.

### 6.4 Evidence fixtures

Evidence fixtures must include:

- Artifact identity.
- Exact artifact version.
- Evidence type.
- Validation result.
- Validation timestamp.
- Dependency references.
- Availability and consistency state.

### 6.5 Approval fixtures

Approval fixtures must support:

- PENDING.
- APPROVED.
- REJECTED.
- CHANGES_REQUESTED.

Every approval must be associated with the exact artifact version it evaluates.

### 6.6 Blocker fixtures

Blockers must support:

- ACTIVE.
- RESOLVED.

Each active blocker must have an identifiable authoritative evidence source.

### 6.7 Failure injection

Tests must be able to simulate failures at relevant persistence and integration boundaries, including:

- Failure before transaction commit.
- Failure during persistence.
- Failure after commit but before response delivery.
- Outbox publication interruption.
- Repository unavailability.
- Inconsistent query responses.
- Concurrent lifecycle modifications.
- Process interruption during recovery.

The test infrastructure must distinguish a known failure from an unknown outcome.

## 7. Public interface contract tests

### 7.1 LifecycleTransitionResult

Verify the definition and semantics of `LifecycleTransitionResult`:

```python
@dataclass(frozen=True)
class LifecycleTransitionResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    transition: LifecycleTransition | None
    error: PlatformError | None
```

The following combinations must be verified.

#### SUCCESS

- A valid resulting workflow snapshot is present.
- A transition record is present when a real transition occurred.
- A successful no-op may return the existing snapshot without a transition record.
- No error is present.

#### REJECTED

- No transition is reported.
- An error explaining the rejection is present.
- A snapshot may be present if it was reliably obtained.
- A fabricated or speculative snapshot is prohibited.

#### FAILED

- No successful transition is reported.
- An error is present.
- A snapshot may be present only if it is based on reliable evidence of the observed state.

#### UNKNOWN

- The final operation outcome cannot currently be established.
- An error may be present or absent according to the interface contract.
- Any supplied snapshot or transition must be explicitly based on reliable observed evidence.
- UNKNOWN must not be converted into SUCCESS or FAILED merely because the request timed out.

Test invalid combinations and verify they are rejected by the implementation or contract validation.

### 7.2 LifecycleOperationOutcome

Verify that operation outcomes use the typed outcome representation defined in interface v0.3.

Tests must establish that:

- Each outcome variant is distinguishable.
- The outcome cannot be represented by an arbitrary untyped object.
- The original operation identity is preserved.
- The operation's status and outcome payload are consistent.
- An UNKNOWN outcome remains distinguishable from a known failure.
- Historical operation records are not silently rewritten during recovery.

### 7.3 LifecycleOperationQueryResult

Verify that:

- The result field is typed as `LifecycleTransitionResult | None`.
- A missing result is distinguishable from a completed operation with a result.
- An operation that has not reached a final state is not represented as a completed operation.
- An UNKNOWN operation remains queryable.
- Querying an operation does not itself change lifecycle state.

### 7.4 WorkflowUnitOfWork

Verify the internal Unit of Work contract:

```python
class WorkflowUnitOfWork(Protocol):
    lifecycle_repository: LifecycleRepository
    history_repository: LifecycleHistoryRepository
    operation_repository: LifecycleOperationRepository

    def commit(self) -> None: ...
    def rollback(self) -> None: ...

    def __enter__(self) -> "WorkflowUnitOfWork": ...
    def __exit__(self, exc_type, exc, traceback) -> None: ...
```

The implementation may expose additional internal repositories or transaction capabilities required by the design.

The Unit of Work must coordinate the persistence of all records belonging to one WorkflowService transaction, including where applicable:

- Lifecycle state.
- Lifecycle history.
- Operation outcome.
- Policy assignment.
- Evidence snapshot references.
- Blocker changes.
- Outbox publication intent.

Tests must verify:

1. All participating changes commit consistently.
2. A known failure before commit does not leave partial committed state.
3. Rollback does not create a false successful outcome.
4. A commit whose result cannot be established is treated as uncertain.
5. Recovery can inspect the persisted state and operation record.
6. No second independent persistence authority is introduced for history or Outbox intent.
7. The Unit of Work remains an internal WorkflowService contract, not a dependency exposed to WorkflowCoordinator or other consumers.

### 7.5 LifecycleHistoryQueryPort

Verify that the history query contract:

- Provides read-only access.
- Does not mutate lifecycle state.
- Returns historical records in the defined order.
- Preserves immutable historical information.
- Supports the expected query constraints.
- Does not introduce a second history owner or separate persistence store.

If the implementation uses `LifecycleHistoryRepository` as the adapter for this port, tests must verify that the same authoritative records are exposed.

### 7.6 LifecyclePolicyCompatibilityResult

Verify the typed compatibility result:

```python
class LifecyclePolicyCompatibilityStatus(str, Enum):
    COMPATIBLE = "COMPATIBLE"
    INCOMPATIBLE = "INCOMPATIBLE"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    UNKNOWN = "UNKNOWN"


@dataclass(frozen=True)
class LifecyclePolicyCompatibilityIssue:
    code: str
    description: str
    affected_area: str


@dataclass(frozen=True)
class LifecyclePolicyCompatibilityResult:
    status: LifecyclePolicyCompatibilityStatus
    issues: tuple[LifecyclePolicyCompatibilityIssue, ...]
```

Tests must verify:

- COMPATIBLE can proceed only when all other migration conditions are satisfied.
- INCOMPATIBLE prevents automatic migration.
- REQUIRES_REVIEW requires an authorized review and is not automatic permission.
- UNKNOWN preserves uncertainty and cannot be interpreted as COMPATIBLE.
- Issues are structured and associated with the affected area.
- An empty issue list does not independently authorize migration.
- The result is not replaced by an arbitrary string.

Exact compatibility evaluation rules remain subject to the approved policy and implementation contracts.

### 7.7 WorkflowStateQueryResult

Verify that `get_workflow_state` returns `WorkflowStateQueryResult`.

Tests must distinguish:

- Existing state.
- Project not found.
- Unavailable dependency or query.
- Inconsistent information.

A query must not create a workflow state or modify an existing one.

### 7.8 TrustedExecutionContext

Verify that trusted actor and authorization information is supplied through `TrustedExecutionContext`.

Tests must establish that:

- Public operation requests contain operation-specific metadata.
- Trusted actor identity is not accepted from untrusted request fields.
- Context integrity is checked.
- Missing or invalid context prevents unauthorized state changes.
- The same context cannot be used to impersonate another actor.
- Authorization and correlation references remain associated with the operation.

### 7.9 ProjectExistenceQueryPort

Verify the four-state result:

- EXISTS.
- NOT_FOUND.
- UNAVAILABLE.
- INCONSISTENT.

Tests must establish:

- EXISTS permits further lifecycle evaluation, not automatic authorization.
- NOT_FOUND produces the appropriate rejection.
- UNAVAILABLE does not imply NOT_FOUND.
- INCONSISTENT does not imply EXISTS or NOT_FOUND.
- No Boolean-only interpretation loses uncertainty or inconsistency.

## 8. Initial lifecycle state — WP-01

A newly initialized project must begin with:

- Phase: `INITIATION`.
- Status: `ACTIVE`.

Tests must verify:

1. Initial state is created exactly once.
2. Repeated initialization does not create duplicate lifecycle records.
3. Initialization is associated with the correct project.
4. Initial policy assignment is valid and traceable.
5. Initial lifecycle history is recorded consistently.
6. An initialization failure does not leave a partially initialized project.
7. Concurrent initialization requests do not create competing initial states.
8. Repeated requests with the same idempotency identity return the appropriate existing operation outcome.

An invalid initial phase or status must be rejected.

## 9. Phase progression — WP-02, WP-03 and WP-04

### 9.1 Ordinary progression

The ordinary progression path is sequential:

`INITIATION → REQUIREMENTS → ARCHITECTURE → IMPLEMENTATION → VALIDATION → DELIVERY`

Tests must verify every valid adjacent transition.

Tests must also verify that a transition is rejected when its prerequisites are not satisfied.

### 9.2 Backward transitions and phase re-entry

Ordinary backward transitions are prohibited.

Ordinary re-entry into a previously completed phase is also prohibited.

Tests must verify that:

- VALIDATION cannot ordinarily transition back to IMPLEMENTATION.
- IMPLEMENTATION cannot ordinarily transition back to ARCHITECTURE.
- DELIVERY cannot ordinarily transition back to VALIDATION.
- A phase cannot be reopened through an ordinary transition request.
- An agent recommendation cannot bypass the restriction.

When an error is found in a later phase, affected artifacts must be revised through the controlled artifact revision, versioning, approval, and revalidation procedure.

The project does not automatically return to an earlier lifecycle phase.

### 9.3 Skipped phases

Ordinary phase skipping is prohibited.

Tests must reject:

- INITIATION → ARCHITECTURE.
- REQUIREMENTS → IMPLEMENTATION.
- ARCHITECTURE → VALIDATION.
- IMPLEMENTATION → DELIVERY.

Any future exception must be represented by an explicit authorized policy.

The implementation must not silently infer permission to skip a phase.

## 10. Status transition matrix — WP-05

The approved status transition matrix is:

| Current status | Permitted next statuses |
|---|---|
| ACTIVE | WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| WAITING_APPROVAL | ACTIVE, BLOCKED, PAUSED, CANCELLED |
| BLOCKED | ACTIVE, PAUSED, CANCELLED |
| PAUSED | ACTIVE, CANCELLED |
| COMPLETED | None |
| CANCELLED | None |

Tests must verify every permitted transition and representative prohibited transitions.

In particular:

- WAITING_APPROVAL → BLOCKED is permitted.
- BLOCKED → WAITING_APPROVAL is not permitted.
- PAUSED → BLOCKED is not permitted.
- PAUSED → WAITING_APPROVAL is not permitted.
- COMPLETED → ACTIVE is not permitted.
- CANCELLED → ACTIVE is not permitted.

A permitted status transition must still satisfy its associated invariants and authorization requirements.

## 11. Terminal statuses — WP-06

`COMPLETED` and `CANCELLED` are terminal and irreversible through ordinary operations.

Tests must verify:

- No ordinary operation reactivates a completed project.
- No ordinary operation reactivates a cancelled project.
- No ordinary operation changes the phase or status of a terminal project.
- Terminal-state history remains immutable.
- Repeated requests do not create additional terminal transitions.
- Exceptional administrative correction is possible only through WP-15 controls.

## 12. Cross-dimensional invariants — WP-07

Phase and status are independent dimensions, but their combinations must satisfy lifecycle invariants.

### 12.1 WAITING_APPROVAL

A project may enter `WAITING_APPROVAL` only when at least one persisted approval request:

- Exists in ApprovalService.
- Is associated with the exact artifact version.
- Is required by the assigned lifecycle policy.
- Is still pending.
- Actually blocks the relevant project action or progression.

### 12.2 BLOCKED

A project may enter `BLOCKED` only when an active, identifiable, verified blocker prevents ordinary progression.

An agent's report alone is insufficient.

### 12.3 PAUSED

A paused project must not start new ordinary project activities.

Pause does not establish that existing technical executions have terminated.

### 12.4 COMPLETED

A project may be completed only in `DELIVERY`, and only when all mandatory completion conditions are satisfied.

### 12.5 CANCELLED

A cancelled project must not perform ordinary lifecycle progression.

### 12.6 Task-level and project-level states

A task-level BLOCKED status does not automatically make the project BLOCKED.

Tests must verify that project-level blockers are evaluated independently.

### 12.7 Simultaneous approval and blocker conditions

Tests must verify that simultaneous approval and blocker conditions are handled through the approved transition strategy.

The implementation must not introduce a prohibited direct transition merely because both conditions exist.

## 13. Phase-specific prerequisites — WP-08

Prerequisites are classified as:

- Mandatory.
- Conditional.

Conditional prerequisites are determined by approved policies and configuration.

Agents cannot decide, waive, or modify prerequisites.

Tests must verify the following candidate prerequisite matrix.

| Transition | Prerequisite areas |
|---|---|
| INITIATION → REQUIREMENTS | Required initial project information and mandatory initiation tasks |
| REQUIREMENTS → ARCHITECTURE | Requirements artifacts, required tasks, and applicable approvals |
| ARCHITECTURE → IMPLEMENTATION | Architecture artifacts, required tasks, and applicable approvals |
| IMPLEMENTATION → VALIDATION | Completed implementation/integration work, required artifacts, and mandatory implementation tasks |
| VALIDATION → DELIVERY | Successful mandatory validations, resolved blocking defects, required evidence, and applicable approvals |

For each transition, test:

1. All mandatory prerequisites satisfied.
2. One mandatory prerequisite missing.
3. One mandatory prerequisite incomplete.
4. Conditional prerequisite applicable and satisfied.
5. Conditional prerequisite applicable but unsatisfied.
6. Conditional prerequisite not applicable.
7. Conditional applicability unavailable.
8. Policy configuration invalid.
9. Agent recommendation attempting to waive a prerequisite.
10. Concurrent changes to prerequisite evidence during evaluation.

Unavailable or inconsistent prerequisite information must not be treated as satisfaction.

The applicability of a conditional prerequisite must be derived from the active policy and its authorized configuration.

## 14. Evidence freshness — WP-09

Evidence must be tied to exact artifact versions.

Tests must verify:

- Evidence references the expected artifact identity.
- Evidence references the exact artifact version.
- Approval evidence is pinned to the approved version.
- Validation evidence matches the versions actually validated.
- A new artifact version invalidates only evidence affected by the changed dependency.
- Unaffected evidence remains valid where dependency analysis establishes that it is unaffected.
- Evidence is rechecked at transition time.
- Missing evidence cannot satisfy a prerequisite.
- Unavailable evidence cannot satisfy a prerequisite.
- Inconsistent evidence cannot satisfy a prerequisite.
- UNKNOWN evidence cannot satisfy a prerequisite.

### 14.1 Selective invalidation

Tests must include:

1. An artifact version changes.
2. A dependent artifact becomes stale.
3. An unrelated artifact remains valid.
4. A validation result refers to an obsolete version.
5. An approval refers to an obsolete version.
6. A dependency relationship changes.
7. Evidence cannot be evaluated because a dependency query is unavailable.

WorkflowService must not assume that every artifact change invalidates every item of evidence.

It must apply the dependency information and freshness rules defined by the approved contracts.

### 14.2 Transition-time revalidation

A prerequisite that was satisfied during an earlier evaluation may no longer be satisfied at transition time.

Tests must verify that WorkflowService rechecks relevant evidence before committing a transition.

## 15. Approval-dependent behavior — WP-10

### 15.1 Entering WAITING_APPROVAL

Tests must verify that a project enters `WAITING_APPROVAL` only when a real, persisted, required, pending approval blocks progress.

A proposed approval request that has not been persisted by ApprovalService is insufficient.

### 15.2 Multiple approvals

When multiple approvals block progression:

- All relevant approvals must be resolved before the project returns to ACTIVE.
- Resolving one approval does not clear other pending approvals.
- The project remains WAITING_APPROVAL while at least one blocking approval remains pending.

### 15.3 Approval outcomes

| Approval outcome | Expected lifecycle behavior |
|---|---|
| APPROVED | Return to ACTIVE when no other blocking condition remains |
| REJECTED | Return to ACTIVE when authorized correction can proceed; rejected version is not approved |
| CHANGES_REQUESTED | Return to ACTIVE when authorized correction can proceed; old version is not approved |
| PENDING | Remain WAITING_APPROVAL |

Tests must verify that approval of one artifact version does not authorize a different version.

### 15.4 Obsolete approval requests

An obsolete approval request must be explicitly cancelled or resolved through ApprovalService.

Its historical record must be preserved.

WorkflowService must not silently delete or ignore it.

### 15.5 Technical execution independence

A project entering WAITING_APPROVAL does not prove that technical executions have stopped.

Tests must verify that WorkflowService does not fabricate execution termination or directly control ExecutionController.

## 16. Blocker management — WP-11

### 16.1 Blocker record

A blocker must contain sufficient information to identify and verify it, including:

- `blocker_id`.
- Project reference.
- Category and description.
- Authoritative evidence source/reference.
- Creation timestamp.
- Status: ACTIVE or RESOLVED.
- Resolution information when resolved.

### 16.2 Blocker activation

Tests must verify:

- A blocker has an authoritative evidence source.
- A blocker is associated with the correct project.
- An agent report alone does not create a verified blocker.
- An inactive or resolved blocker cannot prevent progression.
- Multiple blockers can coexist.
- A project becomes BLOCKED only when an active blocker actually prevents ordinary progression.

### 16.3 Blocker resolution

Tests must verify:

- A blocker is resolved only with appropriate evidence.
- Resolving one blocker does not clear other active blockers.
- The project returns to ACTIVE only when all project-level blocking conditions have been resolved and the transition is otherwise valid.
- Resolution history is preserved.
- Repeated resolution requests are idempotent where required.

### 16.4 Task-level blockers

Tests must verify that task-level blockers remain owned by TaskService.

They must not automatically become project-level blockers without an explicit WorkflowService evaluation and authoritative evidence.

## 17. Pause and resumption — WP-12

### 17.1 Authorized pause requests

A pause may be requested by:

- The user.
- An authorized administrator.
- An applicable policy requiring human intervention.

An agent may recommend a pause but cannot authorize it.

Tests must verify that unauthorized pause requests are rejected.

### 17.2 Behavior while PAUSED

While paused:

- No new ordinary tasks may be started through project progression.
- No new ordinary agent invocations may be initiated for the project.
- No new ordinary project actions may be authorized through lifecycle progression.
- Explicit diagnostic, query, or recovery operations may proceed when separately authorized.

### 17.3 Existing executions

Tests must verify that:

- Pause does not imply execution termination.
- WorkflowService does not terminate technical executions directly.
- ExecutionController remains responsible for existing executions.
- Unknown execution outcomes remain unknown.

### 17.4 Resumption

Resumption requires authorization and lifecycle reevaluation.

Tests must verify:

- PAUSED → ACTIVE is permitted only when authorized.
- Prerequisites and blockers are reevaluated.
- Outstanding approval conditions are handled consistently.
- A project is not resumed merely because a timeout elapsed.
- PAUSED → WAITING_APPROVAL and PAUSED → BLOCKED are rejected as direct transitions.

## 18. Completion conditions — WP-13

A project may enter `COMPLETED` only when:

1. Its phase is `DELIVERY`.
2. All mandatory tasks are COMPLETED.
3. Mandatory delivery artifacts and versions exist.
4. Required approvals refer to the final artifact versions.
5. Mandatory validations have succeeded.
6. No blocking defects remain unresolved.
7. No active project-level blockers remain.
8. No relevant technical execution has unresolved uncertainty.
9. The required delivery procedure has been satisfied.

Optional tasks may remain incomplete.

Authorized accepted non-blocking defects may remain when permitted by policy.

Completion does not imply production deployment.

Tests must include:

- Every mandatory condition satisfied.
- Each mandatory condition independently missing.
- Multiple simultaneous missing conditions.
- Optional task incomplete.
- Authorized non-blocking defect.
- Blocking defect unresolved.
- Final artifact version changed after approval.
- Validation evidence stale.
- Relevant execution UNKNOWN.
- Delivery procedure incomplete.
- Concurrent change during completion evaluation.

The completion operation must recheck all relevant conditions before committing.

## 19. Cancellation — WP-14

### 19.1 Authorization

Cancellation may be requested by the user or an authorized administrator.

An agent may recommend cancellation but cannot authorize it.

### 19.2 Cancellation behavior

Tests must verify that cancellation:

- Prevents new ordinary project activities.
- Does not delete project artifacts.
- Preserves task history.
- Preserves approval history.
- Preserves blocker history.
- Coordinates technical execution handling through ExecutionController.
- Coordinates workspace and resource handling through their respective owners.
- Does not claim that unknown executions have terminated.
- Does not bypass recovery requirements.

### 19.3 Cancellation record

The cancellation record must preserve:

- Reason.
- Actor.
- Authorization reference.
- Timestamp.
- Previous phase.
- Previous status.
- Cancellation operation reference.
- Related operation references where applicable.

### 19.4 Failure and uncertainty

Tests must verify:

- A repeated cancellation request does not create duplicate terminal transitions.
- Partial external cleanup does not imply cancellation rollback.
- UNKNOWN technical executions remain explicitly unresolved.
- Cancellation does not imply resource release or workspace cleanup.
- Recovery preserves the cancellation outcome and associated uncertainty.

## 20. Controlled lifecycle corrections — WP-15

Corrections are exceptional administrative operations, not ordinary lifecycle transitions.

Tests must verify that:

1. The operation requires explicit authorization.
2. The correction includes a reason.
3. The previous state is recorded.
4. The corrected state is recorded.
5. The actor and authorization decision are recorded.
6. Relevant evidence is retained.
7. The timestamp and operation identity are retained.
8. The correction is idempotent where required.
9. Historical lifecycle records are never overwritten.
10. The correction is auditable.
11. Direct database modification is not exposed as an operational correction mechanism.
12. Terminal-state corrections receive stricter authorization and validation.

A correction must not be used to bypass normal prerequisites or conceal an earlier failure.

Tests must verify that a correction cannot silently fabricate approvals, validations, task completion, or execution termination.

## 21. Lifecycle policy versioning and migration — WP-16

### 21.1 Policy immutability

Policy versions are immutable.

Tests must verify the permitted policy states:

- DRAFT.
- APPROVED.
- ACTIVE.
- SUPERSEDED.
- RETIRED.

Only an APPROVED policy may be activated.

An ACTIVE policy version cannot be modified in place.

### 21.2 Project policy assignment

Each project retains its assigned policy version.

Tests must verify that:

- The assigned version is identifiable and immutable.
- Activating a new policy does not automatically change existing projects.
- New projects receive the appropriate active policy version.
- Historical lifecycle decisions remain traceable to the policy version used at the time.

### 21.3 Explicit migration

Migration must be explicit and authorized.

Tests must verify:

- The source policy version is recorded.
- The target policy version is recorded.
- Compatibility is evaluated.
- Potential effects are identified.
- Required authorization is obtained.
- The project assignment is changed consistently.
- Historical decisions remain associated with their original policy version.
- A failed migration does not leave a partial assignment.

### 21.4 Compatibility outcomes

Test all four typed statuses:

| Compatibility status | Expected behavior |
|---|---|
| COMPATIBLE | Migration may proceed if all other conditions are satisfied |
| INCOMPATIBLE | Migration is rejected |
| REQUIRES_REVIEW | Migration requires authorized review |
| UNKNOWN | Migration cannot proceed automatically |

Tests must verify that:

- UNKNOWN is never interpreted as COMPATIBLE.
- REQUIRES_REVIEW does not grant implicit authorization.
- INCOMPATIBLE cannot be overridden by an ordinary migration request.
- A compatibility result is tied to the exact source and target policy versions.
- Compatibility issues remain inspectable and traceable.

### 21.5 Migration idempotency and concurrency

Tests must verify:

- Repeating the same migration request does not create duplicate migrations.
- Two concurrent migrations cannot silently overwrite each other.
- A stale lifecycle version causes the appropriate concurrency outcome.
- A migration with an unknown commit result remains uncertain until recovery.
- The source assignment remains recoverable and auditable.

## 22. Recovery — WP-17

### 22.1 Recovery classification

Recovery must distinguish:

1. Recoverable conditions with sufficient evidence.
2. Unknown outcomes requiring reconciliation.
3. Business decisions requiring authorized intervention.

### 22.2 Ownership

Tests must verify the recovery boundaries:

- WorkflowService recovers its own state and persistence.
- WorkflowCoordinator coordinates workflow-level recovery.
- Orchestrator retains authorization authority.
- PlatformLifecycleManager coordinates platform-wide recovery.
- Each component retains responsibility for its own persistence and internal recovery.

### 22.3 Recovery safety

Tests must verify:

- No blind retry of non-idempotent operations.
- Timeout does not prove termination.
- Missing response does not prove rollback.
- Missing records do not prove that an operation never occurred.
- Unknown outcomes remain explicitly unknown.
- Recovery does not overwrite historical state.
- Recovery does not automatically set projects to ACTIVE.
- Conflicting evidence requires reconciliation.
- Unresolved business decisions remain blocked pending authorized intervention.

### 22.4 Recovery evidence

Recovery records must preserve:

- Original operation.
- Detected inconsistency.
- Observed state.
- Supporting evidence.
- Recovery classification.
- Decision and authorization reference.
- Recovery result.
- Related operation references.

### 22.5 Interruption scenarios

Test process interruption:

- Before transaction start.
- During state modification.
- Before commit.
- During commit.
- After commit but before response.
- After Outbox intent commit but before publication.
- During recovery itself.

The expected result must be based on persisted evidence, not assumptions about where the interruption occurred.

## 23. Transaction consistency and persistence

### 23.1 Atomicity

Verify that lifecycle state, history, operation outcome, policy assignment, evidence references, blocker changes, and Outbox intent are persisted consistently within the appropriate WorkflowService transaction boundary.

Tests must verify that a failure does not leave a combination that violates the transaction's consistency requirements.

### 23.2 Rollback

Verify that:

- Known failures before commit leave no partial committed transaction.
- Rollback preserves previously committed history.
- Rollback does not erase an earlier successful operation.
- Rollback is not assumed when commit outcome is uncertain.

### 23.3 Commit uncertainty

If the commit result cannot be established:

- The operation must not be reported as a confirmed failure.
- The operation must not be reported as confirmed success without evidence.
- The outcome must remain UNKNOWN as appropriate.
- Recovery must inspect persisted state and operation records.

### 23.4 Outbox integration

WorkflowService must persist its event publication intent consistently with the associated lifecycle transaction.

Tests must verify:

- No event intent is committed for a transaction that definitively rolled back.
- A committed lifecycle transition has the corresponding publication intent where required.
- Publication interruption does not erase the intent.
- Repeated delivery does not duplicate consumer effects when consumers implement idempotency.
- WorkflowService does not assume exactly-once event delivery.
- Event delivery does not grant authorization.
- WorkflowService does not implement the event infrastructure's delivery or retry responsibilities.

## 24. Concurrency and optimistic versioning

Tests must verify that lifecycle updates use the lifecycle version and concurrency rules defined by the interface.

Scenarios include:

1. Two simultaneous valid transitions from the same version.
2. A transition racing with a pause request.
3. A transition racing with cancellation.
4. A transition racing with blocker activation.
5. A transition racing with evidence invalidation.
6. A transition racing with policy migration.
7. Two simultaneous correction requests.
8. A query during a transition.
9. A retry using a stale lifecycle version.

Expected behavior:

- Conflicting updates must not silently overwrite one another.
- Only a valid transition based on the current authoritative version may commit.
- A stale request receives the appropriate conflict or rejection result.
- The resulting state and history remain consistent.
- Unknown commit outcomes remain distinguishable from known concurrency rejection.

## 25. Idempotency

Verify idempotency for operations where the interface defines or requires it.

At minimum, cover:

- Initial lifecycle creation.
- Repeated transition requests.
- Operation recovery.
- Blocker resolution.
- Policy migration.
- Controlled corrections.
- Cancellation.
- Repeated requests after response loss.

Tests must distinguish:

- Repeating the same operation with the same idempotency identity.
- Submitting a new operation with a different identity.
- Reusing an idempotency identity with conflicting payloads.

A conflicting payload must not silently reuse a previous operation result.

## 26. Lifecycle history and auditability

Tests must verify:

- Every successful lifecycle transition produces the required history record.
- History identifies previous and resulting phase/status.
- History identifies the operation.
- Actor and authorization references are preserved where applicable.
- Policy version is traceable.
- Evidence references are traceable.
- Rejected and failed operations are represented according to the operation-history contract.
- Corrections preserve the original record and append the correction.
- Policy migrations preserve both source and target references.
- Historical records cannot be modified through ordinary public operations.

History queries must not alter state.

## 27. Security and authorization tests

Test:

- Missing trusted execution context.
- Invalid trusted context.
- Expired or otherwise invalid authorization evidence where applicable.
- Unauthorized actor.
- Agent attempting to authorize a lifecycle operation.
- Caller attempting to impersonate another actor.
- Unauthorized policy activation.
- Unauthorized policy migration.
- Unauthorized correction.
- Unauthorized pause.
- Unauthorized cancellation.
- Unauthorized resumption.
- Unauthorized terminal-state correction.
- Direct database access attempts across component boundaries.

The expected behavior is rejection or safe failure without unauthorized lifecycle mutation.

Sensitive data must not be exposed through lifecycle history, operation errors, or diagnostic information.

## 28. Query behavior

Queries must be read-only.

Tests must verify:

- Querying a missing project does not initialize it.
- Querying a workflow state does not create history.
- Querying history does not mutate lifecycle state.
- Querying an operation does not change its status.
- Query results distinguish unavailable and inconsistent dependencies.
- Query results do not present stale evidence as current without identifying its version.
- Querying during concurrent updates produces a consistent result or an explicitly defined uncertainty.

## 29. Error handling

Verify consistent handling of:

- Invalid requests.
- Invalid phase transitions.
- Invalid status transitions.
- Missing prerequisites.
- Stale lifecycle versions.
- Missing projects.
- Unavailable dependencies.
- Inconsistent dependency responses.
- Invalid policy versions.
- Incompatible policies.
- Missing evidence.
- Stale evidence.
- Unauthorized operations.
- Persistence failures.
- Commit uncertainty.
- Recovery failures.

Errors must use the platform's structured error conventions.

They must not expose secrets, internal credentials, or sensitive implementation details.

An error response must not misrepresent an UNKNOWN outcome as a known failure.

## 30. Integration test scenarios

The following end-to-end scenarios must be covered.

### 30.1 Successful ordinary lifecycle

Create a project, initialize its lifecycle, satisfy prerequisites, and progress sequentially through all phases to DELIVERY.

Verify lifecycle state, history, policy references, and evidence references after each transition.

### 30.2 Missing prerequisite

Attempt a phase transition with one mandatory prerequisite missing.

Verify rejection and unchanged lifecycle state.

### 30.3 Conditional prerequisite

Evaluate a conditional prerequisite under two policy configurations:

- Applicable.
- Not applicable.

Verify that applicability is determined by policy and configuration, not by agent discretion.

### 30.4 Approval cycle

Enter WAITING_APPROVAL, resolve the approval, and verify return to ACTIVE when no other blocking condition remains.

Repeat with REJECTED and CHANGES_REQUESTED outcomes.

### 30.5 Multiple pending approvals

Create multiple blocking approval requests.

Resolve them individually and verify that the project remains WAITING_APPROVAL until all blocking approvals are resolved.

### 30.6 Blocker lifecycle

Activate multiple project-level blockers, resolve them individually, and verify that the project returns to ACTIVE only when all blocking conditions are resolved.

### 30.7 Pause and resume

Pause an active project, verify that ordinary progression is prevented, and resume it through an authorized operation after reevaluation.

### 30.8 Artifact revision after validation

Revise an artifact after validation.

Verify selective evidence invalidation and that affected approvals or validations cannot satisfy prerequisites for the new version.

### 30.9 Completion

Attempt completion with every mandatory condition satisfied.

Repeat with at least one mandatory condition missing and verify rejection.

### 30.10 Cancellation with active execution

Cancel a project while a technical execution is active.

Verify that WorkflowService records cancellation but does not claim execution termination or directly release resources.

### 30.11 Policy migration

Migrate a project from one approved policy version to another.

Verify compatibility, authorization, assignment consistency, and historical traceability.

### 30.12 Controlled correction

Perform an authorized correction and verify that the original lifecycle history remains unchanged and the correction is auditable.

### 30.13 Recovery after commit uncertainty

Interrupt execution after a commit may have occurred but before the response is delivered.

Verify that the operation is not blindly retried and that recovery determines the result from authoritative evidence.

### 30.14 Event publication interruption

Commit a lifecycle transition and interrupt event publication.

Verify that the Outbox intent remains available for subsequent publication.

### 30.15 Concurrent lifecycle requests

Submit conflicting requests based on the same lifecycle version.

Verify optimistic concurrency and consistent history.

## 31. System-level acceptance scenarios

The system test suite must demonstrate the following properties:

1. A project starts in INITIATION/ACTIVE.
2. Ordinary progression is sequential.
3. Backward transitions and ordinary phase skipping are rejected.
4. All status transitions comply with the approved matrix.
5. Terminal statuses cannot be reopened through ordinary operations.
6. Mandatory and conditional prerequisites are evaluated correctly.
7. Evidence is tied to exact artifact versions.
8. Approval requests are tied to exact artifact versions.
9. Pending approvals block progression only when required and genuinely blocking.
10. Project blockers require authoritative evidence.
11. Task-level blockers are not automatically promoted to project-level blockers.
12. Pause prevents new ordinary activities without fabricating execution termination.
13. Completion requires every mandatory completion condition.
14. Cancellation preserves history and coordinates external cleanup through the owning components.
15. Corrections are authorized, auditable, and non-destructive.
16. Policy versions are immutable and migrations are explicit.
17. Compatibility outcomes are typed and interpreted safely.
18. Recovery preserves unknown outcomes.
19. Lifecycle state and related records remain consistent.
20. Concurrent updates cannot silently overwrite lifecycle state.
21. Queries do not mutate state.
22. WorkflowService does not bypass Orchestrator authorization.
23. WorkflowService does not access other components' databases directly.
24. Event publication intent is persisted consistently with lifecycle changes.

## 32. Non-functional tests

### 32.1 Performance

Measure:

- Lifecycle state queries.
- History queries.
- Prerequisite evaluation.
- Evidence freshness evaluation.
- Transition validation.
- Policy compatibility evaluation.
- Transaction commit time.
- Recovery inspection time.

Performance thresholds must be established through measured MVP workloads and documented before being treated as acceptance criteria.

### 32.2 Reliability

Test repeated execution under:

- Dependency unavailability.
- Persistence interruption.
- Process restart.
- Outbox publication interruption.
- Concurrent requests.
- Recovery interruption.

### 32.3 Data integrity

Verify:

- Lifecycle state references an existing project.
- History references valid lifecycle operations.
- Policy assignments reference valid policy versions.
- Evidence references preserve exact artifact versions.
- Blocker records reference the correct project.
- Operation results preserve their typed outcome.
- No partial transaction violates the defined consistency boundary.

### 32.4 Security

Verify authorization enforcement, trusted context validation, access isolation, and sensitive-data handling.

### 32.5 Maintainability

Tests must verify observable contracts rather than private implementation details wherever practical.

Refactoring internal classes must not require changes to contract tests when public behavior remains unchanged.

## 33. Test data and scenario matrix

The test suite should include representative combinations.

| Dimension | Representative values |
|---|---|
| Phase | INITIATION, REQUIREMENTS, ARCHITECTURE, IMPLEMENTATION, VALIDATION, DELIVERY |
| Status | ACTIVE, WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| Approval | PENDING, APPROVED, REJECTED, CHANGES_REQUESTED |
| Blocker | ACTIVE, RESOLVED |
| Policy | DRAFT, APPROVED, ACTIVE, SUPERSEDED, RETIRED |
| Compatibility | COMPATIBLE, INCOMPATIBLE, REQUIRES_REVIEW, UNKNOWN |
| Project existence | EXISTS, NOT_FOUND, UNAVAILABLE, INCONSISTENT |
| Operation outcome | SUCCESS, REJECTED, FAILED, UNKNOWN |
| Evidence | CURRENT, STALE, MISSING, UNAVAILABLE, INCONSISTENT, UNKNOWN |
| Persistence | SUCCESS, FAILURE, COMMIT_UNKNOWN |
| Concurrency | CURRENT_VERSION, STALE_VERSION, CONFLICT |

Not every possible combination requires a separate test.

Prioritize boundary conditions, invalid combinations, interactions between independent dimensions, and failure scenarios.

## 34. Traceability matrix

The following matrix maps the approved lifecycle decisions to required test coverage.

| Decision | Test coverage |
|---|---|
| WP-01 Initial state | Section 8 |
| WP-02 Sequential progression | Section 9 |
| WP-03 No ordinary backward transition or re-entry | Section 9 |
| WP-04 No ordinary phase skipping | Section 9 |
| WP-05 Status transition matrix | Section 10 |
| WP-06 Terminal statuses | Section 11 |
| WP-07 Cross-dimensional invariants | Section 12 |
| WP-08 Phase-specific prerequisites | Section 13 |
| WP-09 Evidence freshness | Section 14 |
| WP-10 Approval behavior | Section 15 |
| WP-11 Blocker management | Section 16 |
| WP-12 Pause and resumption | Section 17 |
| WP-13 Completion | Section 18 |
| WP-14 Cancellation | Section 19 |
| WP-15 Controlled corrections | Section 20 |
| WP-16 Policy versioning and migration | Section 21 |
| WP-17 Recovery | Section 22 |

Additional interface and infrastructure traceability:

| Contract or concern | Test coverage |
|---|---|
| LifecycleTransitionResult | Section 7.1 |
| LifecycleOperationOutcome | Section 7.2 |
| LifecycleOperationQueryResult | Section 7.3 |
| WorkflowUnitOfWork | Section 7.4 and Section 23 |
| LifecycleHistoryQueryPort | Section 7.5 and Section 26 |
| LifecyclePolicyCompatibilityResult | Section 7.6 and Section 21 |
| WorkflowStateQueryResult | Section 7.7 |
| TrustedExecutionContext | Section 7.8 and Section 27 |
| ProjectExistenceQueryPort | Section 7.9 |
| Concurrency and lifecycle version | Section 24 |
| Idempotency | Section 25 |
| Outbox integration | Section 23.4 |
| Query behavior | Section 28 |
| Error handling | Section 29 |
| Integration scenarios | Section 30 |
| System acceptance | Section 31 |

## 35. Test execution strategy

### 35.1 Development cycle

During development:

1. Run unit tests for the changed domain or application behavior.
2. Run relevant contract tests.
3. Run persistence tests when persistence behavior changes.
4. Run integration tests for affected dependencies.
5. Run the complete WorkflowService suite before merging significant changes.

### 35.2 Regression testing

Any change to:

- Lifecycle transitions.
- Status invariants.
- Prerequisite evaluation.
- Evidence freshness.
- Approval handling.
- Blocker handling.
- Policy migration.
- Recovery.
- Transaction boundaries.
- Public interfaces.

must trigger the relevant regression tests.

Changes to shared lifecycle contracts should trigger the complete WorkflowService contract suite.

### 35.3 Failure-injection testing

Failure-injection tests must run regularly and whenever transaction, persistence, or recovery behavior changes.

They must verify the distinction between known failure and unknown outcome.

### 35.4 Test isolation

Tests must not depend on execution order or external state.

Persistent test data must be isolated and cleaned up safely.

A failed cleanup must not affect other test runs.

## 36. Acceptance criteria

The WorkflowService implementation is acceptable for the MVP only when:

1. All mandatory unit tests pass.
2. All public contract tests pass.
3. All persistence consistency tests pass.
4. All required integration scenarios pass.
5. All system-level acceptance scenarios pass.
6. All WP-01 through WP-17 decisions have traceable test coverage.
7. UNKNOWN outcomes are handled without unsafe assumptions.
8. Transaction boundaries preserve the defined consistency requirements.
9. Optimistic concurrency prevents silent overwrites.
10. Idempotency requirements are satisfied.
11. Lifecycle history and audit records remain consistent.
12. Authorization boundaries are enforced.
13. No direct cross-component database access is required.
14. No unresolved critical or high-severity defects remain in lifecycle correctness, authorization, persistence integrity, or recovery.

Performance thresholds must be documented from measured MVP workloads before performance acceptance is declared.

## 37. Deferred implementation details

The following details may be refined during implementation without changing the approved lifecycle decisions:

- Exact test framework and fixture libraries.
- Exact repository and database test setup.
- Exact performance thresholds.
- Exact policy compatibility algorithms.
- Exact evidence dependency evaluation algorithms.
- Exact structured error codes where not already defined by shared contracts.
- Exact fault-injection mechanisms.
- Exact test data volume for stress testing.

Any refinement must preserve the contracts and lifecycle decisions documented here.

A proposed change that alters an approved lifecycle rule, component ownership boundary, or public interface must follow the project's normal review and approval process.

## 38. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | Previous version | Approved | Initial WorkflowService test strategy |
| 0.2 | 2026-12-22 | Proposed | Consolidated strategy aligned with interface v0.3 and approved WP-01 through WP-17 decisions |

---

**End of document.**