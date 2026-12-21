# GitService — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/git-service-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for `GitService`.

It establishes the verification approach for the architectural responsibilities and public contracts defined in:

- `docs/03-architecture/git-service-design.md`
- `docs/04-specifications/git-service-interface.md`

The strategy covers:

- Repository initialization and lifecycle.
- Task branch creation and management.
- Commit creation and inspection.
- Branch comparison and synchronization.
- Integration into the stable branch.
- Controlled workspace access.
- Idempotency and optimistic concurrency.
- Persistence and recovery.
- Event publication.
- Security and isolation.
- Integration with other platform components.

The objective is to establish that GitService performs Git-specific operations correctly without assuming responsibilities belonging to other platform components.

## 2. Testing Principles

### 2.1 Contract-driven testing

Tests must verify the public contracts rather than depend on private implementation details.

The test suite must validate:

- Request invariants.
- Result consistency.
- State transitions.
- Error semantics.
- Operation identity.
- Idempotency.
- Concurrency behavior.
- Integration boundaries.

Private implementation details may be tested where necessary to verify infrastructure safety, but they must not become accidental public requirements.

### 2.2 Exact revision verification

Operations involving commits and branches must be tested against exact commit identities.

Tests must detect any implementation that silently substitutes:

- A newer branch head.
- A different base commit.
- A different stable revision.
- A commit belonging to another repository.

### 2.3 Isolation by default

Tests must establish that task operations cannot modify the shared stable branch unintentionally.

A failed, rejected or conflicted operation must not leave the repository in a partially modified state.

### 2.4 Explicit uncertainty

Tests must distinguish confirmed success, confirmed failure and unknown outcomes.

An operation whose result is uncertain must not be treated as failed merely because its response was lost.

The test suite must verify that uncertain operations are reconciled using their original operation identity.

### 2.5 No duplicated authority

Tests must verify that GitService does not independently perform responsibilities belonging to:

- Orchestrator.
- WorkflowCoordinator.
- TaskService.
- WorkspaceManager.
- ArtifactRepository.
- ApprovalService.
- ExecutionController.

GitService validates Git-specific conditions. It does not replace the authorization or business rules of those components.

### 2.6 Real Git behavior

A fake Git adapter is appropriate for application-service unit tests.

However, critical repository semantics must also be tested using real local Git repositories.

Mocks alone cannot establish that merge, reference updates, conflict detection or repository recovery behave correctly.

## 3. Test Levels

The test suite is divided into six levels.

| Level | Objective |
|---|---|
| L1 — Contract and unit | Validate data contracts, domain rules and isolated application logic |
| L2 — Component | Validate GitService orchestration using controlled dependency implementations |
| L3 — Infrastructure integration | Validate actual Git operations, persistence and filesystem behavior |
| L4 — Cross-component integration | Validate interactions with platform services |
| L5 — Recovery and resilience | Validate interrupted operations, uncertainty and reconciliation |
| L6 — Security and isolation | Validate access boundaries, repository integrity and unauthorized operations |

Tests must be deterministic and must not depend on a remote Git server or external network.

## 4. Test Environment and Fixtures

### 4.1 Test repository

Infrastructure integration tests must create temporary local Git repositories.

Each test must use an isolated repository and must not modify the platform repository or any user repository.

A reusable repository fixture should provide:

- Repository initialization.
- Initial `main` branch.
- Initial commit.
- Creation of additional commits.
- Creation of task branches.
- Controlled file modifications.
- Branch comparisons.
- Merge conflicts.
- Repository inspection.

The fixture must expose exact commit identifiers so that tests can assert revision identity.

### 4.2 Reference repository topology

The following topology is sufficient for most integration scenarios:

```text
Repository
  |
  +-- main
       |
       +-- C0 (initial commit)
            |
            +-- C1 (task A branch)
            |
            +-- C2 (task B branch)
```

Additional commits and merges must be created explicitly by each test.

Tests must not rely on abbreviated commit identifiers.

### 4.3 Test projects and tasks

Use deterministic fake platform identities.

Example:

| Entity | Identifier |
|---|---|
| Project | `project-001` |
| Task A | `task-001` |
| Task B | `task-002` |
| Workspace A | `workspace-001` |
| Workspace B | `workspace-002` |

The identifiers are test data, not production naming conventions.

### 4.4 Fake dependencies

Component tests must provide controlled implementations of:

- ProjectService dependency.
- TaskService dependency.
- WorkspaceManager Git port.
- Git repository adapter.
- Git workspace adapter.
- Git integration adapter.
- Repository metadata repository.
- Branch repository.
- Operation repository.
- EventPublisher.

