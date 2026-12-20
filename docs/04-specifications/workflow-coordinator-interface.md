# WorkflowCoordinator Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Interface Specification  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial specification proposal  
**Destination:** `docs/04-specifications/workflow-coordinator-interface.md`

---

## 1. Purpose

This document defines the public interfaces, internal contracts, and principal data structures of the `WorkflowCoordinator` component.

It translates the architectural responsibilities described in `workflow-coordinator-design.md` into implementation-oriented contracts.

The specification establishes:

- WorkflowCoordinator's public API.
- Workflow coordination request and result structures.
- Workflow evaluation and action-plan contracts.
- Coordination lifecycle and action outcomes.
- Interfaces with application services.
- Event-processing contracts.
- Persistence and recovery interfaces.
- Error handling and consistency expectations.

The interfaces are intended to support an initial Python implementation with SQLite-based persistence while preserving the platform's established architectural boundaries.

## 2. Design Principles

The interfaces follow these principles:

1. **Explicit contracts:** Every interaction has a defined request and result.
2. **Dependency inversion:** WorkflowCoordinator depends on abstractions rather than infrastructure implementations.
3. **No duplicated authority:** Domain state remains owned by the responsible application services.
4. **Immutable data:** Contract objects are immutable wherever practical.
5. **Traceability:** Coordination operations preserve project, event, correlation, and causation references.
6. **Idempotency:** Repeated requests and event deliveries must not produce duplicate logical effects.
7. **Recoverability:** Incomplete coordination operations must be inspectable and recoverable.
8. **No implicit success:** Missing or uncertain outcomes must never be interpreted as successful completion.
9. **No direct infrastructure access:** Persistence and event infrastructure are accessed through explicit interfaces.
10. **Authorization boundaries:** WorkflowCoordinator does not grant permissions or bypass Orchestrator controls.

## 3. Core Types and Enumerations

### 3.1 WorkflowTriggerType

Identifies why a workflow coordination operation was requested.

```python
from enum import Enum, auto


class WorkflowTriggerType(Enum):
    USER_REQUEST = auto()
    INTERNAL_REQUEST = auto()
    PROJECT_EVENT = auto()
    TASK_EVENT = auto()
    APPROVAL_EVENT = auto()
    EXECUTION_EVENT = auto()
    RECOVERY = auto()
```

The trigger type describes the origin of coordination. It does not grant authorization.

### 3.2 CoordinationStatus

Represents the lifecycle of a coordination operation.

```python
class CoordinationStatus(Enum):
    PENDING = auto()
    EVALUATING = auto()
    PLANNED = auto()
    EXECUTING = auto()
    WAITING = auto()
    BLOCKED = auto()
    COMPLETED = auto()
    FAILED = auto()
    UNKNOWN = auto()
```

Semantics:

- `PENDING`: The coordination request has been registered.
- `EVALUATING`: Current workflow conditions are being evaluated.
- `PLANNED`: An action plan has been produced and persisted.
- `EXECUTING`: One or more planned actions are being coordinated.
- `WAITING`: Progression depends on an external condition.
- `BLOCKED`: A condition prevents safe continuation.
- `COMPLETED`: The coordination operation has completed its intended work.
- `FAILED`: The coordination operation has a confirmed unrecoverable failure.
- `UNKNOWN`: The current outcome cannot be established.

`WAITING`, `BLOCKED`, and `UNKNOWN` are not equivalent to successful completion.

A coordination operation may be completed even when the overall project workflow remains waiting or blocked. The status describes the coordination operation, not the project.

### 3.3 WorkflowActionType

Identifies the logical action to be coordinated.

```python
class WorkflowActionType(Enum):
    INVOKE_AGENT = auto()
    CREATE_TASK = auto()
    ACTIVATE_TASK = auto()
    REQUEST_APPROVAL = auto()
    CHANGE_PROJECT_PHASE = auto()
    CHANGE_PROJECT_STATUS = auto()
    COORDINATE_EXECUTION = auto()
    WAIT_FOR_CONDITION = auto()
    REQUEST_INTERVENTION = auto()
    REEVALUATE_WORKFLOW = auto()
```

The action type identifies the intended operation. It does not specify how the responsible component implements it.

### 3.4 WorkflowActionStatus

Represents the outcome of an individual planned action.

```python
class WorkflowActionStatus(Enum):
    PENDING = auto()
    IN_PROGRESS = auto()
    COMPLETED = auto()
    WAITING = auto()
    BLOCKED = auto()
    FAILED = auto()
    UNKNOWN = auto()
    SKIPPED = auto()
```

