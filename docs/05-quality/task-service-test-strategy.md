# TaskService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `task-service-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal  
**Destination:** `docs/05-quality/task-service-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the `TaskService` component.

The objective is to verify that TaskService:

- Creates and manages tasks consistently.
- Preserves stable task and project identities.
- Validates task information and structural constraints.
- Manages task priorities and assignments correctly.
- Maintains valid dependency relationships without cycles.
- Enforces task lifecycle rules and permitted state transitions.
- Validates activation, blocking, unblocking, completion, failure, cancellation and retry operations.
- Preserves task history and relationships.
- Enforces optimistic concurrency and idempotency.
- Publishes task-related events through the existing platform event infrastructure.
- Handles persistence failures and uncertain outcomes safely.
- Respects authorization and architectural boundaries.
- Provides sufficient traceability for diagnosis and recovery.

The strategy covers unit, component, contract, persistence, integration, concurrency, recovery, security, architectural and system-level tests.

It must remain consistent with:

- `docs/03-architecture/task-service-design.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/agent-contracts.md`
- The established platform Event Log and Transactional Outbox contracts.

## 2. Scope

### 2.1 In scope

The following areas are covered:

- Task creation and retrieval.
- Task listing and pagination.
- Administrative task updates.
- Priority management.
- Assignment and unassignment.
- Dependency creation and removal.
- Dependency graph validation.
- Task activation.
- Task blocking and unblocking.
- Task completion, failure and cancellation.
- Task retry registration.
- Task state-transition validation.
- Task identity and version management.
- Contract immutability.
- Optimistic concurrency.
- Idempotency.
- Task history and operation traceability.
- Event publication and transactional consistency.
- Persistence integrity.
- Failure handling and uncertain outcomes.
- Recovery and reconciliation.
- Authorization boundaries.
- Project isolation.
- Security and sensitive-data protection.
- Architectural dependency boundaries.
- Logging and observability.

### 2.2 Out of scope

The following responsibilities belong to other components and must not be reimplemented or duplicated in TaskService tests:

- Project identity and administrative information: `ProjectService`.
- Project phases and operational lifecycle transitions: `WorkflowService`.
- Logical workflow progression and action planning: `WorkflowCoordinator`.
- Central authorization decisions: `Orchestrator`.
- Human approval creation and decisions: `ApprovalService`.
- Agent lifecycle and invocation: `AgentManager`.
- Technical process execution and scheduling: `ExecutionController`.
- Global resource budgets and reservations: `ResourceManager`.
- Workspace creation and isolation: `WorkspaceManager`.
- Artifact content and version management: the appropriate artifact-management component.
- Git operations: `GitService`.
- Event persistence, delivery and retry infrastructure.
- Functional correctness of generated software.
- LLM provider behavior and model quality.

TaskService tests may verify the contracts and interactions with these components, but must not test their internal business rules.

### 2.3 Contract version under test

This strategy targets `task-service-interface.md` version 0.1.

Tests must use the enumerations, public operations, data contracts, repository outcomes and semantics defined by that version.

If the interface changes, this strategy must be reviewed for consistency. Tests must not silently preserve obsolete assumptions from previous interface versions.

## 3. Testing Principles

1. Test public contracts independently of implementation details.
2. Use deterministic tests and controlled dependencies.
3. Prefer fakes and in-memory repositories for unit and component tests.
4. Use the real SQLite adapter for persistence integration tests.
5. Verify both permitted behavior and prohibited behavior.
6. Test failure paths as thoroughly as successful operations.
7. Treat task identity as independent of task title or description.
8. Preserve the distinction between task state, project lifecycle, agent invocation and technical execution.
9. Verify optimistic concurrency under simultaneous updates.
10. Test idempotency using repeated requests and simulated communication failures.
11. Treat uncertain outcomes as distinct from confirmed failures.
12. Verify that task changes and their required outbox records are atomic.
13. Preserve task history and operation traceability.
14. Avoid arbitrary wall-clock delays in concurrency and recovery tests.
15. Do not require a live LLM provider for ordinary TaskService tests.
16. Do not infer authorization from request metadata, assignment or actor identity.
17. Verify that no component boundary is bypassed.
18. Distinguish effective state changes from valid no-op operations.
19. Verify that no-op operations do not increment versions or produce state-change events.
20. Test dependency graph integrity against the resulting graph, not only individual dependency requests.
21. Verify that task completion requires the applicable acceptance conditions and evidence.
22. Verify that technical execution success does not automatically imply task completion.
23. Verify that a task retry is distinct from a technical execution retry.
24. Verify that uncertain operations are reconciled rather than blindly repeated.
25. Verify that historical operation results remain immutable observations of their original outcomes.

## 4. Test Architecture

### 4.1 Main test levels

| Level | Purpose |
|---|---|
| Unit | Verify validation, lifecycle rules, dependency logic and individual application-service behavior. |
| Component | Verify TaskService behavior through its public interface with controlled collaborators. |
| Contract | Verify public data structures and internal dependency ports. |
| Persistence | Verify actual repository behavior using SQLite. |
| Integration | Verify interactions with ProjectService, WorkflowService, ApprovalService and EventPublisher. |
| Concurrency | Verify simultaneous updates, dependency changes and lifecycle operations. |
| Recovery | Verify reconciliation after interrupted or uncertain operations. |
| Security | Verify authorization boundaries, project isolation and sensitive-data protection. |
| Architecture | Verify dependency and responsibility boundaries. |
| System | Verify complete task-management use cases through the authorized platform path. |

### 4.2 Test doubles

Unit and component tests should use controlled implementations of:

- `TaskRepository`.
- `TaskHistoryRepository`.
- `TaskOperationRepository`.
- `TaskDependencyService`.
- `TaskAssignmentService`.
- `TaskLifecycleManager`.
- `TaskValidator`.
- `ProjectService` or its declared project-query abstraction.
- `WorkflowService`.
- `ApprovalService`.
- `EventPublisher`.
- The established event and outbox infrastructure, where applicable.
- Clock and identifier providers, where applicable.

Test doubles must support:

- Successful operations.
- Missing task and project records.
- Duplicate identifiers.
- Stale versions.
- Unchanged updates.
- Invalid dependency relationships.
- Concurrent modifications.
- Persistence exceptions.
- Event publication failures.
- Interrupted operations.
- Duplicate requests.
- Unknown operation outcomes.
- Controlled recovery scenarios.

Fakes must preserve the declared contracts. They must not introduce alternative business rules that differ from the production components.

### 4.3 Test data

Use deterministic identifiers and timestamps.

The fixture catalogue should include at least:

| Fixture | Description |
|---|---|
| TS-001 | New task with no dependencies, initially READY. |
| TS-002 | New task with an incomplete prerequisite, initially PENDING. |
| TS-003 | Task with all dependencies completed. |
| TS-004 | Task with multiple prerequisites, all completed. |
| TS-005 | Task with one completed and one incomplete prerequisite. |
| TS-006 | Active task with an agent assignment. |
| TS-007 | Active task assigned to a logical role. |
| TS-008 | Blocked task with one blocker. |
| TS-009 | Blocked task with multiple blockers. |
| TS-010 | Completed task with acceptance evidence. |
| TS-011 | Failed task eligible for retry. |
| TS-012 | Cancelled task. |
| TS-013 | Task with artifact references. |
| TS-014 | Task with a stale version. |
| TS-015 | Task with an uncertain operation outcome. |
| TS-016 | Task with a dependency graph containing several levels. |
| TS-017 | Task belonging to another project. |
| TS-018 | Task with a previous retry relationship. |

Every fixture must use distinct task, project, dependency, assignment, operation, event and correlation identifiers where applicable.

### 4.4 Deterministic execution

Tests must use:

- A controllable clock.
- Deterministic identifier generation.
- In-memory repositories for fast tests.
- Controlled service outcomes.
- Synchronization barriers for concurrency tests.
- Fault injection at persistence and event-publication boundaries.

Tests must not depend on arbitrary `sleep` calls or external LLM responses.

## 5. Contract Tests

Contract tests verify that the declared data structures and interfaces are implemented consistently.

### 5.1 Immutability

Verify that:

- Public dataclasses are immutable.
- Nested collections cannot be modified through exposed references.
- Nested mappings, where present, are deeply immutable.
- Constructing a snapshot does not expose mutable repository state.
- Updating a task produces a new snapshot rather than mutating an existing one.
- Previously returned snapshots remain unchanged after subsequent operations.
- Request objects cannot be modified after submission.

A frozen outer object containing a mutable nested dictionary must not be considered sufficiently immutable.

### 5.2 Enumerations

Verify that the supported values are exactly those defined by the interface.

`TaskStatus`:

- `PENDING`
- `READY`
- `ACTIVE`
- `BLOCKED`
- `COMPLETED`
- `FAILED`
- `CANCELLED`

`TaskPriority`:

- `LOW`
- `NORMAL`
- `HIGH`
- `CRITICAL`

`TaskType`:

- `ANALYSIS`
- `DESIGN`
- `IMPLEMENTATION`
- `REVIEW`
- `TESTING`
- `DOCUMENTATION`
- `INTEGRATION`
- `MAINTENANCE`

`TaskOperationStatus`:

- `SUCCESS`
- `REJECTED`
- `FAILED`
- `UNKNOWN`

`TaskRepositoryUpdateStatus`:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

`TaskDependencyUpdateStatus`:

- `ADDED`
- `REMOVED`
- `UNCHANGED`
- `TASK_NOT_FOUND`
- `DEPENDENCY_TASK_NOT_FOUND`
- `VERSION_MISMATCH`

Tests must reject unsupported values and prevent implicit conversion of arbitrary strings into accepted domain values.

### 5.3 TaskSnapshot

Verify:

- Required identifiers are non-empty.
- `task_id` and `project_id` remain stable.
- Title and description satisfy their declared validation rules.
- Enumerated fields contain valid values.
- Collection fields are immutable.
- `version` is positive.
- `created_at` and `updated_at` are timezone-aware.
- `created_at` is not later than `updated_at`.
- `created_at` remains unchanged during the task lifetime.
- `updated_at` changes only after an effective persisted update.
- Artifact references contain no duplicates.
- Dependency identifiers and prerequisite identifiers contain no duplicates.
- A BLOCKED task contains at least one active blocker.
- A non-BLOCKED task does not expose active blockers as though they still prevent progression.
- Assignment information does not imply an active agent invocation.
- The snapshot does not expose project lifecycle or technical execution state.

### 5.4 TaskAssignment

Verify:

- Required identifiers are present.
- `assignment_id` is stable for the assignment record.
- `assignee_id` is non-empty.
- `assignee_type` uses a supported value.
- `assigned_at` is timezone-aware.
- `assigned_by` is preserved.
- An assignment does not authorize agent invocation.
- A role assignment is distinguishable from an agent assignment.
- Reassignment preserves the previous assignment in task history.

### 5.5 TaskDependency

Verify:

- Required identifiers are present.
- The relationship is directional.
- The dependent task is represented by the containing task snapshot.
- The prerequisite identifier is preserved.
- Duplicate relationships are rejected.
- Self-dependencies are rejected.
- Dependency timestamps are timezone-aware.
- Dependency satisfaction is based on the authoritative prerequisite task state.

### 5.6 TaskBlocker

Verify:

- Required identifiers and descriptions are present.
- The category belongs to the controlled catalogue.
- Optional source references are handled correctly.
- The creation timestamp is timezone-aware.
- A blocker does not grant permission to modify its source.
- An agent assertion alone cannot establish that a blocker is resolved.
- A BLOCKED snapshot cannot be constructed without at least one active blocker.

### 5.7 Request contracts

Verify the declared contracts:

- `TaskCreationRequest`
- `TaskUpdateRequest`
- `TaskListQuery`
- `TaskListResult`
- `TaskPriorityUpdateRequest`
- `TaskAssignmentRequest`
- `TaskUnassignmentRequest`
- `TaskDependencyRequest`
- `TaskActivationRequest`
- `TaskBlockRequest`
- `TaskUnblockRequest`
- `TaskCompletionRequest`
- `TaskFailureRequest`
- `TaskCancellationRequest`
- `TaskRetryRequest`
- `TaskRequestMetadata`

For each request, verify:

- Required fields.
- Optional-field semantics.
- Identifier validation.
- Version validation.
- Collection immutability.
- Rejection of unsupported values.
- Rejection of inconsistent combinations.
- Correct treatment of omitted fields versus explicitly empty collections.
- Preservation of correlation and causation metadata.
- Correct idempotency-key requirements.

For `TaskUpdateRequest`, verify that at least one mutable field is supplied and that fields owned by dedicated operations cannot be modified through administrative updates.

### 5.8 Operation results

Verify `TaskOperationResult` combinations:

| Status | Expected behavior |
|---|---|
| `SUCCESS` | Resulting task snapshot is present and consistent. |
| `REJECTED` | An appropriate controlled error is present. |
| `FAILED` | A known failure is reported. |
| `UNKNOWN` | The operation identifier is preserved and the outcome remains uncertain. |

Additional tests:

- A successful no-op returns the current task snapshot.
- An operation result is not modified when the task changes later.
- An UNKNOWN result is not converted into FAILED merely because the operation is temporarily unavailable.
- An UNKNOWN result is not treated as successful.
- Operation identifiers remain stable throughout reconciliation.

## 6. Task Creation Tests

### 6.1 Successful creation

| ID | Test | Expected result |
|---|---|---|
| TS-CR-001 | Create a valid task without dependencies | Task is created successfully. |
| TS-CR-002 | Create a task with completed prerequisites | Task is initially READY. |
| TS-CR-003 | Create a task with incomplete prerequisites | Task is initially PENDING. |
| TS-CR-004 | Create a task with multiple prerequisites | All relationships are persisted. |
| TS-CR-005 | Create a task with artifact references | References are preserved. |
| TS-CR-006 | Create a task with each supported task type | Valid type is preserved. |
| TS-CR-007 | Create a task with each supported priority | Valid priority is preserved. |
| TS-CR-008 | Create a task with empty optional collections | Empty collections are represented consistently. |
| TS-CR-009 | Create a task | A unique task identifier is generated. |
| TS-CR-010 | Create a task | Initial version is 1. |
| TS-CR-011 | Create a task | Creation and update timestamps are initialized consistently. |
| TS-CR-012 | Create a task | A task-created event is recorded through the established event infrastructure. |

Creation must not automatically assign or activate an agent.

Creation must not start a technical execution.

### 6.2 Validation failures

| ID | Test | Expected result |
|---|---|---|
| TS-CR-013 | Create without project identifier | Request rejected. |
| TS-CR-014 | Create with nonexistent project | Controlled project-not-found outcome. |
| TS-CR-015 | Create without title | Request rejected. |
| TS-CR-016 | Create without description | Request rejected. |
| TS-CR-017 | Create with unsupported task type | Request rejected. |
| TS-CR-018 | Create with unsupported priority | Request rejected. |
| TS-CR-019 | Create with duplicate dependency identifiers | Request rejected. |
| TS-CR-020 | Create with nonexistent prerequisite | Request rejected. |
| TS-CR-021 | Create with prerequisite from another project | Request rejected. |
| TS-CR-022 | Create with malformed artifact reference | Request rejected. |
| TS-CR-023 | Create with invalid request metadata | Request rejected. |
| TS-CR-024 | Create with inconsistent collection data | Request rejected. |

A rejected creation must not leave a partially persisted task or dependency relationship.

### 6.3 Dependency validation during creation

Verify:

- A task cannot depend on itself.
- A task cannot introduce a cycle into the resulting dependency graph.
- All prerequisites belong to the same project.
- Duplicate dependencies are rejected.
- Existing dependency relationships remain unchanged when creation fails.
- The initial READY/PENDING status reflects the authoritative prerequisite states at the time of creation.
- Concurrent graph changes cannot introduce an undetected cycle.

### 6.4 Identity and idempotency

Verify:

- Repeated requests with the same applicable idempotency key do not create duplicate logical tasks.
- Concurrent duplicate requests produce one logical creation.
- Reusing an idempotency key with incompatible request content is rejected.
- A lost response after successful creation can be reconciled without creating another task.
- Different idempotency keys represent distinct logical requests.
- Idempotency is scoped according to the interface contract.
- A task identifier is never reused after cancellation or deletion of an associated historical record.

## 7. Task Retrieval and Listing Tests

### 7.1 Retrieval by identifier

| ID | Test | Expected result |
|---|---|---|
| TS-RE-001 | Retrieve an existing task | Correct snapshot is returned. |
| TS-RE-002 | Retrieve a nonexistent task | None is returned. |
| TS-RE-003 | Retrieve a task after an update | Latest persisted snapshot is returned. |
| TS-RE-004 | Retrieve a task after reassignment | Current assignment is returned. |
| TS-RE-005 | Retrieve a task with dependencies | All current dependencies are returned. |
| TS-RE-006 | Retrieve a blocked task | Active blockers are returned. |
| TS-RE-007 | Retrieve a task after retry registration | Current logical task identity is preserved. |

### 7.2 Project isolation

Verify:

- A task is always associated with its original project.
- Listing a project never returns tasks belonging to another project.
- A task cannot be moved to another project through an update operation.
- A request referencing a task outside the authorized project scope is rejected by the responsible authorization boundary.
- Task identifiers do not permit access to another project's information without authorization.

### 7.3 Listing and pagination

Verify:

- Listing without filters returns all matching tasks.
- Status filters work correctly.
- Priority filters work correctly.
- Task-type filters work correctly.
- Assignee filters work correctly.
- Multiple filter categories use AND semantics.
- Multiple values within one category use OR semantics.
- Results use stable ordering by `task_id`.
- Limits are positive and respect the configured maximum.
- Invalid cursors are handled with controlled errors.
- Cursors are opaque to callers.
- The next cursor is absent when no further page exists.
- No task appears twice within an unchanged result set.
- Every returned task belongs to the requested project.

### 7.4 Changes during pagination

Test:

- A task is created between page requests.
- A task is updated between page requests.
- A task changes status between page requests.
- A task is assigned or unassigned between page requests.
- A task is added or removed from the current filter between page requests.

Verify that each page is evaluated against the data available when that page is queried.

Tests must not assume a global snapshot across multiple pagination requests.

## 8. Administrative Update Tests

### 8.1 Successful updates

Verify that each permitted field can be updated independently:

- Title.
- Description.
- Objectives.
- Constraints.
- Acceptance criteria.
- Task type.
- Artifact references.

Also verify combinations of multiple permitted fields.

An effective update must:

- Preserve all unrelated fields.
- Preserve task and project identity.
- Increment the task version exactly once.
- Update `updated_at`.
- Persist the resulting snapshot.
- Publish the appropriate task-updated event.

### 8.2 Invalid updates

Verify rejection of:

- Empty or invalid task identifiers.
- Non-positive expected versions.
- Requests without any mutable field.
- Unsupported task types.
- Invalid artifact references.
- Duplicate artifact references.
- Attempts to modify `project_id`.
- Attempts to modify `status`.
- Attempts to modify `priority` through the administrative update operation.
- Attempts to modify assignment or dependencies through the administrative update operation.
- Attempts to modify creation or update timestamps.
- Attempts to supply a new version directly.

### 8.3 No-op updates

Verify:

- Updating a field to its existing value returns a successful no-op where defined by the contract.
- A no-op does not increment the version.
- A no-op does not modify `updated_at`.
- A no-op does not publish a state-change event.
- A no-op returns the current task snapshot.
- Repeating a no-op remains consistent.

### 8.4 Repository outcome mapping

Verify correct handling of:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

The service must not interpret a stale update as a successful update.

Repository outcomes must be mapped to public operation results consistently.

## 9. Priority Management Tests

Verify:

- Each supported priority can be assigned.
- An unsupported priority is rejected.
- A priority change increments the task version exactly once.
- A no-op priority change does not increment the version.
- A stale expected version is rejected.
- Priority changes preserve unrelated task information.
- Priority changes produce the appropriate event.
- Concurrent priority updates cannot silently overwrite newer values.
- Priority does not bypass dependencies.
- Priority does not bypass project lifecycle restrictions.
- Priority does not bypass human approval requirements.
- Priority does not bypass Emergency Stop.
- CRITICAL priority does not override resource limits or authorization.

TaskService stores the effective priority. Scheduling behavior remains the responsibility of the relevant coordination and execution components.

## 10. Assignment Tests

### 10.1 Assignment

Verify:

- A valid agent assignment is accepted.
- A valid role assignment is accepted.
- Required assignment identifiers are validated.
- Unsupported assignee types are rejected.
- An assignment record receives a unique identifier.
- Assignment timestamps are timezone-aware.
- The assigning actor or component is preserved.
- Assignment changes increment the task version.
- The appropriate assignment event is published.
- An assignment does not automatically activate the task.
- An assignment does not invoke an agent.
- An assignment does not grant authorization.

### 10.2 Reassignment

Verify:

- Reassignment replaces the current assignment according to the interface contract.
- Previous assignment information remains available in task history.
- A reassignment event is distinguishable from a first assignment.
- Reassignment increments the task version exactly once.
- Repeated equivalent assignment requests follow the defined idempotency and no-op semantics.
- Concurrent reassignment requests cannot silently overwrite a newer assignment.

### 10.3 Unassignment

Verify:

- A valid unassignment removes the current assignment.
- Unassigning an already unassigned task follows the defined no-op semantics.
- Previous assignment history remains available.
- Unassignment increments the version only when the effective state changes.
- The appropriate event is published only for an effective change.
- A stale expected version is rejected.

### 10.4 Assignment boundaries

Verify that TaskService does not:

- Select an LLM provider.
- Validate model capabilities.
- Invoke an agent.
- Start an agent process.
- Infer authorization from assignment.
- Interpret assignment as evidence that work has started.

Agent compatibility and invocation remain the responsibility of AgentManager and the authorized platform path.

## 11. Dependency Management Tests

### 11.1 Adding dependencies

| ID | Test | Expected result |
|---|---|---|
| TS-DE-001 | Add a valid prerequisite | Dependency is persisted. |
| TS-DE-002 | Add an already completed prerequisite | Relationship is persisted and considered satisfied. |
| TS-DE-003 | Add an incomplete prerequisite to an eligible task | Task eligibility is recalculated according to the contract. |
| TS-DE-004 | Add a second valid prerequisite | Both relationships are preserved. |
| TS-DE-005 | Add an existing relationship again | No duplicate relationship is created. |
| TS-DE-006 | Add a prerequisite from another project | Request rejected. |
| TS-DE-007 | Add a nonexistent prerequisite | Controlled rejection. |
| TS-DE-008 | Add a self-dependency | Request rejected. |
| TS-DE-009 | Add a dependency that creates a cycle | Request rejected. |
| TS-DE-010 | Add a dependency with a stale task version | Version mismatch reported. |

### 11.2 Removing dependencies

Verify:

- An existing relationship can be removed when permitted.
- Removing a nonexistent relationship follows the defined no-op semantics.
- Removing a dependency does not modify the prerequisite task.
- Removing a dependency updates the dependent task consistently.
- A removal cannot silently invalidate an already progressed task.
- A stale expected version is rejected.
- The appropriate event is published for an effective removal.

### 11.3 Dependency graph integrity

Test at least:

- A simple linear dependency chain.
- Several independent prerequisites.
- A graph with multiple levels.
- A graph with shared prerequisites.
- A graph with a proposed cycle of length two.
- A graph with a proposed cycle of length three or more.
- A graph where the new relationship closes an existing indirect path.
- Concurrent attempts to introduce conflicting relationships.

Verify that cycle detection considers the complete resulting graph.

A rejected dependency change must not partially modify the graph.

### 11.4 Dependency state semantics

Verify:

- A prerequisite satisfies its dependency only when it reaches COMPLETED.
- FAILED does not satisfy a dependency.
- CANCELLED does not satisfy a dependency.
- An active or blocked prerequisite does not satisfy a dependency.
- A dependent task with incomplete prerequisites cannot be activated.
- Completing the final outstanding prerequisite makes the dependent task eligible for READY according to the lifecycle rules.
- Dependency state is based on authoritative task snapshots.
- Stale or unavailable prerequisite information does not produce false readiness.

### 11.5 Dependency concurrency and consistency

Verify:

- Concurrent dependency updates cannot introduce a cycle.
- A stale task version is rejected.
- A failed persistence operation does not leave a partially updated graph.
- Repository results are mapped correctly.
- Dependency updates and their required events are transactionally consistent.
- Concurrent task state changes do not cause an outdated dependency evaluation to be persisted as current.

## 12. Task Activation Tests

### 12.1 Successful activation

Verify:

- A READY task can be activated when all applicable prerequisites remain satisfied.
- The resulting status is ACTIVE.
- Activation increments the version exactly once.
- The activation reason and request metadata are preserved.
- The appropriate activation event is published.
- The task snapshot reflects the resulting state.

### 12.2 Activation rejection

Verify rejection when:

- The task does not exist.
- The task is PENDING.
- The task is BLOCKED.
- The task is FAILED and retry has not been registered.
- The task is COMPLETED.
- The task is CANCELLED.
- One or more dependencies remain incomplete.
- The project does not permit the operation.
- A required approval remains unresolved.
- The task version is stale.
- Required assignment or other business prerequisites are not satisfied.

The exact eligibility rules must follow the interface and lifecycle contract.

### 12.3 Activation semantics

Verify:

- READY means eligible for consideration, not already active.
- ACTIVE means TaskService has applied activation.
- ACTIVE does not imply an agent invocation is running.
- ACTIVE does not imply a technical execution is running.
- Repeated activation does not create duplicate logical effects.
- Concurrent activation requests cannot produce contradictory states.
- A successful activation does not bypass the Orchestrator.

## 13. Blocking and Unblocking Tests

### 13.1 Blocking

Verify:

- A valid blocker can be recorded.
- A task becomes BLOCKED when an active blocker is registered.
- Multiple blockers can be recorded.
- Each blocker has a unique identifier.
- Blocker category and description are validated.
- Optional source references are preserved.
- Blocking increments the task version when the effective state changes.
- The appropriate event is published.
- Existing blockers are not silently lost when a new blocker is added.

### 13.2 Invalid blocking requests

Verify rejection of:

- Empty blocker descriptions.
- Unsupported blocker categories.
- Invalid source references.
- Duplicate active blocker identifiers.
- Invalid task identifiers.
- Stale expected versions.
- Blocking operations that violate terminal-state rules.

### 13.3 Unblocking

Verify:

- A specific active blocker can be resolved through the declared operation.
- A task with remaining active blockers stays BLOCKED.
- A task with no remaining blockers becomes READY when all dependencies are satisfied.
- A task with no remaining blockers becomes PENDING when prerequisites remain incomplete.
- Unblocking an already resolved blocker follows the defined no-op semantics.
- Unblocking does not remove unrelated blockers.
- The resulting state and blocker collection remain consistent.
- An effective unblock increments the version exactly once.
- The appropriate event is published.

### 13.4 Blocker authority

Verify that:

- An agent cannot resolve a blocker merely by asserting that it is resolved.
- A blocker referring to an approval cannot be resolved without authoritative approval information.
- A blocker referring to a dependency cannot be resolved while that dependency remains incomplete.
- A blocker referring to an external resource requires authoritative evidence of resolution.
- TaskService does not modify the authoritative source represented by a blocker reference.
- Unavailable or contradictory source information does not produce false unblocking.

## 14. Task Completion Tests

### 14.1 Successful completion

Verify that completion is accepted only when the applicable acceptance conditions are satisfied.

Test:

- A task with all acceptance criteria satisfied.
- A task with valid completion evidence.
- A task requiring a review result.
- A task requiring test results.
- A task requiring an approval.
- A task with artifact references and corresponding evidence.
- A task with multiple independent acceptance conditions.

Verify that:

- The resulting status is COMPLETED.
- Completion increments the task version exactly once.
- Completion evidence and relevant references are preserved.
- The appropriate event is published.
- The operation result contains the resulting task snapshot.

### 14.2 Completion rejection

Verify rejection when:

- The task does not exist.
- The task is not in a permitted state.
- Acceptance criteria remain unsatisfied.
- Required evidence is missing.
- A required human approval is pending.
- A required approval was rejected.
- Approval refers to a different artifact version.
- Evidence references are invalid.
- The task version is stale.
- An unresolved operation makes completion unsafe.

### 14.3 Completion boundaries

Verify that TaskService does not:

- Execute tests.
- Perform code review.
- Approve artifacts.
- Infer successful acceptance from an agent response alone.
- Infer functional success from a successful process exit.
- Create or modify artifact contents.
- Replace ApprovalService decisions with local assumptions.

The tests must verify that authoritative evidence is consumed through the appropriate interfaces.

### 14.4 Terminal-state behavior

Verify:

- A completed task cannot be silently reactivated.
- A completed task cannot be modified through lifecycle operations that are not permitted.
- Repeated completion requests follow the declared idempotency behavior.
- Historical completion evidence remains preserved.
- A later operation cannot rewrite a previously recorded completion result.

## 15. Task Failure Tests

Verify:

- A permitted task can be marked FAILED.
- Failure requires a valid reason and relevant metadata.
- Failure references are preserved.
- Related operation or execution references are retained where applicable.
- The task version increments once for an effective failure transition.
- A task cannot be failed from an invalid lifecycle state.
- A stale expected version is rejected.
- A failure event is published.
- A known failure is distinguishable from an UNKNOWN operation outcome.
- Failure does not erase previous assignments, dependencies or historical records.

Verify that a failed task remains eligible only for the explicitly permitted next actions.

TaskService must not automatically retry a failed task.

## 16. Task Cancellation Tests

### 16.1 Cancellation behavior

Verify:

- A cancellable task can be cancelled.
- The resulting status is CANCELLED.
- Cancellation reason is preserved.
- Cancellation increments the task version exactly once.
- The appropriate event is published.
- Repeated cancellation follows the declared idempotency behavior.
- A stale expected version is rejected.
- Cancellation of a terminal task follows the declared transition rules.

### 16.2 Cancellation and technical execution

Verify that:

- Cancelling a task does not directly terminate a technical execution.
- TaskService delegates any required execution cancellation through the authorized platform path.
- A cancellation request does not imply confirmed process termination.
- ExecutionController remains the authority for technical execution state.
- The task and execution outcomes remain independently traceable.
- An uncertain execution outcome is not converted into a confirmed cancellation.

## 17. Task Retry Tests

### 17.1 Retry registration

Verify:

- A task in a permitted failed state can be considered for retry.
- An invalid task state is rejected.
- Retry requires the declared reason and metadata.
- Retry preserves the logical `task_id`.
- Retry does not create an unrelated new logical task.
- The retry relationship and historical attempt information are preserved.
- The resulting task state follows the interface contract.
- The task version increments exactly once for an effective retry registration.
- A retry event is published.

### 17.2 Retry validation

Verify rejection when:

- The task does not exist.
- The task is not eligible for retry.
- A previous operation remains unresolved.
- A potentially duplicating execution is still active.
- A previous execution has an uncertain outcome that has not been reconciled.
- The task is COMPLETED or CANCELLED.
- The expected version is stale.
- Required retry information is missing.

### 17.3 Retry boundaries

Verify:

- Task retry is a logical task operation.
- Execution retry is a separate technical operation owned by ExecutionController.
- TaskService does not start a new process.
- TaskService does not automatically invoke an agent.
- A task retry does not rewrite the previous attempt's historical result.
- A retry does not erase prior execution or agent invocation references.
- WorkflowCoordinator remains responsible for coordinating workflow progression after retry registration.

## 18. Optimistic Concurrency Tests

### 18.1 Version behavior

Verify:

- New tasks start at version 1.
- Each effective aggregate update increments the version exactly once.
- No-op operations do not increment the version.
- Stale expected versions are rejected.
- Version numbers never decrease.
- Version numbers are not reused.
- `updated_at` changes only when the aggregate is effectively modified.

### 18.2 Concurrent updates

Test simultaneous:

- Administrative updates.
- Priority changes.
- Assignment changes.
- Unassignment and reassignment.
- Dependency additions.
- Dependency removals.
- Activation and blocking.
- Blocking and unblocking.
- Completion and cancellation.
- Failure and retry registration.

Verify that:

- A stale update cannot overwrite a newer version.
- The repository determines conditional update outcomes atomically.
- Only valid transitions are persisted.
- No partially updated task aggregate is exposed.
- Conflicting operations return controlled outcomes.
- Event records correspond only to effective committed changes.

### 18.3 Dependency graph concurrency

Verify that two individually valid dependency requests cannot jointly introduce a cycle.

Tests must coordinate concurrent operations using synchronization barriers and verify the final persisted graph.

Application-level cycle checks alone are insufficient if concurrent changes can invalidate their result before persistence.

### 18.4 Persistence failure during concurrency

Verify:

- A failed write does not increment the persisted version.
- A failed write does not publish an event for an uncommitted change.
- A retry after a confirmed rollback can proceed safely.
- An uncertain write is reconciled before a potentially duplicating operation is attempted.
- Concurrent repository outcomes remain distinguishable.

## 19. Idempotency Tests

### 19.1 Request idempotency

For operations that support an idempotency key, verify:

- Repeated equivalent requests produce one logical effect.
- Concurrent duplicate requests do not create duplicate changes.
- A lost response after successful persistence can be reconciled.
- Reusing a key with incompatible request content is rejected.
- Repeated requests return the recorded logical outcome where required.
- Idempotency records remain consistent with task state and operation history.

### 19.2 Lifecycle idempotency

Verify repeated requests for:

- Activation.
- Blocking.
- Unblocking.
- Completion.
- Failure.
- Cancellation.
- Retry registration.

The tests must distinguish:

- A legitimate no-op because the requested state already exists.
- A duplicate delivery of the same logical operation.
- A conflicting request attempting a different transition.
- An operation whose previous outcome is unknown.

These cases must not be treated as equivalent.

### 19.3 Idempotency transaction consistency

Verify that task changes, operation records and required event/outbox records are consistent.

A task update must not be committed while its required idempotency or event record is silently lost.

If the operation outcome is uncertain, the service must preserve enough information to reconcile it without repeating a potentially non-idempotent effect.

## 20. Event and Transactional Outbox Tests

### 20.1 Event publication

Verify that the appropriate event is produced for each effective operation:

- `TASK_CREATED`
- `TASK_UPDATED`
- `TASK_ASSIGNED`
- `TASK_UNASSIGNED`
- `TASK_REASSIGNED`
- `TASK_PRIORITY_CHANGED`
- `TASK_DEPENDENCY_ADDED`
- `TASK_DEPENDENCY_REMOVED`
- `TASK_ACTIVATED`
- `TASK_BLOCKED`
- `TASK_UNBLOCKED`
- `TASK_COMPLETED`
- `TASK_FAILED`
- `TASK_CANCELLED`
- `TASK_RETRY_REGISTERED`

Verify that:

- The event type matches the operation.
- The event identifies the task and project.
- Correlation and causation identifiers are preserved.
- The event includes the relevant task version.
- The event schema and version are valid.
- Sensitive information is not included unnecessarily.
- No-op operations do not produce state-change events.

### 20.2 Transactional consistency

Verify:

- Task state and its required outbox record are committed atomically.
- A rollback leaves neither a partial task update nor an orphaned event.
- Event publication failure after persistence does not lose the persisted outbox record.
- An interrupted transaction does not expose a partially updated task.
- Duplicate event delivery does not produce duplicate task transitions.

### 20.3 Event ordering and versions

Verify:

- Events identify the task version they represent.
- Events for one task can be correlated with the corresponding aggregate changes.
- Consumers can distinguish older observations from newer task versions.
- Duplicate delivery is safely handled by the existing event-consumer infrastructure.
- TaskService does not introduce an independent Event Log or consumer-tracking mechanism.

Event ordering guarantees must remain within the boundaries provided by the platform event infrastructure.

## 21. Repository Contract Tests

### 21.1 TaskRepository

Verify the declared repository operations, including creation, retrieval, listing and conditional update behavior.

The repository must correctly support:

- Unique task identity.
- Project-scoped retrieval and listing.
- Stable pagination ordering.
- Optimistic concurrency.
- Atomic aggregate updates.
- Dependency and assignment persistence.
- Immutable snapshot reconstruction.
- Controlled persistence errors.

Verify the update outcomes:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

### 21.2 TaskDependencyService

Verify:

- Valid dependency relationships are accepted.
- Self-dependencies are rejected.
- Cross-project dependencies are rejected.
- Duplicate relationships are detected.
- Cycles are detected against the resulting graph.
- Invalid changes do not partially modify the graph.
- Concurrent changes cannot bypass cycle protection.
- Repository outcomes are propagated consistently.

### 21.3 TaskAssignmentService

Verify:

- Valid assignments are accepted.
- Invalid assignee information is rejected.
- Assignment replacement is consistent.
- Unassignment is consistent.
- Historical assignment information is preserved.
- Concurrent changes are detected.
- Assignment operations do not invoke agents.

### 21.4 TaskLifecycleManager

Verify:

- Permitted transitions are accepted.
- Prohibited transitions are rejected.
- Required transition prerequisites are validated.
- Version changes are consistent.
- Terminal-state rules are enforced.
- Blocker and dependency invariants are preserved.
- Uncertain operations are not converted into successful transitions.

### 21.5 History and operation repositories

Verify:

- Historical task information can be persisted and retrieved.
- Previous assignment and lifecycle information is preserved.
- Operation identifiers remain stable.
- Repeated operation lookups return the recorded outcome.
- Historical results are not silently overwritten by later operations.
- Incomplete operations can be identified for reconciliation.
- Persistence failures are reported consistently.

## 22. Persistence Integration Tests

### 22.1 Basic persistence

Using SQLite, verify:

- Task creation and retrieval.
- Administrative updates.
- Priority updates.
- Assignment changes.
- Dependency changes.
- Lifecycle transitions.
- Task history persistence.
- Operation record persistence.
- Task listing and pagination.
- Reloading snapshots after repository reconstruction.

### 22.2 Constraints and integrity

Verify:

- Unique task identifiers.
- Valid project references.
- Valid dependency references.
- No self-dependencies.
- No duplicate dependency relationships.
- Consistent assignment records.
- Valid task versions.
- Consistent blocker and status combinations.
- Referential integrity across task-related records.
- No orphaned records after failed transactions.

### 22.3 Transaction boundaries

Verify atomicity for:

- Task creation and initial dependencies.
- Task updates and event records.
- Assignment changes and history records.
- Dependency changes and task version updates.
- Lifecycle changes and event records.
- Retry registration and operation history.

### 22.4 Persistence failures

Simulate:

- Database unavailability.
- Constraint violations.
- Transaction rollback.
- Disk or write failure.
- Interrupted commit.
- Concurrent update conflicts.
- Corrupt or incomplete persisted records.

Verify that no false success is returned and that uncertain outcomes remain distinguishable from confirmed failures.

### 22.5 Migration compatibility

Verify:

- A new database can be initialized using the declared schema.
- Existing task records remain readable after compatible migrations.
- Historical records are preserved.
- Constraints remain valid after migration.
- Unsupported schema versions produce controlled errors.
- A failed migration does not leave a partially usable database.

## 23. Recovery and Uncertain Outcomes

### 23.1 Recovery objectives

Recovery tests must verify that TaskService can inspect incomplete operations without creating duplicate logical effects.

Recovery must preserve:

- Task identity.
- Task version.
- Operation identity.
- Historical results.
- Assignment and dependency relationships.
- Event and outbox consistency.

### 23.2 Interruption scenarios

Simulate interruption:

1. Before task creation persistence.
2. During task creation persistence.
3. After task creation but before response delivery.
4. During an administrative update.
5. After task update but before response delivery.
6. During assignment persistence.
7. During dependency update.
8. After dependency persistence but before event delivery.
9. During task activation.
10. During blocking or unblocking.
11. During completion.
12. During failure recording.
13. During cancellation.
14. During retry registration.
15. During operation-history persistence.
16. During outbox event processing.

For each scenario, verify:

- Persisted state is consistent or explicitly uncertain.
- Recovery can identify the affected operation.
- Duplicate effects are avoided.
- Historical records remain intact.
- Events are not published for uncommitted changes.
- Required events remain available for delivery after recovery.

### 23.3 UNKNOWN outcomes

Verify explicitly:

- UNKNOWN is not treated as FAILED.
- UNKNOWN is not treated as SUCCESS.
- A potentially committed operation is inspected before retry.
- An uncertain dependency update is reconciled before another graph mutation is attempted.
- An uncertain completion operation is not repeated blindly.
- An uncertain cancellation operation is not interpreted as confirmed cancellation.
- A lost response does not cause duplicate task creation.
- Reconciliation preserves the original operation identity.
- Historical observations are not rewritten to represent a later state.

### 23.4 Recovery boundaries

Verify that TaskService does not independently reconcile:

- Agent invocation state.
- Technical process state.
- Resource reservations.
- Workspace state.
- Approval decisions.
- Project lifecycle state.

It must obtain authoritative information from the responsible component or delegate the relevant recovery operation.

## 24. Integration Tests

### 24.1 ProjectService integration

Verify:

- Task creation requires an existing project.
- A nonexistent project produces a controlled rejection.
- Project identity is preserved.
- TaskService does not modify project administrative information.
- Project selection is not interpreted as project operational status.

### 24.2 WorkflowService integration

Verify:

- Task operations respect authoritative project lifecycle restrictions.
- Activation is rejected when the project is paused or otherwise disallows new work.
- TaskService does not change project phase.
- TaskService does not independently modify project operational status.
- WorkflowService errors are propagated or mapped consistently.

### 24.3 ApprovalService integration

Verify:

- Pending approval conditions prevent operations that require approval.
- Rejected approvals are not treated as satisfied.
- Approval for a different artifact version does not satisfy the required condition.
- Missing or unavailable approval information does not produce false success.
- TaskService does not create or decide human approvals.

### 24.4 WorkflowCoordinator integration

Verify:

- WorkflowCoordinator can retrieve task information through the declared interface.
- WorkflowCoordinator can request task activation through the supported contract.
- TaskService remains authoritative for task state.
- WorkflowCoordinator does not directly modify task persistence.
- TaskService does not implement workflow planning.
- Task events can be consumed by WorkflowCoordinator through the established event infrastructure.

The tests must also verify that the known conceptual TaskService signatures in `workflow-coordinator-interface.md` are aligned with the authoritative TaskService interface before testing against concrete implementations.

In particular, verify compatibility for:

- Task retrieval.
- Project task listing and pagination.
- Activation request structure and metadata.

Until that interface alignment is completed, integration tests must use an explicit adapter or a documented compatibility fixture rather than assuming the two interface documents already define identical signatures.

### 24.5 AgentManager integration

Verify:

- Assignment information can be supplied to the authorized agent-invocation path.
- Assignment does not itself invoke an agent.
- Agent invocation results can be associated with the relevant task through the established contracts.
- TaskService does not duplicate agent lifecycle state.
- TaskService does not bypass Orchestrator authorization.

### 24.6 ExecutionController integration

Verify:

- Technical executions can reference their logical task.
- TaskService does not start or stop technical processes directly.
- Execution outcomes remain distinct from task outcomes.
- A successful execution does not automatically complete the task.
- An uncertain execution outcome does not become a confirmed task failure or completion.
- Task retry and technical execution retry remain separate operations.

## 25. Concurrency and Race-Condition Tests

Test simultaneous operations involving:

- Two administrative updates to the same task.
- Priority update and administrative update.
- Assignment and unassignment.
- Two reassignment requests.
- Dependency additions from different tasks.
- Dependency addition and removal.
- Dependency update and task completion.
- Activation and blocking.
- Blocking and unblocking.
- Completion and cancellation.
- Failure and retry registration.
- Task update and event publication.

Verify:

- Optimistic concurrency prevents stale overwrites.
- The persisted task aggregate remains internally consistent.
- Dependency graph integrity is preserved.
- Only valid state transitions are committed.
- No duplicate operation effects occur.
- Events correspond to committed versions.
- Concurrent operations return explicit and consistent outcomes.
- No task can be activated using stale prerequisite information.

Use synchronization barriers and controlled repository implementations to reproduce race conditions deterministically.

Tests must verify observable invariants rather than assume a particular thread scheduling order.

## 26. Security Tests

### 26.1 Authorization boundaries

Verify that:

- TaskService does not independently grant permissions.
- Request metadata does not grant authorization.
- An assignment does not authorize an agent invocation.
- An agent cannot directly bypass Orchestrator controls.
- Privileged task operations follow the authorized platform path.
- Unauthorized requests are rejected before protected state is modified.
- Human approval requirements cannot be overridden by an agent or internal task operation.

### 26.2 Project isolation

Verify:

- A task cannot be accessed outside the caller's authorized project scope.
- A task cannot acquire a dependency on a task from another project.
- A task cannot be moved between projects through an update.
- Listing and retrieval do not expose unauthorized project information.
- Artifact references do not bypass artifact access controls.

### 26.3 Sensitive information

Verify:

- Logs do not expose secrets or credentials.
- Public errors do not expose stack traces or internal paths.
- Task descriptions and constraints are not unintentionally copied into unrelated diagnostics.
- Operation metadata is filtered appropriately.
- Sensitive artifact information is not exposed through task snapshots without authorization.

### 26.4 Malformed and hostile input

Verify controlled rejection of:

- Invalid identifiers.
- Oversized or malformed text fields.
- Invalid collection structures.
- Unsupported enumeration values.
- Malformed artifact references.
- Invalid pagination cursors.
- Malformed request metadata.
- Unexpected nested mutable objects.
- Invalid timestamps and versions.

## 27. Observability and Traceability Tests

Verify that relevant logs and events include:

- `task_id`.
- `project_id`.
- `operation_id`.
- `correlation_id`.
- `causation_id`, when applicable.
- Task version.
- Operation type.
- Operation outcome.
- Relevant error category.

Verify:

- Correlation identifiers propagate through delegated operations.
- Operation identifiers remain stable during recovery.
- Errors identify the responsible component where appropriate.
- Logs distinguish rejected, failed and uncertain operations.
- Sensitive values are filtered.
- Historical task results remain available for diagnosis.
- No-op operations are distinguishable from effective changes.
- Event records can be correlated with the task version they represent.

TaskService must use the platform's existing logging and observability conventions rather than introducing an independent monitoring subsystem.

## 28. Architectural Boundary Tests

Verify the following prohibited behaviors:

| ID | Prohibited behavior | Expected result |
|---|---|---|
| TS-AR-001 | TaskService changes project phase | Operation is delegated to WorkflowService. |
| TS-AR-002 | TaskService changes project operational status | Operation is delegated to WorkflowService. |
| TS-AR-003 | TaskService plans overall workflow progression | Responsibility remains with WorkflowCoordinator. |
| TS-AR-004 | TaskService authorizes an operation independently | Authorization remains with Orchestrator. |
| TS-AR-005 | TaskService creates or decides human approvals | Responsibility remains with ApprovalService. |
| TS-AR-006 | TaskService invokes an agent directly | Invocation remains with AgentManager through the authorized path. |
| TS-AR-007 | TaskService communicates directly with an LLM provider | Operation is prohibited. |
| TS-AR-008 | TaskService starts or stops technical processes | Responsibility remains with ExecutionController. |
| TS-AR-009 | TaskService reserves technical resources | Responsibility remains with ResourceManager. |
| TS-AR-010 | TaskService creates or deletes workspaces | Responsibility remains with WorkspaceManager. |
| TS-AR-011 | TaskService modifies artifact contents | Responsibility remains with the artifact-management component. |
| TS-AR-012 | TaskService performs Git operations | Responsibility remains with GitService. |
| TS-AR-013 | TaskService creates a separate event infrastructure | Existing Event Log and Transactional Outbox are reused. |
| TS-AR-014 | TaskService duplicates project lifecycle state | Project lifecycle remains authoritative in WorkflowService. |
| TS-AR-015 | TaskService duplicates agent invocation state | AgentManager remains authoritative. |
| TS-AR-016 | TaskService duplicates technical execution state | ExecutionController remains authoritative. |

These tests should use dependency inspection, interface-level fakes and controlled component tests to detect prohibited dependencies and calls.

## 29. System and End-to-End Tests

System tests verify complete task-management scenarios through the authorized application path.

### Scenario A — Create and retrieve a task

1. Create a project.
2. Create a task within that project.
3. Retrieve the task.
4. Verify its identity, initial status, version and information.
5. Verify the creation event.

Expected result: the task is persisted and retrievable with consistent information.

### Scenario B — Create a task with dependencies

1. Create prerequisite tasks.
2. Complete the prerequisites through valid operations.
3. Create a dependent task.
4. Verify its initial status.
5. Retrieve its dependency relationships.

Expected result: the dependent task is READY when all prerequisites are satisfied.

### Scenario C — Create a task with an incomplete dependency

1. Create a prerequisite task that is not completed.
2. Create a dependent task.
3. Attempt activation.

Expected result: the task remains PENDING and activation is rejected.

### Scenario D — Activate an eligible task

1. Create a READY task.
2. Submit a valid activation request through the authorized path.
3. Retrieve the task.

Expected result: the task becomes ACTIVE without automatically invoking an agent or starting a technical execution.

### Scenario E — Update task information

1. Create a task.
2. Update its description and acceptance criteria.
3. Retrieve the task.
4. Verify version and event information.

Expected result: the update is persisted without changing unrelated fields.

### Scenario F — Concurrent updates

1. Retrieve the same task version from two independent clients.
2. Submit two conflicting updates.
3. Verify both operation results.

Expected result: a stale update is rejected and no newer information is silently overwritten.

### Scenario G — Assignment and reassignment

1. Create a task.
2. Assign it to an agent or role.
3. Reassign it.
4. Retrieve its current assignment and history.

Expected result: the current assignment is correct and previous assignment information remains traceable.

### Scenario H — Dependency cycle rejection

1. Create a valid dependency chain.
2. Attempt to add a relationship that closes a cycle.
3. Retrieve the affected tasks.

Expected result: the new relationship is rejected and the graph remains unchanged.

### Scenario I — Block and unblock a task

1. Create an eligible task.
2. Register a blocker.
3. Verify BLOCKED status.
4. Resolve the blocker through an authorized operation.
5. Verify the resulting status.

Expected result: the task returns to READY only when all other prerequisites are satisfied.

### Scenario J — Complete a task

1. Create and activate a task.
2. Provide the required acceptance evidence.
3. Verify applicable approval conditions.
4. Submit completion.
5. Retrieve the task.

Expected result: the task becomes COMPLETED only after its required acceptance conditions are satisfied.

### Scenario K — Reject unsupported completion

1. Create and activate a task.
2. Leave a required acceptance condition unsatisfied.
3. Attempt completion.

Expected result: completion is rejected and the task remains in its previous state.

### Scenario L — Fail and retry a task

1. Create and activate a task.
2. Record a confirmed failure.
3. Register a valid retry.
4. Retrieve the task and its history.

Expected result: the logical task identity is preserved, and the previous attempt remains traceable.

### Scenario M — Cancel a task with an associated execution

1. Create and activate a task.
2. Associate a technical execution.
3. Request task cancellation.
4. Reconcile the technical execution through ExecutionController.
5. Retrieve both task and execution information.

Expected result: task cancellation and technical termination remain separate, independently traceable outcomes.

### Scenario N — Recover an uncertain operation

1. Submit a task operation.
2. Simulate interruption after persistence but before response delivery.
3. Restart the service.
4. Reconcile the operation.
5. Repeat the original request.

Expected result: the original operation is identified and no duplicate logical effect is created.

### Scenario O — Recover an undelivered event

1. Commit a task update and its outbox record.
2. Interrupt event delivery.
3. Restart the event infrastructure.
4. Deliver the pending event.
5. Verify consumer behavior.

Expected result: the event is eventually delivered without duplicating the task update.

### Scenario P — Project isolation

1. Create two projects.
2. Create tasks in both projects.
3. Attempt cross-project dependency creation and unauthorized retrieval.

Expected result: cross-project relationships and unauthorized access are rejected.

## 30. Test Execution Strategy

### 30.1 Development cycle

During implementation, run tests in this order:

1. Contract and validation unit tests.
2. Task lifecycle and dependency unit tests.
3. Repository contract tests.
4. TaskService component tests.
5. Persistence integration tests.
6. Event and application-service integration tests.
7. Concurrency and idempotency tests.
8. Recovery and resilience tests.
9. Security and architectural boundary tests.
10. System and end-to-end tests.

Fast tests should run frequently. More expensive tests should run at appropriate integration and release checkpoints.

### 30.2 Continuous integration

The CI pipeline should execute:

- Unit tests on every relevant change.
- Contract tests on every relevant change.
- Component tests on every relevant change.
- SQLite persistence tests on every relevant change.
- Integration tests on changes affecting component boundaries.
- Concurrency and recovery tests before merge or release.
- System tests at the agreed integration checkpoints.

A failed mandatory test suite must prevent the change from being considered validated.

### 30.3 Test environment

Ordinary automated tests must run without:

- A live LLM provider.
- External model APIs.
- Production databases.
- Production credentials.
- External artifact services.
- Uncontrolled network dependencies.

Use isolated temporary databases and deterministic test fixtures.

### 30.4 Test isolation

Each test must:

- Use isolated task and project identifiers.
- Avoid dependence on test execution order.
- Clean up temporary persistence resources.
- Control timestamps and generated identifiers.
- Avoid sharing mutable fixture state between tests.
- Restore injected failures and mocked service outcomes after execution.

### 30.5 Regression strategy

When a defect is found:

1. Add a test reproducing the defect.
2. Verify that the test fails against the defective implementation.
3. Correct the implementation.
4. Verify the new test passes.
5. Run the relevant regression suite.
6. Confirm that related component contracts remain compatible.

## 31. Acceptance Criteria

TaskService implementation is considered sufficiently validated for its initial release when:

1. All public contracts pass their validation and immutability tests.
2. All declared operations have positive and negative test coverage.
3. Task identity and project ownership remain stable.
4. Task creation and retrieval work correctly.
5. Listing and pagination respect the declared semantics.
6. Administrative updates preserve unrelated information.
7. Priority and assignment operations behave consistently.
8. Dependency relationships remain valid and acyclic.
9. Concurrent dependency changes cannot introduce cycles.
10. All permitted task lifecycle transitions are tested.
11. Prohibited lifecycle transitions are rejected.
12. READY and ACTIVE semantics are verified.
13. Blocking and unblocking preserve blocker consistency.
14. Completion requires the applicable acceptance conditions.
15. Failure and cancellation preserve historical information.
16. Task retry is distinguishable from technical execution retry.
17. Optimistic concurrency prevents stale updates.
18. Idempotency prevents duplicate logical effects.
19. UNKNOWN outcomes are reconciled without blind retries.
20. Task state and required outbox records remain transactionally consistent.
21. Persistence survives repository reconstruction and service restart.
22. Integration contracts with responsible platform components are verified.
23. Security and project-isolation tests pass.
24. Architectural boundary tests detect no prohibited responsibility duplication.
25. System scenarios demonstrate the expected end-to-end behavior.
26. Logs and operation records provide sufficient traceability.
27. No critical test depends on an uncontrolled external service.

## 32. Explicitly Deferred Tests

The following tests are not required for the initial MVP unless implementation decisions make them necessary:

- Distributed task repositories.
- Multi-region task replication.
- Distributed dependency graph coordination.
- High-volume task scheduling benchmarks.
- Dynamic task-type plugin loading.
- User-defined dependency graph languages.
- Advanced task prioritization algorithms.
- Automated task decomposition quality.
- LLM-based acceptance evaluation quality.
- Automated selection of agents for assignments.
- Cross-project task dependencies.
- Distributed transaction coordination across multiple services.

These capabilities may be addressed in later versions without weakening the MVP's core correctness, concurrency, idempotency, security and recovery guarantees.

---

**End of document**