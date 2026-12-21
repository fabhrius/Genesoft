# WorkspaceManager — Architectural Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workspace-manager-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the architectural design of `WorkspaceManager`, the platform component responsible for creating, maintaining, isolating, and cleaning up temporary workspaces used during software development.

A workspace provides an isolated working environment in which agents and technical executions can inspect, create, modify, and test project files without directly modifying shared project resources.

The design establishes:

- Workspace ownership and lifecycle.
- Isolation boundaries.
- Relationships with projects, tasks, and executions.
- Internal component responsibilities.
- Integration with ExecutionController.
- Integration with ArtifactRepository and GitService.
- Persistence and recovery requirements.
- Security and cleanup policies.
- MVP scope and deferred decisions.

The document establishes architectural responsibilities and invariants. Exact public interfaces, data structures, lifecycle transitions, and detailed test cases will be defined in their respective specifications.

## 2. Architectural Position

`WorkspaceManager` is an application-level platform component responsible for workspace lifecycle and isolation.

It provides the controlled boundary between shared project resources and temporary working environments.

A workspace is not simply a directory. It is a managed resource with:

- A stable identity.
- An associated project.
- An optional associated task.
- A controlled filesystem location.
- A lifecycle.
- Ownership and access restrictions.
- References to its source revision, when applicable.
- Traceability and recovery information.

### 2.1 Core responsibilities

WorkspaceManager is responsible for:

1. Creating isolated workspaces.
2. Maintaining workspace identity and ownership.
3. Establishing the filesystem boundaries of each workspace.
4. Preparing workspaces for technical executions.
5. Coordinating workspace use by executions.
6. Preventing conflicting concurrent access.
7. Finalizing workspace-specific execution handling.
8. Cleaning up temporary and obsolete workspaces.
9. Recovering abandoned workspaces after platform interruption.
10. Providing workspace status and diagnostic information.
11. Preserving workspaces that contain results requiring integration or inspection.

### 2.2 Explicit exclusions

WorkspaceManager must not:

- Manage project identity or administrative information.
- Manage task business state or dependencies.
- Decide whether a task is eligible for execution.
- Schedule or start technical executions.
- Manage process or container lifecycle.
- Allocate global CPU, memory, or concurrency resources.
- Manage the global resource budget.
- Execute Git commands or manage Git branches and commits.
- Own artifact identity or artifact version history.
- Decide whether workspace contents should become shared artifacts.
- Approve or reject generated content.
- Perform workflow transitions.
- Authorize agent operations.
- Execute arbitrary commands requested by agents.
- Manage LLM providers or their quotas.

These responsibilities remain with their respective platform components.

## 3. Design Principles

### 3.1 Isolation by default

Each workspace must be isolated from unrelated workspaces and from shared project resources.

A workspace must not implicitly expose another task's temporary files.

Isolation is a platform invariant, not an optional agent preference.

### 3.2 Explicit ownership

Every workspace must have an identifiable owner within the platform domain.

The project association is mandatory.

A task association is expected for task-specific workspaces, although the architecture must permit other explicitly authorized workspace purposes where necessary.

An execution uses an existing workspace; it does not automatically become its owner.

### 3.3 Controlled lifecycle

Workspace creation, preparation, finalization, cleanup, and recovery are explicit operations.

A filesystem directory existing on disk does not prove that the corresponding workspace is valid or available.

### 3.4 Separation from artifact persistence

Workspace contents are temporary working material.

Their existence does not imply that they are registered, versioned, approved, or deliverable artifacts.

ArtifactRepository remains the authoritative owner of persisted artifact identity and versions.

### 3.5 No duplicated resource accounting

WorkspaceManager must not introduce an independent global storage or resource budget.

It may provide workspace storage usage information and enforce workspace-specific limits when configured.

Global resource budgets and reservations remain the responsibility of ResourceManager.

### 3.6 Safe cleanup

Cleanup must never remove:

- Persisted artifacts.
- Explicitly retained workspace results.
- Workspaces associated with executions whose outcomes remain uncertain.
- Workspaces required for recovery or investigation.
- Files outside the workspace's verified filesystem boundary.

### 3.7 Recoverability

Workspace state must remain consistent across platform restarts.

When the physical state of a workspace cannot be established, the system must preserve uncertainty rather than assuming the workspace is safe to reuse or delete.

### 3.8 Dependency inversion

Application-level workspace operations must depend on abstractions.

