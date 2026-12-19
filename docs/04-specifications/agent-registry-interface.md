# Agent Registry --- Interface Specification

**Project:** AI-Software-Development-Team\
**Document:** Agent Registry Interface Specification\
**Version:** 0.2\
**Status:** Draft for review\
**Date:** 2026-12-19

## 1. Purpose and scope

This document specifies the public Agent Registry contract, its
principal request/result models, and the internal service and validator
ports needed to implement it.

The public facade exposes catalog registration, validation, lifecycle
management, deterministic resolution, default association management,
and read-only queries. It does not expose repositories or internal
services.

Agent Registry does not instantiate or execute agents and does not grant
execution permissions.

## 2. Interface conventions

-   All I/O-facing operations are asynchronous.
-   Public operations receive an `OperationContext`.
-   Results use `AgentRegistryResult[T]`.
-   References are versioned and exact.
-   Returned collections are immutable tuples wrapped in pagination
    metadata.
-   Mutating operations are auditable and concurrency-aware.
-   Interfaces use language-neutral contracts; Python-like signatures
    below are illustrative.
-   `None` is used only where a successful operation has no domain
    payload.

## 3. Enumerations

``` python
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

class SortDirection(Enum):
    ASC = "ASC"
    DESC = "DESC"
```

Human approval is a separate workflow and must not be added as an entity
lifecycle status.

## 4. Identity and reference models

``` python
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

-   `agent_id`, `version`, and `implementation_id` are non-empty.
-   `PROJECT` requires a non-empty `project_id`.
-   `PLATFORM` requires `project_id is None`.
-   `CUSTOM` must comply with the configured custom-scope identity and
    isolation policy.
-   References always identify exact versions.

## 5. Domain models

``` python
@dataclass(frozen=True)
class AgentCapability:
    capability_id: str
    version: str
    parameters: Mapping[str, object] | None = None

@dataclass(frozen=True)
class AgentDependency:
    dependency_id: str
    dependency_type: AgentDependencyType
    version_constraint: str
    required: bool
    scope: AgentScope | None = None

@dataclass(frozen=True)
class AgentDefinition:
    ref: AgentDefinitionRef
    name: str
    description: str
    status: AgentDefinitionStatus
    required_capabilities: tuple[AgentCapability, ...]
    dependencies: tuple[AgentDependency, ...]
    contract_version: str
    metadata: Mapping[str, object]
    created_at: datetime
    created_by: str

@dataclass(frozen=True)
class AgentImplementation:
    ref: AgentImplementationRef
    name: str
    status: AgentImplementationStatus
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

Definitions describe requirements, not implementation. Implementations
describe a concrete artifact and its declared compatibility. Both are
immutable after registration. Lifecycle status changes are controlled
operations, not in-place edits to their versioned content.

`metadata` is supplementary and must not be used to bypass typed fields
or contractual validation. `provenance` identifies the origin category,
such as internally developed, platform-generated, or externally
incorporated.

## 6. Resolution models

``` python
@dataclass(frozen=True)
class AgentResolutionRequest:
    agent_id: str
    scope: AgentScope
    project_id: str | None = None
    definition_version: str | None = None
    implementation_id: str | None = None
    implementation_version: str | None = None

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

Resolution request rules:

-   `agent_id` and `scope` are mandatory.
-   `PROJECT` requires `project_id`; `PLATFORM` requires it to be null.
-   `CUSTOM` uses the configured custom-scope policy.
-   Supplied definition or implementation versions are exact
    constraints.
-   If implementation identity is omitted, the registry consults the
    explicit default association.
-   No implicit latest-version selection is permitted.
-   More than one eligible candidate without a unique explicit selection
    returns `AMBIGUOUS_RESOLUTION`.

`AgentResolution` is immutable. It is neither an authorization grant nor
an instantiated agent. The referenced artifact may still be unavailable;
the loader verifies availability and integrity.

## 7. Execution snapshot boundary

The AgentManager, not AgentRegistry, creates the execution snapshot:

``` python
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

This model is included to define the boundary between components. It is
owned and created by AgentManager from an exact resolution. It contains
no credentials or permissions and is immutable for the execution.

## 8. Defaults

