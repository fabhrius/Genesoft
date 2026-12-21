# GitService — Interface Contract Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/git-service-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines normative amendments to:

- `docs/04-specifications/git-service-interface.md` v0.1

The amendments align GitService with the approved contract:

- `docs/04-specifications/workspace-manager-git-access-port.md` v0.1

This document must be read together with the original GitService interface specification.

It does not replace or remove any unrelated contract, operation, invariant or responsibility defined in that specification.

When an amendment conflicts with the original specification, this document takes precedence for the affected contract only.

## 2. Amendment A — GitOperationStatus

The existing `GitOperationStatus` enumeration is extended with `CONFLICTED`.

```python
class GitOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    CONFLICTED = "CONFLICTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

### 2.1 Semantics

- `SUCCESS`: The operation completed and its resulting state is confirmed.
- `REJECTED`: A validation, authorization, business or concurrency condition prevented the operation.
- `CONFLICTED`: The operation reached a known conflict outcome that prevented the requested change.
- `FAILED`: The operation failed and its failure outcome is confirmed.
- `UNKNOWN`: The final outcome cannot currently be established.

`CONFLICTED` is distinct from `FAILED`.

A conflict is an established outcome of an operation, not necessarily an infrastructure failure.

`UNKNOWN` must never be interpreted as `FAILED` or `CONFLICTED`.

### 2.2 Application to synchronization

`GitBranchSynchronizationResult.status` must use `CONFLICTED` when the synchronization detects merge conflicts and does not complete the requested synchronization.

The result must:

- Preserve the original operation identity.
- Include the detected conflicts.
- Not claim a resulting successful commit.
- Confirm that the stable branch was not modified.

A conflict must not be represented as `SUCCESS` or as an undifferentiated `FAILED`.

### 2.3 Application to integration

`GitBranchIntegrationResult` continues to use its specialized `GitIntegrationStatus`.

Its existing `CONFLICTED` value remains authoritative for integration outcomes.

The specialized integration status must not be replaced by `GitOperationStatus`.

## 3. Amendment B — WorkspaceManager Git Access Contracts

The GitService interface must reuse the types defined by:

`docs/04-specifications/workspace-manager-git-access-port.md`

GitService must not maintain independent definitions of these contracts.

The following types are owned by the WorkspaceManager Git access port:

- `WorkspaceGitAccessMode`
- `WorkspaceGitAccess`
- `WorkspaceGitAccessRequest`
- `WorkspaceGitAccessResult`
- `WorkspaceGitAccessReleaseRequest`
- `WorkspaceGitAccessReleaseResult`
- `WorkspaceManagerGitPort`

The definitions in sections 8.2 through 8.7 of GitService interface v0.1 are superseded by this amendment.

### 3.1 WorkspaceGitAccessMode

The authoritative definition is:

```python
class WorkspaceGitAccessMode(str, Enum):
    READ_ONLY = "READ_ONLY"
    READ_WRITE = "READ_WRITE"
```

### 3.2 WorkspaceGitAccess

The authoritative descriptor is:

```python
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

The following original GitService fields are therefore superseded:

- `access_version` becomes `workspace_version`.
- `operation_id` becomes `git_operation_id`.

The descriptor remains opaque, operation-scoped and invalid after confirmed release.

GitService must not persist it as a permanent access credential.

### 3.3 WorkspaceGitAccessRequest

The authoritative request is:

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

The Git operation identity must be generated and persisted by GitService before requesting access.

It must remain stable during retries and recovery of that same logical operation.

### 3.4 WorkspaceGitAccessResult

The authoritative result is:

```python
@dataclass(frozen=True)
class WorkspaceGitAccessResult:

    status: WorkspaceOperationStatus

    access: WorkspaceGitAccess | None

    error: PlatformError | None

    operation_id: str | None
```

`WorkspaceOperationStatus` is owned by WorkspaceManager and has the following values:

- `PENDING`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

GitService must not redefine this enumeration.

The `operation_id` identifies the WorkspaceManager acquisition operation. It is distinct from `git_operation_id`.

### 3.5 WorkspaceGitAccessReleaseRequest

The authoritative release request is:

```python
@dataclass(frozen=True)
class WorkspaceGitAccessReleaseRequest:

    workspace_id: str

    git_operation_id: str

    access_reference: str

    idempotency_key: str

    correlation_id: str
```

The release request must refer to the exact descriptor and Git operation originally associated with the acquisition.

### 3.6 WorkspaceGitAccessReleaseResult

The authoritative release result is:

```python
@dataclass(frozen=True)
class WorkspaceGitAccessReleaseResult:

    status: WorkspaceOperationStatus

    error: PlatformError | None

    operation_id: str | None
```

Its status semantics are those defined by WorkspaceManager.

`COMPLETED` confirms that the descriptor was invalidated and its access association released.

`PENDING` or `UNKNOWN` does not establish that access has been revoked.

## 4. Amendment C — WorkspaceManagerGitPort

GitService must depend on the narrow protocol defined in the approved WorkspaceManager Git access port.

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
    ) -> WorkspaceGitAccessReleaseResult:
        ...
