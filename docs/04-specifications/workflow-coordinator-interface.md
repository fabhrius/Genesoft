# WorkflowCoordinator Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Interface Specification  
**Version:** 0.2  
**Date:** 2026-12-27  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-coordinator-interface.md`

---

## 1. Purpose

This document defines the public interfaces, internal contracts, data structures, persistence requirements, and operational semantics of the `WorkflowCoordinator` component.

It translates the architectural responsibilities established in:

- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/03-architecture/orchestrator-design.md`

into implementation-oriented contracts.

The specification establishes:

- WorkflowCoordinator's public API.
- Workflow coordination request and result structures.
- Workflow evaluation input contracts.
- Workflow evaluation and action-plan contracts.
- Action proposal and outcome recording.
- Coordination lifecycle and action history.
- Interaction boundaries with the Orchestrator.
- Event-processing responsibilities.
- Persistence, idempotency, concurrency, and recovery.
- Error handling, security, and traceability.

The interfaces support an initial Python implementation with SQLite-based persistence.

### 1.1 Architectural Position

WorkflowCoordinator is an application component responsible for evaluating workflow conditions, proposing logical actions, recording authoritative outcomes, and reevaluating workflow progression.

Its responsibility is limited to coordination logic.

**WorkflowCoordinator proposes and records actions; Orchestrator authorizes and dispatches each individual action.**

WorkflowCoordinator does not:

- Authorize operations.
- Create TrustedExecutionContext.
- Dispatch commands.
- Invoke application services directly.
- Invoke agents directly.
- Execute tools or technical operations.
- Own project lifecycle state.
- Own task, approval, artifact, or execution state.

The Orchestrator is the exclusive authority for authorization, operational admissibility, and dispatch.

### 1.2 Authoritative Ownership

The following components retain their respective responsibilities:

| Component | Authoritative responsibility |
|---|---|
| ProjectService | Project identity and administrative information |
| WorkflowService | Project lifecycle phase, operational status, transition rules, and lifecycle history |
| TaskService | Task state, dependencies, assignments, priorities, and task history |
| ApprovalService | Approval requests and human decisions |
| ExecutionController | Technical execution lifecycle and results |
| ResourceManager | Resource budgets and reservations |
| Orchestrator | Authorization, operational admissibility, trusted execution context creation, and command dispatch |
| WorkflowCoordinator | Workflow evaluation, action proposals, coordination records, outcome recording, and reevaluation |

WorkflowCoordinator must not maintain competing authoritative copies of information owned by these components.

---

## 2. Design Principles

The interfaces follow these principles:

1. **Explicit contracts:** Every interaction has a defined request and result.
2. **Dependency inversion:** WorkflowCoordinator depends on explicit contracts rather than infrastructure implementations.
3. **Single ownership:** Authoritative business state remains with its responsible component.
4. **Immutable data:** Public data contracts are immutable from the consumer's perspective.
5. **Traceability:** Coordination operations preserve project, event, correlation, causation, and operation references.
6. **Idempotency:** Repeated requests and event deliveries must not produce duplicate logical effects.
7. **Recoverability:** Incomplete coordination operations must be inspectable and safely recoverable.
8. **No implicit success:** Missing or uncertain outcomes must never be interpreted as successful completion.
9. **No direct infrastructure access:** Persistence and event infrastructure are accessed through explicit internal interfaces.
10. **Centralized authorization:** WorkflowCoordinator does not grant permissions or bypass Orchestrator controls.
11. **Explicit proposals:** A proposed action is not an authorization decision or an executed operation.
12. **Authoritative outcomes:** Only results reported by the responsible component through the Orchestrator can establish an operation outcome.
13. **Explicit uncertainty:** Partial, unavailable, stale, inconsistent, and unknown information must remain distinguishable.
14. **Historical integrity:** Previously recorded evaluations, plans, proposals, and outcomes must not be silently rewritten.
15. **No duplicated lifecycle:** Project lifecycle state and transition rules belong exclusively to WorkflowService.
16. **Controlled recovery:** Recovery must reconcile uncertain operations before considering another dispatch.

---

## 3. Contract Conventions

### 3.1 Language and Types

The examples use Python type annotations.

The contracts are conceptual Python interfaces and data structures. The implementation may use a validation library or another compatible representation, provided the documented semantics and invariants are preserved.

### 3.2 Immutability

Public data contracts use frozen dataclasses.

Collections must use immutable representations where appropriate:

- `tuple` instead of mutable lists.
- `frozenset` instead of mutable sets.
- Immutable mappings or defensive copies instead of exposed mutable dictionaries.

A frozen dataclass containing a mutable nested dictionary is not considered deeply immutable.

### 3.3 Identifiers

Identifiers are non-empty strings unless explicitly stated otherwise.

Relevant identifiers include:

- `project_id`
- `coordination_id`
- `evaluation_id`
- `plan_id`
- `action_id`
- `outcome_id`
- `input_id`
- `operation_reference`
- `correlation_id`
- `causation_id`
- `event_id`
- `idempotency_key`

Identifiers must not be considered interchangeable merely because they share the same representation.

### 3.4 Timestamps

Timestamps use timezone-aware UTC `datetime` values.

Naive timestamps must be rejected at contract boundaries.

A timestamp must not be used as a substitute for a stable identifier or version.

### 3.5 Optional Information

`None` represents explicitly absent or inapplicable information.

It must not be used to represent unknown or unavailable information when that distinction matters.

Unknown and unavailable conditions require explicit status values.

### 3.6 Versioning

Contract versions identify the structure and semantics of an interface.

A version change that breaks compatibility requires an explicit contract version update.

Data snapshots may contain their own source versions. These must not be confused with the version of this specification.

### 3.7 Error Representation

Errors use the platform-wide `PlatformError` contract defined in:

`docs/04-specifications/platform-error-contract.md`

WorkflowCoordinator does not introduce an alternative error hierarchy.

### 3.8 Request Metadata and Trusted Context

WorkflowCoordinator request metadata and `TrustedExecutionContext` have separate responsibilities.

Request metadata may contain:

- `operation_id`
- `correlation_id`
- `causation_id`
- `idempotency_key`

These fields identify and describe a coordination operation.

They do not grant authorization.

WorkflowCoordinator does not receive, create, modify, or propagate `TrustedExecutionContext` as part of its own public evaluation contracts.

When an operation requiring trusted authorization is invoked, the Orchestrator creates and passes a fresh context to the responsible application service.

---

## 4. Core Enumerations

### 4.1 WorkflowTriggerType

Identifies why a workflow coordination operation was requested.

```python
class WorkflowTriggerType(str, Enum):
    USER_REQUEST = "USER_REQUEST"
    INTERNAL_REQUEST = "INTERNAL_REQUEST"
    PROJECT_EVENT = "PROJECT_EVENT"
    TASK_EVENT = "TASK_EVENT"
    APPROVAL_EVENT = "APPROVAL_EVENT"
    EXECUTION_EVENT = "EXECUTION_EVENT"
    RECOVERY = "RECOVERY"
```

The trigger type describes the origin of coordination.

It does not grant authorization.

### 4.2 CoordinationStatus

Represents the persisted lifecycle of a coordination operation.

