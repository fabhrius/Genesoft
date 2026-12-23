
# WorkflowService Lifecycle Initialization Coordination Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-lifecycle-initialization-coordination-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Destination:** `docs/04-specifications/workflow-service-lifecycle-initialization-coordination-interface-amendment.md`

---

## 1. Purpose

This amendment defines the interface-level requirements for coordinating project creation and lifecycle initialization.

It complements:

- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/orchestrator-interface.md`
- `docs/04-specifications/orchestrator-interface.md` version 0.3 and the approved Orchestrator design.

It does not replace or duplicate the existing public interfaces.

The amendment clarifies how the existing `submit_project_request` use case coordinates ProjectService and WorkflowService and how incomplete initialization affects project admission.

## 2. Existing Public Contracts

The following existing operations are reused.

### 2.1 Orchestrator

```python
submit_project_request(request, idempotency_key)
```

This remains the public project-submission operation.

It coordinates project creation and lifecycle initialization as a recoverable multi-step process.

No additional public project-initialization operation is introduced.

### 2.2 ProjectService

```python
class ProjectService(Protocol):

    def create_project(
        self,
        request: ProjectCreationRequest,
        metadata: ProjectRequestMetadata
    ) -> ProjectOperationResult:
        ...
```

ProjectService remains responsible for project creation and its own idempotency.

The returned `ProjectOperationResult` and its `operation_id` are authoritative for the ProjectService operation.

### 2.3 WorkflowService

```python
class WorkflowService(Protocol):

    def initialize_workflow(
        self,
        request: LifecycleInitializationRequest,
        context: TrustedExecutionContext
    ) -> LifecycleInitializationResult:
        ...
```

The existing initialization request remains:

```python
@dataclass(frozen=True)
class LifecycleInitializationRequest:
    project_id: str
    operation_id: str
    correlation_id: str
    causation_id: str | None = None
    idempotency_key: str | None = None
```

The existing result remains:

```python
@dataclass(frozen=True)
class LifecycleInitializationResult:
    status: LifecycleOperationStatus
    operation_id: str
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None
```

No arbitrary initial phase, status, or policy reference may be supplied by the caller.

WorkflowService continues to resolve the applicable approved and active policy and establish the initial state `INITIATION / ACTIVE`.

## 3. Coordination Operation Contract

The Orchestrator must preserve a parent coordination record for each logical project submission.

This record is an internal Orchestrator responsibility. It does not create a new public service interface.

The conceptual data structure is:

```python
class ProjectInitializationCoordinationState(str, Enum):
    CREATE_PENDING = "CREATE_PENDING"
    PROJECT_CREATED = "PROJECT_CREATED"
    LIFECYCLE_INITIALIZATION_PENDING = "LIFECYCLE_INITIALIZATION_PENDING"
    READY = "READY"
    RECOVERY_REQUIRED = "RECOVERY_REQUIRED"
    FAILED = "FAILED"
```

```python
@dataclass(frozen=True)
class ProjectInitializationCoordinationRecord:
    parent_operation_id: str
    correlation_id: str
    request_fingerprint: str
    state: ProjectInitializationCoordinationState
    project_id: str | None
    project_service_operation_id: str | None
    workflow_service_operation_id: str | None
    last_confirmed_step: str | None
    authorization_decision_id: str | None
    created_at: datetime
    updated_at: datetime
```

The structure is conceptual and implementation-oriented.

The Orchestrator may use an equivalent internal representation if all required information and semantics are preserved.

The record must not duplicate authoritative project or lifecycle attributes.

The coordination state is not a project operational status.

## 4. Coordination Invariants

The following invariants are mandatory:

1. A parent coordination operation has one stable identity.
2. Repeated equivalent submissions resolve to the same logical parent operation.
3. An incompatible request using the same idempotency key is rejected.
4. The project identifier is established from the successful ProjectService result, not generated independently by the Orchestrator.
5. Lifecycle initialization cannot be requested until project existence is authoritatively confirmed.
6. The WorkflowService operation identity is preserved independently from the parent and ProjectService operation identities.
7. `READY` requires confirmed project existence and confirmed lifecycle initialization.
8. An uncertain component outcome prevents ordinary project admission.
9. A parent operation cannot be marked `READY` solely because an event was received.
10. A project must not be deleted automatically when initialization fails.
11. Component operation outcomes must not be overwritten by the parent coordination result.
12. Recovery must inspect existing operation identities before attempting another state-changing request.

## 5. Coordination Sequence

The Orchestrator's project-submission handler must follow this logical sequence:

```text
Receive submit_project_request
        |
        v