```

This protocol is not an extension of the `WorkspaceManagerPort` used by ExecutionController.

The existing ExecutionController workspace contract remains unchanged.

The WorkspaceManager implementation provides both contracts without requiring either consumer to depend on the concrete implementation.

## 5. Amendment D — Status Translation and Error Semantics

WorkspaceManager and GitService own different operation-status enumerations.

GitService must preserve this separation.

It must not reinterpret a WorkspaceManager status as though both enums represented the same lifecycle.

### 5.1 Acquisition result translation

The following rules apply when GitService receives a `WorkspaceGitAccessResult`.

| WorkspaceManager status | GitService interpretation |
|---|---|
| `COMPLETED` | Access acquired, provided a valid descriptor is present |
| `PENDING` | Acquisition unresolved; Git operation must not start |
| `FAILED` | Acquisition failed with a known outcome |
| `UNKNOWN` | Acquisition outcome unresolved; Git operation must not start |

Additional rules:

1. `COMPLETED` without a valid descriptor is a contract violation.
2. `PENDING`, `FAILED` and `UNKNOWN` must not expose a usable descriptor.
3. A precondition rejection identified by a normalized WorkspaceManager error may be represented as `GitOperationStatus.REJECTED`.
4. A confirmed infrastructure or execution failure may be represented as `GitOperationStatus.FAILED`.
5. An unresolved acquisition must be represented as `GitOperationStatus.UNKNOWN` at the GitService boundary.
6. GitService must preserve the WorkspaceManager operation identity for recovery.

GitService must not start the Git infrastructure operation unless acquisition is confirmed.

### 5.2 Release result translation

The following rules apply to release:

| WorkspaceManager status | GitService interpretation |
|---|---|
| `COMPLETED` | Access release confirmed |
| `PENDING` | Release unresolved |
| `FAILED` | Release failed with known outcome |
| `UNKNOWN` | Release outcome unresolved |

A release result of `FAILED` or `UNKNOWN` does not establish that the workspace is available.

GitService must preserve the unresolved access association and coordinate recovery with WorkspaceManager.

### 5.3 Operation result versus access result

A successful Git operation and a successful access release are separate outcomes.

GitService must not:

- Report workspace access as released merely because the Git operation succeeded.
- Report the Git operation as failed merely because access release is unresolved.
- Repeat a Git mutation solely because release failed.
- Lose the Git operation's confirmed result when access release requires recovery.

The persisted Git operation record must retain sufficient information to recover access independently from the Git mutation.

## 6. Amendment E — GitWorkspaceAdapter

The internal `GitWorkspaceAdapter` continues to receive `WorkspaceGitAccess`.

Its access validation must use the amended fields:

- `workspace_id`
- `project_id`
- `task_id`
- `access_reference`
- `access_mode`
- `workspace_version`
- `git_operation_id`

The adapter must verify that the descriptor belongs to the operation being executed.

It must not use the WorkspaceManager operation `operation_id` as a substitute for `git_operation_id`.

The adapter must not resolve or construct physical workspace paths outside the trusted infrastructure boundary.

No public GitService method is added or removed by this amendment.

## 7. Amendment F — Recovery

GitService recovery must preserve both operation identities:

- GitService `operation_id` / `git_operation_id`.
- WorkspaceManager acquisition or release `operation_id`.

The operation record must retain the relevant workspace identity, access lifecycle state and references needed for reconciliation.

Recovery must distinguish at least:

1. Git operation not started because acquisition was unresolved.
2. Git operation started and its outcome is unknown.
3. Git operation completed but access release is pending.
4. Git operation completed but access release is unknown.
5. Git operation completed and access release is confirmed.
6. Git operation failed with a confirmed outcome and access release is pending or unknown.

A recovery attempt must not repeat a Git mutation merely to obtain a new access descriptor.

An unresolved access association must remain blocking until WorkspaceManager and GitService reconcile their respective authoritative states.

## 8. Amendment G — Compatibility

This amendment preserves:

- The public `GitService` protocol.
- All repository, branch, commit and integration request contracts unrelated to workspace access.
- Existing Git operation identity and idempotency semantics.
- The specialized `GitIntegrationStatus`.
- The existing `WorkspaceManagerPort` used by ExecutionController.
- The existing `WorkspaceExecutionAccess` contract.
- WorkspaceManager ownership of workspace lifecycle and storage.
- Orchestrator ownership of authorization.

No new public GitService operation is introduced.

No existing operation is removed.

## 9. Required Follow-up

The following documents must be aligned with this amendment:

1. `docs/05-quality/git-service-test-strategy.md`
   - Add `CONFLICTED` synchronization outcome tests.
   - Use the approved WorkspaceManager Git access port.
   - Test status translation and separate operation identities.
   - Test access-release uncertainty independently from Git mutation outcomes.

2. `docs/05-quality/workspace-manager-test-strategy.md`
   - Include the approved Git access port lifecycle.
   - Verify exclusive access and blocking of conflicting workspace operations.
   - Verify acquisition and release idempotency and recovery.

The GitService architecture document should be reviewed for consistency, but must not be rewritten unless a genuine architectural contradiction is found.

---

**End of document**