```python
class CoordinationStatus(str, Enum):
    PENDING = "PENDING"
    EVALUATING = "EVALUATING"
    PLANNED = "PLANNED"
    WAITING = "WAITING"
    BLOCKED = "BLOCKED"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

| Status | Meaning |
|---|---|
| `PENDING` | The coordination request has been registered. |
| `EVALUATING` | Workflow conditions are being evaluated. |
| `PLANNED` | An action plan has been produced and persisted. |
| `WAITING` | Progression depends on an external or future condition. |
| `BLOCKED` | A verified condition prevents safe continuation. |
| `COMPLETED` | The coordination operation has completed its intended coordination work. |
| `FAILED` | A confirmed unrecoverable coordination failure occurred. |
| `UNKNOWN` | The current coordination outcome cannot be established. |

The status describes the coordination operation, not the project's lifecycle state.

`WAITING`, `BLOCKED`, and `UNKNOWN` are not equivalent to successful completion.

`COMPLETED` does not imply that the project itself has reached its final lifecycle phase.

`PLANNED` does not imply that any proposed action has been dispatched.

### 4.3 WorkflowActionType

Identifies the logical operation being proposed.

```python
class WorkflowActionType(str, Enum):
    INVOKE_AGENT = "INVOKE_AGENT"
    CREATE_TASK = "CREATE_TASK"
    ACTIVATE_TASK = "ACTIVATE_TASK"
    REQUEST_APPROVAL = "REQUEST_APPROVAL"
    REQUEST_PHASE_TRANSITION = "REQUEST_PHASE_TRANSITION"
    REQUEST_STATUS_TRANSITION = "REQUEST_STATUS_TRANSITION"
    COORDINATE_EXECUTION = "COORDINATE_EXECUTION"
    WAIT_FOR_CONDITION = "WAIT_FOR_CONDITION"
    REQUEST_INTERVENTION = "REQUEST_INTERVENTION"
    REEVALUATE_WORKFLOW = "REEVALUATE_WORKFLOW"
```

The action type identifies the intended logical operation.

It does not specify how the responsible component implements it.

It does not authorize the operation.

### 4.4 WorkflowActionStatus

Represents the latest known state of an individual proposed action.

```python
class WorkflowActionStatus(str, Enum):
    PROPOSED = "PROPOSED"
    DISPATCHED = "DISPATCHED"
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    WAITING = "WAITING"
    BLOCKED = "BLOCKED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
    SUPERSEDED = "SUPERSEDED"
    CANCELLED = "CANCELLED"
```

Semantics:

- `PROPOSED`: The action exists in a persisted plan but has not been dispatched.
- `DISPATCHED`: The Orchestrator confirmed dispatch to the responsible operation path.
- `PENDING`: The dispatched operation is still pending.
- `COMPLETED`: The responsible component confirmed completion.
- `WAITING`: The operation is waiting for an external condition.
- `BLOCKED`: A verified condition prevents continuation.
- `REJECTED`: The responsible application service rejected the dispatched operation.
- `FAILED`: The responsible component confirmed a failure.
- `UNKNOWN`: The operation outcome cannot currently be established.
- `SUPERSEDED`: The proposal is no longer applicable because a newer plan replaced it.
- `CANCELLED`: The proposal was explicitly cancelled before dispatch or continuation.

An action that was never dispatched must never be represented as `COMPLETED`.

`UNKNOWN` must not be converted into `FAILED` or `COMPLETED` without reconciliation.

### 4.5 WorkflowActionDispatchStatus

Represents whether the Orchestrator dispatched an individual proposal.

```python
class WorkflowActionDispatchStatus(str, Enum):
    NOT_DISPATCHED = "NOT_DISPATCHED"
    DISPATCHED = "DISPATCHED"
```

This dimension is independent of the operation outcome.

### 4.6 WorkflowActionNonDispatchReason

Explains why an action was not dispatched.

```python
class WorkflowActionNonDispatchReason(str, Enum):
    AUTHORIZATION_REJECTED = "AUTHORIZATION_REJECTED"
    ADMISSION_REJECTED = "ADMISSION_REJECTED"
    DEFERRED = "DEFERRED"
    SUPERSEDED = "SUPERSEDED"
    CANCELLED = "CANCELLED"
```

A non-dispatch reason is supplied by the Orchestrator.

WorkflowCoordinator must not infer authorization or admission decisions.

### 4.7 WorkflowActionOutcomeStatus

Represents the outcome reported for a dispatched operation.

```python
class WorkflowActionOutcomeStatus(str, Enum):
    PENDING = "PENDING"
    COMPLETED = "COMPLETED"
    WAITING = "WAITING"
    BLOCKED = "BLOCKED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

`UNKNOWN` represents an operation whose definitive result cannot currently be established.

It must not be interpreted as failure or success.

### 4.8 WorkflowConditionType

Identifies a condition affecting workflow progression.

```python
class WorkflowConditionType(str, Enum):
    PREREQUISITE_PENDING = "PREREQUISITE_PENDING"
    TASK_DEPENDENCY_PENDING = "TASK_DEPENDENCY_PENDING"
    APPROVAL_PENDING = "APPROVAL_PENDING"
    RESOURCE_UNAVAILABLE = "RESOURCE_UNAVAILABLE"
    PROJECT_PAUSED = "PROJECT_PAUSED"
    PROJECT_BLOCKED = "PROJECT_BLOCKED"
    EMERGENCY_STOP_ACTIVE = "EMERGENCY_STOP_ACTIVE"
    INFORMATION_UNAVAILABLE = "INFORMATION_UNAVAILABLE"
    STATE_INCONSISTENCY = "STATE_INCONSISTENCY"
    EXTERNAL_INTERVENTION_REQUIRED = "EXTERNAL_INTERVENTION_REQUIRED"
```

These values describe coordination conditions.

They do not replace domain-specific statuses or platform safety controls.

### 4.9 WorkflowEvaluationOutcome

Represents the result of evaluating the available workflow information.

```python
class WorkflowEvaluationOutcome(str, Enum):
    ACTIONS_AVAILABLE = "ACTIONS_AVAILABLE"
    WAITING = "WAITING"
    BLOCKED = "BLOCKED"
    NO_ACTION_REQUIRED = "NO_ACTION_REQUIRED"
    INTERVENTION_REQUIRED = "INTERVENTION_REQUIRED"
    INFORMATION_INCOMPLETE = "INFORMATION_INCOMPLETE"
```

An evaluation outcome describes what WorkflowCoordinator established from the supplied input.

It does not imply that any planned action has been executed.

---

## 5. Coordination Request Contracts

### 5.1 WorkflowCoordinationRequest

Represents a request to evaluate a project's workflow.

```python
@dataclass(frozen=True)
class WorkflowCoordinationRequest:
    project_id: str
    trigger_type: WorkflowTriggerType
    trigger_reference: str | None
    correlation_id: str
    causation_id: str | None
    requested_by: str
    operation_id: str
    idempotency_key: str
    contract_version: str
```

Field semantics:

- `project_id`: Identifies the affected project.
- `trigger_type`: Identifies the reason for coordination.
- `trigger_reference`: Identifies the originating request, event, or operation when applicable.
- `correlation_id`: Groups operations belonging to the same flow.
- `causation_id`: Identifies the immediate causal origin when applicable.
- `requested_by`: Identifies the requesting platform actor or component.
- `operation_id`: Identifies this particular coordination request.
- `idempotency_key`: Identifies repeated delivery of the same logical request.
- `contract_version`: Identifies the request contract version.

Invariants:

1. Required identifiers must not be empty.
2. `trigger_reference` may be absent only when the trigger does not require an external reference.
3. `correlation_id` must remain consistent throughout the coordination flow.
4. `causation_id` must identify an actual causal operation when present.
5. `requested_by` identifies the requester; it does not prove authorization.
6. `operation_id` identifies an individual request, not an authorized operation type.
7. `idempotency_key` must remain stable across retries of the same logical request.
8. The request must be validated by the Orchestrator before privileged coordination begins.
9. The request must not contain instructions that override platform policies or business rules.

### 5.2 WorkflowCoordinationSnapshot

Represents the persisted state of a coordination operation.

```python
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
    operation_id: str
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    version: int
    error: PlatformError | None
```

Invariants:

1. `coordination_id` uniquely identifies the coordination operation.
2. `project_id` identifies the affected project.
3. `status` represents the latest persisted coordination state.
4. `evaluation_outcome` may be absent before evaluation.
5. `completed_at` is present only when the coordination operation reaches a confirmed completed state.
6. An uncertain outcome must be represented explicitly.
7. The snapshot does not duplicate authoritative project phase or status.
8. `version` is positive and increments on every effective persisted update.
9. A no-op update does not increment the version.

---

## 6. Workflow Evaluation Input

### 6.1 Purpose

`WorkflowEvaluationInput` provides WorkflowCoordinator with the authoritative information required to evaluate workflow conditions.

