# WorkflowService — Test Strategy Consolidation Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-test-strategy-consolidation-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

---

## 1. Purpose

This amendment consolidates the approved test strategy and subsequent test strategy amendments for WorkflowService.

Its purpose is to establish a coherent testing baseline that:

- Integrates all approved test coverage extensions.
- Clarifies the authority and precedence of the base strategy and its amendments.
- Ensures that the approved lifecycle and interface contracts are covered.
- Identifies cross-cutting test requirements.
- Establishes traceability between implementation requirements and test coverage.
- Defines the conditions required before WorkflowService can be considered adequately validated.

This amendment does not replace the base test strategy or the individual approved amendments.

It does not modify WP-01 through WP-17 or introduce new lifecycle behavior.

## 2. Test documentation authority and precedence

The WorkflowService test documentation consists of:

1. The base test strategy.
2. Approved test strategy amendments.
3. The approved architecture and interface documents that define the behavior being tested.

The following rules apply:

1. The base test strategy defines the original test coverage baseline.
2. An approved test amendment supplements or refines the baseline within its declared scope.
3. Where an approved amendment introduces additional requirements, its test cases are mandatory.
4. Historical omissions in the base strategy do not invalidate subsequently approved coverage.
5. A test must verify the current approved contract, not an obsolete interpretation of an earlier document.
6. Contradictory test expectations must be resolved against the approved architecture and interface contracts.
7. Proposed test documents do not override approved test requirements.

The test strategy must be interpreted as one integrated specification.

## 3. Approved test strategy amendments

The following amendments are part of the current WorkflowService test baseline.

| Subject | Approved test document | Version |
|---|---|---|
| Simultaneous condition reconciliation | `workflow-service-condition-reconciliation-test-strategy-amendment.md` | 0.2 |
| Evidence consistency | `workflow-service-evidence-consistency-test-strategy-amendment.md` | 0.1 |
| Conditional prerequisite configuration | `workflow-service-conditional-prerequisite-configuration-test-strategy-amendment.md` | 0.1 |
| Blocker registration and resolution | `workflow-service-blocker-integration-test-strategy-amendment.md` | 0.1 |
| Policy migration compatibility | `workflow-service-policy-migration-compatibility-test-strategy-amendment.md` | 0.1 |
| Lifecycle initialization coordination | `workflow-service-lifecycle-initialization-coordination-test-strategy-amendment.md` | 0.1 |
| History retention | `workflow-service-history-retention-test-strategy-amendment.md` | 0.1 |
| Unit of Work implementation | `workflow-service-unit-of-work-implementation-test-strategy-amendment.md` | 0.1 |
| Operation outcome serialization | `workflow-service-operation-outcome-serialization-test-strategy-amendment.md` | 0.1 |

These documents remain independently maintained and authoritative within their respective scopes.

Their detailed test cases, identifiers, traceability tables, and acceptance criteria must not be duplicated or independently redefined by this consolidation.

## 4. Integrated test coverage

The combined test strategy must provide coverage across the following areas.

### 4.1 Lifecycle behavior

The base strategy and approved lifecycle amendments must cover:

- Initial lifecycle creation.
- Sequential phase progression.
- Prohibited backward transitions and phase skipping.
- Operational status transitions.
- Terminal statuses.
- Phase/status invariants.
- Pause and resumption.
- Completion and cancellation.
- Controlled lifecycle corrections.

Tests must use the approved lifecycle decisions WP-01 through WP-17.

### 4.2 Prerequisites and configuration

Coverage must include:

- Mandatory prerequisites.
- Conditional prerequisites.
- Policy-defined applicability.
- Configuration precedence.
- Structural and semantic validation.
- Configuration activation.
- Immutable effective configuration snapshots.
- Configuration changes during ongoing operations.
- Policy migration compatibility.

Tests must verify that agents cannot independently introduce, weaken, or waive lifecycle prerequisites.

### 4.3 Evidence and approvals

Coverage must include:

- Exact artifact identity and version.
- Evidence freshness.
- Evidence invalidation.
- Cross-component evidence consistency.
- Final evidence verification.
- Approval state and identity.
- Approval association with the exact artifact version.
- Source unavailability and inconsistent responses.
- Changes occurring during lifecycle evaluation.