An action status is independent of the coordination status.

A coordination operation may contain several actions with different outcomes.

`SKIPPED` means the action was intentionally not executed because it was no longer necessary or applicable. The reason must be recorded.

### 3.5 WorkflowConditionType

Identifies a condition affecting workflow progression.

```python
class WorkflowConditionType(Enum):
    PREREQUISITE_PENDING = auto()
    TASK_DEPENDENCY_PENDING = auto()
    APPROVAL_PENDING = auto()
    RESOURCE_UNAVAILABLE = auto()
    PROJECT_PAUSED = auto()
    PROJECT_BLOCKED = auto()
    EMERGENCY_STOP_ACTIVE = auto()
    INFORMATION_UNAVAILABLE = auto()
    STATE_INCONSISTENCY = auto()
    EXTERNAL_INTERVENTION_REQUIRED = auto()
```

These values describe coordination conditions. They do not replace domain-specific statuses.

### 3.6 WorkflowEvaluationOutcome

Represents the result of evaluating the current workflow.

```python
class WorkflowEvaluationOutcome(Enum):
    ACTIONS_AVAILABLE = auto()
    WAITING = auto()
    BLOCKED = auto()
    NO_ACTION_REQUIRED = auto()
    INTERVENTION_REQUIRED = auto()
```

An evaluation outcome describes what WorkflowCoordinator established at evaluation time.

It does not imply that any planned action has been executed.

## 4. Core Data Contracts

### 4.1 WorkflowCoordinationRequest

Represents a request to evaluate and coordinate a project's workflow.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkflowCoordinationRequest:
    project_id: str
    trigger_type: WorkflowTriggerType
    trigger_reference: str | None
    correlation_id: str
    causation_id: str | None
    requested_by: str
    contract_version: str
```

Field semantics:

- `project_id`: Identifies the affected project.
- `trigger_type`: Identifies the reason for coordination.
- `trigger_reference`: Identifies the originating request, event, or operation when applicable.
- `correlation_id`: Groups operations belonging to the same flow.
- `causation_id`: Identifies the immediate causal origin.
- `requested_by`: Identifies the requesting platform actor or component.
- `contract_version`: Identifies the request contract version.

Invariants:

1. Required identifiers must not be empty.
2. `trigger_reference` may be absent only when the trigger does not require an external reference.
3. `correlation_id` must remain consistent throughout the coordination flow.
4. `causation_id` must identify an actual causal operation when present.
5. `requested_by` identifies the requester; it does not prove authorization.
6. The request must be validated by the Orchestrator before privileged coordination begins.
7. The request must not contain instructions that override platform policies or business rules.

### 4.2 WorkflowCoordinationSnapshot

Represents the persisted state of a coordination operation.

```python
from datetime import datetime


@dataclass(frozen=True)
class WorkflowCoordinationSnapshot:
    coordination_id: str
    project_id: str
    trigger_type: WorkflowTriggerType
    trigger_reference: str | None
    status: CoordinationStatus
    evaluation_outcome: WorkflowEvaluationOutcome | None
    correlation_id: str
    causation_id: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    error_code: str | None
```

Invariants:

1. `coordination_id` uniquely identifies the coordination operation.
2. `project_id` identifies the affected project.
3. `status` represents the latest persisted coordination state.
4. `evaluation_outcome` may be absent before evaluation.
5. `completed_at` is present only when the coordination operation reaches a completed or confirmed terminal outcome according to its lifecycle rules.
6. An uncertain outcome must be represented explicitly.
7. The snapshot does not duplicate the authoritative project phase or status.

### 4.3 WorkflowCondition

Describes a condition that affects workflow progression.

```python
@dataclass(frozen=True)
class WorkflowCondition:
    condition_type: WorkflowConditionType
    description: str
    source_reference: str | None
    blocking: bool
```

Invariants:

- `condition_type` must be a recognized condition.
- `description` must explain the condition without inventing missing information.
- `source_reference` identifies the authoritative source when available.
- `blocking` indicates whether the condition prevents the affected progression.
- Conditions must be traceable to service information, persisted events, or verified platform state.

### 4.4 WorkflowEvaluation

Represents the result of evaluating a workflow.

```python
@dataclass(frozen=True)
class WorkflowEvaluation:
    project_id: str
    outcome: WorkflowEvaluationOutcome
    conditions: tuple[WorkflowCondition, ...]
    eligible_task_ids: tuple[str, ...]
    required_approvals: tuple[str, ...]
    evaluated_at: datetime
    evaluation_version: str
