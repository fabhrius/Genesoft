# ArtifactRepository — Architectural Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/artifact-repository-design.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal

---

## 1. Purpose

This document defines the architectural design of `ArtifactRepository`, the platform component responsible for managing software-development artifacts and their versions.

Artifacts are produced, modified, consulted, reviewed and referenced throughout a project lifecycle.

The platform must preserve their identity, content, version history and relationships with the projects and operations that use them.

`ArtifactRepository` provides the authoritative management boundary for these resources.

Its design must ensure that:

1. Every artifact has a stable identity.
2. Every persisted artifact version identifies immutable content.
3. New content creates a new version rather than silently overwriting an existing version.
4. Artifact references can be resolved and validated by other components.
5. Historical versions remain available while required by platform operations and references.
6. Artifact ownership and project association are explicit.
7. Concurrent modifications cannot silently overwrite one another.
8. Artifact operations are traceable and recoverable.
9. Storage infrastructure remains independent of application contracts.
10. Artifact management does not duplicate responsibilities assigned to GitService, WorkspaceManager or other platform components.

The initial implementation targets a local platform using SQLite and filesystem-based content storage.

The architecture must permit alternative storage implementations without changing the public application contract.

## 2. Architectural Position

`ArtifactRepository` is an application-level platform component with responsibility for artifact identity, content, versions and references.

It is used by other platform components and by authorized operations coordinated through the Orchestrator.

It is not simply a directory containing generated files. It provides a controlled, versioned and traceable artifact-management boundary.

### 2.1. Architectural relationships

The principal relationships are:

| Component | Relationship |
|---|---|
| ProjectService | Provides authoritative project identity and administrative information |
| ApprovalService | Validates artifact identity and exact version references |
| WorkflowService | May use artifact availability when evaluating lifecycle conditions |
| WorkflowCoordinator | Coordinates operations involving artifacts and their availability |
| TaskService | Maintains task information and references to generated artifacts |
| AgentManager | Validates agent outputs and artifact references |
| ExecutionController | Coordinates technical execution that may produce artifact outputs |
| WorkspaceManager | Provides isolated workspaces in which artifacts may be produced or modified |
| GitService | Manages Git repositories and source-control operations |
| Orchestrator | Retains central authorization and coordination authority |
| EventPublisher | Publishes artifact-related events through existing event infrastructure |

These relationships do not imply that every component must depend directly on every other component.

Dependencies must be introduced only where an explicit operation requires them.

### 2.2. Architectural principles

The design follows these principles:

1. **Single ownership:** ArtifactRepository is the authoritative owner of persisted artifact identity, content and version history.
2. **Immutable versions:** Persisted artifact versions are never silently overwritten.
3. **Explicit references:** Consumers identify artifacts and versions through stable references.
4. **Separation of concerns:** ArtifactRepository does not become a Git manager, workspace manager or workflow engine.
5. **Dependency inversion:** Application logic depends on contracts rather than concrete storage implementations.
6. **Optimistic concurrency:** Operations that modify artifact metadata or establish new versions must detect concurrent changes.
7. **Traceability:** Relevant operations preserve their identity, origin and causal relationships.
8. **Controlled access:** Artifact operations must respect authorization established through the platform's established execution path.
9. **Recoverability:** Interrupted operations must be distinguishable from confirmed successful or failed operations.
10. **No implicit approval:** The existence of an artifact or version does not imply technical validation or human approval.

## 3. Responsibilities

### 3.1. Primary responsibilities

ArtifactRepository is responsible for:

- Creating artifact identities.
- Associating artifacts with projects.
- Maintaining artifact metadata.
- Persisting artifact contents.
- Creating immutable artifact versions.
- Retrieving artifact metadata and version information.
- Retrieving the content of an exact artifact version.
- Validating artifact and version references.
- Preserving relationships between successive versions.
- Maintaining version history.
- Supporting controlled artifact updates.
- Detecting conflicting modifications.
- Supporting artifact availability checks.
- Maintaining artifact provenance and relevant metadata.
- Preserving references used by other platform components.
- Publishing artifact-related events through the existing event infrastructure.
- Supporting recovery of interrupted artifact operations.
- Providing controlled retrieval of artifact content.

### 3.2. Secondary responsibilities

Where necessary, ArtifactRepository may also:

- Calculate and verify content digests.
- Validate artifact metadata and declared artifact types.
- Associate artifacts with task, execution or agent-result references.
- Record the origin of an artifact version.
- Maintain relationships between artifacts.
- Provide queries for project artifacts.
- Support controlled retirement or archival policies in future versions.

These responsibilities must not introduce unnecessary dependencies on unrelated platform components.

### 3.3. Non-responsibilities

ArtifactRepository must not:

- Manage project lifecycle phases or operational status.
- Create or assign tasks.
- Invoke agents.
- Communicate directly with LLM providers.
- Execute tools.
- Authorize agent operations independently of the Orchestrator.
- Manage human approval requests or decisions.
- Determine whether an artifact is technically correct.
- Decide whether an artifact is approved for delivery.
- Manage Git branches, commits, merges or repository synchronization.
- Replace GitService.
- Manage execution processes or containers.
- Allocate execution resources.
- Manage workspace isolation.
- Implement project workflow progression.
- Decide whether an artifact should be integrated into a shared project.
- Automatically publish an artifact because an agent produced it.
- Automatically delete historical versions because newer versions exist.

## 4. Artifact Domain Model

### 4.1. Artifact

An artifact represents a logical resource produced or maintained during software development.

Examples include:

- Requirements documents.
- Architecture documents.
- Design specifications.
- Source-code files.
- Test files.
- Test reports.
- Configuration files.
- Build outputs.
- Execution reports.
- Technical documentation.
- Other structured deliverables.

An artifact has a stable identity independent of its individual versions.

Conceptually, an artifact contains:

| Attribute | Description |
|---|---|
| `artifact_id` | Stable artifact identifier |
| `project_id` | Project to which the artifact belongs |
| `artifact_type` | Recognized artifact category |
| `name` | Human-readable artifact name |
| `description` | Optional description |
| `created_at` | Creation timestamp |
| `updated_at` | Last metadata modification timestamp |
| `current_version` | Identifier of the current version, when available |
| `version` | Metadata concurrency version |

This is a conceptual model. Exact Python structures and validation rules belong to the interface specification.

### 4.2. Artifact identity

Every artifact must have a unique, stable identifier.

The identifier must:

- Be independent of its filesystem location.
- Remain stable across artifact versions.
- Be unique within the platform.
- Never be reassigned to another artifact.
- Be usable by other platform components as a reference.

The physical storage location must not become the artifact's public identity.

Changing storage implementation or location must not invalidate existing artifact references.

### 4.3. Artifact type

Each artifact has a recognized type.

The initial implementation should use an explicit catalogue of artifact types rather than allowing arbitrary unvalidated type values.

Examples:

- `DOCUMENT`
- `SOURCE_CODE`
- `TEST`
- `CONFIGURATION`
- `REPORT`
- `BUILD_OUTPUT`
- `OTHER`

The final catalogue and its extensibility rules will be defined in the interface specification.

Artifact type describes the nature of the resource. It does not establish its approval status or lifecycle.

### 4.4. ArtifactVersion

An artifact version represents a specific, immutable revision of an artifact's content.

Conceptually, it contains:

| Attribute | Description |
|---|---|
| `artifact_id` | Parent artifact identifier |
| `artifact_version` | Stable version identifier |
| `version_number` | Sequential version number within the artifact |
| `content_reference` | Internal reference to stored content |
| `content_digest` | Digest used to verify content integrity |
| `content_size` | Stored content size |
| `created_at` | Version creation timestamp |
| `created_by` | Originating agent or platform component |
| `source_reference` | Optional reference to the source of the modification |
| `metadata` | Version-specific descriptive information |

The exact representation will be established in the interface specification.

### 4.5. Artifact version identity

An artifact version must be uniquely identified by the combination of:

- `artifact_id`
- `artifact_version`

The version identifier is opaque to consumers.

Consumers must not assume that the identifier is a filesystem path or that it follows a particular textual numbering convention.

The platform may additionally maintain a sequential version number for ordering and presentation.

For example:

| Artifact | Version identifier | Version number |
|---|---|---:|
| Architecture document | `av-001` | 1 |
| Architecture document | `av-002` | 2 |
| Architecture document | `av-003` | 3 |

The example identifiers are illustrative, not mandatory implementation values.

### 4.6. Immutable content

Once a version has been persisted successfully, its content must not be modified.

A modification creates another version associated with the same artifact identity.

For example:

- Artifact `A` has version `1`.
- A new modification produces version `2`.
- Version `1` remains unchanged.
- Version `2` becomes the current version according to the applicable update operation.

This rule is essential for approval, traceability, reproducibility and historical recovery.

Metadata associated with an artifact may change independently, but version-specific content and its identifying information must remain immutable.

## 5. Artifact Lifecycle

### 5.1. Creation

Artifact creation establishes a new logical artifact identity.

The operation must:

1. Validate the project reference.
2. Validate the artifact metadata.
3. Validate the declared artifact type.
4. Establish a unique artifact identifier.
5. Persist the artifact record.
6. Establish an initial version when initial content is supplied.
7. Publish the appropriate event after successful persistence.

The design must distinguish between creating an artifact identity and creating its first content version.

A newly registered artifact may initially have no version if the operation explicitly supports metadata-only registration.

