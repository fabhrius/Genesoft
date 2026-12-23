# WorkflowService — Approval Lifecycle Query Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-approval-lifecycle-query-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

---

## 1. Purpose

This amendment defines the typed read-only integration contract between WorkflowService and ApprovalService.

Its purpose is to ensure that WorkflowService can reliably evaluate approval-related lifecycle prerequisites without:

- Accessing ApprovalService persistence directly.
- Duplicating approval ownership.
- Making or modifying approval decisions.
- Treating missing or unavailable information as a positive approval result.
- Applying approval decisions to artifact versions other than the exact version reviewed.

This amendment supplements the existing WorkflowService interface specification.

It does not change approved lifecycle policies or operational-status transition rules.

## 2. Ownership boundaries

The following responsibilities remain unchanged.

### ApprovalService

ApprovalService remains authoritative for:

- Approval request identity.
- Approval status.
- Human decision.
- Exact artifact version under review.
- Approval history.
- Approval version and concurrency state.

### WorkflowService

WorkflowService remains responsible for:

- Determining whether an approval is required by the applicable lifecycle policy.
- Determining whether an approval blocks a lifecycle transition.
- Verifying the approval information received from ApprovalService.
- Recording the evidence used for lifecycle evaluation.
- Applying the resulting lifecycle rules.

WorkflowService must not create, decide, reopen, or modify approval requests.

## 3. Query result contract

The integration must distinguish successful retrieval from missing, unavailable, and inconsistent information.

```python
class ApprovalLifecycleQueryStatus(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
```

The immutable query result is:

```python
@dataclass(frozen=True)
class ApprovalLifecycleSnapshot:
    approval_id: str
    project_id: str
    artifact_id: str
    artifact_version: str
    status: ApprovalStatus
    approval_version: int


@dataclass(frozen=True)
class ApprovalLifecycleQueryResult:
    status: ApprovalLifecycleQueryStatus
    approval: ApprovalLifecycleSnapshot | None
    error: PlatformError | None
```

The `ApprovalStatus` type must reuse the authoritative enumeration defined by ApprovalService:

- `PENDING`
- `APPROVED`
- `REJECTED`
- `CHANGES_REQUESTED`

It must not introduce an independent approval-status enumeration.

### 3.1 Result invariants

For `FOUND`:

- `approval` must be present.
- `error` must be `None`.
- The snapshot must contain a valid approval identity.
- The approval version must be positive.

For `NOT_FOUND`:

- `approval` must be `None`.
- `error` must be `None`.

For `UNAVAILABLE`:

- `approval` must be `None`.
- `error` must contain a structured platform error.

For `INCONSISTENT`:

- `approval` must be `None`.
- `error` must contain a structured platform error describing the inconsistency.

The implementation must reject contradictory result combinations.

## 4. Public query port

The internal WorkflowService dependency is:

```python
class ApprovalLifecycleQueryPort(Protocol):

    def get_approval(
        self,
        approval_id: str
    ) -> ApprovalLifecycleQueryResult:
        ...
```

The adapter must obtain information through the public ApprovalService query contract.

It must not access ApprovalRepository or ApprovalService persistence directly.

The adapter may translate the public ApprovalService response into the narrower internal snapshot defined in this amendment.

The adapter must preserve all information required for lifecycle verification.

## 5. Authoritative identity verification

When a result is `FOUND`, WorkflowService must verify:

1. The returned approval identifier matches the requested identifier.
2. The approval belongs to the expected project.
3. Its artifact identifier matches the expected artifact.
4. Its exact artifact version matches the expected version.
5. Its approval status is a recognized authoritative status.
6. Its approval version is valid.

A mismatch in project, artifact, or exact artifact version must not be interpreted as a successful prerequisite.

The approval's artifact reference is immutable according to ApprovalService.

WorkflowService must not replace it with the artifact's current version or infer that another version has the same approval.

An inconsistent identity or reference must produce an `INCONSISTENT` evaluation outcome or equivalent controlled evidence error.

## 6. Lifecycle interpretation

ApprovalService provides the authoritative approval state.

WorkflowService interprets that state according to the applicable lifecycle policy and prerequisite definition.

The following rules apply.

| Approval status | Lifecycle interpretation |
|---|---|
| `PENDING` | The approval is unresolved. It blocks progression only when the applicable policy requires it and the pending decision prevents a required workflow action. |
| `APPROVED` | The exact referenced artifact version has received approval. The applicable prerequisite may be satisfied if all other evidence requirements hold. |
| `REJECTED` | The referenced artifact version is not approved. Corrective work may proceed according to lifecycle policy. |
| `CHANGES_REQUESTED` | The referenced artifact version is not approved. Corrective work may proceed according to lifecycle policy. |

