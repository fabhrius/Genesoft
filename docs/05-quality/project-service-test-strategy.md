# ProjectService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `project-service-test-strategy.md`  
**Version:** 0.3  
**Date:** 2026-12-31  
**Status:** Approved  
**Destination:** `docs/05-quality/project-service-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the `ProjectService` component.

The objective is to verify that ProjectService:

- Creates and manages project administrative information correctly.
- Preserves stable project identity.
- Retrieves and lists projects consistently.
- Validates project information and references.
- Supports safe administrative updates.
- Enforces optimistic concurrency.
- Manages current project selection independently of lifecycle state.
- Prevents duplicate project creation through durable idempotency.
- Publishes project events through the established event infrastructure.
- Participates correctly in local transaction boundaries.
- Handles persistence failures and uncertain outcomes safely.
- Preserves historical project information.
- Validates trusted execution context bindings.
- Respects authorization and component boundaries.
- Provides sufficient traceability for diagnosis and recovery.

The strategy covers unit, component, contract, persistence, integration, concurrency, security, recovery, architecture and system-level tests.

It must remain consistent with:

- `project-service-design.md`
- `project-service-interface.md` version 0.3
- The platform error contract.
- The TrustedExecutionContext contract.
- The Event Infrastructure Interface Specification.
- The established persistence and Unit of Work contracts.
- The existing WorkflowService and WorkflowCoordinator contracts.

## 2. Scope

### 2.1. In scope

The following areas are covered:

- Project creation.
- Project retrieval.
- Project listing and pagination.
- Project administrative updates.
- Project reference management.
- Project selection and deselection.
- Project validation.
- Project identity and uniqueness.
- Contract immutability.
- Optimistic concurrency.
- Creation idempotency.
- Idempotency scope and request fingerprint.
- TrustedExecutionContext validation.
- Transactional Unit of Work behavior.
- Operation traceability.
- Event publication and transactional outbox integration.
- Persistence consistency.
- Failure handling.
- Recovery and uncertain outcomes.
- Authorization boundaries.
- Security and sensitive-data protection.
- Architectural dependency boundaries.
- Logging and observability.

### 2.2. Out of scope

The following responsibilities belong to other components and must not be reimplemented or duplicated in ProjectService tests:

- Project phases and lifecycle transitions: `WorkflowService`.
- Workflow progression and coordination: `WorkflowCoordinator`.
- Central authorization decisions: `Orchestrator`.
- Task management and dependencies: `TaskService`.
- Human approval management: `ApprovalService`.
- Agent lifecycle and execution: `AgentManager`.
- Technical execution and scheduling: `ExecutionController`.
- Artifact contents and version management: `ArtifactRepository`.
- Git operations: `GitService`.
- Workspace isolation: `WorkspaceManager`.
- Resource budgets and reservations: `ResourceManager`.
- Event persistence, delivery and consumer processing infrastructure.
- Global platform configuration and secret management.

ProjectService tests may verify integration contracts with these components but must not test their internal business rules.

### 2.3. Contract version under test

This strategy targets `project-service-interface.md` version 0.3.

The test suite must verify the following repository outcomes:

`RepositoryUpdateStatus`:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

`ProjectSelectionUpdateStatus`:

- `UPDATED`
- `UNCHANGED`
- `PROJECT_NOT_FOUND`
- `VERSION_MISMATCH`

The two status types are independent contracts and must not be interchanged.

The test suite must also verify:

- `ProjectSelectionRepositoryResult`.
- `ProjectCreationIdempotencyRecord`.
- `ProjectUnitOfWork`.
- Explicit `TrustedExecutionContext` parameters on every public ProjectService operation.
- The canonical selection event `PROJECT_SELECTION_CHANGED`.

It must not retain tests that assume repository update operations return only a boolean or that selection updates use `RepositoryUpdateStatus`.

## 3. Testing Principles

1. Test public contracts independently of implementation details.
2. Use deterministic tests and controlled dependencies.
3. Prefer fakes and in-memory repositories for unit and component tests.
4. Use the real SQLite adapter for persistence integration tests.
5. Verify both permitted behavior and prohibited behavior.
6. Test failure paths as thoroughly as successful operations.
7. Treat project identity as independent of project names.
8. Never duplicate lifecycle state in ProjectService.
9. Verify optimistic concurrency under concurrent updates.
10. Test idempotency using repeated requests and simulated communication failures.
11. Treat uncertain outcomes as distinct from confirmed failures.
12. Verify that project changes and their required outbox records are atomic.
13. Verify that creation idempotency records participate in the same local transaction as creation.
14. Preserve historical information and operation traceability.
15. Avoid arbitrary wall-clock delays in concurrency and recovery tests.
16. Do not require a live LLM provider for ProjectService tests.
17. Do not assume that a selected project is operationally active.
18. Do not infer authorization from the identity or content of a request.
19. Verify that no component boundary is bypassed.
20. Distinguish effective state changes from valid no-op operations.
21. Verify that no-op operations do not increment versions or produce state-change events.
22. Test repository outcomes independently and verify their correct mapping to public service results.
23. Verify referential integrity at the persistence transaction boundary, not only through application-level checks.
24. Verify the trusted context for every public operation, including queries.
25. Verify that Unit of Work completion is explicit and never inferred from context-manager exit.
26. Do not test implementation details that are not guaranteed by an approved contract.

## 4. Test Architecture

### 4.1. Main test levels

The test suite should be organized into the following levels:

| Level | Purpose |
|---|---|
| Unit | Verify value-object validation and individual application-service behavior. |
| Component | Verify ProjectService behavior with controlled collaborators. |
| Contract | Verify public contracts and repository interfaces. |
| Persistence | Verify actual persistence behavior using SQLite. |
| Integration | Verify interactions with EventPublisher and transaction infrastructure. |
| Concurrency | Verify simultaneous operations and optimistic locking. |
| Recovery | Verify reconciliation after interrupted or uncertain operations. |
| Security | Verify trusted-context binding, authorization boundaries and sensitive-data protection. |
| Architecture | Verify dependency and responsibility boundaries. |
| System | Verify complete project-management use cases through the authorized application path. |

### 4.2. Test doubles

Unit and component tests should use controlled implementations of:

- `ProjectRepository`.
- `ProjectSelectionRepository`.
- `ProjectCreationIdempotencyRepository`.
- `EventPublisher`.
- `ProjectUnitOfWork`.
- Clock and identifier providers, where applicable.

Test doubles must expose enough control to simulate:

- Successful persistence.
- Duplicate identifiers.
- Missing projects.
- Stale versions.
- Unchanged updates.
- Persistence exceptions.
- Event publication failures.
- Interrupted operations.
- Unknown operation outcomes.
- Concurrent modifications.
- Referential-integrity violations.
- Idempotency key conflicts.
- Existing idempotency records.
- Transaction commit and rollback outcomes.
- Confirmed and uncertain commit results.

A fake must not silently behave differently from the real repository or transaction contract.

Fakes must distinguish all defined repository outcomes and preserve the transaction boundaries established by the interfaces.

### 4.3. Test data

Tests should use isolated project records with deterministic identifiers and timestamps.

A common project fixture should include:

- Project identifier.
- Name.
- Description.
- Objectives.
- Restrictions.
- Preferences.
- Optional configuration reference.
- Optional repository reference.
- Optional artifact collection reference.
- Creation and update timestamps.
- Version.

Tests must not depend on a particular project name being globally unique unless a separate product rule explicitly requires it.

Selection fixtures must include:

- Selected project identifier or `None`.
- Last effective selection timestamp or `None`.
- Independent selection version.

The initial selection fixture must be:

```python
ProjectSelectionSnapshot(
    project_id=None,
    updated_at=None,
    version=0,
)
```

Idempotency fixtures must include:

- Scope.
- Idempotency key.
- Request fingerprint.
- Original operation identifier.
- Original operation result.
- Creation timestamp.

Trusted execution fixtures must include:

- Actor identifier.
- Authorized operation.
- Project scope or platform scope.
- Authorization decision reference.

### 4.4. Deterministic execution

Tests should control:

- Time.
- Identifier generation.
- Repository state.
- Event publication.
- Transaction boundaries.
- Idempotency storage.
- Concurrent execution order.
- Trusted execution context values.

Concurrency tests must use explicit synchronization mechanisms such as barriers, locks or controlled repository hooks.

They must not depend on arbitrary sleeps to create a presumed race condition.

## 5. Contract Tests

### 5.1. Immutability

Verify that public request and result contracts preserve their immutability guarantees.

Test cases:

- Request attributes cannot be reassigned after construction.
- Snapshot attributes cannot be reassigned.
- Collections cannot be modified through exposed references.
- Nested preference structures cannot mutate persisted state indirectly.
- Project references cannot be modified after being included in a snapshot.
- Defensive copies or immutable representations prevent external mutation.
- Mapping metadata cannot be changed indirectly through a retained reference.
- Nested collections are protected against mutation.
- Idempotency records cannot be modified through exposed mutable references.
- Operation results stored in idempotency records preserve their original logical result.

A frozen dataclass containing a mutable dictionary must not be considered sufficient protection.

### 5.2. ProjectSnapshot

Verify:

- `project_id` is non-empty.
- `name` is non-empty.
- `version` is positive.
- `created_at` is not later than `updated_at`.
- Timestamps use the required timezone convention.
- References have compatible types.
- Lifecycle phase and operational status are not included as authoritative project attributes.
- `created_at` remains stable during updates.
- `updated_at` changes only after an effective update.
- Snapshot collections and mappings are externally immutable.

### 5.3. ProjectReference

Verify:

- Supported reference types are accepted.
- Unsupported reference types are rejected.
- Empty reference identifiers are rejected.
- Optional version information is handled correctly.
- Metadata follows the required structure.
- Credentials and secrets are not accepted as ordinary metadata.
- The reference does not imply ownership of the referenced resource.
- Metadata is immutable from the consumer's perspective.
- The reference type is consistent with its destination project field.

### 5.4. ProjectCreationRequest

Verify:

- Valid requests are accepted.
- Empty project names are rejected.
- Invalid objectives and restrictions are rejected.
- Invalid preference structures are rejected.
- Invalid configuration references are rejected.
- Missing optional references are handled correctly.
- Initial project information is normalized consistently.
- Callers cannot supply an arbitrary project identifier.
- Lifecycle state cannot be supplied through the creation request.

### 5.5. ProjectUpdateRequest

Verify:

- `project_id` is required.
- `expected_version` is valid.
- At least one actual change is supplied.
- `None` means that a field is not being modified.
- Empty collections explicitly replace existing collections.
- Invalid names are rejected.
- Preference replacement follows the specified semantics.
- Unspecified fields remain unchanged.
- A request with no supplied changes is rejected.
- A request with supplied values identical to current values is accepted as a no-op.
- A no-op does not increment the project version.
- A no-op does not modify `updated_at`.
- A no-op does not publish a state-change event.

### 5.6. ProjectSelectionRequest

Verify:

- A valid project identifier can be selected.
- `None` explicitly clears the selection.
- Invalid version values are rejected.
- Selection requests do not contain lifecycle-transition semantics.
- Selecting the currently selected project is a valid no-op.
- Clearing an already empty selection is a valid no-op.
- No-op selection requests do not increment the selection version or update its timestamp.

### 5.7. ProjectSelectionSnapshot

Verify:

- `project_id` may be `None`.
- `updated_at` may be `None` for the initial state.
- The initial version is zero.
- Effective selection changes advance the version according to the contract.
- No-op operations preserve version and timestamp.
- Selection version is independent of project administrative versions.
- A non-null selected project identifier refers to an existing project in authoritative persistence.

### 5.8. ProjectRequestMetadata

Verify:

- `correlation_id` is valid and non-empty.
- `causation_id` is optional and validated when present.
- `idempotency_key` is optional at the general metadata contract level.
- Creation operations reject missing or invalid idempotency keys.
- Metadata is immutable.
- Transport metadata is not treated as authorization evidence.
- Correlation and causation values are preserved through operation and event traceability.

### 5.9. ProjectCreationIdempotencyRecord

Verify:

- `scope` is non-empty.
- `idempotency_key` is non-empty.
- `request_fingerprint` is valid and stable.
- `operation_id` is non-empty.
- The stored result corresponds to the original logical creation operation.
- `created_at` is valid.
- The record is immutable.
- A record cannot be silently replaced by a different request using the same scope and key.
- A record is not exposed outside its authorized scope.

### 5.10. ProjectSelectionRepositoryResult

Verify:

- `status` uses `ProjectSelectionUpdateStatus`.
- `selection` contains the authoritative selection snapshot.
- Each status has an unambiguous meaning.
- `UPDATED` indicates an effective persisted selection change.
- `UNCHANGED` indicates the requested selection was already effective.
- `PROJECT_NOT_FOUND` indicates the requested non-null project does not exist.
- `VERSION_MISMATCH` indicates a stale selection version.
- Failed outcomes do not imply that selection state was modified.
- No-op outcomes preserve the persisted selection version and timestamp.

### 5.11. Operation results

Verify consistency between:

- `ProjectOperationStatus`.
- Returned project snapshot.
- Returned selection snapshot.
- Error information.
- Operation identifier.

Specific checks:

- `SUCCESS` returns the appropriate resulting snapshot.
- `SUCCESS` for a no-op returns the existing snapshot.
- `REJECTED` contains an appropriate error.
- `FAILED` contains an appropriate error.
- `UNKNOWN` is not interpreted as a confirmed failure.
- An operation result retains its original outcome.
- A later state change does not rewrite a previously returned result.
- A successful no-op is not reported as a rejection.
- A successful result is not returned before persistence is confirmed.

### 5.12. RepositoryUpdateStatus

Verify all defined outcomes:

- `UPDATED`.
- `UNCHANGED`.
- `NOT_FOUND`.
- `VERSION_MISMATCH`.

Verify that:

- Each outcome has an unambiguous meaning.
- `UPDATED` indicates an effective persisted change.
- `UNCHANGED` indicates that the target already has the requested resulting state.
- `NOT_FOUND` identifies a missing target.
- `VERSION_MISMATCH` identifies a stale expected version.
- `UNCHANGED` does not increment the version.
- `NOT_FOUND` does not modify state.
- `VERSION_MISMATCH` does not modify state.
- Repository implementations do not return ambiguous boolean results.

## 6. Project Creation Tests

### 6.1. Successful creation

Verify that a valid creation request:

1. Is validated.
2. Receives a stable generated project identifier.
3. Establishes the initial project information.
4. Initializes version information correctly.
5. Persists the project.
6. Produces the required project-created event.
7. Persists the idempotency operation record.
8. Returns a successful result with the created snapshot.

Verify that the generated identifier is independent of the project name.

Verify that the initial project version is `1`.

Verify that project creation does not independently initialize lifecycle state.

### 6.2. Validation failures

Test:

- Empty name.
- Invalid description.
- Invalid objectives.
- Invalid restrictions.
- Invalid preferences.
- Invalid configuration reference.
- Invalid request metadata.
- Missing required idempotency information.
- Malformed idempotency key.
- Unsupported reference type.
- Invalid nested metadata.

A rejected request must not create a project.

A rejected request must not create an idempotency record that incorrectly represents a completed successful creation.

### 6.3. Project identity and uniqueness

Verify:

- Two projects may have the same name unless a separate uniqueness rule is introduced.
- Different projects always receive different identifiers.
- An existing identifier cannot be reused.
- A duplicate identifier does not overwrite an existing project.
- A failed creation does not leave a partially initialized project record.
- A project identifier remains unchanged after administrative updates.

### 6.4. Initial lifecycle independence

Verify that creating a project does not independently establish or modify lifecycle state.

ProjectService must not:

- Implement phase-transition rules.
- Set an operational status outside the WorkflowService path.
- Assume that successful project persistence means workflow initialization succeeded.

When the wider application flow initializes workflow state, tests must verify that the operations remain independently traceable and recoverable.

### 6.5. Atomic creation persistence

Verify that the following records are consistent:

- Project record.
- Idempotency operation record.
- Event Log record.
- Required Outbox record.

Test failure during each relevant persistence step.

If the transaction fails, the system must not leave a successful project creation without its required idempotency and event/outbox state.

If the commit outcome is uncertain, the service must not blindly repeat creation.

### 6.6. Creation idempotency requirement

Creation requires a non-empty idempotency key even though `ProjectRequestMetadata.idempotency_key` is optional for general request metadata.

Verify:

- Missing key is rejected before persistence.
- Invalid key is rejected.
- The key is scoped using the trusted actor and authorized operation.
- The authorization decision reference is not part of the idempotency scope.
- The request fingerprint is based on canonical semantic creation data.
- Transport metadata is excluded from the fingerprint.
- Generated project identifiers, operation identifiers and timestamps are excluded from the fingerprint.
- Equivalent semantic requests produce the same fingerprint.
- Semantically different requests produce different fingerprints.

### 6.7. Creation idempotency scope

Verify that the idempotency scope is derived from:

- `TrustedExecutionContext.actor_id`.
- `TrustedExecutionContext.authorized_operation`.

Verify that:

- Two different actors do not share the same idempotency scope.
- Different authorized operations do not share the same scope.
- Different authorization decision references for the same actor and operation do not create separate logical idempotency scopes.
- A request cannot retrieve another actor's creation result by reusing the same raw key.
- Request metadata cannot override the trusted scope.

## 7. Project Retrieval Tests

### 7.1. Retrieval by identifier

Verify:

- Existing project identifiers return the correct snapshot.
- Unknown identifiers return `None`.
- Returned information matches persisted administrative information.
- References are returned consistently.
- Lifecycle state is not fabricated or included as authoritative ProjectService data.
- Returned snapshots do not expose mutable internal repository state.

### 7.2. Current project retrieval

Verify:

- A selected project is returned correctly.
- No selection returns `None`.
- Selection references an existing project.
- The returned project is obtained from authoritative project information.
- A missing or inconsistent selected project is reported as a controlled consistency problem.
- Retrieval does not repair or silently modify an inconsistent selection.

### 7.3. Retrieval isolation

Verify that retrieving one project does not:

- Modify another project.
- Change the current selection.
- Modify project lifecycle state.
- Trigger execution.
- Publish unrelated events.
- Change project versions.
- Change timestamps.

### 7.4. Query authorization context

Verify that `get_project`, `list_projects`, `get_current_project` and `get_project_selection` receive and validate `TrustedExecutionContext`.

Queries must not bypass trusted-context validation merely because they do not modify persisted state.

Verify that a query with an invalid context does not expose project or selection information.

## 8. Project Listing Tests

### 8.1. Basic listing

Verify:

- An empty repository returns an empty result.
- Existing projects are returned.
- The configured maximum limit is enforced.
- Invalid limits are rejected or normalized according to the contract.
- The result contains valid project snapshots.
- No unrelated operational data is included.
- Ordering is deterministic.

### 8.2. Pagination

Verify:

- Ordering is deterministic by `project_id`.
- The first page returns the expected records.
- Subsequent pages continue from the correct cursor.
- The final page has no next cursor.
- Invalid or malformed cursors are handled safely.
- A cursor is opaque to consumers.
- Pagination does not accidentally repeat or skip records under the documented consistency model.
- A cursor cannot be interpreted as an arbitrary database query or unrestricted filter.

### 8.3. Changes during pagination

Test project creation and updates between page requests.

The implementation must follow the documented MVP consistency model:

- Each page is evaluated against the data available when that page is requested.
- A global snapshot spanning multiple page requests is not guaranteed.
- Ordering remains deterministic.
- The cursor identifies the continuation position.
- Changes between page requests may affect which records appear in subsequent pages.

Tests must verify that the implementation does not promise snapshot consistency that it does not provide.

Test additions and changes that occur before and after the current continuation position.

At minimum, pagination must not produce undefined ordering or expose malformed records.

### 8.4. Listing authorization context

Verify that listing requires a platform-scoped trusted context.

A context containing a project-specific scope must not be accepted as a platform-wide listing context.

Verify that invalid scope or operation binding prevents data retrieval.

## 9. Administrative Update Tests

### 9.1. Successful updates

Verify independent updates to:

- Project name.
- Description.
- Objectives.
- Restrictions.
- Preferences.

For every effective successful update:

- The correct project is modified.
- Unmodified fields remain unchanged.
- The project version advances according to the contract.
- `updated_at` is updated consistently.
- A corresponding domain event is recorded.
- The returned snapshot reflects the persisted result.
- `created_at` remains unchanged.

### 9.2. Invalid updates

Test:

- Empty name.
- Invalid description.
- Invalid objectives.
- Invalid restrictions.
- Invalid preference structures.
- Empty update requests.
- Invalid expected versions.
- Updates to nonexistent projects.

Invalid requests must not modify persisted information or publish success events.

### 9.3. Update semantics

Verify explicitly:

- `None` does not erase existing values.
- Empty tuples replace existing collections with empty collections.
- Preferences follow replacement semantics.
- Unspecified fields remain unchanged.
- A reference update does not accidentally modify unrelated project attributes.
- Explicitly supplied values equal to existing values are recognized as a no-op.
- A no-op does not increment the project version.
- A no-op does not update `updated_at`.
- A no-op does not publish a state-change event.
- A no-op returns the existing project snapshot with `SUCCESS`.

### 9.4. Historical preservation

Verify that administrative updates:

- Preserve project identity.
- Preserve creation timestamp.
- Do not erase historical project information.
- Do not physically delete the previous project record.
- Do not modify unrelated references.
- Do not rewrite previously returned operation results.

Where historical versions are retained by the persistence design, verify that previous versions remain available according to that design.

### 9.5. Repository outcome mapping

Test each repository result independently.

| Repository result | Expected service behavior |
|---|---|
| `UPDATED` | Return `SUCCESS` with the updated project snapshot. |
| `UNCHANGED` | Return `SUCCESS` with the existing project snapshot. |
| `NOT_FOUND` | Return `REJECTED` with `PROJECT_NOT_FOUND`. |
| `VERSION_MISMATCH` | Return `REJECTED` with `CONCURRENT_MODIFICATION`. |

Verify:

- `UPDATED` corresponds to an effective persisted change.
- `UNCHANGED` does not create a state-change event.
- `NOT_FOUND` does not modify state.
- `VERSION_MISMATCH` does not modify state.
- A repository exception is not converted into an arbitrary `NOT_FOUND` result.
- An uncertain commit outcome is not reported as a confirmed failure.

### 9.6. Trusted context scope for updates

Verify that:

- `update_project` requires a project-scoped context.
- `update_project_reference` requires a project-scoped context.
- The context project identifier matches the request project identifier.
- The authorized operation matches the invoked operation.
- A context for another project is rejected.
- A platform-scoped context is not silently accepted for a project-specific update.
- Invalid context does not cause persistence or event publication.

## 10. Project Reference Tests

### 10.1. Configuration references

Verify:

- A valid configuration reference can be associated.
- An unsupported reference type is rejected.
- An invalid reference identifier is rejected.
- The resulting project snapshot contains the new reference.
- The corresponding event is recorded.
- The configuration contents are not duplicated inside ProjectService.
- An identical reference update is treated as a no-op.

### 10.2. Git repository references

Verify:

- A valid Git repository reference can be associated.
- The reference is stored as project administrative information.
- Invalid references are rejected.
- The corresponding project event is recorded.
- No Git command is executed by ProjectService.
- An identical reference update does not increment the project version or produce an event.

Git operations must remain the responsibility of GitService.

### 10.3. Artifact collection references

Verify:

- A valid artifact collection reference can be associated.
- Invalid references are rejected.
- The resulting project snapshot is correct.
- Artifact contents and versions are not duplicated.
- ProjectService does not invoke artifact storage operations directly.
- An identical reference update is treated as a no-op.

### 10.4. Reference isolation

Verify that updating one reference:

- Does not modify other references.
- Does not modify project identity.
- Does not alter lifecycle state.
- Does not create or delete the referenced resource.
- Does not bypass the owning component's validation contract.
- Does not modify unrelated administrative information.

### 10.5. Reference removal

The current interface defines reference association and replacement but does not explicitly define a reference-removal operation.

Tests must not assume that passing `None` to `ProjectReferenceUpdateRequest.reference` is supported.

Reference removal should remain outside the test suite until an explicit contract is approved.

## 11. Project Selection Tests

### 11.1. Initial selection state

Verify that a new installation or initialized selection repository returns:

```python
ProjectSelectionSnapshot(
    project_id=None,
    updated_at=None,
    version=0,
)
```

Verify:

- The initial selection is empty.
- The initial selection version is zero.
- The initial timestamp is `None`.
- Repeated retrieval returns the same persisted logical state.
- Initializing the selection does not create a selected project.
- Initialization does not publish a selection-change event.

### 11.2. Basic selection

Verify:

- A valid existing project can be selected.
- The selected project identifier is persisted.
- The selection version advances from `0` to `1` on the first effective change.
- The selection timestamp is updated.
- A `PROJECT_SELECTION_CHANGED` event is recorded when required.
- The result returns the correct selection snapshot.
- Project administrative version remains unchanged.

### 11.3. Selection replacement

Verify:

- Selecting another project replaces the previous selection.
- At most one project is selected.
- The previous project remains persisted.
- Selection does not modify either project's administrative information.
- Selection does not alter lifecycle phase or operational status.
- The selection version increases by exactly one.
- The event identifies the resulting selection.

### 11.4. Selection clearing

Verify:

- A request with `project_id=None` clears the selection.
- The selection version advances when a non-empty selection is cleared.
- No project is deleted.
- Clearing selection does not alter lifecycle state.
- The selection timestamp records the effective clearing operation.
- Repeated clearing of an already empty selection is a no-op.
- A no-op clearing request does not increment the version or update the timestamp.
- A no-op clearing request does not publish a selection-change event.

### 11.5. Invalid selection

Verify:

- A nonexistent project cannot be selected.
- Invalid selection versions are rejected.
- A stale selection version does not overwrite a newer selection.
- A failed selection does not leave multiple projects selected.
- A selection update cannot create a reference to an unknown project.
- A nonexistent project request does not clear or otherwise modify the previous selection.
- The selection version remains unchanged after a rejected request.

### 11.6. Repeated selection

Verify:

- Selecting the currently selected project returns `SUCCESS`.
- The existing selection snapshot is returned.
- The selection version does not change.
- The selection timestamp does not change.
- No duplicate `PROJECT_SELECTION_CHANGED` event is published.
- The operation is distinguishable from a failed selection.

### 11.7. Selection and lifecycle independence

This is a mandatory group of tests.

Verify that:

- Selecting a `PAUSED` project does not resume it.
- Selecting a `BLOCKED` project does not unblock it.
- Selecting a project in `WAITING_APPROVAL` does not approve it.
- Selecting a completed project does not reactivate it.
- Selecting a project does not initiate execution.
- Project operational status is not used as a substitute for selection state.
- Clearing selection does not pause or cancel a project.
- Changing selection does not change task, approval or execution state.

### 11.8. Selection repository outcome mapping

Verify the complete mapping for `ProjectSelectionRepositoryResult`.

| Selection repository status | Expected service behavior |
|---|---|
| `UPDATED` | Return `SUCCESS` with the updated selection snapshot. |
| `UNCHANGED` | Return `SUCCESS` with the existing selection snapshot. |
| `PROJECT_NOT_FOUND` | Return `REJECTED` with the applicable project-not-found error. |
| `VERSION_MISMATCH` | Return `REJECTED` with `CONCURRENT_MODIFICATION`. |

Verify that:

- `PROJECT_NOT_FOUND` does not modify selection state.
- `VERSION_MISMATCH` does not modify selection state.
- A failed selection does not publish a selection event.
- The previous selection remains intact after a rejected update.
- The repository result always contains the authoritative selection snapshot required by its contract.
- The service does not confuse `PROJECT_NOT_FOUND` with the project repository's `NOT_FOUND`.

### 11.9. Atomic project existence check

Verify that the selection repository resolves project existence and selection update atomically.

Simulate a project becoming unavailable between preliminary application validation and the selection transaction.

Verify that:

- The selection is not committed against a nonexistent project.
- The operation returns the appropriate repository outcome.
- The previous selection remains unchanged.
- No selection event is recorded.
- The selection version remains unchanged.

## 12. Optimistic Concurrency Tests

### 12.1. Project updates

Verify:

1. A project begins at a known version.
2. An update with the correct expected version succeeds.
3. The persisted version advances.
4. A subsequent update using the old version is rejected.
5. The newer persisted information remains unchanged.
6. A no-op update using the current version does not increment it.

### 12.2. Simultaneous updates

Simulate two updates based on the same project version.

Expected behavior:

- At most one conflicting effective update succeeds.
- The other update receives a controlled concurrency outcome.
- No update silently overwrites the other.
- The final persisted project is internally consistent.
- Events correspond only to committed updates.
- A no-op cannot bypass version validation.

The test must establish the concurrency interleaving deterministically.

### 12.3. Selection concurrency

Verify that two concurrent selection updates using the same selection version cannot both overwrite the selection.

The selection version must be independent of the administrative project version.

Test:

- Two concurrent changes to different projects.
- Two concurrent requests to clear selection.
- Concurrent selection and project administrative update.
- Concurrent selection of a project that becomes unavailable before commit.

Only one conflicting effective selection update may succeed.

### 12.4. Concurrency under persistence failure

Simulate:

- A persistence exception during an update.
- A transaction rollback.
- A version conflict.
- A process interruption during commit.

Verify that the repository never exposes a partially updated project as a confirmed successful result.

### 12.5. Repository outcome atomicity

Verify that repository outcomes are determined consistently with the conditional write.

In particular:

- A missing project returns `NOT_FOUND`.
- An existing project with a stale expected version returns `VERSION_MISMATCH`.
- A matching version with a different resulting state returns `UPDATED`.
- A matching version with an identical resulting state returns `UNCHANGED`.

The implementation must not use a non-atomic check followed by a write that can misclassify a concurrent modification.

### 12.6. Independent version domains

Verify that:

- Project administrative updates do not increment selection version.
- Selection updates do not increment project version.
- A project update does not invalidate an otherwise current selection version.
- A selection update does not invalidate an otherwise current project version.
- Each repository validates only the version belonging to its own aggregate/state contract.

## 13. Idempotency Tests

### 13.1. Creation idempotency

Verify that:

- The first valid request establishes a logical creation operation.
- Repeating the same request with the same idempotency scope and key does not create another project.
- Equivalent requests return the established logical outcome.
- The same key with incompatible request content returns `IDEMPOTENCY_CONFLICT`.
- A different idempotency key represents a different logical operation.
- An idempotency record remains associated with the correct operation and result.
- The original operation identifier is preserved when a retry returns the established result.

### 13.2. Concurrent duplicate requests

Simulate simultaneous creation requests with:

- The same idempotency scope.
- The same idempotency key.
- Equivalent content.

Verify that only one logical project is created.

Both callers must receive a consistent result or a controlled in-progress/unknown outcome.

No duplicate project or duplicate creation event may be produced.

### 13.3. Lost response after successful creation

Simulate:

1. Project creation commits successfully.
2. The response is lost before reaching the caller.
3. The caller retries using the same scope and idempotency key.

Verify that the original project is returned or its operation is reconciled.

No second project may be created.

### 13.4. Incompatible key reuse

Verify that reuse of an idempotency key with different creation content is rejected.

The implementation must compare a stable representation or fingerprint of the logical request rather than relying on object identity.

Test changes to:

- Project name.
- Description.
- Objectives.
- Restrictions.
- Preferences.
- Configuration reference.

### 13.5. Canonical fingerprint behavior

Verify that the fingerprint:

- Includes all semantic creation fields.
- Excludes transport metadata.
- Excludes trusted execution context.
- Excludes authorization decision references.
- Excludes generated project identifiers.
- Excludes generated operation identifiers.
- Excludes generated timestamps.
- Uses a deterministic representation for mappings and nested values.
- Does not depend on dictionary insertion order.
- Distinguishes semantically different requests.
- Treats equivalent representations consistently according to the approved canonicalization rules.

### 13.6. Idempotency boundaries

The interface explicitly guarantees creation idempotency.

Tests must not assume that all administrative updates have full request-level idempotency unless that behavior is separately specified.

Updates must nevertheless avoid duplicate or inconsistent event side effects when their persistence outcome is uncertain.

### 13.7. Idempotency transaction consistency

Verify that the project record, idempotency operation record, Event Log record and required Outbox record are consistent after:

- Successful commit.
- Validation failure.
- Persistence failure.
- Process interruption.
- Lost response.
- Recovery.

A retry must not create a second project because an earlier idempotency record was not visible due to a partial transaction.

### 13.8. Unknown creation outcome

Verify that:

- `UNKNOWN` is not treated as a confirmed rollback.
- The original operation identity is preserved.
- The service does not blindly generate a new project identifier and retry.
- The authoritative idempotency record is used to reconcile a completed logical creation.
- Absence of an idempotency record alone is not considered proof of rollback while the original transaction may remain unresolved.
- A new attempt is permitted only after the original transaction outcome has been established and authoritative evidence confirms non-commit.

## 14. Event and Transactional Outbox Tests

### 14.1. Event publication

Verify that successful effective operations publish the appropriate event through the existing infrastructure.

Canonical event types include:

- `PROJECT_CREATED`
- `PROJECT_INFORMATION_UPDATED`
- `PROJECT_CONFIGURATION_UPDATED`
- `PROJECT_REPOSITORY_LINKED`
- `PROJECT_ARTIFACT_COLLECTION_LINKED`
- `PROJECT_SELECTION_CHANGED`

The final event versions, aggregate identities and payload schemas must match the canonical platform event catalogue.

Verify that:

- Effective changes publish the appropriate event.
- No-op operations do not publish state-change events.
- Rejected operations do not publish success events.
- Failed operations do not publish success events.
- Event publication uses the existing `EventPublisher` and Outbox infrastructure.
- Selection and clearing use the same canonical selection event type.

### 14.2. EventPublisher contract

Verify that ProjectService uses the existing producer-facing contract:

```python
class EventPublisher(Protocol):
    def record(
        self,
        event: EventDraft,
        transaction: TransactionContext,
    ) -> EventPublicationResult:
        ...