However, an artifact without a persisted version cannot be treated as having retrievable content.

### 5.2. Version creation

A new version is created when new content is accepted for an existing artifact.

The operation must:

1. Identify the existing artifact.
2. Verify project ownership.
3. Validate the expected current version or applicable concurrency information.
4. Validate the content and metadata.
5. Persist the new content.
6. Calculate or verify its content digest.
7. Establish a new immutable version record.
8. Update the artifact's current-version reference.
9. Record the operation outcome.
10. Publish the corresponding event through the existing event infrastructure.

The operation must not overwrite the content of an existing version.

### 5.3. Current version

The current version represents the version most recently established as current through an accepted artifact update.

It is a convenience reference for consumers that explicitly request the latest version.

Operations requiring historical accuracy must identify an exact version.

For example, ApprovalService must never rely on a moving current-version reference when creating an approval request.

It must validate and retain the exact version submitted for review.

### 5.4. Historical versions

Previous versions must remain identifiable and retrievable while required by:

- Approval requests and decisions.
- Task results.
- Execution results.
- Agent outputs.
- Workflow history.
- Project delivery records.
- Other explicit platform references.

The MVP must not automatically delete historical versions.

A future retention and archival policy may be introduced, but it must preserve all active references and historical records required for auditability.

### 5.5. Version immutability and approval

ArtifactRepository must not maintain approval state.

ApprovalService owns approval requests and decisions.

ArtifactRepository provides the authoritative artifact version information required to validate those requests.

An approval associated with version `3` remains associated with version `3`, even after version `4` is created.

The new version does not inherit the previous approval.

## 6. Artifact Content Management

### 6.1. Logical content versus physical storage

ArtifactRepository must separate logical artifact identity from physical content storage.

The application layer works with artifact identifiers, version identifiers and content references.

The storage implementation determines how content is physically persisted.

This separation permits the platform to change storage mechanisms without changing artifact references used by other components.

### 6.2. Initial storage strategy

The MVP will use:

- SQLite for artifact metadata and version records.
- Filesystem storage for artifact content.
- Stable internal storage references.
- Content digests for integrity verification.

SQLite must not store large artifact contents as ordinary metadata records unless a specific implementation requirement justifies it.

The physical storage layout must be controlled by the platform.

It must not depend on arbitrary paths supplied by agents or external requests.

### 6.3. Content integrity

The implementation must calculate or verify a digest for persisted content.

A digest allows the platform to detect:

- Unexpected content changes.
- Storage corruption.
- Incorrect retrieval.
- Inconsistencies between version metadata and stored content.

The digest is an integrity mechanism. It does not replace authorization or prove that content is trustworthy.

The selected digest algorithm must be documented and versioned where algorithm changes affect stored metadata.

### 6.4. Content retrieval

Consumers must retrieve content by specifying an artifact and an exact version.

The retrieval operation must:

1. Validate the artifact identity.
2. Validate that the requested version belongs to the artifact.
3. Locate the corresponding stored content.
4. Verify availability.
5. Verify integrity according to the applicable policy.
6. Return content through the defined interface.

A request for a nonexistent version must return a controlled error.

The implementation must never silently return the current version when the requested historical version is unavailable.

### 6.5. Content size and limits

ArtifactRepository must enforce configurable content-size limits.

The limits must be validated before accepting content into persistent storage.

The implementation must avoid loading unnecessarily large content entirely into memory.

Streaming or chunked storage may be introduced where appropriate.

The MVP must define practical limits suitable for the local development environment.

## 7. Artifact Origin and Provenance

### 7.1. Origin information

Artifact versions should preserve information about their origin.

Depending on the operation, this may include:

- Project identifier.
- Task identifier.
- Agent identifier.
- Execution identifier.
- Source artifact and version.
- Originating platform operation.
- Correlation identifier.
- Creation timestamp.

The exact fields depend on the operation and the available trusted execution context.

ArtifactRepository must not invent provenance information when it is unavailable.

### 7.2. Trust boundaries

Artifact provenance must be based on trusted platform context.

An agent may propose artifact metadata and identify its output.

However, the platform must validate the agent identity and its relationship with the task or execution through the established authorization path.

ArtifactRepository must not treat arbitrary metadata supplied by an agent as proof of authorization.

### 7.3. Artifact references

ArtifactRepository must provide stable references compatible with the existing `ArtifactReference` contract defined in `agent-contracts.md`.

That contract identifies:

- `artifact_id`
- `artifact_type`
- `version`

A reference identifies a particular artifact version.

It does not grant additional permissions.

It also does not imply:

- Approval.
- Technical validation.
- Integration into a shared project.
- Successful delivery.
- Authorization to modify the artifact.

### 7.4. Relationships between artifacts

Artifacts may be related.

Examples include:

- A test report associated with a source-code version.
- A build output associated with a source-code version.
- An implementation artifact associated with an architecture document.
- A revised document associated with an earlier document.

The MVP may preserve explicit references between artifacts where they are required for traceability.

It must not introduce a general-purpose dependency graph unless a concrete use case requires it.

## 8. Relationship with GitService

### 8.1. Different responsibilities

GitService and ArtifactRepository solve related but different problems.

| Concern | Owner |
|---|---|
| Logical artifact identity | ArtifactRepository |
| Artifact metadata | ArtifactRepository |
| Immutable artifact versions | ArtifactRepository |
| Artifact content retrieval | ArtifactRepository |
| Artifact content integrity | ArtifactRepository |
| Git repository identity and configuration | GitService |
| Git commits and branches | GitService |
| Git merge and synchronization operations | GitService |
| Git repository status | GitService |

An artifact may have a relationship with a Git repository or a specific commit.

That relationship does not transfer Git operations to ArtifactRepository.

### 8.2. Source-code artifacts

Source-code files may be represented as artifacts when they need to be referenced, retrieved or reviewed independently.

However, Git remains the authoritative source-control mechanism for repository history and branch operations.

ArtifactRepository must not create a competing Git history.

### 8.3. Git references

Where a relationship with Git is required, artifact metadata may preserve references such as:

- Repository identifier.
- Commit identifier.
- Branch or integration reference where appropriate.
- Relevant file or path information.

These values are references, not instructions to execute Git operations.

The exact contract must be aligned with GitService when its interface is finalized.

## 9. Relationship with WorkspaceManager

WorkspaceManager provides isolated workspaces for agents and executions.

ArtifactRepository manages persisted artifact identities and versions.

These responsibilities must remain separate.

### 9.1. Workspace output

An agent may produce content in an isolated workspace.

The content is not automatically a persisted shared artifact merely because it exists in that workspace.

A controlled integration operation must establish whether the output should become:

- A new artifact.
- A new version of an existing artifact.
- A temporary result that is not persisted as a shared artifact.
- A rejected or discarded result.

### 9.2. Integration boundary

ArtifactRepository must not independently inspect arbitrary workspace directories and register their contents.

The operation that transfers workspace output into persistent artifact storage must receive explicit references and authorization through the established application path.

### 9.3. Isolation

Workspace-specific temporary content must not be confused with persisted shared artifact versions.

References must distinguish temporary workspace outputs from integrated artifact versions.

The existing `ArtifactReference` contract already recognizes that an artifact may originate in an isolated task workspace and that its integrated shared version is a separate concern.

The implementation must preserve this distinction.

## 10. Internal Architecture

The internal architecture separates application operations, domain validation, persistence and physical content storage.

The following components are proposed.

### 10.1. ArtifactApplicationService

Responsible for coordinating public artifact operations.

Responsibilities:

- Validate incoming requests.
- Coordinate artifact creation.
- Coordinate version creation.
- Retrieve artifact information.
- Retrieve exact artifact versions.
- Coordinate metadata updates.
- Coordinate persistence.
- Translate internal outcomes into public operation results.
- Coordinate event publication.
- Support operation recovery.

It must not implement Git operations or workflow business rules.

### 10.2. ArtifactValidator

Responsible for validating artifact data and operation prerequisites.

Responsibilities:

- Validate artifact identifiers.
- Validate project references.
- Validate artifact types.
- Validate artifact metadata.
- Validate content constraints.
- Validate version references.
- Validate permitted metadata changes.
- Detect invalid or inconsistent requests.

Authorization remains the responsibility of the established Orchestrator path.

### 10.3. ArtifactVersionManager

Responsible for artifact version creation and version-related consistency.

Responsibilities:

- Validate the target artifact.
- Validate the expected current version.
- Establish new version identifiers.
- Preserve relationships between versions.
- Prevent version overwrites.
- Update the current-version reference.
- Coordinate immutable version persistence.
- Ensure that concurrent updates are handled correctly.

It must not modify previously persisted version content.

### 10.4. ArtifactContentManager

Responsible for physical content operations.

Responsibilities:

- Persist artifact content.
- Retrieve artifact content.
- Calculate content digests.
- Verify content integrity.
- Enforce content-size constraints.
- Manage internal content references.
- Detect missing or corrupted content.
- Support cleanup of incomplete temporary storage operations.

It must not make business decisions about artifact approval or workflow progression.

### 10.5. ArtifactRepository

The internal persistence boundary for artifact metadata and version records.

Responsibilities:

- Create artifact records.
- Retrieve artifact records.
- List artifacts according to supported queries.
- Retrieve exact version records.
- Persist new version records.
- Apply conditional metadata updates.
- Update current-version references consistently.
- Preserve artifact history.

