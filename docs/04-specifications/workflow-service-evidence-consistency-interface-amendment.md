# WorkflowService — Evidence Consistency Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-evidence-consistency-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

## 1. Purpose

This amendment defines the contracts required to implement the evidence consistency mechanism described in `workflow-service-evidence-consistency-design.md` v0.1.

It supplements Sections 11 and 12 of the base interface specification and resolves implementation clarification 29.2.

The amendment does not replace the base interface or modify WP-01 through WP-17.

## 2. Contract Compatibility

The existing contracts remain authoritative unless explicitly extended below.

In particular:

- `PrerequisiteStatus` remains unchanged.
- `LifecycleEvidenceReference` retains its existing identity and observation fields.
- `EvidenceEvaluationRecord` remains the prerequisite-level evaluation record.
- `LifecycleEvidenceSnapshot` remains the immutable aggregate of evidence evaluations.
- `PrerequisiteEvaluator` remains responsible for evaluating prerequisites.
- WorkflowService remains the sole owner of lifecycle decisions.

The new contracts define source verification and consistency guarantees without transferring ownership of external records.

## 3. EvidenceConsistencyMode

```python
class EvidenceConsistencyMode(str, Enum):
    IMMUTABLE_REFERENCE = "IMMUTABLE_REFERENCE"
    VERSION_VERIFIED = "VERSION_VERIFIED"
    SOURCE_SNAPSHOT = "SOURCE_SNAPSHOT"
    UNVERIFIABLE = "UNVERIFIABLE"
```

Semantics:

- `IMMUTABLE_REFERENCE`: the exact referenced evidence version is confirmed immutable.
- `VERSION_VERIFIED`: the relevant source revision is verified against the expected revision.
- `SOURCE_SNAPSHOT`: the source provides a stable, identifiable snapshot within its own boundary.
- `UNVERIFIABLE`: the source cannot establish the required consistency guarantee.

These modes are not interchangeable.

A source snapshot does not establish cross-component atomicity.

## 4. EvidenceVerificationStatus

```python
class EvidenceVerificationStatus(str, Enum):
    CONFIRMED = "CONFIRMED"
    NOT_FOUND = "NOT_FOUND"
    STALE = "STALE"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `CONFIRMED`: the source established the requested evidence and reported consistency guarantee.
- `NOT_FOUND`: the authoritative source confirmed that the referenced object or evidence does not exist.
- `STALE`: the expected evidence or source revision no longer matches the authoritative source state.
- `UNAVAILABLE`: the source could not be queried successfully.
- `INCONSISTENT`: the source returned information that violates the expected identity, relationship, or version invariants.
- `UNKNOWN`: the outcome cannot currently be established.

`UNKNOWN` must not be interpreted as `NOT_FOUND`, `STALE`, or `CONFIRMED`.

## 5. EvidenceConsistencyRequirement

```python
@dataclass(frozen=True)
class EvidenceConsistencyRequirement:
    minimum_mode: EvidenceConsistencyMode
    require_current_source_revision: bool
    require_exact_evidence_version: bool
```

Rules:

1. The requirement is derived from the approved lifecycle policy and prerequisite definition.
2. A caller or agent cannot weaken the requirement.
3. `require_exact_evidence_version` means that the evidence must match the exact version required by the prerequisite.
4. `require_current_source_revision` means that the relevant source revision must be verified against the expected revision at the time of verification.
5. A weaker mode must never be silently accepted.
6. `UNVERIFIABLE` cannot satisfy a requirement that needs source consistency.

The policy implementation must define the required values for each evidence category.

## 6. EvidenceVerificationRequest

```python
@dataclass(frozen=True)
class EvidenceVerificationRequest:
    project_id: str
    prerequisite_code: str
    evidence_reference: LifecycleEvidenceReference
    expected_source_version: str | None
    expected_evidence_version: str | None
    consistency_requirement: EvidenceConsistencyRequirement
    correlation_id: str
```

Invariants:

- `project_id`, `prerequisite_code`, and `correlation_id` are required.
- The evidence reference must identify its authoritative source and object.
- Expected versions must not be inferred from timestamps.
- A missing expected version is permitted only where the prerequisite definition explicitly allows it.
- The request is read-only and does not authorize source mutation.

## 7. EvidenceVerificationResult

```python
@dataclass(frozen=True)
class EvidenceVerificationResult:
    status: EvidenceVerificationStatus
    source_component: str
    source_object_id: str
    evidence_id: str | None
    evidence_version: str | None
    observed_source_version: str | None
    consistency_mode: EvidenceConsistencyMode
    source_snapshot_reference: str | None
    observed_at: datetime
    error: PlatformError | None
```

Invariants:

1. `source_component` and `source_object_id` are required.
2. `observed_at` must be timezone-aware UTC.
3. `CONFIRMED` requires a reported consistency mode other than `UNVERIFIABLE`.
4. `NOT_FOUND`, `STALE`, `UNAVAILABLE`, `INCONSISTENT`, and `UNKNOWN` must not be treated as successful verification.
5. `source_snapshot_reference` is optional and opaque.
6. A source snapshot reference does not grant access or authorization.
7. The result must preserve the source's actual observed version.
8. An adapter must not fabricate a source version or consistency guarantee.

## 8. EvidenceSourceVerificationPort

```python
class EvidenceSourceVerificationPort(Protocol):

    def verify_evidence(
        self,
        request: EvidenceVerificationRequest,
    ) -> EvidenceVerificationResult:
        ...
