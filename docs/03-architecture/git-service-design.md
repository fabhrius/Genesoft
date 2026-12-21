# GitService — Architectural Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/git-service-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the architectural design of `GitService`, the platform component responsible for managing project Git repositories and performing controlled source-control operations.

Each generated software project has an independent Git repository, separate from the platform's own repository.

Git provides the authoritative history of source-code and other version-controlled project files. It also provides the mechanisms required to isolate modifications, review changes, detect conflicts and integrate accepted work.

`GitService` encapsulates these operations behind platform contracts.

The design establishes:

- Git repository identity and lifecycle.
- Branch and commit management.
- Task-level source-code isolation.
- Change inspection and integration.
- Synchronization with the shared project branch.
- Coordination with WorkspaceManager and ArtifactRepository.
- Persistence, idempotency and recovery.
- Security and infrastructure boundaries.
- MVP implementation scope.

The exact public interfaces, data structures and test cases will be defined in their respective specifications.

## 2. Architectural Position

`GitService` is an application-level platform component responsible for Git repository management and source-control operations.

It belongs to the platform's infrastructure-facing application services, but its public contracts must remain independent of a particular Git executable or repository storage implementation.

The initial implementation uses local Git repositories.

### 2.1 Architectural relationships

| Component | Relationship |
|---|---|
| Orchestrator | Retains central authorization and coordination authority |
| WorkflowCoordinator | Coordinates logical workflow progression and integration-related actions |
| TaskService | Provides authoritative task identity, dependencies and task state |
| ExecutionController | Manages technical process execution |
| WorkspaceManager | Owns isolated workspaces and controlled workspace access |
| ArtifactRepository | Owns artifact identities, contents and immutable artifact versions |
| ApprovalService | Owns human approval requests and decisions |
| GitService | Owns Git repository identity, branches, commits, merges and repository status |
| EventPublisher | Publishes Git-related events through the existing event infrastructure |

### 2.2 Architectural position

GitService must not become:

- A replacement for WorkspaceManager.
- A second artifact repository.
- A workflow engine.
- An authorization service.
- A task management service.
- A general-purpose command execution service.

It provides Git-specific capabilities that other platform components consume through explicit contracts.

## 3. Design Principles

### 3.1 Single ownership of Git state

GitService is the authoritative owner of Git repository metadata and source-control operations.

Other components may retain Git references, but must not independently modify repository history or references.

### 3.2 Isolation by default

Modifications must occur in isolated task workspaces or another explicitly controlled working area.

An agent must never modify the shared stable branch directly.

### 3.3 Explicit integration

A task's modifications are not automatically integrated because its implementation or tests have completed.

Integration is a separate controlled operation with explicit preconditions.

### 3.4 Immutable commit history

Commits already created must not be silently rewritten or deleted by ordinary GitService operations.

The MVP avoids history-rewriting operations such as force-push and automatic rebasing.

### 3.5 Optimistic concurrency

Operations that update shared references must verify the expected previous commit.

Concurrent modifications must not silently overwrite one another.

### 3.6 Exact revision references

Operations that depend on source history must identify exact commit references.

The system must not silently replace an explicitly requested revision with the latest branch state.

### 3.7 Dependency awareness

Task dependencies influence the source revision used by a task and the conditions under which its changes may be integrated.

GitService validates repository-level conditions but does not own task dependency rules.

### 3.8 Infrastructure independence

Application services depend on Git abstractions rather than directly invoking operating-system commands or relying on a specific Git library.

### 3.9 Traceability and recoverability

Every mutating operation must have an identifiable operation, correlation and idempotency identity.

Uncertain outcomes must remain distinguishable from confirmed success or failure.

## 4. Git Repository Domain Model

### 4.1 Project repository

Each generated project has one logical Git repository managed by GitService.

The repository is independent of the platform repository.

Its identity is stable throughout the project lifecycle.

The repository belongs to one project and must not be silently reassigned to another project.

### 4.2 Repository identity

GitService maintains a logical repository identity independently of its physical storage location.