Filesystem-specific operations, operating-system details, and source-control integrations belong behind infrastructure adapters.

## 4. Workspace Domain Model

### 4.1 Workspace

A workspace represents an isolated working area associated with a project.

Its logical identity is independent of its physical directory.

A workspace should preserve at least the following information:

- Workspace identifier.
- Project identifier.
- Optional task identifier.
- Workspace purpose or type.
- Current lifecycle status.
- Physical storage reference.
- Source revision reference, when applicable.
- Current execution association, when applicable.
- Creation and update timestamps.
- Retention information.
- Correlation and operation references.

The exact fields and types will be defined in the interface specification.

### 4.2 Workspace identity

`workspace_id` uniquely identifies a logical workspace.

It must remain stable throughout the workspace lifecycle.

The physical directory name must not be treated as the public identity of the workspace.

The implementation must not expose internal filesystem paths to agents as a substitute for workspace authorization.

### 4.3 Project association

Every workspace belongs to one project.

A workspace must not be silently reassigned to another project.

Project association is immutable after creation in the MVP.

If work needs to be transferred to another project, the platform must create a new workspace using an explicitly authorized source or transfer operation.

### 4.4 Task association

A task-specific workspace is associated with one logical task.

The workspace provides a place where the task's implementation and related technical operations can take place.

Multiple technical executions may use the same task workspace sequentially.

However, simultaneous executions must not modify the same workspace unless a future explicitly defined isolation strategy supports that behavior.

WorkspaceManager must distinguish:

- Logical task identity.
- Workspace identity.
- Technical execution identity.

These identifiers represent different concepts and must not be interchangeable.

### 4.5 Execution association

An execution may use a workspace for the duration of its technical operation.

The execution identifier is recorded for traceability and recovery.

The association does not transfer workspace ownership to ExecutionController.

An execution must not use a workspace unless WorkspaceManager has confirmed that the workspace is available and prepared for that execution.

### 4.6 Workspace contents

Workspace contents may include:

- Source files.
- Generated source code.
- Temporary configuration files.
- Build outputs.
- Test outputs.
- Temporary reports.
- Other task-specific working material.

Not all workspace contents are eligible for integration into the shared project.

The platform must explicitly determine which outputs should be preserved, integrated, discarded, or retained for inspection.

## 5. Workspace Lifecycle

WorkspaceManager owns the workspace lifecycle.

The following conceptual lifecycle is proposed:

| State | Meaning |
|---|---|
| `CREATING` | Workspace creation is in progress |
| `READY` | Workspace exists and is available for use |
| `IN_USE` | An execution currently holds the workspace for exclusive use |
| `CLEANUP_PENDING` | Cleanup has been requested but is not confirmed |
| `CLEANED` | Workspace contents and managed storage have been safely removed |
| `FAILED` | A known creation or lifecycle operation failed |
| `UNKNOWN` | The actual physical or operational state cannot currently be established |

The final state model and allowed transitions will be defined in the interface specification.

### 5.1 Creation

Creation establishes:

- A unique workspace identity.
- Its project and optional task association.
- Its storage boundary.
- Its initial source material, when applicable.
- Its persistent metadata.
- Its initial lifecycle state.

A workspace must not become available for execution until creation and required initialization have been confirmed.

A partially created directory must not be treated as a valid workspace.

### 5.2 Preparation for execution

Before an execution starts, ExecutionController requests preparation of the workspace.

WorkspaceManager verifies:

- The workspace exists.
- Its project and task associations are consistent.
- It is in a state that permits execution.
- No conflicting execution currently owns it.
- Its physical storage is available.
- Required workspace initialization has completed.
- Its isolation boundaries remain valid.

After successful preparation, WorkspaceManager records the execution association and confirms that the workspace may be used.

Preparation does not start a process or container.

### 5.3 Execution ownership

The platform must prevent concurrent modifications to the same workspace.

The MVP uses exclusive execution ownership.

A workspace in `IN_USE` cannot be assigned to another execution until the current use has been finalized or safely reconciled.

A failed or uncertain execution must not cause the workspace to become automatically available.

### 5.4 Finalization

After an execution completes or its termination is confirmed, ExecutionController requests workspace finalization.

WorkspaceManager performs workspace-specific handling, including:

- Releasing the execution association.
- Recording the outcome of workspace use.
- Preserving generated results.
- Updating workspace availability when safe.
- Applying any configured retention policy.

