# WorkflowService — Blocker Registration and Resolution Integration Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-blocker-integration-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

## 1. Purpose

This amendment defines the contracts through which authoritative platform components provide blocker evidence and resolution information to WorkflowService.

It resolves implementation clarification 29.4.

The amendment supplements the existing WorkflowService interface without replacing existing blocker, lifecycle, evidence, authorization, or persistence contracts.

## 2. Existing Contracts Reused

The implementation must reuse:

- `LifecycleBlockerRecord`
- `LifecycleBlockerStatus`
- `LifecycleEvidenceReference`
- `LifecycleEvidenceSnapshot`
- `TrustedExecutionContext`
- `LifecycleOperationState`
- `WorkflowUnitOfWork`
- Existing EventPublisher and Transactional Outbox contracts.
- Existing lifecycle status reconciliation and evidence consistency contracts.

It must not introduce a second project lifecycle state model or a separate event infrastructure.

## 3. SourceConditionReference

Identifies one logical condition owned by an authoritative source component.

```python
@dataclass(frozen=True)
class SourceConditionReference:
    source_component: str
    source_object_id: str
    source_condition_type: str
    source_condition_id: str
```

Invariants:

1. All fields are required and non-empty.
2. `source_component` identifies a registered authoritative platform component.
3. `source_object_id` identifies an object owned by that component.
4. `source_condition_type` belongs to the source component's supported condition catalogue.
5. `source_condition_id` identifies one stable logical condition.
6. The reference does not grant authorization.
7. The reference does not establish the current condition status.
8. The reference must not expose physical persistence identifiers or internal database structures.

## 4. BlockerSourceConditionStatus

```python
class BlockerSourceConditionStatus(str, Enum):
    ACTIVE = "ACTIVE"
    RESOLVED = "RESOLVED"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `ACTIVE`: The source confirms that the condition currently exists and remains active.
- `RESOLVED`: The source confirms that the same logical condition has been resolved.
- `NOT_FOUND`: The source confirms that the referenced condition does not exist.
- `UNAVAILABLE`: The source cannot currently be queried.
- `INCONSISTENT`: The source returns information that cannot be reconciled with the requested identity or known references.
- `UNKNOWN`: The source outcome cannot be established.

`NOT_FOUND` must not be interpreted as `RESOLVED` unless the source-specific contract explicitly establishes that semantic equivalence for the relevant condition type.

## 5. BlockerSourceVerificationRequest

```python
@dataclass(frozen=True)
class BlockerSourceVerificationRequest:
    project_id: str
    source_condition: SourceConditionReference
    expected_source_version: str | None
    expected_evidence_reference: str | None
    correlation_id: str
```

Invariants:

1. `project_id` and all source-condition identifiers are required.
2. `expected_source_version` identifies the source revision when one is known.
3. `expected_evidence_reference` identifies previously observed evidence when applicable.
4. `correlation_id` must be propagated.
5. The request does not contain an asserted condition status.
6. The request does not grant authorization.
7. The request cannot instruct the source component to modify its business state.

## 6. BlockerSourceVerificationResult

```python
@dataclass(frozen=True)
class BlockerSourceVerificationResult:
    status: BlockerSourceConditionStatus
    source_condition: SourceConditionReference
    project_id: str
    source_version: str | None
    evidence_reference: LifecycleEvidenceReference | None
    observed_at: datetime
    error: PlatformError | None
```

Invariants:

1. The result identifies the condition and project actually verified.
2. `observed_at` must be timezone-aware UTC.
3. `source_version` identifies the source revision when available.
4. `evidence_reference` must identify evidence owned by the originating component.
5. `ACTIVE` requires sufficient evidence of an active condition.
6. `RESOLVED` requires sufficient evidence of resolution of the same logical condition.
7. `NOT_FOUND`, `UNAVAILABLE`, `INCONSISTENT`, and `UNKNOWN` must not be converted to `RESOLVED`.
8. A source result must not claim a project lifecycle consequence.
9. An unsuccessful result must not be treated as a successful verification.

## 7. BlockerSourceVerificationPort

WorkflowService uses source-specific adapters behind this narrow abstraction.

```python
class BlockerSourceVerificationPort(Protocol):

    def verify_condition(
        self,
        request: BlockerSourceVerificationRequest,
    ) -> BlockerSourceVerificationResult:
        ...