```

Invariants:

1. `project_id` is required.
2. `outcome` must be consistent with the identified conditions.
3. `eligible_task_ids` contains only tasks considered eligible according to authoritative task and workflow information.
4. `required_approvals` identifies approval requests that remain relevant to progression.
5. The evaluation must not contain fabricated project, task, or approval information.
6. An eligible task is not guaranteed to be technically executable.
7. The evaluation is a snapshot of the information available at evaluation time, not a permanent guarantee that conditions remain unchanged.

### 4.5 WorkflowAction

Represents a logical action included in a workflow action plan.

```python
@dataclass(frozen=True)
class WorkflowAction:
    action_id: str
    action_type: WorkflowActionType
    project_id: str
    task_id: str | None
    target_reference: str | None
    parameters: dict[str, object]
    prerequisites: tuple[str, ...]
    idempotency_key: str
```

Field semantics:

- `action_id`: Unique identifier within the coordination operation.
- `action_type`: Logical operation to coordinate.
- `project_id`: Affected project.
- `task_id`: Related task, when applicable.
- `target_reference`: Reference to the relevant artifact, approval, execution, or other entity.
- `parameters`: Validated action-specific input.
- `prerequisites`: Identifiers of actions that must complete first.
- `idempotency_key`: Stable key used to prevent duplicate logical effects.

Invariants:

1. `action_id`, `project_id`, and `idempotency_key` are required.
2. `parameters` must conform to the schema associated with `action_type`.
3. Arbitrary unvalidated action parameters are not accepted.
4. Prerequisites must refer to actions in the same plan.
5. The action graph must not contain dependency cycles.
6. The action must identify the responsible application component.
7. The action is a coordination instruction, not an authorization grant.
8. The action must not contain direct infrastructure commands or unrestricted tool instructions.

The concrete parameter schemas for each action type must be defined in the implementation specification.

### 4.6 WorkflowActionPlan

Represents the proposed set of logical actions resulting from an evaluation.

```python
@dataclass(frozen=True)
class WorkflowActionPlan:
    plan_id: str
    coordination_id: str
    project_id: str
    actions: tuple[WorkflowAction, ...]
    created_at: datetime
    plan_version: str
```

Invariants:

1. `plan_id` uniquely identifies the plan.
2. `coordination_id` identifies the coordination operation that produced it.
3. Every action belongs to the same project.
4. Action identifiers must be unique within the plan.
5. Dependencies must reference existing actions.
6. The plan must be persisted before execution begins.
7. A plan must not be executed if its prerequisites or applicable platform conditions have changed and invalidate it.
8. Replanning must preserve the history of the previous plan.

A plan may contain no actions when the evaluation outcome is `WAITING`, `BLOCKED`, or `NO_ACTION_REQUIRED`.

### 4.7 WorkflowActionResult

Represents the recorded outcome of an individual action.

```python
@dataclass(frozen=True)
class WorkflowActionResult:
    action_id: str
    status: WorkflowActionStatus
    operation_reference: str | None
    error_code: str | None
    completed_at: datetime | None
```

Invariants:

- `action_id` identifies an action in the persisted plan.
- `operation_reference` identifies the resulting operation in the responsible component, when applicable.
- `error_code` identifies a confirmed failure or relevant exceptional condition.
- `completed_at` records the time at which completion was confirmed.
- `UNKNOWN` must not be converted into `FAILED` or `COMPLETED` without reconciliation.
- The result must not overwrite historical results from previous coordination attempts.

### 4.8 WorkflowCoordinationResult

Represents the result returned by a coordination operation.

```python
@dataclass(frozen=True)
class WorkflowCoordinationResult:
    coordination_id: str
    project_id: str
    status: CoordinationStatus
    evaluation: WorkflowEvaluation | None
    action_results: tuple[WorkflowActionResult, ...]
    message: str | None
```

The result provides a concise view of the coordination operation.

It does not replace the authoritative state or result returned by ProjectService, TaskService, ApprovalService, or ExecutionController.

## 5. Public WorkflowCoordinator Interface

### 5.1 WorkflowCoordinator

The primary public interface exposed to the Orchestrator is:

```python
from typing import Protocol


