# WorkflowService — Evidence Consistency Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-evidence-consistency-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

**Related interface:** `workflow-service-evidence-consistency-interface-amendment.md` v0.1

**Related design:** `workflow-service-evidence-consistency-design.md` v0.1

## 1. Purpose

This amendment defines the additional tests required to verify evidence consistency and freshness during WorkflowService lifecycle evaluation and transition.

It supplements the existing WorkflowService test strategy.

It does not replace existing tests or change WP-01 through WP-17.

## 2. Test Objectives

The tests must establish that:

1. Evidence is obtained from authoritative sources.
2. Evidence identity and version relationships are validated.
3. Consistency guarantees are explicitly represented.
4. Weaker consistency guarantees are never silently accepted.
5. Stale evidence is not treated as satisfied.
6. Final verification is performed during effective lifecycle operations.
7. Source changes trigger reevaluation.
8. Events are not treated as authoritative evidence.
9. Cross-component atomicity is never falsely claimed.
10. Unavailable and unknown outcomes remain distinct.
11. Evidence snapshots are immutable and auditable.
12. Existing lifecycle policies and ownership boundaries remain unchanged.

## 3. Unit Tests — Evidence Verification Contracts

### 3.1 Result Validation

- EC-UT-001: Accept a valid `CONFIRMED` result with `IMMUTABLE_REFERENCE`.
- EC-UT-002: Accept a valid `CONFIRMED` result with `VERSION_VERIFIED`.
- EC-UT-003: Accept a valid `CONFIRMED` result with `SOURCE_SNAPSHOT`.
- EC-UT-004: Reject a `CONFIRMED` result with `UNVERIFIABLE`.
- EC-UT-005: Reject a result without source component identity.
- EC-UT-006: Reject a result without source object identity.
- EC-UT-007: Reject a naive observation timestamp.
- EC-UT-008: Preserve opaque source and evidence version identifiers.
- EC-UT-009: Do not infer a version from timestamps.
- EC-UT-010: Preserve `UNKNOWN` as distinct from `NOT_FOUND`.

### 3.2 Consistency Requirement Evaluation

- EC-UT-011: Accept `IMMUTABLE_REFERENCE` when it satisfies the policy requirement.
- EC-UT-012: Reject `IMMUTABLE_REFERENCE` when current source revision verification is required.
- EC-UT-013: Accept `VERSION_VERIFIED` when the expected revision matches.
- EC-UT-014: Reject a weaker consistency mode than the policy requires.
- EC-UT-015: Reject `UNVERIFIABLE` for a mandatory freshness requirement.
- EC-UT-016: Do not allow an agent or caller to weaken the policy-derived requirement.
- EC-UT-017: Do not interpret `SOURCE_SNAPSHOT` as global cross-component consistency.

## 4. Unit Tests — Prerequisite Evaluation

- EC-UT-018: Map confirmed, sufficient evidence to a potentially satisfied prerequisite.
- EC-UT-019: Map `NOT_FOUND` to `NOT_SATISFIED`.
- EC-UT-020: Map `STALE` to `NOT_SATISFIED`.
- EC-UT-021: Map `UNAVAILABLE` to `UNAVAILABLE`.
- EC-UT-022: Map `INCONSISTENT` to `INCONSISTENT`.
- EC-UT-023: Map `UNKNOWN` to `UNKNOWN`.
- EC-UT-024: Do not satisfy a prerequisite when one mandatory evidence reference is stale.
- EC-UT-025: Do not satisfy a prerequisite when one mandatory source is unavailable.
- EC-UT-026: Do not treat unknown applicability as not applicable.
- EC-UT-027: Preserve all evidence references used in the evaluation.
- EC-UT-028: Preserve source revision and consistency metadata.
- EC-UT-029: Apply selective invalidation using explicit dependencies.
- EC-UT-030: Do not invalidate unrelated evidence merely because another artifact changed.

## 5. Unit Tests — Final Verification

- EC-UT-031: Repeat required evidence verification during an effective lifecycle transition.
- EC-UT-032: Do not reuse an earlier evaluation as permanent authorization.
- EC-UT-033: Reject a transition when final verification detects stale evidence.
- EC-UT-034: Reject a transition when final verification is unavailable.
- EC-UT-035: Reject a transition when final verification is inconsistent.
- EC-UT-036: Reject a transition when final verification is unknown.
- EC-UT-037: Use the evidence snapshot produced by the effective operation.
- EC-UT-038: Preserve the expected lifecycle version and policy version in the snapshot.
- EC-UT-039: Do not increment lifecycle version when verification rejects the transition.
- EC-UT-040: Do not create a false lifecycle history record after failed verification.

