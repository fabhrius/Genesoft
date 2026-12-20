# ArtifactRepository — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/artifact-repository-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal

---

## 1. Purpose

This document defines the test strategy for the ArtifactRepository component.

The objective is to verify that ArtifactRepository:

- Maintains stable artifact identities.
- Creates and preserves immutable artifact versions.
- Correctly manages artifact metadata.
- Supports exact-version retrieval.
- Preserves content integrity.
- Enforces project ownership and isolation.
- Implements optimistic concurrency.
- Prevents duplicate logical operations through idempotency.
- Maintains consistency between metadata, version records and physical content.
- Publishes artifact events consistently through the existing Transactional Outbox.
- Handles persistence failures and uncertain outcomes.
- Recovers interrupted operations without duplicating logical effects or deleting valid content.
- Preserves the responsibility boundaries established by the platform architecture.

The strategy covers normal operation, validation failures, persistence, content storage, concurrency, recovery, security, integration and complete artifact workflows.

### 1.1. Scope

The tests cover the public `ArtifactRepositoryService` interface and its internal application components.

They also verify interactions with:

- ProjectService.
- ApprovalService.
- Orchestrator and the established authorization path.
- EventPublisher and the existing Event Log / Transactional Outbox infrastructure.
- SQLite persistence.
- Controlled filesystem content storage.
- WorkspaceManager and GitService integration boundaries where applicable.

### 1.2. Out of scope

The following responsibilities are tested primarily by their owning components:

- Project identity and project business rules: `ProjectService`.
- Human approval lifecycle and decisions: `ApprovalService`.
- Central authorization policies: `Orchestrator`.
- Workspace creation, isolation and lifecycle: `WorkspaceManager`.
- Git operations: `GitService`.
- Event persistence, delivery and consumer tracking infrastructure.
- General filesystem security mechanisms outside the artifact storage boundary.
- User interface rendering and interaction details.
- External identity-provider behavior.

ArtifactRepository tests may verify the contracts with these components but must not duplicate their internal test suites.

---

## 2. Testing Objectives

The strategy must demonstrate that:

1. Every artifact has a stable identity.
2. Every artifact belongs to exactly one project.
3. Artifact creation supports both metadata-only creation and creation with initial content.
4. Initial content creates the first immutable version.
5. Every persisted version has a unique exact-version identity.
6. Version numbers increase correctly.
7. Historical versions cannot be modified or overwritten.
8. The current-version reference always identifies a valid version belonging to the artifact.
9. Artifact metadata updates respect optimistic concurrency.
10. Version creation respects optimistic concurrency.
11. Concurrent version creation cannot silently overwrite another accepted version.
12. Exact-version retrieval never substitutes the current version.
13. Content retrieval verifies digest and content size.
14. Missing content and missing version are distinguishable outcomes.
15. Content-storage failures cannot produce false successful artifact operations.
16. Duplicate requests do not create duplicate artifacts or versions.
17. Incompatible reuse of an idempotency key is rejected.
18. Unknown operation outcomes are reconciled before another execution.
19. Artifact metadata, version records and Outbox events remain consistent.
20. Recovery does not delete content that may be referenced by a valid version.
21. Artifact operations respect project isolation and trusted actor identity.
22. ApprovalService can verify the exact artifact version associated with an approval request.
23. ArtifactRepository does not duplicate project, workflow, task, approval, workspace or Git responsibilities.

---

## 3. Testing Principles

The test strategy follows these principles:

1. **Contract-first testing:** Public data structures, method signatures and invariants must be verified independently of implementation details.
2. **Deterministic execution:** Tests must not depend on live LLM responses, external services or nondeterministic timing.
3. **Immutable history:** Tests must verify that persisted artifact versions cannot be modified.
4. **Exact-version semantics:** Tests must verify that operations retrieve the requested version, never an implicit substitute.
5. **Content integrity:** Persisted content must match its expected digest and size.
6. **Transactional consistency:** Metadata, version records and Outbox intent must remain consistent.
7. **Filesystem/database boundary:** Failure injection must cover interruption between physical content operations and database transactions.
8. **Concurrency safety:** Simultaneous metadata and version updates must not silently overwrite each other.
9. **Idempotency:** Duplicate logical operations must not create duplicate effects.
10. **Uncertain outcomes:** Unknown persistence or operation outcomes must be tested explicitly.
11. **Recovery safety:** Recovery must preserve valid data and avoid destructive assumptions.
12. **Security boundaries:** Project isolation, trusted actor identity and controlled storage access must be verified.
13. **Responsibility isolation:** Business rules must remain with their owning components.
14. **Failure injection:** Persistence, storage and dependency failures must be simulated systematically.
15. **No unsafe retries:** Tests must prove that uncertain operations are reconciled before potentially duplicating an effect.
16. **Observable behavior:** Operation identifiers, correlation information and relevant diagnostic information must be preserved.

---

## 4. Test Levels and Organization

### 4.1. Test levels

| Level | Objective |
|---|---|
| Contract | Verify public data structures, method signatures and invariants. |
| Unit | Verify validation, version rules and application behavior. |
| Component | Verify interactions between ArtifactRepository internal components. |
| Persistence | Verify actual SQLite behavior and transactional consistency. |
| Content storage | Verify controlled filesystem persistence and content integrity. |
| Integration | Verify interactions with platform services and event infrastructure. |
| Concurrency | Verify simultaneous operations and optimistic locking. |
| Recovery | Verify reconciliation after interruption and uncertain outcomes. |
| Security | Verify authorization boundaries, project isolation and storage protection. |
| Architecture | Verify dependency direction and responsibility ownership. |
| System | Verify complete artifact workflows through the authorized platform path. |

### 4.2. Test doubles

Unit and component tests should use controlled implementations of:

- `FakeProjectService`.
- `FakeArtifactRepository`.
- `FakeArtifactOperationRepository`.
- `FakeArtifactHistoryRepository`.
- `FakeArtifactContentManager`.
- `FakeArtifactValidator`.
- `FakeArtifactVersionManager`.
- `FakeEventPublisher`.
- `FakeClock`.
- `FakeIdentifierProvider`.
- Controlled trusted execution and authorization contexts.

Test doubles must reproduce the public contract semantics, especially:

- Repository update outcomes.
- Exact-version lookup.
- Idempotency.
- Operation state transitions.
- Content integrity results.
- Concurrency conflicts.
- Unknown outcomes.

A fake repository must not silently accept operations that a real persistence implementation would reject.

