# WorkflowService — Policy Migration Compatibility Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-policy-migration-compatibility-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

## 1. Purpose

This amendment defines the detailed interface semantics required to evaluate compatibility between lifecycle policy versions before migrating a project.

It resolves implementation clarification 29.6.

It supplements the existing migration contracts and reuses the existing typed compatibility result.

It does not replace the public WorkflowService interface.

## 2. Existing Contracts Reused

The implementation must reuse the existing contracts:

- `LifecyclePolicyReference`
- `LifecyclePolicyMigrationRequest`
- `LifecyclePolicyMigrationResult`
- `LifecyclePolicyCompatibilityStatus`
- `LifecyclePolicyCompatibilityIssue`
- `LifecyclePolicyCompatibilityResult`
- `WorkflowStateSnapshot`
- `LifecycleEvidenceReference`
- `LifecycleEvidenceSnapshot`
- `TrustedExecutionContext`
- `WorkflowUnitOfWork`
- Existing lifecycle operation and history contracts.

No duplicate policy reference, migration request, or compatibility result type may be introduced.

## 3. Compatibility Evaluation Contract

The existing `LifecyclePolicyCompatibilityResult` remains the public result structure:

```python
@dataclass(frozen=True)
class LifecyclePolicyCompatibilityResult:
    status: LifecyclePolicyCompatibilityStatus
    issues: tuple[LifecyclePolicyCompatibilityIssue, ...]
```

The result must represent the complete evaluation of the declared migration scope.

An incomplete evaluation must not return `COMPATIBLE`.

The result is an assessment, not an authorization decision.

## 4. Compatibility Evaluation Inputs

The evaluation must use the following information:

1. Project identity.
2. Current lifecycle state and expected lifecycle version.
3. Current policy reference.
4. Target policy reference.
5. Immutable current and target policy definitions.
6. Effective project configuration reference and version.
7. Relevant task state and dependency information.
8. Relevant approval state and exact artifact-version references.
9. Relevant artifact and evidence references.
10. Active project-level blocker information.
11. Authoritative source revisions or consistency guarantees.
12. Relevant unresolved operation or recovery information.

The implementation must not assume that every migration requires every possible source query. It must determine the applicable evaluation scope from the current and target policies and the project's current state.

## 5. Compatibility Evaluation Procedure Contract

The compatibility evaluator must:

1. Verify the current policy assignment.
2. Verify the target policy definition and eligibility.
3. Obtain the current lifecycle state.
4. Determine the relevant policy differences.
5. Determine the project-specific migration scope.
6. Retrieve authoritative information for all required scope elements.
7. Evaluate each compatibility dimension.
8. Aggregate the results using the conservative status rules.
9. Return a typed result containing the issues identified.

The evaluator must not modify project state or external component state.

## 6. Compatibility Aggregation Rules

The final status must follow these rules:

| Condition | Final status |
|---|---|
| Every required check succeeds and no unresolved issue exists | `COMPATIBLE` |
| At least one established condition makes migration unsafe or invalid | `INCOMPATIBLE` |
| At least one condition requires explicit review and no established incompatibility takes precedence | `REQUIRES_REVIEW` |
| Required information is unavailable, inconsistent, incomplete, or uncertain and no established incompatibility takes precedence | `UNKNOWN` |

An established incompatibility takes precedence over review or unknown results because migration is already known to be unsafe.

If no incompatibility is established, UNKNOWN takes precedence over REQUIRES_REVIEW because the evaluation cannot establish a reliable complete assessment.

The result must include all identified issues, not only the issue responsible for the final status.

An empty issue collection does not independently establish compatibility.

## 7. Compatibility Issue Semantics

The existing structure remains:

```python
@dataclass(frozen=True)
class LifecyclePolicyCompatibilityIssue:
    code: str
    description: str
    affected_area: str
```

The following issue-code families are recommended as stable identifiers:

| Area | Example codes |
|---|---|
| Policy references | `CURRENT_POLICY_MISMATCH`, `TARGET_POLICY_UNAVAILABLE`, `TARGET_POLICY_NOT_ELIGIBLE` |
| Lifecycle state | `CURRENT_STATE_UNSUPPORTED`, `STATUS_INVARIANT_VIOLATION`, `TERMINAL_STATE_RESTRICTION` |
| Prerequisites | `NEW_MANDATORY_PREREQUISITE`, `PREREQUISITE_CONFIGURATION_UNAVAILABLE`, `PREREQUISITE_EVIDENCE_INSUFFICIENT` |
| Tasks | `OUTSTANDING_TASK_INCOMPATIBLE`, `TASK_STATE_UNAVAILABLE`, `TASK_DEPENDENCY_INCOMPATIBLE` |
| Approvals | `APPROVAL_REQUIREMENT_CHANGED`, `PENDING_APPROVAL_INCOMPATIBLE`, `APPROVAL_VERSION_MISMATCH` |
| Artifacts and evidence | `REQUIRED_ARTIFACT_MISSING`, `EVIDENCE_STALE`, `EVIDENCE_CONSISTENCY_UNKNOWN` |
| Blockers and recovery | `ACTIVE_BLOCKER_INCOMPATIBLE`, `UNRESOLVED_OPERATION`, `RECOVERY_REQUIRED` |
| Configuration | `PROJECT_CONFIGURATION_INCOMPATIBLE`, `CONFIGURATION_VERSION_UNAVAILABLE` |

