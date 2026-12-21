# GitService — Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/git-service-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document extends the approved test strategy:

- `docs/05-quality/git-service-test-strategy.md` v0.1

It incorporates the interface amendments defined in:

- `docs/04-specifications/git-service-interface-amendment.md` v0.1

It also aligns GitService tests with:

- `docs/04-specifications/workspace-manager-git-access-port.md` v0.1

The original test strategy remains valid except where explicitly extended by this document.

## 2. Additional Contract Tests

### 2.1 GitOperationStatus

Verify all supported statuses:

- `SUCCESS`
- `REJECTED`
- `CONFLICTED`
- `FAILED`
- `UNKNOWN`

Tests must establish that:

1. `CONFLICTED` is a known operation outcome.
2. `CONFLICTED` is distinct from `FAILED`.
3. `UNKNOWN` is not interpreted as a conflict.
4. A conflicted result does not claim a successful mutation.
5. A conflicted result preserves its operation identity.

### 2.2 Synchronization conflict result

For `GitBranchSynchronizationResult`, verify:

- `CONFLICTED` includes the detected conflict collection.
- No successful resulting commit is claimed.
- The task branch does not advance to a successful synchronization result.
- The stable branch remains unchanged.
- The original task branch history remains intact.
- The operation record preserves the conflict outcome.
- Repeated equivalent requests return the original operation outcome.

Test both conflicts detected before mutation and conflicts discovered during the infrastructure operation.

### 2.3 Integration status separation

Verify that `GitBranchIntegrationResult` continues to use `GitIntegrationStatus`.

Tests must reject accidental substitution of `GitOperationStatus` for the specialized integration status.

The existing integration conflict tests remain applicable.

## 3. WorkspaceManager Git Access Port Tests

### 3.1 Contract ownership

Verify that GitService consumes the authoritative contracts from the WorkspaceManager Git access port.

The test suite must not maintain independent definitions with different fields or semantics.

Verify the following fields on `WorkspaceGitAccess`:

- `workspace_id`
- `project_id`
- `task_id`
- `access_reference`
- `access_mode`
- `workspace_version`
- `git_operation_id`

Verify the request uses `git_operation_id`, not the former generic `operation_id`.

### 3.2 Acquisition request

Verify that GitService:

1. Persists its Git operation identity before requesting access.
2. Uses the same `git_operation_id` for retries and recovery of that operation.
3. Supplies the correct workspace, project and task identities.
4. Requests the appropriate access mode.
5. Supplies a stable idempotency key.
6. Propagates the correlation identifier.
7. Does not start Git infrastructure work before acquisition is confirmed.

### 3.3 Acquisition status translation

Test every WorkspaceManager status.

| WorkspaceManager status | Expected GitService behavior |
|---|---|
| `COMPLETED` | Continue only with a valid access descriptor |
| `PENDING` | Do not start Git operation; preserve unresolved state |
| `FAILED` | Preserve confirmed acquisition failure |
| `UNKNOWN` | Preserve uncertainty and require reconciliation |

Additional scenarios:

- `COMPLETED` with missing access descriptor.
- `COMPLETED` with mismatched workspace identity.
- Descriptor associated with another Git operation.
- Descriptor with insufficient access mode.
- Descriptor with unexpected workspace version.
- Descriptor from another project.
- Descriptor with invalid or expired reference.

A contract violation must not be interpreted as successful acquisition.

### 3.4 Release request

Verify that GitService releases access using:

- The original workspace identity.
- The original `git_operation_id`.
- The exact `access_reference`.
- A stable release idempotency key.
- The correct correlation identifier.

Verify that GitService never releases access belonging to another operation.

### 3.5 Release status translation

Test:

| WorkspaceManager status | Expected GitService behavior |
|---|---|
| `COMPLETED` | Mark access as released |
| `PENDING` | Preserve pending release |
| `FAILED` | Preserve known release failure |
| `UNKNOWN` | Preserve unresolved release state |

A release failure or unknown result must not cause the Git mutation to be repeated.

## 4. Independent Git and Access Outcomes

Git mutation outcome and workspace access release outcome must be tested independently.

### 4.1 Successful Git operation, successful release

Verify:

