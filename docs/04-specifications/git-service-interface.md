# GitService — Public Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/git-service-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the public interfaces and principal data contracts of `GitService`.

It translates the architectural responsibilities established in:

- `docs/03-architecture/git-service-design.md`

The specification defines:

- Git repository identity and lifecycle.
- Repository and branch data contracts.
- Commit and revision references.
- Repository inspection.
- Task branch creation and management.
- Commit creation.
- Change inspection and comparison.
- Branch synchronization.
- Integration into the stable branch.
- Controlled workspace access.
- Operation tracking and recovery.
- Persistence and event contracts.
- Error semantics.
- Integration boundaries with other platform components.

The initial implementation targets Python 3.12+, SQLite and local Git repositories.

The public contracts must remain independent of the concrete Git executable, Git library and physical repository storage layout.

## 2. Design Principles

The public interface follows these principles:

1. **Single ownership:** GitService is the authoritative owner of Git repository metadata and source-control operations.
2. **Stable identity:** Repository identity is independent of its physical storage location.
3. **Exact revisions:** Operations use explicit commit references and never silently substitute another revision.
4. **Controlled access:** Git operations use platform-managed repository and workspace references, never arbitrary filesystem paths.
5. **Isolation:** Task modifications must not directly modify the stable shared branch.
6. **Explicit integration:** Branch integration is a separate operation with explicit preconditions.
7. **Optimistic concurrency:** Mutating branch operations verify expected previous revisions.
8. **Immutable history:** Existing commits are not silently rewritten.
9. **Idempotency:** Mutating operations support safe repetition and reconciliation.
10. **Explicit uncertainty:** Unknown outcomes remain distinguishable from confirmed failures.
11. **No duplicated authority:** GitService does not own task state, workspace lifecycle, artifact identity, approvals or workflow progression.
12. **Traceability:** Operations preserve project, repository, task, branch, commit and correlation references.
13. **Dependency inversion:** Application contracts do not expose Git executable details or infrastructure-specific paths.

## 3. Contract Conventions

### 3.1 Language and types

The specification uses Python 3.12+ typing conventions.

Examples use:

- `dataclass(frozen=True)` for immutable contracts.
- `Enum` for controlled values.
- `Protocol` for interfaces.
- `Mapping` for read-only mapping contracts.
- `tuple` for immutable collections.
- Timezone-aware `datetime` values normalized to UTC.

The examples define logical contracts and do not prescribe the internal module organization.

### 3.2 Immutability

Public request, snapshot and result contracts must be immutable.

A frozen dataclass containing a mutable dictionary is not considered deeply immutable.

Mappings and nested collections must be normalized into immutable representations at the contract boundary.

### 3.3 Identifiers

The following identifiers represent distinct concepts:

| Identifier | Meaning |
|---|---|
| `project_id` | Logical project identity |
| `repository_id` | Logical Git repository identity |
| `task_id` | Logical task identity |
| `workspace_id` | Managed workspace identity |
| `branch_id` | GitService logical branch identity |
| `branch_name` | Git reference name |
| `commit_id` | Exact Git commit identity |
| `operation_id` | Identity of a Git operation |
| `idempotency_key` | Identity used to recognize equivalent repeated requests |
| `correlation_id` | Identifier used to trace related operations |
| `causation_id` | Identifier of the preceding operation or event |

Identifiers are opaque to consumers.

Consumers must not derive physical paths, database keys or authorization decisions from identifier values.

A `branch_id` is a GitService logical identity. It must not be confused with a Git branch name or a task identifier.

### 3.4 Commit identifiers

A `commit_id` identifies an exact Git commit.

The initial implementation may use the full Git object identifier.

Consumers must treat it as opaque and must not assume a particular hash algorithm or identifier length.

A commit reference must always be interpreted within its repository.

### 3.5 Timestamps

All timestamps use timezone-aware `datetime` values.

Persisted timestamps must be normalized to UTC.

A timestamp supplied by an agent must not replace a platform-generated persistence timestamp.

### 3.6 Optional information

An optional field uses `None` only when information is genuinely absent or not applicable.

An empty string must not be used to represent missing information.

### 3.7 Mapping and collection fields

Public collections must be immutable.

Mappings must be protected against mutation, including nested mutable structures.

The implementation must not expose internal repository or persistence objects.

## 4. Enumerations

### 4.1 GitOperationStatus

Represents the outcome of a public mutating operation.

```python
from enum import Enum


class GitOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `SUCCESS`: The operation completed and its resulting state is confirmed.
- `REJECTED`: The request was not applied because a validation, business, authorization or concurrency condition prevented it.
- `FAILED`: The operation failed and its non-application or failure outcome is confirmed.
- `UNKNOWN`: The final operation outcome cannot currently be established.

`UNKNOWN` must not be interpreted as `FAILED`.

### 4.2 GitRepositoryStatus

Represents the latest known repository condition.

```python
class GitRepositoryStatus(str, Enum):
    INITIALIZING = "INITIALIZING"
    AVAILABLE = "AVAILABLE"
    UNAVAILABLE = "UNAVAILABLE"
    INTEGRITY_ERROR = "INTEGRITY_ERROR"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `INITIALIZING`: Repository creation or initialization is in progress.
- `AVAILABLE`: Repository integrity and availability have been sufficiently established for supported operations.
- `UNAVAILABLE`: The repository cannot currently be accessed.
- `INTEGRITY_ERROR`: A known repository integrity problem has been detected.
- `UNKNOWN`: The repository state cannot currently be established.

Mutating operations must not proceed when repository integrity or availability cannot be established.

### 4.3 GitBranchStatus

Represents the lifecycle state of a managed task branch.

```python
class GitBranchStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INTEGRATION_PENDING = "INTEGRATION_PENDING"
    INTEGRATED = "INTEGRATED"
    ABANDONED = "ABANDONED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `ACTIVE`: The branch is available for controlled task work.
- `INTEGRATION_PENDING`: The branch has been submitted for integration or is awaiting a controlled integration operation.
- `INTEGRATED`: The branch has been successfully integrated into the stable branch.
- `ABANDONED`: The branch is no longer intended for normal task work.
- `UNKNOWN`: The branch lifecycle cannot currently be established.

These states do not replace TaskService task statuses.

### 4.4 GitOperationType

Identifies supported mutating operation categories.

```python
class GitOperationType(str, Enum):
    INITIALIZE_REPOSITORY = "INITIALIZE_REPOSITORY"
    CREATE_TASK_BRANCH = "CREATE_TASK_BRANCH"
    CREATE_COMMIT = "CREATE_COMMIT"
    SYNCHRONIZE_BRANCH = "SYNCHRONIZE_BRANCH"
    INTEGRATE_BRANCH = "INTEGRATE_BRANCH"
    ABANDON_BRANCH = "ABANDON_BRANCH"
    DELETE_BRANCH = "DELETE_BRANCH"
```

Read-only operations do not require a mutating operation record in the MVP.

### 4.5 GitChangeType

Identifies a file-level change.

```python
class GitChangeType(str, Enum):
    ADDED = "ADDED"
    MODIFIED = "MODIFIED"
    DELETED = "DELETED"
    RENAMED = "RENAMED"
    COPIED = "COPIED"
    TYPE_CHANGED = "TYPE_CHANGED"
    UNMERGED = "UNMERGED"
    UNTRACKED = "UNTRACKED"
```

The concrete Git status may contain additional information, but the public interface must normalize it into supported values.

### 4.6 GitIntegrationStatus

Represents the outcome of an integration operation.

```python
class GitIntegrationStatus(str, Enum):
    INTEGRATED = "INTEGRATED"
    CONFLICTED = "CONFLICTED"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `INTEGRATED`: The integration completed and the resulting stable commit is confirmed.
- `CONFLICTED`: A merge conflict was detected and the stable branch was not modified.
- `REJECTED`: A precondition prevented integration.
- `FAILED`: Integration failed with a known outcome.
- `UNKNOWN`: The final integration outcome cannot currently be established.

`UNKNOWN` must not be treated as `FAILED`.

## 5. Core Data Contracts

### 5.1 GitRepositorySnapshot