class WorkflowCoordinator(Protocol):

    def coordinate(
        self,
        request: WorkflowCoordinationRequest
    ) -> WorkflowCoordinationResult:
        """Evaluate and coordinate the project's workflow."""
        ...

    def get_coordination(
        self,
        coordination_id: str
    ) -> WorkflowCoordinationSnapshot | None:
        """Retrieve a coordination operation."""
        ...

    def get_action_results(
        self,
        coordination_id: str
    ) -> tuple[WorkflowActionResult, ...]:
        """Retrieve the recorded action outcomes."""
        ...

    def recover(
        self,
        coordination_id: str
    ) -> WorkflowCoordinationResult:
        """Inspect and safely resume an incomplete coordination operation."""
        ...
```

### 5.2 Contract Expectations

**coordinate**

- Validates the coordination request.
- Creates or identifies the coordination operation.
- Retrieves authoritative workflow information.
- Evaluates current conditions.
- Produces and persists an action plan when required.
- Coordinates eligible actions through the responsible components.
- Records action outcomes.
- Returns the latest known coordination result.
- Must support idempotent handling of duplicate requests when the same idempotency identity is supplied or established.

The operation may return `WAITING`, `BLOCKED`, or `UNKNOWN`. It must not report completion when required outcomes remain uncertain.

**get_coordination**

- Returns the latest persisted coordination snapshot.
- Returns `None` when the identifier does not exist.
- Does not modify workflow state.

**get_action_results**

- Returns the persisted results for the coordination operation.
- Preserves the distinction between pending, failed, and uncertain outcomes.
- Does not reconstruct missing results by assumption.

**recover**

- Inspects the persisted coordination state.
- Consults authoritative services for incomplete actions.
- Resumes only actions that can safely continue.
- Does not blindly repeat operations with uncertain outcomes.
- Records recovery decisions and results.
- Requires intervention when safe continuation cannot be established.

Recovery must remain subject to current authorization, project status, Emergency Stop, and platform restrictions.

## 6. Internal Component Interfaces

### 6.1 WorkflowEvaluator

Evaluates the current workflow conditions.

```python
class WorkflowEvaluator(Protocol):

    def evaluate(
        self,
        project_id: str,
        coordination_id: str
    ) -> WorkflowEvaluation:
        """Evaluate current authoritative workflow conditions."""
        ...
```

The evaluator:

- Retrieves project information through ProjectService or WorkflowService.
- Retrieves relevant tasks through TaskService.
- Retrieves relevant approvals through ApprovalService.
- Considers relevant execution outcomes through the appropriate interface.
- Identifies eligible work and blocking conditions.
- Produces an immutable evaluation result.

It must not change project or task state.

### 6.2 WorkflowPlanner

Produces a logical action plan from an evaluation.

```python
class WorkflowPlanner(Protocol):

    def create_plan(
        self,
        coordination_id: str,
        evaluation: WorkflowEvaluation
    ) -> WorkflowActionPlan:
        """Create a workflow action plan from an evaluation."""
        ...
```

The planner:

- Identifies the next eligible logical actions.
- Establishes action dependencies.
- Assigns stable action identifiers and idempotency keys.
- Identifies actions requiring external conditions.
- Produces a plan consistent with the current workflow evaluation.

The planner does not execute actions or authorize operations.

### 6.3 WorkflowActionCoordinator

Coordinates planned actions through the responsible application components.

```python
class WorkflowActionCoordinator(Protocol):

    def execute_action(
        self,
        coordination_id: str,
        action: WorkflowAction
    ) -> WorkflowActionResult:
        """Coordinate one logical workflow action."""
        ...
```

The coordinator:

- Validates action prerequisites.
- Verifies that the action remains applicable.
- Delegates to the responsible application-service interface.
- Records the operation reference.
- Returns the confirmed or uncertain outcome.

It must not directly access repositories, Docker, Git, or other infrastructure.

An action must be revalidated when relevant project or task state changes after its plan was created.

### 6.4 WorkflowEventHandler

Processes persisted events relevant to workflow progression.

```python
class WorkflowEventHandler(Protocol):

    def handle(
        self,
        event: "WorkflowEvent"
    ) -> None:
        """Process a relevant persisted workflow event."""
        ...
```

Event handling must:

- Validate the event contract.
- Identify the affected project.
- Preserve correlation and causation information.
- Prevent duplicate processing.
- Request workflow reevaluation through the authorized coordination path.
- Record processing outcomes.

The handler does not execute arbitrary workflow actions directly from event payloads.

### 6.5 WorkflowRecoveryService

Coordinates recovery of incomplete workflow operations.

```python
class WorkflowRecoveryService(Protocol):

    def recover(
        self,
        coordination_id: str
    ) -> WorkflowCoordinationResult:
        """Inspect and safely recover an incomplete coordination."""
        ...

    def find_incomplete(
        self,
        project_id: str | None = None
    ) -> tuple[str, ...]:
        """Find incomplete coordination identifiers."""
        ...