- Git operation is confirmed successful.
- Access release is confirmed.
- The operation record retains both outcomes.
- The workspace is no longer associated with active Git access.

### 4.2 Successful Git operation, pending release

Verify:

- Git operation remains successful.
- Access release remains pending.
- The Git mutation is not repeated.
- The workspace remains unavailable for conflicting operations.
- Recovery can complete release independently.

### 4.3 Successful Git operation, unknown release

Verify:

- The confirmed Git result is preserved.
- The access association remains unresolved.
- No new conflicting Git operation is admitted.
- Recovery does not repeat the Git mutation.
- WorkspaceManager and GitService reconcile their respective states.

### 4.4 Failed Git operation, successful release

Verify:

- The Git failure is preserved.
- Access is released only when the operation is confirmed to have stopped using the workspace.
- The workspace becomes eligible for subsequent operations only after confirmed release.

### 4.5 Unknown Git operation outcome

Verify:

- Access is not released merely because the Git operation timed out.
- The operation identity remains stable.
- The workspace remains protected from conflicting operations.
- Recovery inspects actual repository state.
- A new Git mutation is not started while the original outcome remains unresolved.

### 4.6 Release failure after conflict

Verify that a confirmed synchronization conflict remains `CONFLICTED` even if access release subsequently fails.

The conflict result must not be overwritten by the release outcome.

## 5. Operation Identity and Recovery Tests

Test that GitService preserves the distinction between:

- GitService operation identity.
- WorkspaceManager acquisition operation identity.
- WorkspaceManager release operation identity.

Verify that:

1. All identities remain stable across restart.
2. Acquisition recovery uses the original acquisition identity.
3. Release recovery uses the original release identity.
4. An access descriptor is associated with the correct Git operation.
5. Recovery cannot release access belonging to another operation.
6. Recovery does not create a second access association.
7. Recovery does not repeat a confirmed Git mutation.
8. Historical Git operation results remain unchanged when access release is reconciled later.

Test restart scenarios at these interruption points:

- Before acquisition request persistence.
- After acquisition request persistence but before response.
- After access acquisition but before Git operation start.
- During Git operation execution.
- After Git operation completion but before result persistence.
- After result persistence but before release.
- During release.
- After release completion but before response persistence.

## 6. Adapter Security Tests

Verify that `GitWorkspaceAdapter`:

- Resolves only valid opaque access references.
- Validates `git_operation_id`.
- Validates workspace and project association.
- Enforces `WorkspaceGitAccessMode`.
- Rejects released descriptors.
- Rejects descriptors belonging to another operation.
- Does not expose host filesystem paths.
- Does not accept arbitrary repository locations.
- Does not permit arbitrary filesystem operations.

A `READ_ONLY` descriptor must not permit a write operation.

## 7. Cross-Component Tests

### 7.1 WorkspaceManager

Verify the complete acquisition and release lifecycle through `WorkspaceManagerGitPort`.

Verify that the existing `WorkspaceManagerPort` used by ExecutionController remains unchanged.

### 7.2 ExecutionController

Verify that Git access cannot overlap technical execution access.

GitService must not:

- Finalize technical executions.
- Release execution resource reservations.
- Reuse `WorkspaceExecutionAccess`.
- Modify ExecutionController lifecycle state.

### 7.3 Orchestrator

Verify that GitService does not infer authorization from possession of a valid access descriptor.

Authorization remains the responsibility of the established Orchestrator path.

## 8. Additional Acceptance Criteria

The GitService test suite must demonstrate that:

1. `CONFLICTED` is distinct from `FAILED` and `UNKNOWN`.
2. Synchronization conflicts do not modify the stable branch.
3. WorkspaceManager Git access uses the approved port contract.
4. GitService and WorkspaceManager status enums remain separate.
5. Git operation identity and WorkspaceManager operation identities remain distinct.
6. Git operations do not start before confirmed access acquisition.
7. Access is not assumed released after `PENDING`, `FAILED` or `UNKNOWN`.
8. Git mutations are not repeated merely because access release is unresolved.
9. Confirmed Git results remain stable during later access recovery.
10. Unknown Git outcomes preserve workspace isolation.
11. Recovery is idempotent.
12. ExecutionController's existing workspace access contract remains unchanged.

---

**End of document**