Each fake must allow tests to configure:

- Successful outcomes.
- Rejected requests.
- Confirmed failures.
- Delayed responses.
- Unknown outcomes.
- Concurrency conflicts.
- Dependency unavailability.

Fakes must preserve the semantics of the corresponding public contracts.

### 4.5 Time and identifiers

Tests must use a controllable clock where timestamps affect assertions.

Identifiers should be generated deterministically where practical.

Tests must not depend on wall-clock timing or random repository state.

## 5. Contract and Unit Tests

### 5.1 Data contract validation

Test all public request, snapshot and result contracts.

Verify:

1. Required identifiers cannot be empty.
2. Optional identifiers use `None` rather than empty strings.
3. Timestamps are timezone-aware.
4. Persisted timestamps are normalized to UTC.
5. Version fields satisfy their documented constraints.
6. Commit references are non-empty when required.
7. Collections are immutable.
8. Nested mappings cannot be modified through public references.
9. Invalid enumeration values are rejected.
10. Repository-relative paths cannot be represented as unrestricted host paths.

Test result consistency for all operation statuses.

Examples:

- `SUCCESS` with a missing required result must be rejected.
- `SUCCESS` with an error must be rejected.
- `REJECTED` must not claim that a mutation occurred.
- `FAILED` must not claim an unconfirmed result.
- `UNKNOWN` must preserve the operation identity.
- Specialized integration results must satisfy their own consistency rules.

### 5.2 Repository domain rules

Verify:

- One logical repository belongs to one project.
- A project cannot silently acquire two independent repositories.
- The initial stable branch is `main`.
- Repository identity does not expose physical storage.
- Repository metadata versions support optimistic concurrency.
- The Git repository remains authoritative for actual commit history and references.

### 5.3 Branch domain rules

Verify:

- A task branch belongs to exactly one repository and project.
- Its task association remains stable.
- Its base commit is preserved.
- Its current commit belongs to the same repository.
- Branch names are valid Git references.
- Branch identity and branch name are not interchangeable.
- `INTEGRATED` does not imply task completion.
- `ABANDONED` does not imply branch deletion.
- One task cannot silently take ownership of another task's branch.

### 5.4 Commit domain rules

Verify:

- Commit identifiers are scoped to a repository.
- Parent commit references are immutable.
- Commit timestamps are timezone-aware.
- Author metadata is controlled by platform configuration.
- Arbitrary author impersonation is rejected.
- Commit creation does not imply review, testing or approval.

### 5.5 Change inspection contracts

Verify:

- Paths are repository-relative.
- Rename and copy information is represented consistently.
- Addition and deletion counts are non-negative.
- Diff summaries correspond to exact commit references.
- Result collections respect configured limits.
- Inspection results do not expose physical storage paths or file contents beyond the contract.

## 6. Repository Lifecycle Tests

### 6.1 Repository initialization

Test successful initialization:

1. Project exists.
2. No repository is registered.
3. Repository adapter creates the local repository.
4. The configured stable branch is established.
5. Initial commit policy is applied.
6. Repository metadata is persisted.
7. The corresponding event is recorded.
8. The operation is completed.

Verify that the returned snapshot corresponds to the actual Git repository.

### 6.2 Initialization rejection

Test:

- Project does not exist.
- Repository already exists.
- Invalid default branch.
- Invalid request metadata.
- Dependency unavailable.
- Repository adapter rejects creation.

A rejected request must not create a second repository or leave inconsistent metadata.

### 6.3 Initialization failure

Simulate failures at relevant points:

- Before repository creation.
- During repository creation.
- After repository creation but before metadata persistence.
- After metadata persistence but before operation completion.
- During event persistence.

Verify that the service does not claim success without confirming the resulting repository state.

### 6.4 Initialization idempotency

Test:

1. First request initializes the repository.
2. Equivalent request uses the same idempotency key.
3. Original repository identity and operation result are returned.
4. No second repository is created.

Also test:

- Same key with incompatible request.
- Repeated request while initialization is in progress.
- Repeated request after an unknown outcome.
- Recovery after a response is lost.

### 6.5 Repository inspection

Verify:

- Inspection is read-only.
- Repository status is correctly reported.
- Stable commit matches the actual `main` reference.
- Branch count matches the repository state.
- Working-tree cleanliness is reported correctly when applicable.
- Integrity errors prevent unsafe mutations.
- An unavailable repository is not reported as available.