The Orchestrator is responsible for obtaining this information through its controlled QueryDispatcher path.

WorkflowCoordinator must not query application services directly to construct this input.

The input is a collection of authoritative observations, not a new domain aggregate and not a replacement for the source services.

### 6.2 WorkflowEvaluationInput

```python
@dataclass(frozen=True)
class WorkflowEvaluationInput:
    input_id: str
    project_id: str

    project: ProjectSnapshot
    workflow_state: WorkflowStateSnapshot

    tasks: tuple[TaskSnapshot, ...]
    approvals: tuple[ApprovalSnapshot, ...]
    executions: tuple[ExecutionSnapshot, ...]

    source_observations: tuple[
        WorkflowEvaluationSourceObservation, ...
    ]

    captured_at: datetime
```

The referenced snapshot types belong to their respective service contracts.

WorkflowCoordinator must not redefine them.

### 6.3 Source Ownership

| Field | Authoritative source |
|---|---|
| `project` | ProjectService |
| `workflow_state` | WorkflowService |
| `tasks` | TaskService |
| `approvals` | ApprovalService |
| `executions` | ExecutionController |

The Orchestrator obtains these observations through QueryDispatcher and the applicable authorization path.

Queries that require authorization or a `TrustedExecutionContext` must follow the corresponding Orchestrator checks.

In particular, `WorkflowService.evaluate_transition` is a non-mutating query that explicitly requires a `TrustedExecutionContext`. It must be invoked through the authorized Orchestrator path. WorkflowCoordinator must not invoke it directly.

### 6.4 WorkflowEvaluationSourceStatus

```python
class WorkflowEvaluationSourceStatus(str, Enum):
    AVAILABLE = "AVAILABLE"
    PARTIAL = "PARTIAL"
    UNAVAILABLE = "UNAVAILABLE"
```

Semantics:

- `AVAILABLE`: The required information was obtained from the source.
- `PARTIAL`: Only part of the required information was obtained.
- `UNAVAILABLE`: The source could not provide the required information.

An unavailable source must not be interpreted as an empty collection.

A partial result must not be interpreted as a complete result.

### 6.5 WorkflowEvaluationSourceObservation

```python
@dataclass(frozen=True)
class WorkflowEvaluationSourceObservation:
    source: str
    status: WorkflowEvaluationSourceStatus
    observed_at: datetime
    source_revision: str | None
```

Field semantics:

- `source`: Stable identifier of the authoritative source component.
- `status`: Completeness of the observation.
- `observed_at`: Time at which the source observation was obtained.
- `source_revision`: Optional revision or version reference supplied by the source.

`source_revision` is optional because not all services necessarily expose a global revision identifier.

### 6.6 Input Invariants

1. `input_id` must be unique for the logical input snapshot.
2. `project_id` must be non-empty.
3. Every supplied project-scoped snapshot must identify the same `project_id`.
4. `workflow_state.project_id` must equal `project_id`.
5. Every task must belong to the specified project.
6. Every approval must belong to the specified project.
7. Every execution must belong to the specified project.
8. Duplicate entities must not be included within a collection.
9. `captured_at` must be timezone-aware.
10. Every required source must have an explicit source observation.
11. Missing or unavailable source information must be represented explicitly.
12. The input must not contain authorization grants, permissions, credentials, or trusted execution contexts.
13. The input must not contain fabricated domain information.
14. The input must not silently convert missing information into empty collections.

### 6.7 Observation Consistency

The input may contain observations obtained at different times.

`captured_at` indicates when the input was composed. It does not guarantee that all observations represent one atomic database snapshot.

For example, TaskService may return multiple pages of tasks. Multiple page requests must not be assumed to represent a single global snapshot unless the source contract explicitly guarantees it.

WorkflowCoordinator must:

- Preserve the observation metadata.
- Detect inconsistencies that can be established from the supplied information.
- Avoid treating stale information as current certainty.
- Return an incomplete or uncertain evaluation when required information is missing.
- Avoid generating proposals that depend on unavailable prerequisites.

Before dispatching a proposal, the Orchestrator must independently revalidate relevant conditions that may have changed since evaluation.

### 6.8 Explicitly Excluded Information

`WorkflowEvaluationInput` must not contain:

- `TrustedExecutionContext`.
- Authorization decisions or permission lists.
- Agent credentials or secrets.
- Emergency Stop control authority.
- Resource reservations or resource budget ownership.
- Application service repositories.
- Infrastructure connections.
- Full artifact contents unless a future contract explicitly requires them.
- An alternative project lifecycle model.
- A competing task or approval state model.

Resource availability may be reported as an evaluation condition only when supplied through an authorized, authoritative observation. ResourceManager remains the owner of budgets and reservations.

---

## 7. Evaluation Contracts

### 7.1 WorkflowCondition

Describes a condition affecting workflow progression.

```python
@dataclass(frozen=True)
class WorkflowCondition:
    condition_type: WorkflowConditionType
    description: str
    source_reference: str | None
    blocking: bool
```

Invariants:

- `condition_type` must be recognized.
- `description` must explain the condition without inventing missing information.
- `source_reference` identifies the authoritative source when available.
- `blocking` indicates whether the condition prevents the affected progression.
- Conditions must be traceable to supplied authoritative information.

### 7.2 WorkflowEvaluation

Represents the result of evaluating the supplied workflow information.

```python
@dataclass(frozen=True)
class WorkflowEvaluation:
    evaluation_id: str
    project_id: str
    input_id: str
    outcome: WorkflowEvaluationOutcome
    conditions: tuple[WorkflowCondition, ...]
    eligible_task_ids: tuple[str, ...]
    required_approvals: tuple[str, ...]
    evaluated_at: datetime
    evaluation_version: str
```

Invariants:

1. `project_id` is required.
2. `input_id` identifies the exact evaluation input used.
3. `outcome` must be consistent with the identified conditions.
4. `eligible_task_ids` contains only tasks considered eligible according to the supplied authoritative information.
5. `required_approvals` identifies approval requests relevant to progression.
6. The evaluation must not contain fabricated project, task, or approval information.
7. An eligible task is not guaranteed to be technically executable.
8. The evaluation is a snapshot of information available at evaluation time.
9. The evaluation does not reserve resources or authorize actions.
10. The evaluation must identify incomplete information when it affects the result.

### 7.3 Evaluation Rules

WorkflowEvaluator must consider:

- The current project lifecycle phase.
- The current project operational status.
- Lifecycle prerequisites and restrictions.
- Task statuses and dependencies.
- Approval statuses and exact artifact-version references.
- Relevant execution outcomes.
- Explicitly unavailable or partial source observations.
- Conditions that require human intervention.

WorkflowEvaluator must not:

- Implement a competing lifecycle transition matrix.
- Modify project lifecycle state.
- Modify task state.
- Create or decide approvals.
- Infer approval from the existence of an artifact.
- Infer task completion from an execution result alone.
- Treat a missing source observation as evidence that no condition exists.
- Treat an uncertain operation as completed or failed.

### 7.4 WorkflowService Lifecycle Evaluation

WorkflowService remains the sole authority for lifecycle transition rules.

WorkflowCoordinator may use authoritative lifecycle observations and evaluation results supplied by the Orchestrator.

It must not reproduce WorkflowService's transition rules.

When a proposal requires a lifecycle transition, the Orchestrator must use the applicable WorkflowService contract and obtain a fresh `TrustedExecutionContext` after authorization and operational-admissibility checks.

The initial WorkflowService operations include:

- `WORKFLOW_INITIALIZE`
- `WORKFLOW_EVALUATE_TRANSITION`
- `WORKFLOW_REQUEST_PHASE_TRANSITION`
- `WORKFLOW_REQUEST_STATUS_TRANSITION`
- `WORKFLOW_CORRECT_STATE`
- `WORKFLOW_MIGRATE_POLICY`

WorkflowCoordinator must not create these contexts or invoke the corresponding service operations directly.

---

## 8. Action Proposal Contracts

### 8.1 WorkflowAction

Represents a logical action proposed by WorkflowCoordinator.