Represents the authoritative logical metadata of a project Git repository.

```python
from dataclasses import dataclass
from datetime import datetime


@dataclass(frozen=True)
class GitRepositorySnapshot:

    repository_id: str

    project_id: str

    status: GitRepositoryStatus

    default_branch: str

    current_stable_commit: str | None

    created_at: datetime

    updated_at: datetime

    version: int

    correlation_id: str
```

Invariants:

1. `repository_id` and `project_id` are required and non-empty.
2. `status` must be a supported `GitRepositoryStatus`.
3. `default_branch` must be a valid Git reference name.
4. The initial default branch is `main`.
5. `current_stable_commit` is `None` only when the repository has no initial commit.
6. `created_at` and `updated_at` must be timezone-aware.
7. `updated_at` must not precede `created_at`.
8. `version` is positive and supports optimistic concurrency for repository metadata.
9. `correlation_id` identifies the originating repository operation or creation context.
10. The snapshot must not expose a physical repository path.
11. Historical snapshots must not be silently rewritten.

The snapshot describes logical repository metadata. Git itself remains authoritative for commit history and branch references.

### 5.2 GitBranchSnapshot

Represents a managed branch associated with a task.

```python
@dataclass(frozen=True)
class GitBranchSnapshot:

    branch_id: str

    repository_id: str

    project_id: str

    task_id: str

    branch_name: str

    status: GitBranchStatus

    base_commit: str

    current_commit: str

    created_at: datetime

    updated_at: datetime

    version: int

    correlation_id: str
```

Invariants:

1. All identifiers are required and non-empty.
2. The branch belongs to exactly one repository and project.
3. The task association is stable in the MVP.
4. `branch_name` must be a valid Git reference name.
5. `base_commit` identifies the exact commit from which the task branch was created.
6. `current_commit` identifies the latest confirmed commit on the task branch.
7. `base_commit` and `current_commit` must belong to the associated repository.
8. `created_at` and `updated_at` must be timezone-aware.
9. `version` is positive and supports optimistic concurrency for branch metadata.
10. The snapshot must not expose physical repository or workspace paths.
11. `INTEGRATED` means the branch was successfully integrated; it does not imply that the task itself is completed.
12. `ABANDONED` does not imply that its commits have been deleted.

A branch snapshot is a logical management record. The actual Git reference remains authoritative for the branch's current commit.

### 5.3 GitCommitSnapshot

Represents metadata for one exact Git commit.

```python
@dataclass(frozen=True)
class GitCommitSnapshot:

    repository_id: str

    commit_id: str

    parent_commit_ids: tuple[str, ...]

    message: str

    author_name: str

    author_email: str

    authored_at: datetime

    committed_at: datetime

    created_by: str

    task_id: str | None

    branch_id: str | None
```

Invariants:

1. `repository_id` and `commit_id` are required.
2. `parent_commit_ids` is immutable.
3. A root commit has no parents.
4. Commit timestamps are timezone-aware.
5. `created_by` identifies the trusted platform actor or component responsible for the operation.
6. `task_id` and `branch_id` may be absent for repository initialization or other explicitly supported operations.
7. Author metadata is generated or validated through platform-controlled configuration.
8. An agent cannot impersonate an arbitrary author by supplying uncontrolled commit metadata.
9. A commit snapshot does not imply approval, review or successful testing.
10. Commit content is immutable.

### 5.4 GitChange

Represents a file-level change between two revisions or in a workspace working tree.

```python
@dataclass(frozen=True)
class GitChange:

    path: str

    change_type: GitChangeType

    previous_path: str | None

    additions: int | None

    deletions: int | None
```

Invariants:

1. `path` is a repository-relative path.
2. `path` must not be an unrestricted host filesystem path.
3. `previous_path` is present when the change involves a rename or copy and the previous path is known.
4. `additions` and `deletions` may be absent when unavailable.
5. Counts must be non-negative when present.
6. Paths must be normalized and validated before being exposed.
7. Sensitive file contents and credentials must not be included in this metadata contract.

### 5.5 GitDiffSummary

Represents a summary of changes.

```python
@dataclass(frozen=True)
class GitDiffSummary:

    files_changed: int

    additions: int

    deletions: int

    changes: tuple[GitChange, ...]
```

Invariants:

1. Counts must be non-negative.
2. `changes` is immutable.
3. The summary must correspond to the exact revisions or workspace state inspected.
4. The implementation must apply configured limits to the number of returned changes.
5. Truncation must be explicitly indicated if a later contract extension introduces partial results.

### 5.6 GitRepositoryInspection

Represents a read-only repository inspection result.

```python
@dataclass(frozen=True)
class GitRepositoryInspection:

    repository_id: str

    status: GitRepositoryStatus

    default_branch: str

    stable_commit: str | None

    branch_count: int

    is_clean: bool | None

    inspected_at: datetime
```

Invariants:

1. `repository_id` is required.
2. `branch_count` must be non-negative.
3. `is_clean=None` means that working-tree cleanliness is not applicable or could not be established.
4. `inspected_at` must be timezone-aware.
5. Inspection must not modify repository state.
6. Physical repository details must not be exposed.

### 5.7 GitBranchComparison

Represents the relationship between two exact commits.

```python
@dataclass(frozen=True)
class GitBranchComparison:

    repository_id: str

    base_commit: str

    target_commit: str

    merge_base_commit: str | None

    commits_ahead: int

    commits_behind: int

    diff_summary: GitDiffSummary
```

Invariants:

1. Both commits must belong to the specified repository.
2. `merge_base_commit` is absent only when no common ancestor can be established.
3. Commit counts must be non-negative.
4. The comparison is read-only.
5. The result refers to exact commit identities and does not silently follow moving branch names.

## 6. Repository Contracts

### 6.1 GitRepositoryCreationRequest

Represents a request to initialize a repository for a project.

```python
@dataclass(frozen=True)
class GitRepositoryCreationRequest:

    project_id: str

    default_branch: str

    idempotency_key: str

    correlation_id: str

    causation_id: str | None = None
```

Invariants:

1. `project_id`, `default_branch`, `idempotency_key` and `correlation_id` are required.
2. The default branch must be a valid Git reference name.
3. The MVP default branch is `main`.
4. The project must exist according to ProjectService.
5. The caller must not supply a physical repository path.
6. Repository identity is generated by GitService.
7. Repeated equivalent requests must return the original repository creation outcome.
8. A repository must not be silently created twice for the same project.
9. The request does not grant authorization.

### 6.2 GitRepositoryCreationResult

```python
@dataclass(frozen=True)
class GitRepositoryCreationResult:

    status: GitOperationStatus

    repository: GitRepositorySnapshot | None

    error: "PlatformError | None"

    operation_id: str
```

Consistency rules:

- `SUCCESS` requires an authoritative repository snapshot.
- `REJECTED` and confirmed `FAILED` must not claim an uncreated repository.
- `UNKNOWN` preserves the operation identity and may include the last known repository snapshot.
- `error` must be present when the status is not `SUCCESS`.

An uncertain initialization must be reconciled using its original operation identity.

### 6.3 GitRepositoryQuery

Defines repository retrieval.

```python
@dataclass(frozen=True)
class GitRepositoryQuery:

    project_id: str
```

The query identifies the repository associated with the project.

The public operation returns `GitRepositorySnapshot | None`.

`None` means that no logical Git repository is registered for the project.

### 6.4 GitRepositoryInspectionQuery

```python
@dataclass(frozen=True)
class GitRepositoryInspectionQuery:

    repository_id: str
```

The query must not modify repository state.

## 7. Task Branch Contracts

### 7.1 GitTaskBranchCreationRequest

Represents a request to create an isolated branch for a modifying task.

```python
@dataclass(frozen=True)
class GitTaskBranchCreationRequest:

    repository_id: str

    project_id: str

    task_id: str

    base_commit: str | None

    idempotency_key: str

    correlation_id: str

    causation_id: str | None = None
```

Invariants:

1. All identifiers are required except `base_commit`.
2. The repository must belong to the specified project.
3. The task must belong to the specified project according to TaskService.
4. `base_commit=None` means that GitService uses the current stable commit observed atomically during branch creation.
5. When supplied, `base_commit` must identify an exact commit in the repository.
6. The selected base commit must be persisted in the resulting branch snapshot.
7. The service must not silently replace an explicitly supplied base commit.
8. The branch name and logical branch identity are generated by GitService.
9. The MVP supports one managed task branch per task.
10. A repeated equivalent request must return the existing branch or original operation outcome.
11. The request does not create a workspace.
12. The request does not activate or authorize the task.

The operation must establish a deterministic relationship between the branch and its base revision.

### 7.2 GitTaskBranchCreationResult

```python
@dataclass(frozen=True)
class GitTaskBranchCreationResult:

    status: GitOperationStatus

    branch: GitBranchSnapshot | None

    error: "PlatformError | None"

    operation_id: str
```

A successful result must include the authoritative branch snapshot.

An uncertain result must preserve the operation identity and must not cause automatic creation of another branch.

### 7.3 GitBranchQuery

```python
@dataclass(frozen=True)
class GitBranchQuery:

    repository_id: str

    branch_id: str | None = None

    branch_name: str | None = None

    task_id: str | None = None
```

Exactly one of `branch_id`, `branch_name` or `task_id` must be supplied.

The repository scope is mandatory.

The result is `GitBranchSnapshot | None`.

A branch name is interpreted only within the specified repository.

### 7.4 GitBranchListQuery

```python
@dataclass(frozen=True)
class GitBranchListQuery:

    repository_id: str

    task_id: str | None = None

    status: GitBranchStatus | None = None

    page_size: int = 50

    cursor: str | None = None
```

Invariants:

1. `repository_id` is required.
2. Filters are combined using AND semantics.
3. `page_size` must be positive and subject to a configured maximum.
4. `cursor` is opaque.
5. Results use deterministic ordering by `branch_id`.
6. Each page reflects persisted state available when that page is queried.

### 7.5 GitBranchListResult

```python
@dataclass(frozen=True)
class GitBranchListResult:

    branches: tuple[GitBranchSnapshot, ...]

    next_cursor: str | None
```

The returned collection is immutable.

`next_cursor=None` means that no additional page is currently available.

### 7.6 GitBranchAbandonmentRequest

Represents an explicit request to mark a branch as abandoned.

```python
@dataclass(frozen=True)
class GitBranchAbandonmentRequest:

    branch_id: str

    expected_version: int

    reason: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. `branch_id`, `reason`, `idempotency_key` and `correlation_id` are required.
2. `expected_version` must be positive.
3. The branch must not have an active or uncertain operation that could modify it.
4. A pending integration must be resolved before abandonment.
5. Abandonment does not delete the Git branch or its commits.
6. Unintegrated changes must be preserved unless a separate authorized deletion operation is performed.
7. The operation must be idempotent.

### 7.7 GitBranchDeletionRequest

Represents an explicit request to delete a managed task branch.

```python
@dataclass(frozen=True)
class GitBranchDeletionRequest:

    branch_id: str

    expected_version: int

    reason: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. `branch_id`, `reason`, `idempotency_key` and `correlation_id` are required.
2. `expected_version` must be positive.
3. The branch must not have an active or uncertain operation.
4. The branch must not be the source of a pending integration.
5. The branch must not contain unintegrated work unless explicit authorized disposal has been established.
6. Retention requirements must permit deletion.
7. Deletion must not remove commits still reachable through other retained references.
8. Deletion must not delete the repository.
9. Deletion must not delete or clean up a workspace.
10. The operation must be idempotent and recoverable.

A successful deletion removes the managed branch reference and its active management record according to the defined retention policy. Historical operation records must remain available.

## 8. Workspace Integration Contracts

### 8.1 Design objective

GitService must operate on managed workspaces without exposing physical paths or taking ownership of workspace storage.

WorkspaceManager remains the authoritative owner of:

- Workspace identity.
- Physical storage.
- Isolation.
- Workspace lifecycle.
- Workspace cleanup.
- Execution associations.

GitService requires a separate controlled access mechanism for Git operations.

The existing `WorkspaceExecutionAccess` is specific to technical execution and must not be reused for general Git operations.

### 8.2 WorkspaceGitAccessMode

```python
class WorkspaceGitAccessMode(str, Enum):
    READ_ONLY = "READ_ONLY"
    READ_WRITE = "READ_WRITE"
```

Semantics:

- `READ_ONLY`: GitService may inspect workspace Git state without modifying its working tree.
- `READ_WRITE`: GitService may perform the explicitly authorized Git operation against the workspace.

A read-write descriptor does not authorize arbitrary filesystem operations.

### 8.3 WorkspaceGitAccess

Represents a controlled, temporary access descriptor for GitService.

```python
@dataclass(frozen=True)
class WorkspaceGitAccess:

    workspace_id: str

    project_id: str

    task_id: str | None

    access_reference: str

    access_mode: WorkspaceGitAccessMode

    access_version: int

    operation_id: str
```

Invariants:

1. All required identifiers and references are non-empty.
2. `access_reference` is opaque and platform-managed.
3. It must not contain or reveal an unrestricted host filesystem path.
4. It is scoped to the specified workspace and Git operation.
5. It does not independently grant authorization.
6. It must be resolved through a trusted infrastructure boundary.
7. A read-only descriptor cannot be used for modifying operations.
8. A descriptor must be invalidated when its operation is safely completed or released.
9. Access must not be valid for another workspace or project.
10. The descriptor must not be exposed to agents as a general-purpose filesystem capability.

### 8.4 WorkspaceGitAccessRequest

```python
@dataclass(frozen=True)
class WorkspaceGitAccessRequest:

    workspace_id: str

    project_id: str

    task_id: str | None

    access_mode: WorkspaceGitAccessMode

    operation_id: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. The workspace must belong to the specified project.
2. Its task association must match the request when applicable.
3. The workspace must be in a state that permits Git operations.
4. No technical execution may still be using the workspace.
5. An `UNKNOWN` workspace cannot be accessed.
6. Only one exclusive modifying operation may hold read-write access.
7. Read-only access must not overlap an incompatible write operation.
8. WorkspaceManager validates physical storage boundaries.
9. The request does not grant authorization.
10. The operation must be idempotent.

### 8.5 WorkspaceGitAccessResult

```python
@dataclass(frozen=True)
class WorkspaceGitAccessResult:

    status: GitOperationStatus

    access: WorkspaceGitAccess | None

    error: "PlatformError | None"

    operation_id: str
```

Consistency rules:

- `SUCCESS` requires a valid access descriptor.
- `REJECTED` and `FAILED` must not return usable access.
- `UNKNOWN` must not be interpreted as permission to proceed.
- The access descriptor must not be exposed before acquisition is confirmed.

### 8.6 WorkspaceGitAccessReleaseRequest

```python
@dataclass(frozen=True)
class WorkspaceGitAccessReleaseRequest:

    workspace_id: str

    operation_id: str

    access_reference: str

    idempotency_key: str

    correlation_id: str
```

The request releases the temporary Git operation access.

It must not:

- Delete the workspace.
- Finalize a technical execution.
- Change workspace retention policy.
- Automatically integrate or discard changes.

A release failure or uncertain outcome must be reconciled before another conflicting Git operation is admitted.

### 8.7 WorkspaceManagerPort

GitService requires a narrow dependency on WorkspaceManager.

```python
class WorkspaceManagerGitPort(Protocol):

    def acquire_git_access(
        self,
        request: WorkspaceGitAccessRequest
    ) -> WorkspaceGitAccessResult:
        ...

    def release_git_access(
        self,
        request: WorkspaceGitAccessReleaseRequest
    ) -> "WorkspaceGitAccessReleaseResult":
        ...
