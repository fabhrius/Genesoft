# ApprovalService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** ApprovalService Test Strategy  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal  
**Destination:** `docs/05-quality/approval-service-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the ApprovalService component.

The objective is to verify that ApprovalService:

- Creates approval requests correctly.
- Associates every approval request with an exact artifact version.
- Preserves approval request and decision history.
- Records only valid human decisions.
- Enforces the defined approval lifecycle.
- Supports safe approval retrieval and listing.
- Enforces optimistic concurrency.
- Prevents duplicate logical operations through idempotency.
- Handles concurrent decision attempts safely.
- Publishes approval events consistently through the existing Transactional Outbox infrastructure.
- Handles persistence failures and uncertain outcomes.
- Recovers interrupted operations without duplicating logical effects.
- Preserves the responsibility boundaries established by the platform architecture.

The strategy covers normal operation, validation failures, concurrency, persistence, recovery, security, integration and complete approval workflows.

### 1.1 Scope

The tests cover the public ApprovalService interface and its internal application components.

They also verify its interactions with:

- ProjectService.
- Artifact management.
- Orchestrator.
- WorkflowCoordinator.
- WorkflowService.
- EventPublisher and the existing Event Log / Transactional Outbox infrastructure.
- SQLite persistence.

### 1.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Project creation and project business rules: `ProjectService`.
- Artifact content, version creation and artifact lifecycle: artifact-management component.
- Platform-wide authentication and authorization policies: authentication boundary and `Orchestrator`.
- Project lifecycle transitions: `WorkflowService`.
- Workflow progression: `WorkflowCoordinator`.
- Task management and task lifecycle: `TaskService`.
- Event persistence, delivery and consumer tracking infrastructure.
- User interface rendering and interaction details.
- External identity-provider behavior.

ApprovalService tests may verify the contracts with these components, but must not duplicate their internal test suites.

---

## 2. Testing Objectives

The strategy must demonstrate that:

1. Approval requests are created only with valid project and artifact references.
2. Each approval request identifies one exact artifact version.
3. Every new approval starts in `PENDING`.
4. Only supported human decisions can change a pending approval.
5. A decision is applied only once.
6. A confirmed decision cannot be overwritten.
7. Concurrent decisions cannot produce contradictory results.
8. Optimistic concurrency prevents stale updates.
9. Requester and human decision-maker identities are obtained through trusted contexts.
10. Agent recommendations cannot become human decisions.
11. Duplicate requests do not create duplicate approval records.
12. Duplicate decisions do not create duplicate logical transitions.
13. Event publication intent is persisted consistently with approval changes.
14. Unknown outcomes are not interpreted as confirmed failures.
15. Recovery preserves confirmed decisions and reconciles incomplete operations.
16. Historical approval information remains immutable and traceable.
17. ApprovalService does not duplicate authorization, artifact, project or workflow responsibilities.

---

## 3. Testing Principles

The test strategy follows these principles:

1. **Contract-first testing:** Public interface behavior must be tested independently of implementation details.
2. **Deterministic execution:** Automated tests must not depend on live LLM responses, external identity providers or nondeterministic timing.
3. **Explicit state transitions:** Every permitted and prohibited transition must be tested.
4. **Immutable history:** Tests must verify that confirmed decisions and historical records cannot be silently rewritten.
5. **Exact artifact binding:** Tests must verify that approval applies only to the requested artifact version.
6. **Concurrency safety:** Simultaneous decisions must not overwrite one another.
7. **Idempotency:** Duplicate logical operations must not create duplicate effects.
8. **Uncertain outcomes:** Unknown persistence or operation outcomes must be tested explicitly.
9. **Transactional consistency:** Approval state, history, operation records and Outbox intent must remain consistent.
10. **Security boundaries:** Tests must verify that only the trusted human decision path can record decisions.
11. **Responsibility isolation:** Tests must verify that business rules are enforced by their owning components.
12. **Failure injection:** Persistence and dependency failures must be simulated systematically.
13. **No unsafe retries:** Tests must prove that uncertain operations are reconciled before any potentially duplicating action.
14. **Observable behavior:** Operation identifiers, correlation information and relevant diagnostic data must be preserved.

---

## 4. Test Levels and Organization

### 4.1 Test levels

| Level | Objective |
|---|---|
| Contract | Verify public data structures, method signatures and invariants. |
| Unit | Verify validation, lifecycle transitions and application rules. |
| Component | Verify interactions between ApprovalService internal components. |
| Persistence | Verify actual SQLite behavior and transactional consistency. |
| Integration | Verify interactions with platform services and event infrastructure. |
| Concurrency | Verify simultaneous requests, decisions and optimistic locking. |
| Recovery | Verify reconciliation after interruption and uncertain outcomes. |
| Security | Verify trusted identity and authorization boundaries. |
| Architecture | Verify dependency direction and responsibility ownership. |
| System | Verify complete approval workflows through the authorized platform path. |

### 4.2 Test doubles

Unit and component tests should use controlled implementations of:

- `FakeProjectService`.
- `FakeArtifactVersionReader`.
- `FakeApprovalRepository`.
- `FakeApprovalHistoryRepository`.
- `FakeApprovalOperationRepository`.
- `FakeEventPublisher`.
- `FakeClock`.
- `FakeIdentifierProvider`.
- Controlled authorization-context providers.

Test doubles must support:

- Successful operations.
- Missing projects.
- Missing artifacts.
- Missing artifact versions.
- Project/artifact mismatches.
- Artifacts unavailable for review.
- Duplicate identifiers.
- Stale versions.
- Concurrent modifications.
- Persistence failures.
- Transaction rollback.
- Event publication failures.
- Interrupted operations.
- Unknown operation outcomes.
- Duplicate operation submissions.
- Conflicting idempotency keys.

A fake repository must preserve the same semantics as the real repository.

In particular, it must distinguish:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

A fake must not silently convert these outcomes into generic success or failure values.

### 4.3 Test data

Tests should use deterministic identifiers and timestamps.

A canonical fixture set should include:

| Fixture | Description |
|---|---|
| APR-001 | Valid pending approval for artifact version 1. |
| APR-002 | Valid pending approval for artifact version 2. |
| APR-003 | Approval already approved. |
| APR-004 | Approval already rejected. |
| APR-005 | Approval with changes requested. |
| APR-006 | Approval referencing a nonexistent project. |
| APR-007 | Approval referencing a nonexistent artifact. |
| APR-008 | Approval referencing a nonexistent artifact version. |
| APR-009 | Approval with artifact/project mismatch. |
| APR-010 | Approval with invalid or unavailable artifact version. |
| APR-011 | Approval with stale expected version. |
| APR-012 | Approval with an existing operation outcome marked UNKNOWN. |

Test identities should distinguish:

- A valid requester.
- Another requester.
- A valid human decision-maker.
- A different human decision-maker.
- An agent identity.
- An untrusted or malformed identity.

Tests must not depend on real user accounts.

---

## 5. Contract Tests

### 5.1 Enumerations

Verify all values and semantics of:

- `ApprovalStatus`.
- `ApprovalDecision`.
- `ApprovalOperationStatus`.
- `ApprovalRepositoryUpdateStatus`.
- `ApprovalOperationType`.

Verify that:

- Every documented value exists.
- No undocumented value is silently accepted.
- Decision-to-status mapping is deterministic.
- Terminal statuses cannot be confused with operation outcomes.
- `UNKNOWN` is distinct from `FAILED`.
- Repository outcomes remain distinct.

### 5.2 ApprovalSnapshot

Verify:

- All required fields are present.
- `approval_id` is non-empty.
- `project_id` is non-empty.
- `artifact_id` is non-empty.
- `artifact_version` is non-empty.
- `reason` and `summary` are valid.
- `requested_by` is non-empty.
- `requested_at` is valid.
- `version` is positive.
- `PENDING` has no decision information.
- Decided statuses have a corresponding decision.
- Decided statuses have a valid `decided_by`.
- Decided statuses have a valid `decided_at`.
- The decision matches the resulting status.
- Optional comments are represented correctly.
- The snapshot is immutable.
- Artifact references cannot be changed after creation.

### 5.3 ApprovalCreationRequest

Verify:

- Valid creation requests are accepted.
- Missing project identifiers are rejected.
- Missing artifact identifiers are rejected.
- Missing artifact versions are rejected.
- Empty reasons are rejected.
- Empty summaries are rejected.
- Invalid field types are rejected.
- Artifact content cannot be supplied as an alternative to an artifact reference.
- A proposed approval decision cannot be included in the creation request.
- A human decision-maker identity cannot be supplied through the creation request.

### 5.4 ApprovalDecisionRequest

Verify:

- A valid approval identifier is required.
- `expected_version` must be positive.
- A supported decision is required.
- Unsupported decision values are rejected.
- Optional comments are handled correctly.
- A decision-maker identity cannot be supplied through this request.
- Artifact references cannot be modified through this request.
- The request is immutable.

### 5.5 ApprovalListQuery

Verify:

- Default status filtering returns pending approvals.
- Explicit status filters are respected.
- Multiple statuses are handled correctly.
- Duplicate statuses are rejected or normalized according to the contract.
- Empty status filters mean no status restriction.
- Project filters are respected.
- Artifact filters are respected.
- Requester filters are respected.
- Invalid limits are rejected.
- Maximum page size is enforced.
- Cursor values are treated as opaque.
- Invalid cursors are rejected safely.

### 5.6 ApprovalListResult

Verify:

- The result contains immutable approval snapshots.
- Every snapshot satisfies the query filters.
- `next_cursor=None` represents the end of the available result set.
- A valid next cursor is provided when more results exist.
- Stable ordering is preserved.
- Pagination does not expose internal database implementation details.

### 5.7 ApprovalRequestMetadata

Verify:

- `correlation_id` is required.
- `idempotency_key` is required for mutating operations.
- `causation_id` is optional.
- Empty identifiers are rejected.
- Metadata is immutable.
- Metadata does not grant authorization.
- Correlation and causation identifiers are propagated correctly.

### 5.8 Trusted contexts

Verify:

- `ApprovalRequesterContext` requires a valid requester identity.
- `ApprovalDecisionContext` requires a valid human actor identity.
- `ApprovalDecisionContext` requires an authorization reference.
- Missing or malformed contexts are rejected.
- An agent identity cannot substitute for a human decision context.
- A request body cannot override the trusted context.
- Technical `ExecutionContext` is not interpreted as a human identity.
- Context objects are immutable.

### 5.9 ApprovalOperationResult

Verify:

- `SUCCESS` includes the resulting approval snapshot.
- `REJECTED` includes an appropriate error.
- `FAILED` includes an appropriate error.
- `UNKNOWN` preserves the operation identifier.
- `UNKNOWN` is not interpreted as a confirmed failure.
- A successful idempotent duplicate returns the established result.
- A later approval state change does not rewrite a previously returned operation result.
- An operation cannot report success before required persistence is confirmed.

### 5.10 ApprovalOperationSnapshot

Verify:

- Operation identifiers are non-empty.
- Idempotency keys are preserved.
- Operation types are valid.
- Operation status is valid.
- Associated approval identifiers are optional only when creation is not yet confirmed.
- Timestamps are valid.
- Unknown operations remain identifiable for recovery.

---

## 6. Approval Creation Tests

### 6.1 Successful creation

| ID | Test | Expected result |
|---|---|---|
| APR-UT-001 | Create approval with valid references | Approval created |
| APR-UT-002 | Create approval with valid requester context | Requester identity preserved |
| APR-UT-003 | Create approval with valid project | Project reference accepted |
| APR-UT-004 | Create approval with valid artifact | Artifact reference accepted |
| APR-UT-005 | Create approval with exact artifact version | Exact version preserved |
| APR-UT-006 | Create approval with valid reason and summary | Content preserved |
| APR-UT-007 | Verify initial status | `PENDING` |
| APR-UT-008 | Verify initial decision | `None` |
| APR-UT-009 | Verify initial decision-maker | `None` |
| APR-UT-010 | Verify initial version | Version is `1` |
| APR-UT-011 | Verify request timestamp | Deterministic timestamp is stored |
| APR-UT-012 | Verify operation identifier | Operation is traceable |

### 6.2 Invalid creation requests

| ID | Test | Expected result |
|---|---|---|
| APR-UT-013 | Missing project identifier | `APPROVAL_INVALID_REQUEST` |
| APR-UT-014 | Missing artifact identifier | `APPROVAL_INVALID_REQUEST` |
| APR-UT-015 | Missing artifact version | `APPROVAL_INVALID_REQUEST` |
| APR-UT-016 | Empty reason | Request rejected |
| APR-UT-017 | Empty summary | Request rejected |
| APR-UT-018 | Missing requester context | Request rejected |
| APR-UT-019 | Empty requester identity | Request rejected |
| APR-UT-020 | Invalid field types | Request rejected |
| APR-UT-021 | Attempt to include artifact content | Contract violation rejected |
| APR-UT-022 | Attempt to include proposed decision | Contract violation rejected |
| APR-UT-023 | Attempt to supply human decision-maker identity | Contract violation rejected |
| APR-UT-024 | Invalid metadata | Request rejected |

### 6.3 Project and artifact validation

| ID | Test | Expected result |
|---|---|---|
| APR-UT-025 | Referenced project does not exist | `APPROVAL_PROJECT_NOT_FOUND` |
| APR-UT-026 | Artifact does not exist | `APPROVAL_ARTIFACT_NOT_FOUND` |
| APR-UT-027 | Artifact version does not exist | `APPROVAL_ARTIFACT_VERSION_NOT_FOUND` |
| APR-UT-028 | Artifact belongs to another project | `APPROVAL_ARTIFACT_PROJECT_MISMATCH` |
| APR-UT-029 | Artifact version is unavailable for review | `APPROVAL_ARTIFACT_NOT_AVAILABLE` |
| APR-UT-030 | Artifact validation dependency unavailable | Controlled dependency error |
| APR-UT-031 | Project validation dependency unavailable | Controlled dependency error |
| APR-UT-032 | Artifact version changes after validation | Stored reference remains the originally validated exact version |
| APR-UT-033 | Another version exists for the same artifact | Requested version is preserved |
| APR-UT-034 | Artifact content is unavailable after request creation | Historical approval remains retrievable |

Tests must verify that ApprovalService uses the authoritative project and artifact dependencies.

They must not reproduce project or artifact business rules internally.

---

## 7. Approval Retrieval and Listing Tests

### 7.1 Retrieval

| ID | Test | Expected result |
|---|---|---|
| APR-UT-035 | Retrieve an existing pending approval | Correct snapshot returned |
| APR-UT-036 | Retrieve an approved approval | Correct final state returned |
| APR-UT-037 | Retrieve a rejected approval | Correct final state returned |
| APR-UT-038 | Retrieve an approval with changes requested | Correct final state returned |
| APR-UT-039 | Retrieve nonexistent approval | `None` |
| APR-UT-040 | Verify retrieval does not modify state | State unchanged |
| APR-UT-041 | Verify retrieval preserves exact artifact version | Original reference returned |
| APR-UT-042 | Verify retrieval preserves history references | History remains available |

### 7.2 Listing and filtering

| ID | Test | Expected result |
|---|---|---|
| APR-UT-043 | List approvals without explicit query | Pending approvals returned |
| APR-UT-044 | Filter by project | Only matching project records returned |
| APR-UT-045 | Filter by artifact | Only matching artifact records returned |
| APR-UT-046 | Filter by requester | Only matching requester records returned |
| APR-UT-047 | Filter by `PENDING` | Only pending approvals returned |
| APR-UT-048 | Filter by `APPROVED` | Only approved approvals returned |
| APR-UT-049 | Filter by multiple statuses | All matching statuses returned |
| APR-UT-050 | Use empty status filter | All authorized statuses considered |
| APR-UT-051 | Combine multiple filters | All filters are applied |
| APR-UT-052 | Request an invalid page size | Request rejected |
| APR-UT-053 | Request a page above maximum size | Maximum page size enforced |
| APR-UT-054 | Request results with no matches | Empty result returned |
| APR-UT-055 | Retrieve the next page | Correct next page returned |
| APR-UT-056 | Use an invalid cursor | Controlled error |
| APR-UT-057 | Verify stable ordering | Deterministic ordering preserved |
| APR-UT-058 | Verify tie-breaking by approval identifier | Deterministic result |
| APR-UT-059 | Insert a new record between page requests | Subsequent page remains valid under documented pagination semantics |
| APR-UT-060 | Verify query does not modify approvals | State unchanged |

### 7.3 Authorized query scope

Verify:

- A caller cannot retrieve an approval outside its authorized scope.
- A caller cannot list approvals for an unauthorized project.
- An empty or missing scope does not imply unrestricted access.
- Filtering cannot be used to bypass authorization.
- Pagination cursors cannot expand access to records outside the original authorized scope.
- Unauthorized access produces the appropriate controlled result.

The authorization decision belongs to the platform authorization path. ApprovalService tests verify enforcement of the supplied authorized scope, not the full authorization policy.

---

## 8. Decision Recording Tests

### 8.1 Successful decisions

| ID | Test | Expected result |
|---|---|---|
| APR-UT-061 | Approve a pending approval | Status becomes `APPROVED` |
| APR-UT-062 | Reject a pending approval | Status becomes `REJECTED` |
| APR-UT-063 | Request changes for a pending approval | Status becomes `CHANGES_REQUESTED` |
| APR-UT-064 | Verify approved decision | `APPROVE` preserved |
| APR-UT-065 | Verify rejected decision | `REJECT` preserved |
| APR-UT-066 | Verify changes decision | `REQUEST_CHANGES` preserved |
| APR-UT-067 | Verify decision-maker identity | Trusted human identity preserved |
| APR-UT-068 | Verify decision timestamp | Correct timestamp persisted |
| APR-UT-069 | Verify decision comments | Comments preserved |
| APR-UT-070 | Verify omitted comments | `None` preserved |
| APR-UT-071 | Verify approval version increment | Version increases by one |
| APR-UT-072 | Verify operation identifier | Decision operation is traceable |
| APR-UT-073 | Verify artifact reference after decision | Exact reference remains unchanged |

### 8.2 Invalid decisions

| ID | Test | Expected result |
|---|---|---|
| APR-UT-074 | Decision for nonexistent approval | `APPROVAL_NOT_FOUND` |
| APR-UT-075 | Decision for already approved approval | `APPROVAL_NOT_PENDING` |
| APR-UT-076 | Decision for already rejected approval | `APPROVAL_NOT_PENDING` |
| APR-UT-077 | Decision for changes-requested approval | `APPROVAL_NOT_PENDING` |
| APR-UT-078 | Unsupported decision | `APPROVAL_INVALID_DECISION` |
| APR-UT-079 | Missing decision context | `APPROVAL_DECISION_CONTEXT_MISSING` |
| APR-UT-080 | Missing human actor identity | Decision rejected |
| APR-UT-081 | Missing authorization reference | Decision rejected |
| APR-UT-082 | Malformed trusted identity | Decision rejected |
| APR-UT-083 | Missing expected version | Request rejected |
| APR-UT-084 | Non-positive expected version | Request rejected |
| APR-UT-085 | Empty approval identifier | Request rejected |
| APR-UT-086 | Invalid comments | Request rejected according to contract limits |
| APR-UT-087 | Decision context differs from untrusted request identity | Trusted context takes precedence |
| APR-UT-088 | Attempt to change artifact reference through decision | Request rejected |

### 8.3 Terminal-state protection

Verify:

- `APPROVED` cannot return to `PENDING`.
- `REJECTED` cannot return to `PENDING`.
- `CHANGES_REQUESTED` cannot return to `PENDING`.
- An approval cannot be reopened through `record_decision`.
- A new review requires a new approval identifier.
- A new review does not modify the earlier approval.
- A later decision cannot overwrite a confirmed decision.
- A duplicate decision cannot create a second history transition.

---

## 9. Lifecycle and State-Transition Tests

The complete transition matrix must be tested.

| Current status | Requested operation | Expected result |
|---|---|---|
| Nonexistent | Create valid request | `PENDING` |
| `PENDING` | `APPROVE` | `APPROVED` |
| `PENDING` | `REJECT` | `REJECTED` |
| `PENDING` | `REQUEST_CHANGES` | `CHANGES_REQUESTED` |
| `APPROVED` | `APPROVE` | Rejected |
| `APPROVED` | `REJECT` | Rejected |
| `APPROVED` | `REQUEST_CHANGES` | Rejected |
| `REJECTED` | `APPROVE` | Rejected |
| `REJECTED` | `REJECT` | Rejected |
| `REJECTED` | `REQUEST_CHANGES` | Rejected |
| `CHANGES_REQUESTED` | `APPROVE` | Rejected |
| `CHANGES_REQUESTED` | `REJECT` | Rejected |
| `CHANGES_REQUESTED` | `REQUEST_CHANGES` | Rejected |

Additional tests must verify:

- The decision-to-status mapping is consistent.
- The decision and resulting status are persisted together.
- The history records the same resulting status.
- The event type corresponds to the confirmed decision.
- No state transition is produced by an invalid request.
- No state transition is produced by a failed authorization attempt.

---

## 10. Idempotency Tests

### 10.1 Approval creation idempotency

| ID | Test | Expected result |
|---|---|---|
| APR-UT-089 | Create approval with a new idempotency key | One approval created |
| APR-UT-090 | Repeat equivalent creation with same key | Existing outcome returned |
| APR-UT-091 | Repeat creation with same key and same request | No duplicate approval |
| APR-UT-092 | Reuse key with different project | Conflict rejected |
| APR-UT-093 | Reuse key with different artifact | Conflict rejected |
| APR-UT-094 | Reuse key with different artifact version | Conflict rejected |
| APR-UT-095 | Reuse key with different reason or summary | Conflict rejected |
| APR-UT-096 | Create approval for a different legitimate review cycle | New approval permitted with new identity |
| APR-UT-097 | Create approvals for different artifact versions | References remain distinct |
| APR-UT-098 | Concurrent equivalent creation requests | One logical approval created |

### 10.2 Decision idempotency

| ID | Test | Expected result |
|---|---|---|
| APR-UT-099 | Record decision with a new idempotency key | Decision recorded |
| APR-UT-100 | Repeat identical decision with same key | Established outcome returned |
| APR-UT-101 | Repeat decision after response loss | No second transition |
| APR-UT-102 | Reuse decision key with different decision | Conflict rejected |
| APR-UT-103 | Reuse decision key with different approval | Conflict rejected |
| APR-UT-104 | Reuse decision key with different comments | Conflict rejected |
| APR-UT-105 | Submit same decision with a different key after confirmation | Rejected because approval is no longer pending |
| APR-UT-106 | Submit conflicting decision with a different key | Rejected |
| APR-UT-107 | Submit duplicate decisions concurrently | One logical decision recorded |
| APR-UT-108 | Verify operation identity remains stable | Original operation identifier returned |

### 10.3 Idempotency persistence

Verify:

- Idempotency records survive application restart.
- Idempotency records survive repository reload.
- Operation type participates in idempotency scope.
- Incompatible key reuse is detected.
- The same key cannot create two approvals concurrently.
- A decision cannot be applied twice because of concurrent duplicate requests.
- Unknown operations retain their idempotency information.
- Records associated with unknown outcomes are not removed prematurely.

### 10.4 Idempotency fingerprint

Tests must verify the implemented stable request fingerprint algorithm once defined.

The fingerprint must account for all fields that determine the logical operation.

It must not depend on:

- Python object identity.
- Dictionary insertion order.
- Process-local memory.
- Random serialization output.
- Mutable external state.

---

## 11. Optimistic Concurrency Tests

### 11.1 Repository update outcomes

Verify all `ApprovalRepositoryUpdateStatus` values:

- `UPDATED`.
- `UNCHANGED`.
- `NOT_FOUND`.
- `VERSION_MISMATCH`.

Verify that:

- `UPDATED` indicates an effective persisted update.
- `UNCHANGED` does not increment the version.
- `NOT_FOUND` does not modify state.
- `VERSION_MISMATCH` does not modify state.
- The repository distinguishes missing records from stale versions.
- Conditional updates are atomic.
- Concurrent writes cannot both succeed using the same expected version.

### 11.2 Decision concurrency

| ID | Test | Expected result |
|---|---|---|
| APR-UT-109 | Submit decision with current version | Decision accepted |
| APR-UT-110 | Submit decision with stale version | Controlled version conflict |
| APR-UT-111 | Submit decision with future version | Controlled version conflict |
| APR-UT-112 | Two decisions use the same expected version | At most one succeeds |
| APR-UT-113 | Concurrent approve and reject | Only one confirmed decision |
| APR-UT-114 | Concurrent approve and request changes | Only one confirmed decision |
| APR-UT-115 | Concurrent equivalent duplicate decision | Idempotent outcome |
| APR-UT-116 | Retrieve approval after concurrent decision | Current authoritative state returned |
| APR-UT-117 | Verify losing operation does not modify history | No false transition |
| APR-UT-118 | Verify losing operation does not publish success event | No false event |

### 11.3 Version consistency

Verify:

- Creation establishes version `1`.
- A successful decision increments the version exactly once.
- A rejected request does not increment the version.
- A duplicate idempotent request does not increment the version.
- A stale update does not increment the version.
- A previously returned snapshot remains unchanged.
- History identifies the version associated with the confirmed transition.

---

## 12. History Tests

### 12.1 History creation

Verify:

- Approval creation produces the initial history entry.
- A confirmed decision produces a decision history entry.
- History identifies the approval.
- History identifies the operation.
- History records the previous status.
- History records the resulting status.
- History records the decision when applicable.
- History records the correct actor.
- History records the timestamp.
- History preserves comments when supplied.

### 12.2 History immutability

Verify:

- Existing history entries cannot be modified.
- Existing history entries cannot be deleted through ApprovalService.
- A new decision cannot overwrite a previous history entry.
- A new approval request cannot overwrite another approval's history.
- Repeated idempotent operations do not create duplicate history transitions.
- Recovery does not invent additional decision history.
- A failed operation does not create a false confirmed-decision entry.

### 12.3 History consistency

Verify that:

- Every confirmed state transition has exactly one corresponding logical history entry.
- The history status matches the approval snapshot.
- The decision-maker identity matches the decision context.
- The history operation identifier matches the originating operation.
- History persistence is atomic with the associated state change.

---

## 13. Event and Transactional Outbox Tests

### 13.1 Event generation

Verify that the correct event is generated for each confirmed operation.

| ID | Operation | Expected event |
|---|---|---|
| APR-UT-119 | Create approval | `APPROVAL_REQUESTED` |
| APR-UT-120 | Approve request | `APPROVAL_APPROVED` |
| APR-UT-121 | Reject request | `APPROVAL_REJECTED` |
| APR-UT-122 | Request changes | `APPROVAL_CHANGES_REQUESTED` |

Additional tests:

- Invalid creation does not publish a success event.
- Invalid decision does not publish a decision event.
- Rejected concurrent decision does not publish a success event.
- Duplicate idempotent submission does not create a second logical event.
- Event payload contains the exact artifact version.
- Event payload contains the correct approval identifier.
- Event payload contains the correct operation identifier.
- Event payload preserves correlation and causation identifiers.
- Decision events contain the correct human actor identity.
- Event status matches the persisted approval status.

### 13.2 Transactional consistency

Verify:

- Approval creation and Outbox intent are committed atomically.
- Decision update and Outbox intent are committed atomically.
- A failed transaction leaves neither a partial approval transition nor a success event intent.
- A failed history write rolls back the corresponding decision.
- A failed operation-record write rolls back the corresponding state change.
- A committed approval transition always has the corresponding Outbox intent.
- Event delivery failure does not erase a committed approval decision.

### 13.3 Event delivery and consumer behavior

The Event Log and Outbox are tested primarily by their owning infrastructure.

ApprovalService integration tests must verify:

- Events are handed to the existing infrastructure.
- Event identifiers are stable.
- Event payloads satisfy the agreed event contract.
- Duplicate event delivery does not create duplicate approval state changes.
- WorkflowCoordinator receives the appropriate event through the established event mechanism.
- ApprovalService does not introduce an independent event publication mechanism.

---

## 14. Persistence Integration Tests

The actual SQLite repositories must be tested independently of fake repositories.

### 14.1 Basic persistence

Verify:

- Approval creation survives database reopening.
- Pending approvals are reconstructed correctly.
- Approved decisions survive database reopening.
- Rejected decisions survive database reopening.
- Change requests survive database reopening.
- Exact artifact references are preserved.
- Requester identity is preserved.
- Decision-maker identity is preserved.
- Comments are preserved.
- Timestamps are reconstructed correctly.
- Approval versions are preserved.
- Operation records survive database reopening.
- Idempotency records survive database reopening.
- History entries survive database reopening.

### 14.2 Constraints and integrity

Verify:

- Duplicate approval identifiers are rejected.
- Invalid approval states cannot be persisted.
- Invalid decision/status combinations cannot be persisted.
- A decided approval cannot have missing decision-maker identity.
- A decided approval cannot have missing decision timestamp.
- Approval version constraints are enforced.
- Operation idempotency constraints are enforced.
- History references point to valid approval and operation records.
- Referential integrity is preserved.
- Concurrent updates respect version constraints.

### 14.3 Transaction rollback

Verify rollback when failure occurs during:

- Approval record creation.
- Operation record creation.
- Idempotency persistence.
- Initial history persistence.
- Decision update.
- Decision history persistence.
- Outbox event intent persistence.
- Operation outcome update.

The test must verify that no partially committed logical operation remains.

### 14.4 Database restart

Verify:

- Pending approvals remain pending.
- Confirmed decisions remain confirmed.
- Historical entries remain available.
- Operation identifiers remain stable.
- Idempotency keys remain effective.
- Unknown operations remain identifiable.
- Recovery can inspect incomplete operations after restart.

---

## 15. Integration Tests

Integration tests verify interactions with actual persistence and controlled implementations of platform dependencies.

| ID | Test | Expected result |
|---|---|---|
| APR-IT-001 | Create approval using ProjectService | Existing project validated |
| APR-IT-002 | Create approval with missing project | Creation rejected |
| APR-IT-003 | Validate artifact through artifact-management abstraction | Exact artifact version validated |
| APR-IT-004 | Validate artifact/project association | Mismatch rejected |
| APR-IT-005 | Validate unavailable artifact version | Creation rejected |
| APR-IT-006 | Persist approval using SQLite | Snapshot survives reload |
| APR-IT-007 | Record decision using SQLite | Decision survives reload |
| APR-IT-008 | Persist decision history | History survives reload |
| APR-IT-009 | Persist operation and idempotency records | Operation is recoverable |
| APR-IT-010 | Publish approval event through EventPublisher | Correct event intent persisted |
| APR-IT-011 | Simulate Outbox persistence failure | Approval transaction rolls back |
| APR-IT-012 | Simulate event delivery failure | Confirmed decision remains persisted |
| APR-IT-013 | Retrieve approval through public interface | Correct snapshot returned |
| APR-IT-014 | List pending approvals | Correct results returned |
| APR-IT-015 | Submit authorized human decision | Decision accepted |
| APR-IT-016 | Submit decision without trusted authorization context | Decision rejected |
| APR-IT-017 | Submit decision with stale version | Conflict returned |
| APR-IT-018 | Retrieve operation after restart | Correct operation state returned |
| APR-IT-019 | Recover interrupted creation | No duplicate approval |
| APR-IT-020 | Recover interrupted decision | Confirmed decision preserved |
| APR-IT-021 | Verify correlation propagation | Correlation identifier preserved |
| APR-IT-022 | Verify causal event information | Causation reference preserved |

### 15.1 Integration with WorkflowCoordinator

Verify:

- Approval requests are visible through the ApprovalService public interface.
- Pending approvals can be retrieved by project.
- Approval events trigger the expected WorkflowCoordinator reevaluation path.
- WorkflowCoordinator retrieves authoritative approval information.
- A decision event for an old artifact version is not treated as approval for a newer version.
- Duplicate event delivery does not create duplicate logical workflow actions.
- ApprovalService does not execute workflow progression.
- WorkflowCoordinator does not modify approval state directly.

### 15.2 Integration with WorkflowService

Verify:

- WorkflowService can inspect approval outcomes through the established integration boundary.
- A confirmed approval is distinguishable from a pending request.
- Rejection is distinguishable from a request for changes.
- A pending approval does not satisfy a required approval condition.
- ApprovalService does not advance the project phase.
- WorkflowService remains responsible for lifecycle transitions.

### 15.3 Integration with Orchestrator

Verify:

- Approval creation follows the authorized application path.
- Human decision recording follows the trusted authorization path.
- ApprovalService receives the expected trusted context.
- Agent invocations cannot directly impersonate a human decision-maker.
- Authorization rejection prevents decision recording.
- ApprovalService does not independently execute platform-wide authorization policies.

---

## 16. Concurrency Tests

Concurrency tests must use controlled synchronization rather than arbitrary sleep intervals.

### 16.1 Simultaneous decisions

Verify:

- Two different humans cannot both successfully decide the same pending approval.
- Two conflicting decisions cannot both be persisted.
- Two equivalent submissions with the same idempotency identity produce one logical decision.
- The losing operation receives a controlled result.
- The confirmed decision remains unchanged.
- Only one logical history transition exists.
- Only one corresponding logical decision event exists.

### 16.2 Concurrent creation

Verify:

- Equivalent requests with the same idempotency identity create one approval.
- Different valid requests create independent approvals.
- Concurrent operations cannot bypass idempotency uniqueness.
- Operation identifiers remain consistent.
- A failure during one concurrent request does not corrupt another.

### 16.3 Repository concurrency

Verify:

- Conditional updates are atomic.
- Two updates using the same expected version cannot both modify the approval.
- A stale update cannot overwrite a confirmed decision.
- A missing approval is distinguished from a stale approval.
- SQLite transaction isolation preserves the documented repository semantics.
- Concurrent reads do not expose partially committed state.

### 16.4 Pagination concurrency

Verify:

- Stable ordering is preserved.
- Equal timestamps use the approval identifier as tie-breaker.
- Concurrent insertions do not cause invalid cursor handling.
- Separate page requests follow the documented non-snapshot pagination semantics.
- Cursor use cannot bypass authorized query scope.

---

## 17. Recovery and Uncertain Outcome Tests

Recovery is a critical part of ApprovalService because a lost response does not prove that the operation failed.

### 17.1 Operation inspection

Verify:

- Existing operation identifiers can be retrieved.
- Missing operation identifiers return `None`.
- Operation type is preserved.
- Idempotency identity is preserved.
- Associated approval identifier is preserved when known.
- Unknown operations remain identifiable.
- Operation inspection does not modify approval state.

### 17.2 Approval creation recovery

| ID | Scenario | Expected result |
|---|---|---|
| APR-REC-001 | Creation committed but response lost | Existing approval identified |
| APR-REC-002 | Creation transaction rolled back | No approval exists |
| APR-REC-003 | Operation record and approval persisted consistently | Creation confirmed |
| APR-REC-004 | Approval exists but event delivery is delayed | Existing Outbox intent retained |
| APR-REC-005 | Restart during creation | Outcome reconciled |
| APR-REC-006 | Repeat creation after unknown outcome | No duplicate approval |
| APR-REC-007 | Inconsistent creation records | UNKNOWN or controlled intervention |

### 17.3 Decision recovery

| ID | Scenario | Expected result |
|---|---|---|
| APR-REC-008 | Decision committed but response lost | Confirmed decision recovered |
| APR-REC-009 | Decision transaction rolled back | Approval remains pending |
| APR-REC-010 | Decision and history committed consistently | Decision confirmed |
| APR-REC-011 | Decision committed but event delivery delayed | Decision remains confirmed |
| APR-REC-012 | Restart during decision | Outcome reconciled |
| APR-REC-013 | Retry after confirmed decision | No second transition |
| APR-REC-014 | Conflicting operation after confirmed decision | Rejected |
| APR-REC-015 | Approval state cannot be reconciled | UNKNOWN preserved |
| APR-REC-016 | History and approval state inconsistent | Recovery required; no invented decision |

### 17.4 Recovery safety

Verify:

- Recovery preserves the original operation identifier.
- Recovery preserves the original idempotency identity.
- Recovery does not create a second approval.
- Recovery does not apply a decision blindly.
- Recovery does not overwrite a confirmed decision.
- Recovery does not invent a human identity.
- Recovery does not invent a decision timestamp.
- Recovery does not publish duplicate logical events.
- Recovery does not delete uncertain operation records.
- Recovery does not interpret a timeout as proof of failure.
- Recovery does not interpret an absent response as proof that a decision was not committed.

### 17.5 Recovery batch processing

If the implementation uses `find_incomplete` for batch recovery, verify:

- Only eligible incomplete operations are returned.
- Batch limits are respected.
- Completed operations are not unnecessarily reprocessed.
- Unknown operations remain discoverable.
- One failed recovery does not prevent unrelated operations from being inspected.
- Repeated recovery is idempotent.
- Concurrent recovery attempts cannot create duplicate logical effects.

---

## 18. Security Tests

### 18.1 Human decision integrity

| ID | Test | Expected result |
|---|---|---|
| APR-SEC-001 | Agent attempts to record a human decision | Rejected |
| APR-SEC-002 | Agent supplies a fabricated human identity | Rejected |
| APR-SEC-003 | Request contains a different actor from trusted context | Trusted context is authoritative |
| APR-SEC-004 | Decision context is missing | Rejected |
| APR-SEC-005 | Authorization reference is missing | Rejected |
| APR-SEC-006 | Authorization path rejects the operation | No decision persisted |
| APR-SEC-007 | Untrusted caller attempts direct repository access | Architectural boundary violation |
| APR-SEC-008 | Requester attempts to assign a decision-maker | Rejected |
| APR-SEC-009 | Decision context is reused for another unauthorized scope | Authorization boundary enforced |
| APR-SEC-010 | Technical ExecutionContext is used as human identity | Rejected |

### 18.2 Data protection

Verify:

- Credentials are not persisted in approval records.
- Secrets are not included in event payloads.
- Sensitive authorization details are not logged.
- Error messages do not expose database internals.
- Artifact content is not copied into approval records unnecessarily.
- Unauthorized callers cannot retrieve approval history.
- Unauthorized callers cannot list approvals outside their scope.
- Pagination cursors cannot be used to access unauthorized records.

### 18.3 Authorization responsibility

Verify that:

- ApprovalService validates trusted context structure.
- ApprovalService does not implement a separate user authentication mechanism.
- ApprovalService does not duplicate Orchestrator policy evaluation.
- ApprovalService does not allow agents to bypass the authorized path.
- A business-valid decision is still rejected when authorization has not been established.

---

## 19. Architectural Boundary Tests

The following prohibited behaviors must be verified.

| ID | Prohibited behavior | Expected result |
|---|---|---|
| APR-ARCH-001 | ApprovalService modifies artifact content | Prohibited |
| APR-ARCH-002 | ApprovalService creates artifact versions | Prohibited |
| APR-ARCH-003 | ApprovalService manages project lifecycle state | Prohibited |
| APR-ARCH-004 | ApprovalService changes project phase | Prohibited |
| APR-ARCH-005 | ApprovalService activates or completes tasks | Prohibited |
| APR-ARCH-006 | ApprovalService executes workflow progression | Prohibited |
| APR-ARCH-007 | ApprovalService authenticates human users independently | Prohibited |
| APR-ARCH-008 | ApprovalService implements platform-wide authorization policies | Prohibited |
| APR-ARCH-009 | WorkflowCoordinator modifies approval records directly | Prohibited |
| APR-ARCH-010 | Agents record human decisions | Prohibited |
| APR-ARCH-011 | ApprovalService maintains duplicate project state | Prohibited |
| APR-ARCH-012 | ApprovalService maintains duplicate artifact content | Prohibited |
| APR-ARCH-013 | ApprovalService introduces an independent event infrastructure | Prohibited |
| APR-ARCH-014 | ApprovalService reopens terminal approvals | Prohibited |
| APR-ARCH-015 | ApprovalService treats an old artifact approval as approval of a new version | Prohibited |

Architecture tests should verify dependency direction and public-contract usage where practical.

---

## 20. Error Handling Tests

Verify that:

- Invalid requests return `APPROVAL_INVALID_REQUEST`.
- Missing projects return `APPROVAL_PROJECT_NOT_FOUND`.
- Missing artifacts return `APPROVAL_ARTIFACT_NOT_FOUND`.
- Missing artifact versions return `APPROVAL_ARTIFACT_VERSION_NOT_FOUND`.
- Project/artifact mismatches return `APPROVAL_ARTIFACT_PROJECT_MISMATCH`.
- Unavailable artifact versions return `APPROVAL_ARTIFACT_NOT_AVAILABLE`.
- Missing approvals return `APPROVAL_NOT_FOUND`.
- Terminal approvals return `APPROVAL_NOT_PENDING`.
- Invalid decisions return `APPROVAL_INVALID_DECISION`.
- Missing decision contexts return `APPROVAL_DECISION_CONTEXT_MISSING`.
- Authorization failures return `APPROVAL_UNAUTHORIZED_OPERATION`.
- Stale versions return `APPROVAL_VERSION_MISMATCH`.
- Incompatible idempotency-key reuse returns `APPROVAL_DUPLICATE_OPERATION`.
- Unknown outcomes return `APPROVAL_OPERATION_OUTCOME_UNKNOWN`.
- Incomplete operations requiring reconciliation return `APPROVAL_RECOVERY_REQUIRED`.
- Dependency failures return `APPROVAL_DEPENDENCY_UNAVAILABLE`.
- Known persistence failures return `APPROVAL_PERSISTENCE_FAILURE`.
- Unexpected failures return `APPROVAL_INTERNAL_ERROR`.

Additional requirements:

- Errors must use the existing `PlatformError` contract.
- Error codes must remain stable.
- Error messages must not be used for programmatic classification.
- Underlying exceptions must not leak through public responses.
- Correlation identifiers must be preserved.
- Repository outcomes must be mapped distinctly.
- `UNKNOWN` must not be converted into a confirmed failure.
- A known rollback must not be reported as an unknown outcome.
- A confirmed decision must not be reported as failed merely because event delivery is delayed.

---

## 21. Observability Tests

### 21.1 Structured logging

Verify that relevant operations produce structured logs containing appropriate fields:

- `approval_id`
- `project_id`
- `artifact_id`
- `artifact_version`
- `operation_id`
- `operation_type`
- `correlation_id`
- `causation_id`
- `requester_id`
- `human_actor_id`, when applicable
- Previous status.
- Resulting status.
- Error code.
- Timestamp.

Verify that logs do not contain:

- Credentials.
- Secrets.
- Unnecessary artifact content.
- Sensitive authorization details.
- Unnecessary personal information.

### 21.2 Metrics

Verify that the implementation can record relevant metrics:

- Approval requests created.
- Pending approvals.
- Approved requests.
- Rejected requests.
- Change requests.
- Decision latency.
- Duplicate operations.
- Conflicting decisions.
- Version conflicts.
- Unknown operation outcomes.
- Recovery attempts.
- Artifact-validation failures.
- Dependency failures.

Metrics must use the existing platform observability infrastructure.

### 21.3 Traceability

Verify that correlation and causation identifiers are propagated through:

- Approval creation.
- Decision recording.
- Operation persistence.
- History entries.
- Domain events.
- Recovery operations.

A complete approval operation must be traceable from its initiating request to its persisted result.

---

## 22. System Tests

System tests verify complete approval workflows through the platform's authorized application path.

Use deterministic fake services and controlled human-identity contexts. Live authentication providers or LLM calls are not required for ordinary automated system tests.

| ID | Test | Expected result |
|---|---|---|
| APR-ST-001 | Create project and artifact, then request approval | Pending approval created |
| APR-ST-002 | Retrieve pending approval through platform query path | Correct approval displayed |
| APR-ST-003 | Approve pending artifact version | Approval recorded |
| APR-ST-004 | Reject pending artifact version | Rejection recorded |
| APR-ST-005 | Request changes to pending artifact version | Change request recorded |
| APR-ST-006 | Attempt decision without human authorization | Rejected |
| APR-ST-007 | Attempt agent-generated human decision | Rejected |
| APR-ST-008 | Deliver approval event to WorkflowCoordinator | Workflow reevaluation triggered |
| APR-ST-009 | WorkflowCoordinator evaluates pending approval | Required approval remains pending |
| APR-ST-010 | WorkflowCoordinator evaluates approved artifact version | Authoritative approval recognized |
| APR-ST-011 | Create a new artifact version after approval | Previous approval does not apply |
| APR-ST-012 | Request approval for new artifact version | New approval created |
| APR-ST-013 | Deliver duplicate approval event | No duplicate logical workflow action |
| APR-ST-014 | Lose decision response after persistence | Confirmed decision recovered |
| APR-ST-015 | Restart platform with incomplete approval operation | Recovery reconciles operation |
| APR-ST-016 | Submit conflicting decisions concurrently | Only one confirmed decision |
| APR-ST-017 | Verify history after complete approval cycle | Complete immutable history available |
| APR-ST-018 | Verify lifecycle integration | WorkflowService owns phase transitions |

System tests must verify the complete path without allowing any component to bypass its designated responsibility.

---

## 23. Test Coverage and Quality Criteria

Coverage must be evaluated across multiple dimensions.

### 23.1 Functional coverage

All public operations must have tests:

- `create_approval`
- `get_approval`
- `list_approvals`
- `record_decision`
- `get_operation`
- `recover_operation`

All supported decision values and approval statuses must be covered.

### 23.2 State-transition coverage

Every permitted and prohibited transition must be tested.

Every transition must be checked for:

- Resulting status.
- Decision value.
- Decision-maker identity.
- Timestamp.
- Version increment.
- History entry.
- Event intent.
- Operation result.

### 23.3 Failure coverage

Tests must cover:

- Invalid requests.
- Missing references.
- Dependency failures.
- Persistence failures.
- Transaction rollback.
- Concurrency conflicts.
- Idempotency conflicts.
- Unknown outcomes.
- Recovery failures.
- Authorization failures.

### 23.4 Coverage targets

The initial implementation should target:

- At least 90% statement coverage for ApprovalService application and domain logic.
- At least 85% branch coverage for validation, lifecycle and error-handling paths.
- 100% test coverage of public operations.
- 100% test coverage of documented state transitions.
- Explicit tests for every critical security invariant.
- Explicit tests for every recovery scenario classified as critical.

Coverage percentages are indicators, not substitutes for behavioral verification.

Critical state, authorization and recovery paths must be tested regardless of aggregate coverage.

---

## 24. Test Execution Strategy

### 24.1 Local development

Developers should run:

1. Contract tests.
2. Unit tests.
3. Component tests.
4. Architecture tests.

These should be fast and deterministic.

### 24.2 Continuous integration

The CI pipeline should execute:

1. Contract tests.
2. Unit tests.
3. Component tests.
4. SQLite persistence tests.
5. Integration tests.
6. Concurrency tests.
7. Recovery tests.
8. Security tests.
9. Architecture tests.
10. System tests.

### 24.3 Failure injection

The test infrastructure should allow controlled failures at relevant transaction boundaries.

Examples:

- Before approval persistence.
- After approval persistence but before operation completion.
- During history persistence.
- During Outbox persistence.
- After transaction commit but before response delivery.
- During operation recovery.

Tests must distinguish a known rollback from an uncertain outcome.

### 24.4 Deterministic timing

Use injected clocks and controlled synchronization primitives.

Do not use arbitrary sleeps to simulate decision races, transaction delays or recovery timing.

---

## 25. Acceptance Criteria

ApprovalService is considered ready for MVP acceptance when:

1. All public interface tests pass.
2. Approval creation validates project and artifact references correctly.
3. Every approval is bound to one exact artifact version.
4. Approval retrieval and listing return correct authorized results.
5. All supported human decisions produce the correct resulting status.
6. Terminal approvals cannot be reopened.
7. Human decision identity is obtained only through the trusted authorization path.
8. Agent-generated decisions cannot be recorded as human decisions.
9. Optimistic concurrency prevents silent overwriting.
10. Concurrent conflicting decisions produce at most one confirmed decision.
11. Idempotent creation prevents duplicate approval requests.
12. Idempotent decision recording prevents duplicate logical decisions.
13. Incompatible idempotency-key reuse is rejected.
14. Approval state, history, operation records and Outbox intent remain transactionally consistent.
15. SQLite persistence tests pass.
16. Unknown outcomes are preserved and reconciled safely.
17. Recovery never invents or overwrites a confirmed decision.
18. Event publication uses the existing Event Log and Transactional Outbox.
19. WorkflowCoordinator integration uses authoritative ApprovalService information.
20. Authorization and artifact-management responsibilities are not duplicated.
21. Historical approval records remain immutable and traceable.
22. Critical security and recovery tests pass.
23. The implementation meets the agreed coverage targets or documents justified exceptions.

---

## 26. Related Documents

- `approval-service-design.md`
- `approval-service-interface.md`
- `project-service-design.md`
- `project-service-interface.md`
- `project-service-test-strategy.md`
- `task-service-design.md`
- `task-service-interface.md`
- `task-service-test-strategy.md`
- `workflow-coordinator-design.md`
- `workflow-coordinator-interface.md`
- `workflow-coordinator-test-strategy.md`
- `workflow-service-design.md`
- `agent-contracts.md`
- `components.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `event-log-design.md`
- `transactional-outbox-design.md`

---

**End of document**