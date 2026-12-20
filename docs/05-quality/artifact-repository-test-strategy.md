# ArtifactRepository — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/artifact-repository-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal

---

## 1. Purpose

This document defines the test strategy for ArtifactRepository.

The objective is to verify that artifact identities, metadata, immutable content versions and their references are managed consistently, securely and recoverably.

The test suite must demonstrate that:

1. Artifact identities remain stable.
2. Persisted versions are immutable.
3. New versions never overwrite historical content.
4. Current-version changes are protected by optimistic concurrency.
5. Metadata updates are protected by optimistic concurrency.
6. Exact artifact-version references are preserved.
7. Content integrity is verified before successful retrieval.
8. Filesystem storage remains isolated from public application contracts.
9. Interrupted operations can be reconciled safely.
10. Idempotency prevents duplicate logical operations.
11. Project isolation and authorization are respected.
12. Events are consistent with persisted state changes.
13. Historical artifact information remains available.
14. ArtifactRepository does not duplicate responsibilities assigned to other components.

## 1.1. Scope

The strategy covers:

- Public contract validation.
- Artifact creation.
- Metadata updates.
- Version creation.
- Artifact and version retrieval.
- Project-scoped listing and pagination.
- Content storage and retrieval.
- Content integrity.
- Immutable version history.
- Idempotency.
- Optimistic concurrency.
- Persistence.
- Filesystem and SQLite consistency.
- Recovery.
- Transactional Outbox.
- Security.
- Architectural boundaries.
- Observability.
- Integration and system scenarios.

## 1.2. Out of scope

The following responsibilities belong to other components:

- Project business rules and lifecycle: ProjectService and WorkflowService.
- Human approval lifecycle: ApprovalService.
- Git repositories, branches, commits and merges: GitService.
- Workspace isolation: WorkspaceManager.
- Agent lifecycle: AgentManager.
- Task lifecycle: TaskService.
- Central authorization: Orchestrator.
- Event delivery and consumer idempotency: existing Event Log infrastructure.

ArtifactRepository tests verify the relevant integration contracts without reproducing the internal test suites of those components.

---

## 2. Testing Objectives and Invariants

### 2.1. Artifact identity

- Every artifact has one stable identity.
- An artifact identifier cannot be reassigned.
- Artifact identity is independent of filesystem location.
- An artifact belongs to exactly one project.
- Metadata changes do not create a new artifact identity.
- Artifact type and project association cannot be changed through metadata updates.

### 2.2. Version integrity

- Every persisted version has a unique identity within its artifact.
- Every version has a positive sequential version number.
- Version content is immutable.
- Version-specific metadata is immutable.
- Creating a new version does not modify previous versions.
- The current-version reference identifies an existing version belonging to the artifact.
- Historical versions remain retrievable.

### 2.3. Content integrity

- Stored content matches its persisted digest.
- Retrieved content has the expected byte length.
- Missing content is distinguishable from a missing version.
- Corrupted content is never returned as successful verified content.
- Content storage paths are never exposed through public contracts.

### 2.4. Concurrency

- Metadata updates compare `expected_metadata_version` atomically.
- Version creation compares `expected_current_version` atomically.
- Concurrent operations cannot silently overwrite each other.
- Rejected conditional operations do not partially modify metadata or version references.

### 2.5. Operation safety

- Equivalent repeated requests are idempotent.
- Incompatible reuse of an idempotency key is rejected.
- Unknown outcomes require reconciliation.
- A completed operation retains its original result.
- Recovery does not create duplicate artifact identities or versions.

---

## 3. Testing Principles

1. **Contract-first:** Public contracts are tested independently of implementation details.
2. **Immutable history:** Historical artifact versions are never modified.
3. **Exact references:** Consumers receive exactly the requested artifact version.
4. **Integrity before delivery:** Content must be verified before successful retrieval.
5. **Atomic metadata transitions:** Conditional updates must be persisted atomically.
6. **Explicit uncertainty:** Unknown outcomes are not interpreted as failures.
7. **Idempotent operations:** Repeated equivalent requests cannot duplicate logical results.
8. **Storage isolation:** Physical storage details remain inside infrastructure implementations.
9. **Authorization first:** Artifact identifiers and references do not grant access.
10. **No implicit approval:** Artifact existence does not imply validation or approval.
11. **No implicit Git behavior:** Artifact versioning does not replace Git history.
12. **Deterministic testing:** Clocks, identifiers, storage, repositories and failures are controlled.

---

## 4. Test Levels and Test Doubles

### 4.1. Test levels

| Level | Objective |
|---|---|
| Contract | Verify public models, methods, enums and invariants. |
| Unit | Verify artifact validation, version rules and operation logic. |
| Component | Verify interactions between internal ArtifactRepository components. |
| Persistence | Verify SQLite records and transaction behavior. |
| Storage integration | Verify filesystem content persistence and retrieval. |
| Integration | Verify interactions with platform services. |
| Concurrency | Verify simultaneous metadata and version operations. |
| Recovery | Verify interrupted operations and uncertain outcomes. |
| Security | Verify project isolation, authorization and filesystem protection. |
| Architecture | Verify dependency direction and responsibility boundaries. |
| System | Verify complete artifact-management workflows. |

### 4.2. Test doubles

Use controlled implementations of:

- `FakeProjectService`.
- `FakeArtifactRepository`.
- `FakeArtifactOperationRepository`.
- `FakeArtifactHistoryRepository`.
- `FakeArtifactContentManager`.
- `FakeEventPublisher`.
- `FakeClock`.
- `FakeIdentifierProvider`.
- Controlled authorization context.
- Controlled persistence failures.

The fake content manager must support:

- Successful storage.
- Successful retrieval.
- Missing content.
- Digest mismatch.
- Partial write.
- Interrupted write.
- Final publication failure.
- Cleanup failure.
- Unknown storage outcome.
- Recovery and reconciliation.

### 4.3. Test data

Use at least:

- Two projects.
- Multiple artifacts per project.
- Different artifact types.
- Artifacts without initial content.
- Artifacts with initial content.
- Artifacts with multiple versions.
- Empty content.
- Small and large content.
- Binary and textual content.
- Valid and corrupted content.
- Concurrent version requests.
- Concurrent metadata updates.