```

The port is an internal abstraction.

Its implementations must route to the authoritative source-specific contract.

The port must not:

- Access another component's database directly.
- Modify source-owned state.
- Infer resolution from missing data without an approved source-specific rule.
- Convert an unavailable result into a successful result.
- Perform project lifecycle transitions.

A source component that cannot provide the required verification capability cannot be used as an authoritative source for automatic blocker registration or resolution.

## 8. BlockerIntegrationEvent

Represents a notification that a source condition may have changed.

```python
@dataclass(frozen=True)
class BlockerIntegrationEvent:
    event_id: str
    project_id: str
    source_condition: SourceConditionReference
    source_version: str | None
    correlation_id: str
    causation_id: str | None
    occurred_at: datetime
```

Invariants:

1. `event_id` identifies the persisted event.
2. `project_id` identifies the affected project.
3. `source_condition` identifies the logical source condition.
4. `source_version` identifies the relevant source revision when available.
5. `correlation_id` is required.
6. `causation_id` is optional.
7. `occurred_at` must be timezone-aware UTC.
8. The event does not assert an authoritative current condition status.
9. The event does not grant authorization.
10. The event must be validated against the registered source component and event contract.

The event consumer must query the authoritative source before changing blocker state.

## 9. BlockerIntegrationOperationMetadata

```python
@dataclass(frozen=True)
class BlockerIntegrationOperationMetadata:
    operation_id: str
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
    expected_workflow_version: int
```

Invariants:

1. All required identifiers must be non-empty.
2. `expected_workflow_version` must be positive.
3. The idempotency key identifies one logical operation.
4. Reuse of an idempotency key with incompatible content must be rejected.
5. Metadata does not grant authorization.
6. Lifecycle concurrency must be checked before effective mutation.

## 10. ProjectBlockerClassification

```python
class ProjectBlockerClassification(str, Enum):
    PROJECT_BLOCKING = "PROJECT_BLOCKING"
    NON_BLOCKING = "NON_BLOCKING"
    REQUIRES_REVIEW = "REQUIRES_REVIEW"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `PROJECT_BLOCKING`: The verified source condition prevents ordinary project progression under the assigned policy.
- `NON_BLOCKING`: The verified source condition does not prevent ordinary project progression.
- `REQUIRES_REVIEW`: The available policy and evidence require an explicit authorized decision.
- `UNKNOWN`: The classification cannot be established.

An agent report cannot produce an authoritative `PROJECT_BLOCKING` result.

## 11. BlockerClassificationRequest

```python
@dataclass(frozen=True)
class BlockerClassificationRequest:
    project_id: str
    source_condition: SourceConditionReference
    verification: BlockerSourceVerificationResult
    workflow_state: WorkflowStateSnapshot
    policy_reference: LifecyclePolicyReference
```

The request must contain an authoritative successful source verification.

The policy reference must match the project's assigned policy.

The workflow state must identify the lifecycle version used for classification.

## 12. BlockerClassificationResult

```python
@dataclass(frozen=True)
class BlockerClassificationResult:
    classification: ProjectBlockerClassification
    reason_code: str
    policy_reference: LifecyclePolicyReference
    evaluated_lifecycle_version: int
    evaluated_at: datetime
```

Invariants:

1. `reason_code` must be stable and machine-readable.
2. The result identifies the exact policy reference.
3. `evaluated_lifecycle_version` must be positive.
4. `evaluated_at` must be timezone-aware UTC.
5. `UNKNOWN` and `REQUIRES_REVIEW` must not be treated as project-blocking authorization.
6. The classification result does not apply a lifecycle transition.
7. The classification is valid only for the evidence and lifecycle version evaluated.

## 13. BlockerRegistrationRequest

```python
@dataclass(frozen=True)
class BlockerRegistrationRequest:
    project_id: str
    source_condition: SourceConditionReference
    category: str
    description: str
    verification: BlockerSourceVerificationResult
    classification: BlockerClassificationResult
    expected_workflow_version: int
    reason: str
```