```

Recovery must use persisted action progress and authoritative operation states.

It must not assume that an operation failed simply because its response was not received.

## 7. Application-Service Dependencies

WorkflowCoordinator depends on application-service interfaces.

It must not depend directly on their repositories or infrastructure implementations.

### 7.1 ProjectService

WorkflowCoordinator requires read access to authoritative project information and the ability to request applicable project operations through the Orchestrator-controlled application path.

Conceptually:

```python
class ProjectService(Protocol):

    def get_project(
        self,
        project_id: str
    ) -> "ProjectSnapshot | None":
        ...
```

The concrete project operations and lifecycle contracts remain defined by ProjectService specifications.

### 7.2 WorkflowService

WorkflowService owns workflow and lifecycle business rules.

Conceptually:

```python
class WorkflowService(Protocol):

    def get_workflow_state(
        self,
        project_id: str
    ) -> "WorkflowStateSnapshot":
        ...

    def request_phase_transition(
        self,
        project_id: str,
        target_phase: "ProjectPhase",
        reason: str
    ) -> "WorkflowOperationResult":
        ...

    def request_status_transition(
        self,
        project_id: str,
        target_status: "ProjectStatus",
        reason: str
    ) -> "WorkflowOperationResult":
        ...
```

These operations must validate the transition against the authoritative lifecycle rules.

WorkflowCoordinator must not implement a competing transition matrix.

### 7.3 TaskService

TaskService owns task business operations, task state, assignments, priorities, dependencies, and task lifecycle transitions.

WorkflowCoordinator interacts with TaskService exclusively through its public application-service interface.

It must not access TaskService repositories or internal implementation components.

The authoritative TaskService contracts are defined in:

`docs/04-specifications/task-service-interface.md`

WorkflowCoordinator must use those contracts directly rather than defining alternative task request or result structures.

#### 7.3.1 Required Interface

The relevant TaskService operations are:

```python
class TaskService(Protocol):

    def get_task(
        self,
        task_id: str
    ) -> "TaskSnapshot | None":
        ...

    def list_project_tasks(
        self,
        query: "TaskListQuery"
    ) -> "TaskListResult":
        ...

    def request_activation(
        self,
        request: "TaskActivationRequest"
    ) -> "TaskOperationResult":
        ...
