# Agent Registry — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** Agent Registry Interface Specification  
**Version:** 0.3  
**Status:** Aprobado  
**Date:** 2026-12-20

## 1. Purpose and scope

This document defines the public AgentRegistry interface, its domain models, operation and result contracts, and the internal service, validator, repository and integration ports required for implementation.

The public facade exposes:

- Definition and implementation registration.
- Validation.
- Lifecycle management.
- Deterministic agent resolution.
- Default implementation management.
- Authorized catalog queries.

Internal repositories and services are not exposed to application callers.

AgentRegistry does not instantiate or execute agents, create execution snapshots, grant execution permissions or coordinate runtime execution.

## 2. Interface conventions

- All I/O-facing operations are asynchronous unless explicitly identified as pure, synchronous policies.
- Public operations receive an `OperationContext`.
- Public operations return `AgentRegistryResult[T]`.
- References identify exact versions.
- Domain records and collections are immutable.
- Collections are returned as tuples.
- Mutating operations are auditable and concurrency-aware.
- Python-like signatures are illustrative.
- `None` is permitted only for explicitly optional fields.
- Internal service ports are not part of the public application API.
- Repository implementations and database details are not exposed through the interface.

### 2.1 Immutability convention

Versioned definition and implementation content is immutable after registration.

Lifecycle status, validation reports, operation records and audit information are separate records. They must not modify the immutable version content.

## 3. Enumerations

```python
class AgentScope(Enum):
    PLATFORM = "PLATFORM"
    PROJECT = "PROJECT"
    CUSTOM = "CUSTOM"


class AgentDefinitionStatus(Enum):
    DRAFT = "DRAFT"
    VALIDATED = "VALIDATED"
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    DEPRECATED = "DEPRECATED"


class AgentImplementationStatus(Enum):
    REGISTERED = "REGISTERED"
    VALIDATED = "VALIDATED"
    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"
    DEPRECATED = "DEPRECATED"


class AgentRegistryOperationStatus(Enum):
    PENDING = "PENDING"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"


class AgentRegistryOperationType(Enum):
    REGISTER = "REGISTER"
    VALIDATE = "VALIDATE"
    ACTIVATE = "ACTIVATE"
    DISABLE = "DISABLE"
    DEPRECATE = "DEPRECATE"
    SET_DEFAULT = "SET_DEFAULT"
    REMOVE_DEFAULT = "REMOVE_DEFAULT"
    RECOVER = "RECOVER"


class AgentDependencyType(Enum):
    AGENT = "AGENT"
    CONTRACT = "CONTRACT"
    MODEL = "MODEL"
    TOOL = "TOOL"


class ValidationCategory(Enum):
    STRUCTURE = "STRUCTURE"
    CONTRACT = "CONTRACT"
    CAPABILITIES = "CAPABILITIES"
    DEPENDENCIES = "DEPENDENCIES"
    INTEGRITY = "INTEGRITY"
    SECURITY = "SECURITY"
    COMPATIBILITY = "COMPATIBILITY"


class SortDirection(Enum):
    ASC = "ASC"
    DESC = "DESC"
```

Human approval is not an entity lifecycle status. It remains a separate workflow managed through ApprovalService.

## 4. Identity and reference models

```python
@dataclass(frozen=True)
class AgentDefinitionRef:
    scope: AgentScope
    project_id: str | None
    agent_id: str
    version: str


@dataclass(frozen=True)
class AgentImplementationRef:
    implementation_id: str
    version: str
```

Validation rules:

- `agent_id`, `version` and `implementation_id` must be non-empty.
- `PROJECT` requires a non-empty `project_id`.
- `PLATFORM` requires `project_id is None`.
- `CUSTOM` must comply with the configured identity and isolation policy.
- References always identify exact versions.
- A reference cannot be modified to point to another version.

Definition identity is determined by scope, project identity and agent identity. Implementation identity is independent of definition identity.