The persistence interface must not expose SQLite-specific concepts.

### 10.6. ArtifactOperationRepository

Responsible for tracking operations that require idempotency or recovery.

It may persist:

- Operation identifier.
- Operation type.
- Request fingerprint.
- Idempotency key.
- Operation status.
- Target artifact.
- Result reference.
- Error information.
- Creation and completion timestamps.

The exact operation model will be defined in the interface specification.

### 10.7. ArtifactHistoryRepository

Responsible for preserving relevant artifact history.

History may include:

- Artifact creation.
- Version creation.
- Metadata changes.
- Content-integrity failures.
- Relevant archival or lifecycle events introduced in future versions.

The implementation may use a dedicated repository or a compatible persistence model within the artifact persistence boundary.

A separate database is not required.

### 10.8. Architectural diagram

```mermaid
flowchart TD
    OR[Orchestrator]
    AR[ArtifactRepository Component]

    OR --> AR

    AR --> AAS[ArtifactApplicationService]
    AAS --> AV[ArtifactValidator]
    AAS --> VM[ArtifactVersionManager]
    AAS --> CM[ArtifactContentManager]

    AAS --> RP[Artifact Persistence Interface]
    AAS --> OP[ArtifactOperationRepository]
    AAS --> HP[ArtifactHistoryRepository]

    RP --> DB[(SQLite)]
    OP --> DB
    HP --> DB

    CM --> FS[(Content Storage)]

    AAS --> EP[EventPublisher]
    EP --> EL[Existing Event Log and Outbox]

    PS[ProjectService] -. project validation .-> AAS
    AP[ApprovalService] -. exact version queries .-> AR
    WS[WorkflowService] -. artifact information .-> AR
    WM[WorkspaceManager] -. controlled output references .-> AAS
    GS[GitService] -. optional Git references .-> AAS
```

The diagram represents logical dependencies, not mandatory direct class references.

Public operations must remain available through the defined application interface.

## 11. Persistence Architecture

### 11.1. Metadata persistence

Artifact metadata and version information will initially be stored in SQLite.

The persistence model must preserve:

- Artifact identity.
- Project ownership.
- Artifact type.
- Artifact metadata.
- Version identity.
- Version sequence.
- Content reference.
- Content digest.
- Version provenance.
- Creation timestamps.
- Current-version reference.
- Concurrency version.

The schema must enforce appropriate uniqueness and referential-integrity constraints.

### 11.2. Content persistence

Artifact contents will initially be stored in the platform-controlled filesystem storage area.

Content storage must be independent of the metadata schema.

The metadata database must contain stable references to stored content, not arbitrary paths supplied by agents.

### 11.3. Atomicity across metadata and content

SQLite transactions cannot automatically guarantee atomicity with independent filesystem operations.

The implementation must therefore define a controlled persistence sequence.

A proposed sequence is:

1. Validate the request.
2. Create an operation record.
3. Write content to a temporary controlled location.
4. Verify the written content and calculate its digest.
5. Move or publish the content into its final immutable storage location.
6. Persist the version metadata and current-version reference in a SQLite transaction.
7. Persist the corresponding event through the existing Transactional Outbox.
8. Mark the operation as completed.
9. Clean up temporary resources.

The implementation must account for failures between these steps.

It must not report successful artifact creation merely because content was written to disk.

It must also not silently leave an artifact version pointing to missing or unverified content.

The detailed recovery algorithm belongs to the implementation design and interface-level operational semantics.

### 11.4. Incomplete operations

An interrupted operation may leave:

- Temporary content without a persisted version.
- Final content without a corresponding metadata record.
- An operation record whose outcome is unknown.
- A persisted version whose operation completion was not recorded.

These cases must be detectable.

Recovery must reconcile metadata, content and operation records before deciding whether the operation succeeded, failed or requires intervention.

Automatic deletion of potentially referenced content is not permitted.

## 12. Concurrency Control

### 12.1. Artifact metadata concurrency

Artifact metadata updates must use optimistic concurrency.

A modifying request must identify the expected persisted metadata version.

If the expected version differs from the current version, the update must be rejected with an explicit version-conflict outcome.

### 12.2. Artifact content concurrency

Creation of a new artifact version must protect the current-version relationship.

Two concurrent requests must not silently establish conflicting versions based on the same outdated state.

The implementation must use an atomic conditional update or an equivalent mechanism.

### 12.3. Repository semantics

Repository update operations should distinguish:

- `UPDATED`
- `UNCHANGED`
- `NOT_FOUND`
- `VERSION_MISMATCH`

`UNCHANGED` indicates that the requested state already exists and no effective modification was necessary.

It must not increment the persisted version or generate an unnecessary state-change event.

`NOT_FOUND` and `VERSION_MISMATCH` must not modify persisted state.

