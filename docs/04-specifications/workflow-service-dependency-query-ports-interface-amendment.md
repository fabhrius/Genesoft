# WorkflowService — Dependency Query Ports Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `workflow-service-dependency-query-ports-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Applies to:** `workflow-service-interface.md` v0.3  
**Destination:** `docs/04-specifications/workflow-service-dependency-query-ports-interface-amendment.md`

---

## 1. Purpose

This amendment completes the read-only dependency contracts required by WorkflowService for authoritative task and artifact information.

The base WorkflowService interface identifies:

- `TaskLifecycleQueryPort`
- `ArtifactLifecycleQueryPort`

However, their definitions are currently conceptual and do not establish complete typed contracts.

This amendment defines those contracts without duplicating the responsibilities or public interfaces of TaskService and ArtifactRepository.

## 2. Design principles

The dependency query ports must follow these principles:

1. Read-only access.
2. Explicitly typed query outcomes.
3. No direct access to another component's repository or database.
4. No duplication of task or artifact business rules.
5. No authorization decisions delegated to these ports.
6. Preservation of source identity and version information.
7. Explicit distinction between missing, unavailable, inconsistent, and confirmed information.
8. No inference of successful completion from missing or unavailable information.
9. Compatibility with the existing TaskService and ArtifactRepository contracts.
10. No assumption of cross-component transactional consistency.

The ports are application-level adapters. They do not replace the authoritative source components.

## 3. TaskLifecycleQueryPort

### 3.1 Responsibility

The port provides WorkflowService with authoritative task information required to evaluate project lifecycle prerequisites.

It supports:

- Retrieving an individual task.
- Retrieving project tasks through the existing paginated TaskService query contract.
- Inspecting task status.
- Inspecting task dependencies.
- Inspecting task blockers.
- Inspecting task-to-project relationships.
- Inspecting task artifact references.

It must not expose task mutation operations.

### 3.2 Query status

```python
class TaskQueryStatus(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
```

Semantics:

| Status | Meaning |
|---|---|
| FOUND | The authoritative source returned the requested task information. |
| NOT_FOUND | The authoritative source confirmed that the requested task does not exist. |
| UNAVAILABLE | The source could not be queried reliably. |
| INCONSISTENT | The source returned information that violates expected identity or consistency requirements. |

An unavailable source must never be translated into `NOT_FOUND`.

### 3.3 TaskQueryResult

```python
@dataclass(frozen=True)
class TaskQueryResult:
    status: TaskQueryStatus
    task: TaskSnapshot | None
    error: PlatformError | None
```

Invariants:

1. `FOUND` requires a non-null task and no error.
2. `NOT_FOUND` requires a null task and no error.
3. `UNAVAILABLE` requires a null task and a structured error.
4. `INCONSISTENT` requires a null task and a structured error.
5. The returned task must preserve its authoritative `task_id` and `project_id`.
6. The returned task version must be preserved.
7. The adapter must not modify the task snapshot.

### 3.4 TaskCollectionQueryResult

Project task retrieval must preserve the pagination semantics defined by TaskService.

```python
@dataclass(frozen=True)
class TaskCollectionQueryResult:
    status: TaskQueryStatus
    tasks: tuple[TaskSnapshot, ...]
    next_cursor: str | None
    error: PlatformError | None
```

Invariants:

1. `FOUND` requires a valid immutable task collection and no error.
2. `NOT_FOUND` must only be used when the source confirms that the project or requested collection does not exist, according to the TaskService contract.
3. `UNAVAILABLE` and `INCONSISTENT` require a structured error.
4. Every returned task must belong to the requested project.
5. Task identifiers must be unique within the returned page.
6. The adapter must preserve the source cursor without interpreting its internal representation.
7. The adapter must not claim that a page represents a global snapshot of all project tasks.

WorkflowService must retrieve all required pages before concluding that a project-wide task condition has been evaluated completely.

If a page cannot be retrieved or the collection becomes inconsistent, the overall evaluation must remain incomplete or uncertain.

### 3.5 Port contract

```python
class TaskLifecycleQueryPort(Protocol):

    def get_task(
        self,
        task_id: str
    ) -> TaskQueryResult:
        ...

    def list_project_tasks(
        self,
        query: TaskListQuery
    ) -> TaskCollectionQueryResult:
        ...
```