Use deterministic artifact and version identifiers in tests.

### 4.4. Isolation

Every test must use independent temporary storage and persistence.

Tests must not read or modify real project files or production artifact data.

Temporary content must be cleaned up even when a test fails.

---

## 5. Contract Tests

### 5.1. ArtifactType

Verify every declared value:

- `DOCUMENT`
- `SOURCE_CODE`
- `TEST`
- `CONFIGURATION`
- `REPORT`
- `BUILD_OUTPUT`
- `OTHER`

Verify that unsupported values are rejected.

Verify that artifact type does not imply approval or technical validation.

### 5.2. ArtifactOperationStatus

Verify:

- `SUCCESS`
- `REJECTED`
- `FAILED`
- `UNKNOWN`

Verify that `UNKNOWN` is not treated as a confirmed failure.

### 5.3. ArtifactRepositoryUpdateStatus

Verify:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

Verify that `UNCHANGED` does not increment metadata version, update timestamps or produce an update event.

### 5.4. ArtifactOperationType and ArtifactOperationState

Verify all declared values:

- Operation types: `CREATE_ARTIFACT`, `UPDATE_ARTIFACT`, `CREATE_VERSION`.
- States: `IN_PROGRESS`, `COMPLETED`, `FAILED`, `UNKNOWN`.

Verify that invalid transitions are rejected and completed operation results remain stable.

### 5.5. ArtifactSnapshot

Verify:

- Required identifiers.
- Valid artifact type.
- Non-empty name.
- Optional description.
- Timezone-aware timestamps.
- `updated_at` not preceding `created_at`.
- Optional current version.
- Positive metadata version.
- Immutable metadata.
- No physical storage paths.
- No mutable persistence objects.

Verify that an artifact without content has `current_version=None`.

### 5.6. ArtifactVersionReference

Verify:

- Non-empty `artifact_id`.
- Non-empty `artifact_version`.
- Exact version identity.
- Immutability.
- No authorization implied by possession of the reference.

### 5.7. ArtifactVersionSnapshot

Verify:

- Required artifact and project identities.
- Required opaque version identifier.
- Positive version number.
- Supported artifact type.
- Non-empty digest.
- Digest algorithm.
- Non-negative content size.
- Timezone-aware creation timestamp.
- Trusted `created_by`.
- Optional source reference.
- Immutable metadata.
- No physical storage path.

### 5.8. ArtifactContent

Verify:

- Exact version reference.
- Byte content.
- Digest and algorithm.
- Content size.
- Immutability of the returned representation.
- Content size equals `len(content)`.
- Content corresponds to the exact requested version.

### 5.9. ArtifactCreationRequest

Verify:

- Required project identity.
- Valid artifact type.
- Non-empty name.
- Optional description.
- Immutable metadata.
- Optional initial content.
- Optional source reference.
- No caller-supplied artifact identity.
- No caller-supplied physical storage path.
- Content-size validation.

Test separately:

- Creation without initial content.
- Creation with empty initial content.
- Creation with non-empty initial content.

Empty content must not be confused with absent content.

### 5.10. ArtifactUpdateRequest

Verify:

- Required artifact identity.
- Positive expected metadata version.
- At least one update field.
- Non-empty supplied name.
- Metadata immutability.
- No project or artifact type changes.
- No direct current-version changes.
- No historical content changes.

Verify the documented distinction between omitted fields and explicit clearing of optional values.

### 5.11. ArtifactVersionCreationRequest

Verify:

- Required artifact identity.
- Expected current version.
- Valid `None` when no version currently exists.
- Content is supplied, including valid empty bytes.
- Immutable metadata.
- Optional source reference.
- No caller-supplied version identity.
- No caller-supplied version number.
- No physical storage path.

### 5.12. Listing contracts

Verify `ArtifactListQuery`:

- Project identity is mandatory.
- Positive limit.
- Maximum page size.
- Valid artifact-type filters.
- No duplicate artifact types.
- Optional name filter.
- Opaque cursor.

Verify `ArtifactListResult`:

- Immutable artifacts.
- Correct project scope.
- Correct filters.
- Stable ordering by `artifact_id`.
- Correct next cursor.

Verify `ArtifactVersionListQuery` and `ArtifactVersionListResult`:

- Correct artifact scope.
- Positive and bounded page size.
- Opaque cursor.
- Stable descending version ordering.
- Deterministic tie-breaking.
- Immutable results.

### 5.13. ArtifactRequestMetadata

Verify:

- Required correlation identifier.
- Optional causation identifier.
- Required idempotency key.
- Immutability.
- No actor identity supplied through this contract.
- No authorization implied by metadata.

### 5.14. ArtifactOperationResult

Verify:

- Required operation identity.
- Correct status.
- Correct artifact snapshot when successful.
- Correct version snapshot for successful version creation.
- No unpersisted artifact or version in rejected or confirmed failed results.
- Error present for non-success outcomes.
- Unknown outcome preserves operation identity without claiming failure.

### 5.15. ArtifactOperationSnapshot

Verify:

- Stable operation identity.
- Valid operation type and state.
- Optional artifact and version identities.
- Idempotency key.
- Request fingerprint.
- Timezone-aware timestamps.
- Immutable structure.
- Correct resulting identifiers after completion.

### 5.16. Public interface

Verify the existence and signatures of:

- `create_artifact`.
- `get_artifact`.
- `list_project_artifacts`.
- `update_artifact`.
- `create_artifact_version`.
- `get_artifact_version`.
- `get_artifact_version_content`.
- `list_artifact_versions`.
- `get_operation`.
- `recover_operation`.

Verify that read methods do not mutate artifact state.

---

## 6. Artifact Creation Tests

### 6.1. Creation without content

Verify that:

1. Project identity is validated.
2. Artifact metadata is validated.
3. A stable artifact identity is generated.
4. No version is created.
5. `current_version` is `None`.
6. Metadata version is initialized correctly.
7. Artifact metadata is persisted.
8. The `ARTIFACT_CREATED` event intent is persisted.
9. The operation completes successfully.

Verify that content retrieval cannot succeed for an artifact without a version.

### 6.2. Creation with initial content