The exact enum and repository method signatures will be established in the interface specification.

### 12.4. Concurrent version creation

When two operations attempt to create a new version concurrently:

1. Both may initially observe the same current version.
2. Only one may successfully establish its new version against that expected state.
3. The other must receive a controlled concurrency outcome.
4. The rejected operation must not overwrite or silently supersede the successful version.
5. A subsequent retry must use a newly validated state and an explicit operation policy.

An outcome that cannot be determined must be represented as unknown and reconciled before retrying.

## 13. Idempotency and Recovery

### 13.1. Idempotent operations

Operations that create artifacts or versions must support idempotency where duplicate execution could create unintended resources.

Relevant operations include:

- Artifact creation.
- Artifact version creation.
- Metadata updates where the request may be retried after an uncertain result.

The request metadata must contain an appropriate idempotency identity.

The exact public contract will be defined in the interface specification.

### 13.2. Idempotency rules

The implementation must ensure that:

1. Repeated requests with the same idempotency identity and equivalent content do not create duplicate artifacts or versions.
2. Reuse of an idempotency identity with incompatible request content is rejected.
3. The original operation outcome can be retrieved or reconciled.
4. A retry does not create a second version when the first operation already succeeded.
5. A different legitimate operation can create a new version even if its content happens to be identical, unless an explicit deduplication policy says otherwise.

Content deduplication at the storage layer must not be confused with business-operation idempotency.

### 13.3. Unknown outcomes

An operation may reach an unknown outcome when the platform cannot determine whether persistence completed.

For example, the process may stop after publishing content but before confirming the database transaction result.

The platform must not blindly repeat the operation.

It must inspect:

- The operation record.
- Artifact metadata.
- Version records.
- Content references.
- Content integrity.
- Relevant persisted events.

Recovery must determine whether the original operation succeeded, failed or requires intervention.

### 13.4. Recovery boundaries

ArtifactRepository may coordinate recovery of its own operations.

It must not attempt to recover unrelated task, workflow, approval or execution state.

Cross-component recovery remains coordinated by the appropriate platform components and Orchestrator.

## 14. Events and Integration

### 14.1. Event infrastructure

ArtifactRepository must use the existing EventPublisher, Event Log and Transactional Outbox infrastructure.

It must not introduce a separate event system.

Events must be published only after the corresponding state change has been successfully persisted.

### 14.2. Proposed domain events

The following events are proposed:

| Event | Meaning |
|---|---|
| `ARTIFACT_CREATED` | A new artifact identity was persisted |
| `ARTIFACT_UPDATED` | Artifact metadata was effectively modified |
| `ARTIFACT_VERSION_CREATED` | A new immutable artifact version was persisted |
| `ARTIFACT_ARCHIVED` | An artifact was archived, if archival is supported |
| `ARTIFACT_CONTENT_INTEGRITY_FAILED` | Stored content failed integrity verification |

The MVP should prioritize the first three events.

The integrity-failure event may be introduced if its operational handling is defined.

Archival is not a required MVP capability.

### 14.3. Event contents

Events should include sufficient information to identify:

- Event identifier.
- Project identifier.
- Artifact identifier.
- Artifact version where applicable.
- Operation identifier.
- Correlation identifier.
- Causation identifier.
- Event timestamp.
- Origin reference where available.

Events must not include complete artifact contents.

Sensitive metadata must not be published unnecessarily.

### 14.4. Event consumers

Relevant consumers may include:

- WorkflowCoordinator.
- ApprovalService integration workflows.
- Task-related coordination.
- Project-level reporting.
- Observability and audit mechanisms.

Consumers must use the event as a notification that a state change occurred.

They must consult the authoritative component when they require current artifact information.

Event delivery may be repeated. Consumers must therefore implement the idempotency rules established for the existing Event Log infrastructure.

## 15. Integration with Other Components

### 15.1. ProjectService

ProjectService owns project identity and administrative information.

ArtifactRepository owns artifact identities and contents.

ArtifactRepository must validate that a project exists before establishing a project-owned artifact.

ProjectService may maintain an artifact collection reference, but must not duplicate artifact contents or version histories.

### 15.2. ApprovalService

ApprovalService requires an authoritative way to verify:

- Artifact existence.
- Project ownership.
- Exact version existence.
- Version availability for review.

ArtifactRepository must provide these facts through a stable read contract.

The existing conceptual `ArtifactVersionReader` in `approval-service-interface.md` must be aligned with the definitive ArtifactRepository interface.

ApprovalService stores references, not artifact content.

ArtifactRepository does not decide whether an approval request is necessary or whether an artifact has been approved.

### 15.3. TaskService

TaskService may preserve references to artifacts produced or used by a task.

It remains responsible for task state and lifecycle.

