# ProjectService Design

**Project:** AI-Software-Development-Team  
**Document:** `project-service-design.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial design proposal  
**Location:** `docs/03-architecture/project-service-design.md`

---

## 1. Purpose

This document defines the architectural design of `ProjectService`, the application service responsible for managing projects within AI-Software-Development-Team.

It establishes:

- ProjectService responsibilities and boundaries.
- Project information and configuration management.
- Project creation, retrieval, and administrative operations.
- Relationships with other application services.
- Persistence and consistency requirements.
- Authorization and security constraints.
- Idempotency, concurrency, and recovery considerations.
- Initial implementation scope.

This document complements the existing component architecture and project lifecycle definitions. It does not replace them.

The objective is to provide a clear foundation for the subsequent interface specification and test strategy.

## 2. Design Principles

ProjectService follows these principles:

1. **Single responsibility:** ProjectService manages project information and administrative operations.
2. **Separation of concerns:** Project lifecycle rules belong to WorkflowService.
3. **Explicit authority:** ProjectService never assumes that a request from an agent is authorized.
4. **Single source of truth:** Project information must have one authoritative persistence location.
5. **Immutability where appropriate:** Historical records and identity information must not be silently overwritten.
6. **Traceability:** Relevant project operations must be auditable.
7. **Dependency inversion:** Application and domain logic must not depend on concrete infrastructure.
8. **No duplicated state:** ProjectService must not maintain competing copies of task, approval, execution, or artifact state.
9. **Controlled extensibility:** New project attributes and capabilities must be introduced through explicit contracts and migrations.

## 3. Responsibilities

### 3.1. ProjectService owns

ProjectService is responsible for:

- Creating projects.
- Retrieving project information.
- Maintaining project identity and administrative metadata.
- Managing project descriptions and objectives.
- Managing project-level restrictions and preferences.
- Maintaining project configuration references.
- Maintaining references to associated repositories and artifacts.
- Managing project administrative operations.
- Providing authoritative project information to other application services.
- Preserving project-level consistency.
- Coordinating project persistence through its repository interface.

### 3.2. ProjectService does not own

The following responsibilities belong to other components:

| Responsibility | Owner |
|---|---|
| Project phases and lifecycle transitions | WorkflowService |
| Project operational-status transitions | WorkflowService |
| Task creation, assignment and dependencies | TaskService |
| Human approval requests and decisions | ApprovalService |
| Technical execution lifecycle | ExecutionController |
| Agent invocation lifecycle | AgentManager |
| Central authorization and coordination | Orchestrator |
| Artifact contents and versions | ArtifactRepository |
| Git operations | GitService |
| Workspace isolation | WorkspaceManager |
| Resource budgets and reservations | ResourceManager |

ProjectService may expose project information that references these components, but it must not independently implement their business rules.

### 3.3. Relationship with WorkflowService

Project information and project lifecycle information are related but have different ownership.

ProjectService owns the project's identity and administrative information.

WorkflowService owns the authoritative lifecycle state, including:

- Current lifecycle phase.
- Current operational status.
- Valid transitions.
- Transition prerequisites.
- Lifecycle history.

ProjectService must not implement an independent transition matrix or update lifecycle fields outside WorkflowService.

When a consumer requires lifecycle information, it must use the authoritative WorkflowService contract.

This avoids duplicated lifecycle state and competing sources of truth.

## 4. Project Model

### 4.1. Project identity

Every project must have a stable, unique identifier.

The identifier must:

- Be generated or assigned by a trusted application mechanism.
- Remain unchanged throughout the project's lifetime.
- Be independent of the project name.
- Be used in references between platform components.
- Never be reused for a different project.

A project name is descriptive information, not its primary identity.

### 4.2. Project information

The initial project model should represent the following conceptual information:

| Attribute | Description |
|---|---|
| `project_id` | Stable unique identifier. |
| `name` | Human-readable project name. |
| `description` | Project description. |
| `objectives` | Intended outcomes and goals. |
| `restrictions` | Project-specific constraints. |
| `preferences` | Project-specific preferences. |
| `configuration_ref` | Reference to the applicable project configuration. |
| `repository_ref` | Reference to the project's source repository, when available. |
| `artifact_collection_ref` | Reference to its associated artifact collection, when available. |
| `created_at` | Creation timestamp. |
| `updated_at` | Last administrative modification timestamp. |
| `version` | Version used for optimistic concurrency control. |

This is a conceptual model. The exact Python types and validation rules will be defined in the interface specification.

Lifecycle phase and operational status are deliberately excluded from this model's authoritative persisted attributes. They belong to WorkflowService.

### 4.3. Project configuration

ProjectService manages project-level configuration information.

Examples include:

- Project-specific development preferences.
- Technology preferences and restrictions.
- Coding conventions.
- Documentation requirements.
- Project-specific quality expectations.
- Constraints on generated solutions.

Configuration must be distinguishable from platform-wide configuration.

ProjectService does not manage:

- Provider credentials.
- Platform secrets.
- Global resource budgets.
- Global execution limits.
- Agent implementation configuration.
- Model provider configuration.

Those remain responsibilities of the corresponding platform components.

Project configuration must be versioned or referenced through a versioned configuration mechanism when historical reproducibility is required.

Changes must not silently modify the effective configuration of already-running operations.

### 4.4. Project selection in the MVP

The existing component architecture establishes that the MVP supports one active project at a time while retaining previous projects for consultation.

For implementation purposes, this must be distinguished from the project's operational status.

Being the currently selected project is not equivalent to having operational status `ACTIVE`.

Project selection represents the project currently chosen as the context for new user-facing operations. Operational status remains owned by WorkflowService.

ProjectService may provide the operation to retrieve the currently selected project and, if required, to change that selection.

Selection must not:

- Change the project's lifecycle phase.
- Change its operational status.
- Resume a paused project.
- Bypass authorization.
- Start project execution.

Only one project may be selected as the current project at a time in the MVP.

The selection mechanism must preserve the distinction between current context and historical project information.

## 5. Project Lifecycle and Administrative Operations

### 5.1. Project creation

ProjectService creates a project after validating the creation request.

The creation process must:

1. Validate the required project information.
2. Validate uniqueness and identity constraints.
3. Establish the initial administrative metadata.
4. Persist the project.
5. Publish the appropriate project-created event through the established event infrastructure.
6. Return the created project information.

Project creation must not independently implement workflow progression.

The initial lifecycle phase and operational status must be established through the appropriate WorkflowService operation or coordinated application flow.

The implementation must ensure that a partially completed creation process can be detected and safely recovered.

### 5.2. Project retrieval

ProjectService provides authoritative access to project administrative information.

Typical retrieval requirements include:

- Retrieve a project by identifier.
- Retrieve the currently selected project.
- List projects.
- Retrieve project administrative information.
- Retrieve project configuration information.
- Retrieve repository and artifact references.

A missing project must be represented explicitly.

ProjectService must not fabricate missing information or return an unrelated project as a fallback.

### 5.3. Project updates

ProjectService supports controlled modification of administrative project information.

Examples include:

- Updating the project description.
- Updating objectives.
- Modifying restrictions.
- Modifying preferences.
- Updating applicable configuration references.
- Updating repository references through an authorized operation.

Every update must:

1. Validate the requested changes.
2. Check authorization through the established application path.
3. Validate applicable project invariants.
4. Verify that the project still exists.
5. Check concurrency/version information.
6. Persist the update.
7. Record the relevant event and audit information.

Updates must not overwrite unrelated or concurrently modified information.

### 5.4. Project archival and deletion

The MVP must preserve historical projects for consultation.

Consequently, ordinary project deletion must not physically remove a project that has relevant historical information.

Project archival or deactivation may be introduced as an administrative operation, provided it does not conflict with lifecycle status or erase historical information.

Physical deletion and data-retention policies are outside the initial scope and require a separate explicit policy.

A project must not be removed while active operations, unresolved execution outcomes, or required historical references depend on it.

## 6. Internal Architecture

ProjectService should remain a relatively small application service.

It may delegate specialized responsibilities to internal collaborators when this improves separation and testability.

The proposed internal structure is:

### 6.1. ProjectApplicationService

The main application-facing service.

Responsibilities:

- Receive project use-case requests.
- Validate request admissibility.
- Coordinate domain operations.
- Coordinate persistence.
- Return structured results.
- Preserve application-level consistency.

It must not contain SQL, filesystem operations, or direct Git commands.

### 6.2. ProjectValidator

Validates project information and administrative changes.

Responsibilities:

- Required fields.
- Identity constraints.
- Valid project configuration references.
- Project-specific invariants.
- Restrictions on administrative changes.

It must not duplicate lifecycle transition rules or authorization policies owned by other components.

### 6.3. ProjectRepository

Defines the persistence boundary for project information.

Responsibilities:

- Persist project records.
- Retrieve projects by identifier.
- List projects.
- Update project information.
- Enforce uniqueness.
- Support optimistic concurrency control.
- Retrieve the current project selection, if that responsibility is included in the implementation.

The repository interface must remain independent of SQLite or another concrete database.

### 6.4. ProjectSelectionService

An optional internal collaborator for the MVP's single-current-project requirement.

Responsibilities:

- Retrieve the selected project.
- Change the selected project.
- Ensure that no more than one project is selected.
- Preserve selection independently from lifecycle status.

It must not activate, pause, resume, or otherwise change project lifecycle state.

If implementation complexity does not justify a separate class, these operations may remain within ProjectApplicationService.

### 6.5. Internal architecture diagram

```mermaid
flowchart TD
    O[Orchestrator] --> P[ProjectService]
    W[WorkflowCoordinator] --> P

    P --> V[ProjectValidator]
    P --> S[ProjectSelectionService]
    P --> R[ProjectRepository]
    P --> E[EventPublisher]

    R --> DB[(SQLite)]

    P -. references .-> A[ArtifactRepository]
    P -. references .-> G[GitService]
    P -. lifecycle information .-> WS[WorkflowService]