Verify that:

1. Artifact identity is established.
2. Initial content is validated.
3. Content size is within configured limits.
4. Content is persisted.
5. Digest is calculated.
6. Initial version is created.
7. Current-version reference is established.
8. Artifact and version snapshots are correct.
9. History is recorded.
10. Required events are persisted.
11. The operation result contains both artifact and version snapshots.

### 6.3. Empty initial content

Verify that an explicitly supplied `b""` creates a valid zero-byte content version when permitted.

Verify:

- Content size is zero.
- Digest is calculated for the empty content.
- Version identity exists.
- Retrieval returns empty bytes successfully.
- The artifact is not mistaken for a metadata-only artifact.

### 6.4. Invalid creation

Test:

- Missing project.
- Unsupported artifact type.
- Empty name.
- Invalid metadata.
- Content exceeding size limit.
- Invalid source reference.
- Unauthorized operation.
- Persistence failure.
- Storage failure.

Invalid creation must not leave an apparently valid artifact.

### 6.5. Duplicate creation

Verify equivalent repeated requests using the same idempotency key.

Only one logical artifact identity and, when applicable, one initial version may be established.

### 6.6. Artifact identity uniqueness

Verify that:

- Generated identifiers are unique.
- Existing identifiers cannot be reassigned.
- A duplicate repository identity is rejected.
- An identity is not reused after a failed or cancelled operation if the operation's result is uncertain.

---

## 7. Metadata Update Tests

### 7.1. Successful update

Verify that a valid request:

1. Finds the artifact.
2. Checks `expected_metadata_version`.
3. Applies only supplied fields.
4. Increments metadata version exactly once.
5. Updates `updated_at`.
6. Persists the change.
7. Records history.
8. Persists `ARTIFACT_UPDATED` event intent.
9. Returns the authoritative snapshot.

### 7.2. Unchanged update

Verify that a request producing the already persisted state returns `UNCHANGED`.

It must not:

- Increment metadata version.
- Change `updated_at`.
- Append a state-change history entry.
- Publish `ARTIFACT_UPDATED`.

The public operation result must reflect the unchanged outcome according to the interface semantics.

### 7.3. Missing artifact

Verify that a missing target produces a controlled rejection.

No metadata, history or event state may be modified.

### 7.4. Stale metadata version

Verify that a stale `expected_metadata_version` produces `VERSION_MISMATCH` or the corresponding public concurrency error.

No update may be applied.

### 7.5. Invalid update

Test:

- Empty name.
- Invalid metadata.
- No supplied fields.
- Invalid expected version.
- Attempted project change.
- Attempted artifact type change.
- Attempted current-version change.
- Attempted historical content modification.

### 7.6. Concurrent metadata updates

Submit two updates using the same expected metadata version.

Verify that no more than one effective conflicting update succeeds.

The other request must observe a concurrency conflict or the explicitly defined unchanged outcome.

No lost update is permitted.

### 7.7. Metadata isolation from versions

Verify that updating artifact metadata does not modify:

- Existing version content.
- Version digest.
- Version metadata.
- Version creation timestamp.
- Historical provenance.

---

## 8. Artifact Version Creation Tests

### 8.1. First version

For an artifact without content, verify that `expected_current_version=None` permits creation of its first version.

Verify that the resulting version becomes current.

### 8.2. Subsequent version

For an artifact with a current version:

1. Submit new content.
2. Supply the exact current version as expected.
3. Persist new content.
4. Create a new version identity.
5. Increment sequential version number.
6. Update current-version reference.
7. Preserve all previous versions.

### 8.3. Stale expected version

Submit a request with an outdated `expected_current_version`.

Verify:

- The operation is rejected.
- No new current version is established.
- Previous content remains unchanged.
- Current-version reference remains unchanged.
- No successful version-created event is persisted.

### 8.4. Incorrect expected absence

If an artifact already has a version, a request with `expected_current_version=None` must be rejected.

### 8.5. Concurrent version creation

Submit two requests against the same expected current version.

Verify that only one can successfully establish the next current version.

The rejected request must not overwrite or replace the successful version.

### 8.6. Historical immutability

After creating a new version, verify that every previous version retains:

- Original version identifier.
- Original version number.
- Original digest.
- Original content size.
- Original creation timestamp.
- Original actor.
- Original source reference.
- Original version metadata.
- Original content bytes.

### 8.7. Identical content

Verify behavior when new content has the same digest as the current version.

The interface defines version creation as a requested operation and does not establish automatic deduplication or no-op semantics.

Therefore, tests must verify the documented implementation policy and must not silently assume that identical content is automatically discarded.

If a new version is created, it must have a distinct version identity and preserve the previous version.

### 8.8. Version numbering

Verify:

- First version number is positive and follows the implementation's initial numbering rule.
- Subsequent numbers are sequential.
- Concurrent requests cannot create conflicting accepted current versions.
- Failed operations do not create gaps unless the documented identifier/number allocation strategy explicitly permits them.
- Version ordering remains deterministic.

---

## 9. Artifact and Version Retrieval Tests

### 9.1. get_artifact

Verify:

- Existing artifact returns its authoritative snapshot.
- Missing artifact returns `None`.
- Returned metadata is immutable.
- Physical storage details are not exposed.
- Retrieval does not modify metadata version or timestamps.

### 9.2. get_artifact_version

Verify:

- Exact version retrieval.
- Correct parent artifact identity.
- Correct project identity.
- Correct version number.
- Correct digest metadata.
- Missing version returns `None`.
- A version belonging to another artifact cannot be returned under the requested reference.

### 9.3. get_artifact_version_content

Verify:

1. Exact artifact and version are resolved.
2. Content is located through the internal content manager.
3. Digest is verified.
4. Content size is verified.
5. Successful retrieval returns the exact stored bytes.
6. No fallback to current version occurs.

### 9.4. Missing content

Verify that an existing version with missing physical content produces the documented unavailable-content error.

It must not be confused with a nonexistent artifact version.

### 9.5. Corrupted content

Modify stored bytes in a controlled test.

Verify:

- Digest mismatch is detected.
- Content is not returned as successful verified content.
- The appropriate integrity error is reported.
- Diagnostic information is preserved.
- No historical version metadata is silently rewritten.

