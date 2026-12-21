# WorkspaceManager — Git Access Port Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workspace-manager-git-access-port.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the dedicated dependency contract through which GitService obtains controlled access to managed workspaces.

The contract extends the existing WorkspaceManager capabilities without modifying the workspace access contract used by ExecutionController.

It establishes:

- Controlled Git access acquisition.
- Controlled Git access release.
- Access scope and isolation.
- Exclusive access rules.
- Operation identity and idempotency.
- Failure and uncertainty semantics.
- Recovery requirements.
- Integration boundaries with GitService and ExecutionController.

The document complements:

- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/git-service-interface.md`

## 2. Architectural Position

WorkspaceManager remains the authoritative owner of workspace identity, storage, lifecycle and isolation.

GitService is responsible for Git operations, including repository inspection, commit creation, branch synchronization and integration.

GitService must not obtain direct filesystem access to managed workspace storage.

Instead, it requests a temporary access descriptor from WorkspaceManager.

The descriptor allows the trusted Git infrastructure adapter to access the specified workspace for one Git operation.

### 2.1 Responsibility allocation

| Responsibility | Owner |
|---|---|
| Workspace identity | WorkspaceManager |
| Physical workspace storage | WorkspaceManager |
| Workspace lifecycle | WorkspaceManager |
| Workspace isolation | WorkspaceManager |
| Git access acquisition | WorkspaceManager |
| Git access release | WorkspaceManager |
| Git repository and branch management | GitService |
| Git commit creation | GitService |
| Git synchronization and integration | GitService |
| Git operation recovery | GitService, coordinated with WorkspaceManager |
| Agent operation authorization | Orchestrator |
| Technical process lifecycle | ExecutionController |

### 2.2 Separation from execution access

The existing `WorkspaceExecutionAccess` contract is exclusively intended for technical execution infrastructure.

It must not be reused for GitService.

The two access mechanisms have different purposes:

- `WorkspaceExecutionAccess` grants controlled workspace access to a technical execution.
- `WorkspaceGitAccess` grants controlled workspace access to one Git operation.

They must have independent descriptors, operation identities and lifecycle handling.

Neither descriptor grants authorization independently of the platform's established authorization path.

## 3. Design Principles

### 3.1 Opaque access

The access descriptor must not expose:

- Host filesystem paths.
- Internal storage directories.
- Operating-system handles.
- Git repository implementation details.
- Unrestricted filesystem capabilities.

It is resolved only through a trusted infrastructure boundary.

### 3.2 Operation-scoped access

Every access descriptor is associated with:

- One workspace.
- One project.
- One Git operation.
- One access mode.

It must not be reused for another Git operation.

### 3.3 Exclusive modification

Only one modifying Git operation may hold read-write access to a workspace at a time.

Read-only access must not overlap an incompatible modifying operation.

For the MVP, WorkspaceManager should use exclusive Git access for simplicity and safety. Concurrent read-only access may be considered later if it can be proven not to conflict with workspace lifecycle operations.

### 3.4 Lifecycle coordination

WorkspaceManager must prevent incompatible operations while Git access is active.

In particular:

- Execution preparation must not acquire a workspace while Git access is active.
- Git access must not be granted while a technical execution is active.
- Cleanup must not proceed while Git access is active.
- Retention changes must not invalidate an active Git operation.
- Workspace recovery must preserve unresolved Git access associations.

### 3.5 Explicit uncertainty

An uncertain acquisition or release must not be interpreted as success or failure without reconciliation.

An unresolved Git access operation must keep the workspace unavailable for conflicting operations.

### 3.6 No Git responsibility in WorkspaceManager

WorkspaceManager must not:

- Execute Git commands.
- Create commits.
- Create or delete branches.
- Perform merges.
- Inspect Git history.
- Decide whether changes are valid.
- Authorize Git operations.

It only controls access to managed workspace storage.

## 4. Domain Types

### 4.1 WorkspaceGitAccessMode

Defines the access mode requested by GitService.

```python
from enum import Enum