Authorize and validate request
        |
        v
Establish or retrieve parent operation
        |
        v
Invoke ProjectService.create_project
        |
        v
Confirm ProjectService outcome and project existence
        |
        v
Invoke WorkflowService.initialize_workflow
        |
        v
Confirm WorkflowService outcome and lifecycle state
        |
        v
Mark parent operation READY
        |
        v
Return accepted/completed submission result
```

The handler must not skip authoritative verification when an operation result is uncertain or when a response may have been lost.

The sequence describes logical coordination, not a distributed transaction.

## 6. Component Operation Identity

The parent coordination operation, ProjectService operation, and WorkflowService operation are distinct.

The Orchestrator must preserve their relationships.

The component operation identifiers must be taken from their respective operation contracts or established by the Orchestrator where the corresponding request contract explicitly assigns that responsibility.

The implementation must not assume that the parent operation identifier is automatically the component operation identifier.

Idempotency keys must be scoped according to the owning component's contract.

A component must reject reuse of an idempotency key with incompatible request content.

## 7. Authoritative Verification

### 7.1 Project Existence

After project creation, the Orchestrator must establish project existence through the ProjectService result and authoritative retrieval or operation inspection as required by the outcome.

The Orchestrator must not infer existence solely from:

- A generated project identifier.
- A received project-created event.
- A successful request dispatch.
- A local parent coordination record.

### 7.2 Lifecycle Initialization

After initialization, the Orchestrator must establish that:

- The WorkflowService result is successful.
- The returned lifecycle snapshot identifies the expected project.
- The lifecycle state exists and is authoritative.
- The initial phase is `INITIATION`.
- The initial operational status is `ACTIVE`.
- The policy reference is present and valid under WorkflowService ownership.
- The initialization operation corresponds to the expected logical request.

If the initialization result is uncertain, the Orchestrator must inspect the original operation and query workflow state before deciding whether recovery is necessary.

## 8. Project Admission Contract

The Orchestrator must apply a project-initialization admission check before every ordinary operation that requires an initialized project.

Conceptually:

```python
def is_project_admissible_for_ordinary_operations(
    project_id: str,
    coordination: ProjectInitializationCoordinationRecord,
    project_exists: bool,
    workflow_state: WorkflowStateSnapshot | None
) -> bool:
    ...