The adapter may internally use the existing TaskService read operations:

- `get_task(task_id)`
- `list_project_tasks(query)`

It must not invoke TaskService mutation operations.

### 3.6 Task information semantics

WorkflowService may use returned task information to evaluate lifecycle prerequisites.

However:

- Task status remains owned by TaskService.
- Task dependencies remain owned by TaskService.
- Task blockers remain owned by TaskService.
- Task completion must not be inferred from artifact existence alone.
- A task-level blocker must not automatically become a project-level blocker.
- A task query result does not authorize a lifecycle transition.
- A task snapshot must not be modified by WorkflowService.

WorkflowService remains responsible for interpreting task information in the context of project lifecycle policies.

## 4. ArtifactLifecycleQueryPort

### 4.1 Responsibility

The port provides WorkflowService with authoritative artifact and artifact-version information required for lifecycle evidence evaluation.

It supports:

- Retrieving artifact metadata.
- Retrieving an exact artifact version.
- Verifying artifact ownership by project.
- Verifying exact artifact identity and version.
- Inspecting immutable version metadata.
- Detecting missing or inconsistent artifact references.

It must not expose artifact mutation operations or content-management responsibilities.

### 4.2 ArtifactQueryStatus

```python
class ArtifactQueryStatus(str, Enum):
    FOUND = "FOUND"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
```

Semantics:

| Status | Meaning |
|---|---|
| FOUND | The requested artifact information was confirmed. |
| NOT_FOUND | The authoritative source confirmed that the requested artifact or version does not exist. |
| UNAVAILABLE | The source could not establish the requested information. |
| INCONSISTENT | The returned information violates expected identity, ownership, or version consistency. |

An unavailable source must never be translated into `NOT_FOUND`.

### 4.3 ArtifactQueryResult

```python
@dataclass(frozen=True)
class ArtifactQueryResult:
    status: ArtifactQueryStatus
    artifact: ArtifactSnapshot | None
    error: PlatformError | None
```

Invariants:

1. `FOUND` requires a non-null artifact and no error.
2. `NOT_FOUND` requires a null artifact and no error.
3. `UNAVAILABLE` and `INCONSISTENT` require a structured error.
4. The artifact identifier must match the requested identifier.
5. The artifact's project identifier must be preserved.
6. The adapter must not modify artifact metadata.

### 4.4 ArtifactVersionQueryResult

```python
@dataclass(frozen=True)
class ArtifactVersionQueryResult:
    status: ArtifactQueryStatus
    artifact_version: ArtifactVersionSnapshot | None
    error: PlatformError | None
```

Invariants:

1. `FOUND` requires a non-null version snapshot and no error.
2. `NOT_FOUND` requires a null version snapshot and no error.
3. `UNAVAILABLE` and `INCONSISTENT` require a structured error.
4. The returned artifact identifier must match the requested reference.
5. The returned artifact version must match the exact requested version.
6. The project identifier must be preserved.
7. The version metadata must remain immutable from the consumer's perspective.
8. A different version of the same artifact must never be substituted silently.

### 4.5 Port contract

```python
class ArtifactLifecycleQueryPort(Protocol):

    def get_artifact(
        self,
        artifact_id: str
    ) -> ArtifactQueryResult:
        ...

    def get_artifact_version(
        self,
        reference: ArtifactVersionReference
    ) -> ArtifactVersionQueryResult:
        ...
```

The adapter may internally use the existing ArtifactRepository read operations:

- `get_artifact(artifact_id)`
- `get_artifact_version(reference)`

It must not invoke artifact creation, update, deletion, or content mutation operations.

## 5. Evidence evaluation rules

WorkflowService must apply the following rules when consuming these ports.

### 5.1 Missing information

A confirmed `NOT_FOUND` result means that the requested resource does not exist.

It does not automatically establish whether a lifecycle prerequisite is satisfied or unsatisfied. That interpretation belongs to the applicable lifecycle policy and prerequisite definition.

### 5.2 Unavailable information

An `UNAVAILABLE` result must prevent WorkflowService from claiming that the corresponding evidence has been verified.

It must not be converted into:

- `NOT_FOUND`
- `CONFIRMED`
- A successful prerequisite evaluation