```

This is a narrow read-only port used by WorkflowService.

Implementations are source-specific adapters.

The port must not expose internal repositories, database sessions, storage paths, or infrastructure-specific objects.

A source adapter must use the public application contract of its owning component.

## 9. LifecycleEvidenceReference Extension

The existing `LifecycleEvidenceReference` remains the canonical reference to external evidence.

Its existing fields retain their meanings:

- `evidence_id`: identity of the evidence.
- `source_component`: authoritative source component.
- `source_object_id`: identity of the source object.
- `source_version`: version associated with the observed evidence.
- `observed_at`: time at which the evidence was observed.

For evidence consistency evaluation, the corresponding `EvidenceVerificationResult` records the actual source revision and consistency mode.

The implementation must not overload `source_version` to represent two different version concepts.

Where necessary, the evidence reference may be extended additively with an explicit evidence-version field in a later compatible contract revision. The implementation must not reinterpret historical persisted values.

## 10. Evidence Evaluation Integration

`PrerequisiteEvaluator.evaluate()` must:

1. Resolve the applicable prerequisite definition.
2. Derive the consistency requirement from the assigned policy.
3. Query the appropriate evidence adapter.
4. Validate the returned identity and version information.
5. Compare the reported consistency mode with the required mode.
6. Map the verification result to the existing `PrerequisiteStatus`.
7. Preserve all relevant evidence references and verification metadata.
8. Return an explicit non-satisfied result when required evidence cannot be verified.

The mapping is:

| Verification result | Prerequisite result |
|---|---|
| CONFIRMED and guarantee satisfies policy | SATISFIED, subject to all other prerequisite rules |
| NOT_FOUND | NOT_SATISFIED |
| STALE | NOT_SATISFIED |
| UNAVAILABLE | UNAVAILABLE |
| INCONSISTENT | INCONSISTENT |
| UNKNOWN | UNKNOWN |
| CONFIRMED with insufficient guarantee | UNAVAILABLE or INCONSISTENT according to the source contract; never SATISFIED |

A source result alone does not establish that the complete prerequisite is satisfied. The evaluator must also apply identity, dependency, applicability, and lifecycle policy rules.

## 11. Final Verification Before Lifecycle Commit

The effective lifecycle transition must perform the required evidence verification again within its application flow.

The transition must not rely exclusively on a previous `LifecycleTransitionEvaluationResult`.

The final evidence snapshot must:

- Refer to the lifecycle version being evaluated.
- Refer to the assigned policy version.
- Preserve the exact evidence references.
- Preserve the source versions and consistency modes actually verified.
- Record the observation timestamps.
- Record the resulting prerequisite statuses.

If required evidence is stale, unavailable, inconsistent, unknown, or insufficiently verified, the transition must not be committed as permitted.

This final verification does not create a distributed transaction or lock external source records.

## 12. Source Change Events

Source change events are reevaluation triggers.

They must identify, as applicable:

- Source component.
- Source aggregate/object identity.
- Source revision.
- Event identity.
- Correlation and causation references.

Event handling must be idempotent.

An event must not directly establish a prerequisite status.

Upon receiving a relevant event, WorkflowService or WorkflowCoordinator must cause affected evidence to be reevaluated against its authoritative source.

A delayed or reordered event must not cause a newer observed source revision to be replaced by an older one.

The established Event Log and Outbox infrastructure must be reused.

## 13. Failure and Recovery

The implementation must preserve the distinction between:

- Known absence.
- Known stale evidence.
- Known inconsistency.
- Source unavailability.
- Unknown verification outcome.

A timeout must not be interpreted as evidence absence or evidence validity.

Recovery must perform a new authoritative verification.

A previous successful result must not be reused as proof that the source remains current.

No blind retries may convert an unknown result into success.

## 14. Persistence and Audit

The evidence snapshot and lifecycle operation must retain sufficient information to reconstruct the decision.

At minimum, the persisted evidence evaluation must preserve:

- Prerequisite identity.
- Verification status.
- Source component and object identity.
- Evidence identity and version.
- Observed source version.
- Consistency mode.
- Observation timestamp.
- Policy reference.
- Evidence dependency references.

The evidence snapshot is immutable after the lifecycle operation commits.

The snapshot must not duplicate full source records or sensitive content.

## 15. Resolution of Base-Interface Clarification 29.2

Section 29.2 is resolved at the contract level by:

1. Defining explicit consistency modes.
2. Defining typed verification outcomes.
3. Establishing a narrow source-verification port.
4. Preserving source and evidence version identity.
5. Requiring policy-defined consistency guarantees.
6. Requiring final verification during effective lifecycle operations.
7. Defining event-driven invalidation and authoritative reevaluation.
8. Explicitly prohibiting claims of global cross-component atomicity.

Source-specific adapter implementations and the exact policy-to-consistency mapping remain implementation work.

## 16. Compatibility

This amendment supplements `workflow-service-interface.md` v0.3.

It does not replace existing contracts or change the lifecycle transition matrix.

Any future incompatible changes to the public evidence model require a new interface version.

## 17. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines evidence consistency modes, verification contracts, source adapter port, final verification, and event-driven invalidation. |