## 5. Domain models

### 5.1 AgentCapability

```python
@dataclass(frozen=True)
class AgentCapability:
    capability_id: str
    version: str
    parameters: Mapping[str, object] | None = None
```

Capability parameters must be validated against the applicable capability contract. Implementations must not rely on arbitrary metadata to declare capabilities.

### 5.2 AgentDependency

```python
@dataclass(frozen=True)
class AgentDependency:
    dependency_id: str
    dependency_type: AgentDependencyType
    version_constraint: str
    required: bool
    scope: AgentScope | None = None
```

The version constraint must use the version-constraint syntax established by the corresponding platform contract.

### 5.3 AgentDefinition

```python
@dataclass(frozen=True)
class AgentDefinition:
    ref: AgentDefinitionRef
    name: str
    description: str
    required_capabilities: tuple[AgentCapability, ...]
    dependencies: tuple[AgentDependency, ...]
    contract_version: str
    metadata: Mapping[str, object]
    created_at: datetime
    created_by: str
```

`AgentDefinition` represents immutable definition content.

It does not contain a mutable lifecycle status.

### 5.4 AgentImplementation

```python
@dataclass(frozen=True)
class AgentImplementation:
    ref: AgentImplementationRef
    name: str
    supported_contract_versions: tuple[str, ...]
    provided_capabilities: tuple[AgentCapability, ...]
    dependencies: tuple[AgentDependency, ...]
    artifact_reference: str
    fingerprint: str
    provenance: str
    metadata: Mapping[str, object]
    created_at: datetime
    created_by: str
```

`AgentImplementation` represents immutable implementation metadata.

The implementation artifact itself is owned by ArtifactRepository. This model contains its reference and integrity information, not its executable content.

### 5.5 Catalog records

Lifecycle information is represented separately from immutable content.

```python
@dataclass(frozen=True)
class AgentDefinitionRecord:
    definition: AgentDefinition
    status: AgentDefinitionStatus
    registry_version: int
    status_updated_at: datetime


@dataclass(frozen=True)
class AgentImplementationRecord:
    implementation: AgentImplementation
    status: AgentImplementationStatus
    registry_version: int
    status_updated_at: datetime
```

A lifecycle transition changes the corresponding catalog record, not the underlying versioned definition or implementation.

The `registry_version` supports optimistic concurrency.

## 6. Resolution models

### 6.1 AgentResolutionRequest

```python
@dataclass(frozen=True)
class AgentResolutionRequest:
    agent_id: str
    scope: AgentScope
    project_id: str | None = None
    definition_version: str | None = None
    implementation_id: str | None = None
    implementation_version: str | None = None
```

Rules:

- `agent_id` and `scope` are mandatory.
- `PROJECT` requires `project_id`.
- `PLATFORM` requires `project_id is None`.
- `CUSTOM` uses the configured isolation policy.
- A supplied definition version is an exact constraint.
- A supplied implementation ID and/or version restricts implementation candidates.
- No latest-version selection is implicit.
- If the definition version is omitted, the registry may resolve only when exactly one eligible definition version exists.
- If more than one eligible definition version exists, the result is `AMBIGUOUS_RESOLUTION`.
- If implementation constraints are omitted, the explicit default association for the exact definition reference is required.
- A missing or invalid default is not silently replaced.

### 6.2 AgentResolution

```python
@dataclass(frozen=True)
class AgentResolution:
    resolution_id: str
    definition_ref: AgentDefinitionRef
    implementation_ref: AgentImplementationRef
    scope: AgentScope
    project_id: str | None
    contract_version: str
    verified_capabilities: tuple[AgentCapability, ...]
    verified_dependencies: tuple[AgentDependency, ...]
    fingerprint: str
    resolved_at: datetime
```

An AgentResolution identifies one exact compatible pairing.

It does not:

- Grant execution permissions.
- Instantiate an agent.
- Guarantee that the artifact remains available.
- Contain credentials.
- Create or modify an execution snapshot.

The referenced artifact must subsequently be verified by AgentImplementationLoader.

A resolution is immutable. A change to the default implementation does not modify existing resolution records.

## 7. Execution snapshot boundary

AgentManager owns and creates the execution snapshot.

The following types describe the information AgentManager may derive from a resolution and its other platform dependencies:

```python
@dataclass(frozen=True)
class ResolvedDependency:
    dependency_type: AgentDependencyType
    dependency_id: str
    resolved_version: str
    reference: str


@dataclass(frozen=True)
class AgentExecutionSnapshot:
    snapshot_id: str
    resolution_id: str
    definition_ref: AgentDefinitionRef
    implementation_ref: AgentImplementationRef
    contract_version: str
    artifact_reference: str
    fingerprint: str
    resolved_dependencies: tuple[ResolvedDependency, ...]
    created_at: datetime
```

This is an architectural boundary model, not an AgentRegistry-owned record or public AgentRegistry return type.

AgentManager extends its execution snapshot with the other execution inputs defined in the AgentManager interface.

AgentRegistry must not create, persist or modify an AgentExecutionSnapshot.

## 8. Default implementation models

```python
@dataclass(frozen=True)
class SetDefaultImplementationRequest:
    definition_ref: AgentDefinitionRef
    implementation_ref: AgentImplementationRef


@dataclass(frozen=True)
class AgentDefaultImplementation:
    definition_ref: AgentDefinitionRef
    implementation_ref: AgentImplementationRef
    updated_at: datetime
    updated_by: str
    registry_version: int
```

Rules:

- At most one default exists for an exact definition reference.
- The implementation must be ACTIVE.
- The implementation must be compatible with the exact definition.
- The association is transactional and auditable.
- A default change affects future resolutions only.
- Removing or invalidating a default never causes silent substitution.
- Scope and project identity are obtained from `definition_ref`; they must not be duplicated in the request.

## 9. Operation context and tracking

### 9.1 OperationContext

```python
@dataclass(frozen=True)
class OperationContext:
    actor_id: str
    correlation_id: str
    operation_id: str | None = None
    idempotency_key: str | None = None
    expected_registry_version: int | None = None
```

`actor_id` must originate from trusted authentication context. A caller must not be able to elevate privileges by supplying an arbitrary identity.

The context contains no passwords, tokens, API keys or raw credentials.

Authorization is evaluated by the central AuthorizationService.

`expected_registry_version` is used when an operation requires optimistic concurrency.

### 9.2 AgentRegistryOperation

```python
@dataclass(frozen=True)
class AgentRegistryOperation:
    operation_id: str
    operation_type: AgentRegistryOperationType
    status: AgentRegistryOperationStatus
    target_ref: AgentDefinitionRef | AgentImplementationRef | None
    initiated_by: str
    correlation_id: str
    created_at: datetime
    completed_at: datetime | None
```

`target_ref` may be absent for an operation that concerns a default association or registry-level recovery.

Operation states are independent of entity lifecycle states.

An `UNKNOWN` outcome must be reconciled before retry.

## 10. Validation reports

```python
@dataclass(frozen=True)
class ValidationCheck:
    check_id: str
    category: ValidationCategory
    passed: bool
    message: str
    details: Mapping[str, object] | None = None


@dataclass(frozen=True)
class AgentRegistryValidationReport:
    validation_id: str
    target_ref: AgentDefinitionRef | AgentImplementationRef
    valid: bool
    checks: tuple[ValidationCheck, ...]
    validated_at: datetime
    validator_version: str
    correlation_id: str
```

Reports are immutable and bound to one exact version.

A successful validation report may support a transition to `VALIDATED`.

It does not itself activate the entity or replace any required human approval.

A report for another version cannot be reused.