```

`WorkspaceGitAccessReleaseResult` uses the same operation-result conventions as other workspace operations and includes:

- `status`
- `error`
- `operation_id`

This is a new dependency contract required by GitService.

It must be incorporated into the WorkspaceManager public interface through an explicit compatible revision. It does not replace or modify the existing ExecutionController workspace port.

### 8.8 Access lifecycle

The expected interaction is:

1. An authorized caller requests a Git operation.
2. GitService validates the repository, branch and operation preconditions.
3. GitService requests controlled access from WorkspaceManager.
4. WorkspaceManager verifies workspace ownership, availability and isolation.
5. WorkspaceManager grants a scoped access descriptor.
6. GitService performs only the requested Git operation.
7. GitService records the operation outcome.
8. GitService releases the access descriptor.
9. WorkspaceManager invalidates the descriptor and makes the workspace available according to its lifecycle rules.

If access acquisition or release has an uncertain outcome, GitService must not assume that the workspace is available for another operation.

The operation must be reconciled using the original identity.

## 9. Commit Contracts

### 9.1 GitCommitCreationRequest

Represents a request to create a commit from changes in a task workspace.

```python
@dataclass(frozen=True)
class GitCommitCreationRequest:

    repository_id: str

    branch_id: str

    project_id: str

    task_id: str

    workspace_id: str

    expected_head_commit: str

    message: str

    idempotency_key: str

    correlation_id: str

    causation_id: str | None = None
```

Invariants:

1. All required identifiers and `expected_head_commit` are non-empty.
2. `message` must be non-empty and subject to configured size limits.
3. The branch must belong to the specified repository, project and task.
4. The workspace must belong to the same project and task.
5. The workspace must contain the expected Git working tree.
6. The current branch head must match `expected_head_commit`.
7. The operation must not commit changes from another task or repository.
8. Commit author identity is controlled by platform configuration.
9. The request cannot supply arbitrary author identity or email.
10. The operation must not commit files outside the managed workspace.
11. The operation must not modify the stable branch.
12. The operation must be idempotent.
13. The request does not imply that the resulting commit has passed review or tests.

If no effective changes exist, the operation must return a controlled no-change outcome rather than creating an artificial commit.

### 9.2 GitCommitCreationResult

```python
@dataclass(frozen=True)
class GitCommitCreationResult:

    status: GitOperationStatus

    commit: GitCommitSnapshot | None

    branch: GitBranchSnapshot | None

    error: "PlatformError | None"

    operation_id: str
```

Consistency rules:

- `SUCCESS` requires both the resulting commit and updated branch snapshot.
- `REJECTED` and confirmed `FAILED` must not claim an uncreated commit.
- `UNKNOWN` may include the last known branch snapshot but must not claim a confirmed commit.
- The original operation identity must be preserved for reconciliation.

### 9.3 GitCommitQuery

```python
@dataclass(frozen=True)
class GitCommitQuery:

    repository_id: str

    commit_id: str
```

The result is `GitCommitSnapshot | None`.

The commit must belong to the specified repository.

### 9.4 GitCommitDiffQuery

Defines a read-only comparison between two exact commits.

```python
@dataclass(frozen=True)
class GitCommitDiffQuery:

    repository_id: str

    base_commit: str

    target_commit: str

    include_file_changes: bool = True
```

The query must not modify repository state.

### 9.5 GitCommitDiffResult

```python
@dataclass(frozen=True)
class GitCommitDiffResult:

    repository_id: str

    base_commit: str

    target_commit: str

    summary: GitDiffSummary
```

The result must correspond to the exact supplied commits.

The implementation must enforce configurable limits for diff size and returned file information.

If a future interface supports retrieving diff content, it must define separate size limits and content-handling rules.

## 10. Branch Comparison and Synchronization

### 10.1 GitBranchComparisonQuery

```python
@dataclass(frozen=True)
class GitBranchComparisonQuery:

    repository_id: str

    base_commit: str

    target_commit: str
```

The comparison uses exact commit references.

It must not silently resolve moving branch names during the operation.

### 10.2 GitBranchSynchronizationRequest

Represents a request to synchronize a task branch with the current stable branch.

```python
@dataclass(frozen=True)
class GitBranchSynchronizationRequest:

    repository_id: str

    branch_id: str

    expected_task_commit: str

    expected_stable_commit: str

    workspace_id: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. All identifiers and expected commits are required.
2. The branch must belong to the specified repository.
3. The branch's current commit must match `expected_task_commit`.
4. The repository's current stable commit must match `expected_stable_commit`.
5. Both commits must belong to the repository.
6. The workspace must be associated with the branch's project and task.
7. The operation must not modify the stable branch.
8. The operation uses the configured non-destructive merge strategy.
9. Existing task commits must not be rewritten.
10. A conflict must be reported without changing the stable branch.
11. A successful synchronization creates or establishes a resulting task-branch commit.
12. Previous review and test results must not automatically be considered valid for the resulting commit.
13. The operation must be idempotent and recoverable.

The operation merges the exact stable revision into the task branch.

It must not silently use a newer stable revision if the expected stable commit is stale.

### 10.3 GitBranchSynchronizationResult

```python
@dataclass(frozen=True)
class GitBranchSynchronizationResult:

    status: GitOperationStatus

    branch: GitBranchSnapshot | None

    resulting_commit: GitCommitSnapshot | None

    conflicts: tuple["GitMergeConflict", ...]

    error: "PlatformError | None"

    operation_id: str
```

Consistency rules:

- `SUCCESS` requires the updated branch snapshot and resulting commit.
- `REJECTED` and `FAILED` must not claim a successful synchronization.
- `UNKNOWN` must preserve operation identity and last known state.
- A conflict must not be represented as successful synchronization.
- A conflict must not modify the stable branch.

An empty conflict collection means no conflicts were reported. It does not independently establish successful synchronization.

### 10.4 GitMergeConflict

Represents a detected merge conflict.

```python
@dataclass(frozen=True)
class GitMergeConflict:

    path: str

    conflict_type: str

    base_commit: str

    source_commit: str

    target_commit: str
```

Invariants:

1. `path` is repository-relative.
2. All commit references identify exact revisions.
3. `conflict_type` is a normalized platform value.
4. Conflict information must not expose unrestricted filesystem paths.
5. Conflict content is not included in this contract.

The initial implementation must define a controlled conflict-type catalogue.

### 10.5 Conflict resolution

The MVP does not define a public operation that accepts arbitrary file contents or shell commands to resolve conflicts.

Conflict resolution must occur through the authorized task workflow and a controlled workspace.

After resolution, GitService may create a commit through the normal commit contract.

A resolution proposal from an agent does not grant permission to modify the repository.

## 11. Integration Contracts

### 11.1 GitBranchIntegrationRequest

Represents a request to integrate a task branch into the stable branch.

```python
@dataclass(frozen=True)
class GitBranchIntegrationRequest:

    repository_id: str

    branch_id: str

    project_id: str

    task_id: str

    expected_source_commit: str

    expected_stable_commit: str

    idempotency_key: str

    correlation_id: str

    causation_id: str | None = None
```

Invariants:

1. All identifiers and expected commits are required.
2. The branch must belong to the specified repository, project and task.
3. `expected_source_commit` must match the current source branch head.
4. `expected_stable_commit` must match the current stable branch head.
5. Both commits must belong to the specified repository.
6. The source branch must be eligible for integration according to GitService branch state.
7. The operation must not infer task readiness or approval.
8. The caller must have passed the Orchestrator-controlled authorization path.
9. The initial integration strategy uses a merge commit.
10. The operation must not rewrite existing task commits.
11. The stable branch must not be modified if a conflict is detected.
12. A stale target commit must cause a controlled rejection.
13. The operation must be idempotent and recoverable.

The request does not contain review or approval assertions as substitutes for authoritative platform validation.

### 11.2 GitBranchIntegrationResult

```python
@dataclass(frozen=True)
class GitBranchIntegrationResult:

    status: GitIntegrationStatus

    source_branch: GitBranchSnapshot | None

    source_commit: str

    previous_stable_commit: str

    resulting_stable_commit: str | None

    conflicts: tuple[GitMergeConflict, ...]

    error: "PlatformError | None"

    operation_id: str
```

Consistency rules:

- `INTEGRATED` requires `resulting_stable_commit`.
- `INTEGRATED` requires the source branch to be recorded as integrated.
- `CONFLICTED` must not contain a resulting stable commit.
- `REJECTED` must not claim that integration occurred.
- `FAILED` must represent a confirmed failure.
- `UNKNOWN` preserves the original operation identity and does not assert either success or failure.
- `source_commit` and `previous_stable_commit` preserve the exact requested revisions.
- `conflicts` is immutable.