Finalization does not automatically integrate workspace contents into shared artifacts.

If execution termination cannot be confirmed, finalization must preserve the association or uncertainty needed for recovery.

### 5.5 Cleanup

Cleanup removes workspace data only when the applicable safety conditions have been satisfied.

Before cleanup, WorkspaceManager must verify:

1. No execution is currently using the workspace.
2. No associated execution has an unresolved outcome that could still affect it.
3. The workspace is not protected by an explicit retention requirement.
4. No required recovery or diagnostic operation depends on its contents.
5. The physical storage location belongs to the workspace.
6. The deletion operation cannot affect shared project resources or persisted artifacts.

A cleanup request may be asynchronous.

An uncertain deletion outcome must be recorded and reconciled before the workspace is considered cleaned.

### 5.6 Retention

Not every workspace should be deleted immediately after execution.

Examples of workspaces that may require retention include:

- Workspaces containing generated results awaiting review.
- Workspaces associated with failed executions requiring investigation.
- Workspaces containing unintegrated changes.
- Workspaces retained for debugging or recovery.

Retention must be explicit and traceable.

The MVP may use configurable retention policies, but must not introduce automatic deletion based solely on workspace age.

## 6. Internal Architecture

WorkspaceManager is exposed through a public facade and delegates responsibilities to specialized internal services.

The following internal decomposition is proposed.

### 6.1 WorkspaceManager Facade

The facade exposes the public workspace operations.

Responsibilities:

- Receive workspace requests.
- Coordinate domain validation.
- Delegate creation and lifecycle operations.
- Coordinate execution preparation and finalization.
- Expose workspace queries.
- Coordinate cleanup and recovery.
- Produce controlled operation results.

The facade must not implement filesystem-specific operations directly.

### 6.2 WorkspaceCreationService

Responsible for creating new workspaces.

Responsibilities:

- Validate creation requests.
- Establish workspace identity.
- Validate project and task references through the appropriate contracts.
- Request creation of the physical storage area.
- Coordinate source initialization where applicable.
- Persist workspace metadata.
- Publish relevant domain events.

It must not execute arbitrary setup commands supplied by agents.

### 6.3 WorkspaceLifecycleService

Responsible for valid workspace lifecycle transitions.

Responsibilities:

- Validate lifecycle operations.
- Control workspace availability.
- Coordinate preparation and finalization.
- Manage execution associations.
- Enforce exclusive workspace use.
- Prevent invalid transitions.
- Preserve uncertain states.

The service must not independently modify execution lifecycle state.

### 6.4 WorkspaceIsolationService

Responsible for enforcing workspace isolation policies.

Responsibilities:

- Validate workspace boundaries.
- Ensure that workspace storage is not shared unintentionally.
- Prevent path traversal and unsafe filesystem references.
- Validate access to workspace storage.
- Coordinate isolation requirements with infrastructure adapters.
- Ensure that cleanup operations remain within the managed workspace.

The service must not act as a general-purpose authorization service.

Platform authorization remains the responsibility of Orchestrator.

### 6.5 WorkspaceStorageAdapter

Provides the infrastructure boundary for physical workspace storage.

Responsibilities:

- Create physical workspace storage.
- Resolve managed workspace locations.
- Inspect storage existence and metadata.
- Remove workspace storage safely.
- Report filesystem errors.
- Provide controlled access to workspace storage for execution infrastructure.

The initial implementation uses the local filesystem.

Application services must not depend on a specific directory layout or operating-system path implementation.

### 6.6 WorkspaceSourceProvider

Provides the source material required to initialize a workspace.

This abstraction separates workspace creation from source-control operations.

Responsibilities:

- Resolve the requested source reference.
- Obtain the corresponding project source.
- Initialize the workspace from the specified source revision.
- Report source initialization failures.

Where Git is used, the infrastructure implementation must delegate Git operations to GitService.

WorkspaceManager must not independently execute Git commands, create commits, merge branches, or synchronize repositories.

The source provider must not silently substitute a different source revision when the requested reference cannot be resolved.

### 6.7 WorkspaceCleanupService

Responsible for cleanup requests and safe deletion.

Responsibilities:

- Identify workspaces eligible for cleanup.
- Validate retention and execution conditions.
- Request physical deletion through WorkspaceStorageAdapter.
- Persist cleanup outcomes.
- Handle partial or uncertain cleanup.
- Prevent duplicate deletion effects.