```

The referenced contracts are defined by the TaskService interface specification.

WorkflowCoordinator must not redefine these types or introduce incompatible alternatives.

#### 7.3.2 Task Retrieval

`get_task`:

- Retrieves the latest persisted task snapshot.
- Returns `None` when the task does not exist.
- Does not modify task state.
- Provides authoritative task information for workflow evaluation.
- Must not be interpreted as an authorization decision.

WorkflowCoordinator must use the returned task snapshot as the authoritative source for task information.

It must not maintain an independent copy of task lifecycle state.

#### 7.3.3 Project Task Listing

`list_project_tasks`:

- Uses `TaskListQuery` to identify the project, filters, pagination limit, and cursor.
- Returns `TaskListResult`.
- Respects the filtering and pagination semantics defined by TaskService.
- Returns only tasks belonging to the requested project.
- Does not modify task state.

WorkflowCoordinator must handle pagination explicitly when it needs to evaluate more tasks than fit in a single result page.

It must not assume that a single query returns every task in a project.

When multiple pages are required, WorkflowCoordinator must account for the fact that each page is evaluated against the data available at the time of that query.

It must not assume that multiple page requests represent one global database snapshot.

If relevant task information changes during evaluation, WorkflowCoordinator must revalidate the affected task state before executing an action based on that information.

#### 7.3.4 Task Activation

`request_activation`:

- Uses `TaskActivationRequest`.
- Includes the task identifier and expected task version as defined by the TaskService contract.
- Includes `TaskRequestMetadata` for correlation, causation, and idempotency.
- Requests activation through TaskService.
- Returns `TaskOperationResult`.

TaskService remains authoritative for:

- Validating the current task state.
- Verifying that dependencies are satisfied.
- Checking task activation prerequisites.
- Applying the permitted lifecycle transition.
- Enforcing optimistic concurrency.
- Persisting the resulting task state.
- Recording the corresponding operation and event information.

WorkflowCoordinator must not independently implement or bypass these rules.

A successful activation changes the task state from `READY` to `ACTIVE`, according to the TaskService lifecycle contract.

It does not imply that:

- An agent has been invoked.
- A technical execution has started.
- An artifact has been produced.
- The task has been completed.

Those operations remain the responsibility of their respective platform components.

#### 7.3.5 Version and Concurrency Handling

WorkflowCoordinator must use the task version obtained from the authoritative task snapshot when constructing an activation request.

If TaskService reports a version mismatch:

1. WorkflowCoordinator must not repeat the request with an outdated version.
2. It must retrieve the latest task snapshot.
3. It must reevaluate whether activation remains applicable.
4. It may produce a new action only after the relevant conditions have been revalidated.

A version mismatch must not be interpreted as a successful activation.

If the activation outcome is `UNKNOWN`, WorkflowCoordinator must reconcile the operation before considering another activation request.

It must not blindly repeat an operation whose outcome may already have been committed.

#### 7.3.6 Responsibility Boundaries

WorkflowCoordinator is responsible for:

- Determining when task information is relevant to workflow evaluation.
- Identifying tasks that may be eligible for activation.
- Planning logical workflow actions.
- Coordinating activation requests through the authorized application path.
- Interpreting TaskService operation results.
- Reassessing workflow progression after task state changes.

TaskService is responsible for:

- Task business state.
- Task eligibility validation.
- Dependency integrity.
- Assignment and priority information.
- Task lifecycle transitions.
- Task operation persistence and history.

WorkflowCoordinator must not:

- Modify task persistence directly.
- Reimplement the task transition matrix.
- Override task dependencies.
- Treat assignment as authorization.
- Invoke agents directly through task assignment information.
- Treat task activation as technical execution.
- Infer task completion from execution results without the required acceptance conditions.

All privileged operations remain subject to the platform's centralized Orchestrator authorization path.

### 7.4 ApprovalService

ApprovalService owns approval requests and decisions.

Conceptually:

```python
class ApprovalService(Protocol):

    def get_approval(
        self,
        approval_id: str
    ) -> "ApprovalSnapshot | None":
        ...

    def list_pending_approvals(
        self,
        project_id: str
    ) -> tuple["ApprovalSnapshot", ...]:
        ...
```

The returned approval information must identify the exact artifact version and authoritative decision status.

WorkflowCoordinator does not create or decide approvals through a read interface.

Approval creation and other approval operations must use the authorized application-service command path.

### 7.5 Orchestrator

WorkflowCoordinator must coordinate privileged operations through the Orchestrator-controlled path.

Conceptually, this includes:

- Agent invocation requests.
- Authorization checks.
- Evaluation of agent proposals.
- Coordination of application-service commands.
- Execution requests where required.

WorkflowCoordinator must not use AgentManager or ExecutionController as a shortcut around Orchestrator authorization.

The exact internal invocation mechanism is an implementation detail, provided the established authority boundaries are preserved.

## 8. Event Contracts

### 8.1 WorkflowEvent

WorkflowCoordinator consumes persisted events through the platform event infrastructure.

The following is a conceptual event envelope:

```python
@dataclass(frozen=True)
class WorkflowEvent:
    event_id: str
    event_type: str
    aggregate_id: str
    project_id: str
    correlation_id: str
    causation_id: str | None
    occurred_at: datetime
    payload: dict[str, object]
    contract_version: str
```

Invariants:

1. `event_id` uniquely identifies the event.
2. `event_type` belongs to the platform event catalogue.
3. `aggregate_id` identifies the originating aggregate.
4. `project_id` identifies the affected project.
5. `correlation_id` and `causation_id` preserve traceability.
6. `payload` must conform to the event-specific schema.
7. `contract_version` identifies the event contract.
8. Event payloads are data, not executable instructions.
9. The event must originate from an authorized platform publisher.

The actual event envelope must reuse the platform's established event contract where one already exists. This conceptual structure must not introduce a competing event model.

### 8.2 Event Consumer Processing

The event infrastructure must provide a way to record that an event has been processed by a specific consumer.

Conceptually:

```python
class EventConsumerRepository(Protocol):

    def is_processed(
        self,
        event_id: str,
        consumer_id: str
    ) -> bool:
        ...

    def mark_processed(
        self,
        event_id: str,
        consumer_id: str
    ) -> None:
        ...