```python
@dataclass(frozen=True)
class WorkflowAction:
    action_id: str
    action_type: WorkflowActionType
    project_id: str
    task_id: str | None
    target_reference: str | None
    responsible_component: str
    parameters: Mapping[str, object]
    prerequisites: tuple[str, ...]
    idempotency_key: str
    originating_coordination_id: str
    expected_result: str
```

Field semantics:

- `action_id`: Unique identifier of the proposal.
- `action_type`: Logical operation being proposed.
- `project_id`: Affected project.
- `task_id`: Related task, when applicable.
- `target_reference`: Reference to the relevant artifact, approval, execution, or other entity.
- `responsible_component`: Component expected to receive the corresponding command through the Orchestrator.
- `parameters`: Validated action-specific input.
- `prerequisites`: Identifiers of actions that must complete first.
- `idempotency_key`: Stable key used to prevent duplicate logical effects.
- `originating_coordination_id`: Coordination operation that produced the proposal.
- `expected_result`: Description of the result expected from the responsible operation.

Invariants:

1. Required identifiers must not be empty.
2. `parameters` must conform to the schema associated with `action_type`.
3. Arbitrary unvalidated action parameters are not accepted.
4. Prerequisites must refer to valid actions in the applicable plan.
5. The action graph must not contain dependency cycles.
6. `responsible_component` must identify a recognized platform component.
7. The proposal is not an authorization grant.
8. The proposal must not contain direct infrastructure commands or unrestricted tool instructions.
9. The proposal must not contain a `TrustedExecutionContext`.
10. The proposal must not bypass mandatory human approval.

### 8.2 Action Parameter Schemas

Each supported action type must have a controlled parameter schema.

The schema defines:

- Required parameters.
- Optional parameters.
- Accepted types.
- Valid values.
- Cross-field invariants.
- Responsible application component.
- Expected result contract.

WorkflowCoordinator must reject proposals that do not conform to their applicable schema.

Action parameters must not be interpreted as arbitrary executable instructions.

The initial implementation must support only explicitly registered action types.

### 8.3 WorkflowActionPlan

Represents the proposed set of logical actions resulting from an evaluation.

```python
@dataclass(frozen=True)
class WorkflowActionPlan:
    plan_id: str
    coordination_id: str
    project_id: str
    evaluation_id: str
    actions: tuple[WorkflowAction, ...]
    created_at: datetime
    plan_version: str
```

Invariants:

1. `plan_id` uniquely identifies the plan.
2. `coordination_id` identifies the coordination operation.
3. `evaluation_id` identifies the evaluation that produced the plan.
4. Every action belongs to the same project.
5. Action identifiers must be unique within the plan.
6. Dependencies must reference valid actions.
7. The plan must be persisted before being returned to the Orchestrator.
8. A plan must not be considered authorized or dispatched merely because it was persisted.
9. A plan must not be dispatched if its prerequisites or relevant conditions have changed and invalidate it.
10. Replanning must preserve the history of the previous plan.

A plan may contain no actions when the evaluation outcome is `WAITING`, `BLOCKED`, `NO_ACTION_REQUIRED`, or `INFORMATION_INCOMPLETE`.

### 8.4 Proposal Semantics

A proposal represents a suggested logical operation.

It does not mean:

- Authorization was granted.
- Operational admissibility was established.
- A command was dispatched.
- An application service accepted the request.
- The operation completed.
- The expected business result was achieved.

Each proposal must be independently evaluated by the Orchestrator.

The Orchestrator must authorize and check operational admissibility for each individual proposal before dispatch.

A rejection or deferral must be reported back to WorkflowCoordinator.

---

## 9. Action Outcome Contracts

### 9.1 WorkflowActionOutcomeRequest

Represents an outcome observation reported by the Orchestrator.

```python
@dataclass(frozen=True)
class WorkflowActionOutcomeRequest:
    outcome_id: str
    coordination_id: str
    action_id: str

    dispatch_status: WorkflowActionDispatchStatus

    non_dispatch_reason: WorkflowActionNonDispatchReason | None

    operation_reference: str | None
    outcome_status: WorkflowActionOutcomeStatus | None

    error: PlatformError | None

    observed_at: datetime
    correlation_id: str
    causation_id: str | None
```

Field semantics:

- `outcome_id`: Unique identifier of this outcome observation.
- `coordination_id`: Coordination operation containing the proposal.
- `action_id`: Identifier of the original proposal.
- `dispatch_status`: Whether the Orchestrator dispatched the proposal.
- `non_dispatch_reason`: Why the proposal was not dispatched, when applicable.
- `operation_reference`: Reference to the responsible component's operation when dispatched.
- `outcome_status`: Reported outcome of a dispatched operation.
- `error`: Structured error information when applicable.
- `observed_at`: Time at which the Orchestrator observed the result.
- `correlation_id`: Correlation identity of the operation.
- `causation_id`: Immediate causal operation or event when applicable.

### 9.2 Outcome Invariants

When `dispatch_status` is `NOT_DISPATCHED`:

1. `non_dispatch_reason` is mandatory.
2. `operation_reference` must be absent.
3. `outcome_status` must be absent.
4. The observation must not imply successful execution.
5. The proposal remains recorded in coordination history.

When `dispatch_status` is `DISPATCHED`:

1. `non_dispatch_reason` must be absent.
2. `operation_reference` is mandatory.
3. `outcome_status` is mandatory.
4. The result must originate from the responsible operation path.
5. `UNKNOWN` must remain explicit until reconciled.

A non-dispatch observation is not an application-service operation result.

An application-service rejection after dispatch is represented by `REJECTED`, not by a non-dispatch reason.

### 9.3 WorkflowActionResult

Represents one immutable recorded observation of an action.

```python
@dataclass(frozen=True)
class WorkflowActionResult:
    outcome_id: str
    coordination_id: str
    action_id: str
    dispatch_status: WorkflowActionDispatchStatus
    non_dispatch_reason: WorkflowActionNonDispatchReason | None
    status: WorkflowActionStatus
    operation_reference: str | None
    error: PlatformError | None
    observed_at: datetime
    correlation_id: str
    causation_id: str | None
```

Each result represents an observation, not an overwrite of the complete action history.

Multiple results may exist for one action.

For example:

```text
Action A-101
    PENDING
    UNKNOWN
    COMPLETED
```

The history preserves all observations.

The latest known status may be exposed through a query or snapshot, but previous observations must remain available.

### 9.4 Outcome Authority

WorkflowCoordinator records outcome information supplied by the Orchestrator.

It does not independently decide whether a delegated operation succeeded.

For `COMPLETED`, the responsible component must have confirmed completion.

For `FAILED`, the responsible component must have established a known failure.

For `UNKNOWN`, the outcome remains unresolved.

A proposal that was not dispatched cannot be marked completed.

### 9.5 Idempotency of Outcome Observations

`outcome_id` identifies a unique logical observation.

Repeated delivery of the same `outcome_id` and equivalent content must be idempotent.

Reusing an existing `outcome_id` with conflicting content must be rejected.

A later reconciliation must use a new observation identifier and preserve the previous observation.

---

## 10. WorkflowCoordinationResult

Represents the result returned by a WorkflowCoordinator public operation.

```python
@dataclass(frozen=True)
class WorkflowCoordinationResult:
    coordination_id: str
    project_id: str
    status: CoordinationStatus

    evaluation: WorkflowEvaluation | None
    action_plan: WorkflowActionPlan | None

    action_results: tuple[WorkflowActionResult, ...]

    message: str | None
```

The result provides a view of the coordination operation.

`action_plan` contains proposals, not executed commands.

`action_results` contains observations already recorded.

The result does not replace authoritative state or operation results returned by ProjectService, WorkflowService, TaskService, ApprovalService, or ExecutionController.

A result returned after `record_action_outcome()` may include a new evaluation and a new action plan.

The presence of a new plan does not authorize or dispatch its actions.

---

## 11. Public WorkflowCoordinator Interface

### 11.1 WorkflowCoordinator

The primary public interface exposed to the Orchestrator is:

```python
class WorkflowCoordinator(Protocol):

    def evaluate_and_propose(
        self,
        request: WorkflowCoordinationRequest,
        evaluation_input: WorkflowEvaluationInput,
    ) -> WorkflowCoordinationResult:
        """Evaluate supplied authoritative information and persist action proposals."""
        ...

    def record_action_outcome(
        self,
        request: WorkflowActionOutcomeRequest,
    ) -> WorkflowCoordinationResult:
        """Record an Orchestrator-reported action outcome and reevaluate when required."""
        ...

    def get_coordination(
        self,
        coordination_id: str,
    ) -> WorkflowCoordinationSnapshot | None:
        """Retrieve a persisted coordination snapshot."""
        ...

    def get_action_results(
        self,
        coordination_id: str,
    ) -> tuple[WorkflowActionResult, ...]:
        """Retrieve the immutable action outcome history."""
        ...

    def recover(
        self,
        coordination_id: str,
        evaluation_input: WorkflowEvaluationInput,
    ) -> WorkflowCoordinationResult:
        """Reconcile an incomplete coordination and propose safe next actions."""
        ...
```

### 11.2 evaluate_and_propose

The operation:

1. Validates the coordination request.
2. Validates the evaluation input.
3. Verifies project and snapshot consistency.
4. Creates or identifies the coordination operation.
5. Records the evaluation input reference and observation metadata.
6. Evaluates workflow conditions.
7. Produces an action plan when appropriate.
8. Validates action types, schemas, and dependencies.
9. Persists the evaluation and proposals.
10. Returns the coordination result to the Orchestrator.

It must not:

- Query application services directly.
- Create TrustedExecutionContext.
- Authorize proposals.
- Check or override Emergency Stop.
- Dispatch commands.
- Execute actions.
- Call the Orchestrator back.

The operation may return `WAITING`, `BLOCKED`, `UNKNOWN`, or `INFORMATION_INCOMPLETE`.

### 11.3 record_action_outcome

The operation:

1. Validates the outcome request.
2. Verifies that the coordination and action exist.
3. Validates the dispatch and outcome invariants.
4. Checks outcome idempotency.
5. Persists the immutable outcome observation.
6. Updates the latest coordination and action status.
7. Determines whether reevaluation is required.
8. Returns the updated coordination result.

If reevaluation is required, the Orchestrator must obtain a fresh `WorkflowEvaluationInput` through QueryDispatcher and initiate the next evaluation cycle.

WorkflowCoordinator must not obtain this information by calling application services.

The method may record an outcome and return without producing a new plan when the required authoritative information is not yet available.

### 11.4 get_coordination

- Returns the latest persisted coordination snapshot.
- Returns `None` when the identifier does not exist.
- Does not modify coordination state.
- Does not query authoritative business services.

### 11.5 get_action_results

- Returns the persisted observations for the coordination operation.
- Preserves historical ordering.
- Preserves the distinction between non-dispatch and dispatched outcomes.
- Preserves pending, failed, and uncertain observations.
- Does not reconstruct missing results by assumption.

### 11.6 recover

Recovery:

1. Loads the persisted coordination snapshot.
2. Loads its evaluations, plans, proposals, and outcome history.
3. Identifies incomplete or uncertain actions.
4. Uses the supplied authoritative evaluation input to reconcile current conditions.
5. Determines whether existing proposals remain applicable.
6. Records recovery decisions.
7. May supersede obsolete proposals.
8. May produce a new evaluation and plan.
9. Returns the updated coordination result.

Recovery must not:

- Dispatch actions.
- Repeat an operation merely because its result was not received.
- Treat `UNKNOWN` as failure.
- Infer completion from missing records.
- Bypass authorization or operational admissibility.
- Reuse stale evaluation input as proof of current conditions.

All actions requiring dispatch must return to the Orchestrator.

### 11.7 Read Operations

Read operations exposed through WorkflowCoordinator do not authorize access to the underlying domain information.

The Orchestrator controls access through QueryDispatcher.

Queries requiring a `TrustedExecutionContext` must follow the applicable authorization and context-creation requirements even when the query does not mutate state.

---

## 12. Internal Component Interfaces

### 12.1 WorkflowEvaluator

Evaluates the supplied authoritative information.

```python
class WorkflowEvaluator(Protocol):

    def evaluate(
        self,
        evaluation_input: WorkflowEvaluationInput,
    ) -> WorkflowEvaluation:
        """Evaluate the supplied workflow information."""
        ...
```

The evaluator:

- Consumes the supplied snapshots.
- Identifies eligible work.
- Identifies blocking and waiting conditions.
- Identifies relevant approvals.
- Considers explicit source incompleteness.
- Produces an immutable evaluation.

It must not:

- Retrieve data directly from application services.
- Modify domain state.
- Authorize operations.
- Create trusted contexts.
- Execute actions.

### 12.2 WorkflowPlanner

Produces logical proposals from an evaluation.

```python
class WorkflowPlanner(Protocol):

    def create_plan(
        self,
        coordination_id: str,
        evaluation: WorkflowEvaluation,
    ) -> WorkflowActionPlan:
        """Create a logical action plan from an evaluation."""
        ...
```

The planner:

- Identifies eligible logical actions.
- Establishes action dependencies.
- Assigns stable action identifiers.
- Assigns idempotency keys.
- Identifies responsible components.
- Defines expected results.
- Produces a plan consistent with the evaluation.

The planner does not authorize or execute actions.

### 12.3 WorkflowActionValidator

Validates proposed actions before persistence.

```python
class WorkflowActionValidator(Protocol):

    def validate(
        self,
        action: WorkflowAction,
        plan: WorkflowActionPlan,
    ) -> None:
        """Validate action schema, references, and plan consistency."""
        ...
```

Validation includes:

- Supported action type.
- Required parameters.
- Parameter types and values.
- Project and task references.
- Responsible component.
- Prerequisite references.
- Dependency cycles.
- Idempotency identity.
- Prohibited infrastructure instructions.

Validation does not constitute authorization.

### 12.4 WorkflowOutcomeRecorder

Records outcome observations.

```python
class WorkflowOutcomeRecorder(Protocol):

    def record(
        self,
        request: WorkflowActionOutcomeRequest,
    ) -> WorkflowActionResult:
        """Persist one immutable action outcome observation."""
        ...
```

The recorder must:

- Validate outcome invariants.
- Enforce idempotency.
- Preserve previous observations.
- Associate the result with the original proposal.
- Preserve correlation and causation information.
- Reject conflicting reuse of an outcome identifier.

It must not independently query the responsible application service.

### 12.5 WorkflowEventHandler

Processes persisted events relevant to workflow progression.

```python
class WorkflowEventHandler(Protocol):

    def handle(
        self,
        event: WorkflowEvent,
    ) -> None:
        """Process a relevant persisted workflow event."""
        ...
```

Event handling must:

- Validate the event contract.
- Identify the affected project.
- Preserve correlation and causation.
- Prevent duplicate event processing.
- Notify the authorized Orchestrator coordination path.
- Record processing outcomes through the established event infrastructure.

The event handler must not dispatch proposed actions or invoke application services directly.

### 12.6 WorkflowRecoveryService

Coordinates inspection and reconciliation of incomplete operations.

```python
class WorkflowRecoveryService(Protocol):

    def recover(
        self,
        coordination_id: str,
        evaluation_input: WorkflowEvaluationInput,
    ) -> WorkflowCoordinationResult:
        ...

    def find_incomplete(
        self,
        project_id: str | None = None,
    ) -> tuple[str, ...]:
        ...
```

Recovery uses persisted coordination history and authoritative input supplied by the Orchestrator.

It must not assume that an operation failed simply because its response was not received.

---

## 13. Orchestrator Integration

### 13.1 Authority Boundary

The interaction between WorkflowCoordinator and Orchestrator is one-directional for coordination requests and outcome reporting.

The Orchestrator invokes WorkflowCoordinator.

WorkflowCoordinator does not call the Orchestrator to request authorization or dispatch.

### 13.2 Evaluation Cycle