The lifecycle service must verify report applicability and recheck relevant external dependencies before activation when required by the validation policy.

## 11. Errors and result envelope

### 11.1 Error codes

```python
class AgentRegistryErrorCode(Enum):
    AGENT_NOT_FOUND = "AGENT_NOT_FOUND"
    DEFINITION_NOT_FOUND = "DEFINITION_NOT_FOUND"
    IMPLEMENTATION_NOT_FOUND = "IMPLEMENTATION_NOT_FOUND"
    DEFAULT_NOT_FOUND = "DEFAULT_NOT_FOUND"
    AMBIGUOUS_RESOLUTION = "AMBIGUOUS_RESOLUTION"
    INCOMPATIBLE_IMPLEMENTATION = "INCOMPATIBLE_IMPLEMENTATION"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    VALIDATION_STALE = "VALIDATION_STALE"
    DUPLICATE_VERSION = "DUPLICATE_VERSION"
    DEPENDENCY_ERROR = "DEPENDENCY_ERROR"
    INTEGRITY_ERROR = "INTEGRITY_ERROR"
    AUTHORIZATION_FAILED = "AUTHORIZATION_FAILED"
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    RESOURCE_LIMIT_EXCEEDED = "RESOURCE_LIMIT_EXCEEDED"
    OPERATION_IN_PROGRESS = "OPERATION_IN_PROGRESS"
    OPERATION_UNKNOWN = "OPERATION_UNKNOWN"
    INVALID_REQUEST = "INVALID_REQUEST"
    INTERNAL_ERROR = "INTERNAL_ERROR"
```

### 11.2 AgentRegistryError

```python
@dataclass(frozen=True)
class AgentRegistryError:
    code: AgentRegistryErrorCode
    message: str
    correlation_id: str
    operation_id: str | None = None
    details: Mapping[str, object] | None = None
    retryable: bool = False
```

### 11.3 AgentRegistryResult

```python
@dataclass(frozen=True)
class AgentRegistryResult(Generic[T]):
    success: bool
    data: T | None
    error: AgentRegistryError | None
```

Invariants:

- Success requires non-null `data` and `error is None`.
- Failure requires `data is None` and a non-null error.
- Data and error are never both present.
- Errors must be safe for the intended caller.
- Errors must not expose secrets, credentials, internal stack traces or sensitive artifact contents.
- `retryable` is advisory and does not authorize automatic retry.
- `OPERATION_UNKNOWN` requires reconciliation.

## 12. Queries and pagination

```python
@dataclass(frozen=True)
class PaginationRequest:
    limit: int = 100
    offset: int = 0


@dataclass(frozen=True)
class PaginationMetadata:
    limit: int
    offset: int
    total_count: int
    has_next: bool


@dataclass(frozen=True)
class PaginatedResult(Generic[T]):
    items: tuple[T, ...]
    pagination: PaginationMetadata


@dataclass(frozen=True)
class AgentRegistryQuery:
    scope: AgentScope | None = None
    project_id: str | None = None
    agent_id: str | None = None
    status: AgentDefinitionStatus | None = None
    limit: int = 100
    offset: int = 0
    sort: tuple[SortCriteria, ...] = ()


@dataclass(frozen=True)
class AgentImplementationQuery:
    implementation_id: str | None = None
    status: AgentImplementationStatus | None = None
    compatible_agent: AgentDefinitionRef | None = None
    limit: int = 100
    offset: int = 0
    sort: tuple[SortCriteria, ...] = ()


@dataclass(frozen=True)
class SortCriteria:
    field: str
    direction: SortDirection = SortDirection.ASC
```

Query rules:

- Queries are read-only, authorized and scope-aware.
- `project_id` in AgentRegistryQuery is valid only with `PROJECT` scope.
- Pagination limits are bounded by configuration.
- Offset cannot be negative.
- Ordering must be deterministic and include a stable secondary key.
- Sort fields are allow-listed.
- Arbitrary SQL or expressions are never accepted.
- Unauthorized records must not be exposed through result items or counts.
- Implementation queries return references and permitted metadata, never executable code or raw artifact contents.
- Compatibility filtering uses the compatibility validator.