### 9.6. Wrong version reference

Verify that a request for a nonexistent version never returns:

- The current version.
- The most recent version.
- A version from another artifact.

### 9.7. Historical retrieval

Verify that old versions remain retrievable after multiple newer versions have been created.

### 9.8. Retrieval after restart

Persist artifacts and versions, restart the component and verify that exact metadata and content remain retrievable.

---

## 10. Listing and Pagination Tests

### 10.1. Project artifact listing

Verify:

- Only artifacts belonging to the requested project are returned.
- Optional artifact-type filters are applied.
- Name filtering is case-insensitive as specified.
- Stable ordering by `artifact_id`.
- Correct page size.
- Correct next cursor.
- No duplicates within a page.

### 10.2. Empty results

Verify that a valid query with no matches returns an empty collection and no next cursor.

### 10.3. Invalid queries

Test:

- Missing project identity.
- Zero or negative limit.
- Limit above configured maximum.
- Duplicate artifact types.
- Unsupported artifact type.
- Empty name filter.
- Invalid cursor.

### 10.4. Version listing

Verify:

- Only versions belonging to the requested artifact are returned.
- Descending version-number order.
- Deterministic tie-breaking.
- Correct pagination.
- Historical versions remain visible.

### 10.5. Pagination consistency

Verify that:

- Cursors are opaque.
- Cursor values do not expose database implementation details.
- Each page is evaluated against data available when the page is requested.
- The implementation does not claim a global snapshot across separate pages.
- Insertions between page requests follow the documented pagination semantics.

### 10.6. Project isolation

Verify that a cursor or query from one project cannot expose artifacts from another project.

---

## 11. Content Storage Tests

### 11.1. Successful storage

Verify:

- Content is written under controlled storage.
- The returned internal reference is stable for the operation.
- Content size is correct.
- Digest is correct.
- No arbitrary caller-supplied path is used.
- Content can be retrieved and verified.

### 11.2. Content-size limits

Test:

- Zero-byte content.
- Small content.
- Exactly at configured maximum.
- One byte above configured maximum.
- Very large content.

Verify that size validation occurs before uncontrolled memory or storage consumption.

### 11.3. Binary content

Test arbitrary binary data, including:

- Null bytes.
- Non-text bytes.
- Invalid UTF-8 sequences.
- Large binary sequences.

Content must be stored and retrieved byte-for-byte.

### 11.4. Filesystem failures

Inject:

- Permission denied.
- Disk full.
- Directory unavailable.
- Write failure.
- Read failure.
- Rename or final publication failure.
- Partial write.
- Unexpected file removal.

Verify that the operation outcome is accurately represented.

### 11.5. Temporary content

Verify that temporary content:

- Is isolated from public artifact references.
- Cannot be retrieved as a persisted version.
- Is not treated as a completed artifact version.
- Is cleaned up only when safe.
- Is reconciled after interruption.

### 11.6. Path safety

Test path traversal attempts, malicious names, unexpected separators and symlink escapes.

Verify that:

- Storage paths are derived internally.
- The configured storage root cannot be escaped.
- Symlink resolution cannot redirect operations outside the controlled root.
- Public errors do not reveal physical paths.

### 11.7. Storage isolation

Verify that changing the internal storage location does not change artifact identity or public version references.

---

## 12. Content Integrity Tests

### 12.1. Digest calculation

Verify that the selected digest algorithm produces deterministic results for identical content.

Verify that:

- Empty content has a valid digest.
- Binary content is handled correctly.
- Digest algorithm identity is recorded.
- Digest is not derived from text encoding or character count.

### 12.2. Digest verification

Verify successful verification when stored content matches its version metadata.

Verify failure when:

- Content changes.
- Digest metadata is corrupted.
- The wrong version's content is associated with a reference.
- Content size differs from persisted metadata.
- The digest algorithm is unsupported.

### 12.3. Integrity failure behavior

An integrity failure must:

- Prevent successful content delivery.
- Produce a controlled error.
- Preserve diagnostic traceability.
- Avoid silently replacing the expected digest.
- Avoid modifying immutable version metadata.

### 12.4. Integrity after restart

Verify that content integrity remains verifiable after application restart.

### 12.5. Integrity under concurrency

Verify that concurrent retrieval and version creation cannot return content associated with a different version.

---

## 13. Idempotency Tests

### 13.1. Equivalent repeated requests

For each mutating operation:

- `create_artifact`.
- `update_artifact`.
- `create_artifact_version`.

Verify that an equivalent request with the same idempotency key returns or reconciles the original operation.

It must not create a second logical result.

### 13.2. Incompatible key reuse

Reuse an idempotency key with different semantic request data.

Verify `ARTIFACT_DUPLICATE_OPERATION`.

The original operation must remain unchanged.

### 13.3. Request fingerprint

Verify that the fingerprint is deterministic and includes all semantically relevant request fields.

For content-bearing requests, the fingerprint must include the content digest.

It must not include transient processing timestamps.

It must not expose raw content.

### 13.4. Lost response

Simulate:

1. Operation is accepted and persisted.
2. Operation completes.
3. Caller does not receive the result.
4. Caller repeats the same request.
5. Original operation is returned.
6. No duplicate artifact or version is created.

### 13.5. Concurrent duplicate requests

Submit equivalent requests simultaneously.

Verify that only one logical operation is registered and applied.

### 13.6. Completed operation replay

Verify that a completed operation preserves its original result.

A repeated request must not create a new version or update metadata again.

### 13.7. Unknown operation replay

Verify that an unknown operation is reconciled before any new execution.

---

## 14. Optimistic Concurrency Tests

### 14.1. Metadata concurrency

Create an artifact with metadata version `N`.

Submit two updates using `expected_metadata_version=N`.

Verify:

- At most one conflicting update succeeds.
- The persisted version advances correctly.
- No update is lost.
- The rejected operation does not modify state.

### 14.2. Unchanged concurrent update

Verify the documented `UNCHANGED` behavior when the requested resulting state is already persisted.

It must not be confused with a stale update that would overwrite another change.

### 14.3. Version concurrency

Create an artifact with current version `V1`.