The logical identity must not expose:

- Host filesystem paths.
- Internal storage directories.
- Git executable locations.
- Infrastructure-specific repository handles.

Physical repository locations remain internal infrastructure details.

### 4.3 Main branch

The initial stable shared branch is named `main`.

Its purpose is to represent the integrated project state.

The branch must only be modified through authorized integration operations.

Direct modifications by agents or ordinary task executions are prohibited.

The initial implementation assumes one stable integration branch per project.

Supporting additional long-lived integration branches is outside the MVP unless a concrete requirement emerges.

### 4.4 Task branches

A modifying task works on an isolated branch.

The branch identifies the source-control work associated with that task.

A task branch must preserve:

- Its repository identity.
- Its associated project.
- Its associated task.
- Its initial base commit.
- Its current commit.
- Its lifecycle and integration status.

The branch must not be confused with the logical task itself.

TaskService remains the owner of task identity and state.

### 4.5 Commit

A commit identifies an immutable point in repository history.

GitService must preserve exact commit identifiers for:

- Initial project state.
- Task branch creation.
- Task modifications.
- Review and validation references.
- Integration operations.
- Recovery and audit history.

A commit identifier is not an approval or proof of functional correctness.

## 5. Repository Lifecycle

### 5.1 Repository initialization

GitService is responsible for initializing the Git repository associated with a project.

Initialization must:

1. Validate the project reference through ProjectService.
2. Ensure that no repository already exists for the project.
3. Create the repository using the configured infrastructure adapter.
4. Establish the initial stable branch.
5. Create an initial commit when the project initialization policy requires one.
6. Persist the repository identity and initial revision.
7. Publish the corresponding event through the existing event infrastructure.

Repository creation must be idempotent.

An uncertain initialization outcome must be reconciled using the original operation identity.

The service must not create a second repository simply because the first response was lost.

### 5.2 Repository availability

GitService must provide repository status information.

Relevant conditions include:

- Repository available.
- Repository initialization pending.
- Repository unavailable.
- Repository integrity problem.
- Repository operation uncertain.

The exact status model will be defined in the interface specification.

A repository whose integrity cannot be established must not be used for mutating operations until the problem is reconciled.

### 5.3 Repository recovery

Recovery must compare persisted repository metadata with the actual Git repository state.

It must not assume that an interrupted Git operation either succeeded or failed without inspecting the relevant references and operation evidence.

## 6. Branch Management

### 6.1 Task branch creation

A task branch is created from an explicit base commit.

The base commit must be recorded when the branch is created.

The default base is the current `main` commit at the time of branch creation.

However, the caller may provide another explicitly authorized base commit when the workflow requires it.

GitService must verify that the requested base belongs to the expected project repository.

It must not silently substitute another revision.

### 6.2 Branch naming

Branch names are generated or validated by GitService according to a deterministic naming policy.

The naming policy must:

- Avoid collisions.
- Prevent invalid Git reference names.
- Avoid incorporating uncontrolled user or agent input.
- Preserve the relationship between branch and task.
- Prevent one task from taking ownership of another task's branch.

The exact naming convention is an implementation detail.

Branch names must not be treated as authorization credentials.

### 6.3 Branch ownership

The MVP associates one task branch with one logical task.

A task branch must not be silently reassigned to another task.

A task may have more than one branch only through an explicit future extension or an explicitly supported recovery or replacement operation.

### 6.4 Branch lifecycle

GitService must track the relevant branch lifecycle.

Conceptual states include:

- `ACTIVE`
- `INTEGRATION_PENDING`
- `INTEGRATED`
- `ABANDONED`
- `UNKNOWN`

These states describe GitService's management of the branch, not TaskService task status.

For example, a task can be completed while its branch remains available for later integration or investigation.

A branch marked `ABANDONED` must not be deleted automatically if it contains unintegrated work or is required for recovery.

### 6.5 Branch deletion

Branch deletion is a controlled operation.

Before deletion, GitService must verify that:

- No active operation is using the branch.
- The branch is not associated with an execution whose outcome is uncertain.
- The branch is not the source of a pending integration.
- Its commits are either integrated or explicitly eligible for disposal.
- Retention requirements are satisfied.

The MVP must not automatically delete branches containing unintegrated work.

## 7. Task Modification Workflow

### 7.1 Initial source revision

When a modifying task begins, its branch is created from a specific base commit.

The branch and its associated workspace must refer to the same source revision.

The source revision must be preserved explicitly.

### 7.2 Workspace coordination

WorkspaceManager owns workspace creation, isolation and lifecycle.

GitService must not create or delete workspace directories itself.

A workspace may be initialized from a Git source reference using the existing WorkspaceManager source-reference mechanism.

The existing `WorkspaceSourceReference` contains:

- `provider_id`
- `reference`
- `revision`

The GitService design must provide a compatible source-provider integration.

The exact adapter and access contracts will be established in the interface specification.

### 7.3 Controlled Git access

Git operations must be performed through trusted platform infrastructure.

Agents must not:

- Execute Git commands directly.
- Access the canonical repository storage.
- Modify shared branch references.
- Access arbitrary host filesystem paths.
- Bypass WorkspaceManager isolation.

GitService must operate on explicitly identified repositories and working areas.

It must not accept arbitrary filesystem paths or unrestricted shell commands from an agent.

The existing `WorkspaceExecutionAccess` contract is intended for ExecutionController and technical process execution.

It must not be reused as a GitService access contract without an explicit architectural extension.

The interface specification must define a controlled Git workspace access mechanism that preserves WorkspaceManager ownership and does not expose physical paths.

### 7.4 Commit creation

GitService is responsible for creating commits from authorized changes.

A commit operation must identify:

- Project repository.
- Task branch.
- Expected previous commit.
- Associated task and workspace.
- Operation identity.
- Relevant correlation information.

GitService must verify that the target branch has not changed unexpectedly.

Commit metadata must use platform-controlled author identity and configuration.

An agent must not be allowed to impersonate arbitrary users through commit metadata.

A commit records a source-control change. It does not mean that the change has passed review, tests or approval.

### 7.5 Change inspection

GitService must provide controlled inspection of repository changes.

The inspection capabilities should include:

- Current branch and commit.
- Changed file paths.
- Added, modified and deleted files.
- Diff information.
- Change statistics.
- Relationship between task branch and its base.
- Repository and working-tree status.

Inspection must be read-only.

Returned information must not expose unrestricted repository storage paths or internal infrastructure details.

The exact diff and inspection contracts will be defined in the interface specification.

## 8. Change Review and Validation

### 8.1 Review boundary

GitService provides the exact source revision and change information required for review.

It does not decide whether the code is correct.

Reviewer and Tester agents perform their respective analysis through AgentManager and the established workflow.

### 8.2 Exact revision identity

A review or validation result must identify the exact commit it evaluated.

If the branch changes after review or validation, the previous result must not automatically be considered valid for the new commit.

The platform must preserve the relationship between:

- Task.
- Branch.
- Commit.
- Review result.
- Test result.
- Approval request, when applicable.

### 8.3 Approval boundary

ApprovalService owns human approval requests and decisions.

GitService does not approve commits or authorize integration.

An approval associated with an artifact version remains associated with that exact artifact version.

A Git commit reference may be included as supporting provenance, but it must not replace the artifact-version identity required by ApprovalService.

The Orchestrator remains responsible for ensuring that mandatory approvals are satisfied before an integration operation is authorized.

## 9. Branch Synchronization

### 9.1 Stale task branches

A task branch may become outdated when other tasks are integrated into `main`.

GitService must detect whether the task branch is based on an obsolete revision.

It must not silently integrate changes against an outdated base.

### 9.2 Explicit synchronization

The MVP must support an explicit operation to synchronize a task branch with the current stable branch.

The operation must:

1. Identify the exact task branch.
2. Identify its current commit.
3. Identify the current `main` commit.
4. Verify repository consistency.
5. Integrate the current stable branch into the task branch using a non-destructive strategy.
6. Detect and report conflicts.
7. Preserve the resulting commit history.
8. Record the synchronization operation.

