# WorkspaceManager — Git Access Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workspace-manager-git-access-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for the Git access port implemented by WorkspaceManager.

It complements, but does not replace, the existing test strategy:

- `docs/05-quality/workspace-manager-test-strategy.md` v0.1

It validates the contracts defined in:

- `docs/04-specifications/workspace-manager-git-access-port.md` v0.1

The objective is to verify that GitService can acquire and release controlled access to a workspace without weakening workspace isolation, lifecycle management, recovery guarantees, or the existing ExecutionController integration.

The Git access port is a narrow internal integration contract. It does not extend the public WorkspaceManager facade.

## 2. Scope

The test suite covers:

- Git access contract validation.
- Access acquisition preconditions.
- Exclusive access management.
- Access release.
- Idempotency and concurrency.
- Workspace lifecycle interactions.
- Persistence and recovery.
- Security and isolation.
- Cross-component integration.

The existing WorkspaceManager test strategy remains applicable to general workspace creation, source preparation, execution access, cleanup, retention, persistence, and recovery.

## 3. Contract Tests

### 3.1 WorkspaceGitAccessMode

Verify the supported modes:

- `READ_ONLY`
- `READ_WRITE`

Verify that:

1. Only declared modes are accepted.
2. Invalid values are rejected.
3. Access mode is preserved in the resulting descriptor.
4. A read-only descriptor cannot be used for write operations.
5. A read-write descriptor does not grant access beyond its associated workspace and operation.

### 3.2 WorkspaceGitAccess

Verify the descriptor contains:

- `workspace_id`
- `project_id`
- `task_id`
- `access_reference`
- `access_mode`
- `workspace_version`
- `git_operation_id`

Verify that:

1. The descriptor is immutable.
2. Its workspace and project association is correct.
3. Its task association matches the request.
4. Its reference is opaque and cannot be interpreted as a physical filesystem path.
5. Its version identifies the workspace version associated with acquisition.
6. Its Git operation identity is preserved.
7. It cannot be reused after confirmed release.
8. It cannot be used by another Git operation.

### 3.3 Request and result contracts

Verify the structure and semantics of:

- `WorkspaceGitAccessRequest`
- `WorkspaceGitAccessResult`
- `WorkspaceGitAccessReleaseRequest`
- `WorkspaceGitAccessReleaseResult`

Verify that requests preserve:

- Workspace and project identity.
- Optional task identity.
- Access mode.
- Git operation identity.
- Idempotency key.
- Correlation identifier.

Verify that results distinguish:

- `PENDING`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

The WorkspaceManager operation status must not be replaced by GitService-specific status types.

## 4. Access Acquisition Tests

### 4.1 Workspace eligibility

Verify that acquisition is permitted only when the workspace is eligible.

At minimum, test:

| Workspace status | Expected behavior |
|---|---|
| `READY` | Acquisition may proceed if no conflicting access exists |
| `CREATING` | Reject acquisition |
| `IN_USE` | Reject acquisition |
| `CLEANUP_PENDING` | Reject acquisition |
| `CLEANED` | Reject acquisition |
| `FAILED` | Reject acquisition |
| `UNKNOWN` | Reject acquisition until reconciliation |

Verify that acquisition does not silently change the workspace lifecycle status.

A workspace remains logically `READY` while Git access is held. The access association is tracked separately.

### 4.2 Ownership and identity validation

Verify that WorkspaceManager rejects requests when:

- The workspace does not exist.
- The project does not own the workspace.
- The task does not match the workspace association.
- The request contains an invalid Git operation identity.
- The requested access mode is invalid.
- Required request metadata is missing.

A rejected request must not create an access association.

### 4.3 Exclusive access

The MVP requires exclusive Git access per workspace, including read-only access.

Verify that:

1. A workspace cannot have two active Git access associations.
2. A second acquisition is rejected or remains pending according to the defined operation semantics.
3. Concurrent acquisition requests cannot both obtain access.
4. Access to different workspaces can proceed independently.
5. A second Git operation cannot use an existing descriptor.
6. An unresolved access association continues to block conflicting access.

The implementation must guarantee exclusivity under concurrent requests, not merely through an in-memory check.

### 4.4 Interaction with ExecutionController access

Verify that Git access cannot overlap technical execution access.

Test both directions:

- Git access is active when ExecutionController requests execution preparation.
- Execution access is active when GitService requests Git access.

In both cases, conflicting access must be prevented.

Verify that the existing `WorkspaceManagerPort` and `WorkspaceExecutionAccess` contracts remain unchanged.

