# WorkflowService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** WorkflowService Test Strategy  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-service-test-strategy.md`

---

## 1. Purpose

This document defines the comprehensive test strategy for the `WorkflowService` component.

It establishes the testing scope, objectives, test levels, test categories, test cases, fixtures, test data, failure scenarios, quality gates, and acceptance criteria required to verify that WorkflowService implements its approved architectural responsibilities and interface contracts correctly.

The strategy is based on:

- `docs/03-architecture/workflow-service-design.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/workflow-service-interface-amendment.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/03-architecture/project-service-design.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/03-architecture/task-service-design.md`
- `docs/04-specifications/task-service-interface.md`
- The platform's established Event Infrastructure contracts.
- The platform's established Orchestrator authorization contracts.

The interface amendment is part of the effective WorkflowService contract for testing purposes.

Where the amendment replaces an existing interface definition, the amended definition is authoritative.

In particular, the test strategy assumes:

1. `get_workflow_state()` returns `WorkflowStateQueryResult`.
2. Operation-specific request metadata remains in the corresponding request objects.
3. `TrustedExecutionContext` is supplied through the trusted platform boundary and is not reconstructed from request data.
4. `ProjectExistenceQueryPort` returns a four-outcome `ProjectExistenceQueryResult`.

The amendment must be incorporated into the consolidated interface before implementation begins. Tests must not validate the superseded signatures as the target contract.

The strategy is intended for the initial Python implementation using SQLite and the platform's existing persistence, EventPublisher, and Transactional Outbox abstractions.

---

## 2. Testing Objectives

The test suite must provide evidence that WorkflowService:

1. Is the sole authoritative owner of project lifecycle state.
2. Maintains phase and operational status as independent lifecycle dimensions.
3. Initializes lifecycle state only for an existing project.
4. Uses an approved initialization policy instead of accepting arbitrary initial values from callers.
5. Retrieves lifecycle state without fabricating defaults.
6. Validates phase and operational-status transitions through their respective policies.
7. Enforces cross-dimensional lifecycle invariants.
8. Evaluates prerequisites using authoritative evidence.
9. Distinguishes unsatisfied, unavailable, inconsistent, and unknown prerequisite outcomes.
10. Applies optimistic concurrency atomically.
11. Preserves lifecycle version semantics.
12. Handles repeated requests and idempotency conflicts safely.
13. Maintains immutable lifecycle history.
14. Persists state, history, operation records, and event publication intent consistently.
15. Reuses the common EventPublisher and Transactional Outbox infrastructure.
16. Preserves uncertain outcomes instead of assuming success or failure.
17. Recovers incomplete operations without creating duplicate transitions or history records.
18. Enforces the trusted execution-context boundary.
19. Does not bypass Orchestrator authorization.
20. Does not introduce direct persistence dependencies on other components.
21. Does not duplicate business rules owned by other application services.
22. Remains compatible with the platform's Emergency Stop restrictions.
23. Exposes sufficiently structured errors and diagnostics for safe operation and recovery.

---

## 3. Testing Scope

### 3.1 In Scope

The test strategy covers:

- Public contract validation.
- Lifecycle enumerations and data structures.
- Initialization.
- Lifecycle state retrieval.
- Phase transitions.
- Operational-status transitions.
- Transition evaluation.
- Phase-specific prerequisite evaluation.
- Cross-dimensional invariants.
- Lifecycle versioning.
- Optimistic concurrency.
- Idempotency and duplicate requests.
- Operation inspection.
- Lifecycle history.
- Persistence repositories.
- UnitOfWork transaction boundaries.
- Event publication intent.
- Event recovery and delivery integration.
- Interrupted operations.
- Unknown outcomes.
- Recovery and reconciliation.
- Trusted execution context.
- Authorization integration.
- Dependency query ports.
- Error classification.
- Configuration limits.
- Observability and diagnostic behavior.
- Architectural dependency rules.
- Component integration.
- Platform-level lifecycle integration.

### 3.2 Out of Scope

The following responsibilities are not tested as WorkflowService business logic:

- Project creation and administrative data management.
- Task creation and task-state transitions.
- Approval creation and approval decisions.
- Artifact creation, versioning, and storage.
- Git operations.
- Agent execution.
- LLM invocation.
- Workflow planning and orchestration decisions.
- Technical process execution.
- Platform startup and shutdown coordination.
- Resource allocation and container management.
- Secret storage and delivery.
- Event infrastructure implementation internals.

These components may be represented by test doubles or integrated through their public contracts.

Their own test strategies remain authoritative for their internal behavior.

### 3.3 Boundary Testing

Tests must verify that WorkflowService consumes external information through its defined interfaces.

WorkflowService must not:

- Read another component's database directly.
- Modify another component's authoritative state.
- Treat a caller's assertion as authoritative evidence.
- Implement another component's business rules.
- Expose infrastructure-specific persistence details through its public interface.

---

## 4. Normative Contract Assumptions

### 4.1 Lifecycle State Ownership

WorkflowService is the sole authoritative owner of:

- Current project lifecycle phase.
- Current project operational status.
- Lifecycle version.
- Lifecycle transition validation.
- Lifecycle history.
- Lifecycle operation records.
- Lifecycle initialization.

ProjectService owns project identity and administrative information.

TaskService owns task state.

ApprovalService owns approval decisions.

WorkflowCoordinator coordinates logical progression but does not implement lifecycle transition policies.

### 4.2 Independent Lifecycle Dimensions

The phase and operational status must be stored and evaluated independently.

The phase values are:

- `INITIATION`
- `REQUIREMENTS`
- `ARCHITECTURE`
- `IMPLEMENTATION`
- `VALIDATION`
- `DELIVERY`

The operational status values are:

- `ACTIVE`
- `WAITING_APPROVAL`
- `BLOCKED`
- `PAUSED`
- `COMPLETED`
- `CANCELLED`

Tests must not assume that every phase can transition to every other phase.

Tests must not assume that every operational status can transition to every other status.

### 4.3 Contract Amendment Precedence

The following amended contracts are mandatory for this strategy.

**Lifecycle state query**

```python
def get_workflow_state(
    self,
    project_id: str
) -> WorkflowStateQueryResult:
    ...
```

**Project existence query**