The initial strategy should use a merge of the current `main` into the task branch rather than rewriting existing task history.

This avoids silently changing previously created task commits.

### 9.3 Conflict handling

If synchronization produces conflicts:

- The operation must report the conflict.
- `main` must remain unchanged.
- The task branch must not be marked synchronized.
- The workspace must remain available for controlled resolution when safe.
- The conflict must be visible to the workflow and responsible agents.

GitService may provide conflict information and controlled resolution operations.

It must not invent or silently choose a business-level resolution.

A conflict-resolution proposal produced by an agent remains a proposal until validated through the normal platform path.

### 9.4 Revalidation after synchronization

Synchronization may change the effective content of a task branch.

Therefore, review and test results associated with the previous commit must not automatically apply to the synchronized commit.

The workflow must determine which validation steps need to be repeated.

GitService supplies the exact resulting commit reference; WorkflowCoordinator owns logical progression.

## 10. Integration into Main

### 10.1 Integration responsibility

GitService performs the technical Git integration.

It does not decide whether a task is ready for integration.

The Orchestrator validates authorization and applicable policies.

WorkflowCoordinator coordinates the logical workflow.

TaskService remains the authority for task state and dependencies.

### 10.2 Integration preconditions

Before integrating a task branch, the platform must establish that:

1. The repository is available and consistent.
2. The source branch exists.
3. The expected source commit is still the current branch commit.
4. The expected target branch commit is still current.
5. The source branch belongs to the expected project and task.
6. The task is eligible for integration according to the workflow.
7. Required reviews and tests refer to the exact source commit.
8. Mandatory human approvals have been satisfied.
9. Required dependency changes are already integrated.
10. No unresolved execution or repository operation affects the integration.

GitService validates source-control preconditions.

The Orchestrator and responsible application services establish authorization and business eligibility.

### 10.3 Integration operation

The integration operation must:

1. Identify the exact source branch and commit.
2. Identify the expected current `main` commit.
3. Verify that the repository has not changed unexpectedly.
4. Detect merge conflicts.
5. Perform the merge using the configured integration strategy.
6. Record the resulting commit.
7. Update repository metadata.
8. Publish the integration event through existing event infrastructure.

The initial implementation should use a merge commit when integrating a task branch.

The operation must not silently rewrite task history.

### 10.4 Concurrent integrations

If another integration modifies `main` after the expected target commit was captured, the integration must not overwrite that change.

GitService must detect the stale target reference and reject or defer the operation.

The caller must reconcile the new repository state and explicitly request a new integration attempt.

### 10.5 Conflict behavior

A merge conflict must not modify `main` partially.

GitService must ensure that failed or interrupted integration does not leave the shared branch in an ambiguous partially updated state.

The implementation must use a controlled integration mechanism with safe reference updates and recoverable operation state.

### 10.6 Successful integration

A successful integration records:

- Source branch.
- Source commit.
- Previous `main` commit.
- Resulting `main` commit.
- Associated task.
- Operation identity.
- Integration timestamp.
- Correlation information.

The task branch may remain available after integration for traceability.

Its deletion is a separate lifecycle operation.

### 10.7 Rejected changes

Rejected changes must not affect `main`.

A rejected task branch may be retained for inspection or explicitly marked as abandoned according to workflow policy.

GitService must not independently decide whether the task should be cancelled or restarted.

## 11. Dependency-Aware Integration

### 11.1 Task dependencies

TaskService owns task dependencies and their satisfaction rules.

GitService must not maintain a competing dependency graph.

### 11.2 Integration order

WorkflowCoordinator determines the appropriate order of task integration based on task dependencies and workflow state.

GitService provides the source-control operations needed to enforce that order.

### 11.3 Outdated dependent tasks

When a prerequisite task is integrated, branches of dependent tasks may become outdated.

The platform must identify which branches require synchronization before integration.

GitService provides revision comparisons and synchronization capabilities.

