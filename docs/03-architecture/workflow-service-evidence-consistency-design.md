# WorkflowService — Evidence Consistency Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-evidence-consistency-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Component:** WorkflowService

## 1. Purpose

This document defines the architectural mechanism used by WorkflowService to establish the consistency and freshness of external evidence before applying project lifecycle transitions.

It resolves implementation clarification 29.2 in `workflow-service-interface.md` v0.3.

The design supplements the existing lifecycle evidence model and preserves WP-09 without changing any approved lifecycle policy.

## 2. Architectural Principles

The mechanism must preserve the following principles:

1. Each component remains the authoritative owner of its own information.
2. WorkflowService owns lifecycle decisions, not external evidence.
3. Evidence must be traceable to an authoritative source, object, and version.
4. A previous successful evaluation is not permanent authorization for a later transition.
5. Evidence freshness must be evaluated against the applicable lifecycle policy and dependency relationships.
6. Cross-component consistency must not be represented as a global atomic transaction.
7. Events are invalidation and reevaluation triggers, not authoritative proof of current state.
8. Missing, stale, unavailable, inconsistent, or uncertain evidence must never be treated as satisfied.
9. Verification must be repeated as part of the effective lifecycle operation.
10. The resulting evidence snapshot must be immutable and auditable.

## 3. Ownership Boundaries

### 3.1 WorkflowService

WorkflowService owns:

- Lifecycle prerequisite evaluation.
- Evidence relevance and freshness decisions for lifecycle purposes.
- The association between evidence and lifecycle prerequisites.
- Evidence evaluation snapshots and references.
- The decision to permit or reject a lifecycle transition.
- The handling of stale, inconsistent, unavailable, and unknown evidence.

WorkflowService does not own the underlying artifacts, approvals, tasks, validations, or project records.

### 3.2 Evidence Source Components

Each source component remains responsible for:

- Its authoritative records and versions.
- The meaning of its version identifiers.
- The consistency guarantees of its read operations.
- The validity and integrity of its returned information.
- Publishing relevant change events through the established event infrastructure where applicable.

Examples include ArtifactRepository, ApprovalService, TaskService, ProjectService, and explicitly registered validation-result providers.

### 3.3 Evidence Adapters

WorkflowService uses narrow, source-specific adapters behind a common evidence-verification abstraction.

An adapter:

- Calls the source's public application contract.
- Normalizes its result into the common evidence-verification model.
- Preserves source identity, object identity, version information, and consistency guarantees.
- Distinguishes authoritative negative results from technical failures and uncertainty.
- Never accesses another component's database or internal repository directly.

The common abstraction must not conceal meaningful differences between source consistency guarantees.

## 4. Evidence Identity and Version Semantics

An evidence reference must identify, as applicable:

- Source component.
- Source object identity.
- Exact evidence identity.
- Exact evidence version.
- Source revision or aggregate version observed.
- Relevant project identity.
- Observation timestamp.
- Consistency guarantee established by the source.

Two version concepts must not be conflated:

**Evidence version:** identifies the immutable evidence object or content being evaluated.

**Source revision:** identifies the relevant version of the authoritative source state used to establish the evidence's current applicability.

For example, an approval decision may refer to an exact immutable artifact version. The approval request's own version may change independently of the artifact version.

A version identifier is opaque outside the component that owns it. WorkflowService must not infer ordering or compatibility from opaque identifiers.

## 5. Consistency Guarantees

The evidence adapter must report the consistency guarantee actually established by the source.

### 5.1 IMMUTABLE_REFERENCE

The source confirms that the referenced evidence object exists and that its content/version is immutable.

This guarantees that the identified evidence has not silently changed.

It does not prove that the evidence remains the currently applicable version under the lifecycle policy.

### 5.2 VERSION_VERIFIED

The source confirms that the observed source revision or relevant current reference still matches the expected revision.

This supports verification that no relevant source update has occurred between the original observation and the verification query.

The source must define precisely which aggregate or record the revision covers.

### 5.3 SOURCE_SNAPSHOT

The source provides a stable, identifiable snapshot or read token that permits consistent reads within its own boundary.

The token must identify the source snapshot and its scope.

A source snapshot does not establish atomic consistency with other independent components or guarantee that the source remains unchanged after the snapshot.

### 5.4 UNVERIFIABLE

The source cannot establish a consistency guarantee sufficient for the applicable lifecycle requirement.

This result must not be upgraded by WorkflowService through assumptions, timestamps, event ordering, or local caching.

### 5.5 Policy Compatibility

The applicable lifecycle policy determines the minimum consistency guarantee required for each evidence category.

An adapter must not silently substitute a weaker guarantee.

`UNVERIFIABLE` evidence cannot satisfy a prerequisite that requires current or version-verified evidence.

An immutable reference may satisfy a requirement that concerns a specific immutable artifact version, provided the policy does not require that version to remain the current applicable version.

## 6. Evidence Dependency Model

Evidence freshness must be evaluated using explicit dependencies.

A dependency identifies which source objects or versions affect the validity of a particular evidence item or prerequisite.

The dependency model must support:

- Exact artifact-version dependencies.
- Approval-to-artifact-version dependencies.
- Validation-result-to-artifact-version dependencies.
- Task-state dependencies where task completion is required.
- Policy-defined dependencies on project or configuration state.
- Explicit invalidation relationships.

A new artifact version does not automatically invalidate every piece of evidence in the project.

It invalidates only evidence whose declared dependencies and applicable policy make it stale.

An approval for an earlier artifact version must never be interpreted as approval of a later version.

A validation result must remain bound to the exact versions it validated.