### 5.3 Inconsistent information

An `INCONSISTENT` result must be treated as a consistency failure.

WorkflowService must not select whichever source value appears most convenient or silently repair another component's data.

The inconsistency must remain traceable and require the appropriate reconciliation or intervention.

### 5.4 Exact artifact versions

Lifecycle evidence referring to an artifact version must identify the exact version through `ArtifactVersionReference`.

The current artifact version must not be substituted for an explicitly referenced historical version.

The existence of an artifact version does not establish:

- Approval.
- Validation success.
- Evidence freshness.
- Delivery readiness.

Those conditions must be established through their respective authoritative contracts.

### 5.5 Task and artifact consistency

When a task references artifacts, WorkflowService may compare the task's artifact references with authoritative artifact information.

It must not assume that:

- Every artifact referenced by a task exists.
- An existing artifact belongs to the expected project.
- The current artifact version is the version used by a previous approval or validation.
- Artifact existence proves task completion.

Any inconsistency must remain explicit.

## 6. Authorization and dependency boundaries

The dependency ports provide information, not authority.

They must not:

- Authorize lifecycle transitions.
- Authorize task operations.
- Authorize artifact operations.
- Construct or modify `TrustedExecutionContext`.
- Bypass Orchestrator authorization.
- Access component databases directly.
- Expose infrastructure-specific repository objects.
- Publish lifecycle events.

WorkflowService remains responsible for lifecycle decisions and persistence within its own transaction boundary.

## 7. Failure handling and recovery

The adapters must preserve the distinction between:

- Confirmed absence.
- Temporary unavailability.
- Inconsistent source information.
- Confirmed information.

A failed query must not be treated as evidence that the requested resource does not exist.

If a query is interrupted or its result is uncertain, WorkflowService must not claim that the corresponding prerequisite was successfully evaluated.

Recovery must query the authoritative source again and evaluate the result under the applicable lifecycle policy.

No blind mutation or compensating operation may be initiated against TaskService or ArtifactRepository.

## 8. Compatibility requirements

This amendment must remain compatible with:

- `docs/04-specifications/task-service-interface.md` v0.1.
- `docs/04-specifications/artifact-repository-interface.md` v0.1.
- `docs/04-specifications/workflow-service-interface.md` v0.3.
- The approved WorkflowService evidence-consistency interface amendment.
- The approved WorkflowService test strategy and its amendments.

The amendment does not change the public mutation interfaces of TaskService or ArtifactRepository.

It does not introduce new ownership responsibilities.

## 9. Required tests

The WorkflowService contract and integration test suites must cover:

1. Successful task retrieval.
2. Confirmed missing task.
3. Unavailable TaskService.
4. Inconsistent task identity or project ownership.
5. Successful project task pagination.
6. Failure during a later pagination page.
7. Duplicate task identifiers within a page.
8. Task snapshots preserving source versions.
9. Successful artifact retrieval.
10. Confirmed missing artifact.
11. Unavailable ArtifactRepository.
12. Inconsistent artifact ownership.
13. Successful exact artifact-version retrieval.
14. Missing exact artifact version.
15. A different version returned instead of the requested version.
16. Artifact version belonging to a different project.
17. Evidence evaluation with unavailable task or artifact information.
18. Evidence evaluation with inconsistent source information.
19. No lifecycle transition based solely on artifact existence.
20. No direct mutation of TaskService or ArtifactRepository through these ports.
21. No direct cross-component database access.
22. Recovery after an interrupted or uncertain dependency query.

Tests must distinguish planned test cases from tests actually implemented and executed.

## 10. Acceptance criteria

This amendment is ready for approval when:

1. Both query ports have complete typed contracts.
2. The contracts are compatible with the existing source component interfaces.
3. Pagination and source consistency limitations are explicit.
4. Missing, unavailable, and inconsistent outcomes remain distinguishable.
5. Exact artifact-version identity is preserved.
6. No mutation responsibility is transferred to WorkflowService.
7. Authorization boundaries remain unchanged.
8. Required test coverage is traceable.
9. No direct cross-component database dependency is introduced.

## 11. Version history

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines typed read-only task and artifact query ports for WorkflowService. |

---

**End of document.**