class WorkspaceGitAccessMode(str, Enum):
    READ_ONLY = "READ_ONLY"
    READ_WRITE = "READ_WRITE"
```

Semantics:

- `READ_ONLY`: The Git operation may inspect workspace Git state without modifying the workspace.
- `READ_WRITE`: The Git operation may perform the explicitly requested modifications.

Read-write access does not authorize arbitrary filesystem operations.

### 4.2 WorkspaceGitAccess

Represents a temporary access descriptor issued by WorkspaceManager.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class WorkspaceGitAccess:

    workspace_id: str

    project_id: str

    task_id: str | None

    access_reference: str

    access_mode: WorkspaceGitAccessMode

    workspace_version: int

    git_operation_id: str
```

Invariants:

1. All required identifiers and references are non-empty.
2. `task_id` must match the workspace's persisted task association.
3. `access_reference` is opaque and platform-managed.
4. It must not contain or reveal an unrestricted host filesystem path.
5. It is valid only for the specified workspace and Git operation.
6. It must be resolved through a trusted infrastructure boundary.
7. A read-only descriptor cannot be used for modifying operations.
8. A descriptor cannot be reused for another Git operation.
9. A descriptor must be invalidated after confirmed release.
10. It must not be exposed to agents as a general-purpose filesystem capability.
11. `workspace_version` identifies the workspace version against which access was granted.
12. Possession of the descriptor does not grant authorization independently of the platform's authorized execution path.

The descriptor is temporary infrastructure information.

It must not be persisted as a permanent workspace access credential.

### 4.3 WorkspaceGitAccessRequest

Represents a request from GitService to acquire controlled workspace access.

```python
@dataclass(frozen=True)
class WorkspaceGitAccessRequest:

    workspace_id: str

    project_id: str

    task_id: str | None

    access_mode: WorkspaceGitAccessMode

    git_operation_id: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. All required identifiers and metadata are non-empty.
2. `task_id` must match the persisted workspace association.
3. The workspace must belong to the specified project.
4. `git_operation_id` identifies the GitService operation requiring access.
5. `idempotency_key` identifies equivalent repeated acquisition requests.
6. `correlation_id` is propagated to the WorkspaceManager operation.
7. The request does not grant authorization.
8. A request cannot select an arbitrary physical storage location.
9. A repeated equivalent request must not create a second independent access association.

### 4.4 WorkspaceGitAccessResult

Represents the outcome of an access acquisition request.

```python
@dataclass(frozen=True)
class WorkspaceGitAccessResult:

    status: WorkspaceOperationStatus

    access: WorkspaceGitAccess | None

    error: "PlatformError | None"

    operation_id: str | None
```

`WorkspaceOperationStatus` is defined in the existing WorkspaceManager interface.

Consistency rules:

| Status | Access | Error |
|---|---|---|
| `PENDING` | Must be absent | Normally absent |
| `COMPLETED` | Required | Absent |
| `FAILED` | Must be absent | Required |
| `UNKNOWN` | Must be absent | May be present |

A usable descriptor must not be exposed before acquisition is confirmed.

`operation_id` identifies the WorkspaceManager acquisition operation. It is distinct from `git_operation_id`.

An uncertain acquisition must be reconciled using the original operation identity and idempotency key.

### 4.5 WorkspaceGitAccessReleaseRequest

Represents a request to release a previously acquired Git access descriptor.

```python
@dataclass(frozen=True)
class WorkspaceGitAccessReleaseRequest:

    workspace_id: str

    git_operation_id: str

    access_reference: str

    idempotency_key: str

    correlation_id: str
```

Invariants:

1. All required fields are non-empty.
2. The workspace must be associated with the original Git operation.
3. The access reference must match the descriptor issued by WorkspaceManager.
4. The request must not release access belonging to another operation.
5. The operation must be idempotent.
6. Repeated equivalent release requests must return the original release outcome.
7. The request must not delete the workspace.
8. The request must not finalize a technical execution.
9. The request must not change workspace retention policy.
10. The request must not automatically integrate or discard changes.

A release request must not be accepted solely because the caller supplies an arbitrary access reference.

WorkspaceManager must validate the reference against its trusted access records.

### 4.6 WorkspaceGitAccessReleaseResult

Represents the outcome of releasing Git access.

```python
@dataclass(frozen=True)
class WorkspaceGitAccessReleaseResult:

    status: WorkspaceOperationStatus

    error: "PlatformError | None"

    operation_id: str | None