Cleanup must be idempotent.

### 6.8 WorkspaceRecoveryService

Responsible for recovering workspace state after interruption.

Responsibilities:

- Identify workspaces left in transitional states.
- Inspect persistent workspace records.
- Inspect physical storage.
- Reconcile execution associations with ExecutionController.
- Determine whether a workspace is safe to reuse.
- Determine whether cleanup can safely continue.
- Preserve uncertainty when evidence is insufficient.

Recovery must not start, stop, or restart technical processes.

### 6.9 WorkspaceDiagnosticService

Provides operational diagnostics.

Responsibilities:

- Report workspace lifecycle state.
- Detect inconsistent metadata and physical storage.
- Identify abandoned or unresolved workspaces.
- Report cleanup failures.
- Provide storage usage information.
- Preserve correlation and operation references.

Diagnostics must not expose secrets or unrestricted host filesystem information.

## 7. Relationships with Other Components

### 7.1 ExecutionController

ExecutionController is the primary consumer of WorkspaceManager for technical executions.

ExecutionController:

- Determines whether an execution may be scheduled.
- Requests workspace preparation.
- Uses the prepared workspace through the execution infrastructure.
- Monitors the technical process.
- Reports termination or uncertainty.
- Requests workspace finalization.
- Coordinates recovery of associated executions.

WorkspaceManager:

- Owns workspace creation and lifecycle.
- Confirms workspace availability.
- Controls exclusive execution association.
- Enforces workspace isolation.
- Preserves workspace contents according to retention policies.
- Performs workspace cleanup and recovery.

ExecutionController must not create, delete, or manipulate managed workspaces directly.

WorkspaceManager must not start or terminate execution processes.

The conceptual `WorkspaceManagerPort` already present in `execution-controller-interface.md` must be reconciled with the final WorkspaceManager interface. The established preparation and finalization semantics must be preserved.

### 7.2 ResourceManager

ResourceManager owns the global resource budget and reservations.

WorkspaceManager may report storage usage and workspace storage requirements.

It must not maintain a competing global storage budget.

If workspace creation requires a storage reservation under the platform's resource policy, the operation must coordinate with ResourceManager through an explicitly defined contract.

The exact reservation policy for workspace storage is deferred to interface and implementation specification.

WorkspaceManager must not release or modify ResourceManager reservations directly.

### 7.3 ProjectService

ProjectService owns project identity and administrative information.

WorkspaceManager uses project references to associate workspaces with projects.

It must not modify project metadata or project lifecycle state.

Project existence and association must be validated through the appropriate application contract.

### 7.4 TaskService

TaskService owns task identity and business state.

WorkspaceManager uses task references to associate task-specific workspaces with logical tasks.

It must not modify task status, dependencies, assignments, or retry state.

A task retry may reuse an existing workspace only when the relevant execution and workspace policies explicitly permit it.

WorkspaceManager must not assume that every technical retry requires a new workspace or that every retry can safely reuse the previous one.

### 7.5 ArtifactRepository

ArtifactRepository owns persisted artifact identity, content, and versions.

WorkspaceManager provides isolated locations where artifact-related content may be produced or modified.

The existence of a file in a workspace does not create an artifact.

ArtifactRepository must receive explicit references and authorized integration requests through the established application path.

WorkspaceManager must not independently scan arbitrary directories and register their contents as artifacts.

Temporary workspace content and persisted artifact versions must remain distinguishable.

### 7.6 GitService

GitService owns Git operations.

WorkspaceManager may coordinate source initialization through WorkspaceSourceProvider, whose Git implementation delegates to GitService.

WorkspaceManager must not:

- Create commits.
- Merge branches.
- Resolve merge conflicts.
- Push or pull repositories independently.
- Manage Git credentials.
- Replace GitService.

Git references may be stored as workspace metadata for traceability.

### 7.7 Orchestrator

Orchestrator retains central authorization and coordination authority.

WorkspaceManager receives requests from trusted platform components.

It must not treat an agent request or workspace identifier as sufficient authorization to access or modify arbitrary project resources.

The creation, use, retention, and deletion of workspaces must follow the established platform authorization path.

### 7.8 Artifact and execution isolation

WorkspaceManager and ExecutionController jointly enforce the boundary between temporary working material and shared project resources.

The platform must not allow an execution to modify shared project files merely by mounting an unrestricted host directory.

The execution adapter must receive only the workspace access required for the specific execution.