```python
class ProjectExistenceStatus(Enum):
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

Request metadata and trusted execution context must remain separate.

No additional public `LifecycleOperationContext` parameter or duplicate metadata structure is required.

### 4.4 Explicitly Unresolved Business Rules

The following decisions remain outside the current approved contract:

- Initial lifecycle phase.
- Initial operational status.
- Phase transition matrix.
- Operational-status transition matrix.
- Complete cross-dimensional invariant rules.
- Phase-specific prerequisite definitions.
- Evidence freshness requirements.
- Lifecycle initialization coordination details.
- Controlled lifecycle correction rules.
- Policy-version retention.
- Lifecycle history retention.

Tests depending on these decisions must be parameterized or deferred.

A test must not silently establish a business rule that has not been approved.

---

## 5. Test Levels

The test suite uses the following levels.

| Level | Purpose | Dependencies |
|---|---|---|
| L1 — Unit | Verify individual policies, validators, and domain behavior | No external infrastructure |
| L2 — Component | Verify WorkflowService operations and internal collaboration | In-memory or fake ports |
| L3 — Persistence | Verify repositories, transactions, concurrency, and recovery | Real SQLite test database |
| L4 — Integration | Verify collaboration with other platform components | Contract-compatible adapters |
| L5 — System | Verify end-to-end lifecycle behavior through the authorized platform path | Integrated platform environment |
| L6 — Architecture | Verify ownership, dependency direction, and prohibited coupling | Static inspection and architecture tests |

A test should run at the lowest level capable of verifying the behavior reliably.

Higher-level tests must complement, not replace, unit and component tests.

---

## 6. Test Environment and Infrastructure

### 6.1 Unit-Test Environment

Unit tests should use:

- Isolated test instances.
- Deterministic clocks.
- Deterministic identifier generators where appropriate.
- Fake repositories.
- Fake UnitOfWork implementations.
- Fake dependency query ports.
- Fake EventPublisher implementations.
- Explicit trusted execution contexts.
- Controlled failure injection.

Unit tests must not depend on network access, the user's filesystem, or a running platform installation.

### 6.2 SQLite Integration Environment

Persistence and transaction tests must use a real SQLite database.

Each test must operate on an isolated database or isolated database namespace.

The environment must support:

- Database creation.
- Schema initialization.
- Transaction commit and rollback.
- Connection interruption simulation where feasible.
- Multiple connections for concurrency tests.
- Database integrity checks.
- Cleanup between test cases.

Tests must not use a shared developer database.

### 6.3 Test Configuration

Test configuration must be explicit and isolated.

Production configuration and production secrets must never be loaded by the test suite.

Configuration-dependent limits must be supplied through test configuration.

### 6.4 External Dependencies

External application components should be represented by contract-compatible fakes for unit and component tests.

Integration tests may use their real adapters when the relevant component is available.

A fake must preserve the semantic distinctions of the real contract. It must not simplify an important distinction into a Boolean or generic exception.

For example, a project existence fake must distinguish all four outcomes:

- EXISTS
- NOT_FOUND
- UNAVAILABLE
- INCONSISTENT

---

## 7. Test Data and Fixtures

### 7.1 Lifecycle State Fixtures

Tests should provide valid and invalid `WorkflowStateSnapshot` fixtures.

A valid fixture must include:

- Non-empty project identifier.
- Supported phase.
- Supported operational status.
- Positive lifecycle version.
- Timezone-aware UTC creation timestamp.
- Timezone-aware UTC update timestamp.
- Valid timestamp ordering.
- A phase/status combination permitted by the active test policy.

Because the complete cross-dimensional invariant matrix remains open, general-purpose fixtures must use a policy-defined valid combination rather than assuming one.

### 7.2 Project Fixtures

The project existence fake should support:

- Existing project.
- Nonexistent project.
- Unavailable ProjectService.
- Inconsistent project identity.
- Dependency timeout.
- Recovery after temporary unavailability.

### 7.3 Initialization Policy Fixtures

The initialization policy fake should support:

- Valid initialization decision.
- Policy rejection.
- Policy dependency unavailable.
- Invalid initial phase.
- Invalid initial status.
- Invalid phase/status combination.
- Policy version unavailable.
- Policy evaluation exception.
- Repeated deterministic evaluation.

The test suite must not hardcode an unapproved initial phase or status.

### 7.4 Prerequisite Fixtures

Prerequisite fakes should support:

- SATISFIED.
- NOT_SATISFIED.
- UNAVAILABLE.
- INCONSISTENT.
- UNKNOWN.
- Stale evidence.
- Conflicting evidence.
- Dependency timeout.
- Multiple independent prerequisites.
- Partial dependency responses.

### 7.5 Operation Fixtures

Operation fixtures should cover:

- RECEIVED.
- VALIDATING.
- APPLYING.
- COMPLETED.
- REJECTED.
- FAILED.
- UNKNOWN.

The fixture must preserve the relationship between operation identity, request content, lifecycle state, history, and event publication intent.

### 7.6 Trusted Context Fixtures

Trusted execution contexts must be constructed through test-only trusted factories.

Tests must distinguish:

- Valid authenticated actor.
- Valid authorization decision reference.
- Missing context.
- Invalid context.
- Wrong project scope.
- Wrong operation scope.
- Expired or otherwise invalid authorization context, where supported by the shared platform contract.
- Untrusted caller-supplied actor information.

A request field must never be accepted as a substitute for trusted execution context.

---

## 8. Contract and Data Model Tests

### 8.1 Enumeration Tests

Verify that each lifecycle enumeration exposes exactly the supported values defined by the interface.

Verify that:

- Unknown values are rejected.
- Invalid strings are not silently converted to valid values.
- Phase and status values are not interchangeable.
- Lifecycle operation statuses are distinct from lifecycle operation processing states.
- Evaluation outcomes are distinct from operation outcomes.

### 8.2 WorkflowStateSnapshot Tests

Verify:

1. A non-empty `project_id` is required.
2. `version` must be a positive integer.
3. `current_phase` must be a supported `ProjectPhase`.
4. `operational_status` must be a supported `ProjectOperationalStatus`.
5. Timestamps must be timezone-aware.
6. Timestamps must represent UTC according to the shared contract convention.
7. `updated_at` must not precede `created_at`.
8. The snapshot must satisfy the applicable lifecycle invariants.
9. Mutable data must not be exposed through the snapshot.
10. A snapshot must not contain state owned by other components.

### 8.3 LifecycleTransition Tests

Verify:

- The dimension matches the type of both values.
- A PHASE transition uses phase values.
- An OPERATIONAL_STATUS transition uses status values.
- Previous and new values differ.
- A no-op is not represented as an effective transition.
- Invalid combinations are rejected.

### 8.4 Request Contract Tests

Verify all public request structures.

For each request type, test:

- Required fields.
- Non-empty identifiers.
- Valid expected versions where required.
- Valid reason constraints.
- Optional causation references.
- Idempotency-key format and length constraints.
- Immutable request behavior.
- Correct target enumeration type.

Request metadata must not be treated as authorization information.

### 8.5 Result Contract Tests

Verify:

- Valid status values.
- Required fields for each outcome.
- Correct error/result consistency.
- Absence of fabricated state.
- No partially populated snapshot used as a substitute for an error.
- No successful operation result when the operation is still uncertain.

### 8.6 Amendment Consistency Tests

The consolidated interface must be checked against the approved amendment.

At minimum, automated contract tests must assert:

- `get_workflow_state()` returns `WorkflowStateQueryResult`.
- `WorkflowStateQueryResult` distinguishes successful retrieval and meaningful absence/failure outcomes.
- `ProjectExistenceQueryPort` exposes `get_project_existence()`.
- The project existence result supports all four defined outcomes.
- Request metadata remains in operation-specific requests.
- Trusted execution context is supplied independently.
- No duplicate public `LifecycleOperationContext` parameter is required.

These checks prevent accidental reintroduction of superseded signatures.

---

## 9. Initialization Tests

### 9.1 Successful Initialization

Verify that initialization:

1. Receives a valid request.
2. Receives a valid trusted execution context.
3. Confirms project existence.
4. Obtains initial values from the initialization policy.
5. Validates the initial phase/status combination.
6. Creates lifecycle state at version 1.
7. Creates exactly one INITIALIZED history record.
8. Creates the operation record.
9. Creates event publication intent.
10. Commits the complete initialization transaction.
11. Returns a successful result containing the authoritative initial snapshot.

The actual initial phase and status must be supplied by the approved test policy.

### 9.2 Project Existence Outcomes

Test each project existence outcome independently.

| Project existence result | Expected behavior |
|---|---|
| EXISTS | Initialization may continue |
| NOT_FOUND | Reject with `PROJECT_NOT_FOUND` |
| UNAVAILABLE | Do not initialize; return a dependency failure |
| INCONSISTENT | Do not initialize; report the inconsistency |

For NOT_FOUND, UNAVAILABLE, and INCONSISTENT, verify that no lifecycle state, INITIALIZED history record, or successful initialization event is created.

For UNAVAILABLE and INCONSISTENT, verify that the result is not misrepresented as PROJECT_NOT_FOUND.

### 9.3 Initialization Policy Failures

Verify behavior when:

- Policy evaluation rejects initialization.
- Policy evaluation fails.
- Policy dependency is unavailable.
- Policy returns an unsupported phase.
- Policy returns an unsupported status.
- Policy returns an invalid phase/status combination.
- Policy version is missing or invalid.

No lifecycle state may be created from an invalid initialization decision.

### 9.4 Duplicate Initialization

Verify:

- Repeated identical initialization request.
- Duplicate request while initialization is in progress.
- Duplicate request after successful initialization.
- Duplicate request after a known rejection.
- Duplicate request with conflicting request content.
- Duplicate request with a different idempotency key.
- Same idempotency key with different content.

The service must not create a second initial state or duplicate INITIALIZED history record.

The expected result for duplicate requests must follow the operation and idempotency contract.

### 9.5 Initialization Transaction Failures

Inject failures at each persistence boundary:

1. Before state insertion.
2. During state insertion.
3. Before history insertion.
4. During history insertion.
5. Before operation record persistence.
6. During operation record persistence.
7. Before outbox insertion.
8. During outbox insertion.
9. Before transaction commit.
10. During commit or when commit outcome cannot be established.

For failures with a confirmed rollback, verify that no partial initialization is visible.

For uncertain commit outcomes, verify that the operation is marked or recoverable as UNKNOWN rather than assumed to have failed.

### 9.6 Initialization Idempotency

Verify that repeated delivery of the same logical initialization request:

- Does not create a second lifecycle state.
- Does not create duplicate history.
- Does not create duplicate logical events.
- Returns or exposes the original operation outcome where the contract requires it.
- Preserves the original operation identity.

### 9.7 Initialization Recovery

Verify recovery for:

- Operation persisted but state absent.
- State and history committed but operation outcome incomplete.
- State committed and event publication pending.
- Operation left in APPLYING.
- Operation left in UNKNOWN.
- Database restart during initialization.
- Project dependency unavailable during recovery.

Recovery must inspect persisted evidence before deciding whether initialization succeeded.

It must not repeat initialization blindly.

---

## 10. Lifecycle State Query Tests

### 10.1 Initialized Project

Verify that a valid initialized project returns:

- A non-null snapshot.
- No error.
- The authoritative persisted phase.
- The authoritative persisted operational status.
- The correct lifecycle version.
- The original creation timestamp.
- The latest effective update timestamp.

### 10.2 Uninitialized Project

Verify that an existing project without lifecycle state returns:

- No snapshot.
- `WORKFLOW_NOT_INITIALIZED`.
- No fabricated initial state.

### 10.3 Nonexistent Project

Verify that a nonexistent project returns:

- No snapshot.
- `PROJECT_NOT_FOUND`.

### 10.4 Dependency and Persistence Failures

Verify:

- Project query unavailable where required.
- Database unavailable.
- Database read failure.
- Corrupt persisted record.
- Invalid enumeration value in persistence.
- Invalid timestamp.
- Invalid version.
- Cross-dimensional inconsistency.
- Inconsistent project identity.

No failure may be converted into a successful default snapshot.

### 10.5 Query Immutability

Verify that:

- Returned snapshots cannot modify persisted state.
- Mutating a caller-owned object cannot affect repository data.
- Repeated queries return consistent state when no effective change occurs.

### 10.6 Query Isolation

Verify that querying one project cannot expose another project's lifecycle state.

Verify that project identifiers are correctly scoped in repository queries.

---

## 11. Transition Evaluation Tests

### 11.1 Evaluation Without Mutation

Verify that transition evaluation:

- Reads the current authoritative state.
- Validates the requested lifecycle dimension.
- Evaluates the corresponding policy.
- Evaluates applicable invariants.
- Evaluates required prerequisites.
- Returns a structured evaluation result.
- Does not modify lifecycle state.
- Does not increment the lifecycle version.
- Does not append successful transition history.
- Does not create a successful state-change event.

### 11.2 Evaluation Outcomes

Test all applicable outcomes:

- PERMITTED.
- NOT_PERMITTED.
- PREREQUISITE_UNSATISFIED.
- PREREQUISITE_UNAVAILABLE.
- STATE_INCONSISTENT.
- UNKNOWN.

Verify that each outcome is distinguishable and carries the appropriate structured information.

### 11.3 Phase Evaluation

Verify that phase evaluation delegates to `PhaseTransitionPolicy`.

The permitted transition cases must be supplied by an approved phase transition matrix.

The test suite must not infer the matrix from the ordering of enumeration values.

### 11.4 Operational-Status Evaluation

Verify that operational-status evaluation delegates to `OperationalStatusPolicy`.

The permitted transition cases must be supplied by an approved status transition matrix.

Terminal-status restrictions must be tested according to the approved policy.

### 11.5 Evaluation and Later Application

Verify that a permitted evaluation does not authorize a later transition automatically.

Between evaluation and application:

- Lifecycle state may change.
- Lifecycle version may change.
- Prerequisite evidence may become stale.
- Authorization may change.
- Emergency Stop may become active.

The application operation must revalidate the relevant conditions according to the interface and authorization contracts.

A previously permitted evaluation must never bypass current validation.

---

## 12. Lifecycle Transition Tests

### 12.1 General Transition Validation

Verify that each transition operation checks:

1. Project identity.
2. Current lifecycle state.
3. Target value.
4. Target value type.
5. Current lifecycle version.
6. Transition policy.
7. Required prerequisites.
8. Cross-dimensional invariants.
9. Terminal-state restrictions.
10. Trusted execution context.
11. Applicable authorization restrictions.

### 12.2 Phase Transition Tests

Use a data-driven test suite.

Each approved transition-matrix entry must generate:

- One permitted-transition test.
- One invalid-transition test for representative disallowed edges.
- One stale-version test.
- One prerequisite failure test where applicable.
- One invariant violation test where applicable.
- One persistence consistency test.

The matrix must be supplied by an approved business-rule artifact.

Until that artifact exists, tests must use an explicitly marked temporary test policy and must not be treated as acceptance of the business rules.

### 12.3 Operational-Status Transition Tests

Use a separate data-driven test suite.

Each approved status-matrix entry must generate equivalent positive and negative cases.

Tests must include terminal-state restrictions once the complete approved policy is available.

The phase transition matrix must never be reused as the operational-status matrix.

### 12.4 Cross-Dimensional Invariant Tests

Verify that the invariant validator evaluates the resulting combination of phase and operational status.

The test suite must include:

- A valid combination.
- An invalid combination.
- A transition that would produce an invalid combination.
- A persisted state that is discovered to be inconsistent.
- An unavailable source needed to establish an invariant.
- An unknown invariant evaluation outcome.

The exact combinations must come from the approved invariant definition.

### 12.5 No-Op Transitions

For a valid no-op, verify:

- Current phase/status remains unchanged.
- Lifecycle version remains unchanged.
- `updated_at` remains unchanged.
- No effective transition history record is created.
- No state-change event is published.
- An explicit no-op outcome is returned.

Also verify that a no-op does not conceal:

- A stale expected version.
- An invalid target type.
- An unauthorized operation.
- An invalid current state.
- A terminal-state restriction.

### 12.6 Rejected Transitions

Verify that a rejected transition:

- Does not modify lifecycle state.
- Does not increment lifecycle version.
- Does not create a successful transition history record.
- Does not create a successful state-change event.
- Produces a structured rejection outcome.
- Preserves sufficient operation information for inspection where required.

### 12.7 Known Failed Transitions

For a confirmed non-committed failure, verify that:

- State remains unchanged.
- History remains unchanged.
- Version remains unchanged.
- No successful event is created.
- Operation state records the known failure.

### 12.8 Transition Result Consistency

Verify consistency between:

- Public result.
- Persisted lifecycle state.
- Lifecycle history.
- Operation record.
- Event publication intent.

A SUCCESS result must never be returned when the transition is not durably committed.

An UNKNOWN result must never be converted into SUCCESS or FAILED without reconciliation evidence.

---

## 13. Prerequisite Evaluation Tests

### 13.1 Individual Prerequisite Outcomes

For each prerequisite type, test:

- SATISFIED.
- NOT_SATISFIED.
- UNAVAILABLE.
- INCONSISTENT.
- UNKNOWN.

Verify that the evaluator preserves the source outcome and does not collapse these states into a Boolean.

### 13.2 Authoritative Evidence

Verify that evidence is obtained through the correct public query port.

Examples:

- Task completion through TaskLifecycleQueryPort.
- Approval decision through ApprovalLifecycleQueryPort.
- Artifact existence/version through ArtifactLifecycleQueryPort.
- Project existence through ProjectExistenceQueryPort where required.

Verify that agent-provided claims and WorkflowCoordinator assertions are not accepted as authoritative evidence by themselves.

### 13.3 Dependency Failures

Inject:

- Dependency timeout.
- Connection failure.
- Invalid response.
- Missing required fields.
- Conflicting response.
- Dependency restart.
- Partial response.
- Repeated failure.

Verify correct classification and propagation.

A dependency failure must not be represented as a negative business decision unless an explicitly approved rule defines that behavior.

### 13.4 Multiple Prerequisites

Verify:

- All prerequisites satisfied.
- At least one unsatisfied prerequisite.
- At least one unavailable prerequisite.
- Conflicting prerequisite results.
- Multiple unavailable dependencies.
- Partial evaluation failure.
- Deterministic aggregation of results.

The aggregation behavior must preserve enough detail to identify each failed, unavailable, inconsistent, or unknown prerequisite.

### 13.5 Evidence Freshness

Once evidence freshness rules are approved, test:

- Current evidence.
- Expired evidence.
- Evidence for an older task version.
- Evidence for an older artifact version.
- Evidence for an obsolete approval request.
- Evidence with missing version references.
- Evidence whose validity cannot be established.

Until the freshness rules are approved, tests must validate the generic evidence metadata and uncertainty handling without inventing expiration thresholds.

### 13.6 Revalidation Before Application

Verify that evidence used during evaluation is not assumed valid indefinitely.

Where the contract requires revalidation, the transition operation must obtain or validate current evidence before applying the change.

A stale or unavailable evidence source must not result in an unsupported successful transition.

---

## 14. Lifecycle Versioning and Concurrency Tests

### 14.1 Initial Version

Verify that successful initialization creates lifecycle version 1.

### 14.2 Effective Changes

Verify that every effective lifecycle change increments the version by exactly one.

### 14.3 No-Op and Rejection

Verify that:

- Valid no-op does not increment the version.
- Rejected transition does not increment the version.
- Confirmed non-committed failure does not increment the version.

### 14.4 Version Mismatch

Given persisted version N, submit a transition with expected version N-1.

Verify:

- The transition is rejected.
- The persisted state is unchanged.
- The version remains N.
- No successful history record is created.
- No successful state-change event is created.
- The error is classified as `WORKFLOW_VERSION_MISMATCH`.

### 14.5 Atomic Version Check

Verify that the version comparison and state update occur within the same atomic persistence operation.

A separate read followed by an unconditional update must fail the architectural test.

### 14.6 Concurrent Transitions

Execute two independent transitions against the same project and expected version.

Verify that at most one effective transition succeeds.

The other operation must receive a controlled concurrency outcome or a result determined by the approved idempotency contract.

The test must verify:

- Exactly one effective version increment.
- Exactly one effective transition history record.
- No duplicate successful state-change event.
- No lost update.
- Consistent operation records.

### 14.7 Concurrent Initialization

Submit multiple initialization requests for the same project.

Verify that at most one initial lifecycle state is created.

### 14.8 Concurrent Queries and Updates

Execute queries while transitions are being applied.

Verify that each returned snapshot is internally consistent and represents a valid persisted state.

A query must not return a partially updated combination of phase, status, and version.

### 14.9 Database Locking

Verify behavior under SQLite contention.

Tests must cover:

- Busy database.
- Lock timeout.
- Competing write transactions.
- Transaction retry where explicitly supported.
- Uncertain commit outcome.

A database lock must not cause an unsafe duplicate lifecycle operation.

---

## 15. Idempotency and Duplicate Operation Tests

### 15.1 Identical Request Repetition

Submit the same logical request repeatedly.

Verify that repeated delivery does not create duplicate effective transitions.

### 15.2 Operation ID Reuse

Test:

- Same operation ID with identical request content.
- Same operation ID with different request content.
- Same operation ID after successful completion.
- Same operation ID while processing.
- Same operation ID after rejection.
- Same operation ID with an unknown outcome.

The service must follow the defined operation identity rules and must not silently reinterpret a conflicting request as the original one.

### 15.3 Idempotency Key Reuse

Test:

- Same key and identical content.
- Same key and different content.
- Same key across different projects.
- Same key across different operation types.
- Missing key where required.
- Malformed key.

Conflicting reuse must produce the appropriate `IDEMPOTENCY_CONFLICT` or other defined contract error.

### 15.4 Duplicate Delivery During Processing

Verify that a second delivery while the original operation is in progress:

- Does not execute the same transition independently.
- Does not create duplicate history.
- Does not create duplicate event intent.
- Returns an appropriate in-progress or inspectable result.

### 15.5 Duplicate Delivery After Completion

Verify that the original logical outcome is preserved.

A duplicate request must not increment the lifecycle version again.

### 15.6 Duplicate Delivery After Rejection

Verify that duplicate delivery does not unexpectedly become a successful transition without a new logical request and valid current conditions.

### 15.7 Duplicate Delivery After UNKNOWN

Verify that the service inspects or reconciles the original operation before deciding whether another attempt is safe.

UNKNOWN must never be treated as permission to repeat the transition blindly.

---

## 16. Lifecycle History Tests

### 16.1 Effective Transition History

For each effective lifecycle change, verify that exactly one history record is created.

The record must contain the contractually required information:

- Project identifier.
- Lifecycle dimension.
- Previous value.
- New value.
- Actor identity from trusted context.
- Timestamp.
- Reason.
- Operation identifier.
- Correlation identifier.
- Causation reference where applicable.
- Lifecycle version before and after.
- Applicable policy version where required.

### 16.2 Initialization History

Verify that successful initialization creates exactly one INITIALIZED record.

### 16.3 Immutability

Verify that:

- Existing records cannot be updated through ordinary operations.
- Existing records cannot be deleted through ordinary operations.
- A later transition appends a new record.
- Query results cannot mutate stored history.
- A correction, if introduced later, uses an explicit controlled operation and produces an auditable record.

### 16.4 Rejected and No-Op Requests

Verify that rejected transitions and valid no-ops do not create successful lifecycle transition records.

Diagnostic operation records may still be maintained according to the operation contract.

### 16.5 History Pagination

Verify:

- First page.
- Subsequent pages.
- Empty history.
- Invalid page size.
- Maximum page size.
- Stable ordering.
- Correct project isolation.
- No duplicate records across pages.
- No omitted records under stable pagination conditions.

### 16.6 History Consistency

Verify that every effective lifecycle transition has a corresponding history record and that the record's versions and values agree with the persisted lifecycle state and operation record.

### 16.7 History Recovery

Verify that recovery never silently rewrites or fabricates historical transitions.

An inconsistency between state and history must be reported for controlled investigation or reconciliation according to the recovery contract.

---

## 17. Operation Inspection Tests

### 17.1 Operation Lookup

Verify lookup by:

- Operation identifier.
- Project identifier where supported.
- Operation state.
- Supported query filters.

### 17.2 Operation Outcomes

Verify that inspection distinguishes:

- Completed.
- Rejected.
- Failed.
- In progress.
- Unknown.
- Not found.

### 17.3 Operation Result Consistency

Verify that the operation record agrees with:

- Current lifecycle state.
- History records.
- Idempotency records.
- Event publication state.

### 17.4 Operation Pagination

Verify:

- Default page size.
- Maximum page size.
- Invalid limits.
- Stable ordering.
- Empty result.
- Correct filtering.

### 17.5 Unknown Operation Inspection

Verify that an UNKNOWN operation remains inspectable and retains enough information to support recovery.

The inspection operation must not convert UNKNOWN into a known outcome without authoritative evidence.

---

## 18. Persistence and Transaction Tests

### 18.1 Repository Contract Tests

Verify repository behavior for:

- State creation.
- State retrieval.
- Conditional state update.
- Version comparison.
- History insertion.
- History retrieval.
- Operation creation.
- Operation updates.
- Idempotency lookup.
- Recovery queries.

Repository behavior must preserve the public contract's semantics.

### 18.2 Transactional Atomicity

For initialization, verify atomic persistence of:

- Initial lifecycle state.
- INITIALIZED history record.
- Operation record.
- Outbox publication intent.

For effective transitions, verify atomic persistence of:

- Updated lifecycle state.
- Incremented lifecycle version.
- Immutable history record.
- Completed operation outcome.
- Outbox publication intent.

### 18.3 Rollback Tests

Inject failures after each individual write operation.

Verify that a confirmed rollback leaves no partial committed operation.

Tests must inspect the database directly through test-only infrastructure to verify the absence of partial records.

### 18.4 Commit Uncertainty

Simulate or inject a failure in which the application cannot determine whether commit succeeded.

Verify:

- The public result does not claim a known rollback.
- The operation remains inspectable.
- Recovery examines authoritative persisted records.
- No blind retry occurs.
- No duplicate history or transition is created.

### 18.5 Database Restart

Restart the database connection or application between operation stages.

Verify that committed information remains durable and incomplete operations can be inspected after restart.

### 18.6 Referential and Integrity Constraints

Verify that persisted records preserve the required relationships between:

- Project.
- Lifecycle state.
- Operation.
- History.
- Idempotency information.
- Outbox publication intent.

Database constraints must prevent invalid references where applicable.

### 18.7 Schema Migration

When schema migrations are introduced, test:

- Fresh database creation.
- Upgrade from each supported prior schema.
- Migration failure.
- Interrupted migration.
- Reopening after successful migration.
- Data integrity after migration.

The migration suite must not discard lifecycle history or unresolved operation records.

---

## 19. Event and Transactional Outbox Tests

### 19.1 Event Construction

Verify that effective lifecycle changes produce the appropriate event type:

- `WorkflowInitialized`
- `ProjectPhaseChanged`
- `ProjectOperationalStatusChanged`

The event must contain the contractually required references and lifecycle values.

### 19.2 Event Publication Intent

Verify that the outbox publication intent is persisted in the same transaction as the lifecycle change.

### 19.3 No Event for No-Op

Verify that a valid no-op does not create a state-change event.

### 19.4 No Successful Event for Rejected Changes

Verify that rejected transitions do not create a successful lifecycle state-change event.

### 19.5 Publication Failure After Commit

Simulate EventPublisher delivery failure after the lifecycle transaction has committed.

Verify:

- The lifecycle state remains committed.
- The service does not claim that the state change was rolled back.
- Publication remains pending.
- Recovery can identify the pending publication.
- Retrying publication does not repeat the lifecycle transition.

### 19.6 Event Delivery Duplication

Verify that repeated event delivery does not create duplicate lifecycle state changes.

Consumer idempotency belongs to each consumer, but WorkflowService event contracts must provide stable event identifiers.

### 19.7 Event Ordering and Versioning

Verify that events preserve lifecycle version information.

Consumers must be able to detect stale or out-of-order updates.

WorkflowService must not claim that all consumers have processed an event merely because publication was accepted.

### 19.8 Event Recovery

Verify recovery for:

- Pending outbox record.
- Publication attempt interrupted.
- Delivery acknowledged but local status not updated.
- Repeated publication attempt.
- Invalid event payload.
- Event infrastructure unavailable.

The test must distinguish lifecycle state recovery from event delivery recovery.

### 19.9 Event Infrastructure Contract

WorkflowService tests must use the common EventPublisher contract.

They must not introduce a separate WorkflowService-specific event bus, outbox implementation, or competing event envelope.

The internal behavior of EventPublisher remains covered by the Event Infrastructure test strategy.

---

## 20. Recovery and Uncertain Outcome Tests

### 20.1 Recovery Inspection

Verify that recovery can identify incomplete operations using:

- Project identifier.
- Operation identifier.
- Operation state.
- Persisted lifecycle state.
- History.
- Idempotency information.
- Event publication state.

### 20.2 Interrupted Operation States

Test operations left in:

- RECEIVED.
- VALIDATING.
- APPLYING.
- UNKNOWN.

Recovery must inspect persisted evidence and determine whether the operation can be safely reconciled.

### 20.3 Confirmed Completion

When persisted evidence establishes that the transition committed:

- Recover the completed operation outcome.
- Preserve the existing lifecycle version.
- Preserve the existing history record.
- Avoid creating a duplicate event intent.
- Avoid repeating the transition.

### 20.4 Confirmed Non-Commit

When evidence establishes that the operation did not commit:

- Record or expose the known non-committed outcome.
- Preserve the original operation identity.
- Do not fabricate a transition history record.
- Do not fabricate an event.
- Permit a new logical request only according to the idempotency contract.

### 20.5 Unresolved Outcome

When evidence cannot establish whether the operation committed:

- Preserve UNKNOWN.
- Keep the operation inspectable.
- Avoid repeating the transition.
- Avoid creating compensating lifecycle changes.
- Report the unresolved condition.

### 20.6 Inconsistent Persistence

Test recovery when:

- State exists without expected history.
- History exists without matching state.
- Operation record conflicts with state.
- Idempotency record conflicts with operation content.
- Outbox record is missing or inconsistent.
- Lifecycle version is invalid.
- Phase/status combination is invalid.

Recovery must not silently repair business state through invented transitions.

The result must preserve sufficient diagnostic information for controlled investigation.

### 20.7 Recovery Idempotency

Run recovery repeatedly against the same persisted state.

Verify that repeated recovery:

- Does not create duplicate history.
- Does not increment lifecycle version.
- Does not repeat committed transitions.
- Does not create duplicate logical events.
- Preserves unresolved UNKNOWN operations.

### 20.8 Recovery Batch Limits

Verify:

- Default batch size.
- Maximum batch size.
- Invalid batch size.
- Pagination.
- Project-specific filtering.
- Operation-specific filtering.
- Partial recovery failure.
- Accurate inspected, reconciled, and unresolved counts.

### 20.9 No Automatic Business Compensation

Verify that a failure in a later component does not automatically reverse a committed lifecycle transition.

A compensating lifecycle change must be a separate authorized operation subject to normal lifecycle validation.

---

## 21. Authorization and Security Tests

### 21.1 Trusted Execution Context

Verify that state-changing operations require trusted execution context.

Test:

- Valid context.
- Missing context.
- Invalid context.
- Context from an untrusted source.
- Wrong actor scope.
- Wrong project scope.
- Wrong operation scope.
- Invalid authorization decision reference.

### 21.2 Request Metadata Separation

Verify that:

- `operation_id` does not grant authorization.
- `correlation_id` does not grant authorization.
- `causation_id` does not grant authorization.
- `expected_version` does not grant authorization.
- `idempotency_key` does not grant authorization.
- `reason` does not grant authorization.

A request containing arbitrary actor or authorization fields must not override the trusted execution context.

### 21.3 Orchestrator Authorization

Verify that state-changing operations are reachable only through the authorized application path.

Test that:

- Unauthorized requests are rejected before an effective transition.
- Authorization decisions are associated with the operation for traceability where required.
- An agent cannot bypass the Orchestrator.
- WorkflowCoordinator cannot establish its own authorization.
- A previously valid authorization does not bypass applicable current platform restrictions.

WorkflowService must not become an independent authorization authority.

### 21.4 Emergency Stop

Verify that lifecycle operations cannot bypass Emergency Stop restrictions.

Tests must cover:

- Emergency Stop active before request admission.
- Emergency Stop activated during a pending operation.
- Emergency Stop active during recovery.
- Emergency Stop restrictions after application restart.
- Attempted direct access bypassing the authorized path.

The exact admission and interruption behavior must follow the Orchestrator and Emergency Stop contracts.

WorkflowService must not invent an independent Emergency Stop policy.

### 21.5 Data Exposure

Verify that lifecycle requests, results, history, events, and diagnostics do not expose:

- Secret values.
- Encryption keys.
- Credentials.
- Unnecessary sensitive personal information.
- Internal persistence credentials.
- Unrestricted filesystem paths.

### 21.6 Project Isolation

Verify that a request authorized for one project cannot read or modify another project's lifecycle state.

Test both direct identifier substitution and cross-project operation replay.

### 21.7 Error Information

Verify that external errors do not expose stack traces, database connection strings, credentials, or other internal secrets.

Diagnostic details must follow the platform's structured logging and redaction policies.

---

## 22. Dependency Port Tests

### 22.1 ProjectExistenceQueryPort

Verify all four outcomes and their result consistency.

| Status | Required error behavior |
|---|---|
| EXISTS | `error` is `None` |
| NOT_FOUND | `error` is `None` |
| UNAVAILABLE | Structured error is present |
| INCONSISTENT | Structured error is present |

Verify that an unavailable adapter is never translated into NOT_FOUND.

Verify that an inconsistent result never permits initialization.

### 22.2 TaskLifecycleQueryPort

Verify that WorkflowService:

- Uses the read-only contract.
- Does not modify task state.
- Distinguishes task completion from other task states.
- Preserves unavailable and inconsistent outcomes.
- Does not access TaskService persistence directly.

### 22.3 ApprovalLifecycleQueryPort

Verify that WorkflowService:

- Uses authoritative approval information.
- Does not create approvals.
- Does not decide approvals.
- Does not infer approval from an agent's statement.
- Preserves unavailable and inconsistent outcomes.

### 22.4 ArtifactLifecycleQueryPort

Verify that WorkflowService:

- Uses authoritative artifact/version information.
- Does not create or modify artifacts.
- Does not infer artifact approval from an arbitrary identifier.
- Preserves exact artifact/version references where required.
- Handles unavailable and inconsistent evidence safely.

### 22.5 Dependency Failure Propagation

For every dependency port, inject:

- Timeout.
- Connection failure.
- Invalid response.
- Inconsistent response.
- Unexpected exception.
- Recovery after failure.

Verify correct error classification and absence of unintended lifecycle mutations.

### 22.6 Dependency Direction

Verify that adapters and application services depend on public contracts rather than other components' internal implementations.

---

## 23. Error Handling Tests

### 23.1 Error Classification

Verify that errors are classified into the appropriate categories:

- Business rejection.
- Invalid request.
- Authorization-context failure.
- Dependency failure.
- Persistence failure.
- Concurrency conflict.
- Uncertain outcome.
- Internal failure.

### 23.2 Stable Error Codes

Tests must use stable error codes rather than matching human-readable messages.

The suite should cover the error catalogue defined by the interface, including:

- `PROJECT_NOT_FOUND`
- `WORKFLOW_NOT_INITIALIZED`
- `INVALID_REQUEST`
- `INVALID_OPERATION_CONTEXT`
- `UNSUPPORTED_PHASE`
- `UNSUPPORTED_STATUS`
- `INVALID_TRANSITION`
- `PHASE_PREREQUISITE_UNSATISFIED`
- `PREREQUISITE_UNAVAILABLE`
- `PREREQUISITE_INCONSISTENT`
- `LIFECYCLE_INVARIANT_VIOLATED`
- `TERMINAL_STATE_RESTRICTION`
- `WORKFLOW_VERSION_MISMATCH`
- `DUPLICATE_OPERATION`
- `IDEMPOTENCY_CONFLICT`
- `OPERATION_IN_PROGRESS`
- `OPERATION_OUTCOME_UNKNOWN`
- `DEPENDENCY_UNAVAILABLE`
- `PERSISTENCE_ERROR`
- `EVENT_PUBLICATION_PENDING`
- `LIFECYCLE_STATE_INCONSISTENT`
- `HISTORY_QUERY_INVALID`
- `INTERNAL_ERROR`

### 23.3 Retryability

Verify that retry guidance is consistent with the operation outcome.

In particular:

- UNKNOWN must be inspected before retry.
- Version mismatch requires a fresh state read and a new decision.
- Unsatisfied prerequisites require a relevant business-state change.
- Invalid transitions must not be retried unchanged.
- Dependency unavailability may permit a later retry only when the original operation's outcome is known or safely reconciled.
- A committed transition with pending event publication must not be repeated to retry event delivery.

### 23.4 Error Translation

Verify that infrastructure exceptions are translated into the shared platform error contract without losing important distinctions.

The implementation must not convert every exception into `INTERNAL_ERROR` when a more precise classification is available.

---

## 24. Observability and Diagnostic Tests

### 24.1 Structured Logging

Verify that relevant operations produce structured diagnostic information containing appropriate references, such as:

- Project identifier.
- Operation identifier.
- Correlation identifier.
- Lifecycle version.
- Operation status.
- Error code.
- Recovery status.

### 24.2 Correlation

Verify that correlation identifiers propagate through:

- Public operations.
- Internal application operations.
- Persistence operation records.
- Lifecycle history.
- Event publication intent.
- Recovery diagnostics.

### 24.3 Redaction

Verify that diagnostic output does not include secret values or unauthorized information.

### 24.4 Metrics

Where platform metrics are introduced, verify that WorkflowService exposes meaningful measures such as:

- Initialization success/failure counts.
- Transition success/rejection counts.
- Version conflict counts.
- Prerequisite failure counts.
- Unknown operation counts.
- Recovery reconciliation counts.
- Pending event publication counts.

Metrics must not become a second source of lifecycle truth.

### 24.5 Diagnostic Failure

Verify that logging or metrics failure does not corrupt or invalidate an otherwise committed lifecycle operation.

---

## 25. Configuration and Operational Limit Tests

Verify the configured limits for:

- History page size.
- Operation inspection page size.
- Recovery batch size.
- Reason length.
- Identifier length.
- Query time ranges.
- Dependency timeouts.

Tests must cover:

- Default values.
- Minimum valid values.
- Maximum valid values.
- Values below allowed limits.
- Values above allowed limits.
- Invalid configuration types.
- Missing configuration.
- Configuration validation failure.

Runtime configuration must not silently change lifecycle business rules.

Changes to lifecycle behavior must follow the platform's approved configuration and human-approval process.

---

## 26. Architecture Tests

Architecture tests are mandatory because WorkflowService has several important ownership boundaries.

### 26.1 Lifecycle Ownership

Verify that:

- WorkflowService owns lifecycle state.
- ProjectService does not maintain a competing authoritative lifecycle state.
- TaskService does not modify project lifecycle state.
- ApprovalService does not modify project lifecycle state.
- WorkflowCoordinator does not own lifecycle transition policies.

### 26.2 Dependency Direction

Verify that:

- Domain policies do not depend on infrastructure implementations.
- Application services depend on interfaces.
- Repository implementations remain behind persistence abstractions.
- External components are accessed through public contracts or narrow query ports.
- No circular application-service dependency exists.

### 26.3 Persistence Isolation

Verify that WorkflowService does not access:

- ProjectService database tables directly.
- TaskService database tables directly.
- ApprovalService database tables directly.
- ArtifactRepository internal storage directly.

### 26.4 Event Infrastructure Reuse

Verify that WorkflowService uses the established EventPublisher and Transactional Outbox contracts.

No duplicate event infrastructure may be introduced.

### 26.5 Authorization Separation

Verify that WorkflowService does not implement a competing authorization engine or accept arbitrary agent-supplied authority.

### 26.6 WorkflowCoordinator Separation

Verify that WorkflowCoordinator:

- Requests lifecycle operations through WorkflowService contracts.
- Does not implement phase transition matrices.
- Does not implement operational-status transition matrices.
- Does not mutate WorkflowService persistence.
- Does not treat evaluation as permanent authorization to transition.

### 26.7 Internal Responsibility Separation

Where the proposed internal components are implemented, verify their responsibility boundaries:

- WorkflowStateManager coordinates application operations.
- PhaseTransitionPolicy owns phase rules.
- OperationalStatusPolicy owns status rules.
- LifecycleInvariantValidator owns cross-dimensional validation.
- PrerequisiteEvaluator evaluates prerequisite evidence.
- LifecycleHistoryManager manages history operations.
- LifecycleEventPublisher coordinates event publication through common infrastructure.
- LifecycleRecoveryManager inspects and reconciles incomplete operations.
- Repositories own persistence access.

These tests must prevent duplicated business rules and direct persistence access from unrelated internal components.

### 26.8 Static Architecture Checks

Use automated dependency inspection where practical.

The checks should detect:

- Forbidden imports.
- Circular dependencies.
- Infrastructure references from domain code.
- Direct access to other components' repositories.
- Direct database access outside persistence adapters.
- Unauthorized access paths to public lifecycle mutations.

---

## 27. Integration Tests

### 27.1 ProjectService Integration

Verify that:

- A project created through ProjectService can be identified through the project existence query port.
- A nonexistent project is rejected.
- ProjectService unavailability does not become PROJECT_NOT_FOUND.
- WorkflowService does not create project records.
- Project administrative updates do not silently modify lifecycle state.

### 27.2 TaskService Integration

Verify that:

- WorkflowService receives authoritative task information.
- TaskService remains the owner of task state.
- TaskService can query lifecycle state through the public contract where required.
- No circular application-service dependency is introduced.
- TaskService cannot modify lifecycle state directly.

### 27.3 ApprovalService Integration

Verify that:

- WorkflowService obtains authoritative approval decisions.
- An unresolved approval is not treated as approved.
- ApprovalService remains the owner of approval decisions.
- An unavailable approval dependency does not become a negative or positive approval decision.

### 27.4 ArtifactRepository Integration

Verify that:

- WorkflowService obtains authoritative artifact/version information.
- Exact artifact references are preserved.
- An unavailable artifact dependency does not satisfy a prerequisite.
- WorkflowService does not create or modify artifacts.

### 27.5 Event Infrastructure Integration

Verify that:

- Lifecycle changes use the common EventPublisher.
- State and outbox intent are committed consistently.
- Event publication can be recovered independently of lifecycle state.
- Duplicate delivery does not create duplicate lifecycle effects.

### 27.6 Orchestrator Integration

Verify that:

- Lifecycle operations pass through the authorized application path.
- Trusted context reaches WorkflowService.
- Authorization decisions remain owned by Orchestrator.
- Emergency Stop restrictions are enforced.
- Authorization references are preserved for traceability.
- Agents cannot invoke lifecycle mutation operations directly.

### 27.7 Platform Recovery Integration

Verify that PlatformLifecycleManager can invoke the WorkflowService recovery port during platform recovery.

Verify that:

- WorkflowService retains ownership of internal reconciliation.
- PlatformLifecycleManager does not modify lifecycle records directly.
- Unresolved operations are reported accurately.
- WorkflowService recovery does not bypass Emergency Stop restrictions.

---

## 28. System Tests

System tests must exercise the public lifecycle operations through the authorized platform path.

### 28.1 Project Initialization Flow

Verify:

1. ProjectService creates a project.
2. The authorized application flow requests lifecycle initialization.
3. WorkflowService confirms project existence.
4. Initialization policy supplies approved initial values.
5. WorkflowService persists state, history, operation, and outbox intent.
6. The initial lifecycle state can be retrieved.
7. The corresponding event can be published.

### 28.2 Phase Progression Flow

Using an approved phase transition policy:

1. Retrieve current lifecycle state.
2. Evaluate the proposed phase transition.
3. Verify prerequisites.
4. Submit the authorized transition request.
5. Verify the resulting phase and lifecycle version.
6. Verify history.
7. Verify event publication intent.

The test must use only transitions approved in the applicable policy.

### 28.3 Operational Status Flow

Using an approved operational-status policy:

1. Retrieve current lifecycle state.
2. Evaluate the proposed status transition.
3. Verify applicable business conditions.
4. Submit the authorized transition request.
5. Verify resulting status and version.
6. Verify history.
7. Verify event publication intent.

### 28.4 Concurrent Progression

Run competing transition requests for the same project.

Verify that optimistic concurrency prevents lost updates and that persisted state, history, operation records, and events remain consistent.

### 28.5 Dependency Failure During Progression

Make a required prerequisite dependency unavailable.

Verify that the transition does not proceed on the assumption that the prerequisite is satisfied.

### 28.6 Event Infrastructure Failure

Commit a lifecycle transition while event delivery is unavailable.

Verify that the lifecycle state remains committed and event publication remains recoverable.

### 28.7 Restart During Operation

Interrupt the platform during initialization or transition processing.

Restart it and verify that WorkflowService recovery reconciles the operation using persisted evidence.

### 28.8 Emergency Stop

Activate Emergency Stop and verify that lifecycle mutation requests cannot bypass the platform's restrictions.

### 28.9 Project Isolation

Run operations for multiple projects concurrently.

Verify that state, history, operations, and events remain correctly associated with their respective project identifiers.

---

## 29. Property-Based and Invariant Testing

Property-based tests should be used for lifecycle structures and persistence invariants.

### 29.1 Version Properties

For every generated sequence of effective lifecycle changes:

- The initial version is 1 after initialization.
- Each effective change increments version by exactly one.
- No-op operations do not increment version.
- Rejected operations do not increment version.
- Confirmed non-committed failures do not increment version.

### 29.2 History Properties

For every generated sequence of effective changes:

- Each effective change produces one history record.
- History records are immutable.
- History versions are consistent with the transitions.
- No-op operations do not create effective transition records.
- Rejected operations do not create successful transition records.

### 29.3 State Validity Properties

Every persisted lifecycle state must satisfy:

- Supported phase.
- Supported operational status.
- Positive version.
- Valid timestamps.
- Applicable cross-dimensional invariants.

The invariant generator must use the approved policy rather than inventing valid combinations.

### 29.4 Idempotency Properties

For repeated delivery of an identical logical request:

- No duplicate effective transition is created.
- No duplicate history record is created.
- No duplicate logical event intent is created.
- The original operation identity is preserved.

### 29.5 Isolation Properties

Operations for different projects must not modify or expose each other's lifecycle information.

### 29.6 Concurrency Properties

For competing operations using the same expected version, no more than one effective state change may commit.

### 29.7 Recovery Properties

Repeated recovery over unchanged persisted evidence must be idempotent.

Recovery must never invent a successful transition when the outcome remains unknown.

---

## 30. Failure Injection Strategy

Failure injection must be systematic rather than limited to exceptional unit-test branches.

### 30.1 Persistence Failure Points

Inject failures:

- Before transaction start.
- During state read.
- During state insert/update.
- During history insertion.
- During operation record insertion/update.
- During idempotency record persistence.
- During outbox insertion.
- During transaction commit.
- During connection close.

### 30.2 Dependency Failure Points

Inject failures in:

- ProjectExistenceQueryPort.
- TaskLifecycleQueryPort.
- ApprovalLifecycleQueryPort.
- ArtifactLifecycleQueryPort.
- EventPublisher.
- Trusted context validation boundary.

### 30.3 Timing and Interruption

Inject:

- Timeout before execution.
- Timeout during execution.
- Timeout after commit.
- Process interruption.
- Database restart.
- Dependency restart.
- Duplicate delivery during interruption.
- Recovery while a dependency remains unavailable.

### 30.4 Failure Classification

Every injected failure must have an expected classification:

- Known rejection.
- Known non-committed failure.
- Dependency unavailable.
- Persistence failure.
- Unknown outcome.

Tests must verify the resulting persisted state, operation record, history, and event intent rather than checking only the returned error.

---

## 31. Test Execution Strategy

### 31.1 Local Development

During implementation, developers should run:

1. Contract tests.
2. Unit tests for the changed policy or application behavior.
3. Relevant component tests.
4. Relevant persistence tests.

Fast tests should provide feedback before broader integration suites run.

### 31.2 Continuous Integration

The CI pipeline should execute:

1. Static checks and formatting.
2. Type checking.
3. Unit tests.
4. Component tests.
5. SQLite persistence tests.
6. Architecture tests.
7. Integration tests.
8. Selected system tests.
9. Coverage reporting.

The exact CI technology and pipeline structure follow the platform's development and build configuration.

### 31.3 Full Validation

Before declaring WorkflowService implementation complete, execute the complete test suite against a clean test environment.

The final validation must include:

- Fresh database initialization.
- Supported schema migrations.
- All contract tests.
- All approved lifecycle policy cases.
- Concurrency tests.
- Idempotency tests.
- Transaction failure tests.
- Recovery tests.
- Security and authorization tests.
- Architecture tests.
- Integration tests.
- System tests.

### 31.4 Test Repeatability

The test suite must be deterministic.

Tests must not depend on:

- Wall-clock timing without a controlled clock.
- Random identifiers without reproducible seeds.
- Network services without controlled test environments.
- Shared developer databases.
- Test execution order.
- Residual state from previous test runs.

---

## 32. Coverage and Quality Expectations

### 32.1 Coverage Targets

Coverage is a supporting measure, not proof of correctness.

Recommended initial targets:

| Area | Target |
|---|---:|
| Domain policies and invariant validation | 95% branch coverage |
| Application-service operations | 90% branch coverage |
| Repository and persistence behavior | 90% branch coverage |
| Error classification and recovery paths | 90% branch coverage |
| Overall WorkflowService component | 90% line coverage |

These are proposed quality targets and may be refined when the implementation and test tooling are established.

### 32.2 Critical Path Coverage

The following paths require explicit tests regardless of aggregate coverage:

- Successful initialization.
- Initialization for nonexistent project.
- Initialization dependency unavailable.
- Successful state retrieval.
- Uninitialized lifecycle retrieval.
- Successful phase transition.
- Successful operational-status transition.
- Rejected transition.
- Version mismatch.
- Concurrent transition attempts.
- Valid no-op.
- Prerequisite unavailable.
- Idempotent duplicate request.
- Idempotency conflict.
- Atomic transaction rollback.
- Commit uncertainty.
- Event publication pending after committed transition.
- Recovery of confirmed completion.
- Recovery of confirmed non-commit.
- Recovery of unresolved UNKNOWN.
- Unauthorized lifecycle mutation.
- Emergency Stop restriction.

### 32.3 Mutation Testing

Where practical, mutation testing should be applied to critical domain policies and application logic.

Useful mutations include:

- Removing version comparison.
- Reversing a transition-policy result.
- Treating unavailable evidence as satisfied.
- Removing a cross-dimensional invariant check.
- Incrementing version on no-op.
- Skipping history insertion.
- Skipping outbox insertion.
- Accepting request-supplied actor identity.
- Repeating an UNKNOWN operation automatically.
- Converting project dependency failure into NOT_FOUND.

The test suite should detect these mutations.

---

## 33. Acceptance Criteria

WorkflowService is ready for implementation acceptance when all applicable criteria are satisfied.

### 33.1 Contract

- [ ] The consolidated interface incorporates the approved amendment.
- [ ] The public state query returns `WorkflowStateQueryResult`.
- [ ] Project existence uses the four-outcome query result.
- [ ] Request metadata and trusted execution context remain separate.
- [ ] Public data contracts are validated and immutable.
- [ ] Error codes are stable and structured.

### 33.2 Lifecycle Behavior

- [ ] Initialization uses the approved policy.
- [ ] Initialization requires confirmed project existence.
- [ ] Phase and operational status remain independent.
- [ ] Both transition dimensions use separate policies.
- [ ] Cross-dimensional invariants are enforced.
- [ ] Prerequisites use authoritative evidence.
- [ ] No-op behavior preserves state and version.
- [ ] Terminal-state restrictions are enforced according to approved policy.

### 33.3 Persistence and Consistency

- [ ] Lifecycle state, history, operation record, and outbox intent are transactionally consistent.
- [ ] Optimistic concurrency is atomic.
- [ ] Lifecycle version semantics are correct.
- [ ] History is immutable.
- [ ] Idempotency prevents duplicate effective operations.
- [ ] Unknown outcomes remain explicit.
- [ ] Recovery does not create duplicate transitions or history.

### 33.4 Integration and Security

- [ ] External dependencies are accessed through public contracts.
- [ ] No direct cross-component database access exists.
- [ ] Orchestrator remains the authorization authority.
- [ ] Trusted context cannot be constructed from arbitrary request fields.
- [ ] Emergency Stop restrictions cannot be bypassed.
- [ ] Common EventPublisher infrastructure is reused.
- [ ] No circular application-service dependency exists.

### 33.5 Quality

- [ ] All critical-path tests pass.
- [ ] All approved transition-policy cases are covered.
- [ ] Persistence and recovery tests pass.
- [ ] Architecture tests pass.
- [ ] Integration and system tests pass.
- [ ] Coverage targets are met or deviations are explicitly approved.
- [ ] No unresolved critical or high-severity defects remain.

---

## 34. Tests Deferred Until Business Decisions Are Approved

The following test groups are structurally defined but cannot be finalized until their corresponding business rules are approved.

| Pending decision | Tests that depend on it |
|---|---|
| Initial lifecycle values | Exact successful initialization values and initial-state assertions |
| Phase transition matrix | Complete permitted and prohibited phase transition cases |
| Operational-status matrix | Complete permitted and prohibited status transition cases |
| Cross-dimensional invariants | Exact valid/invalid phase-status combinations |
| Phase-specific prerequisites | Required tasks, approvals, artifacts, and validation evidence |
| Evidence freshness | Expiration and version-validity boundaries |
| Initialization coordination | Exact cross-component initialization and recovery sequence |
| Controlled corrections | Administrative correction authorization and history behavior |
| Policy-version retention | Historical policy interpretation and retention |
| History retention | Archival and retention behavior |

These tests must remain explicitly pending.

Their absence must not be concealed by using arbitrary test matrices or treating illustrative examples as approved business rules.

Once the relevant decisions are approved, the test strategy must be amended to include their exact cases.

---

## 35. Implementation Test Deliverables

The implementation should produce a test structure similar to:

```text
tests/
└── workflow_service/
    ├── unit/
    │   ├── test_contracts.py
    │   ├── test_workflow_state_snapshot.py
    │   ├── test_phase_transition_policy.py
    │   ├── test_operational_status_policy.py
    │   ├── test_lifecycle_invariant_validator.py
    │   ├── test_prerequisite_evaluator.py
    │   └── test_lifecycle_versioning.py
    │
    ├── component/
    │   ├── test_initialization.py
    │   ├── test_state_queries.py
    │   ├── test_phase_transitions.py
    │   ├── test_status_transitions.py
    │   ├── test_transition_evaluation.py
    │   ├── test_lifecycle_history.py
    │   ├── test_operation_inspection.py
    │   ├── test_idempotency.py
    │   ├── test_dependency_ports.py
    │   └── test_error_handling.py
    │
    ├── persistence/
    │   ├── test_lifecycle_repository.py
    │   ├── test_history_repository.py
    │   ├── test_operation_repository.py
    │   ├── test_unit_of_work.py
    │   ├── test_transaction_atomicity.py
    │   ├── test_optimistic_concurrency.py
    │   └── test_sqlite_recovery.py
    │
    ├── integration/
    │   ├── test_project_service_integration.py
    │   ├── test_task_service_integration.py
    │   ├── test_approval_service_integration.py
    │   ├── test_artifact_repository_integration.py
    │   ├── test_event_infrastructure_integration.py
    │   ├── test_orchestrator_integration.py
    │   └── test_platform_recovery_integration.py
    │
    ├── system/
    │   ├── test_project_initialization_flow.py
    │   ├── test_lifecycle_progression.py
    │   ├── test_concurrent_progression.py
    │   ├── test_interrupted_operations.py
    │   ├── test_emergency_stop.py
    │   └── test_project_isolation.py
    │
    ├── architecture/
    │   ├── test_dependency_rules.py
    │   ├── test_component_ownership.py
    │   ├── test_persistence_isolation.py
    │   ├── test_authorization_boundaries.py
    │   └── test_event_infrastructure_reuse.py
    │
    ├── property/
    │   ├── test_lifecycle_invariants.py
    │   ├── test_version_properties.py
    │   ├── test_history_properties.py
    │   ├── test_idempotency_properties.py
    │   └── test_recovery_properties.py
    │
    └── conftest.py