### 4.3. Test data

Test data should include:

- Projects `PROJECT-A` and `PROJECT-B`.
- Artifacts of every supported `ArtifactType`.
- Artifacts with no initial content.
- Artifacts with initial content.
- Artifacts with multiple versions.
- Empty content.
- Small binary content.
- Text content.
- Content at the configured size limit.
- Content exceeding the configured size limit.
- Different metadata values.
- Different trusted actors.
- Valid and invalid source references.
- Operations in every supported `ArtifactOperationState`.

Each test must use isolated identifiers and controlled storage.

### 4.4. Deterministic execution

Tests must control:

- Identifier generation.
- Clock values.
- Content digest calculation.
- Filesystem failures.
- Database failures.
- Event persistence.
- Concurrent execution ordering.
- Operation interruption points.

Tests must not rely on arbitrary sleeps to coordinate concurrency.

Synchronization barriers, controlled repository implementations and explicit failure injection should be preferred.

---

## 5. Contract Tests

### 5.1. Enumerations

Verify all declared values of:

- `ArtifactType`.
- `ArtifactOperationStatus`.
- `ArtifactRepositoryUpdateStatus`.
- `ArtifactOperationType`.
- `ArtifactOperationState`.
- `ArtifactEventType`.

Tests must verify that:

1. Every documented value exists.
2. No unsupported value is accepted by validation.
3. Enum values remain stable.
4. Serialization and deserialization preserve their identity.
5. Invalid values produce controlled validation errors.

### 5.2. ArtifactSnapshot

Verify:

1. Required identifiers are non-empty.
2. `artifact_type` is a valid `ArtifactType`.
3. `name` is non-empty.
4. Optional description semantics are preserved.
5. Timestamps are timezone-aware.
6. `updated_at` does not precede `created_at`.
7. `metadata_version` is positive.
8. `current_version=None` is valid for an artifact without content.
9. A non-null `current_version` identifies a version belonging to the artifact.
10. Metadata cannot be modified through the public snapshot.
11. Physical storage paths are not exposed.
12. Mutating internal persistence objects cannot change an already returned snapshot.

### 5.3. ArtifactVersionReference

Verify:

1. Both identifiers are required.
2. Empty identifiers are rejected.
3. The reference identifies one exact version.
4. It does not grant authorization.
5. It does not imply approval or validation.
6. Equality and serialization preserve exact identity.

### 5.4. ArtifactVersionSnapshot

Verify:

1. Required identifiers are non-empty.
2. `version_number` is positive.
3. `artifact_type` matches the parent artifact.
4. Digest and algorithm are present.
5. `content_size` is non-negative.
6. `created_at` is timezone-aware.
7. `created_by` is present and trusted.
8. Optional source reference semantics are preserved.
9. Metadata is immutable.
10. No physical storage path is exposed.
11. Version metadata cannot be modified after persistence.

### 5.5. ArtifactContent

Verify:

1. The content reference identifies the requested version.
2. Returned bytes match the persisted version.
3. `content_size` equals the actual byte length.
4. Digest metadata matches the version snapshot.
5. Content is immutable from the caller's perspective.
6. Content from another version cannot be returned accidentally.
7. Invalid content cannot be returned as a successful result.

### 5.6. ArtifactCreationRequest

Verify:

- Required project, type and name.
- Empty-name rejection.
- Valid optional description.
- Metadata immutability.
- Optional initial content.
- Empty initial content as a valid supplied content value.
- Optional source reference.
- Rejection of invalid artifact types.
- Rejection of unsupported content.
- Content-size validation.
- Absence of caller-controlled artifact identity.
- Absence of caller-controlled timestamps.
- Absence of physical storage paths.

Verify that omitted initial content and an explicitly supplied empty byte sequence are not treated as equivalent.

### 5.7. ArtifactUpdateRequest

Verify:

1. Artifact identity is required.
2. Expected metadata version is positive.
3. At least one mutable field is supplied.
4. Empty names are rejected.
5. Omitted fields remain unchanged.
6. Explicit clearing of optional fields follows the implementation's defined update representation.
7. Metadata updates are immutable at the boundary.
8. Project ownership cannot be modified.
9. Artifact type cannot be modified.
10. Artifact identity cannot be modified.
11. Current-version reference cannot be directly assigned.
12. Historical content cannot be modified through metadata updates.

### 5.8. ArtifactVersionCreationRequest

Verify:

1. Artifact identity is required.
2. Expected current version may be `None` only for an artifact without an existing version.
3. Content is required.
4. Empty content is accepted as a valid byte sequence.
5. Metadata is immutable.
6. Optional source reference is preserved.
7. Version identity cannot be supplied by the caller.
8. Version number cannot be supplied by the caller.
9. Physical storage paths cannot be supplied.
10. The expected current version is checked atomically.

### 5.9. Listing contracts

Verify `ArtifactListQuery`, `ArtifactListResult`, `ArtifactVersionListQuery` and `ArtifactVersionListResult`.

Tests must cover:

- Required project or artifact identifiers.
- Positive page limits.
- Maximum configured page size.
- Valid artifact-type filters.
- Duplicate filter rejection.
- Empty filters.
- Name filtering.
- Opaque cursors.
- Stable ordering.
- Immutable result collections.
- Correct `next_cursor` behavior.
- No cross-project results.
- No cross-artifact version results.

### 5.10. ArtifactRequestMetadata

Verify:

1. `correlation_id` is required.
2. `idempotency_key` is required.
3. `causation_id` may be absent.
4. Empty values are rejected.
5. Metadata is immutable.
6. Metadata does not grant authorization.
7. Correlation and causation values are propagated correctly.
8. Idempotency scope is respected.

### 5.11. ArtifactOperationResult

Verify all combinations of operation status and result fields.

In particular:

- `SUCCESS` includes the authoritative resulting artifact.
- Successful version creation includes the corresponding version snapshot.
- Metadata-only creation may return no version snapshot.
- `REJECTED` does not claim an unpersisted artifact.
- Confirmed `FAILED` does not claim an unpersisted artifact.
- `UNKNOWN` preserves the operation identifier.
- Non-success results include a controlled error.
- Sensitive internal information is not exposed.

### 5.12. ArtifactOperationSnapshot

Verify:

- Required identifiers.
- Valid operation type and state.
- Optional artifact and version identifiers.
- Idempotency key.
- Request fingerprint.
- Timezone-aware timestamps.
- Valid state transitions.
- Preservation of completed operation information.
- Immutability of historical operation information.