## 13. Event contract

```python
@dataclass(frozen=True)
class AgentRegistryEvent:
    event_id: str
    event_type: str
    occurred_at: datetime
    correlation_id: str
    aggregate_ref: AgentDefinitionRef | AgentImplementationRef
    operation_id: str | None
    payload: Mapping[str, object]
```

Initial event types include:

- `AGENT_DEFINITION_REGISTERED`
- `AGENT_DEFINITION_VALIDATED`
- `AGENT_DEFINITION_ACTIVATED`
- `AGENT_DEFINITION_DISABLED`
- `AGENT_DEFINITION_DEPRECATED`
- `AGENT_IMPLEMENTATION_REGISTERED`
- `AGENT_IMPLEMENTATION_VALIDATED`
- `AGENT_IMPLEMENTATION_ACTIVATED`
- `AGENT_IMPLEMENTATION_DISABLED`
- `AGENT_IMPLEMENTATION_DEPRECATED`
- `AGENT_DEFAULT_IMPLEMENTATION_CHANGED`
- `AGENT_DEFAULT_IMPLEMENTATION_REMOVED`
- `AGENT_RESOLVED`

Events are immutable and published through Transactional Outbox.

They are informational and confer no permissions.

Consumers must be idempotent. Event payloads must exclude prompts, secrets, credentials and sensitive artifact contents.

## 14. Public facade

```python
class IAgentRegistry(Protocol):

    async def register_definition(
        self,
        definition: AgentDefinition,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def register_implementation(
        self,
        implementation: AgentImplementation,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def validate_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

    async def validate_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

    async def activate_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def activate_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def resolve_agent(
        self,
        request: AgentResolutionRequest,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentResolution]: ...

    async def set_default_implementation(
        self,
        request: SetDefaultImplementationRequest,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def get_default_implementation(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def remove_default_implementation(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def get_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentDefinitionRecord]: ...

    async def get_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentImplementationRecord]: ...

    async def list_definitions(
        self,
        query: AgentRegistryQuery,
        context: OperationContext,
    ) -> AgentRegistryResult[PaginatedResult[AgentDefinitionRecord]]: ...

    async def list_implementations(
        self,
        query: AgentImplementationQuery,
        context: OperationContext,
    ) -> AgentRegistryResult[PaginatedResult[AgentImplementationRecord]]: ...
```

Public method behavior:

- Registration creates immutable content and initial lifecycle metadata. It never activates.
- Validation returns an immutable report. A successful validation may update the lifecycle record to `VALIDATED`.
- Lifecycle methods return operation records.
- Resolution returns an exact immutable pairing.
- Default-setting returns the resulting association record.
- Default retrieval returns the exact association or `DEFAULT_NOT_FOUND`.
- Read methods return catalog records that combine immutable content with current lifecycle metadata.

The facade must not expose repository access or internal service instances.

## 15. Internal service ports

These ports are implementation contracts, not public application interfaces.

### 15.1 Registration service

```python
class IAgentRegistrationService(Protocol):

    async def register_definition(
        self,
        definition: AgentDefinition,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def register_implementation(
        self,
        implementation: AgentImplementation,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Responsibilities:

- Initial structural validation.
- Duplicate and version checks.
- Reference integrity.
- Immutable persistence.
- Initial lifecycle record creation.
- Operation tracking.
- Event scheduling.

Registration does not activate.

### 15.2 Resolution service

```python
class IAgentResolutionService(Protocol):

    async def resolve(
        self,
        request: AgentResolutionRequest,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentResolution]: ...