```

Consistency rules:

- `COMPLETED` means the access descriptor has been invalidated and the Git access association has been released.
- `PENDING` means release has been accepted but is not confirmed.
- `FAILED` means release failed with a known outcome.
- `UNKNOWN` means the access release outcome cannot currently be established.

`operation_id` identifies the WorkspaceManager release operation.

A failed or unknown release must not make the workspace available for conflicting operations.

## 5. WorkspaceManagerGitPort

GitService depends on the following narrow protocol.

```python
from typing import Protocol


class WorkspaceManagerGitPort(Protocol):

    def acquire_git_access(
        self,
        request: WorkspaceGitAccessRequest
    ) -> WorkspaceGitAccessResult:
        """Acquire controlled access for one Git operation."""
        ...

    def release_git_access(
        self,
        request: WorkspaceGitAccessReleaseRequest
    ) -> WorkspaceGitAccessReleaseResult:
        """Release access after the Git operation has reached a safe outcome."""
        ...
```

The port is a dedicated dependency contract.

It does not replace the existing public WorkspaceManager facade or the `WorkspaceManagerPort` used by ExecutionController.

The production WorkspaceManager implementation must provide this protocol.

GitService must depend on the protocol rather than the concrete WorkspaceManager implementation.

## 6. Acquisition Preconditions

WorkspaceManager must verify the following conditions before granting access:

1. The workspace exists.
2. The workspace belongs to the requested project.
3. The task association matches.
4. The workspace is in `READY`.
5. The workspace has no active technical execution association.
6. The workspace has no unresolved execution outcome.
7. The workspace has no conflicting Git access operation.
8. The physical storage boundary has been verified.
9. The requested access mode is supported.
10. The request has passed the established platform authorization path.

A workspace in any of the following conditions must not be granted Git access:

- `CREATING`
- `IN_USE`
- `CLEANUP_PENDING`
- `CLEANED`
- `FAILED`
- `UNKNOWN`

A workspace whose state cannot be established must be treated conservatively.

## 7. Access Lifecycle

### 7.1 Successful acquisition

The expected sequence is:

1. GitService validates its repository, branch and operation preconditions.
2. GitService creates or retrieves its persistent Git operation identity.
3. GitService requests workspace access.
4. WorkspaceManager validates workspace identity and lifecycle state.
5. WorkspaceManager verifies that no incompatible operation owns the workspace.
6. WorkspaceManager establishes an exclusive Git access association.
7. WorkspaceManager creates a scoped access descriptor.
8. WorkspaceManager persists the access association and operation outcome.
9. WorkspaceManager returns `COMPLETED` with the descriptor.
10. GitService passes the descriptor to its trusted Git infrastructure adapter.

GitService must not perform the requested Git operation before acquisition is confirmed.

### 7.2 Successful release

After the Git operation reaches a safe outcome:

1. GitService persists its operation outcome or recovery state.
2. GitService requests access release.
3. WorkspaceManager verifies the original operation and access reference.
4. WorkspaceManager invalidates the descriptor.
5. WorkspaceManager releases the exclusive Git access association.
6. WorkspaceManager records the release outcome.
7. WorkspaceManager returns `COMPLETED`.

The workspace remains logically `READY` unless another independent lifecycle operation changes its state.

Workspace contents are preserved.

### 7.3 Acquisition rejection

If acquisition is rejected:

- No usable descriptor may be returned.
- No Git operation may begin.
- WorkspaceManager must not leave an active access association.
- GitService must preserve the rejection reason using the platform error contract.

### 7.4 Acquisition failure

If acquisition fails with a confirmed outcome:

- No usable descriptor may be returned.
- Any partial access association must be safely reconciled.
- GitService must not proceed with the Git operation.

### 7.5 Acquisition uncertainty

If acquisition returns `UNKNOWN`:

- GitService must not proceed.
- WorkspaceManager must preserve enough operation information for reconciliation.
- Conflicting workspace operations must remain blocked until the access state is established.
- Retrying with the same idempotency identity must not create another access association.

### 7.6 Release uncertainty

If release returns `UNKNOWN`:

- GitService must not assume that access has been revoked.
- WorkspaceManager must preserve the association as unresolved.
- New Git operations must not acquire conflicting access.
- Execution preparation and cleanup must remain blocked.
- Recovery must reconcile the original release operation.

### 7.7 Git operation outcome uncertainty

A Git operation may itself have an unknown outcome.

In this case, GitService must preserve its operation identity and reconcile the actual Git repository and workspace state.

WorkspaceManager must not release access merely because GitService reports a timeout.

Release is permitted only when GitService and the trusted infrastructure boundary establish that the operation no longer requires workspace access.

The precise evidence and recovery protocol for this condition must be defined by the GitService implementation design.

## 8. Concurrency and Workspace Lifecycle Coordination

### 8.1 Exclusive Git access

The MVP permits one active Git access association per workspace.

This includes both read-only and read-write operations.

The restriction simplifies isolation and prevents concurrent operations from observing or modifying inconsistent workspace state.

A future optimization may permit compatible concurrent read-only operations through an explicit contract extension.

### 8.2 Execution preparation

`prepare_for_execution` must reject a workspace with an active or unresolved Git access association.

GitService access must not overlap technical execution access.

### 8.3 Cleanup

`cleanup` must reject a workspace with an active or unresolved Git access association.

A workspace cannot be deleted while GitService may still be accessing it.

### 8.4 Retention changes

Retention changes must not invalidate or interrupt an active Git access operation.

WorkspaceManager may reject or defer a retention update while access is active.

### 8.5 Workspace versioning

Acquiring or releasing Git access must not silently modify unrelated workspace metadata.

The implementation must define whether access association changes increment `workspace_version`.

If they do, the behavior must be consistent with the existing WorkspaceManager versioning rules.

The access descriptor must identify the version against which access was granted.

### 8.6 Workspace state

Git access does not introduce a new public `WorkspaceStatus` in the MVP.

A workspace remains logically `READY` while a Git access association is active.

Exclusivity is maintained through a separate persisted access-operation record or equivalent internal mechanism.

This prevents Git access from being confused with the technical execution lifecycle represented by `IN_USE`.

## 9. Persistence and Recovery

### 9.1 Persisted access association

WorkspaceManager must persist sufficient information to recover:

- Workspace identity.
- Project and task association.
- Git operation identity.
- Access mode.
- Acquisition operation identity.
- Release operation identity, when applicable.
- Access lifecycle state.
- Idempotency identity.
- Correlation identity.
- Creation and update timestamps.

The physical access descriptor must not be treated as a permanent credential.

### 9.2 Recovery after restart

After platform restart, WorkspaceManager must reconcile access associations before permitting conflicting operations.

It must distinguish:

- Confirmed active access.
- Confirmed released access.
- Pending acquisition.
- Pending release.
- Unknown access state.

An unresolved association must remain blocking.

### 9.3 Recovery coordination

GitService and WorkspaceManager have complementary recovery responsibilities.

GitService establishes whether the Git operation completed and whether it still requires workspace access.

WorkspaceManager establishes whether access was granted, remains active or was successfully revoked.

Neither component may infer the other's authoritative state from a timeout alone.

### 9.4 Recovery idempotency

Repeated recovery must not:

- Create a second access association.
- Release access belonging to another operation.
- Make an unresolved workspace available.
- Invalidate an unrelated execution descriptor.
- Delete workspace contents.
- Change the Git operation result without evidence.

## 10. Initial Source Materialization

The access protocol in this document applies to Git operations performed against an existing managed workspace.

It does not replace the source initialization mechanism used during workspace creation.

When WorkspaceManager creates a workspace from a `WorkspaceSourceReference`, the registered source provider may initialize the workspace through its dedicated source-provider contract.

For Git-backed sources:

- GitService remains responsible for Git-specific operations.
- WorkspaceManager remains responsible for storage creation and ownership.
- Source initialization must use an exact source revision.
- Source initialization must not silently substitute another revision.
- Partial initialization must be recoverable.
- A workspace must not become `READY` until required source initialization is confirmed.

The source initialization flow must not recursively acquire Git access on a workspace that is still being created.

## 11. Error Semantics

The implementation must use the shared `PlatformError` contract.

The following conditions must be distinguishable through normalized error codes:

- Workspace not found.
- Project mismatch.
- Task mismatch.
- Workspace unavailable.
- Workspace execution active.
- Git access already held.
- Incompatible access request.
- Invalid access descriptor.
- Access descriptor expired or revoked.
- Access operation pending.
- Access operation unknown.
- Workspace storage boundary invalid.
- Workspace storage unavailable.
- Concurrent workspace operation.
- Access release failure.

The error catalogue must be aligned with the platform-wide error specification.

The strings above describe conditions, not a new independent error type or a finalized error-code naming convention.

## 12. Security Requirements

The implementation must verify:

1. Access descriptors cannot be guessed or constructed by agents.
2. Descriptors are scoped to one workspace and one Git operation.
3. Descriptors cannot be reused across projects.
4. Descriptors cannot be reused across Git operations.
5. Read-only descriptors cannot perform modifications.
6. Revoked descriptors cannot be reused.
7. Access resolution occurs through trusted infrastructure.
8. Physical workspace paths are not exposed through public contracts.
9. Access acquisition cannot bypass Orchestrator authorization.
10. WorkspaceManager validates its own isolation boundaries.
11. GitService cannot use the descriptor to access arbitrary host paths.
12. An unresolved access operation prevents conflicting lifecycle operations.

Possession of an access descriptor is not a substitute for the platform's authorization decision.

## 13. Integration Boundaries

### 13.1 GitService

GitService:

- Requests access before operating on an existing workspace.
- Uses the descriptor only for the requested Git operation.
- Persists its own operation state.
- Requests release when safe.
- Reconciles unknown outcomes.
- Does not manage workspace storage or lifecycle.

### 13.2 ExecutionController

ExecutionController continues to use the existing `WorkspaceManagerPort` with:

- `prepare_for_execution`
- `finalize_execution`
- `mark_execution_uncertain`

Its `WorkspaceExecutionAccess` and termination-evidence contracts remain unchanged by this document.

ExecutionController must not use `WorkspaceGitAccess`.

### 13.3 Orchestrator

Orchestrator remains responsible for authorization.

WorkspaceManager validates workspace-specific access conditions but does not independently authorize agent requests.

### 13.4 WorkflowCoordinator

WorkflowCoordinator may coordinate Git operations through the established application flow.

It does not acquire workspace access descriptors directly.

### 13.5 ArtifactRepository

Workspace Git access does not create, modify or delete persisted artifact versions.

ArtifactRepository remains authoritative for artifact identity and version history.

## 14. Acceptance Criteria

The WorkspaceManager Git access port is eligible for implementation when:

1. Both acquisition and release contracts are defined.
2. The access descriptor is opaque and operation-scoped.
3. Workspace and task ownership are validated.
4. Technical execution and Git access cannot overlap.
5. Conflicting Git operations cannot access the same workspace concurrently.
6. Cleanup cannot proceed while Git access is active or unresolved.
7. Access acquisition is idempotent.
8. Access release is idempotent.
9. Unknown acquisition and release outcomes preserve workspace isolation.
10. Recovery preserves unresolved access associations.
11. Physical storage paths are not exposed.
12. The existing ExecutionController workspace port remains unchanged.
13. Initial source materialization remains separate from temporary Git access.
14. GitService cannot use the port to bypass platform authorization.

## 15. Related Documents

- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/04-specifications/git-service-interface.md`
- `docs/05-quality/workspace-manager-test-strategy.md`
- `docs/05-quality/git-service-test-strategy.md`

---

**End of document**