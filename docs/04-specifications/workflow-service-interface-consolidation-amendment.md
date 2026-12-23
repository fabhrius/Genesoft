# WorkflowService — Interface Consolidation Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-interface-consolidation-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

---

## 1. Purpose

This amendment consolidates the approved interface decisions and subsequent implementation clarifications for WorkflowService.

Its purpose is to ensure that the consolidated interface specification, its approved amendments, the architectural design, and the implementation contracts describe one consistent set of requirements.

This amendment:

- Corrects the operational-status transition matrix.
- Incorporates the approved lifecycle condition reconciliation operation into the public WorkflowService interface.
- Establishes the status of implementation clarifications 29.1 through 29.10.
- Clarifies the precedence and interpretation of the approved amendments.
- Updates the implementation-readiness criteria.

It does not replace the base interface specification, modify lifecycle decisions WP-01 through WP-17, or introduce new lifecycle behavior.

## 2. Document authority and precedence

The WorkflowService documentation set contains a consolidated interface specification and multiple amendments produced as implementation details were resolved.

The following interpretation rules apply:

1. The base interface specification defines the consolidated baseline.
2. An approved amendment supplements or explicitly changes the baseline within its declared scope.
3. Where an approved amendment explicitly resolves or refines a requirement from the base specification, the approved amendment takes precedence for that requirement.
4. Amendments must be interpreted together with the base specification and other applicable approved amendments.
5. A historical statement describing a decision as pending must not override a subsequently approved resolution.
6. No implementation may choose between contradictory statements without applying these precedence rules.
7. A proposed or draft document does not override an approved contract.

This amendment is an additional consolidation record. It does not silently rewrite the historical contents of the base specification or previous amendments.

## 3. Correction of the operational-status transition matrix

Section 6.2 of `workflow-service-interface.md` v0.3 contains an inconsistency.

Its matrix lists `BLOCKED` as a permitted direct target from `WAITING_APPROVAL`, while the accompanying text prohibits direct transitions between `WAITING_APPROVAL` and `BLOCKED`.

The approved lifecycle decisions and the approved simultaneous-condition reconciliation amendment explicitly prohibit such direct transitions.

The corrected ordinary transition matrix is:

| Current status | Permitted target statuses |
|---|---|
| ACTIVE | WAITING_APPROVAL, BLOCKED, PAUSED, COMPLETED, CANCELLED |
| WAITING_APPROVAL | ACTIVE, PAUSED, CANCELLED |
| BLOCKED | ACTIVE, PAUSED, CANCELLED |
| PAUSED | ACTIVE, CANCELLED |
| COMPLETED | None |
| CANCELLED | None |

The following rules apply:

1. Ordinary direct transition from `WAITING_APPROVAL` to `BLOCKED` is prohibited.
2. Ordinary direct transition from `BLOCKED` to `WAITING_APPROVAL` is prohibited.
3. The matrix defines permitted ordinary transition candidates, not automatic authorization.
4. Every transition must satisfy lifecycle invariants, evidence requirements, and trusted authorization requirements.
5. The approved condition-reconciliation operation may compose permitted transitions internally, but it does not introduce a new ordinary transition.

### 3.1 Atomic composed reconciliation

The approved reconciliation mechanism is defined by:

`docs/03-architecture/workflow-service-condition-reconciliation-design.md` v0.2

`docs/04-specifications/workflow-service-condition-reconciliation-interface-amendment.md` v0.2

When the project is in `WAITING_APPROVAL` and its blocking approvals have resolved while a verified progression-blocking blocker remains, reconciliation may use the logical path:

`WAITING_APPROVAL → ACTIVE → BLOCKED`

Conversely, when the project is `BLOCKED`, all progression-blocking blockers have resolved, and a required approval remains pending:

`BLOCKED → ACTIVE → WAITING_APPROVAL`

These are internal logical paths within one atomic lifecycle operation.

The intermediate `ACTIVE` state:

- Must never be committed.
- Must never be exposed through lifecycle queries.
- Must never be published as a status-change event.
- Must never enable ordinary project work.
- Must not create an independent lifecycle history transition.

The final state, lifecycle version, reconciliation audit record, operation outcome, history, and applicable Outbox intent must be committed atomically within WorkflowService's transaction boundary.

The reconciliation rules and concurrent initial-condition handling remain those established by the approved reconciliation design and interface amendment.