WorkflowCoordinator determines when the dependent task may proceed.

### 11.4 No implicit dependency resolution

GitService must not infer task dependencies from branch names, commit messages or file changes.

Only authoritative task and workflow contracts determine dependency relationships.

## 12. Relationship with ArtifactRepository

ArtifactRepository and GitService have related but distinct responsibilities.

| Concern | Owner |
|---|---|
| Logical artifact identity | ArtifactRepository |
| Artifact metadata | ArtifactRepository |
| Immutable artifact versions | ArtifactRepository |
| Artifact content retrieval | ArtifactRepository |
| Artifact content integrity | ArtifactRepository |
| Git repository identity | GitService |
| Git branches | GitService |
| Git commits | GitService |
| Git merges and synchronization | GitService |
| Git repository status | GitService |

### 12.1 Source-code artifacts

Source-code files may also be represented as artifacts when they need independent identity, retrieval, review or provenance.

However, Git remains the authoritative source-control mechanism.

ArtifactRepository must not create a competing Git history.

### 12.2 Git references in artifacts

Artifact metadata may preserve references such as:

- Repository identifier.
- Commit identifier.
- Branch or integration reference.
- Relevant file path.

These references are provenance information.

They do not authorize Git operations.

The exact reference contract must be aligned with the ArtifactRepository interface.

### 12.3 Artifact persistence

A commit does not automatically create an ArtifactRepository version.

Likewise, creating an artifact version does not automatically create a Git commit.

Any operation that needs to coordinate both components must explicitly invoke their respective application contracts through the authorized platform flow.

GitService must not independently register or version artifacts.

## 13. Relationship with WorkspaceManager

WorkspaceManager owns:

- Workspace creation.
- Workspace identity.
- Isolation.
- Physical storage boundaries.
- Execution associations.
- Workspace retention and cleanup.
- Workspace recovery.

GitService owns:

- Git repository identity.
- Branches and commits.
- Git working-tree operations.
- Repository status.
- Merge and synchronization operations.

### 13.1 Workspace source initialization

A task workspace may be initialized from a repository and exact commit reference.

GitService must expose the source-provider capability needed by WorkspaceManager to resolve a Git source reference.

The operation must preserve the exact requested revision.

It must not silently use the latest branch commit.

### 13.2 Workspace access

GitService requires controlled access to a workspace when performing Git operations.

The interface specification must define an explicit integration mechanism with WorkspaceManager.

This mechanism must:

- Preserve WorkspaceManager ownership.
- Identify the exact workspace and project.
- Restrict access to the requested Git operation.
- Avoid exposing physical filesystem paths.
- Prevent access to unrelated workspaces.
- Support safe operation recovery.

It must not assume that the execution-specific access descriptor can be reused for arbitrary Git operations.

### 13.3 Workspace lifecycle

GitService must not create, finalize, clean or delete workspaces.

It may request or consume the controlled workspace capabilities established by WorkspaceManager.

A workspace containing uncommitted or unintegrated work must not be discarded merely because a task execution has ended.

The responsible workflow and retention policies determine whether it may be retained or cleaned up.

### 13.4 Uncertain operations

If a Git operation is interrupted while a workspace may still be in use, GitService must preserve uncertainty and coordinate reconciliation.

It must not assume that an execution timeout proves that Git has stopped modifying the workspace.

ExecutionController remains responsible for technical process termination evidence.

WorkspaceManager remains responsible for workspace availability and cleanup safety.

## 14. Internal Architecture

The internal architecture separates application operations, Git domain validation, persistence and the concrete Git implementation.

The following components are proposed.

### 14.1 GitServiceApplication

Provides the public application boundary.

Responsibilities:

- Validate operation requests.
- Coordinate Git domain operations.
- Enforce repository and branch invariants.
- Coordinate persistence.
- Manage idempotency and recovery.
- Publish relevant events.
- Return normalized results and errors.

It does not directly execute arbitrary operating-system commands.

### 14.2 GitRepositoryManager