Submit two version-creation requests with `expected_current_version=V1`.

Verify that only one can establish the next current version.

### 14.4. Concurrent reads

Verify that reads during version creation return internally consistent snapshots.

A reader must not observe a current-version reference to a version record that is not yet committed.

### 14.5. Repository atomicity

Verify that conditional repository operations are atomic.

In particular, `create_version_and_update_current` must atomically:

1. Check expected current version.
2. Persist the new version record.
3. Update current-version reference.

A failed conditional operation must not leave a partially established current version.

### 14.6. Metadata and version independence

Verify that metadata updates and version creation do not accidentally overwrite one another.

The implementation must preserve both concurrency invariants.

---

## 15. Persistence Tests

### 15.1. SQLite metadata persistence

Verify persistence of:

- Artifact identity.
- Project association.
- Artifact metadata.
- Metadata version.
- Current-version reference.
- Version metadata.
- Operation records.
- History.
- Outbox records.

### 15.2. Transaction consistency

Verify that metadata changes and their corresponding Outbox event intent are committed consistently within the relevant SQLite transaction.

### 15.3. Version persistence

Verify that a version record and current-version update are atomic.

### 15.4. Referential integrity

Verify:

- Version references point to existing artifacts.
- Version records belong to the correct artifact and project.
- Current-version references identify an existing version.
- Operation records preserve valid artifact/version identities.
- History references are consistent.

### 15.5. Restart

After restart, verify:

- Artifact identities remain stable.
- Metadata is preserved.
- Version history is preserved.
- Current-version references are correct.
- Operation records remain available.
- Content remains retrievable and verifiable.

### 15.6. Repository behavior

Verify:

- Duplicate artifact creation is rejected.
- Missing records return the specified result.
- Stale metadata updates return `VERSION_MISMATCH`.
- Unchanged updates return `UNCHANGED`.
- Historical versions cannot be updated.
- No SQLite-specific type escapes through public contracts.

---

## 16. Cross-Storage Consistency Tests

This is a critical test area because SQLite and filesystem operations do not share one automatic transaction.

### 16.1. Successful version creation

Verify the complete sequence:

1. Operation registration.
2. Temporary content persistence.
3. Digest calculation.
4. Content verification.
5. Final content publication.
6. Version metadata persistence.
7. Current-version update.
8. History persistence.
9. Outbox event intent persistence.
10. Operation completion.

The implementation may use a different internal sequence if it preserves the required consistency and recovery guarantees.

### 16.2. Failure before content publication

Inject failure after operation registration but before final content publication.

Verify:

- No completed version is exposed.
- Operation state is recoverable.
- Temporary content is reconciled.
- No success event is persisted.

### 16.3. Failure after content publication

Inject failure after final content publication but before version metadata is committed.

Verify:

- Content is not exposed as an established version.
- Operation record permits reconciliation.
- Recovery can determine whether the content belongs to the original operation.
- Content is not deleted while its outcome remains uncertain.

### 16.4. Failure after metadata persistence

Inject failure after version metadata and current-version update are committed but before the caller receives confirmation.

Verify that recovery identifies the completed operation and returns the original result.

### 16.5. Orphan content

Simulate content that exists without a corresponding committed version.

Verify that it is not exposed through public retrieval.

Cleanup is permitted only after reconciliation establishes that the content is not referenced by a valid operation or version.

### 16.6. Missing content for persisted version

Simulate a persisted version whose content is missing.

Verify that:

- Retrieval fails safely.
- The version metadata remains historically identifiable.
- The operation is not falsely represented as a normal missing-version result.
- Integrity or availability diagnostics are recorded.

### 16.7. No blind cleanup

Verify that cleanup cannot delete content associated with an operation in `IN_PROGRESS` or `UNKNOWN` without sufficient evidence.

---

## 17. Operation Lifecycle and Recovery Tests

### 17.1. Operation lifecycle

Verify supported states:

- `IN_PROGRESS`.
- `COMPLETED`.
- `FAILED`.
- `UNKNOWN`.

Verify that:

- Completed operations retain their original result.
- Failed operations have confirmed failure outcomes.
- Unknown operations require reconciliation.
- Invalid transitions are rejected.

### 17.2. Recovery after creation

Interrupt creation at:

- Request validation.
- Operation registration.
- Artifact identity persistence.
- Initial content storage.
- Initial version persistence.
- Event intent persistence.
- Operation completion.

Verify that recovery does not create a duplicate artifact identity.

### 17.3. Recovery after metadata update

Interrupt an update after metadata persistence but before response delivery.

Verify that recovery returns the authoritative persisted state and does not apply the update twice.

### 17.4. Recovery during version creation

Interrupt after:

- Operation registration.
- Temporary storage.
- Digest calculation.
- Final content publication.
- Version record persistence.
- Current-version update.
- Outbox persistence.
- Operation completion.

Verify that recovery reconciles content, metadata and operation state.

### 17.5. Unknown outcome

Verify that an operation whose outcome cannot be established remains `UNKNOWN`.

It must not be:

- Reported as a confirmed failure.
- Re-executed blindly.
- Used to create a second artifact or version.
- Treated as permission to clean up potentially valid content.

### 17.6. Repeated recovery

Verify that repeated calls to `recover_operation` are safe and idempotent.

They must not:

- Create duplicate versions.
- Modify historical content.
- Increment metadata version unnecessarily.
- Publish duplicate logical events.
- Delete referenced content.

### 17.7. Recovery after restart

Restart the component with operations in every supported state.

Verify that completed, failed, in-progress and unknown operations are handled according to their persisted state and reconciliation evidence.

### 17.8. Concurrent recovery

Submit simultaneous recovery requests for the same operation.

Verify that only one effective reconciliation occurs and that the final operation state remains consistent.

---

## 18. History Tests

### 18.1. History creation

Verify that relevant effective operations append history entries.

Examples include:

- Artifact creation.
- Effective metadata update.
- Version creation.

An unchanged update must not be represented as an effective state change.

### 18.2. History completeness

Verify:

- History identity.
- Project identity.
- Artifact identity.
- Optional version identity.
- Operation type.
- Trusted actor identity.
- Timestamp.
- Correlation identity.
- Non-sensitive summary.