``` python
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

There is at most one default implementation for an exact definition
reference. The selected implementation must be ACTIVE and compatible.
Setting or removing a default is transactional and auditable. A default
change affects future resolutions only.

Scope and project identity are already represented by `definition_ref`;
they must not be redundantly supplied as independent fields in this
request.

## 9. Operation context and operation tracking

``` python
@dataclass(frozen=True)
class OperationContext:
    actor_id: str
    correlation_id: str
    operation_id: str | None = None
    idempotency_key: str | None = None
    expected_registry_version: int | None = None

@dataclass(frozen=True)
class AgentRegistryOperation:
    operation_id: str
    operation_type: AgentRegistryOperationType
    status: AgentRegistryOperationStatus
    target_ref: AgentDefinitionRef | AgentImplementationRef
    initiated_by: str
    correlation_id: str
    created_at: datetime
    completed_at: datetime | None
```

`actor_id` must be established from a trusted authentication context;
callers must not be able to elevate privileges by supplying an arbitrary
actor identifier. `OperationContext` contains no passwords, tokens, API
keys, or raw credentials. Authorization is evaluated by the central
AuthorizationService.

An operation's `UNKNOWN` status requires reconciliation before retry.
Idempotency keys are used where the operation contract defines retry
semantics.

## 10. Validation reports

``` python
class ValidationCategory(Enum):
    STRUCTURE = "STRUCTURE"
    CONTRACT = "CONTRACT"
    CAPABILITIES = "CAPABILITIES"
    DEPENDENCIES = "DEPENDENCIES"
    INTEGRITY = "INTEGRITY"
    SECURITY = "SECURITY"
    COMPATIBILITY = "COMPATIBILITY"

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

Reports are immutable and bound to an exact version. A valid report does
not itself activate the target. Activation requires a valid report that
remains applicable to the exact version and any required human approval.

## 11. Errors and result envelope

``` python
class AgentRegistryErrorCode(Enum):
    AGENT_NOT_FOUND = "AGENT_NOT_FOUND"
    DEFINITION_NOT_FOUND = "DEFINITION_NOT_FOUND"
    IMPLEMENTATION_NOT_FOUND = "IMPLEMENTATION_NOT_FOUND"
    AMBIGUOUS_RESOLUTION = "AMBIGUOUS_RESOLUTION"
    INCOMPATIBLE_IMPLEMENTATION = "INCOMPATIBLE_IMPLEMENTATION"
    INVALID_STATE_TRANSITION = "INVALID_STATE_TRANSITION"
    VALIDATION_FAILED = "VALIDATION_FAILED"
    DUPLICATE_VERSION = "DUPLICATE_VERSION"
    DEPENDENCY_ERROR = "DEPENDENCY_ERROR"
    INTEGRITY_ERROR = "INTEGRITY_ERROR"
    AUTHORIZATION_FAILED = "AUTHORIZATION_FAILED"
    CONCURRENCY_CONFLICT = "CONCURRENCY_CONFLICT"
    RESOURCE_LIMIT_EXCEEDED = "RESOURCE_LIMIT_EXCEEDED"
    OPERATION_IN_PROGRESS = "OPERATION_IN_PROGRESS"
    OPERATION_UNKNOWN = "OPERATION_UNKNOWN"
    INTERNAL_ERROR = "INTERNAL_ERROR"

@dataclass(frozen=True)
class AgentRegistryError:
    code: AgentRegistryErrorCode
    message: str
    correlation_id: str
    operation_id: str | None = None
    details: Mapping[str, object] | None = None
    retryable: bool = False

@dataclass(frozen=True)
class AgentRegistryResult(Generic[T]):
    success: bool
    data: T | None
    error: AgentRegistryError | None
```

Result invariants:

-   success implies `data` is present and `error is None`;
-   failure implies `data is None` and `error` is present;
-   data and error are never both present;
-   errors are safe for the intended caller and never expose secrets or
    stack traces;
-   `retryable` is advisory and never authorizes an automatic retry;
-   `OPERATION_UNKNOWN` must be reconciled before retry.

## 12. Queries and pagination

``` python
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

@dataclass(frozen=True)
class AgentImplementationQuery:
    implementation_id: str | None = None
    status: AgentImplementationStatus | None = None
    compatible_agent: AgentDefinitionRef | None = None
    limit: int = 100
    offset: int = 0

@dataclass(frozen=True)
class SortCriteria:
    field: str
    direction: SortDirection = SortDirection.ASC
```

