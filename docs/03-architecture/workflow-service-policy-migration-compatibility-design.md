# WorkflowService — Policy Migration Compatibility Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-policy-migration-compatibility-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

## 1. Purpose

This document defines the architectural approach for evaluating compatibility between lifecycle policy versions before migrating an existing project.

It resolves implementation clarification 29.6 in `workflow-service-interface.md` v0.3.

The design supplements the approved lifecycle policy decisions WP-01 through WP-17. It does not modify those decisions or introduce a new lifecycle authority.

## 2. Architectural Principles

1. WorkflowService owns project policy assignment and migration.
2. Lifecycle policy versions are immutable.
3. Existing projects retain their assigned policy version unless an explicit migration is authorized and successfully completed.
4. Compatibility evaluation is distinct from authorization.
5. Compatibility evaluation must consider the complete relevant migration scope.
6. Missing, unavailable, inconsistent, or uncertain information must never be interpreted as compatibility.
7. Historical lifecycle decisions retain their original policy references.
8. Migration must not silently rewrite lifecycle history.
9. Cross-component evaluation does not imply a global transaction.
10. Orchestrator retains effective authorization authority.

## 3. Responsibility Boundaries

### 3.1 WorkflowService

WorkflowService owns:

- Retrieval of the current project policy assignment.
- Identification of the target policy version.
- Compatibility evaluation.
- Collection and evaluation of migration-relevant lifecycle information.
- Identification of compatibility issues.
- Migration eligibility determination.
- Policy assignment changes.
- Migration operation records and lifecycle history.
- Recovery of uncertain migration outcomes.

### 3.2 Lifecycle Policy Repository

The policy repository provides immutable policy definitions and their versioned references.

It must be able to retrieve both the currently assigned policy and the proposed target policy.

It does not evaluate project-specific migration compatibility.

### 3.3 External Component Owners

Other components remain authoritative for their respective information:

- TaskService: task state and task dependencies.
- ApprovalService: approval requests and decisions.
- ArtifactRepository: artifact identities, versions, and content references.
- Event infrastructure: event delivery and processing state.
- Configuration Management: effective configuration and configuration versions.
- Other source components: their respective business conditions and evidence.

WorkflowService consumes their contracts without accessing their databases directly.

### 3.4 Orchestrator

Orchestrator authorizes migration operations and controls the effective authorization boundary.

A successful compatibility evaluation does not grant permission to migrate.

## 4. Compatibility Evaluation Scope

Compatibility evaluation must consider all relevant dimensions.

### 4.1 Policy Definition

Verify:

- Current policy reference.
- Target policy reference.
- Target policy existence.
- Target policy approval status.
- Target policy eligibility for migration.
- Policy definition integrity and version identity.

The target policy must not be modified during evaluation.

### 4.2 Current Lifecycle State

Evaluate the project's current:

- Lifecycle phase.
- Operational status.
- Lifecycle version.
- Active blockers.
- Pending approval conditions.
- Applicable lifecycle invariants.

The target policy must be capable of governing the current project state without violating its approved rules.

### 4.3 Phase and Status Rules

Evaluate whether the target policy changes:

- The validity of the current phase.
- The validity of the current operational status.
- Permitted future transitions.
- Terminal-state semantics.
- Cross-dimensional lifecycle invariants.

A target policy that makes the current project state invalid is not automatically compatible.

### 4.4 Prerequisites

Evaluate changes to:

- Mandatory prerequisites.
- Conditional prerequisites.
- Conditional prerequisite configuration.
- Evidence requirements.
- Applicability conditions.

A newly introduced mandatory prerequisite that is not satisfied must be reported as a compatibility issue.

A prerequisite that is not applicable must not be treated as satisfied.

### 4.5 Tasks

Evaluate relevant outstanding tasks, including:

- Task status.
- Mandatory or optional classification.
- Dependencies.
- Existing completion evidence.
- Whether the target policy changes the requirements associated with those tasks.

WorkflowService must not change task states during compatibility evaluation.

TaskService remains authoritative for task state.

### 4.6 Approvals

Evaluate:

- Pending approval requests.
- Decisions already recorded.
- Exact artifact versions referenced by approvals.
- Whether the target policy changes applicable approval requirements.
- Whether existing approvals remain applicable under the target policy.

Approval decisions must never be transferred to different artifact versions by inference.

ApprovalService remains authoritative for approval state.

### 4.7 Artifacts and Evidence

Evaluate:

- Required artifact types.
- Exact artifact versions.
- Evidence references.
- Evidence freshness and consistency guarantees.
- Dependencies between artifacts, approvals, validations, and prerequisites.

The evaluation must distinguish immutable references from evidence whose current applicability must be reverified.

Existing evidence must not be silently invalidated or treated as valid merely because a new policy references similar requirements.

### 4.8 Blockers and Recovery

Evaluate active project-level blockers and relevant unresolved conditions.

A migration must not:

- Remove an active blocker by inference.
- Treat an unknown source condition as resolved.
- Convert an uncertain lifecycle outcome into a successful result.
- Bypass an existing recovery requirement.

## 5. Compatibility Result Semantics

The existing `LifecyclePolicyCompatibilityStatus` enumeration remains authoritative.

### 5.1 COMPATIBLE

The evaluation establishes that the target policy can govern the project under the evaluated migration scope.

All mandatory compatibility checks have sufficient evidence.

Migration may proceed to authorization and remaining execution checks.

### 5.2 INCOMPATIBLE

The evaluation establishes one or more conditions that make migration unsafe or invalid.

Migration must be rejected.

Examples include:

- Target policy invalidates the current lifecycle state.
- Target policy introduces an unsatisfied mandatory prerequisite that cannot be satisfied through an approved migration procedure.
- Target policy requires an incompatible approval or artifact condition.
- Target policy violates an applicable lifecycle invariant.

### 5.3 REQUIRES_REVIEW

The evaluation identifies a condition that cannot be accepted automatically but may be resolved through explicit human or authorized policy review.

Examples include:

- A policy change requires an explicit decision about existing outstanding tasks.
- Existing evidence requires a documented applicability decision.
- The target policy changes a business requirement whose treatment requires an authorized decision.

Review does not itself authorize migration.

### 5.4 UNKNOWN

Compatibility cannot be established because required information is unavailable, inconsistent, incomplete, or uncertain.

Examples include:

- An authoritative component cannot provide the required state.
- Policy definitions cannot be retrieved or verified.
- Evidence versions cannot be confirmed.
- A relevant operation has an unresolved outcome.

UNKNOWN must never be converted into COMPATIBLE by default.

## 6. Compatibility Evaluation Procedure

The evaluation follows these logical steps:

1. Retrieve and verify the current project policy assignment.
2. Retrieve and verify the target policy reference and immutable definition.
3. Obtain a consistent-enough snapshot of the current lifecycle state.
4. Identify the migration scope and all relevant dependencies.
5. Retrieve authoritative information from the responsible components.
6. Evaluate the current lifecycle state against the target policy.
7. Evaluate changes to prerequisites, tasks, approvals, artifacts, evidence, and blockers.
8. Produce a complete typed compatibility result with concrete issues.
9. Preserve the policy references and evidence used by the evaluation.

The evaluation must not mutate project lifecycle state, task state, approval state, artifacts, or policy assignments.

## 7. Compatibility Issues

Each issue must identify:

- Stable issue code.
- Human-readable description.
- Affected area.
- Relevant source reference, where applicable.
- Relevant version or evidence reference, where available.
- Whether the issue is blocking, requires review, or represents uncertainty.

The existing `LifecyclePolicyCompatibilityIssue` contract may be extended through a separately reviewed interface amendment if additional structured fields are required.

Issue descriptions must not replace machine-readable issue codes.

## 8. Evaluation Freshness

Compatibility evaluation is a point-in-time assessment.

Before migration is committed, WorkflowService must verify that relevant information has not changed in a way that invalidates the assessment.

At minimum, it must revalidate:

- Expected lifecycle version.
- Current policy assignment.
- Target policy reference and eligibility.
- Relevant configuration version.
- Relevant source revisions or evidence consistency guarantees.

If relevant information has changed, the migration must not rely on the previous evaluation without reevaluation.

No global atomic transaction across independent components is implied.

## 9. Migration and Authorization Separation

The following stages remain distinct:

1. Compatibility evaluation.
2. Migration authorization.
3. Final pre-migration verification.
4. Atomic local policy-assignment change.
5. Migration result and history recording.

WorkflowService must not infer authorization from compatibility.

Orchestrator remains responsible for authorization decisions.

The migration operation must preserve the exact authorization decision reference.

## 10. Historical Traceability

Every successful migration must preserve:

- Previous policy reference.
- New policy reference.
- Compatibility evaluation result.
- Relevant compatibility issues.
- Evaluation evidence references.
- Migration operation identity.
- Authorization decision reference.
- Actor and reason.
- Timestamp.
- Previous and resulting lifecycle versions.

Historical transitions must retain the policy reference that governed them.

A migration changes the policy governing future lifecycle operations. It does not rewrite the meaning of past decisions.

## 11. Failure and Recovery

Migration must preserve uncertainty.

In particular:

- Timeout does not prove that migration failed.
- A lost response does not prove that migration succeeded.
- Retrying must use the original operation identity and idempotency semantics.
- An unknown outcome must be reconciled against authoritative persisted state.
- The previous assignment must not be overwritten without evidence of the actual outcome.
- Recovery must not automatically authorize a new migration.

## 12. Configuration and Version Boundaries

The following versions are independent:

- Lifecycle policy version.
- Project configuration version.
- Lifecycle state version.

Compatibility evaluation must identify the exact versions used.

A configuration change must not be mistaken for a policy version change.

A lifecycle state change must not be mistaken for a policy migration.

The evaluation must use the effective configuration applicable to the migration operation.

## 13. Implementation Constraints

The MVP must use explicit, deterministic compatibility rules owned by WorkflowService.

It must not rely on an LLM to decide whether a migration is compatible.

An LLM may assist an authorized human by explaining compatibility issues, but it cannot override the typed compatibility result or authorize migration.

No arbitrary policy expression language is introduced by this design.

## 14. Related Documents

- `workflow-service-design.md`
- `workflow-service-lifecycle-policies.md`
- `workflow-service-lifecycle-policies-amendment.md`
- `workflow-service-interface.md`
- `workflow-service-lifecycle-policy-interface-amendment.md`
- `workflow-service-evidence-consistency-design.md`
- `workflow-service-conditional-prerequisite-configuration-design.md`
- `configuration-management-design.md`
- `approval-service-design.md`
- `task-service-design.md`
- `artifact-repository-design.md`
- `orchestrator-design.md`

## 15. Conclusion

This design establishes a conservative, evidence-based compatibility evaluation before lifecycle policy migration.

It preserves component ownership, immutable policy versions, historical traceability, explicit authorization, and safe handling of uncertainty.

It does not modify WP-01 through WP-17.

## 16. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines policy migration compatibility scope, evaluation procedure, result semantics, freshness, authorization separation, and recovery. |