Manages logical project repository identity and lifecycle.

Responsibilities:

- Initialize repositories.
- Retrieve repository metadata.
- Validate repository availability.
- Coordinate repository recovery.
- Maintain stable repository references.

It does not manage project identity or project lifecycle.

### 14.3 GitBranchManager

Manages branch operations.

Responsibilities:

- Create task branches.
- Inspect branches.
- Validate branch ownership.
- Track branch lifecycle.
- Coordinate synchronization.
- Request controlled branch deletion.

It does not own task state or task dependencies.

### 14.4 GitCommitManager

Manages commit operations and exact revision references.

Responsibilities:

- Create commits.
- Inspect commits.
- Validate expected previous revisions.
- Retrieve commit metadata.
- Preserve source revision provenance.

It does not determine whether a commit is functionally correct or approved.

### 14.5 GitIntegrationService

Manages source-control integration operations.

Responsibilities:

- Validate merge preconditions.
- Compare source and target revisions.
- Detect conflicts.
- Perform controlled merges.
- Record integration results.
- Coordinate integration recovery.

It does not authorize integration or decide workflow readiness.

### 14.6 GitStatusInspector

Provides repository and working-tree inspection.

Responsibilities:

- Retrieve current branch and revision.
- Detect modified and untracked files.
- Inspect repository consistency.
- Calculate change summaries.
- Compare branch revisions.
- Provide controlled diff information.

Inspection operations must not modify repository state.

### 14.7 GitOperationRepository

Persists Git operation metadata.

It must support:

- Operation identity.
- Operation type.
- Repository identity.
- Source and target references.
- Expected revisions.
- Idempotency information.
- Operation status.
- Result references.
- Error and recovery information.
- Correlation and causation identifiers.

It must not duplicate Git's commit history.

### 14.8 GitRepositoryMetadataRepository

Persists logical repository metadata, including:

- Repository identity.
- Project association.
- Repository configuration.
- Stable branch configuration.
- Repository lifecycle status.
- Creation and update timestamps.

The actual commit history and branch references remain in Git.

### 14.9 GitInfrastructureAdapter

Encapsulates the concrete Git implementation.

The initial implementation may use the locally installed Git executable through a controlled adapter.

The adapter is responsible for:

- Executing approved Git operations.
- Validating repository and working-directory boundaries.
- Normalizing Git output.
- Translating process failures.
- Providing operation evidence for recovery.
- Preventing arbitrary command execution.

The adapter must not expose a generic shell interface to agents or application services.

---

## 15. Persistence and Recovery

### 15.1 Persistence strategy

The initial implementation uses:

- Git repositories for source-control history and references.
- SQLite for logical repository metadata and Git operation tracking.
- Existing Transactional Outbox and Event Log infrastructure for event publication.

GitService must not duplicate commit history in SQLite.

SQLite stores operational metadata and references to Git objects.

### 15.2 Atomicity boundaries

Git operations and SQLite transactions do not form a single distributed transaction.

The implementation must therefore support explicit reconciliation.

For example, a commit may be created successfully while the corresponding SQLite operation update fails.

Recovery must inspect the repository and establish whether the expected commit exists before deciding the operation's final status.

### 15.3 Idempotency

Mutating operations must support idempotency.

Equivalent requests using the same idempotency identity must not create duplicate commits, branches or integrations.

The operation repository must preserve enough information to identify and reconcile the original operation.

An uncertain operation must not be repeated with a new identity merely because the caller did not receive its result.

### 15.4 Unknown outcomes

GitService must distinguish:

- Confirmed success.
- Confirmed failure.
- Pending execution.
- Unknown outcome.

`UNKNOWN` must not be interpreted as success or failure.

The service must inspect the actual repository state and operation references before resolving uncertainty.

### 15.5 Recovery examples

Recovery must handle cases such as:

- Repository creation completed but metadata persistence failed.
- Branch creation completed but the operation response was lost.
- Commit creation completed but the operation record was not finalized.
- Merge completed but integration metadata was not updated.
- Merge failed with unresolved conflicts.
- Repository state cannot currently be inspected.