WorkflowService owns the lifecycle relevance decision. Source components retain ownership of their records.

## 7. Evaluation and Transition Sequence

The lifecycle evidence process follows this logical sequence:

1. Load the authoritative lifecycle state and assigned policy version.
2. Resolve the applicable prerequisite definitions.
3. Determine the evidence required for the proposed transition.
4. Resolve the relevant source adapters.
5. Query authoritative source information.
6. Validate project identity, object identity, evidence identity, version relationships, and dependency relevance.
7. Establish the reported consistency guarantee.
8. Record the evidence evaluation and its source references.
9. Determine whether each prerequisite is satisfied, unsatisfied, unavailable, inconsistent, or unknown.
10. Before applying the effective transition, repeat the required verification for evidence whose freshness is material to the transition.
11. Validate lifecycle version, authorization, policy, and lifecycle invariants.
12. Persist the lifecycle change, history, operation outcome, evidence snapshot reference, and Outbox intent atomically within WorkflowService's own persistence boundary.

A prior evaluation result is informational and must not be reused as permanent proof.

The effective transition must use the evidence snapshot produced by its own successful evaluation.

## 8. Concurrent Source Changes

No global transaction spans WorkflowService and the independent evidence sources.

Consequently, the platform cannot guarantee that all source records remain unchanged throughout the complete cross-component evaluation and local lifecycle commit.

The implementation must not claim such a guarantee.

The following rules apply:

1. A source revision mismatch discovered during verification makes the affected evidence stale.
2. A source change event received before transition commit triggers reevaluation of affected evidence.
3. A source change event received after a lifecycle transition triggers a new evaluation of affected lifecycle conditions.
4. The event itself does not establish the new authoritative state.
5. Reordered or duplicate events must not cause an older source revision to overwrite a newer observed revision.
6. If the source cannot establish the required consistency guarantee, the lifecycle operation must fail safely.
7. A committed lifecycle transition is not silently rewritten because a later source update occurs. Any necessary correction or further progression follows the established lifecycle policies and controlled operations.

Where a lifecycle policy requires stronger guarantees than the source can provide, that evidence source is not sufficient for the relevant prerequisite until its contract is strengthened.

## 9. Event-Driven Invalidation

Relevant source changes must be communicated through the established Event Log and Outbox infrastructure.

Events are used to:

- Identify potentially affected evidence.
- Mark prior evaluations as requiring reevaluation.
- Trigger authoritative source queries.
- Coordinate lifecycle reevaluation through WorkflowCoordinator where appropriate.

Events must carry sufficient source identity and version information to detect duplicates and stale ordering.

Event consumers must be idempotent.

An event must never be interpreted as proof that an approval, artifact, task, or validation is currently in a particular state.

WorkflowService must query the authoritative source before applying a lifecycle decision.

The design does not introduce a separate event broker, event log, or outbox.

## 10. Failure and Uncertainty Handling

The following outcomes must remain distinct:

- Evidence is confirmed valid under the required consistency guarantee.
- Evidence is authoritatively absent.
- Evidence is stale or has changed.
- Evidence is unavailable because its source cannot be reached or queried.
- Evidence is inconsistent with other authoritative information.
- The verification outcome is unknown.

A timeout or transport failure must not be interpreted as evidence absence or evidence validity.

A failed verification must not be converted into a successful prerequisite evaluation.

When a required source is unavailable, the lifecycle transition must not proceed on the assumption that previously observed evidence remains current.

Recovery must query authoritative sources again and preserve the history of previous evaluations.

## 11. Evidence Snapshot and Audit

Every effective lifecycle transition must retain an immutable reference to the evidence snapshot used by that transition.

The snapshot must allow an auditor to establish:

- Which prerequisites were evaluated.
- Which evidence references were used.
- Which source versions were observed.
- Which consistency guarantees were established.
- When each source was observed.
- Which dependency relationships were applied.
- Which policy version governed the evaluation.
- The final prerequisite status.
- Which lifecycle operation used the snapshot.

The snapshot must not contain copies of complete external artifacts or duplicate authoritative source records.

Sensitive information and secret values must not be copied into evidence snapshots.

## 12. Security and Authorization

Evidence verification is a read operation and does not grant authority to modify source records.

WorkflowService must use trusted application context and authorized read capabilities.

An evidence reference is not an authorization capability.

Agents, Director, and WorkflowCoordinator cannot supply unverified assertions as authoritative evidence.

Orchestrator retains effective authorization authority for lifecycle operations.

## 13. Implementation Boundaries

The MVP must use:

- Narrow source-specific evidence adapters.
- A common typed verification result.
- Explicit source and evidence version references.
- Policy-defined minimum consistency guarantees.
- Immutable lifecycle evidence snapshots.
- Existing Event Log and Outbox infrastructure.
- Existing WorkflowService transaction and recovery boundaries.

The MVP does not require:

- Distributed transactions.
- Global locks across components.
- A new event infrastructure.
- A universal versioning algorithm shared by all components.
- A central copy of all source records.
- Permanent caching of evidence as a substitute for verification.

## 14. Relationship with Existing Documents

This document supplements:

- `workflow-service-design.md` v0.1.
- `workflow-service-design-amendment.md` v0.2.
- `workflow-service-interface.md` v0.3.
- `workflow-service-lifecycle-policies.md`.
- `workflow-service-lifecycle-policies-amendment.md`.

It resolves the architectural approach for implementation clarification 29.2.

It does not change WP-01 through WP-17 or the ownership boundaries of source components.

The public contracts and test coverage are defined in their respective companion amendments.

## 15. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Initial design for evidence consistency, source-version verification, dependency-based invalidation, and safe lifecycle evaluation. |