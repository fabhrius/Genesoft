# WorkflowService — Interface Specification Amendment

**Document:** `workflow-service-interface-amendment.md`  
**Target document:** `docs/04-specifications/workflow-service-interface.md`  
**Version:** 0.1  
**Status:** Approved 
**Project:** AI-Software-Development-Team

---

## 1. Purpose

This amendment clarifies three contract details identified during the consistency review of the WorkflowService Interface Specification:

1. Lifecycle state query result semantics.
2. Separation between operation request metadata and trusted execution context.
3. Project existence query semantics.

The amendment does not change WorkflowService ownership, responsibilities, lifecycle business rules, or architectural boundaries.

It does not establish any lifecycle transition matrix, initial lifecycle values, or phase-specific prerequisites.

All existing interface specification content remains valid except where explicitly replaced or supplemented below.

## 2. Amendment 1 — Lifecycle State Query Contract

### 2.1 Problem

The existing specification defines `WorkflowStateQueryResult`, including explicit representation of an absent lifecycle state and errors, but the public `get_workflow_state()` method returns `WorkflowStateSnapshot` directly.

This creates ambiguity about how callers distinguish:

- An initialized workflow.
- A project whose lifecycle has not been initialized.
- A nonexistent project.
- A persistence or dependency failure.
- An inconsistent lifecycle record.

### 2.2 Replace Section 8.3 — Public Query Operation

Replace the existing Section 8.3 with:

#### 8.3 Public Query Operation

```python
class WorkflowService(Protocol):

    def get_workflow_state(
        self,
        project_id: str
    ) -> WorkflowStateQueryResult:
        ...
```

The operation must return an explicit query result.

It must not fabricate a default lifecycle state or use an exception-free default snapshot to represent an absent lifecycle record.

The result must distinguish the following outcomes:

| Condition | Result |
|---|---|
| Project exists and lifecycle is initialized | Snapshot present, no error |
| Project exists but lifecycle is not initialized | Snapshot absent, `WORKFLOW_NOT_INITIALIZED` |
| Project does not exist | Snapshot absent, `PROJECT_NOT_FOUND` |
| Persistence or consistency failure | Snapshot absent, corresponding structured error |
| Dependency unavailable when required | Snapshot absent, corresponding dependency error |

The service must not return a partially populated snapshot as a substitute for an error.

The `WorkflowStateQueryResult` defined in Section 8.2 is the authoritative result contract.

### 2.3 Update Section 16 — Public WorkflowService Interface

In the consolidated public interface, replace:

```python
def get_workflow_state(
    self,
    project_id: str
) -> WorkflowStateSnapshot:
    ...
```

With:

```python
def get_workflow_state(
    self,
    project_id: str
) -> WorkflowStateQueryResult:
    ...
```

All other methods in the consolidated interface remain unchanged.

### 2.4 Consumer Requirements

Consumers must explicitly inspect the query result before using lifecycle state.

In particular:

- WorkflowCoordinator must not interpret an absent snapshot as an initial lifecycle state.
- TaskService must not infer lifecycle eligibility when lifecycle state is unavailable.
- Recovery procedures must distinguish an uninitialized workflow from an unavailable or inconsistent persistence state.
- An error must not be silently converted into a default lifecycle snapshot.

The exact exception adaptation, if required by an implementation convention, belongs to the application-service adapter. It must preserve the semantic distinctions established by this result contract.

---

## 3. Amendment 2 — Operation Metadata and Trusted Execution Context

### 3.1 Problem

The existing specification describes a conceptual `LifecycleOperationContext` containing operation identity, correlation information, expected version, and idempotency metadata.

However, transition request contracts already carry those values, and public methods also receive `TrustedExecutionContext`.

Without an explicit separation, implementations may duplicate metadata or incorrectly treat request-supplied values as trusted security information.

### 3.2 Replace Section 6.2 — Lifecycle Operation Context

Replace the existing conceptual `LifecycleOperationContext` definition and its associated explanation with:

#### 6.2 Separation of Request Metadata and Trusted Context

WorkflowService operations use two distinct information sources.

**A. Request metadata**

The request carries operation-specific information required to identify and process the requested operation.

Depending on the operation, this includes:

- `operation_id`
- `correlation_id`
- `causation_id`
- `expected_version`
- `idempotency_key`

These values belong to the operation request or its associated operation record.

They are not authorization credentials.