```

This is a conceptual predicate, not a new public API.

It is true only when:

- Project existence is confirmed.
- Lifecycle initialization is confirmed.
- The parent coordination state is `READY`.
- The lifecycle snapshot identifies the requested project.
- No unresolved initialization outcome remains.
- Applicable authorization and operational admission checks permit the requested action.

A missing lifecycle snapshot, `WORKFLOW_NOT_INITIALIZED`, unavailable query, inconsistent identity, or uncertain operation outcome must result in denial of ordinary project operations.

Diagnostic and recovery operations may use separately authorized paths.

### 8.1 Project Selection

`ProjectService.select_project` does not establish lifecycle readiness.

The Orchestrator must not treat the currently selected project as automatically admissible.

A selected project that is not initialized must be rejected for ordinary operations requiring lifecycle state.

### 8.2 No Implicit Initialization

A normal project operation must not initialize lifecycle state as an incidental side effect.

The initialization flow must remain an explicit part of project submission or an explicitly authorized recovery action.

## 9. Event Contract Requirements

Project-created events are notifications that may trigger continuation or reconciliation.

The Orchestrator must:

1. Process the event idempotently.
2. Correlate it with the appropriate parent operation when such a relationship is available.
3. Query ProjectService for authoritative project existence.
4. Verify that the event refers to the expected project.
5. Continue initialization only through the authorized coordination path.

An event must not independently authorize lifecycle initialization.

A duplicate event must not cause duplicate lifecycle initialization.

WorkflowService initialization remains protected by its own operation identity and idempotency contract.

## 10. Recovery Contract

### 10.1 ProjectService Outcome Unknown

When project creation is `UNKNOWN`:

- Preserve the parent operation as unresolved.
- Inspect the original ProjectService operation.
- Query project existence where possible.
- Do not issue a new independent creation request.
- Do not initialize lifecycle until project existence is confirmed.

### 10.2 WorkflowService Outcome Unknown

When initialization is `UNKNOWN`:

- Preserve the original WorkflowService operation identifier.
- Inspect the original lifecycle operation.
- Query authoritative lifecycle state.
- Do not create a new lifecycle operation merely because the response was lost.
- Do not mark the parent operation `READY` until success is confirmed.

### 10.3 Project Exists but Workflow Is Not Initialized

When project existence is confirmed and WorkflowService explicitly reports `WORKFLOW_NOT_INITIALIZED`, the Orchestrator may resume the original authorized initialization process using the established operation and idempotency semantics.

It must not create another project.

### 10.4 Existing Initialization

When the lifecycle state is already initialized, the Orchestrator must reconcile the existing initialization operation and snapshot.

It must not overwrite the state or create a second initialization history record.

### 10.5 Unresolved Outcomes

If authoritative information remains unavailable or inconsistent:

- Preserve `RECOVERY_REQUIRED`.
- Deny ordinary project operations.
- Permit only appropriately authorized inspection and recovery.
- Do not convert uncertainty into failure or success.

## 11. Error and Result Semantics

The parent operation must distinguish:

- Confirmed successful submission.
- Known rejection before project creation.
- Known ProjectService failure.
- Confirmed project creation with initialization failure.
- Uncertain project creation.
- Uncertain lifecycle initialization.
- Confirmed successful initialization.
- Recovery-required conditions.

The parent result must not rewrite the underlying ProjectService or WorkflowService result.

A successful project creation followed by a lifecycle initialization failure is a partial multi-step outcome, not a successful operational project submission.

The public result must not claim that ordinary project operations are available in this situation.

## 12. Persistence and Transaction Boundaries

ProjectService persists its project record, creation idempotency information, and required Outbox intent within its own consistency boundary.

WorkflowService persists lifecycle state, policy assignment, initialization history, operation outcome, and required Outbox intent within its own consistency boundary.

Orchestrator preserves the parent coordination operation and its component operation references.

No global transaction is assumed.

The implementation must not introduce direct cross-component repository access or a shared database transaction spanning these components.

## 13. Authorization Context

The Orchestrator remains responsible for effective authorization.

WorkflowService receives `TrustedExecutionContext` through the existing trusted boundary.

ProjectService receives request metadata through its existing contract.

Neither a parent operation record nor an event grants authorization.

Recovery and continuation must be authorized through the established Orchestrator path.

## 14. Compatibility and Scope

This amendment:

- Does not change `ProjectService.create_project`.
- Does not change `WorkflowService.initialize_workflow`.
- Does not change the initial lifecycle state.
- Does not change WP-01 through WP-17.
- Does not change the project operational-status matrix.
- Does not introduce a new public Orchestrator operation.
- Does not introduce a new coordinator component.
- Does not introduce distributed transactions.
- Does not introduce automatic project deletion or compensation.

It clarifies the internal coordination and admission semantics of the existing project-submission operation.

## 15. Acceptance Criteria

The interface alignment is complete when:

- The existing public operation coordinates both component operations.
- Parent and component operation identities remain distinct and traceable.
- Initialization is requested only after project existence is confirmed.
- The admission gate requires both project existence and lifecycle initialization.
- Project selection cannot bypass the gate.
- Events trigger verification rather than authorize actions.
- Unknown outcomes are inspected before retry.
- Duplicate requests do not duplicate projects or lifecycle states.
- Component interfaces and ownership boundaries remain unchanged.