```

The diagram represents logical relationships, not mandatory class instantiation or direct dependencies.

ProjectService must not introduce circular dependencies between itself and WorkflowService.

## 7. Application-Service Interactions

### 7.1. Orchestrator

The Orchestrator is the principal coordination entry point for project operations.

It:

- Receives user requests.
- Validates authorization and operational context.
- Invokes ProjectService for project operations.
- Coordinates related operations through the appropriate services.
- Handles results, errors, and events.

ProjectService must not assume that invocation by an agent or another component automatically grants authorization.

### 7.2. WorkflowCoordinator

WorkflowCoordinator needs authoritative project information to evaluate workflow progression.

It may retrieve project information through ProjectService.

It must use WorkflowService for authoritative lifecycle state and lifecycle operations.

ProjectService must not become a second workflow engine.

### 7.3. WorkflowService

WorkflowService owns lifecycle rules.

ProjectService must cooperate with it during project creation and other operations that require lifecycle initialization.

Any operation involving lifecycle changes must be coordinated through the established authorized application path.

### 7.4. ArtifactRepository

ProjectService maintains the relationship between a project and its artifacts.

ArtifactRepository remains responsible for:

- Artifact contents.
- Artifact versions.
- Artifact references.
- Artifact persistence.
- Artifact retrieval.

ProjectService must not duplicate artifact contents or version histories.

### 7.5. GitService

Each generated project may have an independent Git repository.

ProjectService maintains the repository reference and associated administrative metadata.

GitService performs Git operations.

ProjectService must not:

- Execute Git commands.
- Manage branches directly.
- Merge changes.
- Resolve merge conflicts.
- Implement repository synchronization.

### 7.6. Other application services

TaskService, ApprovalService, and ExecutionController may reference a project through its stable identifier.

ProjectService must not maintain duplicate representations of their state.

The project identifier is the shared reference, not a reason to centralize all project-related data in ProjectService.

## 8. Persistence and Consistency

### 8.1. ProjectRepository

ProjectRepository persists the authoritative administrative project information.

The MVP uses SQLite, but the repository contract must not expose SQLite-specific concepts.

The repository must support:

- Project creation.
- Project retrieval.
- Project listing.
- Administrative updates.
- Unique project identity.
- Optimistic concurrency.
- Current project selection, if persisted through this repository.

### 8.2. Optimistic concurrency

Project updates must support version-based concurrency control.

An update must specify the expected persisted version.

If the current version differs from the expected version, the update must fail with a controlled concurrency error.

The service must not silently overwrite a newer project version.

### 8.3. Transaction boundaries

ProjectService should use a local database transaction when a single project operation requires multiple related persistence changes.

The transaction must not be extended across unrelated application services.

For example, project creation and workflow initialization may involve more than one component.

The architecture must not assume that all these operations can be committed through one global transaction.

Partial completion must be detectable and recoverable through persisted records and the established event infrastructure.

### 8.4. Events and Transactional Outbox

Relevant project changes must publish events through the established EventPublisher and Project Event Log infrastructure.

Examples include:

- `PROJECT_CREATED`
- `PROJECT_INFORMATION_UPDATED`
- `PROJECT_CONFIGURATION_UPDATED`
- `PROJECT_REPOSITORY_LINKED`
- `PROJECT_SELECTED`

These names are illustrative and must be reconciled with the platform event catalogue before implementation.

When a project update must publish an event, persistence of the project change and the corresponding outbox record must be atomic where supported by the established Transactional Outbox mechanism.

ProjectService must not introduce a competing event log or event delivery system.

## 9. Idempotency and Recovery

### 9.1. Idempotency

Project creation must prevent duplicate projects when a request is repeated because of retries or uncertain responses.

The implementation must define a stable request identity or idempotency mechanism for project creation.

The same logical creation request must not create multiple projects merely because the caller did not receive the original response.

Administrative updates must avoid unintended duplicate side effects.

### 9.2. Uncertain outcomes

If an operation times out or loses its response, ProjectService must not assume that persistence failed.

Before repeating a non-idempotent operation, it must inspect the authoritative persisted state or operation record.

An uncertain outcome must remain explicit until reconciled.

### 9.3. Recovery

Recovery must be based on persisted project information and event/outbox state.

Examples include:

- Project persisted but event delivery pending.
- Project creation completed but workflow initialization remains incomplete.
- A project update committed but the caller did not receive its response.
- A current-project selection update was interrupted.

Recovery must resume or reconcile the incomplete operation without duplicating already completed effects.

## 10. Authorization and Security

ProjectService operates within the authorization model controlled by the Orchestrator.

The following constraints are mandatory:

1. ProjectService does not grant permissions.
2. ProjectService does not treat agent proposals as authorization.
3. Administrative changes must follow the authorized application path.
4. Project identifiers and references must be validated.
5. Project configuration must not expose platform secrets.
6. Repository references must not permit arbitrary filesystem or network access.
7. Project data must not be exposed to an agent unless the applicable context and authorization policies allow it.
8. ProjectService must not provide direct database access to agents.
9. ProjectService must not bypass Emergency Stop or project lifecycle restrictions when an operation could initiate or modify work.

ProjectService may perform internal validation as defense in depth, but it must not implement a competing central authorization system.

## 11. Error Handling

ProjectService must use the platform's established error contract.

Relevant error categories include:

| Error | Meaning |
|---|---|
| `INVALID_REQUEST` | The project request is structurally invalid. |
| `PROJECT_NOT_FOUND` | The requested project does not exist. |
| `PROJECT_ALREADY_EXISTS` | A uniqueness constraint prevents creation. |
| `INVALID_PROJECT_DATA` | Project information violates a domain invariant. |
| `INVALID_CONFIGURATION` | Project configuration is invalid or incompatible. |
| `UNAUTHORIZED_OPERATION` | The operation is not authorized. |
| `CONCURRENT_MODIFICATION` | The project changed since the expected version. |
| `DEPENDENCY_UNAVAILABLE` | A required component is unavailable. |
| `OPERATION_OUTCOME_UNKNOWN` | The result of an operation cannot be established. |
| `RECOVERY_REQUIRED` | Safe continuation requires reconciliation. |
| `PERSISTENCE_ERROR` | A persistence operation failed. |
| `INTERNAL_ERROR` | An unexpected failure occurred. |

These categories must be aligned with the platform-wide error catalogue during interface specification.

Errors must not expose SQL details, credentials, internal filesystem paths, or other implementation-specific sensitive information.

## 12. Observability and Traceability

ProjectService must produce structured operational logs and preserve relevant audit information.

Relevant information includes:

- `project_id`
- Operation identifier.
- Operation type.
- `correlation_id`.
- `causation_id`, when applicable.
- Requesting component or actor.
- Previous and resulting project version.
- Timestamp.
- Operation outcome.
- Error code, when applicable.

The service must not log secrets or unnecessary sensitive project information.

Project history must allow the platform to reconstruct relevant administrative changes.

Lifecycle history remains the responsibility of WorkflowService.

Task, approval, execution, and artifact histories remain owned by their respective components.

## 13. Testing and Quality Considerations

The implementation must be testable independently of infrastructure.

The architecture should support:

- Unit tests using an in-memory or fake ProjectRepository.
- Project validation tests.
- Creation and retrieval tests.
- Administrative update tests.
- Uniqueness and idempotency tests.
- Optimistic concurrency tests.
- Current project selection tests.
- Event publication and outbox integration tests.
- Persistence integration tests using SQLite.
- Architectural boundary tests.
- Recovery and uncertain-outcome tests.

The detailed test cases and acceptance criteria will be defined in `project-service-test-strategy.md`.

## 14. MVP Scope

The initial implementation must support:

1. Project creation.
2. Project retrieval by identifier.
3. Project listing.
4. Project administrative information management.
5. Project objectives, restrictions, and preferences.
6. Project configuration references.
7. Repository and artifact references.
8. Current project selection with a single selected project.
9. Optimistic concurrency control.
10. Persistence through ProjectRepository.
11. Project-related event publication using existing infrastructure.
12. Idempotent project creation.
13. Controlled errors and structured logging.
14. Safe handling of incomplete operations.

The implementation must preserve historical projects for consultation.

## 15. Out of Scope

The following are not part of the initial ProjectService implementation:

- Project lifecycle transition rules.
- Task management.
- Approval management.
- Agent execution.
- Technical execution scheduling.
- Git command execution.
- Artifact content management.
- Workspace management.
- Resource allocation.
- Dynamic project templates.
- Multi-user collaboration and ownership policies.
- Distributed project persistence.
- Physical deletion and advanced retention policies.
- Complex project-level permission management.

These capabilities belong to other components or require separate design decisions.

## 16. Architectural Constraints

The following constraints are mandatory:

1. ProjectService owns project identity and administrative information.
2. WorkflowService owns lifecycle rules and transitions.
3. ProjectService must not maintain a competing lifecycle state.
4. ProjectRepository is the persistence boundary for administrative project information.
5. ArtifactRepository owns artifact contents and versions.
6. GitService owns Git operations.
7. Orchestrator retains central authorization and coordination authority.
8. ProjectService must not access infrastructure directly.
9. Project selection is distinct from project operational status.
10. Historical project information must be preserved.
11. Updates must support concurrency control.
12. Project creation and updates must be idempotent or safely recoverable.
13. Events must use the established platform event infrastructure.
14. ProjectService must not absorb responsibilities assigned to other application services.

## 17. Relationship with Other Documents

This document depends on:

- `docs/03-architecture/components.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/03-architecture/orchestrator-design.md`
- The platform architecture and dependency-inversion principles.
- The established persistence and event infrastructure.

The next document should be:

`docs/04-specifications/project-service-interface.md`

It will define:

- Project data contracts.
- Project creation and update requests.
- Project snapshots.
- Project configuration references.
- Project selection operations.
- ProjectService public interface.
- ProjectRepository interface.
- Validation and error contracts.
- Idempotency and concurrency semantics.
- Event integration requirements.

The test strategy will follow after the interface specification has been reviewed and approved.

---

**End of document**