```

The implementation must ensure that processing records are persisted consistently with the coordination operation.

If processing fails before a safe completion point, the event must remain eligible for retry according to the established event infrastructure.

A duplicate event must not create duplicate logical actions.

## 9. Persistence Interfaces

### 9.1 WorkflowCoordinationRepository

Persists coordination operations and their progress.

```python
class WorkflowCoordinationRepository(Protocol):

    def create(
        self,
        snapshot: WorkflowCoordinationSnapshot
    ) -> None:
        ...

    def get(
        self,
        coordination_id: str
    ) -> WorkflowCoordinationSnapshot | None:
        ...

    def update(
        self,
        snapshot: WorkflowCoordinationSnapshot,
        expected_version: int
    ) -> None:
        ...

    def find_incomplete(
        self,
        project_id: str | None = None
    ) -> tuple[WorkflowCoordinationSnapshot, ...]:
        ...
```

The implementation must support concurrency control.

An update must fail when the persisted version differs from `expected_version`.

This prevents concurrent coordination operations from silently overwriting each other's progress.

### 9.2 WorkflowActionRepository

Persists action plans and action outcomes.

```python
class WorkflowActionRepository(Protocol):

    def save_plan(
        self,
        plan: WorkflowActionPlan
    ) -> None:
        ...

    def get_plan(
        self,
        plan_id: str
    ) -> WorkflowActionPlan | None:
        ...

    def save_result(
        self,
        coordination_id: str,
        result: WorkflowActionResult
    ) -> None:
        ...

    def get_results(
        self,
        coordination_id: str
    ) -> tuple[WorkflowActionResult, ...]:
        ...