Recovery must not blindly repeat an operation that may already have changed repository state.

### 15.6 Concurrency control

Operations modifying the same branch or repository references must use appropriate concurrency protection.

The implementation must prevent:

- Two integrations silently overwriting one another.
- Concurrent commits against an unexpected branch head.
- Branch deletion during an active operation.
- Synchronization based on an obsolete target revision.

Optimistic concurrency and Git's atomic reference-update capabilities should be used where appropriate.

## 16. Events and Observability

GitService must use the existing EventPublisher, Event Log and Transactional Outbox infrastructure.

It must not introduce an independent event system.

Relevant event types may include:

- `GIT_REPOSITORY_INITIALIZED`
- `GIT_BRANCH_CREATED`
- `GIT_COMMIT_CREATED`
- `GIT_BRANCH_SYNCHRONIZED`
- `GIT_INTEGRATION_COMPLETED`
- `GIT_INTEGRATION_CONFLICTED`
- `GIT_OPERATION_FAILED`
- `GIT_OPERATION_UNKNOWN`
- `GIT_BRANCH_ABANDONED`

The exact event contracts and payloads will be defined during interface design.

Events must include the relevant project, repository, operation and correlation references.

Events must not be treated as authorization.

### 16.1 Logging

Structured logs should include:

- `project_id`
- `repository_id`
- `task_id`, when applicable
- `branch_reference`, when applicable
- `commit_reference`, when applicable
- `operation_id`
- `correlation_id`
- `causation_id`

Logs must not expose:

- Credentials.
- Authentication tokens.
- Unrestricted filesystem paths.
- Secret environment variables.
- Sensitive repository configuration.

### 16.2 Metrics

Local metrics may include:

- Repository operation counts.
- Branch creation counts.
- Commit creation counts.
- Integration success and failure counts.
- Conflict counts.
- Operation duration.
- Recovery attempts.
- Unknown operation counts.

The MVP uses the platform's existing local observability approach.

A distributed monitoring stack is not required.

## 17. Security and Operational Constraints

### 17.1 Agent isolation

Agents do not receive direct access to canonical Git repositories.

They request Git operations through authorized platform capabilities.

### 17.2 Command restrictions

GitService must not expose arbitrary command execution.

The adapter must use an explicit set of supported operations and validated arguments.

Shell command construction must not concatenate untrusted input.

### 17.3 Repository boundaries

Every operation must resolve its repository from a validated logical repository identity.

An operation must not be allowed to escape the configured repository storage boundary.

### 17.4 Credentials

The initial implementation targets local repositories and does not require remote credentials.

If remote repositories are introduced later, credential management must use SecretManager and the established secret-handling policies.

Credentials must never be embedded in repository URLs, logs, agent context or operation results.

### 17.5 Git hooks

The MVP must not execute arbitrary repository hooks supplied by generated project content.

Any required hook mechanism must be explicitly controlled by the platform.

### 17.6 External synchronization

Remote push, pull and fetch operations are outside the initial MVP.

The local repository is the authoritative project source-control repository for the initial implementation.

Future remote synchronization requires explicit security, conflict and recovery policies.

## 18. Error Handling

GitService must expose normalized platform errors.

It must not expose raw Git process output as an uncontrolled public error contract.

Representative conditions include:

| Condition | Expected behavior |
|---|---|
| Unknown project | Reject repository operation |
| Repository not initialized | Return controlled error |
| Repository unavailable | Prevent mutating operation |
| Invalid branch reference | Reject request |
| Branch already exists | Return conflict or existing-resource result |
| Unknown branch | Return not found |
| Invalid commit reference | Reject request |
| Stale expected commit | Reject operation without overwriting newer state |
| Working tree contains unexpected changes | Reject or report according to operation policy |
| Merge conflict | Preserve conflict information; do not modify `main` |
| Repository integrity failure | Prevent unsafe operations |
| Git process failure | Return normalized error |
| Git operation timeout | Reconcile actual repository state |
| Persistence failure | Preserve operation uncertainty when necessary |
| Recovery failure | Preserve `UNKNOWN` and prevent unsafe repetition |
| Workspace access failure | Reject Git operation without bypassing WorkspaceManager |