**B. Trusted execution context**

The `TrustedExecutionContext` is supplied by the trusted platform boundary.

It carries authenticated actor identity and effective authorization information established by the Orchestrator and the platform's trusted execution infrastructure.

It may also carry shared tracing information according to the established platform contract.

WorkflowService must not construct or trust this context from arbitrary request fields.

The `TrustedExecutionContext` is not a replacement for operation-specific request metadata.

The two structures have different responsibilities and must not duplicate the same fields merely to make them available through multiple access paths.

### 3.3 Replace Section 6.3 — Context Requirements

Replace the existing Section 6.3 with:

#### 6.3 Operation Metadata Requirements

For state-changing operations:

- `operation_id` is mandatory.
- `correlation_id` is mandatory.
- `expected_version` is mandatory for ordinary lifecycle transitions.
- `idempotency_key` is required where the operation contract defines idempotency-key handling.
- `causation_id` is optional when there is no preceding operation or event.

Initialization has its own concurrency semantics and does not require an existing lifecycle version.

For non-mutating transition evaluation, `expected_version` identifies the lifecycle snapshot being evaluated.

The request contract is the authoritative source for these operation-specific values.

### 3.4 Replace Section 6.4 — Context Validation

Replace the existing Section 6.4 with:

#### 6.4 Request and Trusted Context Validation

WorkflowService must validate request metadata, including:

- Missing operation identity where required.
- Invalid correlation identity.
- Invalid expected version.
- Malformed idempotency key.
- Missing or invalid required request fields.

It must also validate that a trusted execution context has been supplied where the operation requires one.

The trusted execution context must originate from the established platform boundary.

WorkflowService must not accept actor identity, authorization decisions, or equivalent security claims merely because they appear in a request payload.

A supplied operation identity does not grant authorization.

A valid request does not establish that the requesting actor is authorized.

### 3.5 Request Contract Consistency

The existing transition request definitions remain authoritative for their operation-specific metadata.

In particular:

- `PhaseTransitionRequest` carries its expected version and operation metadata.
- `OperationalStatusTransitionRequest` carries its expected version and operation metadata.
- `LifecycleTransitionEvaluationRequest` carries the version against which evaluation is performed.
- `LifecycleInitializationRequest` carries the identity and metadata required by the initialization operation.

The public methods continue to receive `TrustedExecutionContext` wherever currently specified.

No additional `LifecycleOperationContext` parameter or duplicate context object is required.

Implementations may use an internal normalized representation if useful, provided that it does not create a second source of truth or weaken the trust boundary.

---

## 4. Amendment 3 — Project Existence Query Contract

### 4.1 Problem

The existing `ProjectExistenceQueryPort.exists()` method returns a Boolean.

A Boolean cannot distinguish:

- A project that exists.
- A project that does not exist.
- A ProjectService or persistence dependency that is unavailable.
- An inconsistent or indeterminate lookup result.

Treating dependency failure as `False` could incorrectly classify an unavailable service as a nonexistent project.

### 4.2 Replace Section 22.1 — ProjectExistenceQueryPort

Replace the existing Section 22.1 with:

#### 22.1 ProjectExistenceQueryPort

WorkflowService requires confirmation that a project exists before initializing its lifecycle.

The query must distinguish a confirmed absence from an inability to establish project existence.

```python
class ProjectExistenceStatus(Enum):
    EXISTS = "EXISTS"
    NOT_FOUND = "NOT_FOUND"
    UNAVAILABLE = "UNAVAILABLE"
    INCONSISTENT = "INCONSISTENT"
```

```python
@dataclass(frozen=True)
class ProjectExistenceQueryResult:
    status: ProjectExistenceStatus

    error: PlatformError | None
```

```python
class ProjectExistenceQueryPort(Protocol):

    def get_project_existence(
        self,
        project_id: str
    ) -> ProjectExistenceQueryResult:
        ...
```

The result semantics are:

| Status | Meaning |
|---|---|
| `EXISTS` | The authoritative source confirms that the project exists. |
| `NOT_FOUND` | The authoritative source confirms that the project does not exist. |
| `UNAVAILABLE` | The project existence query could not be completed because the dependency or its persistence was unavailable. |
| `INCONSISTENT` | The query returned contradictory or invalid project identity information. |

For `EXISTS` and `NOT_FOUND`, `error` must be `None`.