ArtifactRepository does not mark tasks as completed because an artifact was created.

The task's completion rules remain owned by TaskService and the relevant workflow.

### 15.4. AgentManager

AgentManager validates agent results and their output contracts.

ArtifactRepository provides the persistence and versioning operations required to establish valid artifact references.

An agent result containing an artifact reference does not automatically establish that the referenced artifact has been integrated into the shared artifact repository.

The platform must validate the origin and status of the reference.

### 15.5. ExecutionController

ExecutionController manages technical execution.

ArtifactRepository may receive references to outputs generated during an execution.

ExecutionController does not become the owner of artifact contents or version history.

An execution finishing successfully does not automatically imply that every output has been accepted as a shared artifact.

### 15.6. WorkflowCoordinator

WorkflowCoordinator may evaluate whether required artifacts exist and whether relevant versions are available.

It must consult ArtifactRepository for authoritative artifact information.

It must not maintain a competing artifact database or independently create artifact versions.

### 15.7. Orchestrator

The Orchestrator retains central authorization and coordination authority.

ArtifactRepository must not treat an agent request as sufficient authorization to modify shared artifacts.

All privileged operations must follow the established authorization path.

### 15.8. WorkspaceManager

WorkspaceManager owns workspace creation, isolation and lifecycle.

ArtifactRepository may receive controlled references to workspace outputs.

It must not manage workspace lifecycle or bypass workspace isolation.

### 15.9. GitService

GitService owns Git operations.

ArtifactRepository may retain Git references associated with artifacts, but must not execute Git commands or manage repository synchronization.

## 16. Security and Trust Boundaries

### 16.1. Authorization

Artifact operations may expose project information or modify persistent resources.

The Orchestrator must authorize operations according to the established platform policy.

Authorization may consider:

- Agent identity.
- Project identity.
- Task identity.
- Operation type.
- Artifact identity.
- Artifact version.
- Workflow phase.
- Resource restrictions.
- Human approval requirements.

ArtifactRepository may perform additional internal validation, but it must not replace central authorization.

### 16.2. Filesystem security

Content storage must be isolated within a controlled platform directory.

The implementation must prevent:

- Path traversal.
- Arbitrary filesystem access.
- Unauthorized file replacement.
- Access to unrelated project data.
- Symlink-based escapes from controlled storage.
- Accidental exposure of temporary files.

Storage references must be interpreted only by the trusted content-storage implementation.

### 16.3. Content validation

Content must be validated according to the declared artifact type and applicable size constraints.

The MVP should not attempt to execute or interpret arbitrary artifact content during persistence.

Content inspection, malware scanning and advanced file validation may be introduced through separate controlled capabilities.

### 16.4. Sensitive information

Artifact contents may include credentials, personal information or confidential project information.

Logs and events must not contain unnecessary artifact contents or secrets.

Access to content must follow the platform's authorization model.

## 17. Error Handling

ArtifactRepository must return controlled and distinguishable errors.

The exact error catalogue will be defined in the interface specification.

The following categories must be considered:

- Invalid request.
- Project not found.
- Artifact not found.
- Artifact version not found.
- Artifact does not belong to the specified project.
- Unsupported artifact type.
- Invalid content.
- Content too large.
- Content unavailable.
- Content integrity failure.
- Concurrent modification.
- Duplicate or conflicting operation.
- Unauthorized operation.
- Dependency unavailable.
- Persistence failure.
- Storage failure.
- Operation outcome unknown.
- Recovery required.
- Internal error.

Error responses must not expose:

- Physical storage paths.
- Internal database details.
- Credentials.
- Sensitive content.
- Unnecessary implementation information.

Unknown outcomes must remain distinguishable from confirmed failures.

## 18. Observability

ArtifactRepository must provide structured operational logs.

Relevant information includes:

- Operation identifier.
- Artifact identifier.
- Version identifier where applicable.
- Project identifier.
- Operation type.
- Operation status.
- Correlation identifier.
- Duration.
- Error category.

Logs must not include complete artifact content or secrets.

Metrics may include:

- Artifact creation count.
- Version creation count.
- Content retrieval count.
- Content storage failures.
- Integrity verification failures.
- Concurrency conflicts.
- Unknown operations.
- Recovery outcomes.
- Storage consumption.

The MVP should use the platform's existing local observability mechanisms.

A separate monitoring infrastructure is not required.

## 19. Testing and Quality Considerations

The implementation must be tested at multiple levels.

### 19.1. Unit tests

Unit tests should cover:

- Artifact validation.
- Artifact identity creation.
- Artifact type validation.
- Version creation rules.
- Version immutability.
- Current-version updates.
- Metadata validation.
- Content digest calculation.
- Idempotency rules.
- Error translation.

### 19.2. Component tests

Component tests should verify:

- Artifact creation.
- Artifact retrieval.
- Version creation.
- Exact-version retrieval.
- Metadata updates.
- Project ownership validation.
- Content persistence.
- Content integrity.
- Operation tracking.
- Event publication coordination.

### 19.3. Persistence tests

Persistence tests should verify:

- Artifact metadata persistence.
- Version metadata persistence.
- Referential integrity.
- Unique artifact identifiers.
- Unique version identities.
- Optimistic concurrency.
- Transactional consistency.
- Recovery after interrupted operations.

### 19.4. Integration tests

Integration tests should verify interactions with:

- ProjectService.
- ApprovalService.
- EventPublisher and existing event infrastructure.
- WorkspaceManager.
- GitService, where applicable.
- Orchestrator authorization boundaries.

### 19.5. Security tests

Security tests should verify:

- Unauthorized access rejection.
- Project isolation.
- Path traversal protection.
- Controlled storage access.
- Content-size limits.
- Sensitive-data handling.
- Integrity verification.

### 19.6. Recovery tests

Recovery tests should cover:

- Temporary content left after interruption.
- Content persisted without version metadata.
- Version metadata with unavailable content.
- Unknown operation outcomes.
- Repeated requests after uncertain outcomes.
- Event publication recovery.

A dedicated `artifact-repository-test-strategy.md` will define the detailed test cases and acceptance criteria.

## 20. MVP Scope

The initial implementation should provide:

1. Artifact identity creation.
2. Project association.
3. Artifact metadata persistence.
4. Artifact retrieval.
5. Artifact listing by project.
6. Immutable artifact version creation.
7. Exact-version retrieval.
8. Current-version references.
9. Content persistence through controlled filesystem storage.
10. Content digest calculation and verification.
11. Optimistic concurrency.
12. Idempotent artifact and version creation.
13. Operation tracking and recovery support.
14. Integration with existing EventPublisher and Transactional Outbox.
15. Project ownership validation.
16. Compatibility with the existing ArtifactReference contract.
17. The artifact-version read capability required by ApprovalService.

### 20.1. Explicitly excluded from the MVP

The following capabilities are not required initially:

- Distributed object storage.
- Cloud storage providers.
- Content replication.
- Advanced binary deduplication.
- General-purpose artifact dependency graphs.
- Automatic Git synchronization.
- Git branch and merge management.
- Artifact approval workflows.
- Artifact signing.
- Advanced malware scanning.
- Automatic archival and retention policies.
- Distributed artifact locking.
- Multi-region storage.
- Content delivery infrastructure.
- Dynamic artifact-type plugins.

These capabilities may be considered in future versions without changing the fundamental ownership boundaries.

## 21. Architectural Decisions and Constraints

The following decisions establish the proposed baseline:

1. ArtifactRepository owns artifact identity, content and version history.
2. Artifact identity is stable across versions.
3. Every persisted version is immutable.
4. Artifact references identify exact versions when historical accuracy is required.
5. Artifact version identifiers are opaque to consumers.
6. A separate sequential version number may be maintained for ordering.
7. Artifact metadata and content are stored separately.
8. SQLite is the initial metadata store.
9. Controlled filesystem storage is the initial content store.
10. Content digests are used for integrity verification.
11. Optimistic concurrency protects metadata and version creation.
12. Unknown operation outcomes require reconciliation.
13. Historical versions are not automatically deleted.
14. ArtifactRepository does not own approval state.
15. ArtifactRepository does not own Git operations.
16. ArtifactRepository does not own workspace lifecycle.
17. Orchestrator retains central authorization authority.
18. Existing EventPublisher, Event Log and Transactional Outbox infrastructure is reused.
19. The component exposes contracts independent of concrete storage technologies.
20. The existing `ArtifactReference` contract must remain compatible.

## 22. Open Points for Interface Specification

The following details must be finalized in `artifact-repository-interface.md`:

1. Exact artifact and version data structures.
2. Artifact type catalogue and extensibility rules.
3. Artifact creation and version-creation request contracts.
4. Content representation and retrieval strategy.
5. Artifact listing and pagination semantics.
6. Metadata update semantics.
7. Repository update result types.
8. Idempotency metadata and operation contracts.
9. Artifact provenance fields.
10. Exact-version read contract required by ApprovalService.
11. Repository protocols and method signatures.
12. Error codes and operation status semantics.
13. Event payload contracts.
14. Concurrency and recovery semantics.
15. Content-size and storage constraints.

These details must be aligned with existing contracts rather than independently redefining them.

## 23. Related Documents

This design must be read together with:

- `docs/03-architecture/components.md`
- `docs/03-architecture/project-service-design.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/agent-contracts.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`

The final ArtifactRepository interface must preserve compatibility with these documents or explicitly identify any required changes.

---

**End of document**