### 18.3. Historical immutability

Verify that history entries cannot be modified or deleted through public artifact operations.

### 18.4. History ordering and pagination

Verify stable ordering, pagination and correct artifact scope.

### 18.5. History privacy

Verify that history does not contain full artifact content, credentials, secrets or physical storage paths.

### 18.6. Recovery consistency

Verify that recovery does not append duplicate logical history entries for an already completed operation.

---

## 19. Event and Transactional Outbox Tests

### 19.1. Event types

Verify the supported event types:

- `ARTIFACT_CREATED`.
- `ARTIFACT_UPDATED`.
- `ARTIFACT_VERSION_CREATED`.

### 19.2. Event generation

Verify:

| Operation | Expected event |
|---|---|
| Metadata-only artifact creation | `ARTIFACT_CREATED` |
| Artifact creation with initial content | `ARTIFACT_CREATED` and `ARTIFACT_VERSION_CREATED` |
| Effective metadata update | `ARTIFACT_UPDATED` |
| Unchanged metadata update | No update event |
| New version creation | `ARTIFACT_VERSION_CREATED` |

### 19.3. Event payload

Verify:

- Event identity.
- Event type.
- Project identity.
- Artifact identity.
- Optional exact version.
- Operation identity.
- Correlation identity.
- Optional causation identity.
- Timezone-aware occurrence timestamp.
- Trusted actor identity.

Verify that:

- Version identity is present for version creation.
- Version identity is absent when no version is created.
- Content bytes are never included.
- Physical storage paths are never included.
- Secrets are never included.

### 19.4. Event persistence consistency

Verify that each effective metadata or version change and its corresponding Outbox event intent are committed consistently.

### 19.5. Event persistence failure

Inject Outbox failure.

Verify that a mutation requiring an event is not reported as successfully committed if its event intent was not persisted.

### 19.6. Event delivery failure

Verify that a delivery failure does not undo a successfully committed artifact operation.

The existing Event Log infrastructure owns delivery and retry behavior.

### 19.7. Duplicate delivery

Verify that duplicate event delivery does not cause duplicate logical consumer effects.

Consumer idempotency remains the responsibility of the existing event infrastructure and consumers.

---

## 20. Security Tests

### 20.1. Central authorization

Verify that artifact operations use the established Orchestrator-controlled authorization path.

ArtifactRepository must not infer authorization from:

- Artifact identifiers.
- Artifact references.
- Idempotency keys.
- Correlation identifiers.
- Agent-supplied metadata.

### 20.2. Trusted actor identity

Verify that `created_by` and event actor identity derive from trusted execution context.

An agent cannot impersonate another actor by supplying an arbitrary identity in artifact metadata.

### 20.3. Project isolation

Verify that:

- Artifact listing is project-scoped.
- Version retrieval verifies parent artifact identity.
- Content retrieval cannot access another project's content.
- Artifact identifiers cannot bypass project authorization.
- Pagination cursors cannot expose cross-project records.

### 20.4. Filesystem isolation

Test:

- Path traversal.
- Absolute path injection.
- Relative path injection.
- Symlink escape.
- Malicious artifact names.
- Unexpected separators.
- Unauthorized filesystem access.

Verify that content storage remains under its controlled root.

### 20.5. Content handling

Verify that persisted content is treated as untrusted data.

Content must not be executed or interpreted by ArtifactRepository.

### 20.6. Sensitive information

Verify that:

- Public errors do not expose physical paths.
- Logs do not contain complete artifact contents.
- Events do not contain content bytes.
- History does not contain secrets.
- Internal storage references are not exposed.

### 20.7. Unauthorized retrieval

Verify that possession of an `ArtifactVersionReference` does not grant permission to retrieve content.

---

## 21. Integration Tests

### 21.1. ProjectService integration

Verify that:

- Project existence is validated through the established contract.
- Missing projects are rejected.
- Artifact ownership remains associated with the correct project.
- Project lifecycle state is not duplicated in artifact records.

### 21.2. ApprovalService integration

Verify that ApprovalService can:

- Resolve an artifact.
- Resolve an exact version.
- Verify that the version belongs to the expected project.
- Preserve exact version identity.

Create version `V2` after an approval request references `V1`.

Verify that the existing approval reference remains `V1`.

ArtifactRepository must not change approval state.

### 21.3. ContextBuilder integration

Verify that ContextBuilder can:

- Resolve exact artifact-version metadata.
- Retrieve exact version content when authorized.
- Verify digest and content size.
- Preserve artifact and version references in the context snapshot.

Verify that a newer current version does not replace an explicitly requested historical version.

### 21.4. TaskService integration

Verify that task-related artifact references remain valid and that ArtifactRepository does not modify task state.

### 21.5. AgentManager integration

Verify that artifact references returned through agent outputs can be validated against persisted artifact identity and version.

ArtifactRepository must not independently decide whether an agent output is accepted or approved.

### 21.6. GitService boundary

Verify that ArtifactRepository does not:

- Create commits.
- Create branches.
- Merge changes.
- Change Git repository state.
- Replace Git history.

If artifact metadata references a Git commit, the reference must remain metadata and must not trigger Git operations.

### 21.7. Orchestrator integration

Verify that authorization is established by the platform's central authorization path.

ArtifactRepository must not grant itself permissions or bypass approval requirements.

---

## 22. Concurrency and Stress Tests

### 22.1. Concurrent artifact creation

Submit multiple independent creation requests.

Verify unique artifact identities and correct project association.

### 22.2. Concurrent duplicate creation

Submit equivalent requests with the same idempotency key.

Verify one logical result.

### 22.3. Concurrent metadata updates

Submit multiple updates against the same expected metadata version.

Verify optimistic concurrency and absence of lost updates.

### 22.4. Concurrent version creation

Submit multiple requests against the same expected current version.

Verify one accepted current-version transition.

### 22.5. Concurrent retrieval and update

Verify that reads return consistent snapshots while metadata updates occur.

### 22.6. Concurrent retrieval and version creation

Verify that readers receive either the prior committed version or the new committed version, never a partially established version.

### 22.7. Storage contention

Verify correct behavior when multiple operations write content concurrently.