## 8. Workspace Isolation Model

### 8.1 Filesystem isolation

The MVP uses separate managed filesystem locations for workspaces.

Each workspace must have a dedicated storage boundary.

The implementation must prevent:

- Path traversal.
- Access to parent directories outside the workspace.
- Accidental access to other workspaces.
- Uncontrolled symbolic-link traversal.
- Deletion outside the managed workspace.
- Exposure of host filesystem paths to untrusted execution processes.

The exact physical directory structure is an infrastructure implementation detail.

### 8.2 Execution isolation

Docker is the initial execution isolation mechanism.

ExecutionController coordinates container creation and lifecycle.

The execution adapter mounts only the workspace resources required by the execution.

Mounts must use restrictive access settings.

An execution that only needs to inspect files should not automatically receive write access.

The effective mount permissions must be consistent with the authorized execution operation.

### 8.3 Network and host isolation

WorkspaceManager does not configure Docker networking or host-level security policies directly.

Those responsibilities belong to the execution infrastructure.

However, workspace isolation requirements must be compatible with the platform's security configuration, including:

- Least privilege.
- Restricted network access.
- Controlled filesystem mounts.
- No unnecessary host access.
- No direct access to platform secrets.
- Controlled environment variables.

### 8.4 Cross-workspace isolation

A workspace must not expose another workspace's storage.

Shared dependencies or caches may be introduced later through explicit, controlled infrastructure mechanisms.

The MVP does not permit implicit shared writable directories between unrelated workspaces.

## 9. Workspace Concurrency and Conflict Management

The MVP uses exclusive execution ownership.

Only one technical execution may hold a workspace for modification at a time.

WorkspaceManager must reject or defer a conflicting preparation request.

It must not silently permit concurrent writers.

The existence of different tasks does not guarantee that their outputs can be integrated without conflict.

Conflict detection and integration of generated content remain responsibilities of the appropriate application and artifact services.

Future support for parallel work may introduce:

- Independent workspaces based on the same source revision.
- Explicit integration requests.
- Conflict detection.
- Controlled merging or reconciliation.

These capabilities are outside the initial MVP.

## 10. Persistence Architecture

WorkspaceManager owns persistence of workspace metadata and lifecycle information.

The MVP uses SQLite.

The persistence model must preserve:

- Workspace identity.
- Project and task associations.
- Workspace purpose.
- Lifecycle state.
- Storage reference.
- Source revision reference, when applicable.
- Execution association.
- Creation and update timestamps.
- Retention information.
- Operation identifiers.
- Correlation information.
- Relevant configuration references.

Physical workspace content remains in managed filesystem storage.

SQLite metadata and filesystem state must be reconciled after interrupted operations.

### 10.1 Transactional consistency

Workspace operations that modify persistent state and publish domain events must use the platform's existing Transactional Outbox mechanism.

WorkspaceManager must not introduce a separate event infrastructure.

### 10.2 Idempotency

Creation, preparation, finalization, and cleanup operations must have well-defined idempotency semantics.

Repeated equivalent requests must not create duplicate logical workspaces or apply destructive effects more than once.

Reusing an idempotency identity with materially different request content must produce a controlled conflict.

The exact idempotency contracts will be defined in the interface specification.

### 10.3 Historical traceability

Relevant workspace lifecycle changes must be traceable.

Historical operation records must not be silently rewritten to make an uncertain operation appear successful.

The current workspace snapshot and its operation history must remain distinguishable.

## 11. Events and Observability

WorkspaceManager uses the platform's existing EventPublisher, Event Log, and Transactional Outbox infrastructure.

The following event types are proposed:

- `WORKSPACE_CREATED`
- `WORKSPACE_CREATION_FAILED`
- `WORKSPACE_PREPARATION_STARTED`
- `WORKSPACE_PREPARED`
- `WORKSPACE_EXECUTION_FINALIZED`
- `WORKSPACE_CLEANUP_REQUESTED`
- `WORKSPACE_CLEANED`
- `WORKSPACE_CLEANUP_FAILED`
- `WORKSPACE_STATE_UNKNOWN`
- `WORKSPACE_RECOVERY_REQUIRED`
- `WORKSPACE_RECOVERY_COMPLETED`
- `WORKSPACE_RETENTION_CHANGED`

Event payloads must contain stable identifiers and relevant version or operation references.

Events must not expose secrets, unrestricted filesystem paths, or sensitive environment configuration.