A successful integration result identifies the resulting stable commit.

It does not complete the task or advance the project workflow.

### 11.3 Integration concurrency

The implementation must compare the expected stable commit with the current stable branch head before updating the reference.

The final reference update must be protected against concurrent changes.

If another integration changes the stable branch before the operation can be committed, the operation must not overwrite that change.

The caller must reconcile the new stable revision and explicitly request a new integration operation.

### 11.4 Integration recovery

If an integration operation is interrupted, GitService must inspect:

- The source branch head.
- The expected previous stable commit.
- The current stable branch head.
- The merge commit, if one exists.
- The persisted operation record.

If the exact resulting integration can be established, recovery may confirm success.

If the outcome cannot be established, it must remain `UNKNOWN`.

Recovery must not repeat a merge blindly.

## 12. Generic Operation Result

### 12.1 GitOperationResult

For mutating operations that do not require a specialized result contract, the following result structure may be used.

```python
from typing import Generic, TypeVar


T = TypeVar("T")


@dataclass(frozen=True)
class GitOperationResult(Generic[T]):

    status: GitOperationStatus

    result: T | None

    error: "PlatformError | None"

    operation_id: str
```

Invariants:

1. `operation_id` is required.
2. `SUCCESS` requires a confirmed result when the operation produces one.
3. `REJECTED` and confirmed `FAILED` must not claim an unpersisted result.
4. `UNKNOWN` must preserve the operation identity.
5. `error` must be present for non-success outcomes.
6. A successful operation must not include an error.
7. The result must be immutable from the consumer's perspective.

Specialized result contracts take precedence when they provide stronger consistency rules.

### 12.2 GitRequestMetadata

Mutating operations use explicit request metadata.

```python
@dataclass(frozen=True)
class GitRequestMetadata:

    idempotency_key: str

    correlation_id: str

    causation_id: str | None = None
```

Invariants:

1. `idempotency_key` and `correlation_id` are required and non-empty.
2. `causation_id` may be absent.
3. Metadata does not grant authorization.
4. Actor identity comes from trusted platform execution context.
5. Metadata must be propagated to operation records and corresponding events.
6. Reusing an idempotency key with incompatible request content must be rejected.

Individual request contracts may include these fields directly for clarity.

The implementation must not persist two conflicting copies of the same metadata.

## 13. Operation Tracking and Recovery Contracts

### 13.1 GitOperationSnapshot

Represents the persisted state of a mutating Git operation.

```python
@dataclass(frozen=True)
class GitOperationSnapshot:

    operation_id: str

    operation_type: GitOperationType

    repository_id: str

    status: GitOperationStatus

    idempotency_key: str

    request_fingerprint: str

    result_reference: str | None

    error_code: str | None

    created_at: datetime

    updated_at: datetime

    correlation_id: str

    causation_id: str | None
```

Invariants:

1. `operation_id` and `repository_id` are required.
2. `operation_type` must be supported.
3. `idempotency_key` and `request_fingerprint` are required.
4. `result_reference` identifies a confirmed result when available.
5. `error_code` identifies a normalized platform error when applicable.
6. Timestamps are timezone-aware.
7. `UNKNOWN` requires reconciliation.
8. A completed operation preserves its original result.
9. Historical operation records must not be silently rewritten.
10. The operation snapshot must not contain secrets or unrestricted filesystem paths.

### 13.2 GitOperationQuery

```python
@dataclass(frozen=True)
class GitOperationQuery:

    operation_id: str
```

The result is `GitOperationSnapshot | None`.

### 13.3 GitOperationRecoveryRequest

Represents an explicit request to reconcile an existing operation.

```python
@dataclass(frozen=True)
class GitOperationRecoveryRequest:

    operation_id: str

    correlation_id: str
```

The request must refer to an existing operation.

It does not create a new operation or replace its idempotency identity.

### 13.4 GitOperationRecoveryResult

```python
@dataclass(frozen=True)
class GitOperationRecoveryResult:

    status: GitOperationStatus

    operation: GitOperationSnapshot | None

    error: "PlatformError | None"
```

Recovery must inspect the actual repository state and persisted operation metadata.

It must not blindly repeat a mutating operation.

If the outcome cannot be established, `UNKNOWN` must be preserved.

## 14. Public GitService Interface

### 14.1 GitService

The public facade exposes the following operations:

```python
from typing import Protocol


class GitService(Protocol):

    def initialize_repository(
        self,
        request: GitRepositoryCreationRequest
    ) -> GitRepositoryCreationResult:
        ...

    def get_repository(
        self,
        query: GitRepositoryQuery
    ) -> GitRepositorySnapshot | None:
        ...

    def inspect_repository(
        self,
        query: GitRepositoryInspectionQuery
    ) -> GitRepositoryInspection:
        ...

    def create_task_branch(
        self,
        request: GitTaskBranchCreationRequest
    ) -> GitTaskBranchCreationResult:
        ...

    def get_branch(
        self,
        query: GitBranchQuery
    ) -> GitBranchSnapshot | None:
        ...

    def list_branches(
        self,
        query: GitBranchListQuery
    ) -> GitBranchListResult:
        ...

    def abandon_branch(
        self,
        request: GitBranchAbandonmentRequest
    ) -> GitOperationResult[GitBranchSnapshot]:
        ...

    def delete_branch(
        self,
        request: GitBranchDeletionRequest
    ) -> GitOperationResult[None]:
        ...

    def create_commit(
        self,
        request: GitCommitCreationRequest
    ) -> GitCommitCreationResult:
        ...

    def get_commit(
        self,
        query: GitCommitQuery
    ) -> GitCommitSnapshot | None:
        ...

    def compare_commits(
        self,
        query: GitCommitDiffQuery
    ) -> GitCommitDiffResult:
        ...

    def compare_branches(
        self,
        query: GitBranchComparisonQuery
    ) -> GitBranchComparison:
        ...

    def synchronize_branch(
        self,
        request: GitBranchSynchronizationRequest
    ) -> GitBranchSynchronizationResult:
        ...

    def integrate_branch(
        self,
        request: GitBranchIntegrationRequest
    ) -> GitBranchIntegrationResult:
        ...

    def get_operation(
        self,
        query: GitOperationQuery
    ) -> GitOperationSnapshot | None:
        ...

    def recover_operation(
        self,
        request: GitOperationRecoveryRequest
    ) -> GitOperationRecoveryResult:
        ...
```

The public facade does not expose:

- Physical repository paths.
- Physical workspace paths.
- Arbitrary Git commands.
- Shell execution.
- SQLite repositories.
- Git executable configuration.
- Internal infrastructure adapter objects.
- Direct modification of Git references outside defined operations.

### 14.2 Operation responsibilities

| Operation | Responsibility |
|---|---|
| `initialize_repository` | Create the project Git repository |
| `get_repository` | Retrieve logical repository metadata |
| `inspect_repository` | Inspect repository status |
| `create_task_branch` | Create an isolated task branch from an exact base |
| `get_branch` | Retrieve a managed branch |
| `list_branches` | List managed branches |
| `abandon_branch` | Mark a branch as abandoned |
| `delete_branch` | Safely delete an eligible branch |
| `create_commit` | Commit authorized workspace changes |
| `get_commit` | Retrieve exact commit metadata |
| `compare_commits` | Inspect differences between exact commits |
| `compare_branches` | Compare two repository revisions |
| `synchronize_branch` | Merge the stable revision into a task branch |
| `integrate_branch` | Merge a task branch into the stable branch |
| `get_operation` | Retrieve a persisted operation |
| `recover_operation` | Reconcile an uncertain operation |

The interface does not provide an arbitrary Git command method.

## 15. Internal Interfaces

The following interfaces are implementation-facing contracts.

They are not exposed as the public GitService API.

### 15.1 GitRepositoryAdapter

Encapsulates the concrete Git repository implementation.