## 7. Task Branch Tests

### 7.1 Branch creation

Test successful creation using:

- Explicit base commit.
- Current stable commit when `base_commit=None`.

Verify:

1. The task belongs to the specified project.
2. The repository belongs to the same project.
3. The base commit belongs to the repository.
4. The branch is created from the exact selected base.
5. The branch identity is generated by GitService.
6. The branch name is valid and deterministic according to the implementation policy.
7. The task association is persisted.
8. The branch starts with the expected current commit.
9. The corresponding event is recorded.

### 7.2 Branch creation rejection

Test:

- Unknown repository.
- Repository/project mismatch.
- Unknown task.
- Task/project mismatch.
- Invalid base commit.
- Base commit from another repository.
- Repository unavailable.
- Repository integrity error.
- Existing branch for the task.
- Invalid idempotency metadata.

No branch may be created when a required precondition fails.

### 7.3 Branch creation concurrency

Test two simultaneous requests attempting to create a branch for the same task.

Verify that:

- Only one logical task branch is established.
- A second incompatible operation is rejected or reconciled.
- Repository metadata and branch records remain consistent.
- No duplicate task branch is silently created.

### 7.4 Branch query and listing

Test queries by:

- `branch_id`.
- `branch_name`.
- `task_id`.

Verify:

- Exactly one selector is required.
- Repository scope is mandatory.
- A branch from another repository is not returned.
- Missing branch returns `None`.
- Filters use AND semantics.
- Pagination is deterministic.
- Cursors are opaque.
- Invalid page sizes are rejected.

### 7.5 Branch abandonment

Verify:

- A valid branch can be abandoned.
- Abandonment does not delete its Git reference.
- Abandonment preserves commits.
- An active operation prevents abandonment.
- An uncertain operation prevents abandonment.
- Pending integration prevents abandonment.
- Optimistic concurrency rejects stale versions.
- Repeated equivalent abandonment is idempotent.

### 7.6 Branch deletion

Test deletion only when the branch is eligible.

Verify that deletion is rejected when:

- An active operation uses the branch.
- An uncertain operation uses the branch.
- Integration is pending.
- Unintegrated work must be retained.
- Retention policy prohibits deletion.
- The expected metadata version is stale.

Successful deletion must:

- Remove the managed branch reference.
- Preserve commits reachable through other references.
- Preserve historical operation records.
- Leave the repository intact.
- Leave workspace lifecycle unchanged.

Test repeated deletion and recovery after an interrupted deletion.

## 8. Controlled Workspace Access Tests

### 8.1 Access acquisition

Test successful read-only and read-write access.

Verify:

- Workspace exists.
- Workspace belongs to the expected project.
- Task association matches.
- Workspace state permits access.
- No incompatible technical execution is active.
- Access mode is respected.
- The returned descriptor is scoped to the requested operation.
- The descriptor is opaque.
- No physical path is exposed.

### 8.2 Access rejection

Test:

- Unknown workspace.
- Project mismatch.
- Task mismatch.
- Workspace unavailable.
- Workspace in `UNKNOWN`.
- Workspace in an incompatible lifecycle state.
- Active execution.
- Conflicting read-write operation.
- Incompatible concurrent access.
- Invalid request identity.

A rejected request must not return a usable access descriptor.

### 8.3 Access lifecycle

Verify the complete sequence:

1. GitService requests access.
2. WorkspaceManager confirms acquisition.
3. GitService performs the requested operation.
4. GitService records the outcome.
5. GitService requests release.
6. WorkspaceManager invalidates the descriptor.
7. Workspace availability is restored according to its lifecycle rules.

Test that a descriptor cannot be reused after confirmed release.

### 8.4 Access uncertainty

Test:

- Acquisition returns `UNKNOWN`.
- Acquisition succeeds internally but the response is lost.
- Release returns `UNKNOWN`.
- Release fails after the Git operation succeeded.
- Git operation fails before release.
- Process interruption occurs between acquisition and release.

Verify that GitService does not assume that an uncertain workspace is available for another conflicting operation.

The original operation identity must be retained for reconciliation.

### 8.5 Workspace isolation

Verify that a descriptor for one workspace cannot be used to access:

- Another workspace.
- Another project.
- Another task.
- The canonical repository storage without authorization.
- An arbitrary host filesystem path.

## 9. Commit Creation and Inspection Tests

### 9.1 Successful commit creation

Prepare a task workspace with controlled modifications.

Verify:

1. Repository, branch, project and task identities match.
2. Workspace association is correct.
3. Current branch head matches `expected_head_commit`.
4. Only changes within the authorized workspace are considered.
5. Commit metadata uses platform-controlled identity.
6. The commit is created on the task branch.
7. The stable branch remains unchanged.
8. Branch metadata is updated.
9. Commit metadata is retrievable.
10. The operation is recorded.
11. The corresponding event is persisted.

### 9.2 Commit rejection

Test:

- Missing repository.
- Branch/repository mismatch.
- Branch/task mismatch.
- Workspace/project mismatch.
- Workspace/task mismatch.
- Stale expected head.
- Invalid commit message.
- Workspace unavailable.
- Access acquisition failure.
- Unauthorized or invalid actor context.
- Attempt to commit changes outside the managed workspace.

No invalid request may create a commit.

### 9.3 No-change commit

Verify that an unchanged workspace does not create an artificial commit.

The operation must return a controlled no-change outcome.

The exact public representation of this outcome must be consistent with the final error/result contract.

### 9.4 Commit idempotency

Test:

- Equivalent repeated request.
- Same key with a different message.
- Same key with different workspace or branch.
- Response lost after commit creation.
- Operation interrupted after Git creates the commit but before metadata is updated.

Verify that recovery identifies the original commit when possible and does not create a duplicate commit.

### 9.5 Commit inspection

Verify:

- Exact commit lookup.
- Commit from another repository is not returned.
- Parent references are correct.
- Commit metadata matches the actual Git object.
- Diff uses exact commit identities.
- Diff summary counts are correct.
- Configured limits are respected.
- Read-only inspection does not change repository state.

## 10. Branch Comparison and Synchronization Tests

### 10.1 Branch comparison

Test:

- Same commit compared with itself.
- Direct descendant relationship.
- Divergent branches with a common ancestor.
- No common ancestor.
- Invalid commit.
- Commit from another repository.

Verify `commits_ahead`, `commits_behind`, merge base and diff summary against the real Git graph.

### 10.2 Successful synchronization

Prepare:

- A task branch based on an older stable commit.
- A newer `main` commit.
- A workspace associated with the task branch.

Verify:

1. Expected task commit matches the task branch head.
2. Expected stable commit matches the current `main` head.
3. The exact stable revision is merged into the task branch.
4. Existing task commits are not rewritten.
5. `main` remains unchanged.
6. The resulting task commit is confirmed.
7. Branch metadata is updated.
8. The synchronization event is persisted.
9. Previous validation results are not represented as automatically valid for the new commit.

### 10.3 Stale synchronization request

Test when:

- Task branch head has changed.
- Stable branch has changed.
- Expected commit does not belong to the repository.
- Workspace is associated with another task.
- Repository is unavailable.

Verify that the operation is rejected without silently substituting a newer revision.

### 10.4 Synchronization conflict

Create a real merge conflict between the task branch and `main`.

Verify:

- Conflict paths are reported.
- Conflict types are normalized.
- The stable branch remains unchanged.
- No successful synchronization is reported.
- The task branch is not marked synchronized.
- Workspace access is released or retained according to the confirmed operation outcome.
- The conflict is available to the workflow for controlled resolution.

The test must inspect the actual Git references after the operation. Checking only the returned conflict list is insufficient.

### 10.5 Synchronization recovery

Simulate interruption:

- Before merge starts.
- During merge.
- After merge commit creation.
- Before branch metadata update.
- Before operation completion.
- During workspace access release.

Verify that recovery reconciles actual repository state and operation records.

It must not blindly repeat a merge.

### 10.6 Synchronization history preservation

Verify that synchronization does not:

- Rewrite existing task commits.
- Delete task commits.
- Modify `main`.
- Replace the expected stable revision with a newer revision without a new request.

## 11. Integration Tests

### 11.1 Successful integration

Prepare a task branch with a valid source commit and a stable branch at the expected target commit.

Verify:

1. Repository identity matches.
2. Source branch belongs to the expected task and project.
3. Source head matches `expected_source_commit`.
4. Stable head matches `expected_stable_commit`.
5. Integration preconditions have been supplied by the authorized platform path.
6. The configured merge strategy creates the expected merge result.
7. Existing task commits remain unchanged.
8. The stable branch points to the confirmed resulting commit.
9. Branch metadata becomes `INTEGRATED`.
10. Integration history is preserved.
11. The integration event is persisted.
12. The operation result identifies source, previous stable and resulting stable commits.

The test must verify the resulting Git graph, not only the result object.

### 11.2 Integration rejection

Test:

- Unknown repository.
- Unknown source branch.
- Source branch/project mismatch.
- Source branch/task mismatch.
- Stale source commit.
- Stale stable commit.
- Invalid commit references.
- Repository integrity error.
- Pending or conflicting operation.
- Branch not eligible for integration.

Verify that no stable reference is modified.

### 11.3 Integration conflict

Create a real merge conflict.

Verify:

- `CONFLICTED` is represented by the specialized integration result.
- No resulting stable commit is claimed.
- `main` remains at its original commit.
- Source branch history is preserved.
- No partial integration remains.
- The operation and conflict details are recorded.
- The workflow can receive the conflict outcome.

### 11.4 Concurrent integration

Run two integration attempts based on the same expected stable commit.

Verify that only one can update the stable reference.

The other operation must detect the changed reference and return a controlled rejection or deferred outcome.

It must never overwrite the first integration.

### 11.5 Integration recovery

Simulate interruption at each significant stage:

- Before merge preparation.
- During merge preparation.
- After merge commit creation.
- Before stable reference update.
- After stable reference update but before metadata persistence.
- After metadata persistence but before event publication.
- Before operation completion.

Verify:

- Actual Git references are inspected.
- Original operation identity is preserved.
- Confirmed success is recognized when exact evidence exists.
- Uncertain outcomes remain `UNKNOWN`.
- A merge is not repeated blindly.
- A second integration is not started while the original outcome is unresolved.

### 11.6 Integration does not complete the task

Verify that successful integration does not directly:

- Mark the task `COMPLETED`.
- Advance project phase.
- Approve an artifact.
- Complete the workflow.

Those transitions belong to their respective application services and workflow coordination.

## 12. Idempotency and Concurrency Tests

### 12.1 Idempotency scope

Test equivalent and incompatible repeated requests for every mutating operation:

- Initialize repository.
- Create task branch.
- Create commit.
- Synchronize branch.
- Integrate branch.
- Abandon branch.
- Delete branch.

For each operation verify:

| Scenario | Expected behavior |
|---|---|
| Same key, equivalent request | Original operation/result is reused |
| Same key, incompatible request | Controlled duplicate-operation error |
| Existing operation pending | No duplicate execution |
| Existing operation completed | Original result returned |
| Existing operation unknown | Reconciliation required |
| Response lost | Original operation can be recovered |

### 12.2 Request fingerprints

Verify that request fingerprints include all semantically relevant fields.

For example, a commit request fingerprint must distinguish different:

- Repository identities.
- Branch identities.
- Expected heads.
- Workspace identities.
- Commit messages.
- Relevant operation context.

Fingerprints must not expose raw content or secrets.

### 12.3 Optimistic concurrency

Test stale versions and references for:

- Repository metadata.
- Branch metadata.
- Task branch head.
- Stable branch head.
- Integration target reference.

Verify that a concurrency failure does not partially apply the requested operation.

### 12.4 Concurrent operations

Test incompatible operations targeting:

- The same repository.
- The same branch.
- The same workspace.
- The same stable reference.

Verify that the implementation serializes or rejects conflicting mutations according to the defined operation boundaries.

Read-only operations may proceed concurrently when they do not conflict with an active mutation or repository consistency requirement.

## 13. Persistence and Event Tests

### 13.1 Repository metadata persistence

Verify:

- Repository identity is stable.
- Project association is preserved.
- Metadata versions are updated correctly.
- Repository status reflects confirmed state.
- Restart does not generate a new logical repository identity.

### 13.2 Branch persistence

Verify:

- Branch identity and task association survive restart.
- Base commit remains unchanged.
- Current commit reconciles with the actual Git reference.
- Branch lifecycle status is preserved.
- Deleted branches do not reappear as active managed branches.

### 13.3 Operation persistence

Verify:

- Operation identity is unique within its defined scope.
- Idempotency keys are persisted.
- Request fingerprints are persisted.
- State transitions are validated.
- Completed results remain stable.
- Unknown operations remain recoverable.
- Historical operation records are retained according to policy.

### 13.4 Transactional Outbox

Verify that the state change and corresponding Outbox event are persisted atomically within GitService's supported transaction boundary.

Test:

- Repository initialization event.
- Branch creation event.
- Commit creation event.
- Branch synchronization event.
- Successful integration event.
- Conflict event.
- Branch abandonment event.
- Branch deletion event.
- Unknown operation event.

Verify:

1. No event is published for an operation that was rejected before the corresponding state change.
2. Event identity is stable across delivery retries.
3. Event payloads contain the correct project, repository, task, branch and operation references.
4. Events do not expose physical paths or secrets.
5. Duplicate event delivery can be handled by existing consumer idempotency mechanisms.
6. GitService does not introduce a parallel EventPublisher or Event Log.

### 13.5 Persistence failure

Inject failures into:

- Metadata writes.
- Operation writes.
- Branch record updates.
- Event persistence.
- Transaction commit.

Verify that GitService does not report confirmed success when required persistence has failed.

Because Git operations and SQLite persistence do not form a single transaction, tests must explicitly cover partial outcomes and recovery.

## 14. Recovery and Resilience Tests

### 14.1 Recovery of pending operations

For every mutating operation, create an operation record that remains pending after simulated interruption.

Verify that recovery:

- Identifies the operation type.
- Loads its original request fingerprint.
- Inspects relevant Git references and objects.
- Inspects persisted metadata.
- Reconciles workspace access when applicable.
- Establishes success or failure only when supported by evidence.
- Preserves `UNKNOWN` when evidence is insufficient.

### 14.2 Repository and metadata disagreement

Test situations where:

- Git reference changed but metadata did not.
- Metadata changed but the Git operation did not complete.
- A commit exists but the branch record is stale.
- A branch reference is missing but its metadata remains.
- Repository metadata reports a stable commit different from `main`.

Recovery must reconcile from authoritative Git state without silently discarding historical operation information.

### 14.3 Corrupt or unavailable repositories

Test:

- Repository directory unavailable.
- Repository integrity check fails.
- Required Git objects are missing.
- A reference cannot be read.
- Repository state cannot be established.

Verify that unsafe mutations are blocked and the repository is not reported as available.

### 14.4 Recovery idempotency

Running recovery more than once must not:

- Create duplicate commits.
- Create duplicate branches.
- Repeat successful integration.
- Delete retained commits.
- Publish logically duplicate events.
- Release workspace access incorrectly.

### 14.5 Recovery observability

Verify that recovery outcomes are traceable through:

- `operation_id`
- `repository_id`
- `project_id`
- `correlation_id`
- Operation type.
- Previous and resulting commit references when known.
- Normalized error code.

Logs must not contain credentials, secrets or unrestricted physical paths.

## 15. Security and Isolation Tests

### 15.1 Repository path isolation

Verify that public requests and results never accept or expose arbitrary repository paths.

The service must use internally managed repository identities and trusted infrastructure references.

### 15.2 Git command restrictions

Verify that no public operation allows an agent or caller to supply:

- Arbitrary Git commands.
- Arbitrary command-line arguments.
- Shell fragments.
- Unrestricted environment variables.
- Arbitrary repository locations.

The implementation must expose only the supported GitService operations.

### 15.3 Reference validation

Test malicious or invalid branch names and repository-relative paths.

Verify rejection of:

- Invalid Git reference syntax.
- Path traversal sequences.
- Absolute filesystem paths.
- Unexpected path separators or encodings.
- Reference names that could escape the intended repository namespace.

### 15.4 Commit metadata security

Verify that:

- Author identity comes from trusted platform configuration.
- Arbitrary author impersonation is rejected.
- Commit messages are handled as untrusted input.
- Sensitive information is not copied into logs or events unintentionally.

### 15.5 Cross-project isolation

Attempt to use:

- A repository ID from another project.
- A task ID from another project.
- A branch ID from another repository.
- A workspace ID from another project.
- A commit ID from another repository.

Every operation must reject mismatched identities.

### 15.6 Stable branch protection

Verify that task-level commit and synchronization operations cannot modify `main`.

Only the explicit integration operation may update the stable reference.

The test suite must inspect the actual Git reference after each operation.

### 15.7 Workspace capability protection

Verify that:

- Access descriptors are opaque.
- Access is scoped to one workspace and operation.
- Read-only access cannot perform modifications.
- Released descriptors cannot be reused.
- Unknown access acquisition does not permit Git operations.
- Arbitrary filesystem access cannot be obtained through a Git descriptor.

## 16. Cross-Component Integration Tests

### 16.1 ProjectService

Verify that repository initialization validates project existence and preserves project identity.

GitService must not create, update or delete projects.

### 16.2 TaskService

Verify that task branch creation validates task existence and project association.

GitService must not change task status or dependency state.

### 16.3 WorkspaceManager

Verify the complete controlled Git access lifecycle using the WorkspaceManager Git port.

Tests must establish:

- Workspace ownership validation.
- Exclusive modifying access.
- Descriptor scope.
- Access release.
- Uncertain access recovery.
- No physical path leakage.