```

Verify that:

- The event is recorded using the operation's transaction context.
- EventPublisher does not commit the producer transaction.
- EventPublisher does not roll back the producer transaction.
- EventPublisher does not open an independent transaction for the same publication intent.
- EventPublisher does not report producer transaction completion merely because event persistence succeeded.
- Event publication does not imply that consumers have processed the event.

### 14.3. Event payload

Verify that applicable event payloads contain the information required by the canonical event schema:

- Project identifier, when applicable.
- Event-specific change information.
- Previous and resulting project version, when applicable.
- Previous and resulting selection identifiers, for selection changes.
- Resulting selection version, for selection changes.

The event envelope supplies the event identity, event type, producer, aggregate reference, occurrence timestamp, correlation identifier, causation identifier and operation identifier according to the Event Infrastructure contract.

Verify that payloads do not expose credentials, secrets or unnecessary project configuration contents.

### 14.4. Transactional atomicity

For operations requiring an event:

- Project persistence and Event Log persistence must participate in the same local transaction.
- Outbox publication intent must participate in the same local transaction.
- If project persistence fails, no corresponding committed success event may remain.
- If event or Outbox persistence fails, the project update must not be committed independently when atomicity is required.
- A rollback must leave project and event state consistent.
- No-op operations must not produce an unnecessary Outbox record.

Creation additionally requires consistency between project, idempotency record, Event Log and Outbox record.

Selection changes require atomic persistence of selection state and its required event.

### 14.5. Event identity

Verify that:

- The producer supplies a stable event identity.
- Event identity is preserved during reconciliation of an uncertain persistence outcome.
- A retry does not generate a new event identity merely because a previous response was lost.
- Duplicate persistence attempts do not create multiple logical events.

### 14.6. Event delivery failure

Simulate a successful project operation followed by an event-delivery failure.

Verify:

- The project operation is not repeated.
- The Outbox record remains available for delivery.
- Recovery uses the existing event infrastructure.
- The project operation is not reported as failed merely because delivery is pending after confirmed producer commit.
- The same event is not recreated as a second logical event during recovery.

### 14.7. Duplicate delivery

Verify that duplicate event delivery does not cause ProjectService to repeat the original project operation.

Event-consumer idempotency itself belongs to the event infrastructure and the consuming component.

### 14.8. Event ordering and versions

Verify that event payloads identify the resulting project or selection version where applicable.

For effective project updates, the resulting version must match the committed project snapshot.

For selection updates, the resulting selection version must match the committed selection snapshot.

No-op operations must not generate artificial version progression in the event history.

## 15. Repository Contract Tests

### 15.1. ProjectRepository

Verify that every implementation of `ProjectRepository` satisfies the same behavior.

Test:

- Create and retrieve.
- Duplicate identifier rejection.
- List and pagination.
- Update with the expected version.
- Stale-version rejection.
- Missing-project handling.
- Unchanged-update handling.
- Consistent version increments.
- Transaction rollback.
- Preservation of creation timestamp.
- Modification timestamp behavior.

Every implementation must return the same `RepositoryUpdateStatus` semantics.

### 15.2. ProjectSelectionRepository

Verify:

- Initial selection state.
- Initial version zero.
- Initial timestamp `None`.
- Selection retrieval.
- Selection replacement.
- Selection clearing.
- Version-based concurrency.
- Referential integrity.
- Atomic persistence.
- At most one selected project.
- No-op selection behavior.
- Correct `PROJECT_NOT_FOUND` behavior.
- Correct `VERSION_MISMATCH` behavior.
- Independence from project administrative versions.
- Correct `ProjectSelectionRepositoryResult` construction.

Every implementation must return the same `ProjectSelectionUpdateStatus` semantics.

### 15.3. ProjectCreationIdempotencyRepository

Verify:

- Lookup by scope and idempotency key.
- Missing record behavior.
- Creation of a new record.
- Duplicate scope/key handling.
- Conflict behavior for incompatible fingerprints.
- Preservation of original operation identity and result.
- Transaction participation.
- Correct retrieval after reopening persistence.
- No cross-scope record exposure.
- No silent overwrite of an existing logical creation record.

### 15.4. Repository isolation

Verify that repositories:

- Do not perform authorization.
- Do not implement lifecycle transitions.
- Do not execute Git operations.
- Do not manage artifact contents.
- Do not expose database-specific details through public contracts.
- Do not publish events independently of the established transaction integration.
- Do not interpret project names as project identifiers.
- Do not silently convert missing records into successful updates.
- Do not create trusted execution contexts.
- Do not infer authorization from repository inputs.

### 15.5. Repository result classification

Test the complete outcome matrix for project updates:

| Target exists | Expected version matches | Requested state differs | Expected outcome |
|---|---|---|---|
| No | N/A | N/A | `NOT_FOUND` |
| Yes | No | Any | `VERSION_MISMATCH` |
| Yes | Yes | Yes | `UPDATED` |
| Yes | Yes | No | `UNCHANGED` |

Test the complete selection outcome matrix:

| Target project exists | Selection version matches | Requested selection differs | Expected outcome |
|---|---|---|---|
| No, for non-null target | N/A | N/A | `PROJECT_NOT_FOUND` |
| Yes | No | Any | `VERSION_MISMATCH` |
| Yes | Yes | Yes | `UPDATED` |
| Yes | Yes | No | `UNCHANGED` |
| Clearing selection | No | Any | `VERSION_MISMATCH` |
| Clearing selection | Yes | Already empty | `UNCHANGED` |
| Clearing selection | Yes | Non-empty | `UPDATED` |

The repository must resolve each outcome atomically with the corresponding write decision.

## 16. Unit of Work and Transaction Tests

### 16.1. ProjectUnitOfWork composition

Verify that a ProjectUnitOfWork exposes the required collaborators:

- `project_repository`.
- `selection_repository`.
- `idempotency_repository`.
- `transaction_context`.

Verify that the participating repositories use the same transaction boundary for one effective ProjectService operation.

### 16.2. Explicit commit

Verify that:

- The application operation explicitly invokes `commit()` after successful processing.
- Normal return from `commit()` represents confirmed local transaction commit.
- Repository method success alone is not treated as transaction completion.
- EventPublisher success alone is not treated as transaction completion.
- A successful result is not returned before commit is confirmed.
- A Unit of Work does not commit implicitly on normal context-manager exit.

### 16.3. Rollback

Verify that:

- An established non-commit outcome can be rolled back.
- Rollback does not undo an already confirmed commit.
- Rollback does not delete committed history.
- Rollback does not erase a committed idempotency record.
- Rollback does not remove an Outbox record belonging to a committed operation.
- A rollback failure is surfaced through the applicable persistence and recovery semantics.

### 16.4. Uncertain commit outcomes

Simulate a commit operation whose final result cannot be established.

Verify:

- The operation is represented as `UNKNOWN` where applicable.
- The service does not claim confirmed success.
- The service does not claim confirmed rollback.
- The service does not blindly repeat creation or update.
- Recovery uses operation identity and authoritative persistence evidence.
- An uncertain outcome is not converted into a confirmed failure merely because an exception was raised.

### 16.5. Context manager semantics

Verify:

1. `__enter__` establishes the transaction scope.
2. Participating repositories use the established transaction.
3. The application operation explicitly invokes `commit()`.
4. An exception before commit may trigger rollback when non-commit is established.
5. An uncertain commit outcome remains uncertain.
6. `__exit__` does not silently convert an unknown outcome into a confirmed rollback.
7. The context manager does not suppress relevant transaction exceptions.
8. Normal block exit without explicit commit does not persist a successful operation.

### 16.6. Transaction completion and reuse

Verify that:

- A Unit of Work represents one transaction.
- After confirmed commit or rollback, it cannot be reused.
- Participating repositories cannot continue writing through its completed transaction context.
- Transaction resources are released.
- Multiple effective commits or rollbacks cannot change the recorded operation outcome.
- Independent nested transactions are not introduced for one effective ProjectService operation.

Internal savepoints are permitted only when they do not weaken complete-operation atomicity.

### 16.7. Transaction ownership

Verify that:

- ProjectUnitOfWork owns local transaction completion.
- ProjectService application logic coordinates repository and event operations.
- EventPublisher records event and Outbox intent using the supplied transaction.
- EventPublisher does not independently commit or roll back.
- The concrete transaction handle remains internal to infrastructure adapters.
- The transaction context is not exposed as a public business result.
- No global transaction across independent services is assumed.

## 17. Persistence Integration Tests

The actual SQLite persistence adapter must be tested independently of fake repositories.

### 17.1. Basic persistence

Verify:

- Project creation survives reopening the database.
- Project updates survive reopening the database.
- Project references are persisted correctly.
- Selection survives reopening the database.
- Idempotency records survive reopening the database.
- Timestamps and versions are reconstructed correctly.
- Optional values remain distinguishable from empty values.
- Nested preference structures are reconstructed consistently.
- Initial selection state is correctly initialized.

### 17.2. Constraints and integrity

Verify:

- Duplicate project identifiers are rejected.
- Invalid references cannot be persisted.
- Selection cannot refer to a nonexistent project.
- At most one current project is selected.
- Concurrent updates respect version constraints.
- Failed transactions do not leave inconsistent records.
- Referential integrity is enforced at the transaction boundary.
- Project and selection versions remain independent.
- Duplicate idempotency scope/key records cannot be created.
- Idempotency records cannot be overwritten with incompatible content.

### 17.3. Migration compatibility

When database migrations are introduced, verify:

- A new database can be initialized.
- An existing database can be migrated.
- Existing projects remain accessible after migration.
- Project identifiers remain unchanged.
- Selection information remains consistent.
- Idempotency records remain consistent where migration applies.
- Failed migrations do not leave the database in an unusable intermediate state.
- The initial selection state is established correctly when migrating a database that has no selection record.
- Existing selection versions are not reset during migration.

### 17.4. Persistence errors

Simulate or induce:

- Database unavailable.
- Constraint violations.
- Transaction failures.
- Interrupted writes.
- Database locking.
- Corrupted or incompatible persisted data.

Verify controlled error reporting and safe recovery.

### 17.5. Pagination persistence tests

Verify the actual SQLite adapter:

- Orders records deterministically by `project_id`.
- Encodes and decodes continuation cursors consistently.
- Rejects malformed cursors.
- Does not expose database-specific cursor structures.
- Applies the documented non-snapshot MVP consistency model.
- Handles records added between page requests without malformed results.
- Does not depend on project names for ordering.

### 17.6. Referential-integrity race tests

Simulate a project becoming unavailable between the application's preliminary validation and the selection transaction.

Verify that the persistence adapter does not commit a selection referencing a nonexistent project.

The test must validate the atomic persistence guarantee, not merely the earlier application-level existence check.

### 17.7. Transactional atomicity integration tests

Using the actual SQLite adapter and EventPublisher integration, verify that:

- Project state and Event Log record commit together.
- Project state and Outbox intent commit together.
- Creation idempotency record commits with project creation.
- Selection state and its event commit together.
- A failure in any required write rolls back the complete local transaction when non-commit is established.
- Reopening the database reveals either the complete committed operation or no committed operation.
- No partially committed logical creation is exposed.

## 18. Recovery and Uncertain Outcomes

### 18.1. Creation recovery

Test interruptions at relevant points:

1. Before project persistence.
2. During project persistence.
3. After project persistence but before the response.
4. After event recording but before commit.
5. During idempotency-record persistence.
6. During Outbox persistence.
7. During commit.
8. After commit but before the caller receives confirmation.

Verify that recovery can establish whether the project exists and whether the logical creation operation completed.

### 18.2. Update recovery

Simulate a committed update whose response is lost.

Verify that:

- The persisted project reflects the committed change.
- The service does not blindly repeat the update.
- The operation can be reconciled.
- The corresponding event is not duplicated.
- The project version reflects the committed operation.
- A no-op is not incorrectly converted into an effective update during reconciliation.

### 18.3. Selection recovery

Simulate interruption during selection changes.

Verify that:

- The authoritative selection can be recovered.
- The version remains consistent.
- A previous selection is not accidentally restored over a newer one.
- No duplicate selected-project records are created.
- An already committed selection is not applied a second time.
- A no-op selection does not acquire an artificial new version during recovery.
- A rejected selection does not clear or replace the previous selection.

### 18.4. Unknown outcomes

Verify that an `UNKNOWN` result:

- Retains its operation identifier.
- Is not converted into a confirmed failure.
- Is not treated as permission to repeat the operation.
- Can be reconciled against authoritative persistence and operation records.
- Produces a controlled recovery requirement when necessary.
- Does not cause duplicate project or selection state.
- Does not cause duplicate domain events.
- Does not assume rollback merely because the caller did not receive a response.

### 18.5. Recovery boundaries

ProjectService recovery must remain limited to its own administrative operations.

It must not independently recover:

- Workflow transitions.
- Task execution.
- Agent invocations.
- Git operations.
- Artifact operations.

Those remain with their respective components.

### 18.6. Recovery and transaction consistency

Verify that reconciliation considers the authoritative persisted state, operation identity, idempotency records and event/Outbox state.

The service must not infer that an operation failed merely because the original caller did not receive a response.

### 18.7. Idempotency record reconciliation

Verify that:

- A committed creation can be recovered through its idempotency record.
- The stored result corresponds to the original logical operation.
- The original operation identifier is preserved.
- An absent idempotency record is not treated as proof of rollback while the transaction remains unresolved.
- A retry is allowed only after authoritative evidence establishes that the original transaction did not commit.
- Reconciliation does not create a second project or event.

## 19. Error Handling Tests

Verify the correct error category for each scenario using the central `PlatformError` contract.

| Scenario | Expected error category |
|---|---|
| Invalid request | `INVALID_REQUEST` |
| Missing project | `PROJECT_NOT_FOUND` |
| Duplicate project identifier | `PROJECT_ALREADY_EXISTS` |
| Invalid project information | `INVALID_PROJECT_DATA` |
| Invalid configuration | `INVALID_CONFIGURATION` |
| Invalid project reference | `INVALID_PROJECT_REFERENCE` |
| Unauthorized operation | `UNAUTHORIZED_OPERATION` |
| Invalid trusted context | `INVALID_TRUSTED_CONTEXT`, if defined by the central catalogue |
| Trusted context scope mismatch | The canonical scope/authorization error defined by the central catalogue |
| Stale project or selection version | `CONCURRENT_MODIFICATION` |
| Incompatible idempotency-key reuse | `IDEMPOTENCY_CONFLICT` |
| Required component unavailable | `DEPENDENCY_UNAVAILABLE` |
| Unknown operation outcome | `OPERATION_OUTCOME_UNKNOWN` |
| Reconciliation required | `RECOVERY_REQUIRED` |
| Persistence failure | `PERSISTENCE_ERROR` |
| Unexpected internal failure | `INTERNAL_ERROR` |

The names above must be reconciled with the actual central error catalogue before implementation. This test strategy does not create or redefine error codes.

Additional requirements:

- Errors must use the established `PlatformError` structure.
- Error codes must remain stable.
- Error messages must not be used for programmatic classification.
- Underlying exceptions must not leak through public responses.
- Correlation identifiers must be preserved.
- Errors propagated from collaborators must retain their relevant identity and context.
- `NOT_FOUND` and `VERSION_MISMATCH` must be mapped distinctly.
- `PROJECT_NOT_FOUND` from selection persistence must be mapped distinctly from project repository outcomes.
- `UNCHANGED` must not be converted into an error.
- `UNKNOWN` must not be converted into a confirmed failure.
- Invalid trusted context must not cause persistence or event publication.

## 20. Security and Trusted Execution Context Tests

### 20.1. Trusted context presence and type

Verify that every public ProjectService operation requires an explicit `TrustedExecutionContext`.

This includes:

- `create_project`.
- `get_project`.
- `list_projects`.
- `update_project`.
- `update_project_reference`.
- `get_current_project`.
- `get_project_selection`.
- `select_project`.

Verify that:

- Missing context is rejected.
- An object of the wrong type is rejected.
- Invalid actor identifiers are rejected.
- Invalid authorized operation values are rejected.
- Missing or invalid authorization decision references are rejected.

### 20.2. Authorized operation binding

Verify that:

- The context's `authorized_operation` matches the invoked public operation.
- A context authorized for creation cannot be reused for an update.
- A context authorized for retrieval cannot be reused for selection.
- A context for one operation cannot be used to invoke another operation.
- Request metadata cannot override the authorized operation.
- Idempotency keys do not grant authorization.

The canonical operation identifiers must match the approved Orchestrator and TrustedExecutionContext contracts.

### 20.3. Project-specific scope

For project-specific operations, verify that:

- The context has the required project scope.
- The context project identifier matches the requested project identifier.
- A context scoped to another project is rejected.
- A platform-scoped context is not silently accepted for a project-specific operation.
- Scope validation occurs before any state-changing repository operation.
- Invalid scope does not publish events.

### 20.4. Platform-level scope

For platform-level operations, verify that:

- The context has platform scope (`project_id=None`).
- A project-scoped context is rejected.
- Creation, listing, current-project retrieval, selection retrieval and selection operations use their approved platform-level scope.
- Scope validation is consistent across all relevant public operations.

### 20.5. Authorization boundaries

Verify that:

- Project operations are reached through the authorized application path.
- ProjectService does not infer authorization from agent identity or request content.
- Unauthorized requests do not modify project data.
- Unauthorized requests do not publish success events.
- Repository implementations do not independently grant permissions.
- ProjectService validates context binding but does not calculate effective permissions.
- ProjectService does not create or reconstruct a TrustedExecutionContext.
- Contexts are not accepted from untrusted external payloads as proof of authorization.

The Orchestrator remains responsible for central authorization decisions.

### 20.6. Project isolation

Verify that:

- An operation affects only its target project.
- References cannot be used to access unrelated projects.
- Invalid identifiers are rejected.
- Project information is not exposed through unrelated retrieval operations.
- Selection does not grant additional permissions.
- A project identifier cannot be used to access another project's administrative information.
- Project names are not treated as authorization credentials.

### 20.7. Sensitive information

Verify that:

- Credentials are not stored in ordinary project metadata.
- Secrets are not included in event payloads.
- Sensitive configuration contents are not logged.
- Database exceptions and internal paths are not exposed in public errors.
- Project references do not provide unrestricted filesystem or network access.
- Nested preference structures do not inadvertently expose secrets.
- Idempotency keys are not unnecessarily exposed in logs.

### 20.8. Request metadata

Verify that:

- Correlation identifiers are validated.
- Causation identifiers are treated as traceability data, not authorization.
- Idempotency keys do not grant permission.
- Reusing an idempotency key across incompatible authorization scopes does not expose another caller's operation result.
- Transport metadata does not alter the semantic creation fingerprint.

## 21. Observability Tests

Verify that relevant operations produce structured logs containing applicable fields:

- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Operation type.
- Actor reference, where permitted by platform logging policy.
- Previous version.
- Resulting version.
- Operation status.
- Error code.
- Event identifier, when applicable.
- Timestamp.

Verify that:

- Log records can be correlated across components.
- Successful and failed operations are distinguishable.
- Unknown outcomes are explicitly represented.
- Sensitive information is excluded.
- Logging failures do not silently corrupt project operations.
- No-op operations are distinguishable from effective state changes.
- Selection operations include appropriate selection context.
- Repository outcome classification can be diagnosed without exposing internal database details.
- Idempotency diagnostics do not expose secret key material.
- Trusted-context validation failures can be diagnosed without logging sensitive authorization data.

Tests should use controlled log capture rather than depend on a particular logging backend.

## 22. Architectural Boundary Tests

Automated architecture tests should verify that:

1. ProjectService does not import concrete SQLite implementation classes into its application/domain layer.
2. ProjectService does not execute SQL directly outside persistence adapters.
3. ProjectService does not execute Git commands.
4. ProjectService does not access artifact contents directly.
5. ProjectService does not manage workspace operations.
6. ProjectService does not allocate or release execution resources.
7. ProjectService does not invoke agents directly.
8. ProjectService does not implement authorization policies owned by Orchestrator.
9. ProjectService does not implement project lifecycle transitions.
10. ProjectService does not maintain duplicate task, approval or execution state.
11. ProjectService uses the existing EventPublisher and Outbox infrastructure.
12. ProjectService does not introduce a competing event log.
13. ProjectService depends on abstractions rather than concrete infrastructure.
14. ProjectService does not create TrustedExecutionContext instances.
15. ProjectService does not accept untrusted context data as authorization proof.
16. ProjectService does not own transaction completion outside ProjectUnitOfWork.
17. EventPublisher does not independently commit or roll back the producer transaction.

These tests should focus on dependency direction and forbidden responsibilities, not on internal class names.

Additional boundary checks should verify that:

- ProjectService does not use repository implementation details.
- ProjectService does not treat project selection as a lifecycle transition.
- ProjectService does not duplicate workflow state.
- ProjectService does not bypass Orchestrator authorization.
- ProjectService does not directly publish events through an independent delivery mechanism.
- ProjectService does not introduce a global transaction across independent services.

## 23. System and End-to-End Tests

The following scenarios should be exercised through the authorized application path.

### Scenario A — Create and retrieve a project

1. A user requests project creation.
2. Orchestrator authorizes the operation.
3. Orchestrator establishes the trusted execution context.
4. ProjectService validates and creates the project.
5. The project-created event is recorded.
6. The local transaction commits.
7. The user retrieves the project through an authorized query.
8. The returned information matches the created project.

Expected result: one persisted project with a stable identifier and traceable creation operation.

### Scenario B — Update project information

1. Retrieve a project snapshot.
2. Submit an administrative update using its current version.
3. Supply a matching project-scoped trusted context.
4. Verify the updated snapshot.
5. Retrieve the project again.
6. Verify that the new information is persisted.

Expected result: only the requested fields change.

### Scenario C — Concurrent project updates

1. Two callers retrieve the same project version.
2. Both submit different updates using that version.
3. Each operation uses a valid trusted context.
4. One update succeeds.
5. The conflicting update is rejected.

Expected result: no silent overwrite and no inconsistent event history.

### Scenario D — Select and change the current project

1. Create two projects.
2. Select the first.
3. Select the second.
4. Retrieve the current selection.

Expected result: only the second project is selected; both projects remain persisted.

### Scenario E — Select a paused project

1. Create a project.
2. Through WorkflowService, establish a paused lifecycle state.
3. Select that project.
4. Retrieve its lifecycle state through the authoritative workflow interface.

Expected result: the project remains paused. Selection does not resume it.

### Scenario F — Retry a creation request

1. Submit a creation request with an idempotency key.
2. Simulate loss of the response after successful persistence.
3. Repeat the request with the same trusted actor, authorized operation, key and content.

Expected result: the original project is returned or reconciled. No duplicate project is created.

### Scenario G — Recover an undelivered event

1. Create or update a project.
2. Allow persistence and Outbox recording to succeed.
3. Confirm the producer transaction.
4. Simulate event-delivery failure.
5. Restart or recover the event infrastructure.
6. Verify eventual event delivery.

Expected result: project state remains correct and the operation is not repeated.

### Scenario H — Select a nonexistent project

1. Create and select a valid project.
2. Submit a selection request for a nonexistent project.
3. Retrieve the current selection.
4. Verify the selection version.

Expected result: the request is rejected, the previous selection remains unchanged, and no selection event is published.

### Scenario I — Repeat an unchanged selection

1. Create a project.
2. Select the project.
3. Record the selection version and timestamp.
4. Select the same project again.
5. Retrieve the selection.

Expected result: the second request succeeds as a no-op. Version, timestamp and event history remain unchanged.

### Scenario J — Administrative update with no effective change

1. Retrieve a project.
2. Submit an update containing values identical to its current information.
3. Retrieve the project again.
4. Inspect the event history.

Expected result: the operation succeeds without changing the project version, timestamp or event history.

### Scenario K — Invalid trusted context

1. Create a project.
2. Prepare an update request for that project.
3. Supply a context scoped to a different project.
4. Submit the update.
5. Retrieve the original project and inspect its event history.

Expected result: the operation is rejected. No project information or event state is modified.

### Scenario L — Platform scope versus project scope

1. Create a project.
2. Attempt a project-specific update with a platform-scoped context.
3. Attempt a platform-level listing with a project-scoped context.
4. Verify both outcomes.

Expected result: both scope mismatches are rejected without exposing or modifying project data.

### Scenario M — Idempotency key conflict

1. Submit a creation request using a valid key.
2. Allow creation to commit.
3. Submit a different semantic creation request using the same actor, authorized operation and key.
4. Inspect project and idempotency state.

Expected result: the second request is rejected as an idempotency conflict. No second project is created.

### Scenario N — Uncertain commit

1. Submit a valid creation request.
2. Simulate a commit outcome that cannot be established.
3. Verify that the operation is represented as unknown.
4. Reconcile using authoritative transaction and idempotency evidence.
5. Retry only if the original transaction is established as not committed.

Expected result: no duplicate project or event is created.

### Scenario O — Unit of Work does not implicitly commit

1. Start a ProjectUnitOfWork.
2. Perform repository operations.
3. Exit the context without explicitly invoking `commit()`.
4. Reopen persistence and inspect the state.

Expected result: the operation is not reported as successful and no implicit commit occurs.

## 24. Test Execution Strategy

### 24.1. Development cycle

During implementation:

1. Run unit tests after each relevant change.
2. Run component and contract tests before merging a component change.
3. Run persistence tests when repository implementations change.
4. Run transaction tests when Unit of Work behavior changes.
5. Run concurrency and recovery tests when persistence or idempotency behavior changes.
6. Run trusted-context tests when public operation contracts or authorization bindings change.
7. Run architecture tests when dependencies or module structure change.
8. Run the complete ProjectService suite before considering the component ready.

### 24.2. Continuous integration

The CI pipeline should execute, at minimum:

- Unit tests.
- Component tests.
- Contract tests.
- SQLite persistence tests.
- Unit of Work and transaction tests.
- Trusted execution context tests.
- Architectural boundary tests.

Concurrency, recovery and broader integration tests should also run automatically where their execution time permits.

Critical tests for repository outcome classification, referential integrity, idempotency, trusted context and transactional event behavior must not be excluded from the automated validation pipeline.

### 24.3. Test environment

Tests must not require:

- A live LLM provider.
- External Git hosting.
- A production database.
- A real artifact repository.
- Real user credentials.

External dependencies should be replaced with controlled test implementations unless the test explicitly targets their integration contract.

### 24.4. Test isolation

Each test must use isolated project, selection and idempotency state.

Tests must not depend on the execution order of other tests.

Persistence integration tests must use temporary or otherwise isolated databases.

The test environment must clean up resources even when a test fails.

### 24.5. Test organization

Test modules should be organized around the contract and responsibility being verified.

The implementation may use separate test modules for:

- Enums and value objects.
- ProjectService public contracts.
- ProjectRepository.
- ProjectSelectionRepository.
- ProjectCreationIdempotencyRepository.
- Unit of Work behavior.
- Trusted execution context validation.
- Event integration.
- SQLite persistence.
- Concurrency and recovery.
- Architectural boundaries.

The exact file names may follow the established repository test organization. This strategy defines required coverage, not mandatory internal test class names.

## 25. Coverage and Quality Criteria

Coverage percentages are useful indicators but do not establish correctness by themselves.

The implementation should demonstrate:

- Complete coverage of public ProjectService operations.
- Coverage of validation success and failure paths.
- Coverage of all defined operation statuses.
- Coverage of all project repository outcomes.
- Coverage of all selection repository outcomes.
- Coverage of idempotency record behavior.
- Coverage of creation idempotency scope and fingerprint rules.
- Coverage of concurrency conflicts.
- Coverage of unknown outcomes and recovery.
- Coverage of transactional event behavior.
- Coverage of Unit of Work completion semantics.
- Coverage of selection and lifecycle independence.
- Coverage of trusted context presence, operation binding and scope.
- Coverage of architectural restrictions.
- Coverage of no-op behavior.
- Coverage of initial selection state.
- Coverage of pagination consistency and cursor validation.
- Coverage of referential-integrity constraints.

Critical invariants must have explicit tests.

The following conditions are mandatory for acceptance:

1. No duplicate project is created by a repeated logical creation request.
2. Project identity remains stable.
3. Invalid requests do not modify persisted information.
4. Concurrent updates do not silently overwrite newer information.
5. At most one project is selected.
6. Selection does not change lifecycle state.
7. Project changes and required Event Log and Outbox records remain consistent.
8. Creation idempotency records are atomic with successful creation.
9. Unknown outcomes are not treated as confirmed failures.
10. Recovery does not duplicate completed operations.
11. Historical project information is preserved.
12. ProjectService does not assume authorization.
13. Repository outcomes distinguish updated, unchanged, missing and stale-version cases.
14. Selection repository outcomes distinguish updated, unchanged, missing project and stale selection version.
15. No-op operations do not increment versions.
16. No-op operations do not publish state-change events.
17. A nonexistent project cannot become the current selection.
18. The initial selection state is represented consistently.
19. Pagination follows the documented MVP consistency model.
20. Referential integrity is enforced atomically by the persistence implementation.
21. Every public ProjectService operation validates its TrustedExecutionContext.
22. Project-specific operations enforce project scope.
23. Platform-level operations enforce platform scope.
24. The Unit of Work requires explicit commit.
25. Context-manager exit does not implicitly commit.
26. An uncertain commit is not interpreted as a confirmed rollback.
27. EventPublisher does not independently commit or roll back the producer transaction.
28. Creation idempotency scope is derived from the trusted actor and authorized operation.
29. The creation fingerprint excludes transport and authorization metadata.
30. The canonical selection event is `PROJECT_SELECTION_CHANGED`.

---

## Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-20 | Initial ProjectService test strategy. |
| 0.2 | 2026-12-20 | Expanded repository outcomes, selection, idempotency, concurrency, event and recovery test coverage. |
| 0.3 | 2026-12-31 | Aligned the complete test strategy with ProjectService Interface Specification V0.3. Added explicit selection repository outcomes, durable creation idempotency contracts, trusted execution context validation, ProjectUnitOfWork transaction semantics and canonical selection event naming. |

---

**End of document**