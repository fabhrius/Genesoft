# WorkflowService — Simultaneous Condition Reconciliation Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-condition-reconciliation-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

---

## 1. Purpose

This amendment defines the public contract for reconciling simultaneous progress-blocking approval and blocker conditions.

It supplements the WorkflowService interface specification v0.3.

It does not replace the existing interface, alter the approved operational-status transition matrix, or reopen lifecycle decisions WP-01 through WP-17.

## 2. Contract principles

The reconciliation contract must preserve the following principles:

1. WorkflowService remains the sole authoritative owner of project lifecycle status.
2. ApprovalService remains authoritative for approval requests and decisions.
3. The originating component remains authoritative for the underlying business condition of a blocker.
4. Project-level blocker records remain owned by WorkflowService.
5. `WAITING_APPROVAL` and `BLOCKED` remain distinct operational statuses.
6. No direct ordinary transition between these statuses is introduced.
7. A composed reconciliation is one atomic lifecycle operation.
8. An intermediate `ACTIVE` state must never be committed, published, or exposed.
9. Events trigger reevaluation but do not establish the authoritative condition.
10. Orchestrator retains effective authorization authority.

## 3. New public operation

WorkflowService must expose the following operation:

```python
def reconcile_operational_status(
    request: LifecycleReconciliationRequest,
    context: TrustedExecutionContext
) -> LifecycleReconciliationResult:
    ...
```

The operation reevaluates the relevant approval and blocker conditions and determines whether the project's operational status must change.

The operation must not create, decide, cancel, or modify approval requests.

It must not create or resolve a blocker without sufficient authoritative evidence.

It must not perform ordinary task execution or workflow progression.

## 4. Request contract

```python
class LifecycleConditionType(Enum):
    APPROVAL = "APPROVAL"
    BLOCKER = "BLOCKER"


@dataclass(frozen=True)
class LifecycleReconciliationRequest:
    operation_id: str
    idempotency_key: str
    project_id: str
    expected_lifecycle_version: int
    triggering_condition: LifecycleConditionType
    triggering_reference: str
    correlation_id: str
```

### 4.1 Field semantics

- `operation_id`: unique identity of this reconciliation operation.
- `idempotency_key`: stable key used to prevent duplicate effective reconciliation.
- `project_id`: target project.
- `expected_lifecycle_version`: optimistic concurrency precondition.
- `triggering_condition`: identifies the condition that caused reevaluation to be requested.
- `triggering_reference`: reference to the relevant approval or blocker record.
- `correlation_id`: cross-component traceability identifier.

The triggering condition and reference are hints for locating the relevant condition. They are not authoritative evidence and do not authorize a transition.

The trusted actor, authorization decision, and execution identity must come from `TrustedExecutionContext`, not from request fields.

## 5. Result contracts

### 5.1 Reconciliation status

```python
class LifecycleReconciliationStatus(Enum):
    SUCCESS = "SUCCESS"
    NO_OP = "NO_OP"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

| Status | Meaning |
|---|---|
| `SUCCESS` | Reconciliation committed successfully. |
| `NO_OP` | Evaluation completed and no lifecycle status change was required. |
| `REJECTED` | Request or precondition was invalid, stale, or unauthorized. No reconciliation was applied. |
| `FAILED` | A known failure prevented successful commitment. |
| `UNKNOWN` | The commitment outcome cannot currently be established. |

A timeout or lost response must not automatically be represented as `FAILED`.

### 5.2 Reconciliation record reference

```python
@dataclass(frozen=True)
class LifecycleReconciliationReference:
    reconciliation_id: str
    operation_id: str
```

### 5.3 Reconciliation result

```python
@dataclass(frozen=True)
class LifecycleReconciliationResult:
    status: LifecycleReconciliationStatus
    project_id: str
    previous_status: OperationalStatus | None
    resulting_status: OperationalStatus | None
    previous_lifecycle_version: int | None
    resulting_lifecycle_version: int | None
    status_changed: bool
    logical_transition_path: tuple[OperationalStatus, ...]
    reconciliation_reference: LifecycleReconciliationReference | None
    error: PlatformError | None