## 6. Source Adapter Contract Tests

Each source adapter must be tested against its owning component's public contract.

### 6.1 ArtifactRepository Adapter

- EC-AD-001: Retrieve the exact immutable artifact version.
- EC-AD-002: Reject an artifact version that does not exist.
- EC-AD-003: Preserve artifact identity, project identity, version, and digest.
- EC-AD-004: Do not interpret an immutable artifact version as proof that it is the currently applicable version.
- EC-AD-005: Detect a changed current reference when the relevant policy requires it and the source contract supports verification.
- EC-AD-006: Preserve unavailable and unknown outcomes.

### 6.2 ApprovalService Adapter

- EC-AD-007: Retrieve the authoritative approval request state.
- EC-AD-008: Verify that the approval references the required exact artifact version.
- EC-AD-009: Do not treat approval of an earlier artifact version as approval of a newer version.
- EC-AD-010: Detect a changed approval state or request version.
- EC-AD-011: Preserve pending, rejected, changes-requested, and approved outcomes distinctly.
- EC-AD-012: Preserve unavailable and unknown outcomes.

### 6.3 TaskService and Other Sources

- EC-AD-013: Use TaskService's authoritative task state for task prerequisites.
- EC-AD-014: Preserve task identity and version.
- EC-AD-015: Do not infer task completion from an event payload alone.
- EC-AD-016: Verify project identity and relevant source versions.
- EC-AD-017: Reject malformed or contradictory source results.
- EC-AD-018: Do not access source databases or internal repositories directly.

## 7. Integration Tests — Evidence Freshness

- EC-IT-001: Evaluate an unchanged artifact version and matching approval.
- EC-IT-002: Detect a new artifact version that invalidates a dependent approval prerequisite.
- EC-IT-003: Preserve approval validity for the exact earlier version without applying it to the new version.
- EC-IT-004: Detect validation evidence bound to an outdated artifact version.
- EC-IT-005: Preserve unrelated evidence when a different artifact changes.
- EC-IT-006: Detect a task version change relevant to a task prerequisite.
- EC-IT-007: Detect an approval decision change after an earlier evaluation.
- EC-IT-008: Detect a source revision mismatch during final verification.
- EC-IT-009: Reject lifecycle progression when the required consistency guarantee cannot be established.
- EC-IT-010: Verify that the source adapter preserves the owning component's semantics.

## 8. Integration Tests — Event Invalidation

- EC-EV-001: Receive a relevant source-change event and mark affected evaluations for reevaluation.
- EC-EV-002: Ignore an event that does not affect any declared evidence dependency.
- EC-EV-003: Process duplicate events idempotently.
- EC-EV-004: Process out-of-order events without replacing a newer observed source revision with an older one.
- EC-EV-005: Query the authoritative source after receiving an event.
- EC-EV-006: Do not infer current approval state from an event payload.
- EC-EV-007: Do not infer current artifact state from an event payload.
- EC-EV-008: Preserve reevaluation intent when the source is unavailable.
- EC-EV-009: Recover pending reevaluation after restart.
- EC-EV-010: Reuse the established Event Log and Outbox infrastructure.
- EC-EV-011: Do not create a second event store or source database copy.

## 9. Consistency and Concurrency Tests

- EC-CC-001: Detect a source revision change between initial evaluation and final verification.
- EC-CC-002: Detect an artifact version change before lifecycle commit when the source exposes the required verification capability.
- EC-CC-003: Detect an approval state change before lifecycle commit.
- EC-CC-004: Ensure concurrent lifecycle operations still use expected lifecycle-version checks.
- EC-CC-005: Ensure source version identifiers are compared only according to their owning contract.
- EC-CC-006: Do not claim that independent source reads form a global atomic snapshot.
- EC-CC-007: Preserve the evidence snapshot actually used by a committed transition.
- EC-CC-008: Handle a source change occurring after final verification as a subsequent invalidation and reevaluation, not as proof that the earlier read was atomic.
- EC-CC-009: Do not silently rewrite a committed lifecycle transition after a later source update.
- EC-CC-010: Require controlled lifecycle procedures for any subsequent correction.

## 10. Failure and Recovery Tests

- EC-RC-001: Preserve `UNAVAILABLE` when a source query times out.
- EC-RC-002: Preserve `UNKNOWN` when the source outcome cannot be established.
- EC-RC-003: Do not convert a timeout into `NOT_FOUND`.
- EC-RC-004: Do not convert a failed verification into `CONFIRMED`.
- EC-RC-005: Recover by querying the authoritative source again.
- EC-RC-006: Preserve previous evidence evaluation history.
- EC-RC-007: Prevent blind retries from changing an unknown outcome into success.
- EC-RC-008: Preserve evidence snapshot references after restart.
- EC-RC-009: Do not assume source availability from a previously successful query.
- EC-RC-010: Preserve lifecycle state and operation recovery semantics when evidence verification fails.