A successful earlier evaluation must not be treated as permanent authorization for a later transition.

### 4.4 Blockers and condition reconciliation

Coverage must include:

- Authoritative source verification.
- Project-level blocker classification.
- Blocker registration and resolution.
- Multiple independent blockers.
- Task-level versus project-level blocker distinctions.
- Event-driven reevaluation.
- Simultaneous approval and blocker conditions.
- Atomic composed reconciliation.

Tests must verify that:

- Events trigger verification but do not establish truth.
- Source components retain ownership of their business conditions.
- WorkflowService owns project-level blocker records.
- Approval and blocker conditions remain independently recorded.
- Direct transitions between `WAITING_APPROVAL` and `BLOCKED` are prohibited.
- Intermediate `ACTIVE` during composed reconciliation is never committed or exposed.

### 4.5 Initialization coordination

Coverage must include the coordination between project creation and lifecycle initialization.

Tests must distinguish:

- Confirmed project creation.
- Failed project creation.
- Unknown project creation outcome.
- Successful lifecycle initialization.
- Failed lifecycle initialization.
- Unknown initialization outcome.
- Duplicate and concurrent requests.
- Event-driven coordination and recovery.

Tests must not assume a cross-component transaction between ProjectService and WorkflowService.

### 4.6 Persistence and history

Coverage must include:

- WorkflowUnitOfWork lifecycle.
- Repository transaction participation.
- Atomic state and history persistence.
- Operation outcome persistence.
- Policy and evidence references.
- Blocker persistence.
- Outbox intent.
- Immutable history.
- Retention behavior.
- Query ordering and pagination.
- Recovery after interruption.

The implementation must preserve the approved local transaction boundary.

### 4.7 Operation outcomes and recovery

Coverage must include:

- Typed operation outcomes.
- Serialization and deserialization.
- Round-trip persistence.
- Schema compatibility.
- Operation identity preservation.
- Idempotency.
- Optimistic concurrency.
- Unknown commit outcomes.
- Recovery after response loss.
- Recovery after process interruption.
- Prevention of duplicate side effects.

`UNKNOWN` must remain distinguishable from confirmed success and confirmed failure.

## 5. Cross-cutting test requirements

The following requirements apply to every relevant test level and amendment.

### 5.1 Ownership boundaries

Tests must verify that:

- WorkflowService owns project lifecycle state.
- WorkflowCoordinator coordinates logical workflow progression.
- Orchestrator retains effective authorization authority.
- ApprovalService owns approval decisions.
- TaskService owns task state.
- ArtifactRepository owns artifact creation, versioning, and storage.
- Configuration Management owns configuration resolution and activation.
- Event Infrastructure owns event delivery and consumer processing.

WorkflowService must not bypass public component contracts or directly access another component's persistence.

### 5.2 Evidence and uncertainty

Tests must distinguish:

- Confirmed satisfaction.
- Confirmed non-satisfaction.
- Missing information.
- Unavailable information.
- Inconsistent information.
- Unknown outcomes.

Uncertainty must never be converted into a positive result by default.

### 5.3 Transaction consistency

For each applicable state-changing operation, tests must verify that the required local records are persisted consistently.

Where applicable, this includes:

- Lifecycle state and version.
- History.
- Operation outcome.
- Policy assignment.
- Evidence references.
- Blocker records.
- Outbox intent.

Tests must distinguish confirmed rollback from uncertain commit outcomes.

### 5.4 Concurrency and idempotency

Tests must verify:

- Optimistic lifecycle version checks.
- Stale request rejection.
- Concurrent operation serialization.
- Idempotency-key reuse.
- Duplicate request handling.
- Duplicate event handling.
- Delayed and out-of-order event processing.
- Recovery without duplicate effects.

### 5.5 Authorization and security

Tests must verify that:

- State-changing operations require trusted authorization context.
- Agents cannot authorize their own operations.
- Public request fields cannot establish trusted identity.
- Authorization cannot be bypassed through integration events.
- Unauthorized operations do not mutate lifecycle state.
- Sensitive information is not exposed in errors, history, or diagnostics.

## 6. Public interface test alignment

The test baseline must cover every public WorkflowService operation defined by:

`docs/04-specifications/workflow-service-interface.md` v0.3

and its approved amendments.

In particular, the approved reconciliation interface amendment adds:

`reconcile_operational_status`

The test strategy must include the operation's contract, authorization, idempotency, evidence verification, atomicity, event integration, concurrency, and recovery requirements.

The corresponding detailed tests remain defined in:

`docs/05-quality/workflow-service-condition-reconciliation-test-strategy-amendment.md` v0.2

The consolidated test baseline must not treat an operation as adequately covered merely because its request and response types have been tested. Its behavioral and persistence guarantees must also be verified.

## 7. Test levels and execution responsibilities

The existing test levels remain applicable:

| Test level | Primary responsibility |
|---|---|
| Unit | Domain rules, validation, application-service behavior |
| Contract | Public interfaces, types, results, dependency boundaries |
| Persistence | Repositories, transactions, history, Outbox, recovery |
| Integration | WorkflowService with contract-compatible dependencies |
| System | Complete lifecycle scenarios through public interfaces |
| Non-functional | Relevant performance, concurrency, reliability, and security properties |

The individual amendments may define additional specialized test groups.

Those groups must be integrated into the appropriate test levels without changing their established ownership.

### 7.1 Dependency test doubles

External components may be represented by controlled fakes or contract-compatible test implementations.

Tests must verify WorkflowService behavior through public ports.

A fake must preserve the relevant dependency contract, including its failure and uncertainty semantics.

A test must not pass by relying on behavior that the real dependency contract does not guarantee.

### 7.2 ArtifactRepository contract dependency

The current ArtifactRepository interface document must be approved and its compatibility with WorkflowService verified before its contract tests can be treated as final.

Until then, tests using that dependency must clearly identify any provisional assumptions.

The distinction between artifact version, current artifact version, and metadata version must be preserved.

## 8. Traceability and regression requirements

The implementation test suite must maintain traceability between:

1. Approved lifecycle requirements.
2. Architecture and interface contracts.
3. Individual test strategy documents.
4. Implemented test cases.
5. Actual execution results.

The existing test identifiers in the approved amendments must be preserved.

The consolidation does not renumber or replace those identifiers.

A change to an approved lifecycle or interface contract must trigger an impact assessment of:

- Existing unit tests.
- Contract tests.
- Persistence tests.
- Integration tests.
- System scenarios.
- Related amendment-specific tests.

No approved requirement may silently lose test coverage during implementation or refactoring.

## 9. Validation completion criteria

WorkflowService must not be considered validated merely because its test strategy documents have been approved.

Validation requires evidence that:

1. The required test cases have been implemented.
2. The relevant test suites have been executed.
3. Results have been recorded.
4. Failures have been analyzed and resolved or explicitly accepted through the applicable process.
5. Regression tests have been executed after relevant changes.
6. Critical persistence, authorization, concurrency, and recovery guarantees have been verified.
7. No unresolved test failure invalidates an approved lifecycle or interface contract.
8. Test results are traceable to the corresponding implementation and contract versions.

A planned test, an implemented test, and an executed test are three different states and must be reported separately.

## 10. Scope and compatibility

This amendment:

- Does not replace the base WorkflowService test strategy.
- Does not replace or merge the individual approved test amendments.
- Does not change WP-01 through WP-17.
- Does not introduce new lifecycle behavior.
- Does not transfer responsibilities between components.
- Does not redefine the detailed test cases already approved.
- Does not claim that tests have been implemented or executed.
- Does not establish that WorkflowService is already validated.

The base test strategy remains version 0.2.

This document supplements it and establishes the integrated test documentation baseline.

## 11. Conclusion

The WorkflowService test strategy must be treated as a unified set of approved test requirements.

The base strategy defines the original coverage, while the approved amendments provide the additional detailed coverage required by subsequent architectural and interface decisions.

Implementation and validation must preserve the complete coverage set, including ownership boundaries, evidence consistency, atomicity, concurrency, idempotency, authorization, and recovery.

Approval of this consolidation establishes documentation alignment. It does not establish implementation readiness or successful test execution by itself.

## 12. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Consolidates the approved WorkflowService test strategy and its amendments, establishes integrated coverage and traceability requirements, and defines validation completion criteria. |