```

### 5.4 Result invariants

1. `SUCCESS` must identify the committed resulting status and reconciliation record.
2. `NO_OP` must identify the authoritative status observed and must not claim that a transition occurred.
3. `REJECTED` must not claim that a reconciliation was applied.
4. `FAILED` must not fabricate a committed result.
5. `UNKNOWN` must preserve uncertainty. Optional status information is informational and must not be treated as proof of commitment.
6. `status_changed` is true only when a different final operational status was committed.
7. `logical_transition_path` describes the internal permitted path used for reconciliation. It is not a list of independently committed lifecycle transitions.
8. An empty logical path is used when no status change occurs.
9. `reconciliation_reference` is required for a successfully committed effective reconciliation.
10. A no-op may include a reconciliation reference if an audit record was committed for the evaluation.

## 6. Reconciliation decision rules

WorkflowService must evaluate current authoritative conditions, not infer their current state from the triggering event.

### 6.1 Existing status is `WAITING_APPROVAL`

- If one or more required approvals remain pending and blocking, retain `WAITING_APPROVAL`.
- If no required pending approval remains but one or more verified progression-blocking blockers remain, reconcile to `BLOCKED`.
- If neither condition remains active, reevaluate all other lifecycle invariants before considering `ACTIVE`.

The logical path for the second case is:

```text
WAITING_APPROVAL → ACTIVE → BLOCKED
```

The intermediate `ACTIVE` is never persisted or exposed.

### 6.2 Existing status is `BLOCKED`

- If one or more verified progression-blocking blockers remain, retain `BLOCKED`.
- If no progression-blocking blocker remains but one or more required approvals remain pending and blocking, reconcile to `WAITING_APPROVAL`.
- If neither condition remains active, reevaluate all other lifecycle invariants before considering `ACTIVE`.

The logical path for the second case is:

```text
BLOCKED → ACTIVE → WAITING_APPROVAL
```

The intermediate `ACTIVE` is never persisted or exposed.

### 6.3 Existing status is `ACTIVE`

If a reconciliation is requested while the project is `ACTIVE`, WorkflowService must verify the triggering condition through its authoritative source.

- A verified approval condition that blocks progression may establish `WAITING_APPROVAL`.
- A verified blocker condition that prevents progression may establish `BLOCKED`.
- If the triggering condition is no longer active, WorkflowService must reevaluate the complete condition set and return `NO_OP` or apply the safe final result supported by current evidence.

If both condition types are active, concurrent requests are serialized through lifecycle-version concurrency control. The first successful reconciliation establishes the blocking status corresponding to its verified triggering condition. Subsequent reconciliation preserves that status while the corresponding condition remains active.

This rule does not make event arrival order authoritative. The triggering condition must still be independently verified.

### 6.4 Other statuses

The operation must not move a project from `PAUSED`, `COMPLETED`, or `CANCELLED` to an ordinary operational status.

It must return a typed rejection or no-op as defined by the applicable request semantics. It must not bypass terminal-state or pause protections.

## 7. Reconciliation audit contract

A successful effective reconciliation must persist an immutable record containing at least:

```python
@dataclass(frozen=True)
class LifecycleReconciliationRecord:
    reconciliation_id: str
    operation_id: str
    project_id: str
    previous_status: OperationalStatus
    resulting_status: OperationalStatus
    previous_lifecycle_version: int
    resulting_lifecycle_version: int
    logical_transition_path: tuple[OperationalStatus, ...]
    approval_evidence_references: tuple[str, ...]
    blocker_evidence_references: tuple[str, ...]
    policy_reference: LifecyclePolicyReference
    actor_reference: str
    authorization_decision_id: str
    correlation_id: str
    created_at: datetime
```

The implementation may use richer typed evidence references, provided the information and traceability requirements are preserved.

The record must not store secret values or sensitive credentials.

A reconciliation that does not change status may still create an audit record when required to establish that an evaluation was completed.

## 8. Atomicity and persistence

A successful effective reconciliation must commit the following within one `WorkflowUnitOfWork` boundary:

- Final operational status.
- Lifecycle version update.
- Reconciliation record.
- Applicable lifecycle history record.
- Operation outcome.
- Idempotency information.
- Outbox publication intent.

No intermediate `ACTIVE` lifecycle state or status-change event may be persisted.

The reconciliation record must capture the logical path for audit without creating independently committed intermediate lifecycle transitions.

If the transaction fails before commitment, the previous authoritative lifecycle state remains in effect.

If the commitment outcome is unknown, the operation must be recoverable through its stable operation identity. Blind retries are prohibited.

## 9. Event integration

The operation must use the existing shared EventPublisher and Transactional Outbox.

When the operational status changes, the Outbox may contain one `ProjectOperationalStatusChanged` event describing only:

- Previous confirmed status.
- Final confirmed status.
- Resulting lifecycle version.
- Reconciliation reference.
- Correlation identifier.

The event must never describe the internal `ACTIVE` step as a committed state.

A `LifecycleConditionsReconciled` event may be published to communicate a completed evaluation, including a no-op, if the platform event catalogue requires it.

Event publication must follow the existing at-least-once delivery and idempotent-consumer rules.

No separate event infrastructure is introduced.

## 10. Idempotency and concurrency

1. Repeated requests with the same idempotency key and equivalent operation identity must not apply duplicate lifecycle changes.
2. Reuse of an idempotency key with conflicting request data must be rejected.
3. The expected lifecycle version must be checked before commitment.
4. A stale version must not overwrite a newer lifecycle state.
5. Concurrent reconciliation requests must serialize through the established optimistic concurrency and persistence mechanisms.
6. If a relevant source changes during evaluation, WorkflowService must reject or safely reevaluate using a new controlled operation.
7. A successful no-op must not emit a false status-change event.
8. Unknown outcomes must be inspected before any retry.

## 11. Evidence and unavailable dependencies

WorkflowService must obtain approval information through `ApprovalLifecycleQueryPort` and blocker evidence through the established trusted blocker integration contracts.

The implementation must not access another component's database directly.

If an authoritative source is unavailable, inconsistent, or cannot establish the current condition:

- The operation must not infer that the condition is resolved.
- The previous confirmed lifecycle status remains authoritative.
- The result must accurately represent rejection, known failure, or uncertainty.
- Recovery must be explicit and idempotent.

No global transaction across independent component databases is implied.

## 12. Authorization

Orchestrator remains the effective authorization authority.

The reconciliation operation must receive a trusted execution context and verify the applicable authorization decision.

An event, agent recommendation, approval reference, or blocker reference is not an authorization capability.

WorkflowService must not construct trusted context from untrusted request data.

## 13. Compatibility

This amendment supplements WorkflowService interface v0.3.

It does not:

- Change the operational-status transition matrix.
- Introduce a combined status.
- Change approval ownership.
- Change underlying blocker ownership.
- Permit direct database access across components.
- Permit intermediate `ACTIVE` publication.
- Reopen WP-01 through WP-17.

## 14. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines the public contract for atomic reconciliation of simultaneous approval and blocker conditions. |