### 11.1 Diagnostics

Structured diagnostics should include, where applicable:

- `workspace_id`
- `project_id`
- `task_id`
- `execution_id`
- `correlation_id`
- `causation_id`
- `operation_id`
- Workspace lifecycle state.
- Relevant error code.
- Relevant storage adapter reference.

The MVP uses structured logs and local metrics.

Useful metrics include:

- Number of workspaces by lifecycle state.
- Workspace creation failures.
- Workspace preparation failures.
- Active workspace count.
- Cleanup failures.
- Abandoned workspace count.
- Workspace storage usage.
- Recovery outcomes.
- Average workspace lifetime.

External monitoring infrastructure is not required initially.

## 12. Error Handling

WorkspaceManager must use the platform's established `PlatformError` contract.

It must not introduce an unrelated error hierarchy.

Representative WorkspaceManager-specific error conditions include:

| Error code | Description |
|---|---|
| `WORKSPACE_NOT_FOUND` | Requested workspace does not exist |
| `WORKSPACE_ALREADY_EXISTS` | Workspace identity conflicts with an existing workspace |
| `WORKSPACE_REQUEST_INVALID` | Workspace request is structurally invalid |
| `WORKSPACE_PROJECT_MISMATCH` | Workspace does not belong to the expected project |
| `WORKSPACE_TASK_MISMATCH` | Workspace does not belong to the expected task |
| `WORKSPACE_NOT_READY` | Workspace is not available for use |
| `WORKSPACE_ALREADY_IN_USE` | Another execution currently owns the workspace |
| `WORKSPACE_EXECUTION_MISMATCH` | Execution does not match the recorded workspace association |
| `WORKSPACE_SOURCE_UNAVAILABLE` | Required source material cannot be obtained |
| `WORKSPACE_STORAGE_ERROR` | Physical storage operation failed |
| `WORKSPACE_ISOLATION_VIOLATION` | Requested operation violates workspace isolation |
| `WORKSPACE_CLEANUP_NOT_SAFE` | Cleanup preconditions are not satisfied |
| `WORKSPACE_RETENTION_REQUIRED` | Workspace must be preserved |
| `WORKSPACE_STATE_UNKNOWN` | Actual workspace state cannot be established |
| `WORKSPACE_RECOVERY_REQUIRED` | Workspace requires reconciliation |
| `WORKSPACE_CONCURRENCY_CONFLICT` | Conflicting workspace operation detected |
| `WORKSPACE_IDEMPOTENCY_CONFLICT` | Idempotency identity was reused with different content |

Errors must contain sufficient diagnostic information without exposing secrets, credentials, or unrestricted filesystem information.

The final error catalogue must remain compatible with the platform error specification.

## 13. Recovery and Reconciliation

WorkspaceManager must recover workspace state after unexpected shutdowns.

Recovery considers both persistent metadata and physical storage.

The recovery process must identify:

- Workspaces left in creation or cleanup operations.
- Workspaces marked `IN_USE` after platform interruption.
- Workspaces with missing physical storage.
- Physical workspace directories without corresponding metadata.
- Workspaces associated with executions whose outcomes are uncertain.
- Workspaces with inconsistent ownership or source references.

### 13.1 Recovery rules

1. A workspace associated with an execution that may still be running must not be reused or deleted.
2. An uncertain execution outcome must remain uncertain until ExecutionController or infrastructure reconciliation provides sufficient evidence.
3. A missing directory does not automatically prove that cleanup completed successfully.
4. An existing directory does not prove that workspace metadata is valid.
5. Recovery must not silently reassign workspace ownership.
6. Recovery must be idempotent and traceable.
7. Destructive reconciliation requires verified ownership and safe physical boundaries.

### 13.2 Coordination with ExecutionController

ExecutionController remains responsible for determining the technical execution outcome.

WorkspaceManager consumes the relevant execution information to determine whether workspace use can be finalized or whether the workspace must remain unavailable.

WorkspaceManager must not independently infer process termination from the absence of a running container record unless the infrastructure contract establishes that this evidence is reliable.

### 13.3 Orphaned physical storage

Physical directories without corresponding workspace metadata require controlled reconciliation.

They must not be deleted automatically merely because no metadata record was found.

The recovery process must establish ownership and determine whether the directory contains data requiring preservation.

## 14. Security and Trust Boundaries

WorkspaceManager is part of the platform's filesystem security boundary.