### 5.13. Event contracts

Verify:

- Valid event types.
- Required event identifiers.
- Project and artifact identity.
- Version identity for `ARTIFACT_VERSION_CREATED`.
- Operation identity.
- Correlation and causation metadata.
- Timezone-aware event timestamp.
- Trusted actor identity.
- Absence of complete content and physical paths.

---

## 6. Artifact Creation Tests

### 6.1. Successful creation without initial content

Verify:

1. A valid request creates one artifact.
2. The artifact receives a stable identifier.
3. Project ownership is persisted correctly.
4. `current_version` is `None`.
5. No version record is created.
6. `metadata_version` is initialized correctly.
7. `ARTIFACT_CREATED` is persisted.
8. The operation is marked completed.
9. The result contains the authoritative artifact snapshot.

### 6.2. Successful creation with initial content

Verify:

1. Artifact identity is created.
2. Initial content is stored.
3. Content digest is calculated correctly.
4. Content size is correct.
5. The first version is created with `version_number=1`.
6. The current-version reference identifies the first version.
7. Artifact and version records are persisted consistently.
8. Both relevant event intents are persisted.
9. The operation is completed only after its required state is confirmed.
10. The returned artifact and version snapshots match persisted state.

### 6.3. Invalid creation requests

Verify rejection of:

- Missing project.
- Nonexistent project.
- Empty name.
- Unsupported artifact type.
- Invalid metadata.
- Invalid source reference.
- Content exceeding the configured limit.
- Invalid request metadata.
- Unauthorized creation.
- Malformed content input.

Rejected requests must not leave partial artifact records.

### 6.4. Artifact identity and uniqueness

Verify:

1. Every new logical artifact receives a distinct identity.
2. Duplicate identity creation is rejected.
3. A repeated idempotent request returns the original artifact.
4. Different projects can contain artifacts with otherwise identical names.
5. Artifact identity is stable after metadata updates.
6. Artifact identity is not changed when a new version is created.

### 6.5. Project ownership

Verify:

- Artifacts are associated with the requested project.
- Project ownership cannot be changed through metadata updates.
- A request cannot create an artifact for a nonexistent project.
- A caller cannot use an artifact identifier to bypass project isolation.

### 6.6. Atomic creation persistence

For metadata-only and content-bearing creation, verify consistency between:

- Artifact metadata.
- Version records.
- Content storage.
- Operation record.
- History entry.
- Outbox event intent.

Inject failures at each relevant persistence boundary.

A failed or interrupted operation must not produce a false successful result.

---

## 7. Artifact Retrieval Tests

### 7.1. Retrieval by identifier

Verify:

1. Existing artifacts are retrieved correctly.
2. Nonexistent artifacts return `None`.
3. Returned snapshots match persisted state.
4. Retrieval does not expose physical storage paths.
5. Retrieval does not expose mutable persistence objects.
6. Access is restricted to authorized project scope.

### 7.2. Exact-version metadata retrieval

Verify:

1. Existing versions return the correct snapshot.
2. Nonexistent versions return `None`.
3. A version belonging to another artifact cannot be retrieved through the wrong reference.
4. Historical versions remain retrievable after new versions are created.
5. Retrieval never substitutes the current version.
6. Version metadata remains unchanged over time.

### 7.3. Exact-version content retrieval

Verify:

- Correct content is returned.
- Content digest is verified.
- Content size is verified.
- Empty content is handled correctly.
- Binary content is preserved.
- Historical content is preserved.
- Missing content produces a controlled availability error.
- Corrupted content produces an integrity error.
- Content from another version is never returned.
- Retrieval does not modify artifact state.

### 7.4. Content integrity

Test content integrity with:

- Correct digest.
- Incorrect digest.
- Truncated content.
- Modified content.
- Missing storage object.
- Unexpected storage object.
- Zero-length content.
- Binary content containing arbitrary byte values.

An integrity failure must never be converted into a successful content retrieval.

---

## 8. Artifact Listing Tests

### 8.1. Basic listing

Verify:

1. Only artifacts belonging to the requested project are returned.
2. Type filters are applied correctly.
3. Name filters are applied correctly.
4. An empty filter returns all matching artifacts.
5. Results use stable ordering.
6. Empty projects return an empty result.
7. Invalid project identifiers produce controlled errors.

### 8.2. Pagination

Verify:

- First-page retrieval.
- Intermediate pages.
- Last page.
- Empty result.
- Page size limits.
- Opaque cursor handling.
- Invalid cursor handling.
- No duplicated artifact within a stable dataset.
- No missing artifact within a stable dataset.

### 8.3. Changes during pagination

Verify behavior when artifacts are created or updated between page requests.

The implementation must follow the documented pagination semantics: pages are evaluated against data available when each page is queried, not a global snapshot.

Tests must verify stable ordering and correct cursor handling without assuming snapshot isolation across separate requests.

### 8.4. Version history listing

Verify:

1. Versions belong to the requested artifact.
2. Version ordering is descending by `version_number`.
3. Tie-breaking is deterministic.
4. Pagination is stable.
5. Historical versions remain visible.
6. Version listing does not retrieve or modify content.

---

## 9. Metadata Update Tests

### 9.1. Successful updates

Verify:

- Name changes.
- Description changes.
- Metadata changes.
- Multiple-field updates.
- Correct `updated_at`.
- Correct `metadata_version` increment.
- Persisted snapshot reflects the requested state.
- `ARTIFACT_UPDATED` is generated.

### 9.2. Invalid updates

Verify rejection of:

- Missing artifact.
- Empty name.
- Invalid metadata.
- Invalid expected metadata version.
- Attempts to change project ownership.
- Attempts to change artifact type.
- Attempts to change artifact identity.
- Attempts to modify historical version content.
- Attempts to assign the current-version reference directly.

### 9.3. Unchanged updates

Verify that an update requesting the already persisted state:

1. Returns the appropriate successful operation semantics.
2. Does not increment `metadata_version`.
3. Does not change `updated_at`.
4. Does not generate `ARTIFACT_UPDATED`.
5. Does not modify history unnecessarily.
6. Does not create an additional logical state transition.

The public operation result must correctly represent the confirmed no-change outcome.

### 9.4. Historical preservation

Verify that metadata updates do not alter:

- Existing version identities.
- Version numbers.
- Content digests.
- Content sizes.
- Version creation timestamps.
- Version provenance.
- Historical content.

### 9.5. Repository outcome mapping

Verify correct handling of:

| Repository outcome | Expected application behavior |
|---|---|
| `UPDATED` | Confirm successful update |
| `UNCHANGED` | Confirm no effective change |
| `NOT_FOUND` | Return artifact-not-found outcome |
| `VERSION_MISMATCH` | Return metadata concurrency conflict |

No repository outcome may be interpreted ambiguously.

---

## 10. Artifact Version Creation Tests

### 10.1. First version creation

For an artifact initially created without content, verify:

1. The artifact exists.
2. `expected_current_version=None` is accepted.
3. The first version receives `version_number=1`.
4. A unique version identity is generated.
5. Content is persisted and verified.
6. The current-version reference is updated.
7. The artifact metadata version is updated according to the implementation contract.
8. `ARTIFACT_VERSION_CREATED` is persisted.
9. The operation is completed.

### 10.2. Subsequent version creation

Verify:

1. The artifact exists.
2. The expected current version matches.
3. A new version identity is generated.
4. The version number increases correctly.
5. Previous versions remain unchanged.
6. New content is persisted.
7. The current-version reference points to the new version.
8. The corresponding event is persisted.
9. The operation result contains the new version snapshot.

### 10.3. Invalid version creation

Verify rejection of:

- Nonexistent artifact.
- Invalid expected current version.
- Stale expected current version.
- Invalid content.
- Content exceeding configured limits.
- Invalid metadata.
- Invalid source reference.
- Unauthorized operation.
- Invalid request metadata.

No historical version may be modified by an invalid request.

### 10.4. Empty content

Verify that an explicitly supplied empty byte sequence:

- Is accepted when otherwise valid.
- Produces a valid content digest.
- Has `content_size=0`.
- Is distinguishable from omitted content.
- Can be retrieved correctly.
- Passes integrity verification.

### 10.5. Historical immutability

After creating several versions, verify that:

- Earlier version identifiers remain unchanged.
- Earlier version numbers remain unchanged.
- Earlier digests remain unchanged.
- Earlier content remains byte-for-byte identical.
- Earlier metadata remains unchanged.
- The current-version reference changes only through accepted version creation.
- No update operation can overwrite historical content.

### 10.6. Identical content in different operations

Verify that two legitimate operations with different idempotency identities may create separate logical versions even if their content bytes are identical.

Content-level deduplication, if implemented internally, must not merge logical version identities or alter operation semantics.

---

## 11. Optimistic Concurrency Tests

### 11.1. Metadata concurrency

Verify:

1. An update with the current expected metadata version succeeds.
2. An update with a stale version is rejected.
3. A rejected update does not modify metadata.
4. A rejected update does not increment the version.
5. A rejected update does not generate an event.
6. Two simultaneous updates using the same expected version cannot both overwrite the same state.
7. The resulting state corresponds to one valid accepted update.

### 11.2. Version concurrency

Verify:

1. Version creation with the current expected version succeeds.
2. Version creation with a stale expected version is rejected.
3. Two simultaneous version creations using the same expected current version cannot both establish competing current versions.
4. The losing operation cannot overwrite the winning version.
5. Version numbers remain consistent.
6. Historical versions remain immutable.
7. The current-version reference always identifies a persisted version.

### 11.3. Repository concurrency

Test the `ArtifactRepositoryUpdateStatus` outcomes:

- `UPDATED`.
- `UNCHANGED`.
- `NOT_FOUND`.
- `VERSION_MISMATCH`.

Verify that each result corresponds to the actual persisted state.

### 11.4. Concurrent idempotent requests

Verify that simultaneous requests using the same idempotency identity:

- Do not create duplicate artifacts.
- Do not create duplicate versions.
- Do not create duplicate logical events.
- Reconcile with the same operation.
- Reject incompatible request fingerprints.

### 11.5. Concurrency under persistence failure

Inject database failures during concurrent operations.

Verify that:

- No partial metadata transition is reported as successful.
- No conflicting current-version references are persisted.
- Unknown outcomes remain identifiable.
- Recovery can establish the authoritative outcome.

---

## 12. Idempotency Tests

### 12.1. Artifact creation idempotency

Verify:

1. The first valid request creates one artifact.
2. An equivalent repeated request returns the original operation result.
3. No duplicate artifact identity is created.
4. No duplicate initial version is created.
5. No duplicate event intent is persisted.

### 12.2. Version creation idempotency

Verify:

1. The first request creates one logical version.
2. Repeating the same request returns or reconciles with the original result.
3. A repeated request does not create a second version.
4. The original version remains current when appropriate.
5. The original content and digest remain unchanged.

### 12.3. Metadata update idempotency

Verify that a repeated equivalent metadata update does not create duplicate state transitions.

An effective no-change result must not increment `metadata_version` or create unnecessary events.

### 12.4. Incompatible key reuse

Verify that reusing an idempotency key with a different request fingerprint:

- Is rejected.
- Does not create another artifact.
- Does not create another version.
- Does not modify the original operation.
- Returns a controlled `ARTIFACT_DUPLICATE_OPERATION` error.

### 12.5. Request fingerprint

Verify that the fingerprint:

- Is deterministic.
- Includes semantically relevant request fields.
- Includes the content digest for content-bearing requests.
- Does not depend on transient processing timestamps.
- Does not expose raw content.
- Distinguishes incompatible requests.

### 12.6. Idempotency scope

Verify that idempotency identities cannot cause unintended collisions between unrelated operation contexts or projects.

The effective scope must match the documented implementation policy.

### 12.7. Lost response after successful operation

Simulate:

1. Operation successfully persists its effects.
2. The response is lost before the caller receives it.
3. The caller repeats the request with the same idempotency identity.
4. The original operation is recovered.
5. No duplicate logical effect is created.

---

## 13. History Tests

### 13.1. History creation

Verify that relevant operations generate the expected history entries:

- Artifact creation.
- Version creation.
- Effective metadata update.

### 13.2. History content

Verify that history entries preserve:

- History identifier.
- Project identifier.
- Artifact identifier.
- Optional version identity.
- Operation type.
- Trusted actor identity.
- Timestamp.
- Correlation identifier.
- Relevant non-sensitive summary.

### 13.3. History immutability

Verify that existing history entries cannot be modified or deleted through public artifact operations.

### 13.4. History consistency

Verify that history records correspond to confirmed state changes.

Rejected or failed operations must not produce history entries falsely indicating successful changes.

### 13.5. History isolation

Verify that history queries cannot expose information belonging to unauthorized projects.

### 13.6. History pagination