The tests must also verify that the Git access extension does not alter the existing ExecutionController workspace port.

### 16.4 ArtifactRepository

Verify that GitService does not create or modify artifact identities or versions.

Git commit references may be used as provenance by other components, but must not replace exact artifact-version references.

### 16.5 ApprovalService

Verify that GitService does not create, approve, reject or modify approval requests.

Integration eligibility and mandatory approval validation remain responsibilities of the established authorization and workflow path.

### 16.6 Orchestrator

Verify that GitService operations are invoked through the authorized platform path.

GitService must not independently grant authorization based on request metadata, agent identity or possession of an operation reference.

### 16.7 WorkflowCoordinator

Verify that GitService returns source-control outcomes without independently advancing logical workflow state.

Examples:

- Successful branch creation does not activate a task.
- Successful commit creation does not complete a task.
- Successful integration does not complete a workflow.
- A synchronization conflict is returned for controlled workflow handling.

### 16.8 ExecutionController

Verify that GitService does not manage execution processes, terminate agents or release execution resource reservations.

The Git access mechanism must remain separate from `WorkspaceExecutionAccess`.

## 17. Performance and Resource Tests

The MVP does not require a distributed performance-testing environment.

Local tests should verify:

- Repository inspection remains bounded for repositories of increasing size.
- Branch listing respects pagination.
- Diff summaries respect configured limits.
- Large change sets do not cause unbounded memory consumption.
- Repository operations do not block unrelated projects unnecessarily.
- Concurrent operations on independent repositories can proceed independently.
- Repository-level serialization prevents unsafe concurrent reference updates.

Performance tests must use representative local repositories and record:

- Repository size.
- Number of branches.
- Number of commits.
- Number of changed files.
- Operation duration.
- Memory consumption where measurable.

No fixed production throughput target is established by this strategy. Concrete performance thresholds should be introduced when implementation measurements and expected workloads are available.

## 18. Test Data and Cleanup

Each infrastructure integration test must create isolated temporary repositories and workspaces.

Cleanup must:

1. Confirm that no test operation is active.
2. Confirm that no operation remains unresolved.
3. Remove only resources created by the test.
4. Preserve diagnostic information when a test fails.
5. Avoid deleting directories outside the test-controlled root.

Tests must never use the user's actual Git repository as a fixture.

Tests involving unknown outcomes must explicitly reconcile or safely isolate their test resources before cleanup.

## 19. Test Automation and Organization

The implementation should organize tests by public capability.

A suggested structure is:

```text
tests/
  unit/
    git_service/
      test_contracts.py
      test_repository_rules.py
      test_branch_rules.py
      test_commit_rules.py
      test_idempotency.py
      test_operation_state.py

  component/
    git_service/
      test_repository_operations.py
      test_branch_operations.py
      test_commit_operations.py
      test_synchronization.py
      test_integration.py
      test_workspace_access.py
      test_recovery.py
      test_event_publication.py

  integration/
    git_service/
      test_real_repository_initialization.py
      test_real_branch_operations.py
      test_real_commit_operations.py
      test_real_synchronization.py
      test_real_integration.py
      test_repository_recovery.py

  cross_component/
    test_git_service_workspace_manager.py
    test_git_service_project_service.py
    test_git_service_task_service.py
    test_git_service_workflow_boundaries.py

  security/
    git_service/
      test_repository_isolation.py
      test_workspace_access_security.py
      test_reference_validation.py
      test_command_restrictions.py
```

The structure is a recommendation, not a mandatory module layout.

Tests should use the project's established testing framework and conventions.

## 20. Coverage Expectations

Coverage must be measured by behavior and contract, not only by line percentage.

The following areas require explicit tests:

| Area | Required coverage |
|---|---|
| Public contracts | All request, result and snapshot invariants |
| Repository lifecycle | Initialization, inspection, rejection and recovery |
| Branch lifecycle | Creation, query, listing, abandonment and deletion |
| Commit operations | Creation, no-change behavior, retrieval and diff |
| Synchronization | Success, stale state, conflict and recovery |
| Integration | Success, conflict, concurrency and recovery |
| Workspace access | Acquisition, release, isolation and uncertainty |
| Idempotency | Every mutating operation |
| Concurrency | Repository, branch, workspace and stable reference |
| Persistence | Metadata, operations, history and Outbox |
| Security | Repository, project, task and workspace isolation |
| Component boundaries | No duplicated authority or lifecycle ownership |