Invariants:

1. The source verification must be `ACTIVE`.
2. The classification must be `PROJECT_BLOCKING`.
3. The source condition and project identities must match the verification result.
4. The classification policy and lifecycle version must match the current project state.
5. `category`, `description`, and `reason` must be non-empty.
6. The evidence reference must be preserved.
7. The request must not assert a different source condition status.
8. The request does not supply an actor identity or authorization decision.

## 14. BlockerResolutionRequest

```python
@dataclass(frozen=True)
class BlockerResolutionRequest:
    project_id: str
    blocker_id: str
    source_condition: SourceConditionReference
    verification: BlockerSourceVerificationResult
    expected_workflow_version: int
    reason: str
```

Invariants:

1. `blocker_id` must identify an existing project-level blocker.
2. The source condition must match the blocker record.
3. The verification status must be `RESOLVED`.
4. The resolution evidence must identify the authoritative source.
5. `expected_workflow_version` must be positive.
6. The reason must be non-empty.
7. A resolution request cannot modify source-owned business state.
8. The request does not supply an actor identity or authorization decision.

## 15. BlockerIntegrationOperationStatus

```python
class BlockerIntegrationOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `SUCCESS`: The requested local blocker operation and its required lifecycle consequences were confirmed persisted.
- `REJECTED`: The request violates a contract, policy, lifecycle condition, or authorization requirement.
- `FAILED`: A known technical failure prevented successful completion.
- `UNKNOWN`: The final outcome cannot be established.

## 16. BlockerIntegrationOperationResult

```python
@dataclass(frozen=True)
class BlockerIntegrationOperationResult:
    status: BlockerIntegrationOperationStatus
    operation_id: str
    blocker: LifecycleBlockerRecord | None
    workflow_state: WorkflowStateSnapshot | None
    error: PlatformError | None
```

Invariants:

1. `operation_id` is stable.
2. `SUCCESS` requires confirmed persisted blocker and lifecycle outcomes.
3. `REJECTED` and `FAILED` must not claim an effective mutation.
4. `UNKNOWN` preserves the possibility that the local transaction committed.
5. A partial or uncertain result must not be interpreted as successful resolution.
6. The result must preserve correlation and operation identity through the associated operation record.

## 17. Internal BlockerIntegrationService

```python
class BlockerIntegrationService(Protocol):

    def process_source_notification(
        self,
        event: BlockerIntegrationEvent,
        metadata: BlockerIntegrationOperationMetadata,
    ) -> BlockerIntegrationOperationResult:
        ...

    def register_blocker(
        self,
        request: BlockerRegistrationRequest,
        metadata: BlockerIntegrationOperationMetadata,
    ) -> BlockerIntegrationOperationResult:
        ...

    def resolve_blocker(
        self,
        request: BlockerResolutionRequest,
        metadata: BlockerIntegrationOperationMetadata,
    ) -> BlockerIntegrationOperationResult:
        ...