```

This structure is a proposed organization, not a mandatory package layout.

The implementation may adjust filenames or grouping while preserving test coverage and responsibility boundaries.

---

## 36. Open Testing Decisions

The following implementation-level testing decisions remain open:

1. The final test framework and plugin selection.
2. The property-based testing library.
3. The architecture-test tooling.
4. The coverage and mutation-testing tools.
5. The exact CI pipeline and execution stages.
6. The supported SQLite versions and test concurrency configuration.
7. The final test directory layout.
8. The approved lifecycle policy fixtures and transition matrices.

These decisions must be made consistently with the platform's general development and quality standards.

They must not change the behavioral requirements established in this strategy.

---

## 37. Conclusion

This strategy establishes the testing requirements for WorkflowService as the authoritative owner of project lifecycle state.

It verifies the separation between lifecycle phase, operational status, workflow coordination, project administration, task state, approval state, and technical execution.

It gives particular attention to the areas where incorrect behavior could compromise the consistency or safety of the platform:

- Lifecycle ownership.
- Trusted authorization context.
- Project existence verification.
- Optimistic concurrency.
- Idempotency.
- Transactional persistence.
- Immutable history.
- Event publication.
- Uncertain outcomes.
- Recovery.
- Cross-component dependency boundaries.

The test strategy deliberately avoids defining lifecycle business rules that remain unapproved.

Once the interface amendment has been incorporated into the consolidated interface document and the remaining lifecycle policies have been approved, this strategy will provide the basis for implementing and validating WorkflowService.

**The next step is to review this test strategy, approve it, and incorporate it into the repository at:**

`docs/05-quality/workflow-service-test-strategy.md`