The implementation must validate all identifiers and physical storage references.

Security requirements include:

- Restrictive filesystem permissions.
- Dedicated workspace storage boundaries.
- Path traversal protection.
- Safe symbolic-link handling.
- Controlled directory creation and deletion.
- No unrestricted host filesystem access.
- No implicit cross-project access.
- No implicit cross-workspace access.
- No exposure of platform secrets.
- Controlled access to workspace content.
- Traceable lifecycle operations.

Agents must not receive unrestricted filesystem paths or direct authority to create, delete, or reassign managed workspaces.

A `workspace_id` is an identifier, not an authorization token.

WorkspaceManager must not independently authorize operations that belong to Orchestrator.

## 15. Configuration

WorkspaceManager uses the platform's existing configuration mechanisms.

Potential configuration categories include:

- Workspace storage root.
- Default workspace retention policy.
- Maximum workspace size, where configured.
- Workspace initialization behavior.
- Filesystem permissions.
- Cleanup scheduling policy.
- Supported workspace types.
- Storage adapter configuration.

Configuration changes must follow the established platform configuration lifecycle.

A configuration change must not silently invalidate active workspace associations.

The exact configuration schema and default values will be established during implementation specification.

## 16. MVP Scope

The initial implementation must support:

1. Stable workspace identity.
2. Project association.
3. Task association where applicable.
4. Local filesystem-backed workspace storage.
5. Explicit workspace creation.
6. Controlled source initialization.
7. Workspace preparation for execution.
8. Exclusive execution ownership.
9. Workspace finalization.
10. Controlled retention.
11. Safe cleanup.
12. Persistent workspace metadata in SQLite.
13. Idempotent lifecycle operations.
14. Recovery after platform interruption.
15. Filesystem isolation and path validation.
16. Integration with ExecutionController.
17. Controlled integration with ArtifactRepository.
18. Integration with GitService through the appropriate abstraction.
19. Structured diagnostics and events.

### 16.1 MVP exclusions

The MVP does not require:

- Distributed workspace storage.
- Remote workspace execution.
- Kubernetes volumes.
- Shared writable workspaces.
- Concurrent writers in the same workspace.
- Automatic conflict resolution.
- Automatic artifact integration.
- Automatic Git commits or merges.
- Advanced snapshot and branching infrastructure.
- Cloud storage.
- Dynamic workspace provisioning across hosts.
- Automatic deletion based only on age.
- A general-purpose file synchronization service.

## 17. Related Documents

- `docs/03-architecture/components.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/03-architecture/resource-manager-design.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/03-architecture/artifact-repository-design.md`
- `docs/04-specifications/artifact-repository-interface.md`
- GitService design and interface documents.
- Platform error contracts.
- Platform configuration contracts.
- Event Log and Transactional Outbox specifications.

## 18. Open Design Decisions

The following details must be finalized during interface and implementation specification:

1. Exact workspace identity and data structures.
2. Exact relationship between task workspaces and other workspace purposes.
3. Whether workspace creation is synchronous or may be asynchronous.
4. Exact lifecycle states and allowed transitions.
5. Exact preparation and finalization request/result contracts.
6. Exact execution ownership and concurrency-control mechanism.
7. Exact source initialization contract with GitService.
8. Exact representation of source revisions.
9. Exact workspace storage reference abstraction.
10. Exact retention policy and explicit retention controls.
11. Exact cleanup authorization and safety evidence.
12. Exact workspace storage accounting and ResourceManager integration.
13. Exact idempotency fingerprint and operation identity.
14. Exact recovery protocol with ExecutionController.
15. Exact treatment of physical directories without metadata.
16. Exact handling of metadata whose physical storage is missing.
17. Exact filesystem isolation and symbolic-link policy.
18. Exact event payload schemas.
19. Exact configuration schema and default values.
20. Exact workspace size and storage limits, if applicable.

These decisions must preserve the architectural responsibility boundaries established in this document.

## 19. Final Architectural Principle

WorkspaceManager is the single authority for workspace identity, lifecycle, isolation, and cleanup.

ExecutionController controls technical execution and coordinates workspace use.

ResourceManager owns global resource budgets and reservations.

ArtifactRepository owns persisted artifact identity and version history.

GitService owns Git operations.

Orchestrator retains central authorization and coordination authority.

The architecture must ensure that temporary working material remains isolated, traceable, recoverable, and distinct from shared project resources and persisted artifacts.