For `UNAVAILABLE` and `INCONSISTENT`, `error` must contain a structured error describing the failure.

The adapter must not translate an unavailable dependency into `NOT_FOUND`.

### 4.3 WorkflowService Initialization Behavior

WorkflowService must apply the following rules:

**EXISTS**

Initialization may continue to lifecycle policy validation and the remaining initialization checks.

**NOT_FOUND**

Initialization must be rejected with `PROJECT_NOT_FOUND`.

No lifecycle state, initialization history, or successful initialization event may be created.

**UNAVAILABLE**

Initialization must not proceed.

WorkflowService must return or propagate a structured dependency failure according to the established service error convention.

It must not classify the project as nonexistent.

**INCONSISTENT**

Initialization must not proceed.

WorkflowService must report the inconsistency and preserve sufficient diagnostic information for investigation.

It must not create lifecycle state based on an indeterminate project identity.

This query is read-only. It does not permit WorkflowService to create or modify project records.

---

## 5. Cross-Contract Consistency Requirements

The following requirements apply to the complete WorkflowService interface:

1. `WorkflowStateQueryResult` is the authoritative result for public lifecycle state retrieval.
2. Request metadata and `TrustedExecutionContext` remain separate sources of information.
3. Operation metadata must not be duplicated in a second public context object.
4. Trusted actor identity and authorization information must originate from the trusted platform boundary.
5. Project existence queries must distinguish confirmed absence from unavailable or inconsistent results.
6. An unavailable dependency must never be represented as a valid negative business result.
7. Existing lifecycle ownership, authorization, persistence, event, and recovery boundaries remain unchanged.
8. These clarifications do not establish any new lifecycle business rules.

## 6. Required Updates to the Consolidated Interface

After applying this amendment, the consolidated public `WorkflowService` interface must contain the following query signature:

```python
def get_workflow_state(
    self,
    project_id: str
) -> WorkflowStateQueryResult:
    ...
```

The transition and initialization methods retain their existing signatures and continue to receive `TrustedExecutionContext` where specified.

The internal `ProjectExistenceQueryPort` must use the new `ProjectExistenceQueryResult` contract and `get_project_existence()` operation.

The conceptual `LifecycleOperationContext` definition must no longer be treated as an additional public request or method parameter.

## 7. Compatibility and Versioning

This amendment clarifies the version 0.1 interface specification.

It does not change the fundamental ownership or purpose of WorkflowService.

However, the change to the public state-query return type and the project existence port is contractually significant for any implementation or consumer already depending on the previous signatures.

Before implementation, all affected consumers and adapters must use the amended contracts.

If an implementation has already been created against the previous signatures, its migration must be explicit and tested.

The interface document remains version 0.1 until the project's contract-versioning policy determines whether these pre-implementation clarifications require a formal version increment.

## 8. Validation Checklist

The amendment is correctly applied when:

- [ ] Section 8.3 returns `WorkflowStateQueryResult`.
- [ ] Section 16 uses the same query return type.
- [ ] The query result distinguishes initialized, uninitialized, nonexistent, unavailable, and inconsistent outcomes.
- [ ] The conceptual duplicate `LifecycleOperationContext` has been removed as a separate source of request metadata.
- [ ] Request metadata remains in the corresponding request contracts.
- [ ] `TrustedExecutionContext` remains supplied through the trusted platform boundary.
- [ ] Actor identity and authorization information cannot be established through arbitrary request fields.
- [ ] `ProjectExistenceQueryPort` returns `ProjectExistenceQueryResult`.
- [ ] Project existence distinguishes `EXISTS`, `NOT_FOUND`, `UNAVAILABLE`, and `INCONSISTENT`.
- [ ] Initialization does not continue when project existence is unavailable or inconsistent.
- [ ] No existing lifecycle business rules or architectural responsibilities have been changed.

## 9. Conclusion

This amendment removes three sources of ambiguity without changing the architecture of WorkflowService.

The resulting boundaries are explicit:

- Lifecycle retrieval returns a result that represents both successful state retrieval and meaningful absence or failure conditions.
- Operation requests carry their own metadata; trusted execution context carries authenticated and authorized platform information.
- Project existence is a four-outcome query, not a Boolean that conflates absence with dependency failure.

Once incorporated into the target interface specification, the contract will be ready for its dedicated test strategy:

`docs/05-quality/workflow-service-test-strategy.md`