Queries are read-only, authorized, and scope-aware. `project_id` is
valid in `AgentRegistryQuery` only with `PROJECT` scope. Pagination
limits are bounded by configuration; offset cannot be negative. Ordering
is deterministic, with a stable secondary key. Sort fields are
allow-listed; callers cannot submit SQL or arbitrary expressions.

Implementation queries return references and permitted metadata, not
executable code or raw artifact contents. Compatibility filtering uses
the compatibility validator.

## 13. Event contract

``` python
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

-   `AGENT_DEFINITION_REGISTERED`
-   `AGENT_DEFINITION_VALIDATED`
-   `AGENT_DEFINITION_ACTIVATED`
-   `AGENT_DEFINITION_DISABLED`
-   `AGENT_DEFINITION_DEPRECATED`
-   corresponding implementation events;
-   `AGENT_RESOLVED`.

Events are immutable, published through the Transactional Outbox, and
consumed idempotently. They are informational and confer no permissions.
Payloads must exclude prompts, secrets, credentials, and sensitive
artifact contents.

## 14. Public facade

The public interface is:

``` python
class IAgentRegistry(Protocol):

    async def register_definition(
        self, definition: AgentDefinition, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def register_implementation(
        self, implementation: AgentImplementation, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def validate_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

    async def validate_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

    async def activate_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def activate_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def resolve_agent(
        self, request: AgentResolutionRequest, context: OperationContext
    ) -> AgentRegistryResult[AgentResolution]: ...

    async def set_default_implementation(
        self, request: SetDefaultImplementationRequest, context: OperationContext
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def remove_default_implementation(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def get_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentDefinition]: ...

    async def get_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentImplementation]: ...

    async def list_definitions(
        self, query: AgentRegistryQuery, context: OperationContext
    ) -> AgentRegistryResult[PaginatedResult[AgentDefinition]]: ...

    async def list_implementations(
        self, query: AgentImplementationQuery, context: OperationContext
    ) -> AgentRegistryResult[PaginatedResult[AgentImplementation]]: ...
```

Mutating public methods return operation records where the operation
itself is asynchronous or auditable. Validation returns its report.
Resolution and default-setting return their resulting domain records.

## 15. Internal service ports

These interfaces are internal implementation contracts and are not
exposed to application callers.

### 15.1 Registration

``` python
class IAgentRegistrationService(Protocol):
    async def register_definition(
        self, definition: AgentDefinition, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def register_implementation(
        self, implementation: AgentImplementation, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Responsibilities: initial structure validation, duplicate/version
checks, reference integrity, immutable persistence, operation tracking,
and event scheduling. Registration does not activate.

### 15.2 Resolution

``` python
class IAgentResolutionService(Protocol):
    async def resolve(
        self, request: AgentResolutionRequest, context: OperationContext
    ) -> AgentRegistryResult[AgentResolution]: ...
```

Responsibilities: request validation, scope-aware lookup, candidate
filtering, compatibility checks, default lookup, deterministic
selection, and immutable resolution creation.

### 15.3 Selection policy

``` python
class IAgentImplementationSelectionPolicy(Protocol):
    def select(
        self,
        request: AgentResolutionRequest,
        candidates: Sequence[AgentImplementationRef],
        default_ref: AgentImplementationRef | None,
    ) -> AgentRegistryResult[AgentImplementationRef]: ...
```

This policy is deterministic and side-effect-free. It does not access
repositories, perform authorization, or validate implementation code. It
honors exact constraints, uses an explicit default when appropriate, and
rejects ambiguity. It never chooses latest implicitly.

### 15.4 Lifecycle

``` python
class IAgentLifecycleService(Protocol):
    async def activate_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_definition(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def activate_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def disable_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...

    async def deprecate_implementation(
        self, ref: AgentImplementationRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

Responsibilities: transition validation, current validation-report
verification, approval checks through the approval workflow,
authorization, optimistic concurrency, atomic persistence, audit, and
event scheduling.

### 15.5 Defaults

``` python
class IAgentDefaultImplementationService(Protocol):
    async def set_default(
        self, request: SetDefaultImplementationRequest, context: OperationContext
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def get_default(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentDefaultImplementation]: ...

    async def remove_default(
        self, ref: AgentDefinitionRef, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

The service guarantees uniqueness per exact definition reference,
verifies active status and compatibility, and performs changes
transactionally.

## 16. Validator ports

``` python
class IAgentDefinitionValidator(Protocol):
    async def validate(
        self, definition: AgentDefinition, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

class IAgentImplementationValidator(Protocol):
    async def validate(
        self, implementation: AgentImplementation, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...

class IAgentCompatibilityValidator(Protocol):
    async def validate_compatibility(
        self,
        definition: AgentDefinition,
        implementation: AgentImplementation,
        context: OperationContext,
    ) -> AgentRegistryResult[AgentRegistryValidationReport]: ...
```

Definition validation checks structure, scope, contract references,
required capabilities, dependencies, and metadata.

Implementation validation checks structure, supported contract versions,
provided capabilities, dependencies, artifact reference, fingerprint,
provenance, and security/trust requirements. It does not execute code or
create an instance.

Compatibility validation evaluates one exact pair, including contract
compatibility, capability identifiers/versions/parameters, dependency
constraints, scope/project restrictions, and external requirements. It
uses explicit contractual rules, not embeddings, and does not authorize
execution.

## 17. Diagnostics and recovery ports

Diagnostics and recovery are internal and separately authorized:

``` python
class IAgentRegistryDiagnosticService(Protocol):
    async def diagnose(
        self, target_ref: AgentDefinitionRef | AgentImplementationRef | None,
        context: OperationContext
    ) -> AgentRegistryResult[DiagnosticReport]: ...

class IAgentRegistryRecoveryService(Protocol):
    async def reconcile_operation(
        self, operation_id: str, context: OperationContext
    ) -> AgentRegistryResult[AgentRegistryOperation]: ...
```

`DiagnosticReport` is a read-only report of catalog, reference,
fingerprint, default, dependency, operation, repository, and Outbox
consistency. Recovery reconciles incomplete/unknown operations; it never
bypasses validation or approval and never changes immutable artifacts.

## 18. Repository and integration ports

Repository interfaces should expose domain-oriented operations rather
than raw database access. At minimum, the implementation requires
persistence ports for definitions, implementations, defaults,
operations, validation reports, and event/outbox records.

Integration dependencies:

-   `ContractRegistry`: contract lookup and version compatibility
    metadata;
-   `ArtifactRepository`: artifact metadata and integrity lookup;
-   `AuthorizationService`: centralized policy decisions;
-   `ConfigurationManager`: operational limits and policies;
-   `EventPublisher`: Outbox-backed event publication.

AgentManager is the consumer of the public facade.
AgentImplementationLoader verifies the artifact referenced by a
resolution. No registry interface should expose an execution method.

## 19. Error mapping

The facade maps internal failures to the public error codes. At minimum:

-   missing definition/implementation → corresponding not-found code;
-   multiple eligible candidates → `AMBIGUOUS_RESOLUTION`;
-   failed pair validation → `INCOMPATIBLE_IMPLEMENTATION`;
-   invalid transition → `INVALID_STATE_TRANSITION`;
-   duplicate exact version → `DUPLICATE_VERSION`;
-   dependency failure/cycle → `DEPENDENCY_ERROR`;
-   artifact fingerprint/reference mismatch → `INTEGRITY_ERROR`;
-   denied action → `AUTHORIZATION_FAILED`;
-   stale registry version → `CONCURRENCY_CONFLICT`;
-   configured limit exceeded → `RESOURCE_LIMIT_EXCEEDED`;
-   unresolved outcome → `OPERATION_UNKNOWN`.

Internal exceptions are logged with correlation identifiers and
converted to safe public errors.

## 20. Contract invariants

Every implementation must preserve these invariants:

1.  Registered version content is immutable.
2.  Scope isolation is enforced on reads and writes.
3.  Registration never implies activation.
4.  Activation requires exact-version validation and applicable
    approval.
5.  Resolution returns one exact compatible pairing or a defined error.
6.  Latest-version selection is never implicit.
7.  A default is explicit, unique, active, and compatible.
8.  Resolution does not grant permissions or instantiate an agent.
9.  Existing execution snapshots are not changed by registry updates.
10. Unauthorized operations do not mutate persistent state.
11. Events are outbox-backed and consumers must be idempotent.
12. Unknown operation outcomes are reconciled before retry.