Verify stable ordering, cursor handling and correct page boundaries.

---

## 14. Event and Transactional Outbox Tests

### 14.1. Event generation

Verify:

| Operation | Expected event |
|---|---|
| Artifact creation | `ARTIFACT_CREATED` |
| Artifact creation with initial content | `ARTIFACT_CREATED` and `ARTIFACT_VERSION_CREATED` |
| Effective metadata update | `ARTIFACT_UPDATED` |
| New version creation | `ARTIFACT_VERSION_CREATED` |

No event must be generated for an unchanged metadata update.

### 14.2. Event payload

Verify:

- Event identity.
- Event type.
- Project identity.
- Artifact identity.
- Exact version where applicable.
- Operation identity.
- Correlation identity.
- Causation identity.
- Timestamp.
- Trusted actor identity.

Verify that events do not contain:

- Complete artifact content.
- Physical storage paths.
- Credentials.
- Sensitive metadata.
- Unnecessary implementation details.

### 14.3. Transactional consistency

Verify that metadata and version changes are persisted atomically with their corresponding Outbox event intent.

For an operation involving initial content, verify that the event intent is consistent with the confirmed artifact and version state.

### 14.4. Event persistence failure

Inject Outbox persistence failures.

Verify that the corresponding metadata transaction is not reported as successful if the event intent required by the operation was not persisted.

### 14.5. Event delivery failure

Verify that a failure during event delivery does not invalidate an already committed artifact operation.

The existing Event Log infrastructure must preserve delivery and retry responsibilities.

### 14.6. Duplicate event delivery

Verify that duplicate event delivery does not create duplicate artifact state or version records.

Consumer idempotency is tested primarily by the existing Event Log infrastructure; ArtifactRepository tests must verify the event identity and payload required for that behavior.

### 14.7. Event ordering and versions

Verify that event payloads identify the correct artifact and exact version.

Tests must not assume a global event ordering beyond the ordering guarantees established by the existing Event Log infrastructure.

---

## 15. Persistence Integration Tests

### 15.1. Basic metadata persistence

Verify SQLite persistence of:

- Artifact identity.
- Project ownership.
- Artifact type.
- Name and description.
- Metadata.
- Current-version reference.
- Metadata concurrency version.
- Version records.
- Operation records.
- History records.

### 15.2. Version persistence

Verify:

- Unique version identities.
- Sequential version numbers.
- Correct parent artifact relationship.
- Correct project ownership.
- Correct content digest.
- Correct content size.
- Immutable historical records.
- Correct current-version reference.

### 15.3. Constraints and integrity

Verify database constraints for:

- Unique artifact identity.
- Unique version identity.
- Version-to-artifact relationship.
- Project ownership references.
- Valid current-version relationship.
- Operation identity.
- Idempotency uniqueness.
- Referential integrity.

### 15.4. Transaction rollback

Inject failures during:

- Artifact creation.
- Initial version persistence.
- Metadata update.
- New version persistence.
- Current-version update.
- History persistence.
- Outbox persistence.

Verify that the SQLite transaction does not leave partially committed logical state.

### 15.5. Database restart

Verify that after closing and reopening the database:

- Artifact metadata is preserved.
- Version history is preserved.
- Current-version references are valid.
- Operation records are preserved.
- Idempotency information is preserved.
- History records are preserved.
- Outbox records are preserved.

### 15.6. Schema constraints

Verify that invalid relationships and duplicate records are rejected by the persistence implementation.

Application-level validation must not be the only protection against corrupted relationships.

### 15.7. Migration compatibility

When database migrations are introduced, verify:

- Migration from the previous supported schema.
- Preservation of existing artifacts.
- Preservation of historical versions.
- Preservation of operation records.
- Preservation of content references.
- Preservation of referential integrity.
- Safe rollback or documented recovery behavior where supported.

### 15.8. Pagination persistence tests

Verify that persisted artifact and version queries return the correct stable ordering and cursor behavior.

### 15.9. Filesystem and database boundary

Verify that database transactions and filesystem operations are coordinated according to the defined persistence sequence.

A successful filesystem write alone must never be interpreted as a successfully persisted artifact version.

---

## 16. Content Storage Tests

### 16.1. Basic storage

Verify:

- New content can be persisted.
- Content can be retrieved.
- Empty content is supported.
- Binary content is preserved.
- Content size is correct.
- Content digest is correct.
- Different logical versions remain independently addressable.

### 16.2. Temporary content handling

Verify that temporary content:

- Is created only in controlled storage.
- Is associated with the correct operation.
- Cannot be accessed through arbitrary caller-supplied paths.
- Is not exposed as a public artifact version before metadata persistence succeeds.
- Can be reconciled after interruption.

### 16.3. Final content publication

Verify that content publication:

- Uses controlled storage locations.
- Does not overwrite an existing immutable version.
- Produces a stable internal reference.
- Is compatible with the metadata persistence sequence.
- Can be reconciled after interruption.

### 16.4. Storage failures

Inject:

- Permission errors.
- Insufficient storage.
- I/O errors.
- Partial writes.
- Failed final publication.
- Missing temporary content.
- Missing final content.
- Corrupted content.
- Unexpected filesystem state.

Verify that failures produce controlled operation outcomes.

### 16.5. Storage cleanup

Verify that cleanup:

- Removes only content known to be unreferenced and safe to delete.
- Does not remove content referenced by a persisted version.
- Does not remove content belonging to another operation.
- Is safe to repeat.
- Does not silently delete data when the operation outcome is unknown.

### 16.6. Content-size limits

Verify:

- Content exactly at the configured limit.
- Content below the limit.
- Content above the limit.
- Empty content.
- Boundary behavior for binary content.

Content exceeding the configured limit must be rejected before uncontrolled storage consumption.

### 16.7. Digest verification

Verify that the implementation calculates and validates the declared digest algorithm consistently.

Tests must detect:

- Wrong digest.
- Truncated content.
- Modified content.
- Incorrect content size.
- Missing storage object.

The algorithm must be consistent between storage and retrieval.

---

## 17. Recovery and Uncertain Outcome Tests

### 17.1. Operation inspection

Verify:

- Existing operation retrieval.
- Missing operation behavior.
- Correct operation state.
- Correct operation type.
- Correct artifact and version identifiers.
- Preservation of idempotency information.
- Preservation of request fingerprint.

### 17.2. Artifact creation recovery

Simulate interruption at relevant stages:

1. Before operation record creation.
2. After operation record creation.
3. During temporary content storage.
4. After temporary content persistence.
5. After digest verification.
6. After final content publication.
7. Before artifact metadata transaction.
8. During artifact metadata persistence.
9. After artifact and version records are persisted.
10. Before Outbox intent persistence.
11. After Outbox intent persistence.
12. Before operation completion is recorded.
13. After operation completion but before the caller receives the result.

Verify that recovery establishes the correct outcome without creating duplicate artifacts or versions.

### 17.3. Metadata update recovery

Simulate interruption before and after metadata persistence.

Verify that recovery:

- Determines whether the update was committed.
- Does not apply the same logical update twice.
- Preserves the original operation identity.
- Does not overwrite a subsequent legitimate update.

### 17.4. Version creation recovery

Simulate interruption at each content and metadata persistence boundary.

Verify that recovery:

- Detects an already persisted version.
- Detects content without a corresponding version.
- Detects incomplete temporary content.
- Verifies content integrity.
- Preserves the current-version relationship.
- Does not create a duplicate version.
- Does not delete referenced content.
- Does not mark an uncertain operation as failed without evidence.

### 17.5. Unknown outcomes

Verify that an operation whose final outcome cannot be established:

- Remains identifiable.
- Is represented as `UNKNOWN`.
- Preserves its operation identity.
- Cannot be blindly repeated.
- Requires reconciliation.
- Can later be resolved to a confirmed outcome when evidence becomes available.

### 17.6. Recovery idempotency

Executing recovery repeatedly must not:

- Create additional artifacts.
- Create additional versions.
- Modify historical versions.
- Duplicate history entries.
- Duplicate logical Outbox events.
- Delete valid content.

### 17.7. Recovery safety

Verify that recovery never deletes content when:

- A version record references it.
- Another operation may reference it.
- The operation outcome is unknown.
- Metadata cannot be reliably inspected.
- Integrity verification is inconclusive.

### 17.8. Recovery boundaries

Verify that ArtifactRepository recovery does not:

- Change task state.
- Change project lifecycle state.
- Change approval decisions.
- Modify workflow progression.
- Restart technical executions.
- Perform Git operations.
- Manage workspace lifecycle.

Those responsibilities remain with their owning components.

---

## 18. Integration Tests

### 18.1. Integration with ProjectService

Verify:

1. Artifact creation validates project existence.
2. A nonexistent project is rejected.
3. Project ownership is preserved.
4. ProjectService remains the authoritative project source.
5. ArtifactRepository does not duplicate project persistence.
6. Project lifecycle state is not independently managed by ArtifactRepository.

Use the real ProjectService contract with controlled test persistence where practical.

### 18.2. Integration with ApprovalService

Verify the exact-version read contract.

Scenarios:

1. Create an artifact with an initial version.
2. Retrieve its exact version through `ArtifactVersionReader`.
3. Create a second version.
4. Retrieve the original version again.
5. Verify that the original version remains unchanged.
6. Verify that a new approval can reference the new version independently.
7. Verify that a missing version returns `None`.
8. Verify that a version from another artifact cannot be substituted.
9. Verify that an approval referencing an older version remains bound to that exact version.

ApprovalService must not need access to filesystem paths or ArtifactRepository persistence internals.

### 18.3. Integration with Orchestrator

Verify:

- Mutating operations follow the established authorization path.
- Unauthorized operations are rejected.
- Trusted actor identity is preserved.
- Agent-provided identity cannot override the trusted execution context.
- ArtifactRepository does not independently grant permissions.
- Read and write access are restricted to authorized project scope.

### 18.4. Integration with Event infrastructure

Verify:

- Events are persisted through the existing Transactional Outbox.
- Event identifiers are stable.
- Event payloads identify the exact artifact version.
- Event delivery failure does not create duplicate artifact state.
- ArtifactRepository does not introduce an independent event system.

### 18.5. Integration with WorkspaceManager

Verify that controlled workspace outputs can be passed to ArtifactRepository through the defined integration boundary.

Verify that:

- Workspace paths are not accepted as arbitrary public storage paths.
- ArtifactRepository does not manage workspace lifecycle.
- Workspace isolation is not bypassed.
- Untrusted workspace output is validated before persistence.

### 18.6. Integration with GitService

Verify that Git references may be preserved as provenance metadata where supported.

Verify that:

- ArtifactRepository does not execute Git commands.
- ArtifactRepository does not create branches or commits.
- Git synchronization remains owned by GitService.
- Git references do not replace artifact-version identity.

### 18.7. Integration with WorkflowCoordinator

Verify that WorkflowCoordinator can use artifact events and authoritative artifact queries to determine whether required artifacts exist.

Verify that:

- WorkflowCoordinator does not create artifact versions independently.
- Artifact creation does not automatically change workflow state.
- ArtifactRepository does not manage workflow progression.

### 18.8. Integration with TaskService

Verify that task-related artifact references can be preserved without changing task lifecycle.

Artifact creation must not automatically complete or activate a task.

---

## 19. Concurrency Tests

### 19.1. Simultaneous metadata updates

Run simultaneous updates against the same artifact and expected metadata version.

Verify that:

- No silent overwrite occurs.
- At most one conflicting update succeeds.
- The losing request receives an explicit concurrency outcome.
- Persisted metadata is internally consistent.

### 19.2. Simultaneous version creation

Run simultaneous version-creation requests against the same artifact and expected current version.

Verify that:

- Only one operation can establish the new current version against that expected state.
- The other operation receives a controlled conflict.
- No duplicate version number is assigned.
- Historical content remains unchanged.
- Current-version reference remains valid.

### 19.3. Concurrent operations on different artifacts

Verify that operations on independent artifacts do not interfere with one another unnecessarily.

### 19.4. Concurrent duplicate requests

Verify that simultaneous requests with the same idempotency identity produce one logical operation.

### 19.5. Concurrent recovery

Verify that two recovery attempts cannot:

- Complete the same operation inconsistently.
- Publish conflicting versions.
- Delete content another recovery process needs.
- Duplicate operation effects.

### 19.6. Concurrency during storage failure

Inject storage failure while concurrent version creation is occurring.

Verify that no operation can establish an invalid current-version reference or report unverified content as successful.

### 19.7. Pagination concurrency

Verify listing behavior while artifacts or versions are created concurrently.

Tests must respect the documented per-query pagination semantics and must not assume a global snapshot.

---

## 20. Security Tests

### 20.1. Authorization boundaries

Verify that:

- Unauthorized artifact creation is rejected.
- Unauthorized metadata updates are rejected.
- Unauthorized version creation is rejected.
- Unauthorized content retrieval is rejected.
- Authorization cannot be bypassed through internal repository methods exposed outside the trusted boundary.

### 20.2. Trusted actor identity

Verify that:

- Artifact provenance uses trusted actor identity.
- Agent-supplied identity is not accepted as authoritative.
- A caller cannot impersonate another actor by modifying request metadata.
- Actor identity is preserved in operation and history records.

### 20.3. Project isolation

Verify that:

- Artifacts cannot be retrieved across unauthorized project boundaries.
- Content cannot be retrieved through another project's artifact reference.
- Listing is restricted to the requested authorized project.
- History is project-scoped.
- Version identifiers cannot be used to bypass ownership checks.

### 20.4. Filesystem security

Verify:

- Path traversal is prevented.
- Arbitrary storage paths are rejected.
- Symlink escapes are prevented.
- Storage access is restricted to the controlled root.
- Temporary and final storage locations are protected.
- Public contracts do not expose physical paths.
- Storage errors do not reveal sensitive internal details.

### 20.5. Content handling

Verify that arbitrary artifact content is treated as untrusted data.

The system must not execute content during persistence or retrieval.

Content must not be interpreted as a filesystem path or executable instruction by the storage layer.

### 20.6. Sensitive information

Verify that:

- Logs do not contain complete artifact contents.
- Events do not contain secrets.
- Error messages do not expose credentials.
- Metadata is not logged indiscriminately.
- Operation fingerprints do not reveal raw content.

---

## 21. Architectural Boundary Tests

Architectural tests must verify the responsibility separation defined by the platform architecture.

### 21.1. ProjectService boundary

ArtifactRepository may query ProjectService for project validation.

It must not implement project creation, project updates or project lifecycle rules.

### 21.2. ApprovalService boundary

ArtifactRepository provides artifact and exact-version information.

It must not create approval requests, record decisions or maintain approval status.

### 21.3. Orchestrator boundary

ArtifactRepository must not implement a competing central authorization mechanism.

It must not allow agents to bypass the established authorization path.

### 21.4. Workflow boundary

ArtifactRepository must not modify project phases, workflow states or task states.

### 21.5. GitService boundary

ArtifactRepository must not depend on Git command execution or repository synchronization.

### 21.6. WorkspaceManager boundary

ArtifactRepository must not create, select or destroy workspaces.

### 21.7. Persistence boundary

Public application contracts must not expose:

- SQLite connections.
- SQL statements.
- Filesystem paths.
- Filesystem handles.
- Storage-provider implementation objects.

### 21.8. Dependency direction

Verify that:

- Application contracts depend on domain abstractions.
- Infrastructure implements persistence and content-storage protocols.
- Domain rules do not depend on SQLite or filesystem APIs.
- Other components depend on the public ArtifactRepository contract rather than its internal implementation.

### 21.9. No duplicate state ownership

Verify that artifact identity, metadata and version history have one authoritative owner.

Other components may retain references but must not maintain competing artifact state.

---

## 22. Error Handling Tests

### 22.1. Error classification

Verify correct mapping of:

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

### 22.2. Error distinction

Verify that:

- Missing artifact differs from missing version.
- Missing version differs from unavailable content.
- Unavailable content differs from corrupted content.
- Metadata concurrency conflict differs from version concurrency conflict.
- Confirmed failure differs from unknown outcome.
- Authorization failure does not expose resource details unnecessarily.

### 22.3. Error propagation

Verify that dependency failures are translated into controlled platform errors.

Internal exceptions must not escape the public application boundary without controlled handling.

### 22.4. Error safety

Verify that errors do not expose:

- Physical storage paths.
- SQL statements.
- Credentials.
- Complete artifact contents.
- Internal implementation stack traces.
- Sensitive metadata.

### 22.5. Retry behavior

Verify that only operations with confirmed safe retry semantics may be retried.

An unknown outcome must require reconciliation before a potentially duplicating operation is executed.

---

## 23. Observability Tests

### 23.1. Structured logging

Verify that relevant operations include:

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

### 23.2. Sensitive information

Verify that logs do not contain:

- Complete content.
- Credentials.
- Unnecessary metadata.
- Physical storage paths.

### 23.3. Metrics

Verify that local metrics correctly account for:

- Artifact creation.
- Metadata updates.
- Version creation.
- Content retrieval.
- Storage failures.
- Integrity failures.
- Metadata concurrency conflicts.
- Version concurrency conflicts.
- Unknown operations.
- Recovery outcomes.
- Content-storage consumption.

### 23.4. Traceability

Verify that a complete operation can be correlated across:

- Artifact operation records.
- Artifact history.
- Artifact events.
- Relevant ProjectService interactions.
- Relevant ApprovalService interactions.

Correlation information must remain consistent across the operation.

---

## 24. System Tests

System tests must verify complete workflows through the public platform execution path.

### Scenario A — Create an artifact without content

1. Create a valid project.
2. Request artifact creation without initial content.
3. Verify artifact identity.
4. Verify `current_version=None`.
5. Retrieve the artifact.
6. Verify the persisted event.

### Scenario B — Create an artifact with initial content

1. Create a valid project.
2. Submit an artifact with initial content.
3. Verify artifact creation.
4. Verify first version creation.
5. Retrieve exact version metadata.
6. Retrieve and verify content.
7. Verify both event intents.

### Scenario C — Create a new artifact version

1. Create an artifact with initial content.
2. Create a new version using the expected current version.
3. Verify the new version number.
4. Verify the current-version reference.
5. Retrieve the previous version.
6. Verify historical content remains unchanged.

### Scenario D — Reject stale version creation

1. Create an artifact with one version.
2. Record its current-version reference.
3. Create a new version.
4. Attempt another version creation using the stale reference.
5. Verify rejection.
6. Verify the accepted version remains current.
7. Verify no unintended version or event was created.

### Scenario E — Concurrent version creation

1. Create an artifact with one version.
2. Submit two simultaneous version-creation requests using the same expected current version.
3. Verify that only one establishes the new current version.
4. Verify that the other receives a controlled conflict.
5. Verify version history and content integrity.

### Scenario F — Update artifact metadata

1. Create an artifact.
2. Update its metadata using the correct metadata version.
3. Verify the metadata version increment.
4. Verify the event.
5. Repeat the same resulting update.
6. Verify no additional state change or event.

### Scenario G — Recover interrupted content publication