```

Requirements:

- Plans must be persisted before their actions are executed.
- Action results must be associated with the originating coordination.
- Previously recorded action outcomes must not be silently overwritten.
- Duplicate action execution must be prevented through stable idempotency keys and responsible service guarantees.
- Historical coordination and action information must remain available for traceability.

### 9.3 Persistence Boundaries

WorkflowCoordinator repositories persist coordination information only.

They must not become alternative repositories for:

- Project state.
- Task state.
- Approval decisions.
- Execution lifecycle.
- Artifact contents.

Those responsibilities remain with their respective components.

## 10. Idempotency and Concurrency Contracts

### 10.1 Coordination Idempotency

A repeated coordination request must not create duplicate logical work when it represents the same trigger and intended operation.

The implementation must establish a stable request identity using the request data and applicable trigger identity.

A duplicate request may return the existing coordination result or resume its incomplete coordination operation.

It must not silently create a second equivalent action plan.

### 10.2 Action Idempotency

Each action has an `idempotency_key`.

Before delegating an action, WorkflowActionCoordinator must establish whether an equivalent action has already been completed or is still in progress.

Where the responsible application service supports idempotency, the same key must be propagated through the operation.

WorkflowCoordinator cannot guarantee exactly-once execution across independent components. It must instead combine persisted progress, idempotent operations, and reconciliation.

### 10.3 Concurrent Evaluations

Concurrent evaluations for the same project must not create conflicting logical transitions or duplicate task activation.

The implementation must use:

- Persisted coordination records.
- Optimistic concurrency control or an equivalent mechanism.
- Current authoritative state checks before applying actions.
- Stable idempotency keys.

The concrete locking strategy remains an implementation decision.

### 10.4 Stale Plans

An action plan is based on a particular evaluation snapshot.

Before executing an action, the coordinator must verify that its prerequisites remain valid.

If relevant project, task, or approval information has changed, the action must be revalidated.

An obsolete plan must not be executed merely because it was previously accepted.

## 11. Error Handling

WorkflowCoordinator must use the platform's established error contract.

Errors should identify the responsible component and the nature of the failure without exposing implementation details or secrets.

Relevant error categories include:

| Error category | Meaning |
|---|---|
| `INVALID_REQUEST` | The coordination request is structurally invalid. |
| `PROJECT_NOT_FOUND` | The referenced project does not exist. |
| `UNAUTHORIZED_OPERATION` | The requested operation was not authorized. |
| `INVALID_WORKFLOW_STATE` | Current workflow state does not permit the requested action. |
| `PREREQUISITE_NOT_MET` | A required condition is not satisfied. |
| `APPROVAL_PENDING` | A required approval has not been resolved. |
| `ACTION_NOT_SUPPORTED` | The requested action type is not supported. |
| `CONCURRENT_MODIFICATION` | The persisted coordination state changed concurrently. |
| `DEPENDENCY_UNAVAILABLE` | A required application service is unavailable. |
| `OPERATION_OUTCOME_UNKNOWN` | The result of a delegated operation cannot be established. |
| `RECOVERY_REQUIRED` | Safe continuation requires recovery or reconciliation. |
| `INTERNAL_ERROR` | An unexpected internal failure occurred. |

The concrete error codes must be aligned with the platform-wide error catalogue.

An error returned by a delegated service must preserve its relevant code and context. WorkflowCoordinator must not convert an uncertain outcome into a confirmed failure.

## 12. Security and Authorization

The interfaces must preserve the following boundaries:

1. The Orchestrator validates authorization before privileged coordination.
2. WorkflowCoordinator does not grant permissions.
3. WorkflowActionPlan does not constitute authorization.
4. Agent proposals are not authoritative state changes.
5. Application services validate their own business operations.
6. Mandatory human approvals cannot be bypassed.
7. Emergency Stop restrictions take precedence over ordinary workflow actions.
8. WorkflowCoordinator must not expose direct infrastructure access.
9. Event payloads cannot introduce new permissions or override platform policies.

Authorization context must be propagated through the established `ExecutionContext` and applicable platform contracts rather than duplicated inconsistently in every data structure.

## 13. Observability and Traceability

Every coordination operation must preserve:

- `coordination_id`
- `project_id`
- `correlation_id`
- `causation_id`
- Trigger type and reference.
- Evaluation outcome.
- Plan identifier.
- Action identifiers.
- Delegated operation references.
- Recovery decisions.
- Error codes.
- Relevant timestamps.

Logs must be structured and must not expose secrets or unnecessary sensitive information.

The coordination history must make it possible to reconstruct:

1. Why a workflow evaluation occurred.
2. What information was evaluated.
3. Which actions were planned.
4. Which actions were delegated.
5. What outcomes were confirmed.
6. Why the workflow advanced, waited, or became blocked.
7. Whether recovery or intervention was required.

## 14. MVP Contract Scope

The initial implementation must support:

1. Coordination requests from the Orchestrator.
2. Workflow evaluation for the six project lifecycle phases.
3. Evaluation of project operational status.
4. Task eligibility evaluation through TaskService.
5. Approval condition evaluation through ApprovalService.
6. Creation and persistence of workflow action plans.
7. Coordination of individual actions through responsible services.
8. Agent invocation coordination through the Orchestrator.
9. Execution coordination through the established ExecutionController path.
10. Persisted coordination and action outcomes.
11. Idempotent coordination and event processing.
12. Concurrency protection for project coordination.
13. Recovery of incomplete coordination operations.
14. Explicit handling of uncertain outcomes.
15. Structured errors and traceability.

## 15. Out of Scope

The following are not required in the initial interface:

- Distributed workflow coordination.
- External workflow-engine compatibility.
- User-defined workflow scripting.
- Arbitrary dynamic workflow graphs.
- A public API for agents to modify workflow state.
- Direct agent invocation from WorkflowCoordinator.
- Direct tool execution.
- Direct technical execution scheduling.
- Exactly-once guarantees across independent services.
- Automatic resolution of uncertain external operations.

These capabilities may be considered later if justified by concrete platform requirements.

## 16. Architectural Constraints

The following constraints are mandatory:

1. WorkflowCoordinator coordinates logical workflow progression.
2. WorkflowService owns lifecycle and workflow business rules.
3. ProjectService owns project business operations.
4. TaskService owns task state and dependency rules.
5. ApprovalService owns approval requests and decisions.
6. Orchestrator retains central authorization and coordination authority.
7. AgentManager owns agent invocation lifecycle.
8. ExecutionController owns technical execution lifecycle.
9. ResourceManager owns resource budgets and reservations.
10. WorkflowCoordinator does not access infrastructure directly.
11. Coordination and action records are not substitutes for authoritative domain state.
12. Event processing and action delegation must be idempotent and recoverable.
13. Uncertain outcomes must remain explicit until reconciled.
14. No mandatory approval or Emergency Stop restriction may be bypassed.

## 17. Relationship with Other Documents

This specification depends on:

- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/03-architecture/orchestrator-design.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/agent-contracts.md`
- The applicable ProjectService, TaskService, WorkflowService, ApprovalService, and event contracts.

The following document should be prepared after this specification has been reviewed and approved:

`docs/05-quality/workflow-coordinator-test-strategy.md`

The test strategy will cover:

- Contract validation.
- Workflow evaluation.
- Action-plan consistency.
- Delegation boundaries.
- Idempotency.
- Concurrent coordination.
- Event processing.
- Partial completion.
- Recovery.
- Uncertain outcomes.
- Emergency Stop and approval restrictions.

---

**End of document**