```python
class GitRepositoryAdapter(Protocol):

    def initialize(
        self,
        repository_id: str,
        default_branch: str,
        operation_id: str
    ) -> "GitInfrastructureResult":
        ...

    def inspect(
        self,
        repository_id: str
    ) -> GitRepositoryInspection:
        ...

    def resolve_commit(
        self,
        repository_id: str,
        commit_id: str
    ) -> GitCommitSnapshot | None:
        ...

    def create_branch(
        self,
        repository_id: str,
        branch_name: str,
        base_commit: str,
        operation_id: str
    ) -> "GitInfrastructureResult":
        ...

    def delete_branch(
        self,
        repository_id: str,
        branch_name: str,
        expected_commit: str,
        operation_id: str
    ) -> "GitInfrastructureResult":
        ...

    def compare(
        self,
        repository_id: str,
        base_commit: str,
        target_commit: str
    ) -> GitBranchComparison:
        ...
```

The adapter must:

- Validate repository identity.
- Enforce repository storage boundaries.
- Use explicit supported Git operations.
- Validate all Git references.
- Avoid arbitrary shell command execution.
- Normalize Git errors.
- Preserve operation evidence.
- Support safe reconciliation.

It must not expose physical repository paths through public results.

### 15.2 GitWorkspaceAdapter

Encapsulates Git operations that require a controlled workspace.

```python
class GitWorkspaceAdapter(Protocol):

    def inspect_workspace(
        self,
        access: WorkspaceGitAccess
    ) -> "GitWorkspaceInspection":
        ...

    def create_commit(
        self,
        access: WorkspaceGitAccess,
        request: GitCommitCreationRequest,
        operation_id: str
    ) -> "GitInfrastructureResult":
        ...

    def synchronize_branch(
        self,
        access: WorkspaceGitAccess,
        request: GitBranchSynchronizationRequest,
        operation_id: str
    ) -> "GitInfrastructureResult":
        ...
```

The adapter must:

- Resolve the opaque access descriptor through a trusted infrastructure boundary.
- Verify that the access descriptor matches the requested workspace and operation.
- Enforce the access mode.
- Restrict operations to the authorized repository and working tree.
- Reject unexpected repository identity or task association.
- Avoid exposing host paths.
- Avoid arbitrary filesystem operations.
- Preserve evidence required for recovery.

The adapter does not own workspace creation, lifecycle or cleanup.

### 15.3 GitIntegrationAdapter

Encapsulates controlled integration into the canonical repository.

```python
class GitIntegrationAdapter(Protocol):

    def integrate(
        self,
        repository_id: str,
        source_commit: str,
        expected_target_commit: str,
        operation_id: str
    ) -> "GitInfrastructureIntegrationResult":
        ...
```

The adapter must:

- Use exact source and target commits.
- Detect merge conflicts.
- Avoid modifying the stable branch on conflict.
- Protect the final stable-reference update against concurrent changes.
- Preserve existing task commit history.
- Return the exact resulting stable commit when successful.
- Provide sufficient evidence for recovery.
- Avoid exposing physical repository paths.

The implementation may use an internal temporary worktree or equivalent isolated mechanism.

The exact mechanism is an infrastructure decision and must not appear in public contracts.

### 15.4 GitRepositoryMetadataRepository

Persists logical repository metadata.

```python
class GitRepositoryMetadataRepository(Protocol):

    def create(
        self,
        snapshot: GitRepositorySnapshot
    ) -> None:
        ...

    def get_by_project(
        self,
        project_id: str
    ) -> GitRepositorySnapshot | None:
        ...

    def get(
        self,
        repository_id: str
    ) -> GitRepositorySnapshot | None:
        ...

    def update(
        self,
        snapshot: GitRepositorySnapshot,
        expected_version: int
    ) -> GitRepositorySnapshot:
        ...
```

The repository does not own Git commit history or physical repository content.

### 15.5 GitBranchRepository

Persists logical branch metadata.

```python
class GitBranchRepository(Protocol):

    def create(
        self,
        snapshot: GitBranchSnapshot
    ) -> None:
        ...

    def get(
        self,
        branch_id: str
    ) -> GitBranchSnapshot | None:
        ...

    def get_by_task(
        self,
        repository_id: str,
        task_id: str
    ) -> GitBranchSnapshot | None:
        ...

    def update(
        self,
        snapshot: GitBranchSnapshot,
        expected_version: int
    ) -> GitBranchSnapshot:
        ...

    def list(
        self,
        query: GitBranchListQuery
    ) -> GitBranchListResult:
        ...
```

The repository must preserve the logical relationship between branch, repository, project and task.

It must not replace Git's actual branch references as the source of truth for commit history.

### 15.6 GitOperationRepository

Persists operation metadata.

```python
class GitOperationRepository(Protocol):

    def get_by_idempotency_key(
        self,
        idempotency_key: str
    ) -> GitOperationSnapshot | None:
        ...

    def get(
        self,
        operation_id: str
    ) -> GitOperationSnapshot | None:
        ...

    def save(
        self,
        operation: GitOperationSnapshot
    ) -> None:
        ...
```

The operation repository must preserve:

- Operation identity.
- Operation type.
- Request fingerprint.
- Idempotency identity.
- Operation status.
- Result reference.
- Error information.
- Creation and update timestamps.
- Correlation and causation references.

An operation with an uncertain outcome must remain distinguishable from a confirmed failure.

### 15.7 GitWorkspaceSourceProvider

GitService must provide the source-provider capability required by WorkspaceManager.

It implements the existing `WorkspaceSourceProvider` contract:

```python
class WorkspaceSourceProvider(Protocol):

    def initialize(
        self,
        source_reference: WorkspaceSourceReference,
        storage_reference: str,
        operation_id: str
    ) -> "WorkspaceSourceOperationResult":
        ...
```

The Git implementation must:

1. Recognize only supported Git source references.
2. Resolve the repository from a logical repository reference.
3. Validate the exact requested revision.
4. Initialize workspace content from that revision.
5. Preserve repository and revision provenance.
6. Avoid implicit latest-version behavior.
7. Avoid exposing credentials or physical paths.
8. Report partial or uncertain initialization outcomes.

The source provider must not independently manage workspace identity or lifecycle.

The exact `provider_id` and `reference` format must be defined as a stable contract value during implementation.

The initial contract must support identifying a logical repository and exact commit without requiring consumers to know its physical location.

### 15.8 GitInfrastructureResult

Represents a normalized result from an internal Git infrastructure adapter.

```python
@dataclass(frozen=True)
class GitInfrastructureResult:

    status: GitOperationStatus

    resulting_commit: str | None

    error: "PlatformError | None"

    evidence_reference: str | None
```

Invariants:

1. The status must be explicit.
2. `resulting_commit` is present only when the resulting commit is confirmed.
3. `evidence_reference` identifies trusted infrastructure evidence when available.
4. An unknown result must not be interpreted as a confirmed failure.
5. Raw process output and physical paths must not be exposed as public error details.

The exact specialized infrastructure result may contain additional fields when required by an operation.

## 16. Events

GitService publishes domain events through the existing EventPublisher, Event Log and Transactional Outbox infrastructure.

It must not introduce an independent event system.

### 16.1 GitEvent

The conceptual event contract is:

```python
@dataclass(frozen=True)
class GitEvent:

    event_id: str

    event_type: str

    repository_id: str

    project_id: str

    task_id: str | None

    branch_id: str | None

    commit_id: str | None

    operation_id: str

    correlation_id: str

    causation_id: str | None

    occurred_at: datetime
```

Invariants:

1. `event_id` uniquely identifies the event.
2. `event_type` belongs to the Git event catalogue.
3. `repository_id` and `project_id` identify the affected repository.
4. Task, branch and commit references are present when applicable.
5. `operation_id` identifies the operation that produced the event.
6. `correlation_id` is propagated from the originating operation.
7. `causation_id` identifies the immediate causal operation or event when applicable.
8. `occurred_at` is timezone-aware.
9. Event payloads must not contain secrets, arbitrary repository content or physical paths.

This is a conceptual domain-event contract. The common event envelope remains owned by the platform event infrastructure.

### 16.2 Event catalogue

The initial events are:

| Event | Meaning |
|---|---|
| `GIT_REPOSITORY_INITIALIZED` | A project repository was initialized. |
| `GIT_BRANCH_CREATED` | A task branch was created. |
| `GIT_COMMIT_CREATED` | A new commit was confirmed. |
| `GIT_BRANCH_SYNCHRONIZED` | A task branch was synchronized with a stable revision. |
| `GIT_INTEGRATION_COMPLETED` | A task branch was integrated into the stable branch. |
| `GIT_INTEGRATION_CONFLICTED` | An integration attempt detected conflicts. |
| `GIT_BRANCH_ABANDONED` | A branch was explicitly marked abandoned. |
| `GIT_BRANCH_DELETED` | A managed branch was deleted. |
| `GIT_OPERATION_UNKNOWN` | An operation requires reconciliation. |

Events must describe confirmed state changes or explicitly identified uncertainty.

They must not grant authorization or replace authoritative queries.

### 16.3 Event publication consistency

A Git operation and its event-publication intent must be persisted consistently.

Git operations and SQLite transactions do not form one atomic transaction.

The implementation must use operation records and the existing Transactional Outbox to reconcile the boundary.

A confirmed Git change must not be silently lost because event publication was delayed.

Event delivery may occur more than once.

Consumers must use the existing event identity and idempotent-consumer mechanisms.

### 16.4 WorkflowCoordinator integration

WorkflowCoordinator may consume Git events to trigger workflow reevaluation.

An event is a trigger, not an authoritative substitute for current repository or task state.

Before performing a consequential workflow action, WorkflowCoordinator must retrieve current state from the responsible components.

GitService does not advance workflow phases or task states.

## 17. Error Handling

### 17.1 Error contract

GitService uses the existing platform-wide `PlatformError` contract.

Conceptually:

```python
@dataclass(frozen=True)
class PlatformError:

    code: str

    message: str

    component: str

    correlation_id: str

    retryable: bool

    details: Mapping[str, object]
```

GitService must not introduce an incompatible error structure.

Error codes must be registered in the platform-wide error catalogue.

### 17.2 Proposed error codes

| Error code | Meaning |
|---|---|
| `GIT_INVALID_REQUEST` | The request structure or required fields are invalid. |
| `GIT_PROJECT_NOT_FOUND` | The referenced project does not exist. |
| `GIT_REPOSITORY_NOT_FOUND` | The repository does not exist. |
| `GIT_REPOSITORY_ALREADY_EXISTS` | A repository is already registered for the project. |
| `GIT_REPOSITORY_UNAVAILABLE` | The repository cannot currently be accessed. |
| `GIT_REPOSITORY_INTEGRITY_ERROR` | A repository integrity problem was detected. |
| `GIT_TASK_NOT_FOUND` | The referenced task does not exist. |
| `GIT_TASK_PROJECT_MISMATCH` | The task does not belong to the specified project. |
| `GIT_BRANCH_NOT_FOUND` | The requested branch does not exist. |
| `GIT_BRANCH_ALREADY_EXISTS` | A conflicting branch already exists. |
| `GIT_BRANCH_OWNERSHIP_CONFLICT` | The branch is associated with another task or project. |
| `GIT_BRANCH_NOT_ELIGIBLE` | The branch lifecycle does not permit the requested operation. |
| `GIT_BRANCH_IN_USE` | An incompatible operation currently holds the branch. |
| `GIT_COMMIT_NOT_FOUND` | The exact requested commit does not exist. |
| `GIT_INVALID_REFERENCE` | A branch or commit reference is invalid. |
| `GIT_STALE_REVISION` | The expected branch or stable commit is no longer current. |
| `GIT_WORKSPACE_NOT_FOUND` | The required workspace does not exist. |
| `GIT_WORKSPACE_UNAVAILABLE` | The workspace is not available for the requested operation. |
| `GIT_WORKSPACE_ACCESS_DENIED` | Controlled workspace access could not be established. |
| `GIT_WORKSPACE_ACCESS_UNKNOWN` | The workspace access outcome cannot currently be established. |
| `GIT_WORKSPACE_REPOSITORY_MISMATCH` | The workspace contains an unexpected repository identity. |
| `GIT_WORKING_TREE_DIRTY` | The working tree contains changes incompatible with the requested operation. |
| `GIT_NO_CHANGES` | No effective changes are available for commit creation. |
| `GIT_MERGE_CONFLICT` | A merge conflict was detected. |
| `GIT_INTEGRATION_REJECTED` | An integration precondition was not satisfied. |
| `GIT_DUPLICATE_OPERATION` | An idempotency key was reused with incompatible request content. |
| `GIT_OPERATION_OUTCOME_UNKNOWN` | The final operation outcome cannot currently be established. |
| `GIT_RECOVERY_REQUIRED` | The operation requires reconciliation before continuing. |
| `GIT_DEPENDENCY_UNAVAILABLE` | A required platform dependency is unavailable. |
| `GIT_PERSISTENCE_FAILURE` | A known persistence failure occurred. |
| `GIT_INTERNAL_ERROR` | An unexpected internal error occurred. |

These codes are proposals for registration in the platform-wide error catalogue.

They do not establish an independent error catalogue owned exclusively by GitService.

### 17.3 Error semantics

A stale revision must be distinguishable from a missing branch or commit.

A merge conflict must be distinguishable from a technical Git process failure.

An unknown outcome must be distinguishable from a confirmed failed operation.

A timeout must not be interpreted as proof that the underlying Git operation did not modify repository state.

### 17.4 Retry semantics

`retryable=True` means that a retry may be technically possible.

It does not authorize automatic retry.

Before repeating a mutating operation, GitService must establish that the operation is safe through idempotency and reconciliation.

Unknown outcomes must not be blindly retried.

### 17.5 Sensitive information

Errors and diagnostic details must not expose:

- Credentials.
- Authentication tokens.
- Secret environment variables.
- Internal repository paths.
- Workspace filesystem paths.
- Unrestricted Git process output.
- Sensitive repository configuration.

---

## 18. Persistence and Transaction Boundaries

### 18.1 Persistence model

The initial implementation uses:

- Git repositories for commit history and branch references.
- SQLite for logical repository metadata.
- SQLite for managed branch metadata.
- SQLite for operation records and idempotency information.
- Existing Transactional Outbox infrastructure for event publication.

GitService must not duplicate commit history in SQLite.

SQLite stores operational metadata and references to Git objects.

### 18.2 Repository initialization

Repository creation must reconcile physical repository creation and metadata persistence.

The following states must be distinguishable:

- Repository storage created but metadata not finalized.
- Metadata created but repository initialization incomplete.
- Initialization confirmed.
- Initialization outcome unknown.

Recovery must inspect the repository and operation records before creating another repository.

### 18.3 Commit creation

A Git commit may be created successfully while the corresponding SQLite update fails.

Recovery must inspect the expected branch head and commit identity before resolving the operation.

A repeated request must not create a second logical commit merely because the original response was lost.

### 18.4 Branch integration

Git reference updates and SQLite persistence are not one atomic transaction.

The implementation must preserve enough evidence to establish whether the stable reference was updated.

A successful integration must be recorded using the exact resulting commit.

An uncertain integration must not be repeated blindly.

### 18.5 Transactional Outbox

Where an operation changes persisted GitService metadata and produces a domain event, the metadata change and Outbox event intent must be persisted consistently.

The Outbox does not make the Git operation itself part of the SQLite transaction.

The implementation must reconcile the Git infrastructure result before recording the confirmed domain outcome.

### 18.6 Optimistic concurrency

Operations modifying branch or repository references must verify expected revisions.

The implementation must protect final reference updates against concurrent changes.

A stale expected revision must produce a controlled concurrency result without overwriting newer state.

---

## 19. Idempotency and Recovery

### 19.1 Idempotency requirements

The following mutating operations require idempotency:

- Repository initialization.
- Task branch creation.
- Commit creation.
- Branch synchronization.
- Branch integration.
- Branch abandonment.
- Branch deletion.
- Workspace access acquisition and release.

### 19.2 Idempotency rules