These codes are proposed implementation identifiers. Their final catalogue must be maintained as part of the WorkflowService implementation contract.

## 8. Public Migration Operation

The existing `LifecyclePolicyMigrationRequest` remains the public migration request.

It must retain:

- `project_id`
- `expected_lifecycle_version`
- `current_policy_reference`
- `target_policy_reference`
- `reason`
- `migration_operation_id`
- `correlation_id`
- `causation_id`
- `idempotency_key`

The existing `LifecyclePolicyMigrationResult` remains the public result.

Its `compatibility_result` field must use the typed `LifecyclePolicyCompatibilityResult`, as already defined in interface v0.3.

No string representation or unstructured compatibility summary may replace the typed result.

## 9. Migration Preconditions

Migration may proceed only when:

1. The current assignment matches the request.
2. The target policy is eligible for migration.
3. Compatibility status is `COMPATIBLE`.
4. Required evidence and source information have sufficient consistency guarantees.
5. The lifecycle version remains the expected version.
6. The relevant configuration and source revisions remain applicable.
7. Orchestrator authorization is valid for the exact migration operation.
8. The operation is not already completed or unresolved in a way that prevents safe execution.

`INCOMPATIBLE`, `REQUIRES_REVIEW`, and `UNKNOWN` must not proceed through the ordinary migration path.

## 10. Final Verification and Freshness

Compatibility evaluation and migration may be separated in time.

Before committing the migration, WorkflowService must verify that the information relevant to the evaluation has not changed.

The verification must include:

- Current lifecycle version.
- Current policy assignment.
- Target policy reference and eligibility.
- Effective configuration version.
- Relevant source revisions or evidence consistency guarantees.

If a relevant change is detected, the previous compatibility result must not be reused as if it were current.

The implementation must reevaluate compatibility.

No global transaction across external components is implied.

## 11. Atomic Local Migration

The successful migration must atomically persist within WorkflowService's transaction boundary:

- New policy assignment.
- Migration operation outcome.
- Lifecycle history record.
- Policy migration audit information.
- Relevant lifecycle version update.
- Outbox publication intent.

If the local transaction fails, the new assignment must not be partially committed.

The previous policy assignment remains authoritative unless successful migration is confirmed.

## 12. Authorization Contract

The compatibility result is not an authorization capability.

The public migration operation must use the existing trusted execution context and Orchestrator authorization decision reference.

The authorization must be bound to:

- Project identity.
- Current policy reference.
- Target policy reference.
- Migration operation identity.
- Relevant lifecycle version.

An authorization for a different target policy or a different migration operation must not be reused.

## 13. Error and Outcome Semantics

The implementation must distinguish:

- `INCOMPATIBLE`: established incompatibility.
- `REQUIRES_REVIEW`: explicit review required.
- `UNKNOWN`: insufficient or uncertain information.
- `REJECTED`: migration not accepted.
- `FAILED`: migration operation confirmed unsuccessful.
- `UNKNOWN` operation outcome: commit outcome cannot yet be established.

A compatibility status and a migration operation status are separate dimensions and must not be conflated.

An operation with unknown outcome must be reconciled using its original operation identity.

## 14. Version Boundaries

The following versions must remain distinct:

- Current lifecycle policy version.
- Target lifecycle policy version.
- Project configuration version.
- Lifecycle state version.
- External source revisions and artifact versions.

The compatibility result must preserve the exact policy references used.

The migration operation must not infer one version from another.

## 15. Internal Component Boundaries

Compatibility evaluation may use internal application services and narrow read ports.

It must not:

- Query another component's database directly.
- Modify TaskService state.
- Modify ApprovalService decisions.
- Modify artifacts or artifact versions.
- Modify project configuration.
- Bypass Orchestrator authorization.
- Delegate compatibility decisions to an untrusted agent.

## 16. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines migration compatibility evaluation inputs, aggregation semantics, issue identification, freshness checks, authorization, and atomic migration requirements. |