## 5. Workspace Lifecycle Interaction Tests

### 5.1 Preparation for execution

Verify that `prepare_for_execution` cannot proceed while Git access is active or unresolved.

After confirmed Git access release, execution preparation may proceed if all other preconditions are satisfied.

### 5.2 Finalization of execution

Verify that execution finalization cannot interfere with an active Git access association.

The Git access mechanism must not be interpreted as technical execution access.

### 5.3 Retention changes

Verify that retention policy changes are rejected while Git access is active or unresolved when the change could affect the workspace's availability or cleanup eligibility.

After confirmed release, the normal retention rules apply.

### 5.4 Cleanup

Verify that cleanup cannot begin while Git access is:

- Active.
- Pending acquisition.
- Pending release.
- Unknown.

Verify that cleanup becomes eligible only after access is confirmed released and all other cleanup conditions are satisfied.

## 6. Access Release Tests

### 6.1 Release validation

Verify that release requires:

- The correct workspace identity.
- The original `git_operation_id`.
- The exact `access_reference`.
- A valid idempotency key.
- The correct correlation identifier.

Reject release requests that refer to another workspace, another Git operation, or an unknown descriptor.

### 6.2 Successful release

Verify that confirmed release:

1. Removes the active access association.
2. Makes the workspace eligible for subsequent operations, subject to normal lifecycle rules.
3. Invalidates the released descriptor.
4. Preserves the release operation record.
5. Does not modify the workspace's logical lifecycle status unnecessarily.

### 6.3 Repeated release

Verify idempotent behavior when:

- The same release request is repeated.
- The caller retries after losing the response.
- The same idempotency key is used after restart.

A repeated equivalent request must not create an inconsistent second release operation.

### 6.4 Invalid release

Verify that release fails safely when:

- The descriptor is unknown.
- The descriptor belongs to another Git operation.
- The workspace identity does not match.
- The descriptor was already released by another operation.
- The descriptor is invalid or cannot be validated.

An invalid release request must not remove another operation's access association.

## 7. Pending and Unknown Outcomes

### 7.1 Pending acquisition

Verify that a `PENDING` acquisition:

- Does not grant usable access.
- Prevents a conflicting acquisition while its outcome remains unresolved.
- Preserves the original operation identity.
- Can be reconciled through recovery.

### 7.2 Unknown acquisition

Verify that `UNKNOWN` is not interpreted as successful acquisition or confirmed failure.

The workspace must remain protected against conflicting operations until the acquisition outcome is reconciled.

Recovery must not create a second access association.

### 7.3 Pending release

Verify that a `PENDING` release:

- Does not imply access has been released.
- Keeps the workspace protected from conflicting operations.
- Preserves the original release identity.
- Can be resumed or reconciled after restart.

### 7.4 Unknown release

Verify that `UNKNOWN`:

- Does not imply successful release.
- Does not remove the unresolved access association.
- Prevents conflicting access and cleanup.
- Requires reconciliation before the workspace becomes available.

### 7.5 Confirmed failure

Verify that `FAILED` represents a confirmed operation failure and is not confused with an unknown outcome.

The access association must remain consistent with the actual state established by the operation and its recovery evidence.

## 8. Idempotency and Concurrency Tests

### 8.1 Acquisition idempotency

Verify that equivalent acquisition retries using the same idempotency key:

- Resolve to the same logical operation.
- Do not create duplicate access associations.
- Preserve the original Git operation identity.
- Return consistent results.

A different request must not be treated as equivalent merely because it targets the same workspace.

### 8.2 Release idempotency

Verify equivalent guarantees for release requests.

### 8.3 Concurrent operations

Test concurrent combinations of:

- Two acquisitions for the same workspace.
- Acquisition and release for the same workspace.
- Acquisition and cleanup.
- Acquisition and execution preparation.
- Release and execution preparation.
- Access operations on different workspaces.

Verify that state transitions remain consistent and that no race condition allows conflicting access.

## 9. Persistence and Recovery Tests

### 9.1 Persistence

Verify that active and unresolved Git access associations survive process restart.

Persist enough information to recover:

- Workspace identity.
- Git operation identity.
- Access reference or secure recoverable association.
- Access mode.
- Workspace version.
- Acquisition operation identity.
- Release operation identity and status.
- Correlation and idempotency metadata.

Sensitive access references must be protected according to platform security requirements.

### 9.2 Recovery scenarios

Test restart at the following points:

1. Before acquisition request persistence.
2. After acquisition request persistence but before WorkspaceManager processes it.
3. After acquisition but before the response is returned.
4. After GitService receives access but before Git execution begins.
5. During access release.
6. After release completes but before the response is persisted.
7. While acquisition outcome is unknown.
8. While release outcome is unknown.

Verify that recovery:

- Preserves operation identities.
- Does not create duplicate associations.
- Does not assume access was released.
- Does not grant access without validating the association.
- Keeps conflicting operations blocked while state is unresolved.
- Restores availability only after confirmed reconciliation.

### 9.3 Event persistence

Where WorkspaceManager publishes domain events through the established Event Log and Outbox mechanism, verify that access lifecycle changes and corresponding events are persisted consistently.

Test:

- Atomic persistence of state changes and Outbox records.
- Duplicate event delivery.
- Consumer idempotency.
- Recovery after interrupted event publication.

Do not introduce a separate event persistence mechanism for Git access.

## 10. Versioning Tests

Verify that the workspace version associated with an access descriptor is validated.

Test:

- Acquisition against the current workspace version.
- Descriptor use after an incompatible workspace version change.
- Release using the original descriptor after the workspace version changes.
- Recovery of descriptors persisted before restart.

A stale descriptor must not grant access to an incompatible workspace state.

Release and recovery must still be able to identify the original access association without requiring the workspace to remain at the same version.

## 11. Security and Isolation Tests

Verify that WorkspaceManager:

- Does not expose physical filesystem paths through the Git access port.
- Does not accept arbitrary repository paths from GitService.
- Validates workspace and project ownership.
- Validates Git operation identity.
- Enforces access mode.
- Prevents cross-workspace access.
- Prevents descriptor reuse by another operation.
- Rejects released or invalid descriptors.
- Does not allow Git access to bypass Orchestrator authorization.

A valid descriptor proves that WorkspaceManager granted a specific workspace access association. It does not replace Orchestrator authorization.

## 12. Cross-Component Integration Tests

### 12.1 GitService

Verify the complete lifecycle:

1. GitService creates and persists its operation identity.
2. GitService requests access through `WorkspaceManagerGitPort`.
3. WorkspaceManager validates and grants access.
4. GitService performs the authorized operation.
5. GitService requests release.
6. WorkspaceManager confirms release.
7. Both components retain consistent operation outcomes.

Test failures and unknown outcomes at each boundary.

### 12.2 ExecutionController

Verify that:

- Existing execution access contracts remain unchanged.
- ExecutionController cannot obtain conflicting access while Git access is active or unresolved.
- Git access cannot be acquired while execution access is active.
- Git access release does not finalize an execution.
- Git access does not release resource reservations.

### 12.3 Orchestrator

Verify that WorkspaceManager does not assume that access acquisition itself constitutes authorization.

WorkspaceManager validates workspace ownership, lifecycle, isolation and access consistency. Orchestrator remains responsible for effective authorization.

## 13. Test Levels

Use the following test levels:

### Unit tests

Cover:

- Contract validation.
- Eligibility rules.
- State transitions.
- Descriptor validation.
- Idempotency decisions.
- Access mode enforcement.

### Component tests

Cover:

- WorkspaceManager Git access implementation.
- Persistence and operation repositories.
- Concurrency control.
- Recovery services.
- Outbox integration.

### Integration tests

Cover:

- GitService and WorkspaceManager Git access lifecycle.
- ExecutionController access exclusion.
- Event Log and Outbox behavior.
- Restart and recovery across component boundaries.

### Security tests

Cover:

- Descriptor misuse.
- Cross-project and cross-workspace access.
- Path exposure.
- Invalid access modes.
- Unauthorized access attempts.

## 14. Additional Acceptance Criteria

The implementation is considered compliant when tests demonstrate that:

1. Only eligible workspaces can grant Git access.
2. Git access is exclusive per workspace in the MVP.
3. Read-only access is also exclusive.
4. Git access cannot overlap ExecutionController execution access.
5. Workspace lifecycle status remains independent from Git access association.
6. Cleanup cannot proceed while Git access is active or unresolved.
7. Retention changes cannot invalidate active access.
8. Acquisition and release are idempotent.
9. Pending and unknown outcomes do not grant or release access implicitly.
10. Access descriptors are opaque and operation-scoped.
11. Workspace and project ownership are validated.
12. Operation identities survive restart and recovery.
13. Recovery does not create duplicate access associations.
14. The existing WorkspaceManager public facade and ExecutionController port remain unchanged.
15. Orchestrator authorization responsibilities are preserved.

---

**End of document**