1. Equivalent requests using the same key return the existing operation outcome.
2. The same key with materially different request content produces an idempotency conflict.
3. An uncertain operation is reconciled using its original identity.
4. A retry must not silently create a new branch or commit.
5. A completed operation preserves its original result.
6. Operation fingerprints must be deterministic and based on normalized request content.
7. Physical paths and transient infrastructure details must not be used as public idempotency identities.

### 19.3 Recovery responsibilities

Recovery must be able to inspect:

- Persisted operation state.
- Repository availability.
- Exact branch references.
- Expected and resulting commits.
- Workspace access state.
- Integration evidence.
- Corresponding event-publication intent.

Recovery must not invent missing commit references or assume that an interrupted operation failed.

### 19.4 Unknown outcomes

An unknown operation must remain identifiable.

When repository or workspace state cannot be established, GitService must preserve the uncertainty and prevent incompatible subsequent operations.

A timeout alone is not evidence that a Git operation did not complete.

### 19.5 Workspace recovery coordination

If GitService cannot establish whether a workspace access operation was released, it must reconcile with WorkspaceManager.

It must not assume that the workspace is available for another operation.

WorkspaceManager remains authoritative for workspace availability and cleanup safety.

---

## 20. Security and Data Integrity

The implementation must enforce the following rules:

1. All mutating operations follow the Orchestrator-controlled authorization path.
2. GitService validates repository, project, task and workspace consistency.
3. Agents do not receive direct access to canonical repositories.
4. Agents do not execute arbitrary Git commands.
5. Physical repository and workspace paths are never exposed through public contracts.
6. Repository storage boundaries are verified before operations.
7. Git reference names are validated.
8. Untrusted input is never concatenated into shell commands.
9. Commit author identity is platform-controlled.
10. Git operations are restricted to explicitly supported capabilities.
11. A task branch cannot modify the stable branch directly.
12. Integration validates exact source and target revisions.
13. A stale target revision cannot overwrite a concurrent integration.
14. Conflicts do not modify the stable branch.
15. Unknown outcomes cannot be treated as confirmed failures.
16. Workspace access is acquired and released through WorkspaceManager.
17. A Git access descriptor does not independently grant authorization.
18. Repository credentials, when introduced in a future version, must use SecretManager.
19. Logs and error results must not contain secrets.
20. GitService must not bypass ApprovalService or workflow requirements.

---

## 21. Testing Requirements

The detailed test strategy will be defined in:

`docs/05-quality/git-service-test-strategy.md`

At interface level, tests must cover:

- Repository creation and retrieval.
- Repository initialization idempotency.
- Repository status inspection.
- Repository integrity errors.
- Repository metadata concurrency.
- Task and project association validation.
- Task branch creation.
- Exact base revision preservation.
- Branch identity and naming.
- Branch ownership.
- Branch listing and pagination.
- Branch abandonment.
- Safe branch deletion.
- Commit creation.
- Commit metadata validation.
- No-change commit rejection.
- Stale branch-head detection.
- Exact commit retrieval.
- Commit comparison.
- Branch comparison.
- Workspace access acquisition.
- Workspace access release.
- Workspace access mode enforcement.
- Workspace and repository consistency.
- Branch synchronization.
- Merge conflict detection.
- Stable branch preservation after conflict.
- Integration preconditions.
- Integration concurrency.
- Integration success.
- Integration recovery.
- Idempotent operations.
- Conflicting idempotency-key reuse.
- Unknown operation reconciliation.
- Persistence failures.
- Transactional Outbox consistency.
- Event publication.
- Security boundaries.
- Normalized errors.
- Integration with ProjectService.
- Integration with TaskService.
- Integration with WorkspaceManager.
- Integration with ArtifactRepository references.
- Integration with Orchestrator.
- Integration with WorkflowCoordinator.

Tests must verify that GitService does not implement responsibilities belonging to other platform components.

---

## 22. MVP Scope

The initial implementation must support:

- One local Git repository per generated project.
- Stable repository identity.
- Repository initialization and inspection.
- `main` as the initial stable branch.
- Task branch creation from an exact base commit.
- One managed task branch per task.
- Branch retrieval and listing.
- Controlled commit creation.
- Exact commit retrieval.
- Commit and branch comparison.
- Change summaries.
- Explicit synchronization of task branches with the stable branch.
- Merge conflict detection and reporting.
- Controlled integration into `main`.
- Optimistic concurrency.
- Workspace integration through opaque access descriptors.
- Git source-provider integration with WorkspaceManager.
- Operation persistence and idempotency.
- Recovery of interrupted operations.
- Existing Transactional Outbox integration.
- Structured logs and local metrics.

The following are outside the initial scope:

- Remote repository synchronization.
- Git hosting service integration.
- Pull-request management.
- Multiple remotes.
- Force-push.
- Automatic history rewriting.
- Rebase-based synchronization.
- Advanced release and tagging workflows.
- Complex branching strategies.
- Git submodules.
- Git LFS.
- Arbitrary Git hooks.
- Arbitrary shell commands.
- Dynamic Git adapter discovery.
- Distributed repository hosting.
- Multi-repository task operations.

These capabilities may be considered in future versions when concrete requirements justify them.

---

## 23. Architectural Invariants

The following invariants must always hold:

1. Every generated project has at most one managed Git repository in the MVP.
2. Repository identity is independent of physical storage location.
3. GitService is the authoritative owner of Git repository metadata and operations.
4. `main` represents the stable integrated project state.
5. Task modifications occur on isolated branches.
6. A task branch is associated with one project and one task.
7. A branch's base commit is preserved exactly.
8. Existing commits are not silently rewritten.
9. Commit identifiers are interpreted within their repository.
10. Agents cannot execute arbitrary Git commands.
11. Agents cannot access canonical repository storage directly.
12. Public contracts never expose unrestricted filesystem paths.
13. GitService does not own workspace lifecycle or physical storage.
14. WorkspaceManager controls Git workspace access.
15. GitService does not own task state or task dependencies.
16. GitService does not own artifact identity or immutable artifact versions.
17. GitService does not own human approvals.
18. GitService does not decide workflow readiness.
19. Integration is an explicit authorized operation.
20. Integration validates exact source and target revisions.
21. A stale stable revision cannot overwrite a concurrent integration.
22. A merge conflict must not modify the stable branch.
23. An uncertain operation must be reconciled before an incompatible retry.
24. Mutating operations must be idempotent.
25. Commit history remains authoritative in Git.
26. Operational metadata remains in the platform persistence layer.
27. Git events use the existing Event Log and Transactional Outbox infrastructure.
28. Events do not grant authorization or replace authoritative state queries.
29. Repository and workspace access must respect their respective ownership boundaries.
30. A successful Git operation does not automatically complete a task or project.

---

## 24. Open Points for Implementation

The following details must be resolved during implementation or when the corresponding component contracts become available:

1. Exact stable `provider_id`, `reference` and `revision` format for Git source references.
2. Exact WorkspaceManager contract revision incorporating `acquire_git_access` and `release_git_access`.
3. Exact result contract for Git workspace access release.
4. Exact physical arrangement of canonical repositories and isolated workspace working trees.
5. Exact branch naming policy.
6. Exact initial repository commit policy.
7. Exact supported Git infrastructure operations.
8. Exact normalized merge-conflict catalogue.
9. Exact commit author identity configuration.
10. Exact operation fingerprint algorithm.
11. Exact evidence format used to reconcile interrupted Git operations.
12. Exact repository integrity verification strategy.
13. Exact integration mechanism for atomic stable-reference updates.
14. Exact ArtifactRepository metadata representation for repository and commit provenance.
15. Exact retention policy for integrated and abandoned task branches.
16. Exact event envelope integration with the platform Event Log.
17. Exact error-code registration in the platform-wide error catalogue.

These details must not change the ownership and authority boundaries established by this specification.

---

## 25. Related Documents

- `docs/03-architecture/components.md`
- `docs/03-architecture/git-service-design.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/03-architecture/artifact-repository-design.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/03-architecture/task-service-design.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/03-architecture/project-service-design.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/04-specifications/approval-service-interface.md`
- Platform error contracts.
- Event Log and Transactional Outbox specifications.
- SecretManager and configuration specifications.

---

## 26. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial public interface proposal |