The expected interaction is:

1. Orchestrator receives a coordination trigger.
2. Orchestrator identifies the authoritative information required.
3. Orchestrator obtains that information through QueryDispatcher.
4. Queries requiring authorization or trusted context follow the applicable controls.
5. Orchestrator composes `WorkflowEvaluationInput`.
6. Orchestrator invokes `evaluate_and_propose()`.
7. WorkflowCoordinator validates the input.
8. WorkflowEvaluator evaluates the supplied information.
9. WorkflowPlanner creates eligible proposals.
10. WorkflowCoordinator persists the evaluation and action plan.
11. WorkflowCoordinator returns proposals to Orchestrator.
12. Orchestrator evaluates each proposal independently.
13. Orchestrator performs authorization checks.
14. Orchestrator evaluates operational admissibility.
15. Orchestrator checks Emergency Stop and other applicable safety restrictions.
16. When accepted, Orchestrator creates a fresh TrustedExecutionContext for the relevant operation.
17. Orchestrator dispatches the command through CommandDispatcher.
18. The responsible application service validates and executes its business operation.
19. Orchestrator receives the authoritative operation result.
20. Orchestrator invokes `record_action_outcome()`.
21. WorkflowCoordinator records the observation.
22. When necessary, Orchestrator obtains fresh evaluation input.
23. The next evaluation cycle begins.

### 13.3 Individual Proposal Authorization

Each proposal must be evaluated independently.

Authorization of one proposal does not authorize other proposals in the same plan.

Operational admissibility must also be evaluated independently.

A proposal that was previously accepted may become inadmissible before dispatch.

The Orchestrator must revalidate relevant conditions before executing the command.

### 13.4 Rejected and Deferred Proposals

If the Orchestrator rejects or defers a proposal:

- It must not dispatch the operation.
- It must report the non-dispatch reason.
- WorkflowCoordinator must record the observation.
- The proposal must not be marked completed.
- WorkflowCoordinator may reevaluate when new information becomes available.

A rejected or deferred proposal must not be treated as a successful business operation.

### 13.5 CommandDispatcher

All privileged commands must be dispatched through the Orchestrator's CommandDispatcher.

WorkflowCoordinator must not gain a direct service access route.

The responsible application service remains authoritative for business validation and operation results.

### 13.6 QueryDispatcher

All authoritative information required for evaluation must be obtained through the Orchestrator-controlled QueryDispatcher path.

The Coordinator receives the composed `WorkflowEvaluationInput`.

It must not call ProjectService, WorkflowService, TaskService, ApprovalService, ExecutionController, or ResourceManager directly.

### 13.7 No Circular Dependency

The dependency direction is:

```text
Orchestrator
    |
    +--> QueryDispatcher
    |
    +--> WorkflowCoordinator
    |       |
    |       +--> WorkflowEvaluator
    |       +--> WorkflowPlanner
    |       +--> WorkflowActionValidator
    |       +--> WorkflowOutcomeRecorder
    |       +--> WorkflowCoordinatorRepository
    |
    +--> CommandDispatcher
            |
            +--> Responsible Application Services
```

WorkflowCoordinator must never call Orchestrator as a service dependency.

---

## 14. Application-Service Ownership and Integration

### 14.1 ProjectService

ProjectService owns project identity and administrative information.

The authoritative project contract is defined in:

`docs/04-specifications/project-service-interface.md`

The evaluation input uses `ProjectSnapshot` directly.

ProjectService does not own project lifecycle phase or operational status.

WorkflowCoordinator must not define a competing project snapshot.

### 14.2 WorkflowService

WorkflowService is the sole authoritative owner of:

- Project lifecycle phase.
- Project operational status.
- Lifecycle transition rules.
- Lifecycle history.
- Lifecycle policies.
- Lifecycle prerequisites.
- Lifecycle blockers.
- Controlled corrections and policy migration.

The authoritative contract is:

`docs/04-specifications/workflow-service-interface.md`

WorkflowCoordinator must use `WorkflowStateSnapshot` and other applicable WorkflowService contract types directly.

It must not implement a competing transition matrix.

The `evaluate_transition` operation is non-mutating but explicitly requires `TrustedExecutionContext`.

The Orchestrator must authorize and admit this query, create a fresh context, and invoke it through its controlled query path.

WorkflowCoordinator must not invoke it directly.

### 14.3 TaskService

TaskService is the authoritative owner of:

- Task state.
- Task dependencies.
- Assignments.
- Priorities.
- Task lifecycle transitions.
- Task operation history.

The authoritative contract is:

`docs/04-specifications/task-service-interface.md`

WorkflowCoordinator uses `TaskSnapshot` and other applicable TaskService contracts directly.

It must not define alternative task request or result structures.

Task activation remains a TaskService business operation.

An action proposal requesting task activation does not itself change task state.

TaskService validates:

- Current task state.
- Dependencies.
- Activation prerequisites.
- Optimistic concurrency.
- Business rules.

WorkflowCoordinator must not independently implement or bypass these rules.

Task activation does not imply agent invocation, technical execution, artifact production, or task completion.

### 14.4 ApprovalService

ApprovalService is the authoritative owner of approval requests and human decisions.

The authoritative contract is:

`docs/04-specifications/approval-service-interface.md`

WorkflowCoordinator uses `ApprovalSnapshot` and other applicable approval contract types directly.

Approval information must preserve the exact artifact version associated with the approval request.

An approval for one artifact version must not be interpreted as approval for a later version.

WorkflowCoordinator must not:

- Create approval decisions.
- Approve artifacts.
- Reject artifacts.
- Reopen decided approvals.
- Infer approval from missing or unavailable information.

Approval creation and decision operations follow the Orchestrator-controlled command path.

### 14.5 ExecutionController

ExecutionController owns technical execution lifecycle and results.

The authoritative contract is:

`docs/04-specifications/execution-controller-interface.md`

WorkflowCoordinator may evaluate `ExecutionSnapshot` information supplied by the Orchestrator.

It must not:

- Start technical processes.
- Cancel technical processes.
- Access container or process infrastructure.
- Interpret a timeout as proof of process termination.
- Treat an unknown execution outcome as failure or success.

Execution requests must be proposed to the Orchestrator and dispatched through the established command path.

### 14.6 ResourceManager

ResourceManager owns resource budgets and reservations.

WorkflowCoordinator may evaluate resource availability information when it is supplied by the Orchestrator through an authoritative observation.

It must not reserve, release, or modify resources.

A proposal requiring resources remains subject to current admission and resource checks by the responsible platform components.

---

## 15. Event Contracts

### 15.1 WorkflowEvent

WorkflowCoordinator consumes persisted events through the platform event infrastructure.

The platform's established event envelope must be reused.

The following is a conceptual representation only:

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
    payload: Mapping[str, object]
    contract_version: str
```

Invariants:

1. `event_id` uniquely identifies the event.
2. `event_type` belongs to the platform event catalogue.
3. `aggregate_id` identifies the originating aggregate.
4. `project_id` identifies the affected project.
5. `correlation_id` and `causation_id` preserve traceability.
6. `payload` conforms to the event-specific schema.
7. `contract_version` identifies the event contract.
8. Event payloads are data, not executable instructions.
9. The event must originate from an authorized platform publisher.

This conceptual representation must not introduce a competing platform event model.

### 15.2 Event Consumer Processing

The event infrastructure must provide a way to record processing by a specific consumer.

Conceptually:

```python
class EventConsumerRepository(Protocol):

    def is_processed(
        self,
        event_id: str,
        consumer_id: str,
    ) -> bool:
        ...

    def mark_processed(
        self,
        event_id: str,
        consumer_id: str,
    ) -> None:
        ...