```

Responsibilities:

- Request and scope validation.
- Coherent catalog lookup.
- Definition-version eligibility.
- Candidate filtering.
- Compatibility verification.
- Explicit default lookup.
- Deterministic selection.
- Immutable resolution creation.

It must not create an agent instance or execution snapshot.

### 15.3 Implementation selection policy

```python
class IAgentImplementationSelectionPolicy(Protocol):

    def select(
        self,
        request: AgentResolutionRequest,
        candidates: Sequence[AgentImplementationRef],
        default_ref: AgentImplementationRef | None,
    ) -> AgentRegistryResult[AgentImplementationRef]: ...
```

The policy is deterministic, pure and side-effect-free.

It:

- Does not access repositories.
- Does not perform authorization.
- Does not perform compatibility validation.
- Does not mutate catalog state.
- Honors exact request constraints.
- Uses an explicit default when required.
- Rejects ambiguity.
- Never chooses latest implicitly.

Candidates supplied to the policy must already have passed the applicable compatibility and lifecycle checks.

### 15.4 Lifecycle service

```python
class IAgentLifecycleService(Protocol):

    async def activate_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_definition(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def activate_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_implementation(
        self,
        ref: AgentImplementationRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Responsibilities:

- Transition validation.
- Exact-version validation-report verification.
- Applicable approval verification through ApprovalService.
- Authorization through the central authorization mechanism.
- Optimistic concurrency.
- Atomic lifecycle persistence.
- Audit and event scheduling.

It does not modify immutable definition or implementation content.

### 15.5 Default implementation service

```python
class IAgentDefaultImplementationService(Protocol):

    async def set_default(
        self,
        request: SetDefaultImplementationRequest,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def get_default(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def remove_default(
        self,
        ref: AgentDefinitionRef,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Responsibilities:

- Uniqueness per exact definition reference.
- Active-status verification.
- Exact compatibility verification.
- Transactional association changes.
- Audit and event scheduling.

A default is never selected implicitly by version ordering.

## 16. Validator ports

### 16.1 Definition validator

```python
class IAgentDefinitionValidator(Protocol):

    async def validate(
        self,
        definition: AgentDefinition,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...
```

Checks structure, scope, contract references, required capabilities, dependencies and metadata.

### 16.2 Implementation validator

```python
class IAgentImplementationValidator(Protocol):

    async def validate(
        self,
        implementation: AgentImplementation,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...
```

Checks structure, supported contract versions, provided capabilities, dependencies, artifact reference, fingerprint, provenance and security/trust requirements.

It does not execute code or instantiate an agent.

### 16.3 Compatibility validator

```python
class IAgentCompatibilityValidator(Protocol):

    async def validate_compatibility(
        self,
        definition: AgentDefinition,
        implementation: AgentImplementation,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...
```

Evaluates one exact definition/implementation pair.

Checks include:

- Contract compatibility.
- Capability identifiers and versions.
- Capability parameter constraints.
- Dependency constraints.
- Scope and project restrictions.
- Applicable external dependency requirements.

It uses explicit contractual rules, not embeddings or semantic similarity.

Compatibility validation does not grant execution permissions.

## 17. Diagnostic and recovery ports

These services are internal and separately authorized.

```python
@dataclass(frozen=True)
class DiagnosticFinding:
    code: str
    severity: str
    message: str
    target_ref: AgentDefinitionRef | AgentImplementationRef | None
    details: Mapping[str, object] | None = None


@dataclass(frozen=True)
class DiagnosticReport:
    diagnostic_id: str
    target_ref: AgentDefinitionRef | AgentImplementationRef | None
    findings: tuple[DiagnosticFinding, ...]
    completed_at: datetime
    correlation_id: str
```

```python
class IAgentRegistryDiagnosticService(Protocol):

    async def diagnose(
        self,
        target_ref: AgentDefinitionRef | AgentImplementationRef | None,
        context: OperationContext,
    ) -> AgentRegistryResult[DiagnosticReport]: ...


class IAgentRegistryRecoveryService(Protocol):

    async def reconcile_operation(
        self,
        operation_id: str,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Diagnostics are read-only.

Recovery reconciles incomplete or unknown operations. It never bypasses validation or approval, changes immutable artifacts, instantiates agents or modifies active execution snapshots.

## 18. Repository and integration ports

Repository interfaces must expose domain-oriented operations rather than raw database access.

The implementation requires persistence ports for:

- Definition content.
- Definition lifecycle records.
- Implementation content.
- Implementation lifecycle records.
- Default associations.
- Operations.
- Validation reports.
- Resolution records, where persistence is required by the implementation policy.
- Event and Outbox records.

Integration dependencies:

**ContractRegistry**
- Contract lookup.
- Version compatibility metadata.

**ArtifactRepository**
- Artifact metadata lookup.
- Integrity and fingerprint verification.
- Artifact availability information.

**AuthorizationService**
- Central authorization decisions.
- Trusted actor identity and applicable policy context.

**ApprovalService**
- Retrieval and verification of applicable human approval decisions.

**ConfigurationManager**
- Operational limits and validation policies.

**EventPublisher**
- Outbox-backed event publication.

AgentManager is the consumer of the public AgentRegistry facade.

AgentImplementationLoader verifies the artifact referenced by a resolution.

No AgentRegistry interface exposes an execution method.

## 19. Error mapping

The public facade maps internal failures to the defined error codes.

At minimum:

- Missing definition → `DEFINITION_NOT_FOUND`.
- Missing implementation → `IMPLEMENTATION_NOT_FOUND`.
- Missing default association → `DEFAULT_NOT_FOUND`.
- Multiple eligible definition versions or implementation candidates → `AMBIGUOUS_RESOLUTION`.
- Failed exact-pair compatibility → `INCOMPATIBLE_IMPLEMENTATION`.
- Invalid lifecycle transition → `INVALID_STATE_TRANSITION`.
- Failed validation → `VALIDATION_FAILED`.
- No longer applicable validation report → `VALIDATION_STALE`.
- Duplicate exact version → `DUPLICATE_VERSION`.
- Dependency failure or cycle → `DEPENDENCY_ERROR`.
- Artifact fingerprint or reference mismatch → `INTEGRITY_ERROR`.
- Denied operation → `AUTHORIZATION_FAILED`.
- Stale registry version → `CONCURRENCY_CONFLICT`.
- Configured limit exceeded → `RESOURCE_LIMIT_EXCEEDED`.
- In-progress operation conflict → `OPERATION_IN_PROGRESS`.
- Unresolved outcome → `OPERATION_UNKNOWN`.
- Malformed request → `INVALID_REQUEST`.

Internal exceptions are logged with correlation identifiers and converted to safe public errors.

## 20. Contract invariants

Every implementation must preserve these invariants:

1. Registered definition and implementation content is immutable.
2. Lifecycle status is managed separately from versioned content.
3. Scope isolation is enforced on reads and writes.
4. Registration never implies activation.
5. Validation is bound to an exact version.
6. Activation requires applicable validation and approval.
7. Resolution returns one exact compatible pairing or a defined error.
8. Latest-version selection is never implicit.
9. Multiple eligible candidates without an explicit selection produce ambiguity.
10. A default is explicit, unique, active and compatible.
11. A default change affects future resolutions only.
12. Resolution does not grant permissions or instantiate an agent.
13. AgentManager, not AgentRegistry, creates the execution snapshot.
14. Existing execution snapshots are not changed by registry updates.
15. Unauthorized operations do not mutate persistent state.
16. Events are Outbox-backed and consumers must be idempotent.
17. Unknown operation outcomes are reconciled before retry.
18. Dependency validation does not grant access to the referenced resource.
19. AgentRegistry never executes implementation code.
20. No automatic implementation substitution is permitted.