```

Responsibilities:

- Validate source and event identity.
- Query authoritative source information.
- Apply source-specific evidence consistency requirements.
- Evaluate project-level blocker classification.
- Detect existing source-condition associations.
- Coordinate blocker registration or resolution.
- Request lifecycle reconciliation.
- Preserve operation identity, idempotency, and recovery information.

The service must not replace the existing WorkflowService public facade or duplicate lifecycle transition policy.

The exact placement of these methods behind the existing application facade is an internal implementation decision.

## 18. Source-Specific Adapter Contracts

Each supported source component must provide an adapter implementing the verification abstraction.

### 18.1 TaskService Adapter

The adapter must:

- Query the authoritative task snapshot.
- Verify task and project identity.
- Verify the current task status.
- Verify active task blocker identity where applicable.
- Preserve the task version.
- Establish resolution only when TaskService confirms that the corresponding condition is no longer active.

A task in `BLOCKED` is not by itself sufficient evidence that the project must be `BLOCKED`.

### 18.2 ExecutionController Adapter

The adapter must:

- Query the authoritative execution state.
- Verify execution and project identity.
- Preserve the execution version or relevant state revision.
- Distinguish active execution, confirmed termination, failure, timeout, and unknown outcomes.
- Never interpret `TIMED_OUT` or `UNKNOWN` as confirmed termination.

### 18.3 Future Source Adapters

Additional source adapters must:

- Identify their authoritative source component.
- Define stable source condition identities.
- Provide current-state verification.
- Provide resolution evidence.
- Define version and consistency semantics.
- Define supported condition types.
- Pass source contract tests before activation.

## 19. Public WorkflowService Integration Boundary

The public WorkflowService interface remains the authoritative entry point for lifecycle operations.

Blocker integration operations must be exposed only through the authorized platform application path.

The public boundary must:

- Require trusted execution context for state-changing operations.
- Preserve operation metadata and idempotency.
- Validate project scope.
- Enforce lifecycle concurrency.
- Preserve the existing status transition matrix.
- Record blocker and lifecycle changes atomically.
- Return typed operation outcomes.

Internal source adapters must not be exposed directly to agents or arbitrary platform callers.

## 20. Persistence and Transaction Semantics

The existing `WorkflowUnitOfWork` must include, as applicable:

- Lifecycle state repository.
- Lifecycle history repository.
- Lifecycle operation repository.
- Lifecycle blocker repository.
- Evidence metadata repository.
- Transactional Outbox.

An effective blocker operation must commit its local changes atomically.

No cross-component transaction is assumed.

An uncertain commit must be reconciled through the existing operation recovery contract.

## 21. Error Contracts

The implementation must preserve stable distinctions for at least:

- `BLOCKER_NOT_FOUND`
- `BLOCKER_SOURCE_NOT_REGISTERED`
- `BLOCKER_SOURCE_UNAVAILABLE`
- `BLOCKER_SOURCE_INCONSISTENT`
- `BLOCKER_SOURCE_UNKNOWN`
- `BLOCKER_EVIDENCE_INVALID`
- `BLOCKER_SOURCE_VERSION_MISMATCH`
- `BLOCKER_NOT_PROJECT_BLOCKING`
- `BLOCKER_REQUIRES_REVIEW`
- `BLOCKER_ALREADY_ACTIVE`
- `BLOCKER_STILL_ACTIVE`
- `BLOCKER_RESOLUTION_NOT_CONFIRMED`
- `BLOCKER_SOURCE_CONDITION_MISMATCH`
- `WORKFLOW_VERSION_MISMATCH`
- `OPERATION_OUTCOME_UNKNOWN`
- `DEPENDENCY_UNAVAILABLE`

These supplement the existing WorkflowService error model.

Existing error codes must not be silently redefined.

## 22. Authorization and Trust

1. Source identity is established through trusted platform integration context.
2. Source references do not grant authorization.
3. An event does not grant authorization.
4. Agent-provided blocker assertions are not authoritative.
5. State-changing operations require the existing trusted execution context.
6. Orchestrator remains the effective authorization authority.
7. Emergency Stop and platform operational restrictions remain applicable.
8. Source adapters must not expose direct persistence access.
9. No secret values may appear in requests, results, or evidence references.

## 23. Resolution of Base-Interface Clarification 29.4

This amendment defines:

1. Stable source-condition identity.
2. Event notification semantics.
3. Authoritative source verification.
4. Typed verification outcomes.
5. Project-level blocker classification.
6. Registration and resolution request contracts.
7. Source-specific adapter boundaries.
8. Idempotency and lifecycle concurrency.
9. Local transaction requirements.
10. Recovery and uncertainty semantics.
11. Authorization and trust boundaries.

The existing `LifecycleBlockerRecord` remains the authoritative project-level blocker record.

## 24. Compatibility

This amendment supplements `workflow-service-interface.md` v0.3.

It does not replace the existing public WorkflowService interface, alter WP-01 through WP-17, or change the approved status transition matrix.

It must be interpreted together with the approved condition-reconciliation and evidence-consistency amendments.

## 25. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines blocker source verification, notification, classification, registration, resolution, and source adapter contracts. |