Errors must contain sufficient diagnostic information without exposing credentials, secrets, internal storage paths or unrestricted process output.

## 19. Dependencies and Ownership

| Component | Owns | GitService interaction |
|---|---|---|
| Orchestrator | Central authorization and coordination | Authorizes and coordinates Git operations |
| WorkflowCoordinator | Logical workflow progression | Determines when Git operations are appropriate |
| TaskService | Task identity, state and dependencies | Supplies authoritative task information |
| ProjectService | Project identity and administrative data | Validates project references |
| WorkspaceManager | Workspace lifecycle and isolation | Provides controlled workspace integration |
| ArtifactRepository | Artifact identity and immutable versions | Stores artifact provenance references |
| ApprovalService | Human approval decisions | Provides approval state through the authorized platform flow |
| ExecutionController | Technical process lifecycle | Coordinates executions that use workspaces |
| GitService | Git repositories and source-control operations | Owns Git-specific behavior |
| EventPublisher | Event publication | Publishes Git-related events |
| GitInfrastructureAdapter | Concrete Git execution | Executes controlled Git operations |

GitService must not bypass these ownership boundaries.

## 20. MVP Implementation Scope

The initial implementation must provide:

- One local Git repository per generated project.
- Stable repository identity.
- Repository initialization and status inspection.
- A stable `main` branch.
- Task branch creation from an exact commit.
- Branch inspection and lifecycle tracking.
- Controlled commit creation.
- Repository and working-tree status inspection.
- Change summaries and diff retrieval.
- Explicit branch synchronization with `main`.
- Conflict detection and reporting.
- Controlled integration into `main`.
- Expected-revision validation.
- Operation persistence and idempotency.
- Recovery of interrupted Git operations.
- Integration with WorkspaceManager.
- Integration with ArtifactRepository references.
- Event publication through existing infrastructure.
- Structured logs and local metrics.

The following are outside the initial scope:

- Remote repository synchronization.
- Git hosting service integration.
- Multi-remote management.
- Pull-request management.
- Force-push.
- Automatic history rewriting.
- Advanced release and tagging workflows.
- Complex branching strategies.
- Submodule management.
- Git LFS.
- Arbitrary Git hooks.
- Dynamic Git adapter discovery.
- Distributed repository hosting.

## 21. Open Implementation Considerations

The following details must be resolved during interface and implementation design:

1. Exact repository metadata and operation status enums.
2. Exact public GitService operations and result contracts.
3. Exact task branch naming policy.
4. Exact Git source-provider contract used by WorkspaceManager.
5. Exact controlled workspace access mechanism for Git operations.
6. Exact physical arrangement of canonical repositories and isolated working trees.
7. Exact Git executable invocation and supported command catalogue.
8. Exact commit metadata and platform-controlled author identity.
9. Exact merge strategy and atomic reference-update mechanism.
10. Exact conflict representation and resolution workflow.
11. Exact relationship between branch lifecycle and task lifecycle.
12. Exact branch retention and deletion policy.
13. Exact Git operation evidence required for recovery.
14. Exact integration event contracts.
15. Exact Git reference representation used by ArtifactRepository.
16. Exact synchronization behavior when multiple dependent tasks have outstanding branches.
17. Exact repository integrity verification strategy.
18. Exact persistence transaction boundaries for Git operations and Outbox publication.

These details must be resolved against the existing component contracts.

They must not introduce duplicated task, workspace, artifact, approval or workflow ownership.

## 22. Related Documents

- `docs/03-architecture/components.md`
- `docs/03-architecture/artifact-repository-design.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/03-architecture/task-service-design.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/04-specifications/approval-service-interface.md`
- Platform error contracts.
- Event Log and Transactional Outbox specifications.
- SecretManager and configuration specifications.

## 23. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial architectural proposal |