An approval status alone does not determine whether a project may transition.

The applicable prerequisite policy and the remaining lifecycle conditions must also be evaluated.

### 6.1 Exact-version requirement

An approval applies exclusively to the artifact version stored in its approval snapshot.

An approval for version A must never satisfy a prerequisite requiring version B.

A new artifact version does not inherit an earlier approval.

### 6.2 Multiple required approvals

WorkflowService must evaluate all relevant required approvals.

A project must remain `WAITING_APPROVAL` while at least one applicable pending approval continues to block progression.

Resolving one approval must not be interpreted as resolving other required approvals.

### 6.3 Missing approvals

`NOT_FOUND` must not be interpreted as `APPROVED`.

When an approval reference required by the lifecycle evaluation cannot be retrieved, WorkflowService must preserve the missing-information condition and must not claim that the prerequisite is satisfied.

The applicable lifecycle policy determines the resulting controlled evaluation outcome.

### 6.4 Unavailable and inconsistent information

`UNAVAILABLE` and `INCONSISTENT` must never be converted into `NOT_FOUND`, `APPROVED`, or another positive result.

WorkflowService must preserve the uncertainty and avoid applying a transition that depends on the unresolved approval information.

## 7. Evidence freshness and consistency

An approval query result represents the information returned at query time.

It is not a permanent authorization to perform a later lifecycle transition.

Before applying a transition that depends on approval evidence, WorkflowService must follow its approved evidence-consistency mechanism.

The implementation must:

- Preserve the approval identity and version observed.
- Preserve the exact artifact version.
- Verify relevant source changes when required by the evidence-consistency contract.
- Reevaluate approval conditions when relevant events trigger reevaluation.
- Avoid assuming a global transaction across ApprovalService and WorkflowService.

Approval events are triggers for reevaluation, not authoritative replacements for the current approval snapshot.

## 8. Error handling

The adapter must preserve the platform `PlatformError` contract.

Errors must distinguish, at minimum:

- Approval service unavailable.
- Approval information inconsistent.
- Invalid approval response.
- Approval reference not found, where represented as a query outcome.

The adapter must not expose internal database details or sensitive information.

Retry behavior must respect the distinction between confirmed missing information and temporary unavailability.

## 9. Authorization

The query must execute through the established Orchestrator-controlled application path.

WorkflowService must not treat an approval identifier as authorization.

ApprovalService remains responsible for enforcing its authorized access scope.

The query adapter must not expose approval mutation operations.

## 10. Testing requirements

The implementation test suite must cover:

1. Successful retrieval of a pending approval.
2. Successful retrieval of an approved approval.
3. Successful retrieval of a rejected approval.
4. Successful retrieval of an approval with changes requested.
5. Missing approval reference.
6. ApprovalService unavailable.
7. Inconsistent approval response.
8. Project identity mismatch.
9. Artifact identity mismatch.
10. Exact artifact-version mismatch.
11. Invalid approval version.
12. Multiple required approvals with mixed outcomes.
13. Approval event followed by authoritative re-query.
14. Approval state changing between evaluation and transition.
15. Preservation of uncertainty during dependency failures.
16. Prevention of lifecycle progression using an approval for a different artifact version.
17. Prevention of direct persistence access to ApprovalService.

Tests must verify that uncertainty never becomes a positive prerequisite result.

## 11. Compatibility

This amendment:

- Preserves the existing ApprovalService public interface.
- Preserves the existing ApprovalStatus enumeration.
- Preserves WorkflowService lifecycle ownership.
- Preserves Orchestrator authorization authority.
- Does not introduce approval mutation operations into WorkflowService.
- Does not modify WP-01 through WP-17.
- Does not change the approved operational-status transition matrix.
- Does not introduce a distributed transaction.
- Does not redefine the platform event infrastructure.

## 12. Conclusion

This amendment establishes an explicit typed query boundary between WorkflowService and ApprovalService.

It allows WorkflowService to evaluate approval prerequisites using authoritative information while preserving exact artifact-version identity, ownership boundaries, evidence consistency, and uncertainty semantics.

The amendment completes the approval query contract required by WorkflowService without transferring approval responsibilities to another component.

## 13. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines the typed read-only approval query contract and lifecycle interpretation requirements. |