```

The implementation must ensure that processing records are persisted consistently with the coordination operation.

If processing fails before a safe completion point, the event must remain eligible for retry according to the established event infrastructure.

A duplicate event must not create duplicate logical coordination work.

### 15.3 Event Handling Boundary

Event handlers must not dispatch actions.

An event may trigger a new coordination request through the Orchestrator.

The Orchestrator remains responsible for:

- Validating the trigger.
- Obtaining authoritative information.
- Invoking WorkflowCoordinator.
- Authorizing and dispatching resulting proposals.

Event payloads must not be interpreted as authorization instructions.

---

## 16. Persistence Interfaces

### 16.1 WorkflowCoordinationRepository

Persists coordination operations and their progress.

```python
class WorkflowCoordinationRepository(Protocol):

    def create(
        self,
        snapshot: WorkflowCoordinationSnapshot,
    ) -> None:
        ...

    def get(
        self,
        coordination_id: str,
    ) -> WorkflowCoordinationSnapshot | None:
        ...

    def update(
        self,
        snapshot: WorkflowCoordinationSnapshot,
        expected_version: int,
    ) -> None:
        ...

    def find_incomplete(
        self,
        project_id: str | None = None,
    ) -> tuple[WorkflowCoordinationSnapshot, ...]:
        ...
```

The implementation must support optimistic concurrency.

An update must fail when the persisted version differs from `expected_version`.

This prevents concurrent coordination operations from silently overwriting each other's progress.

### 16.2 WorkflowEvaluationRepository

Persists immutable evaluation records.

```python
class WorkflowEvaluationRepository(Protocol):

    def save(
        self,
        evaluation: WorkflowEvaluation,
    ) -> None:
        ...

    def get(
        self,
        evaluation_id: str,
    ) -> WorkflowEvaluation | None:
        ...

    def list_by_coordination(
        self,
        coordination_id: str,
    ) -> tuple[WorkflowEvaluation, ...]:
        ...
```

Previously persisted evaluations must not be silently modified.

A new evaluation creates a new record.

### 16.3 WorkflowActionRepository

Persists action plans and outcome observations.

```python
class WorkflowActionRepository(Protocol):

    def save_plan(
        self,
        plan: WorkflowActionPlan,
    ) -> None:
        ...

    def get_plan(
        self,
        plan_id: str,
    ) -> WorkflowActionPlan | None:
        ...

    def list_plans(
        self,
        coordination_id: str,
    ) -> tuple[WorkflowActionPlan, ...]:
        ...

    def save_result(
        self,
        result: WorkflowActionResult,
    ) -> None:
        ...

    def get_results(
        self,
        coordination_id: str,
    ) -> tuple[WorkflowActionResult, ...]:
        ...