Every public mutating operation must have tests for:

- Successful execution.
- Invalid or rejected request.
- Confirmed failure.
- Repeated equivalent request.
- Incompatible idempotency-key reuse.
- Concurrency conflict where applicable.
- Unknown outcome and recovery where applicable.

Critical repository mutations must have real-Git integration tests.

## 21. Open Contract Clarifications

The following points must be resolved before considering the interface fully implementation-ready.

### 21.1 Synchronization conflict status

`GitBranchSynchronizationResult.status` currently uses `GitOperationStatus`, which does not contain `CONFLICTED`.

The interface states that a conflict must not be represented as successful synchronization, but does not define an explicit status value for it.

Before implementation, choose one consistent representation:

- Add `CONFLICTED` to `GitOperationStatus`; or
- Introduce a specialized synchronization status enum.

The selected representation must distinguish a merge conflict from a generic confirmed failure.

The test suite must verify the selected contract rather than infer a status from a non-empty conflict collection alone.

### 21.2 WorkspaceManager Git access extension

The GitService interface defines:

- `acquire_git_access`
- `release_git_access`

The current WorkspaceManager interface does not yet include these methods.

A compatible, explicit revision of:

`docs/04-specifications/workspace-manager-interface.md`

must incorporate the new Git access contracts.

The update must preserve the existing ExecutionController workspace port without changing its semantics.

The test suite must use the final approved WorkspaceManager contract.

### 21.3 WorkspaceGitAccessReleaseResult

The GitService interface references `WorkspaceGitAccessReleaseResult` but does not provide a concrete dataclass definition.

The WorkspaceManager interface update must define the exact result contract and its consistency rules.

### 21.4 Initial repository commit policy

The repository design permits an initial commit when the project initialization policy requires one.

The interface does not yet expose an explicit initialization policy.

The implementation and tests must not invent an implicit initial-commit rule.

The policy must be defined before repository initialization behavior is considered complete.

### 21.5 Branch lifecycle transitions

The interface defines `INTEGRATION_PENDING`, but does not expose a dedicated public operation to establish that state.

The implementation must define whether this state is managed internally by GitService or whether an explicit contract extension is needed.

Tests must not assume an unsupported public transition.

### 21.6 Conflict catalogue

`GitMergeConflict.conflict_type` is a string and the interface requires a normalized catalogue.

The supported values must be established before conflict classification tests are finalized.

### 21.7 Git deletion concurrency

`GitBranchDeletionRequest` uses `expected_version` for metadata concurrency.

The implementation must additionally verify the actual Git reference and relevant operation state before deletion.

Tests must ensure that a stale or concurrently modified branch cannot be deleted based only on an outdated metadata snapshot.

### 21.8 Recovery evidence

The interface defines operation recovery but does not yet establish a complete catalogue of evidence for every operation type.

The implementation design must specify which repository references, Git objects, workspace states and persisted operation records are sufficient to confirm each outcome.

Tests must not treat the mere existence of a commit as proof that a particular operation completed successfully.

## 22. Acceptance Criteria

The GitService implementation is considered adequately verified for the MVP when:

1. Repository initialization is idempotent and recoverable.
2. Repository identity and project ownership remain consistent.
3. Task branches are created from exact base commits.
4. Task branch operations cannot unintentionally modify `main`.
5. Commit creation is restricted to the associated managed workspace and task branch.
6. Commit author identity is controlled by the platform.
7. Repository inspection and diff operations are read-only.
8. Branch synchronization preserves existing task history.
9. Synchronization conflicts do not modify the stable branch.
10. Integration uses exact source and target revisions.
11. Concurrent integrations cannot overwrite one another.
12. Integration conflicts leave the stable branch unchanged.
13. Workspace Git access is scoped, controlled and recoverable.
14. Mutating operations support idempotency.
15. Unknown outcomes are not treated as confirmed failures.
16. Recovery does not blindly repeat Git mutations.
17. Repository metadata can be reconciled with actual Git state.
18. Operation records and Outbox events remain consistent within the supported persistence boundary.
19. Public contracts do not expose physical paths or unrestricted command execution.
20. Project, task, repository, branch and workspace isolation are verified.
21. GitService does not duplicate authorization, workflow, task, workspace, artifact or approval responsibilities.
22. Critical Git behavior is validated using real local repositories.
23. All open contract clarifications required for implementation have been resolved.

## 23. Related Documents

- `docs/03-architecture/git-service-design.md`
- `docs/04-specifications/git-service-interface.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/03-architecture/components.md`

---

**End of document**