Temporary storage and operation identities must remain isolated.

### 22.8. Resource exhaustion

Test:

- Disk full.
- Insufficient filesystem permissions.
- Excessive concurrent writes.
- Content-size limit reached.
- Persistence contention.

Verify controlled errors and recoverable operation state.

---

## 23. Error Handling Tests

### 23.1. Declared error codes

Verify correct mapping for:

- `ARTIFACT_INVALID_REQUEST`.
- `ARTIFACT_PROJECT_NOT_FOUND`.
- `ARTIFACT_NOT_FOUND`.
- `ARTIFACT_VERSION_NOT_FOUND`.
- `ARTIFACT_PROJECT_MISMATCH`.
- `ARTIFACT_UNSUPPORTED_TYPE`.
- `ARTIFACT_INVALID_CONTENT`.
- `ARTIFACT_CONTENT_TOO_LARGE`.
- `ARTIFACT_CONTENT_UNAVAILABLE`.
- `ARTIFACT_CONTENT_INTEGRITY_FAILED`.
- `ARTIFACT_VERSION_MISMATCH`.
- `ARTIFACT_METADATA_VERSION_MISMATCH`.
- `ARTIFACT_DUPLICATE_OPERATION`.
- `ARTIFACT_UNAUTHORIZED_OPERATION`.
- `ARTIFACT_OPERATION_NOT_FOUND`.
- `ARTIFACT_OPERATION_IN_PROGRESS`.
- `ARTIFACT_OPERATION_OUTCOME_UNKNOWN`.
- `ARTIFACT_RECOVERY_REQUIRED`.
- `ARTIFACT_DEPENDENCY_UNAVAILABLE`.
- `ARTIFACT_PERSISTENCE_FAILURE`.
- `ARTIFACT_STORAGE_FAILURE`.
- `ARTIFACT_INTERNAL_ERROR`.

### 23.2. Error distinction

Verify that:

- Missing artifact differs from missing version.
- Missing version differs from unavailable content.
- Unavailable content differs from integrity failure.
- Metadata conflict differs from current-version conflict.
- Confirmed failure differs from unknown outcome.
- Project mismatch differs from project not found.

### 23.3. Error safety

Verify that public errors do not expose:

- Filesystem paths.
- SQL statements.
- Database internals.
- Credentials.
- Full artifact content.
- Stack traces.
- Sensitive metadata.

### 23.4. Retry safety

Verify that retries follow idempotency and recovery rules.

Unknown operations must be reconciled before a new logical operation is created.

A storage failure must not be treated as proof that no content was written.

---

## 24. Observability Tests

### 24.1. Structured logging

Verify relevant log fields:

- `operation_id`.
- `artifact_id`.
- `artifact_version`.
- `project_id`.
- `operation_type`.
- `operation_status`.
- `correlation_id`.
- `causation_id`.
- `duration`.
- `error_code`.

### 24.2. Sensitive information

Verify that logs never contain:

- Complete artifact contents.
- Credentials.
- Secrets.
- Unnecessary physical storage paths.
- Unauthorized content.

### 24.3. Metrics

Verify metrics for:

- Artifact creation.
- Metadata updates.
- Version creation.
- Content retrieval.
- Content-storage failures.
- Integrity failures.
- Concurrency conflicts.
- Unknown operations.
- Recovery outcomes.
- Content-storage consumption.
- Content-size distribution.

### 24.4. Traceability

Verify that an artifact operation can be traced across:

- Public request.
- Operation registration.
- Content storage.
- Metadata persistence.
- Version creation.
- History persistence.
- Outbox event.
- Recovery.

Correlation identifiers must remain consistent.

---

## 25. System Tests

### Scenario A — Metadata-only artifact creation

1. Create a valid project.
2. Submit an artifact creation request without initial content.
3. Verify successful operation.
4. Verify stable artifact identity.
5. Verify `current_version=None`.
6. Verify artifact listing.
7. Verify that content retrieval cannot return a version.

### Scenario B — Artifact creation with initial content

1. Create a valid project.
2. Submit an artifact with initial content.
3. Verify artifact identity.
4. Verify initial version.
5. Verify current-version reference.
6. Retrieve content.
7. Verify byte equality and digest.

### Scenario C — Empty initial content

1. Submit an artifact with `initial_content=b""`.
2. Verify that a content version is created.
3. Verify zero content size.
4. Retrieve the content.
5. Verify that it is empty bytes and not a missing-content result.

### Scenario D — Metadata update

1. Create an artifact.
2. Retrieve its metadata version.
3. Submit a valid update.
4. Verify updated metadata.
5. Verify metadata version increment.
6. Verify history and event intent.

### Scenario E — Unchanged metadata update

1. Create an artifact.
2. Submit an update producing the existing state.
3. Verify `UNCHANGED`.
4. Verify no metadata-version increment.
5. Verify no update event.

### Scenario F — Concurrent metadata updates

1. Create an artifact at metadata version `N`.
2. Submit two conflicting updates using `N`.
3. Verify that no lost update occurs.
4. Verify the final persisted metadata and version.

### Scenario G — Multiple immutable versions

1. Create an artifact with version `V1`.
2. Create `V2`.
3. Create `V3`.
4. Verify current version is `V3`.
5. Retrieve all historical versions.
6. Verify each content digest and byte sequence.
7. Verify historical immutability.

### Scenario H — Stale version creation

1. Create an artifact with current version `V1`.
2. Create `V2`.
3. Submit another request expecting `V1`.
4. Verify a concurrency rejection.
5. Verify current version remains `V2`.
6. Verify no invalid version is established.

### Scenario I — Concurrent version creation

1. Create an artifact with current version `V1`.
2. Submit two simultaneous requests expecting `V1`.
3. Verify only one accepted current-version transition.
4. Verify no historical content is overwritten.
5. Verify correct operation results.

### Scenario J — Content corruption

1. Create an artifact version.
2. Modify the physical content in a controlled test.
3. Request exact-version retrieval.
4. Verify digest mismatch.
5. Verify content is not returned as successful.
6. Verify diagnostic information.

### Scenario K — Missing content

1. Create a valid artifact version.
2. Remove its physical content in a controlled test.
3. Request retrieval.
4. Verify unavailable-content error.
5. Verify that version metadata remains identifiable.