```

Requirements:

- Plans must be persisted before being returned to the Orchestrator.
- Results must be associated with the originating coordination.
- Previous outcome observations must not be overwritten.
- Duplicate outcome observations must be prevented through stable identifiers.
- Historical coordination and action information must remain available for traceability.

### 16.4 Persistence Boundaries

WorkflowCoordinator repositories persist coordination information only.

They must not become alternative repositories for:

- Project state.
- Workflow lifecycle state.
- Task state.
- Approval decisions.
- Execution lifecycle.
- Resource budgets or reservations.
- Artifact contents.

These responsibilities remain with their respective components.

### 16.5 Transactional Consistency

Within the WorkflowCoordinator persistence boundary, the implementation must preserve consistency between:

- Coordination state.
- Evaluation records.
- Action plans.
- Action proposals.
- Outcome observations.
- Idempotency records.

The initial implementation uses SQLite.

The implementation must not assume a distributed transaction across application services.

If a local transaction cannot be completed or its outcome cannot be established, the coordination operation must preserve an explicit uncertain state and remain recoverable.

---

## 17. Idempotency and Concurrency

### 17.1 Coordination Idempotency

Repeated coordination requests must not create duplicate logical work when they represent the same trigger and intended operation.

The implementation uses:

- `operation_id`
- `idempotency_key`
- Trigger identity
- Project identity

to establish the logical request identity.

A duplicate request may return the existing coordination result or continue its incomplete coordination operation.

It must not silently create a second equivalent action plan.

Reusing an idempotency key with conflicting request content must be rejected.

### 17.2 Outcome Idempotency

Each outcome observation has a unique `outcome_id`.

Repeated delivery of the same observation must not create duplicate history entries.

Conflicting content for an existing `outcome_id` must be rejected.

A later reconciliation must create a new observation.

### 17.3 Action Idempotency

Each proposal has a stable `idempotency_key`.

The key must be propagated through the Orchestrator to the responsible application service when its contract supports idempotent operations.

WorkflowCoordinator cannot guarantee exactly-once execution across independent components.

It must instead combine:

- Persisted proposals.
- Stable idempotency keys.
- Authoritative operation references.
- Immutable outcome observations.
- Reconciliation of uncertain operations.

### 17.4 Concurrent Evaluations

Concurrent evaluations for the same project must not silently create conflicting logical coordination state.

The implementation must use:

- Persisted coordination records.
- Optimistic concurrency control or an equivalent mechanism.
- Stable idempotency identities.
- Current authoritative information.
- Revalidation before dispatch.

The concrete locking strategy remains an implementation decision.

### 17.5 Concurrent Outcome Recording

Concurrent outcome observations must be persisted without losing history.

The implementation must prevent:

- Duplicate observation identifiers.
- Conflicting reuse of an identifier.
- Lost updates to the coordination snapshot.
- Silent replacement of earlier observations.

The repository must use atomic conditional updates or equivalent transaction semantics.

### 17.6 Stale Proposals

An action plan is based on a particular evaluation input.

Before dispatch, the Orchestrator must independently revalidate relevant conditions.

If project lifecycle, task, approval, execution, resource, or safety conditions have changed, the proposal may no longer be applicable.

An obsolete proposal must not be dispatched merely because it was previously persisted.

WorkflowCoordinator may mark it `SUPERSEDED` after receiving the appropriate observation or through a new persisted coordination decision.

---

## 18. Recovery and Reconciliation

### 18.1 Recovery Principles

Recovery must be evidence-based.

An absent response does not prove that an operation failed.

A timeout does not prove that an operation was not executed.

An `UNKNOWN` outcome must remain unresolved until the responsible component or Orchestrator supplies sufficient information.

### 18.2 Recovery Process

For each incomplete coordination operation:

1. Load the coordination snapshot.
2. Load its evaluations and plans.
3. Load every proposal and outcome observation.
4. Identify actions with no dispatch observation.
5. Identify dispatched actions with pending or unknown outcomes.
6. Obtain fresh authoritative information through the Orchestrator.
7. Reconcile operation references with the responsible component.
8. Record new outcome observations.
9. Determine whether the original proposals remain applicable.
10. Supersede obsolete proposals when appropriate.
11. Produce a new evaluation and plan when required.
12. Return the resulting proposals to the Orchestrator.

### 18.3 Unknown Outcomes

An unknown outcome must not trigger automatic repetition of a side-effecting operation.

Before a new proposal is generated, the responsible operation must be inspected or reconciled through its authoritative interface.

If the operation cannot be reconciled safely, the coordination must remain `UNKNOWN`, `WAITING`, or `BLOCKED` as appropriate.

Human intervention may be required.

### 18.4 Recovery Authority

WorkflowCoordinator may propose recovery actions.

It does not authorize or dispatch them.

Recovery remains subject to:

- Current authorization.
- Operational admissibility.
- Emergency Stop.
- Project operational status.
- Mandatory approvals.
- Resource restrictions.
- Application-service business rules.

### 18.5 Historical Integrity

Recovery must preserve:

- Previous evaluations.
- Previous action plans.
- Original proposals.
- All outcome observations.
- Superseded actions.
- Recovery decisions.
- Correlation and causation references.

Historical records must not be rewritten to make a recovery appear as though the original operation had succeeded.

---

## 19. Error Handling

WorkflowCoordinator must use the platform-wide `PlatformError` structure.

Relevant error codes must follow the platform error contract and remain stable.

Initial error codes include:

| Error code | Meaning |
|---|---|
| `INVALID_REQUEST` | The coordination request is structurally invalid. |
| `INVALID_EVALUATION_INPUT` | The supplied evaluation input violates its contract. |
| `PROJECT_NOT_FOUND` | The referenced project does not exist. |
| `SNAPSHOT_PROJECT_MISMATCH` | A supplied snapshot belongs to a different project. |
| `INCOMPLETE_EVALUATION_INPUT` | Required authoritative information is unavailable or incomplete. |
| `ACTION_NOT_SUPPORTED` | The proposed action type is not supported. |
| `INVALID_ACTION_PARAMETERS` | Action parameters do not conform to their schema. |
| `INVALID_ACTION_PLAN` | The action plan contains invalid references or dependencies. |
| `COORDINATION_NOT_FOUND` | The coordination operation does not exist. |
| `ACTION_NOT_FOUND` | The action does not exist in the referenced coordination. |
| `OUTCOME_NOT_FOUND` | The referenced outcome observation does not exist. |
| `OUTCOME_IDEMPOTENCY_CONFLICT` | An outcome identifier was reused with conflicting content. |
| `CONCURRENT_MODIFICATION` | The persisted coordination state changed concurrently. |
| `DEPENDENCY_UNAVAILABLE` | A required platform dependency is unavailable to the Orchestrator. |
| `OPERATION_OUTCOME_UNKNOWN` | A delegated operation's definitive result cannot be established. |
| `RECOVERY_REQUIRED` | Safe continuation requires reconciliation or intervention. |
| `PERSISTENCE_ERROR` | A coordination persistence operation failed. |
| `EVENT_PROCESSING_ERROR` | Event processing failed. |
| `INTERNAL_ERROR` | An unexpected internal error occurred. |

These identifiers supplement the platform error contract.

They do not establish a new global error enumeration.

### 19.1 Error Semantics

- An invalid request must not be retried without correcting it.
- An authorization rejection must not be bypassed through automatic retries.
- A concurrency conflict requires fresh state and a new decision.
- A dependency failure may be recoverable depending on operation semantics.
- An uncertain outcome requires reconciliation before repeating side effects.
- An internal error must not automatically be considered safe to retry.

### 19.2 Delegated Errors

Errors reported by responsible application services must preserve their relevant error code and category.

WorkflowCoordinator must not convert an uncertain outcome into a confirmed failure.

It must not expose secrets or sensitive implementation details in human-readable messages.

---

## 20. Security and Authorization

The following boundaries are mandatory:

1. The Orchestrator validates authorization before dispatching privileged operations.
2. WorkflowCoordinator does not grant permissions.
3. WorkflowActionPlan does not constitute authorization.
4. Agent proposals are not authoritative state changes.
5. Application services validate their own business operations.
6. Mandatory human approvals cannot be bypassed.
7. Emergency Stop restrictions take precedence over ordinary workflow actions.
8. WorkflowCoordinator must not expose direct infrastructure access.
9. Event payloads cannot introduce permissions or override platform policies.
10. WorkflowCoordinator must not create or accept `TrustedExecutionContext` from untrusted input.
11. Each authorized operation requiring trusted context receives a fresh context from the Orchestrator.
12. Read-only operations requiring trusted context remain subject to authorization.
13. The Orchestrator must independently evaluate each proposed action.
14. An action proposal must not be treated as a capability or permission.

The `TrustedExecutionContext` contract is defined in:

`docs/04-specifications/trusted-execution-context.md`

WorkflowCoordinator does not duplicate or extend that contract.

---

## 21. Observability and Traceability

Every coordination operation must preserve:

- `coordination_id`
- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Trigger type and reference.
- Evaluation identifiers.
- Evaluation input identifiers.
- Source observation metadata.
- Plan identifiers.
- Action identifiers.
- Action idempotency keys.
- Dispatch observations.
- Operation references.
- Outcome identifiers.
- Recovery decisions.
- Error codes.
- Relevant timestamps.

Logs must be structured.

They must not expose secrets, credentials, or unnecessary sensitive information.

The persisted coordination history must make it possible to reconstruct:

1. Why an evaluation occurred.
2. Which authoritative information was supplied.
3. Which source observations were complete or incomplete.
4. What conditions were identified.
5. Which actions were proposed.
6. Which proposals were rejected or deferred.
7. Which proposals were dispatched.
8. Which application operations were associated with them.
9. What outcomes were confirmed.
10. Why the workflow advanced, waited, or became blocked.
11. Whether recovery or intervention was required.

---

## 22. MVP Contract Scope

The initial implementation must support:

1. Coordination requests initiated through Orchestrator.
2. Explicit authoritative evaluation input.
3. Project lifecycle evaluation using WorkflowService snapshots.
4. Task eligibility evaluation using TaskService snapshots.
5. Approval condition evaluation using ApprovalService snapshots.
6. Relevant execution outcome evaluation.
7. Explicit handling of partial and unavailable source observations.
8. Workflow evaluation records.
9. Action proposal generation and validation.
10. Action plan persistence.
11. Individual proposal authorization and dispatch by Orchestrator.
12. Recording of dispatched and non-dispatched proposals.
13. Immutable outcome history.
14. Idempotent coordination requests.
15. Idempotent outcome observations.
16. Concurrency protection for coordination records.
17. Event-driven reevaluation through Orchestrator.
18. Recovery of incomplete coordination operations.
19. Explicit handling of unknown outcomes.
20. Structured errors and traceability.
21. Preservation of authoritative service boundaries.
22. SQLite-based local persistence.

---

## 23. Out of Scope

The following are not required in the initial interface:

- Distributed workflow coordination.
- External workflow-engine compatibility.
- User-defined workflow scripting.
- Arbitrary dynamic workflow graphs.
- Public APIs for agents to modify workflow state.
- Direct agent invocation from WorkflowCoordinator.
- Direct tool execution.
- Direct command dispatch.
- Direct technical execution scheduling.
- Direct resource reservation or release.
- Exactly-once guarantees across independent services.
- Automatic resolution of uncertain external operations.
- A competing lifecycle policy engine.
- A duplicated project, task, approval, or execution repository.
- A global transaction spanning application services.

These capabilities may be considered later if justified by concrete platform requirements.

---

## 24. Architectural Constraints

The following constraints are mandatory:

1. WorkflowCoordinator evaluates logical workflow progression.
2. WorkflowCoordinator proposes actions but does not dispatch them.
3. Orchestrator owns authorization and operational admissibility.
4. Orchestrator independently validates every proposal.
5. Orchestrator owns QueryDispatcher and CommandDispatcher access.
6. WorkflowCoordinator receives authoritative evaluation input from Orchestrator.
7. WorkflowCoordinator records outcome observations supplied by Orchestrator.
8. WorkflowCoordinator never calls Orchestrator back.
9. WorkflowService owns project lifecycle state and rules.
10. ProjectService owns project identity and administration.
11. TaskService owns task state and dependency rules.
12. ApprovalService owns approval requests and decisions.
13. ExecutionController owns technical execution lifecycle.
14. ResourceManager owns resource budgets and reservations.
15. WorkflowCoordinator does not access infrastructure directly.
16. Coordination records are not substitutes for authoritative domain state.
17. Event processing follows the authorized Orchestrator path.
18. Uncertain outcomes remain explicit until reconciled.
19. Historical evaluations, plans, and outcomes are preserved.
20. No mandatory approval or Emergency Stop restriction may be bypassed.

---

## 25. Relationship with Other Documents

This specification depends on:

- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/03-architecture/orchestrator-design.md`
- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/task-service-design.md`
- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/orchestrator-interface.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/trusted-execution-context.md`
- `docs/04-specifications/platform-error-contract.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- The platform event contracts.

The following document should be prepared after this specification has been reviewed and approved:

`docs/05-quality/workflow-coordinator-test-strategy.md`

The test strategy will cover:

- Contract validation.
- Evaluation input consistency.
- Partial and unavailable source observations.
- Workflow evaluation.
- Action-plan consistency.
- Proposal validation.
- Orchestrator delegation boundaries.
- Non-dispatch observations.
- Outcome recording.
- Idempotency.
- Concurrent coordination.
- Event processing.
- Partial completion.
- Unknown outcomes.
- Recovery and reconciliation.
- Emergency Stop and approval restrictions.
- Historical integrity.

---

**End of document**