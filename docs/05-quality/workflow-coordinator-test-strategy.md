# WorkflowCoordinator — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Test Strategy  
**Version:** 0.2  
**Date:** 2026-12-20  
**Status:** Proposed  
**Destination:** `docs/05-quality/workflow-coordinator-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the `WorkflowCoordinator` component.

The objective is to verify that WorkflowCoordinator:

- Evaluates the current logical workflow state using authoritative information.
- Identifies eligible workflow actions without duplicating domain rules.
- Produces valid, consistent and traceable action plans.
- Coordinates actions through the responsible platform components.
- Preserves coordination progress and action outcomes.
- Handles partial completion and uncertain outcomes safely.
- Processes persisted events idempotently.
- Prevents conflicting concurrent coordination operations.
- Recovers interrupted coordination without duplicating logical operations.
- Respects authorization, human approval, project status and Emergency Stop restrictions.
- Preserves the architectural boundaries established by the platform.
- Consumes the public interfaces of dependent services without introducing alternative contracts or bypassing their business rules.

The strategy covers unit, component, contract, integration, system, concurrency, security and recovery tests.

## 2. Scope

### 2.1 In scope

- Coordination request validation.
- Workflow evaluation.
- Workflow condition handling.
- Workflow action planning.
- Action-plan validation.
- Individual action coordination.
- Coordination and action status management.
- Coordination and action persistence.
- Event processing and consumer idempotency.
- Request and action idempotency.
- Optimistic concurrency control.
- Stale-plan detection and revalidation.
- Partial completion.
- Recovery and reconciliation.
- Error handling.
- Security and architectural boundaries.
- Observability and traceability.
- Compatibility with the authoritative ProjectService, WorkflowService, TaskService and ApprovalService contracts.
- Correct construction of service requests from workflow actions.
- Correct handling of service operation results, including rejected and uncertain outcomes.
- Correct use of TaskService pagination and task-version semantics.

### 2.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Project business rules and persistence inside `ProjectService`.
- Lifecycle and phase-transition rules inside `WorkflowService`.
- Task state, dependency and activation rules inside `TaskService`.
- Approval creation, decisions and validation inside `ApprovalService`.
- Authorization decisions owned by `Orchestrator`.
- Agent invocation lifecycle owned by `AgentManager`.
- Technical execution and scheduling owned by `ExecutionController`.
- Resource accounting owned by `ResourceManager`.
- Event persistence, delivery and retry infrastructure.
- Artifact storage and version management.
- Functional correctness of generated software.

WorkflowCoordinator tests may verify integration contracts with these components, but must not duplicate their internal test suites.

## 3. Testing Principles

1. Test public contracts independently of implementation details.
2. Prefer deterministic tests using fakes, stubs and controlled fault injection.
3. Verify both successful behavior and prohibited behavior.
4. Keep workflow coordination separate from domain business rules.
5. Use authoritative service information rather than duplicated domain state.
6. Persist action plans before dispatching their actions.
7. Test partial completion explicitly.
8. Treat uncertain outcomes as first-class states.
9. Never blindly retry an operation whose outcome is unknown.
10. Verify idempotency under duplicate requests and event delivery.
11. Test concurrency and recovery, not only sequential execution.
12. Avoid arbitrary wall-clock delays; use controlled clocks and synchronization.
13. Do not require a live LLM provider for ordinary automated tests.
14. Do not infer approval, task completion or project transitions from missing information.
15. Verify that a failed or uncertain operation is never reported as successful.
16. Preserve historical coordination and action information.
17. Reuse existing platform contracts and infrastructure rather than introducing parallel mechanisms.
18. Use the exact public request and result contracts of dependent services.
19. Do not silently adapt stale or incompatible requests by discarding concurrency information.
20. Revalidate authoritative state before dispatching an action whose prerequisites may have changed.
21. Distinguish a successful coordination operation from successful completion of the project or task.
22. Treat service responses as authoritative only within the responsibility of the service that produced them.

## 4. Test Levels

| Level | Purpose |
|---|---|
| Unit | Verify individual evaluators, planners, validators and coordination rules |
| Component | Verify WorkflowCoordinator behavior through its public interface |
| Contract | Verify compatibility with declared dependency and event contracts |
| Integration | Verify persistence and interactions with real application-service implementations |
| System | Verify complete workflow progression across platform components |
| Concurrency | Verify coordination under simultaneous requests and event delivery |
| Security | Verify authorization boundaries and prohibited operations |
| Recovery | Verify reconciliation after interruption and uncertain outcomes |

## 5. Test Fixtures and Test Doubles

### 5.1 Canonical workflow fixtures

Use a deterministic set of project and workflow snapshots.

| Fixture | Description |
|---|---|
| WF-001 | Project in INITIATION with ACTIVE status and no outstanding actions |
| WF-002 | Project in REQUIREMENTS with requirements awaiting completion |
| WF-003 | Project in ARCHITECTURE with required artifacts available |
| WF-004 | Project in IMPLEMENTATION with eligible pending tasks |
| WF-005 | Project in VALIDATION with tests pending |
| WF-006 | Project in DELIVERY with required approvals satisfied |
| WF-007 | Project in WAITING_APPROVAL |
| WF-008 | Project in BLOCKED |
| WF-009 | Project in PAUSED |
| WF-010 | Project in COMPLETED |
| WF-011 | Project in CANCELLED |
| WF-012 | Project with unmet task dependencies |
| WF-013 | Project with an outstanding human approval |
| WF-014 | Project with an unresolved action outcome |
| WF-015 | Project with an active Emergency Stop |
| WF-016 | Project with a stale workflow snapshot |
| WF-017 | Project with partially completed coordination actions |
| WF-018 | Project with inconsistent or incomplete information |
| WF-019 | Project with more tasks than can be returned in one TaskService page |
| WF-020 | Project whose task state changes between task-list pages |
| WF-021 | Project with a task whose version changes after workflow evaluation |
| WF-022 | Project with a task activation operation returning UNKNOWN |
| WF-023 | Project with a task activation operation rejected due to stale version |
| WF-024 | Project with multiple eligible tasks and mixed activation outcomes |

Each fixture must use distinct project, task, artifact, approval, event, coordination, plan and action identifiers.

Task fixtures must include the task version and the relevant dependency information required by the TaskService contract.

### 5.2 Required test doubles

#### FakeWorkflowEvaluator

Simulates authoritative workflow evaluation.

It must support:

- Valid workflow evaluations.
- Eligible and ineligible tasks.
- Pending approvals.
- Missing or inconsistent information.
- Blocked and waiting conditions.
- Evaluation failures.
- Deterministic results for equivalent inputs.

It must not modify project or task state.

#### FakeWorkflowPlanner

Simulates action-plan generation.

It must support:

- Valid plans.
- Empty plans.
- Multiple independent actions.
- Actions with dependencies.
- Invalid plans.
- Duplicate action identifiers.
- Cyclic dependencies.
- Invalid parameters.
- Deterministic action identifiers and idempotency keys.

It must not execute actions or authorize operations.

#### FakeWorkflowActionCoordinator

Simulates individual action coordination through application-service contracts.

It must support:

- Successful actions.
- Waiting and blocked outcomes.
- Rejected actions.
- Confirmed failures.
- Uncertain outcomes.
- Duplicate dispatch attempts.
- Stale action prerequisites.
- Controlled interruptions.
- Results arriving in different orders.

The fake must implement the declared `execute_action` contract.

#### FakeProjectService

Simulates authoritative project information and controlled project operations.

It must support:

- Existing and nonexistent projects.
- Valid project snapshots.
- Project state changes.
- Stale snapshots.
- Controlled service failures.

#### FakeWorkflowService

Simulates workflow state and lifecycle operations.

It must support:

- Authoritative workflow state retrieval.
- Accepted phase transitions.
- Accepted operational-status transitions.
- Rejected transitions.
- Invalid workflow states.
- Concurrent modifications.

The fake must represent service outcomes without duplicating the actual lifecycle business rules.

#### FakeTaskService

Simulates the authoritative TaskService public interface.

It must implement the declared public contracts rather than simplified conceptual signatures.

It must support:

- `get_task(task_id)` returning a `TaskSnapshot` or `None`.
- `list_project_tasks(query: TaskListQuery)` returning `TaskListResult`.
- Filtering and pagination according to `TaskListQuery`.
- Stable cursor handling for successive pages.
- Empty pages and end-of-list behavior.
- Task snapshots with different versions.
- Tasks with satisfied and unsatisfied dependencies.
- Successful activation through `TaskActivationRequest`.
- Rejected activation.
- Version mismatch during activation.
- Concurrent task-state changes.
- `UNKNOWN` operation outcomes.
- Operation references and error information.
- Controlled service unavailability.
- Reconciliation of previously submitted activation operations where supported by the TaskService contract.

The fake must verify that WorkflowCoordinator:

- Uses `TaskListQuery`, not a project identifier passed as a substitute for the query.
- Consumes `TaskListResult`, including its pagination information.
- Uses `TaskActivationRequest`, not a task identifier and free-form reason.
- Preserves the expected task version.
- Preserves `TaskRequestMetadata`.
- Does not silently replace a stale expected version with a newer one.
- Does not assume that a task is activated merely because it was previously considered eligible.

Task dependency and activation rules remain owned by TaskService. The fake must simulate their outcomes rather than independently reimplementing those rules.

#### FakeApprovalService

Simulates approval retrieval.

It must support:

- Pending approvals.
- Approved approvals.
- Rejected approvals.
- Change-requested decisions.
- Missing approvals.
- Approvals associated with different artifact versions.

It must not create or decide approvals on behalf of ApprovalService.

#### FakeOrchestrator

Simulates the authorized coordination path.

It must support:

- Accepted and rejected coordination requests.
- Authorization failures.
- Agent invocation requests.
- Proposal evaluation outcomes.
- Delegated application-service operations.
- Execution coordination requests.
- Controlled failures and uncertain outcomes.

It must allow tests to verify that WorkflowCoordinator never bypasses the Orchestrator.

#### FakeWorkflowCoordinationRepository

Simulates coordination persistence.

It must support the declared repository operations:

- `create`
- `get`
- `update`
- `find_incomplete`

It must support:

- Missing coordination records.
- Duplicate creation attempts.
- Expected-version validation.
- Concurrent updates.
- Persistence failures.
- Reloading persisted records.
- Finding incomplete coordination records.

#### FakeWorkflowActionRepository

Simulates action-plan and action-result persistence.

It must support:

- Saving and retrieving plans.
- Saving and retrieving action results.
- Duplicate result handling.
- Persistence failures.
- Preserving previously recorded outcomes.
- Reloading records after simulated restart.

#### FakeEventSource

Simulates delivery from the existing persisted Event Log.

It must support:

- Valid persisted events.
- Duplicate event delivery.
- Out-of-order events where permitted by infrastructure.
- Redelivery after processing failure.
- Interrupted processing.
- Stable event identifiers and metadata.

Event envelope and consumer-tracking contracts must reuse the existing platform infrastructure.

#### FakeClock

Provides deterministic control over timestamps.

It must support:

- Advancing time.
- Verifying creation and update timestamps.
- Verifying action completion timestamps.
- Simulating elapsed recovery intervals.

Tests must not depend on arbitrary sleep intervals.

## 6. Unit Tests

### 6.1 Coordination request validation

Verify the `WorkflowCoordinationRequest` contract.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-001 | Submit a valid coordination request | Request accepted |
| WC-UT-002 | Submit a request without project identifier | Request rejected |
| WC-UT-003 | Submit an invalid trigger type | Request rejected |
| WC-UT-004 | Submit an invalid trigger reference | Request rejected when required by trigger type |
| WC-UT-005 | Submit an empty correlation identifier | Request rejected |
| WC-UT-006 | Submit an invalid contract version | Request rejected |
| WC-UT-007 | Submit a request referencing a nonexistent project | Controlled project-not-found outcome |
| WC-UT-008 | Submit inconsistent trigger metadata | Request rejected |
| WC-UT-009 | Verify request immutability | Original request remains unchanged |
| WC-UT-010 | Verify requester identification | `requested_by` is preserved but is not treated as authorization |
| WC-UT-011 | Submit a request with an unsupported trigger reference | Controlled rejection |
| WC-UT-012 | Repeat an equivalent request | Existing coordination is identified according to the idempotency contract |

Structural validation and authorization must remain distinct.

The Orchestrator is responsible for validating authorization before privileged coordination begins.

### 6.2 Workflow evaluation

Verify that `WorkflowEvaluator.evaluate` produces a valid `WorkflowEvaluation`.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-013 | Evaluate a valid project snapshot | Evaluation succeeds |
| WC-UT-014 | Evaluate a project with eligible actions | Outcome is `ACTIONS_AVAILABLE` |
| WC-UT-015 | Evaluate a project with no eligible actions | Outcome is `NO_ACTION_REQUIRED` when appropriate |
| WC-UT-016 | Evaluate a project awaiting an external condition | Outcome is `WAITING` |
| WC-UT-017 | Evaluate a project with a blocking condition | Outcome is `BLOCKED` |
| WC-UT-018 | Evaluate a project requiring intervention | Outcome is `INTERVENTION_REQUIRED` |
| WC-UT-019 | Evaluate a project with unmet task dependencies | Dependent tasks are not identified as eligible |
| WC-UT-020 | Evaluate a project with pending approval | Approval condition remains unsatisfied |
| WC-UT-021 | Evaluate a project in PAUSED status | Normal progression is not proposed |
| WC-UT-022 | Evaluate a project in BLOCKED status | Blocking condition is preserved |
| WC-UT-023 | Evaluate a project in WAITING_APPROVAL status | Approval prerequisite remains explicit |
| WC-UT-024 | Evaluate a project in COMPLETED status | No new development work is proposed |
| WC-UT-025 | Evaluate a project in CANCELLED status | No new development work is proposed |
| WC-UT-026 | Evaluate during Emergency Stop | No prohibited action is proposed |
| WC-UT-027 | Evaluate with missing authoritative information | Information-unavailable condition is reported |
| WC-UT-028 | Evaluate with contradictory information | Inconsistency is reported |
| WC-UT-029 | Evaluate equivalent snapshots repeatedly | Equivalent evaluation results are produced |
| WC-UT-030 | Verify evaluation immutability | Evaluation data cannot be modified after construction |

Evaluation must not modify project, task, approval or execution state.

### 6.3 Workflow condition handling

Verify the declared `WorkflowCondition` contract and condition types.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-031 | Evaluate a satisfied prerequisite | No blocking condition is produced |
| WC-UT-032 | Evaluate an unsatisfied prerequisite | Relevant condition is reported |
| WC-UT-033 | Evaluate a pending task dependency | `TASK_DEPENDENCY_PENDING` is reported |
| WC-UT-034 | Evaluate a pending approval | `APPROVAL_PENDING` is reported |
| WC-UT-035 | Evaluate an unavailable resource condition | `RESOURCE_UNAVAILABLE` is reported when authoritative information exists |
| WC-UT-036 | Evaluate a paused project | `PROJECT_PAUSED` is reported |
| WC-UT-037 | Evaluate a blocked project | `PROJECT_BLOCKED` is reported |
| WC-UT-038 | Evaluate Emergency Stop | `EMERGENCY_STOP_ACTIVE` is reported |
| WC-UT-039 | Evaluate unavailable information | `INFORMATION_UNAVAILABLE` is reported |
| WC-UT-040 | Evaluate inconsistent state | `STATE_INCONSISTENCY` is reported |
| WC-UT-041 | Evaluate a condition requiring intervention | `EXTERNAL_INTERVENTION_REQUIRED` is reported |
| WC-UT-042 | Verify condition source reference | Authoritative source is preserved when available |
| WC-UT-043 | Verify condition blocking semantics | Blocking flag matches the evaluation result |

Conditions must be traceable to authoritative service information or verified platform state.

### 6.4 Approval and artifact-version conditions

| ID | Test | Expected result |
|---|---|---|
| WC-UT-044 | Evaluate a valid approval for the required artifact version | Approval condition is satisfied |
| WC-UT-045 | Evaluate a pending approval | Progression remains waiting |
| WC-UT-046 | Evaluate a rejected approval | Required progression is not authorized |
| WC-UT-047 | Evaluate a REQUEST_CHANGES decision | Required return or intervention is identified |
| WC-UT-048 | Evaluate approval for a different artifact version | Approval does not satisfy the condition |
| WC-UT-049 | Evaluate a missing approval record | Condition remains unresolved |
| WC-UT-050 | Evaluate contradictory approval information | Inconsistency is reported |

WorkflowCoordinator must not infer approval from user messages, agent recommendations or absence of rejection.

### 6.5 Workflow action planning

Verify `WorkflowPlanner.create_plan`.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-051 | Plan from an `ACTIONS_AVAILABLE` evaluation | Valid action plan is produced |
| WC-UT-052 | Plan from a `WAITING` evaluation | No prohibited action is proposed |
| WC-UT-053 | Plan from a `BLOCKED` evaluation | Blocking condition is preserved |
| WC-UT-054 | Plan from `NO_ACTION_REQUIRED` | Empty plan is produced |
| WC-UT-055 | Plan multiple independent actions | All eligible actions are represented |
| WC-UT-056 | Plan actions with dependencies | Prerequisites are preserved |
| WC-UT-057 | Plan with an unsatisfied prerequisite | Dependent action is excluded |
| WC-UT-058 | Plan with an unresolved approval | Approval-dependent action is excluded |
| WC-UT-059 | Plan from an invalid evaluation | Planning is rejected |
| WC-UT-060 | Plan from inconsistent information | No unsupported action is produced |
| WC-UT-061 | Validate duplicate action identifiers | Invalid plan is rejected |
| WC-UT-062 | Validate cyclic action dependencies | Invalid plan is rejected |
| WC-UT-063 | Validate unknown action types | Invalid plan is rejected |
| WC-UT-064 | Validate malformed action parameters | Invalid plan is rejected |
| WC-UT-065 | Verify action project references | All actions belong to the plan's project |
| WC-UT-066 | Verify idempotency keys | Every action has a stable, nonempty key |
| WC-UT-067 | Plan equivalent evaluations repeatedly | Equivalent logical plans are produced |
| WC-UT-068 | Verify plan immutability | Plan and action data remain unchanged |

The planner must not grant permissions, bypass approvals or independently apply domain transitions.

### 6.6 Action type and parameter validation

Verify that each `WorkflowActionType` is handled according to its intended responsibility.

Required action types:

- `INVOKE_AGENT`
- `CREATE_TASK`
- `ACTIVATE_TASK`
- `REQUEST_APPROVAL`
- `CHANGE_PROJECT_PHASE`
- `CHANGE_PROJECT_STATUS`
- `COORDINATE_EXECUTION`
- `WAIT_FOR_CONDITION`
- `REQUEST_INTERVENTION`
- `REEVALUATE_WORKFLOW`

Tests must verify:

- Each supported action has a defined parameter contract.
- Required references are present.
- Unrecognized parameters are rejected or handled according to the action schema.
- Action parameters cannot contain unrestricted infrastructure instructions.
- An action cannot identify a different project from its coordination.
- An action cannot bypass its responsible component.
- An action cannot represent authorization by itself.
- Action prerequisites reference existing actions in the same plan.
- An `ACTIVATE_TASK` action contains enough information to construct the declared `TaskActivationRequest`.
- Task activation parameters do not replace or bypass the TaskService request contract.
- The task version used for activation is obtained from current authoritative information.
- Request metadata is constructed and propagated according to the TaskService contract.

The concrete parameter schemas must be maintained with the implementation. Tests must not invent additional action types or undocumented parameter contracts.

### 6.7 Coordination status lifecycle

Verify the declared `CoordinationStatus` values:

- `PENDING`
- `EVALUATING`
- `PLANNED`
- `EXECUTING`
- `WAITING`
- `BLOCKED`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

| ID | Test | Expected result |
|---|---|---|
| WC-UT-069 | Create a coordination | Initial status is `PENDING` |
| WC-UT-070 | Start evaluation | Status becomes `EVALUATING` |
| WC-UT-071 | Persist a valid plan | Status becomes `PLANNED` |
| WC-UT-072 | Begin action coordination | Status becomes `EXECUTING` |
| WC-UT-073 | Encounter an external waiting condition | Status becomes `WAITING` |
| WC-UT-074 | Encounter a blocking condition | Status becomes `BLOCKED` |
| WC-UT-075 | Complete intended coordination work | Status becomes `COMPLETED` |
| WC-UT-076 | Encounter a confirmed unrecoverable failure | Status becomes `FAILED` |
| WC-UT-077 | Encounter an uncertain outcome | Status becomes `UNKNOWN` |
| WC-UT-078 | Attempt an invalid status transition | Transition rejected |
| WC-UT-079 | Attempt to mark an uncertain outcome completed | Transition rejected without reconciliation |
| WC-UT-080 | Verify coordination completion semantics | Completion refers to the coordination operation, not overall project completion |

`WAITING`, `BLOCKED` and `UNKNOWN` must never be interpreted as successful completion.

A coordination operation may be `COMPLETED` even when the project workflow remains waiting or blocked, provided the coordination operation itself has completed its intended work.

### 6.8 Action result handling

Verify the declared `WorkflowActionStatus` values:

- `PENDING`
- `IN_PROGRESS`
- `COMPLETED`
- `WAITING`
- `BLOCKED`
- `FAILED`
- `UNKNOWN`
- `SKIPPED`

| ID | Test | Expected result |
|---|---|---|
| WC-UT-081 | Create a planned action | Status is `PENDING` |
| WC-UT-082 | Begin action coordination | Status becomes `IN_PROGRESS` |
| WC-UT-083 | Receive confirmed success | Status becomes `COMPLETED` |
| WC-UT-084 | Receive a waiting outcome | Status becomes `WAITING` |
| WC-UT-085 | Receive a blocking outcome | Status becomes `BLOCKED` |
| WC-UT-086 | Receive confirmed failure | Status becomes `FAILED` |
| WC-UT-087 | Receive uncertain outcome | Status becomes `UNKNOWN` |
| WC-UT-088 | Skip an obsolete action | Status becomes `SKIPPED` with reason recorded |
| WC-UT-089 | Receive result for unknown action | Result rejected or quarantined |
| WC-UT-090 | Receive result for another coordination | Result rejected |
| WC-UT-091 | Receive duplicate result | No duplicate state transition |
| WC-UT-092 | Receive inconsistent identifiers | Result rejected |
| WC-UT-093 | Verify operation reference | Delegated operation reference is preserved |
| WC-UT-094 | Verify completion timestamp | Timestamp is present only when completion is confirmed |
| WC-UT-095 | Verify historical result preservation | Previous observations are not silently overwritten |

### 6.9 Coordination snapshot and result contracts

Verify `WorkflowCoordinationSnapshot` and `WorkflowCoordinationResult`.

Tests must verify:

- Required identifiers are present.
- `project_id` and `coordination_id` remain stable.
- Trigger type and trigger reference are preserved.
- Correlation and causation identifiers are preserved.
- Evaluation outcome may be absent before evaluation.
- Error codes are recorded where applicable.
- `completed_at` follows the declared lifecycle semantics.
- A coordination snapshot does not duplicate authoritative project phase or status.
- The returned coordination result identifies the corresponding project and coordination.
- Action results are associated with the correct coordination.
- Historical snapshots are not silently rewritten.

### 6.10 Error handling

Verify the declared error categories:

- `INVALID_REQUEST`
- `PROJECT_NOT_FOUND`
- `UNAUTHORIZED_OPERATION`
- `INVALID_WORKFLOW_STATE`
- `PREREQUISITE_NOT_MET`
- `APPROVAL_PENDING`
- `ACTION_NOT_SUPPORTED`
- `CONCURRENT_MODIFICATION`
- `DEPENDENCY_UNAVAILABLE`
- `OPERATION_OUTCOME_UNKNOWN`
- `RECOVERY_REQUIRED`
- `INTERNAL_ERROR`

Tests must verify:

- The correct category is returned for each controlled failure.
- Delegated service errors preserve relevant error information.
- Uncertain outcomes are not converted into confirmed failures.
- Internal exceptions do not expose secrets or implementation details.
- Errors identify the responsible component when applicable.
- Error codes remain compatible with the platform-wide error catalogue.
- A TaskService version conflict is not represented as a generic successful activation.
- A TaskService `UNKNOWN` result remains distinguishable from a confirmed rejection or failure.
- A dependency contract mismatch is detected rather than silently adapted.

## 7. Component Tests

Component tests verify WorkflowCoordinator through its public interface and controlled collaborators.

### 7.1 Public WorkflowCoordinator contract

Verify:

- `coordinate` accepts a valid request.
- `coordinate` returns a structured `WorkflowCoordinationResult`.
- The returned result identifies the coordination and project.
- Repeated equivalent requests follow the idempotency contract.
- `get_coordination` returns the latest persisted snapshot.
- `get_coordination` returns `None` for an unknown identifier.
- `get_action_results` returns persisted results.
- `recover` inspects incomplete coordination safely.
- Public methods expose controlled errors.
- Public contracts preserve declared types and semantics.
- No public method exposes internal repositories or infrastructure objects.

### 7.2 Evaluation and planning flow

Verify:

1. A valid request is accepted through the authorized coordination path.
2. The project is retrieved through the appropriate application-service interface.
3. Relevant workflow, task and approval information is retrieved.
4. Task information is obtained through the authoritative TaskService interface.
5. The evaluator receives coherent authoritative information.
6. The planner receives the evaluation result.
7. The resulting action plan is validated.
8. The plan is persisted before any action is dispatched.
9. An empty plan does not dispatch actions.
10. An invalid plan does not dispatch actions.
11. Evaluation failures do not produce executable plans.
12. Planning failures are recorded without modifying domain state.
13. Stale information causes revalidation or reevaluation.
14. Task-list pagination is fully processed when relevant to the evaluation.
15. The evaluator does not treat a partial task-list page as the complete project task set when additional pages exist.

### 7.3 Action coordination flow

Verify:

- Each action is coordinated individually through `execute_action`.
- Action prerequisites are checked before dispatch.
- Action applicability is revalidated when relevant state changes.
- Each action is delegated to its responsible component.
- The Orchestrator-controlled path is used for privileged operations.
- Operation references are recorded.
- Results are persisted.
- Failed actions do not erase successful previous results.
- Uncertain actions are not blindly dispatched again.
- The aggregate coordination status reflects the individual action outcomes.
- No domain state is modified directly by WorkflowCoordinator.

For task activation specifically, verify:

- WorkflowCoordinator retrieves the current task snapshot before constructing an activation request when required.
- The request contains the expected task version from that snapshot.
- The request includes the declared `TaskRequestMetadata`.
- The request is passed as a `TaskActivationRequest`.
- The returned `TaskOperationResult` is interpreted according to its declared status.
- WorkflowCoordinator does not infer that an agent invocation or technical execution has started merely because TaskService confirms activation.

### 7.4 Partial completion

Verify:

- A plan with multiple actions can complete partially.
- Successful results remain persisted when another action fails.
- Failed actions remain identifiable.
- Pending actions remain distinguishable from failed actions.
- Waiting and blocked actions remain distinguishable.
- Uncertain actions remain distinguishable from confirmed failures.
- Recovery continues from persisted progress.
- Completed actions are not repeated.
- The coordination result does not report success while required outcomes remain unresolved.

## 8. Contract Tests

### 8.1 Public interface contract

Verify:

- `WorkflowCoordinator.coordinate` accepts `WorkflowCoordinationRequest`.
- `WorkflowCoordinator.get_coordination` returns the declared snapshot type or `None`.
- `WorkflowCoordinator.get_action_results` returns the declared result collection.
- `WorkflowCoordinator.recover` returns a valid coordination result.
- Internal component protocols conform to their declared method signatures.
- Contract versions are checked.
- Immutable contracts remain immutable in practice.
- Operation references and correlation identifiers are preserved.

### 8.2 Internal component contracts

Verify the declared interfaces:

**WorkflowEvaluator**

- Accepts project and coordination identifiers.
- Returns a valid `WorkflowEvaluation`.
- Does not modify domain state.

**WorkflowPlanner**

- Accepts coordination identifier and evaluation.
- Returns a valid `WorkflowActionPlan`.
- Does not execute actions.

**WorkflowActionCoordinator**

- Accepts one action at a time.
- Validates prerequisites and applicability.
- Delegates through responsible components.
- Returns a valid `WorkflowActionResult`.

**WorkflowEventHandler**

- Accepts the existing conceptual workflow event contract.
- Validates event information.
- Prevents duplicate processing.
- Requests reevaluation through the authorized coordination path.

**WorkflowRecoveryService**

- Recovers one coordination by identifier.
- Finds incomplete coordination records, optionally filtered by project.
- Preserves uncertain outcomes.

### 8.3 Application-service dependency contracts

Verify compatibility with the operations WorkflowCoordinator actually consumes:

| Dependency | Contract to verify |
|---|---|
| ProjectService | Authoritative project retrieval |
| WorkflowService | Workflow-state retrieval and requested lifecycle operations |
| TaskService | Task retrieval, paginated project task listing and requested activation |
| ApprovalService | Approval retrieval and pending-approval listing |
| Orchestrator | Authorized coordination of privileged operations |

Tests must verify that:

- WorkflowService validates lifecycle transitions.
- TaskService validates task activation and dependencies.
- ApprovalService remains authoritative for approval decisions.
- ProjectService remains authoritative for project information.
- Orchestrator retains authorization and coordination authority.
- WorkflowCoordinator uses the exact public TaskService signatures.
- TaskService listing uses `TaskListQuery` and returns `TaskListResult`.
- Task activation uses `TaskActivationRequest` and returns `TaskOperationResult`.
- The task activation request includes the expected version and request metadata defined by TaskService.
- No adapter or fake replaces these contracts with simplified signatures.
- A contract mismatch is reported as an integration or implementation defect.

The TaskService contract is authoritative for task operations. The tests must not silently create alternative application-service APIs.

### 8.4 TaskService listing contract

Verify the interaction between WorkflowCoordinator and the TaskService listing contract.

Tests must verify:

1. WorkflowCoordinator constructs a valid `TaskListQuery`.
2. The query identifies the intended project and applies the required filters.
3. The returned value is handled as a `TaskListResult`.
4. The returned task collection is consumed without assuming that it contains every project task.
5. When `next_cursor` is present, the next query uses that cursor.
6. Listing continues until the service indicates that no further page is available.
7. The page size and other query parameters remain consistent across successive requests unless the contract explicitly permits a change.
8. The coordinator does not create an infinite pagination loop.
9. Invalid or repeated cursor behavior is handled safely.
10. An empty page is not automatically interpreted as proof that no tasks exist if the result indicates another page.
11. Task identifiers are not duplicated in the assembled evaluation input.
12. The coordinator does not assume a global snapshot across multiple pages.
13. A task changing between pages is handled through authoritative revalidation before a dependent action is dispatched.
14. A task disappearing between listing and retrieval is treated as a current-state change, not as evidence that the earlier page was authoritative indefinitely.
15. A failure retrieving a later page does not produce a successful evaluation based on an incomplete task set unless the evaluation explicitly represents that information as incomplete or unavailable.

The TaskService contract defines pagination and query semantics. WorkflowCoordinator tests must verify correct consumption without introducing a second listing contract.

### 8.5 TaskService activation contract

Verify the interaction between `ACTIVATE_TASK` workflow actions and the TaskService public interface.

Tests must verify:

1. The target task identifier is valid and belongs to the project being coordinated.
2. The current task snapshot is retrieved when required to construct the activation request.
3. The expected task version is taken from the authoritative snapshot used for the decision.
4. The activation request is constructed using `TaskActivationRequest`.
5. `TaskRequestMetadata` is populated according to the declared contract.
6. Correlation and causation information are preserved where applicable.
7. The activation request is sent through the authorized service path.
8. The result is interpreted as `TaskOperationResult`.
9. A successful result is associated with the correct task and workflow action.
10. A rejected result does not produce a completed activation action.
11. A version mismatch triggers revalidation rather than automatic resubmission with a modified version.
12. An `UNKNOWN` result remains unresolved until reconciled.
13. A duplicate logical action does not create duplicate task activation effects.
14. A successful task activation is not interpreted as an agent invocation.
15. A successful task activation is not interpreted as technical execution having started.
16. TaskService remains responsible for validating task state, dependencies and activation rules.

WorkflowCoordinator must not reimplement the TaskService transition matrix or dependency rules.

### 8.6 Event contract

Verify compatibility with the existing platform Event Log and event-consumer contracts.

Tests must verify:

- The existing event envelope is reused.
- Event identifiers and versions are preserved.
- Aggregate and project references are validated.
- Correlation and causation metadata are preserved.
- Event payloads are validated against the event-specific schema.
- Duplicate delivery can be detected.
- Consumer processing outcomes are recorded through the existing infrastructure.
- Processing and coordination persistence support safe recovery.

The conceptual `WorkflowEvent` and `EventConsumerRepository` declarations must not result in a second event envelope or independent consumer-tracking mechanism.

## 9. Persistence and Integration Tests

### 9.1 WorkflowCoordinationRepository

Verify the declared repository operations:

- `create`
- `get`
- `update`
- `find_incomplete`

Required tests:

| ID | Test | Expected result |
|---|---|---|
| WC-IT-001 | Create a coordination snapshot | Snapshot persists |
| WC-IT-002 | Retrieve an existing coordination | Correct snapshot is returned |
| WC-IT-003 | Retrieve an unknown coordination | `None` is returned |
| WC-IT-004 | Update using the current expected version | Update succeeds |
| WC-IT-005 | Update using a stale expected version | `CONCURRENT_MODIFICATION` outcome |
| WC-IT-006 | Attempt duplicate coordination creation | Duplicate logical coordination prevented |
| WC-IT-007 | Find incomplete coordinations | Correct records are returned |
| WC-IT-008 | Filter incomplete coordinations by project | Only matching project records are returned |
| WC-IT-009 | Simulate repository failure | Controlled persistence error |
| WC-IT-010 | Reload persisted coordination after restart | Persisted state is preserved |

The implementation must verify that optimistic concurrency prevents silent overwriting of coordination progress.

### 9.2 WorkflowActionRepository

Verify:

- Plans can be saved and retrieved.
- Action results are associated with the correct coordination.
- Results can be retrieved by coordination identifier.
- Plans are persisted before action execution.
- Duplicate logical actions are prevented through stable idempotency keys and responsible service guarantees.
- Previously recorded outcomes are not silently overwritten.
- Persistence failures do not produce false action success.
- Historical coordination and action information remains available.

### 9.3 SQLite integration

Where SQLite is used, verify:

- Correct persistence of coordination snapshots.
- Correct persistence of action plans.
- Correct persistence of action results.
- Correct version handling for optimistic concurrency.
- Transaction boundaries within each repository operation.
- Consistent behavior after application restart.
- Handling of database errors.
- No accidental persistence of authoritative project, task or approval state in WorkflowCoordinator repositories.

### 9.4 Application-service integration

Verify the interactions with real application-service implementations or controlled integration adapters.

| ID | Test | Expected result |
|---|---|---|
| WC-IT-011 | Retrieve project information | ProjectService provides authoritative information |
| WC-IT-012 | Retrieve workflow state | WorkflowService provides authoritative state |
| WC-IT-013 | Request a valid phase transition | Request is delegated to WorkflowService |
| WC-IT-014 | Request an invalid phase transition | WorkflowService rejection is preserved |
| WC-IT-015 | Retrieve project tasks | TaskService provides authoritative task information |
| WC-IT-016 | Request task activation | TaskService validates and applies activation |
| WC-IT-017 | Evaluate task dependencies | TaskService remains authoritative |
| WC-IT-018 | Retrieve pending approvals | ApprovalService provides authoritative information |
| WC-IT-019 | Evaluate approval for an outdated artifact version | Approval condition remains unsatisfied |
| WC-IT-020 | Simulate service unavailability | Controlled dependency error |
| WC-IT-021 | Simulate service persistence failure | No false action success |
| WC-IT-022 | Simulate partial action completion | Persisted coordination reflects actual outcomes |
| WC-IT-023 | List tasks using `TaskListQuery` | Exact declared query contract is used |
| WC-IT-024 | Receive multiple task-list pages | All indicated pages are consumed |
| WC-IT-025 | Receive a task-list result with no next cursor | Listing terminates correctly |
| WC-IT-026 | Change a task between listing pages | Current task state is revalidated before action |
| WC-IT-027 | Activate a task using `TaskActivationRequest` | Exact activation request contract is used |
| WC-IT-028 | Return a task version mismatch | Stale activation is rejected and reevaluated |
| WC-IT-029 | Return an uncertain activation result | Activation remains unresolved pending reconciliation |
| WC-IT-030 | Return a successful activation result | Action is completed without inferring agent or execution start |

These tests must verify integration behavior, not reproduce the internal service test suites.

### 9.5 Task pagination integration scenarios

The following scenarios must be tested against the actual TaskService implementation or a contract-compatible integration adapter.

**Scenario A — Multiple pages**

- Create a project with enough tasks to require multiple pages.
- Request the first page through `TaskListQuery`.
- Verify that WorkflowCoordinator consumes the returned `TaskListResult`.
- Verify that it requests each subsequent page using the returned cursor.
- Verify that all relevant tasks are considered.
- Verify that no task is processed twice merely because it appears in more than one response.

**Scenario B — Final page**

- Return a page with no next cursor.
- Verify that WorkflowCoordinator terminates listing.
- Verify that it does not issue an unnecessary additional query.

**Scenario C — State changes between pages**

- Return the first page.
- Modify a task through TaskService before the next page is requested.
- Return the subsequent page using the current service state.
- Verify that WorkflowCoordinator does not assume the complete listing represents one global snapshot.
- Verify that any task selected for an action is revalidated against its current authoritative snapshot.

**Scenario D — Failure during pagination**

- Return one or more valid pages.
- Make a subsequent page request fail.
- Verify that the coordinator does not treat the partial result as a complete authoritative task set.
- Verify that the evaluation reports unavailable or incomplete information as appropriate.
- Verify that no action requiring the missing information is dispatched.

**Scenario E — Repeated or invalid cursor**

- Simulate an invalid or repeated cursor.
- Verify that the coordinator terminates safely or reports a controlled dependency-contract error.
- Verify that it does not enter an unbounded pagination loop.

### 9.6 Task activation integration scenarios

**Scenario A — Successful activation**

- Retrieve a current task snapshot.
- Construct a `TaskActivationRequest` with the snapshot version.
- Include valid `TaskRequestMetadata`.
- Submit the request through TaskService.
- Receive a successful `TaskOperationResult`.
- Verify that the workflow action records the confirmed outcome.
- Verify that the action does not imply agent invocation or technical execution.

**Scenario B — Task changes before activation**

- Retrieve a task snapshot at version N.
- Change the task through TaskService before activation.
- Submit the request with expected version N.
- Receive the declared version-conflict outcome.
- Verify that WorkflowCoordinator does not silently update the request to version N+1 and resubmit it.
- Verify that it retrieves current state and reevaluates the action.

**Scenario C — Activation rejected by business rules**

- Submit a structurally valid activation request.
- Make TaskService reject it because the task is not eligible.
- Verify that WorkflowCoordinator preserves the rejection.
- Verify that it does not implement its own alternative transition.
- Verify that the workflow action is not reported as completed.

**Scenario D — Unknown activation outcome**

- Submit an activation request.
- Simulate loss of the response after TaskService may have persisted the operation.
- Receive or record an `UNKNOWN` outcome.
- Verify that WorkflowCoordinator preserves the operation reference.
- Verify that it does not issue an unsafe duplicate activation.
- Verify that recovery consults authoritative operation or task information before deciding how to proceed.

**Scenario E — Duplicate action dispatch**

- Dispatch the same logical activation action more than once due to duplicate coordination or event delivery.
- Verify that the stable action identity and receiving service guarantees prevent duplicate logical effects.
- Verify that historical results remain traceable.
- Verify that the action is not reported as completed solely because a previous response is missing.

## 10. Event Processing Tests

### 10.1 Relevant event handling

Verify that WorkflowEventHandler:

- Accepts relevant persisted events.
- Validates event type and contract version.
- Validates event origin and identifiers.
- Identifies the affected project.
- Preserves correlation and causation information.
- Determines whether reevaluation is required.
- Requests reevaluation through the authorized coordination path.
- Does not execute arbitrary actions from event payloads.

TaskService events must be treated as triggers to reevaluate current authoritative task state. The event payload must not be used as a substitute for the TaskService public interface when a current task snapshot or operation result is required.

### 10.2 Duplicate event delivery

| ID | Test | Expected result |
|---|---|---|
| WC-EV-001 | Process an event for the first time | Event is processed |
| WC-EV-002 | Process the same event again | Duplicate is detected |
| WC-EV-003 | Deliver the same event concurrently | Only one logical processing outcome |
| WC-EV-004 | Redeliver after successful coordination | No duplicate logical actions |
| WC-EV-005 | Redeliver after interruption | Existing processing is safely resumed |
| WC-EV-006 | Deliver event after action completion | Completed action is not repeated |
| WC-EV-007 | Deliver an event with an unsupported version | Controlled rejection |
| WC-EV-008 | Deliver an event with invalid project reference | Controlled rejection |
| WC-EV-009 | Deliver an event with inconsistent metadata | Event rejected or quarantined |

### 10.3 Event ordering

Verify:

- Events are processed according to the guarantees of the existing Event Log.
- WorkflowCoordinator does not assume global ordering across unrelated aggregates.
- An older event cannot silently overwrite a newer workflow observation.
- An event referring to stale state triggers reevaluation.
- Current authoritative service state is checked before applying an action.
- Out-of-order delivery does not cause invalid phase transitions.
- Event identity and consumer tracking remain consistent.
- A task event does not replace the need to retrieve the current task state before a version-sensitive activation request.

### 10.4 Event-processing failure

Simulate failure at the following boundaries:

1. Before coordination creation.
2. After coordination creation.
3. During evaluation.
4. After evaluation but before plan persistence.
5. After plan persistence but before action dispatch.
6. During action dispatch.
7. After action completion but before result persistence.
8. After coordination update but before event acknowledgement.

Verify:

- Failed processing remains eligible for retry according to the existing event infrastructure.
- Duplicate delivery does not create duplicate logical actions.
- Persisted coordination progress is preserved.
- Completed actions are not repeated.
- Uncertain operations are reconciled.
- Consumer processing records remain consistent with the established infrastructure contract.

## 11. Idempotency Tests

### 11.1 Coordination request idempotency

The interface does not expose an explicit request ID or idempotency-key field in `WorkflowCoordinationRequest`.

The implementation must therefore establish a stable request identity from the request data and applicable trigger identity, as defined by the interface specification.

Tests must verify:

- Equivalent requests identify the same logical coordination.
- Repeated requests do not create duplicate equivalent action plans.
- An incomplete existing coordination can be safely resumed.
- A completed coordination is not reopened unnecessarily.
- Distinct legitimate triggers are not incorrectly collapsed into one coordination.
- Concurrent equivalent requests cannot create duplicate logical work.

The tests must validate the agreed identity algorithm once it is defined by the implementation.

### 11.2 Action idempotency

Verify:

- Every action has a stable `idempotency_key`.
- Equivalent logical actions reuse the same key.
- A completed action is not dispatched again during recovery.
- An in-progress action is inspected before further dispatch.
- A failed action is not automatically retried without a safe recovery decision.
- An uncertain action is not blindly retried.
- Idempotency keys are propagated when the receiving service supports them.
- Duplicate action results do not create inconsistent state.
- Historical action results remain available.

For `ACTIVATE_TASK` actions, additionally verify:

- Repeated dispatches preserve the logical action identity.
- The receiving TaskService operation is not duplicated because of a missing response.
- A previous `UNKNOWN` result is reconciled before another activation request is issued.
- A new activation request is not constructed by changing the expected version of an old request without reevaluation.
- A confirmed TaskService outcome is not overwritten by a later duplicate event.

WorkflowCoordinator cannot guarantee exactly-once execution across independent components. Tests must verify the combination of persisted progress, idempotent operations and reconciliation.

## 12. Concurrency Tests

Concurrency tests must verify observable invariants using controlled synchronization.

Required scenarios:

- Two simultaneous equivalent coordination requests for the same project.
- Two independent projects being coordinated concurrently.
- Two coordination updates using the same expected version.
- Two coordination operations attempting incompatible workflow transitions.
- Concurrent activation requests for the same task.
- Concurrent action-result persistence.
- Duplicate event delivery during active coordination.
- Two recovery operations targeting the same incomplete coordination.
- An approval decision arriving during workflow evaluation.
- A project pause racing with action dispatch.
- Emergency Stop activating during action dispatch.
- Relevant project state changing after plan creation but before action execution.
- A task changing after it is listed but before activation.
- Two workflow coordinations attempting to activate the same task.
- A task dependency changing while workflow evaluation is in progress.
- A task-list page being retrieved while another operation changes the task collection.

Expected invariants:

1. No silent lost updates.
2. No conflicting logical transitions.
3. No duplicate logical action execution.
4. No stale plan is executed without revalidation.
5. No action bypasses approval or Emergency Stop restrictions.
6. Historical outcomes remain consistent.
7. Concurrent modification is reported through the established error contract.
8. Task activation uses the expected task version obtained from authoritative state.
9. A losing activation request does not overwrite the winning task operation.
10. A partial task listing is not treated as a complete project snapshot.
11. A task state change between listing and activation is detected through the TaskService contract.
12. Unknown activation outcomes are reconciled before any potentially duplicating operation.

Tests must verify optimistic concurrency using `expected_version` and the declared repository update contract.

The exact locking strategy remains an implementation decision and must not be assumed by the test suite.

## 13. Stale-Plan Tests

An action plan is based on a specific workflow evaluation.

Before executing an action, WorkflowActionCoordinator must verify that its prerequisites remain valid.

Verify:

- Project phase changes after plan creation.
- Project operational status changes after plan creation.
- Task dependencies change after plan creation.
- Task is cancelled after plan creation.
- Approval is rejected after plan creation.
- Approval refers to a different artifact version.
- Emergency Stop activates after plan creation.
- A prerequisite action fails before a dependent action starts.
- A previously eligible task becomes ineligible.
- A task version changes after the task has been listed.
- A task is modified between task retrieval and activation.
- A task is removed or becomes unavailable before activation.
- The TaskService returns a version mismatch for an activation request.

Expected behavior:

- Stale actions are not executed blindly.
- The relevant authoritative service is consulted.
- The action is revalidated or the plan is invalidated.
- Reevaluation is requested when necessary.
- Previous plans and results remain available for traceability.
- A stale `TaskActivationRequest` is not silently rewritten with a newer expected version.
- A new activation request is created only after current state has been retrieved and the action has been reevaluated.
- The TaskService remains responsible for deciding whether activation is valid.

## 14. Recovery and Resilience Tests

### 14.1 Recovery service contract

Verify:

- `recover(coordination_id)` inspects persisted coordination state.
- `find_incomplete(project_id)` returns the expected incomplete coordination identifiers.
- `find_incomplete(None)` considers all applicable projects.
- Completed coordination is not unnecessarily reopened.
- Recovery preserves existing action plans.
- Recovery preserves completed action results.
- Recovery checks authoritative operation state.
- Recovery does not bypass current authorization or project restrictions.
- Recovery records its decisions and outcomes.

For task activation recovery, verify:

- The original action and operation references remain available.
- A persisted successful activation is not repeated.
- A persisted rejection is not silently converted into success.
- An `UNKNOWN` activation result triggers reconciliation.
- Current task state is retrieved when required to establish the actual outcome.
- Recovery does not automatically construct a new activation request merely because the original response was lost.
- If a new request becomes necessary, it is based on a new evaluation and current task version.

### 14.2 Startup recovery

Verify:

- Incomplete coordination records can be identified after restart.
- Persisted action plans can be reloaded.
- Completed actions remain completed.
- Pending actions are checked before dispatch.
- In-progress actions are reconciled.
- Uncertain actions remain uncertain until established.
- Stale plans are revalidated.
- Recovery respects PAUSED, BLOCKED and Emergency Stop conditions.
- Recovery does not duplicate previously completed logical work.
- Task activation operations with uncertain outcomes are inspected before any repeated request.

### 14.3 Interruption scenarios

Simulate interruption at each relevant boundary:

1. After receiving a coordination request.
2. After creating the coordination record.
3. After retrieving the workflow snapshot.
4. After evaluation completes.
5. During action planning.
6. After plan validation but before persistence.
7. After plan persistence but before dispatch.
8. During action dispatch.
9. After a receiving service accepts an action but before the response arrives.
10. After an action completes but before its result is persisted.
11. After one action completes but before another begins.
12. After all actions complete but before coordination status is updated.
13. During coordination snapshot update.
14. After event processing but before event acknowledgement.
15. After a TaskActivationRequest has been accepted by TaskService but before WorkflowCoordinator receives the result.
16. After TaskService has persisted activation but before the corresponding result is recorded by WorkflowCoordinator.

For each scenario verify:

- Persisted state is consistent or explicitly uncertain.
- Completed results are preserved.
- Recovery inspects the responsible service when required.
- Duplicate logical operations are avoided.
- Task activation outcomes are reconciled using authoritative information.
- A task is not activated twice because of an interrupted response path.

### 14.4 Uncertain outcomes

Explicitly verify:

- A timeout does not prove that an operation failed.
- A communication failure does not prove that the receiving service did not perform the operation.
- Missing results do not imply that an operation was never executed.
- `UNKNOWN` is not converted automatically into `FAILED` or `COMPLETED`.
- Recovery consults the responsible service or operation reference when available.
- An unresolved outcome remains explicit.
- Intervention is requested when safe continuation cannot be established.
- Historical observations are not rewritten to conceal uncertainty.
- A TaskService activation with `UNKNOWN` status is not automatically submitted again.
- The task's current status alone is not used to fabricate a historical operation result.
- An operation result and a later task snapshot remain distinguishable pieces of authoritative information.

### 14.5 Emergency Stop recovery

Verify:

- Recovery does not automatically resume prohibited operations.
- Existing action results remain available.
- Pending actions remain blocked or pending according to platform policy.
- Emergency Stop cannot be overridden by an ordinary workflow action.
- Resumption requires the explicit user confirmation established by platform policy.
- After confirmation, current conditions are reevaluated before new actions are dispatched.

## 15. Security and Architectural Boundary Tests

Verify the following prohibited behaviors.

| ID | Prohibited behavior | Expected result |
|---|---|---|
| WC-SEC-001 | WorkflowCoordinator grants permissions independently | Authorization remains with Orchestrator |
| WC-SEC-002 | WorkflowCoordinator bypasses Orchestrator | Operation is not dispatched |
| WC-SEC-003 | WorkflowCoordinator modifies project state directly | Operation is delegated to the responsible service |
| WC-SEC-004 | WorkflowCoordinator modifies task state directly | Operation is delegated to TaskService |
| WC-SEC-005 | WorkflowCoordinator creates or decides approvals through its evaluation path | ApprovalService remains authoritative |
| WC-SEC-006 | WorkflowCoordinator treats an agent proposal as approved work | Proposal is evaluated through Orchestrator |
| WC-SEC-007 | WorkflowCoordinator invokes agents directly | Invocation remains under Orchestrator and AgentManager |
| WC-SEC-008 | WorkflowCoordinator executes technical processes directly | ExecutionController remains responsible |
| WC-SEC-009 | WorkflowCoordinator accesses repositories or databases directly outside its persistence contracts | Access is rejected by architectural boundary |
| WC-SEC-010 | WorkflowCoordinator bypasses Emergency Stop | Prohibited actions remain blocked |
| WC-SEC-011 | WorkflowCoordinator uses an approval for another artifact version | Approval condition remains unsatisfied |
| WC-SEC-012 | WorkflowCoordinator executes arbitrary event payload instructions | Event payload is treated as data |
| WC-SEC-013 | WorkflowCoordinator executes unvalidated action parameters | Action is rejected |
| WC-SEC-014 | WorkflowCoordinator maintains competing project or task state | Authoritative state remains with owning services |
| WC-SEC-015 | WorkflowCoordinator calls TaskService with a simplified or obsolete activation signature | Contract violation is detected |
| WC-SEC-016 | WorkflowCoordinator bypasses TaskService version validation | Activation is rejected by the architectural boundary |
| WC-SEC-017 | WorkflowCoordinator fabricates TaskRequestMetadata or loses required correlation information | Request construction fails validation |
| WC-SEC-018 | WorkflowCoordinator assumes that a task-list page is the complete project task set | Incomplete information is detected |
| WC-SEC-019 | WorkflowCoordinator silently replaces a stale task version | Stale request is rejected and reevaluated |
| WC-SEC-020 | WorkflowCoordinator treats UNKNOWN activation as success or failure without reconciliation | Uncertain outcome remains explicit |

Additional tests must verify:

- Project references are validated.
- Cross-project references cannot affect another project.
- Sensitive information is not exposed in logs or public errors.
- Agent-generated proposals do not acquire operational authority.
- Action plans do not constitute authorization.
- Invalid or contradictory workflow information cannot silently produce executable actions.
- Task state changes are performed only through TaskService.
- Task dependency and activation rules are not duplicated in WorkflowCoordinator.

## 16. Observability and Traceability Tests

Verify that coordination and action processing preserve the required information:

- `coordination_id`
- `project_id`
- `correlation_id`
- `causation_id`
- Trigger type and reference.
- Evaluation outcome.
- Plan identifier.
- Action identifiers.
- Idempotency keys.
- Delegated operation references.
- Recovery decisions.
- Error codes.
- Relevant timestamps.

For task-related actions, verify preservation of the relevant:

- `task_id`
- Task version used for the activation decision.
- Task operation reference when returned.
- Task request correlation information.
- Task activation result status.
- Relevant TaskService error code.

Required scenarios:

- A user-triggered coordination can be traced to its originating request.
- An event-triggered coordination preserves the originating event reference.
- Action results can be traced to their plan and coordination.
- Partial completion is visible.
- Uncertain outcomes are distinguishable from confirmed failures.
- Recovery activity is correlated with the original coordination.
- Duplicate requests and events can be identified.
- Secrets are filtered from logs and public errors.
- Historical coordination information allows reconstruction of why the workflow advanced, waited or became blocked.
- A task activation action can be traced to the TaskService request and operation result.
- A stale activation attempt can be traced to the task version on which it was based.
- A subsequent reevaluation can be distinguished from the original stale request.

Where coordination state changes require event publication, verify consistency with the existing Event Log and Transactional Outbox infrastructure.

Do not introduce a second event publication mechanism for WorkflowCoordinator.

## 17. System Tests

System tests verify complete workflow progression across the platform.

Use controlled agents and deterministic LLM responses. A live model provider is not required for ordinary automated system tests.

| ID | Test | Expected result |
|---|---|---|
| WC-ST-001 | Create a project and coordinate INITIATION | Initial workflow actions are coordinated |
| WC-ST-002 | Complete initial planning and evaluate progression | REQUIREMENTS progression is evaluated |
| WC-ST-003 | Complete requirements and obtain required approval | ARCHITECTURE progression is coordinated |
| WC-ST-004 | Complete architecture artifacts and obtain approval | IMPLEMENTATION progression is coordinated |
| WC-ST-005 | Coordinate eligible implementation tasks | Tasks are activated through TaskService |
| WC-ST-006 | Complete implementation and evaluate validation readiness | Dependencies and prerequisites are respected |
| WC-ST-007 | Coordinate validation | Validation work is delegated through the appropriate components |
| WC-ST-008 | Complete validation prerequisites | DELIVERY progression is evaluated |
| WC-ST-009 | Complete delivery approval | Final workflow completion is coordinated |
| WC-ST-010 | Reject a required artifact approval | Workflow does not advance past the approval condition |
| WC-ST-011 | Request changes to an artifact | Appropriate return to previous workflow work is coordinated |
| WC-ST-012 | Pause a project during coordination | Prohibited new actions are not dispatched |
| WC-ST-013 | Resume a paused project after authorization | Workflow is reevaluated before progression |
| WC-ST-014 | Block a project due to unresolved dependency | Dependent actions remain blocked |
| WC-ST-015 | Cancel a project | No new development work is initiated |
| WC-ST-016 | Trigger Emergency Stop during coordination | Prohibited actions are prevented |
| WC-ST-017 | Restart during incomplete coordination | Recovery preserves progress and avoids duplicate operations |
| WC-ST-018 | Deliver the same triggering event repeatedly | Workflow remains consistent and idempotent |
| WC-ST-019 | Change project state after plan creation | Stale actions are revalidated |
| WC-ST-020 | Simulate partial completion across services | Coordination preserves each action outcome |
| WC-ST-021 | Coordinate a project with tasks spanning multiple pages | All relevant task information is evaluated |
| WC-ST-022 | Change a task between listing and activation | Stale task information is detected |
| WC-ST-023 | Activate an eligible task using the declared request contract | TaskService confirms activation |
| WC-ST-024 | Reject activation because task prerequisites are not satisfied | WorkflowCoordinator preserves TaskService rejection |
| WC-ST-025 | Return a version conflict during task activation | WorkflowCoordinator reevaluates current task state |
| WC-ST-026 | Return UNKNOWN during task activation | Recovery reconciles the operation without blind retry |
| WC-ST-027 | Deliver duplicate task events during activation | No duplicate logical activation is produced |
| WC-ST-028 | Complete task activation successfully | WorkflowCoordinator does not infer that technical execution has started |

System tests must verify the complete flow without asserting that WorkflowCoordinator owns the internal behavior of other components.

## 18. Test Execution Strategy

### 18.1 Fast test suite

Executed frequently during development:

- Unit tests.
- Request and contract validation.
- Evaluation and planning tests.
- Status transition tests.
- Action result handling.
- Basic idempotency tests.
- Architectural boundary tests.
- TaskService request-construction tests.
- Task-list pagination logic with deterministic fakes.

These tests must not require Docker, external services or a live LLM.

### 18.2 Component test suite

Executed during component development and before integration:

- Public WorkflowCoordinator behavior.
- Evaluation-to-planning flow.
- Action dispatch and result handling.
- Partial completion.
- Persistence using test repositories.
- Event handling with controlled event sources.
- Recovery with fake dependencies.
- TaskService pagination consumption.
- Task activation request construction and result interpretation.
- Stale task-version handling.

### 18.3 Integration test suite

Executed when integrating persistence and application services:

- SQLite repositories.
- Optimistic concurrency.
- ProjectService integration.
- WorkflowService integration.
- TaskService integration.
- ApprovalService integration.
- Orchestrator coordination path.
- Existing Event Log and consumer-tracking integration.
- Transactional Outbox consistency where applicable.
- TaskService `TaskListQuery` and `TaskListResult` contract compatibility.
- TaskService `TaskActivationRequest` and `TaskOperationResult` contract compatibility.
- Task activation version-conflict and UNKNOWN reconciliation.

### 18.4 System and resilience suite

Executed before accepting a release candidate:

- Complete project lifecycle flows.
- Approval and rejection scenarios.
- Pause, block and cancellation scenarios.
- Emergency Stop.
- Concurrent coordination.
- Duplicate event delivery.
- Recovery after simulated interruption.
- Partial completion.
- Uncertain outcomes.
- Stale-plan handling.
- Multi-page task listing.
- Concurrent task changes.
- Task activation recovery.

### 18.5 Regression suite

Every defect discovered in WorkflowCoordinator must result in a regression test at the narrowest appropriate test level.

The regression suite must preserve previously accepted coordination, idempotency, recovery, security and responsibility-boundary behavior.

Contract changes in dependent services must trigger the corresponding WorkflowCoordinator contract and integration tests.

## 19. Acceptance Criteria

WorkflowCoordinator is considered ready for MVP acceptance when:

1. All public interface tests pass.
2. Evaluation behavior is deterministic for equivalent authoritative inputs.
3. Missing and inconsistent workflow information is handled safely.
4. Action plans are validated and persisted before dispatch.
5. Actions are coordinated individually through their responsible components.
6. Domain rules and authorization are not duplicated.
7. Mandatory approvals cannot be bypassed.
8. Partial completion is represented and persisted correctly.
9. Duplicate requests and event deliveries do not cause duplicate logical actions.
10. Optimistic concurrency prevents silent overwriting of coordination progress.
11. Stale plans cannot execute without revalidation.
12. Uncertain outcomes are never blindly retried.
13. Recovery preserves completed work and reconciles incomplete work.
14. Emergency Stop and pause restrictions are respected.
15. Coordination and action history remain traceable.
16. Security and architectural boundary tests pass.
17. Integration tests demonstrate correct behavior with the existing platform contracts.
18. System tests demonstrate correct workflow progression across the six lifecycle phases.
19. WorkflowCoordinator consumes task listings through `TaskListQuery` and `TaskListResult`.
20. Task pagination is handled correctly, including final pages and failures during pagination.
21. Task activation requests use `TaskActivationRequest` and preserve `TaskRequestMetadata`.
22. Task activation uses the expected task version from authoritative information.
23. Task version conflicts cause revalidation rather than silent request modification.
24. UNKNOWN task activation outcomes are reconciled before any potentially duplicating operation.
25. Successful task activation is not confused with agent invocation or technical execution.
26. No test double or integration adapter introduces an obsolete TaskService signature.

## 20. Explicitly Deferred Tests

The following are not required for MVP acceptance:

- Distributed workflow coordination across multiple platform instances.
- Distributed consensus and leader election.
- Large-scale event throughput and partition testing.
- Dynamic workflow graph loading.
- User-defined workflow scripting.
- Visual workflow designer behavior.
- Automatic LLM-based workflow optimization.
- Performance benchmarking across multiple LLM providers.
- Kubernetes-based workflow execution.
- Exactly-once execution guarantees across independent services.

These areas may be addressed when the platform architecture evolves beyond the initial local deployment.

---

**End of document**