### Scenario L — Lost response and idempotency

1. Submit a version-creation request.
2. Complete persistence.
3. Simulate loss of the response.
4. Repeat the request with the same idempotency key.
5. Verify the original result is returned.
6. Verify no duplicate version is created.

### Scenario M — Idempotency conflict

1. Submit a valid creation request.
2. Reuse its idempotency key with different content.
3. Verify `ARTIFACT_DUPLICATE_OPERATION`.
4. Verify the original artifact and operation remain unchanged.

### Scenario N — Interrupted content publication

1. Start version creation.
2. Interrupt after content publication but before metadata commit.
3. Restart the component.
4. Reconcile the operation.
5. Verify that no incomplete version is exposed.
6. Verify that content is retained or cleaned up only when safe.

### Scenario O — Interrupted metadata persistence

1. Start version creation.
2. Commit version metadata and current-version update.
3. Simulate loss of the response.
4. Recover the operation.
5. Verify that the original version is returned.
6. Verify no duplicate version is created.

### Scenario P — Unknown operation outcome

1. Interrupt an operation where the final outcome cannot be established.
2. Verify `UNKNOWN`.
3. Verify that the operation is not blindly repeated.
4. Reconcile the operation.
5. Verify its authoritative final result.

### Scenario Q — Project isolation

1. Create artifacts in two projects.
2. Query one project.
3. Attempt to retrieve another project's artifact or content without authorization.
4. Verify isolation.
5. Verify that identifiers and cursors do not bypass project scope.

### Scenario R — Approval exact-version reference

1. Create artifact version `V1`.
2. Create an approval request referencing `V1`.
3. Create artifact version `V2`.
4. Resolve the approval's artifact reference.
5. Verify that it still identifies `V1`.
6. Verify that `V2` does not inherit approval.

### Scenario S — Filesystem path traversal

1. Submit artifact names and metadata containing traversal patterns.
2. Attempt to exploit storage path resolution.
3. Verify that all content remains inside the controlled storage root.
4. Verify that physical paths are not exposed.

### Scenario T — Restart and historical retrieval

1. Create an artifact with several versions.
2. Restart the component.
3. Retrieve the artifact.
4. List its versions.
5. Retrieve historical content.
6. Verify exact identity, ordering and integrity.

---

## 26. Test Coverage and Quality Gates

### 26.1. Coverage targets

| Test category | Target |
|---|---:|
| Public contract validation | 95% |
| Artifact creation branches | 95% |
| Metadata concurrency branches | 100% |
| Version concurrency branches | 100% |
| Content-integrity branches | 100% |
| Idempotency branches | 95% |
| Recovery branches | 90% |
| Error mapping | 90% |
| Security-critical branches | 100% |

Line coverage is supplementary. Critical invariants require explicit behavioral tests.

### 26.2. Mandatory quality gates

The component must not be accepted if:

- Artifact identities can be duplicated or reassigned.
- Historical version content can be modified.
- Current-version updates can bypass concurrency checks.
- Metadata updates can overwrite concurrent changes.
- Exact-version retrieval can fall back to another version.
- Corrupted content can be returned as successfully verified.
- Public contracts expose physical storage paths.
- Unknown outcomes can be blindly retried.
- Recovery can delete content that may be referenced.
- Project isolation can be bypassed.
- Metadata changes and required Outbox event intent can become inconsistent.
- Approval or Git responsibilities are duplicated.

---

## 27. Test Execution Strategy

### 27.1. Development cycle

During implementation:

1. Run contract tests after changing public contracts.
2. Run creation tests after changing artifact registration.
3. Run metadata tests after changing update logic.
4. Run version tests after changing version management.
5. Run content tests after changing storage or retrieval.
6. Run integrity tests after changing digest handling.
7. Run concurrency tests after changing conditional persistence.
8. Run recovery tests after changing operation lifecycle.
9. Run integration tests after changing component dependencies.
10. Run the complete suite before accepting a component change.

### 27.2. Continuous integration

The CI pipeline should execute:

1. Static type checking.
2. Linting and formatting.
3. Contract tests.
4. Unit tests.
5. Component tests.
6. SQLite persistence tests.
7. Filesystem storage tests.
8. Integration tests.
9. Security tests.
10. Concurrency tests.
11. Recovery tests.
12. Architecture tests.
13. System tests.

### 27.3. Failure injection

The implementation must provide controlled test seams for:

- SQLite failures.
- Filesystem failures.
- Partial content writes.
- Content publication failures.
- Digest verification failures.
- Outbox failures.
- Process interruption.
- Unknown outcomes.

Test-only controls must not become public application operations.

### 27.4. Test environment

Use temporary SQLite databases and isolated filesystem roots.

No test may depend on a real Git repository, external storage provider or production project.

---

## 28. Acceptance Criteria

ArtifactRepository is considered ready for implementation acceptance when:

1. All public contracts are verified.
2. Artifact creation works with and without initial content.
3. Empty content is handled correctly.
4. Metadata updates enforce optimistic concurrency.
5. Version creation enforces expected-current-version concurrency.
6. Historical versions remain immutable.
7. Exact-version retrieval is correct.
8. Content digest and size are verified.
9. Missing content is distinguished from missing versions.
10. Project-scoped listing and pagination are correct.
11. Idempotency prevents duplicate logical operations.
12. Unknown outcomes require reconciliation.
13. Cross-storage consistency is demonstrated through failure injection.
14. Recovery does not expose incomplete versions.
15. Recovery does not delete potentially referenced content.
16. History remains immutable and traceable.
17. Outbox event intent is consistent with persisted changes.
18. Project isolation and filesystem security tests pass.
19. ApprovalService can resolve exact artifact versions.
20. ContextBuilder can retrieve authorized exact-version content.
21. GitService responsibilities remain separate.
22. All mandatory quality gates pass.
23. The complete test suite passes in CI.

---

## 29. Related Documents

- `docs/03-architecture/artifact-repository-design.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/03-architecture/components.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/03-architecture/project-service-design.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/03-architecture/context-builder-design.md`
- `docs/04-specifications/context-builder-interfaces.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`

---

**End of document**