## 11. Security Tests

- EC-SE-001: Reject caller-supplied evidence assertions without authoritative source verification.
- EC-SE-002: Reject unauthorized source reads.
- EC-SE-003: Ensure evidence references do not grant authorization.
- EC-SE-004: Ensure agents cannot weaken consistency requirements.
- EC-SE-005: Ensure evidence snapshots do not contain secret values.
- EC-SE-006: Ensure source adapters do not expose internal storage paths or database details.
- EC-SE-007: Ensure source errors do not leak sensitive information.

## 12. System and Acceptance Tests

### 12.1 Exact Artifact Version and Approval

Given an artifact version and an approval request bound to that exact version:

- Verify both authoritative records.
- Confirm the approval applies to the required version.
- Evaluate the prerequisite.
- Apply the lifecycle transition only if all other requirements are satisfied.

### 12.2 Artifact Version Changes Before Transition

Given a successful earlier evaluation:

- Create a new artifact version that invalidates a declared dependency.
- Attempt the lifecycle transition using the earlier evaluation.
- Verify that final verification detects stale evidence.
- Verify that the transition is not committed.

### 12.3 Approval Changes Before Transition

Given a previously approved request:

- Change the authoritative approval state through a valid source operation where the test scenario permits it.
- Attempt the lifecycle transition.
- Verify that the final query detects the changed state.
- Verify that the earlier evaluation is not reused.

### 12.4 Source Unavailability

Given a mandatory evidence source that becomes unavailable:

- Attempt a lifecycle transition.
- Verify that the result preserves `UNAVAILABLE` or `UNKNOWN` as appropriate.
- Verify that the lifecycle state does not advance based on stale cached information.

### 12.5 Event-Driven Reevaluation

Given a relevant source-change event:

- Deliver the event through the established event infrastructure.
- Verify that affected evidence is marked for reevaluation.
- Verify that the authoritative source is queried.
- Verify that the event payload alone does not establish the final prerequisite status.

### 12.6 Concurrent Source Change

Given a source change that occurs between initial evaluation and final verification:

- Verify that the final verification detects the changed source revision when supported.
- Verify that the lifecycle transition is rejected when the required guarantee is no longer satisfied.

### 12.7 Change After Final Verification

Given a source change occurring after final verification:

- Verify that the platform does not claim cross-component atomicity.
- Verify that the committed evidence snapshot preserves the actual observations used.
- Verify that the subsequent source-change event triggers reevaluation.
- Verify that any required correction follows established lifecycle procedures.

### 12.8 Selective Invalidation

Given multiple independent artifacts and evidence dependencies:

- Change one artifact.
- Verify that only dependent evidence is invalidated.
- Verify that unrelated evidence remains usable when its own consistency requirements remain satisfied.

## 13. Traceability

| Requirement | Test coverage |
|---|---|
| Authoritative source ownership | EC-AD-001 to EC-AD-018 |
| Explicit consistency guarantees | EC-UT-001 to EC-UT-017 |
| Prerequisite status mapping | EC-UT-018 to EC-UT-030 |
| Final transition verification | EC-UT-031 to EC-UT-040 |
| Evidence freshness | EC-IT-001 to EC-IT-010 |
| Event-driven invalidation | EC-EV-001 to EC-EV-011 |
| Concurrency and consistency boundaries | EC-CC-001 to EC-CC-010 |
| Failure and recovery | EC-RC-001 to EC-RC-010 |
| Security and authorization | EC-SE-001 to EC-SE-007 |
| End-to-end behavior | Sections 12.1 to 12.8 |

## 14. Acceptance Criteria

The amendment is considered covered when:

1. Every required evidence source has an explicit adapter contract.
2. Each adapter reports its actual consistency guarantee.
3. Policy requirements determine the minimum accepted guarantee.
4. Stale evidence cannot satisfy a prerequisite.
5. Final verification is part of effective lifecycle operations.
6. Relevant source changes trigger authoritative reevaluation.
7. Events are never treated as authoritative evidence.
8. Unavailable, inconsistent, and unknown outcomes remain distinct.
9. Evidence snapshots preserve the observations used by committed transitions.
10. The implementation makes no unsupported claim of global cross-component atomicity.
11. Existing lifecycle policies and ownership boundaries remain intact.

This document defines test coverage. It does not assert that any tests have been implemented or executed.

## 15. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Adds test coverage for evidence consistency, version verification, dependency invalidation, final transition checks, and recovery. |