## 4. Public WorkflowService interface extension

The approved reconciliation interface amendment defines a public operation that is missing from Section 20 of the base interface specification.

The public `WorkflowService` protocol must include:

```python
def reconcile_operational_status(
    request: LifecycleReconciliationRequest,
    context: TrustedExecutionContext
) -> LifecycleReconciliationResult:
    ...
```

This operation must be added to the public interface alongside the existing lifecycle operations.

Its request, result, authorization, idempotency, evidence verification, event integration, audit, and recovery semantics are defined by:

`docs/04-specifications/workflow-service-condition-reconciliation-interface-amendment.md` v0.2

The operation must not:

- Create, decide, cancel, or modify ApprovalService requests.
- Modify source-owned business conditions.
- Treat an event or agent report as authoritative evidence.
- Perform task execution or logical workflow progression.
- Bypass Orchestrator authorization.
- Introduce direct transitions prohibited by the operational-status matrix.

The reconciliation operation must use the existing WorkflowService persistence and transaction architecture, including `WorkflowUnitOfWork`.

No separate reconciliation database, event infrastructure, or lifecycle authority may be introduced.

## 5. Status of implementation clarifications 29.1–29.10

Section 29 of the base interface specification originally identified ten implementation clarification areas.

All ten areas now have approved supporting documents.

The following table establishes their current status.

| Clarification | Subject | Approved resolution |
|---|---|---|
| 29.1 | Simultaneous approval and blocker conditions | `workflow-service-condition-reconciliation-design.md` v0.2 and its interface and test amendments |
| 29.2 | Cross-component evidence consistency | `workflow-service-evidence-consistency-design.md` v0.1 and its interface and test amendments |
| 29.3 | Conditional prerequisite configuration | `workflow-service-conditional-prerequisite-configuration-design.md` v0.1 and its interface and test amendments |
| 29.4 | Blocker registration and resolution integration | `workflow-service-blocker-integration-design.md` v0.1 and its interface and test amendments |
| 29.5 | Approval and blocker reconciliation | Included in the approved condition-reconciliation design and interface amendment |
| 29.6 | Policy migration compatibility | `workflow-service-policy-migration-compatibility-design.md` v0.1 and its interface and test amendments |
| 29.7 | Lifecycle initialization coordination | `workflow-service-lifecycle-initialization-coordination-design.md` v0.1 and its interface and test amendments |
| 29.8 | History retention | `workflow-service-history-retention-design.md` v0.1 and its interface and test amendments |
| 29.9 | Unit of Work implementation | `workflow-service-unit-of-work-implementation-design.md` v0.1 and its interface and test amendments |
| 29.10 | Operation outcome serialization | `workflow-service-operation-outcome-serialization-design.md` v0.1 and its interface and test amendments |

The implementation must use the exact contracts and constraints established by these approved documents.

### 5.1 Resolved does not mean implemented

The status of these clarifications is **architecturally and contractually resolved**.

This does not mean that:

- The corresponding Python components have been implemented.
- Persistence adapters have been completed.
- Database migrations have been executed.
- Tests have been implemented or executed.
- Runtime behavior has been verified.

Those activities belong to the implementation and validation stages.

## 6. Relationship with the architectural design amendment

`docs/03-architecture/workflow-service-design-amendment.md` v0.2 identifies ten implementation clarification areas in its Section 8.

Those areas have subsequently been resolved through the approved documents listed in Section 5.

Consequently:

1. Section 8 of the architectural amendment remains a historical record of the clarification work that was required at that time.
2. Its statements describing those matters as unresolved must not be interpreted as current open decisions.
3. The approved resolution documents take precedence for their respective subjects.
4. The architectural responsibility boundaries and lifecycle decisions in the design amendment remain applicable.
5. This interface consolidation does not change the architectural ownership of WorkflowService, WorkflowCoordinator, Orchestrator, or any other component.

No new architectural authority or duplicate responsibility is introduced by this consolidation.

## 7. Implementation-readiness criteria

The documentation readiness review must verify the following before WorkflowService implementation begins.

### 7.1 WorkflowService documentation alignment

The following documents must be mutually consistent:

- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/workflow-service-design-amendment.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/05-quality/workflow-service-test-strategy.md`
- All approved WorkflowService clarification and implementation amendments.

The corrected transition matrix and public reconciliation operation must be reflected in the implementation baseline.

### 7.2 Dependency contract readiness

The public contracts consumed by WorkflowService must be approved and sufficiently precise to implement the required adapters.

At minimum, this includes:

- ProjectService.
- TaskService.
- ApprovalService.
- ArtifactRepository.
- Configuration Management.
- Event Infrastructure.
- Orchestrator.
- WorkflowCoordinator.

For each dependency, the implementation baseline must identify:

1. The authoritative public operation or read contract being consumed.
2. The request and result types.
3. The identity and version information required.
4. The possible unavailable, inconsistent, failed, and unknown outcomes.
5. The applicable idempotency and recovery guarantees.
6. The ownership boundary and prohibition of direct database access.

A component name or a high-level description alone is not sufficient to establish an implementable dependency contract.

In particular, the current `artifact-repository-interface.md` v0.1 is marked `Initial proposal`. Its approval status and final compatibility with WorkflowService's artifact and version queries must be resolved before treating that interface as an approved implementation dependency.

### 7.3 Persistence and transaction readiness

The implementation must preserve the approved semantics for:

- WorkflowUnitOfWork.
- Shared transaction participation by WorkflowService repositories.
- Lifecycle state and version updates.
- Immutable lifecycle history.
- Operation records and typed outcomes.
- Policy assignment.
- Evidence snapshot metadata.
- Project-level blocker records.
- Transactional Outbox intent.
- Idempotency and optimistic concurrency.
- Unknown commit outcomes and recovery.

No global transaction across independent components may be assumed.

### 7.4 Evidence and lifecycle decision readiness

The implementation must use:

- Exact policy references and versions.
- Effective conditional prerequisite configuration snapshots.
- Explicit evidence consistency requirements.
- Authoritative source verification.
- Exact artifact and approval version references.
- Verified blocker source conditions.
- Final evidence verification before effective lifecycle commitment.
- Explicit preservation of unavailable, inconsistent, stale, and unknown information.

A previously successful evaluation must not be treated as permanent authorization for a later transition.

### 7.5 Test strategy readiness

The test strategy must be aligned with:

- WP-01 through WP-17.
- The corrected operational-status transition matrix.
- Atomic simultaneous-condition reconciliation.
- Evidence consistency and freshness.
- Conditional prerequisite configuration.
- Blocker source integration.
- Policy migration compatibility.
- Lifecycle initialization and recovery.
- History retention.
- Unit of Work atomicity.
- Typed operation outcome serialization.

The strategy must distinguish planned tests from tests actually implemented and executed.

### 7.6 Readiness decision

WorkflowService is ready to enter implementation only when:

1. Its consolidated interface and applicable amendments are approved and mutually consistent.
2. Its architecture and test strategy are aligned with those contracts.
3. Required dependency interfaces are approved and implementable.
4. Persistence, transaction, event, idempotency, and recovery boundaries are sufficiently specified.
5. No unresolved architectural responsibility conflict prevents implementation.

Minor implementation choices may remain open when they can be made without changing approved public contracts, business rules, ownership boundaries, or recovery guarantees.

## 8. Compatibility and scope

This amendment:

- Does not change WP-01 through WP-17.
- Does not change the lifecycle phase model.
- Does not change the approved operational-status transition matrix except to correct its inconsistent representation in the base interface.
- Does not introduce new lifecycle statuses.
- Does not change the ownership of approval decisions, task state, artifact versions, or source-owned blocker conditions.
- Does not transfer authorization authority from Orchestrator.
- Does not introduce distributed transactions.
- Does not claim that implementation or testing has already occurred.

The base interface specification remains version 0.3. This document supplements it and establishes the corrections and consolidation rules stated above.

## 9. Conclusion

The WorkflowService interface and its approved amendments now define the complete set of resolved lifecycle and implementation clarification decisions.

The implementation baseline must be interpreted as one coherent contract set, rather than as independent documents whose historical statements may conflict.

The central responsibility boundary remains:

**WorkflowCoordinator coordinates logical workflow progression. WorkflowService owns and applies project lifecycle state. Orchestrator authorizes and controls the operation.**

Implementation may proceed once the readiness criteria in Section 7 have been satisfied.

## 10. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Consolidates approved WorkflowService interface amendments, corrects the operational-status transition matrix, adds the public reconciliation operation, and establishes implementation-readiness criteria. |