1. Start a version-creation operation.
2. Interrupt it after content publication but before metadata completion.
3. Restart the component.
4. Recover the operation.
5. Verify the authoritative outcome.
6. Verify no duplicate version.
7. Verify no valid content was deleted.

### Scenario H — Recover after successful persistence and lost response

1. Create an artifact or version successfully.
2. Simulate loss of the response.
3. Repeat the original request with the same idempotency key.
4. Verify that the original operation is returned.
5. Verify that no duplicate logical resource is created.

### Scenario I — Reject incompatible idempotency-key reuse

1. Create an artifact using an idempotency key.
2. Reuse the key with different request content.
3. Verify rejection.
4. Verify the original artifact remains unchanged.

### Scenario J — Verify exact-version approval compatibility

1. Create an artifact with version `V1`.
2. Submit `V1` to ApprovalService.
3. Create version `V2`.
4. Retrieve `V1` through the artifact-version reader.
5. Verify the approval still references `V1`.
6. Verify `V2` requires an independent approval request.

### Scenario K — Reject cross-project access

1. Create two projects.
2. Create an artifact in the first project.
3. Attempt to access it through an unauthorized second-project context.
4. Verify that metadata and content are not disclosed.

### Scenario L — Detect content corruption

1. Create an artifact version.
2. Modify its stored content through a controlled test fixture.
3. Request content retrieval.
4. Verify integrity failure.
5. Verify that corrupted content is not returned as a successful result.
6. Verify diagnostic information is recorded safely.

### Scenario M — Preserve artifact boundaries

1. Create an artifact.
2. Associate its reference with a task.
3. Verify that artifact creation does not change task status.
4. Verify that artifact creation does not advance workflow phase.
5. Verify that approval status remains owned by ApprovalService.

### Scenario N — Recover an unknown operation

1. Interrupt an operation at a point where its outcome cannot be determined.
2. Mark or detect the operation as `UNKNOWN`.
3. Request recovery.
4. Verify that no blind retry occurs.
5. Verify that the operation remains identifiable until sufficient evidence is available.

---

## 25. Test Coverage and Quality Criteria

### 25.1. Functional coverage

All public methods must have tests for:

- Successful operation.
- Invalid request.
- Missing resources.
- Relevant dependency failures.
- Authorization failures.
- Persistence failures.
- Unknown outcomes where applicable.

### 25.2. State-transition coverage

All relevant transitions of `ArtifactOperationState` must be tested.

Tests must verify that invalid transitions are rejected.

### 25.3. Version coverage

Tests must cover:

- No-version artifact.
- First version.
- Multiple versions.
- Historical version retrieval.
- Concurrent version creation.
- Stale version rejection.
- Content corruption.
- Recovery of incomplete version creation.

### 25.4. Failure coverage

Failure injection must cover:

- SQLite transaction failures.
- Filesystem write failures.
- Content publication failures.
- Content retrieval failures.
- Digest mismatches.
- Outbox persistence failures.
- Interrupted operations.
- Lost responses.
- Dependency unavailability.

### 25.5. Coverage targets

Recommended minimum targets:

| Test category | Target |
|---|---:|
| Domain validation and version rules | 95% |
| Application-service decision branches | 90% |
| Error mapping | 90% |
| Idempotency and recovery branches | 90% |
| Persistence and content-storage critical paths | 90% |

Line coverage is supplementary.

Critical invariants must have explicit tests even when line coverage is already high.

### 25.6. Quality gates

The component must not be considered ready when:

- Historical versions can be modified.
- Exact-version retrieval is unreliable.
- Content integrity is not verified.
- Concurrent version creation can corrupt current-version state.
- Idempotency can create duplicate logical versions.
- Unknown outcomes can be blindly retried.
- Recovery can delete potentially referenced content.
- Metadata and Outbox event intent can become inconsistent.
- Project isolation can be bypassed.

---

## 26. Test Execution Strategy

### 26.1. Development cycle

During implementation:

1. Run contract tests after modifying public data structures.
2. Run unit tests after modifying domain or application logic.
3. Run content-storage tests after modifying storage behavior.
4. Run persistence tests after modifying repositories or schema.
5. Run concurrency and recovery tests after changing operation lifecycle logic.
6. Run integration tests after changing component dependencies.
7. Run the full test suite before accepting a component change.

### 26.2. Continuous integration

The CI pipeline should execute:

1. Static type checking.
2. Linting and formatting checks.
3. Contract tests.
4. Unit tests.
5. Component tests.
6. Persistence tests.
7. Content-storage tests.
8. Integration tests.
9. Concurrency tests.
10. Recovery tests.
11. Security tests.
12. Architecture tests.

### 26.3. Test environment

Tests must use isolated temporary databases and controlled temporary storage directories.

They must not access production artifact storage.

### 26.4. Test isolation

Each test must clean up its own temporary resources.

Cleanup must not depend on successful completion of the operation being tested.

Tests must not share mutable artifact state unless the scenario explicitly requires concurrent access.

### 26.5. Failure injection

Failure injection must support deterministic interruption at relevant persistence boundaries.

The implementation should provide controlled test seams without exposing test-only controls in the public application interface.

### 26.6. Deterministic timing

Tests must use a controlled clock when timestamps or operation ordering matter.

They must not rely on arbitrary timing delays.

---

## 27. Acceptance Criteria

The ArtifactRepository component is considered ready for implementation acceptance when:

1. All public contract tests pass.
2. All artifact identity and ownership tests pass.
3. Artifact versions are immutable.
4. Exact-version retrieval is correct.
5. Content integrity is verified.
6. Metadata and version concurrency are enforced.
7. Idempotency prevents duplicate logical operations.
8. Unknown outcomes are safely reconciled.
9. Filesystem and SQLite failure scenarios are covered.
10. Recovery preserves valid content.
11. Event intent is transactionally consistent with persisted state changes.
12. Project isolation and authorization boundaries are verified.
13. ApprovalService can retrieve exact artifact-version metadata.
14. Historical versions remain independently retrievable.
15. No public contract exposes storage-specific implementation details.
16. No component duplicates ArtifactRepository responsibilities.
17. Architectural boundary tests pass.
18. System scenarios A through N pass.
19. Critical quality gates are satisfied.
20. The complete test suite passes in the CI environment.

---

## 28. Related Documents

- `docs/03-architecture/artifact-repository-design.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/05-quality/project-service-test-strategy.md`
- `docs/05-quality/approval-service-test-strategy.md`

---

**End of document**