# ModelRegistry — Public Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** ModelRegistry Interface  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/04-specifications/model-registry-interface.md`

---

## 1. Purpose

This document defines the public interface and data contracts of `ModelRegistry`.

It translates the responsibilities established in:

- `docs/03-architecture/model-registry-design.md`

into explicit contracts that can be implemented and tested.

`ModelRegistry` maintains the versioned catalog of LLM providers, models, capabilities and agent-model assignments.

It provides reliable catalog information to `ModelSelector` and other authorized platform components.

It does not execute LLM requests, select models for agent invocations or determine real-time provider availability.

## 2. Interface Design Principles

The public interface follows these principles:

1. Definitions and returned snapshots are immutable.
2. Model and provider versions are explicit.
3. Historical versions remain addressable.
4. Administrative operations are separated from read operations.
5. Business and lifecycle rules remain inside ModelRegistry.
6. Persistence is accessed through internal repositories.
7. Secrets and credentials are never exposed through catalog contracts.
8. Changes to active definitions create new versions.
9. Compatibility information must preserve its evidence level.
10. Errors are represented through the platform error contract.
11. All administrative operations support traceability and authorization context.
12. The interface does not expose repository or database operations.

## 3. Public Interface

### 3.1 ModelRegistry

The public facade exposes catalog queries and administrative operations.

```python
class ModelRegistry(Protocol):

    def register_provider(
        self,
        request: "ProviderRegistrationRequest",
    ) -> "RegistryOperationResult":
        ...

    def register_model(
        self,
        request: "ModelRegistrationRequest",
    ) -> "RegistryOperationResult":
        ...

    def register_capability(
        self,
        request: "CapabilityRegistrationRequest",
    ) -> "RegistryOperationResult":
        ...

    def create_assignment(
        self,
        request: "AgentModelAssignmentRequest",
    ) -> "RegistryOperationResult":
        ...

    def get_provider(
        self,
        query: "ProviderQuery",
    ) -> "ProviderQueryResult":
        ...

    def get_model(
        self,
        query: "ModelQuery",
    ) -> "ModelQueryResult":
        ...

    def find_models(
        self,
        query: "ModelSearchQuery",
    ) -> "ModelSearchResult":
        ...

    def get_capabilities(
        self,
        query: "CapabilityQuery",
    ) -> "CapabilityQueryResult":
        ...

    def get_assignment(
        self,
        query: "AssignmentQuery",
    ) -> "AssignmentQueryResult":
        ...

    def find_assignments(
        self,
        query: "AssignmentSearchQuery",
    ) -> "AssignmentSearchResult":
        ...

    def validate_provider(
        self,
        request: "ProviderValidationRequest",
    ) -> "RegistryOperationResult":
        ...

    def validate_model(
        self,
        request: "ModelValidationRequest",
    ) -> "RegistryOperationResult":
        ...

    def validate_assignment(
        self,
        request: "AssignmentValidationRequest",
    ) -> "RegistryOperationResult":
        ...

    def request_activation(
        self,
        request: "DefinitionActivationRequest",
    ) -> "RegistryOperationResult":
        ...

    def deprecate_definition(
        self,
        request: "DefinitionDeprecationRequest",
    ) -> "RegistryOperationResult":
        ...

    def get_operation(
        self,
        operation_id: str,
    ) -> "RegistryOperationResult":
        ...
```

The facade coordinates internal services. It does not expose internal repositories or validators.

### 3.2 Interface boundaries

The interface does not provide:

- Provider invocation methods.
- Availability or health-check execution.
- Model selection methods.
- Runtime fallback execution.
- Secret retrieval.
- Direct repository access.
- Arbitrary database queries.
- Direct modification of persisted definitions.

Provider connectivity and runtime availability belong to `LLMService` and its internal components.

Model selection belongs to `ModelSelector`.

## 4. Common Contract Conventions

### 4.1 Identifiers

Identifiers are stable, non-empty strings.

The following identifiers are distinct:

- `provider_id`
- `model_id`
- `capability_id`
- `assignment_id`
- `operation_id`
- `version`

The platform must not infer that two definitions are identical merely because their descriptive names match.

### 4.2 Version references

A version reference identifies one exact definition version.

```python
@dataclass(frozen=True)
class DefinitionReference:
    definition_id: str
    version: str
```

A reference must never silently resolve to a different version.

When a query omits a version, the registry may apply the documented current-version resolution rule. The result must identify the exact version returned.

### 4.3 Authorization context

Administrative operations require trusted authorization context supplied by the platform.

```python
@dataclass(frozen=True)
class RegistryExecutionContext:
    actor_id: str
    actor_type: str
    project_id: str | None
    correlation_id: str
    causation_id: str | None
```

This context is not a substitute for authorization.

The Orchestrator remains responsible for authorization before invoking protected administrative operations.

The registry may perform additional validation as defense in depth.

Actor identity must not be trusted when supplied as an arbitrary field inside an administrative request.

### 4.4 Operation result

Administrative operations return a common result.

```python
@dataclass(frozen=True)
class RegistryOperationResult:
    operation_id: str
    status: RegistryOperationStatus
    resource_reference: DefinitionReference | None
    validation_report_id: str | None
    error: PlatformError | None
```

Operation statuses:

- `PENDING`
- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

`UNKNOWN` means the registry cannot yet establish whether the requested operation was committed.

It must not be treated as a confirmed failure.

The same logical operation must not be executed again merely because its outcome is unknown.

The caller can use `get_operation` to retrieve the latest persisted operation state.

## 5. Provider Contracts

### 5.1 ProviderDefinition

```python
@dataclass(frozen=True)
class ProviderDefinition:
    provider_id: str
    version: str
    name: str
    provider_type: str
    adapter_id: str
    adapter_version: str
    configuration_schema: Mapping[str, object]
    supported_features: frozenset[str]
    status: "DefinitionLifecycleStatus"
```

`configuration_schema` describes the configuration structure, not its secret values.

Credentials, API keys and other sensitive values must not be stored in this contract.

### 5.2 ProviderRegistrationRequest

```python
@dataclass(frozen=True)
class ProviderRegistrationRequest:
    definition: ProviderDefinition
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Registration must validate:

- Required identifiers and versions.
- Provider type.
- Adapter reference and version.
- Configuration schema structure.
- Supported feature declarations.
- Version uniqueness and immutability.

A registration request cannot overwrite an existing version.

### 5.3 ProviderQuery

```python
@dataclass(frozen=True)
class ProviderQuery:
    provider_id: str
    version: str | None = None
```

### 5.4 ProviderQueryResult

```python
@dataclass(frozen=True)
class ProviderQueryResult:
    provider: ProviderDefinition | None
    error: PlatformError | None
```

A missing provider is represented by `provider=None` when the query itself was valid.

An invalid query or access failure is represented through the platform error contract.

## 6. Model Contracts

### 6.1 ModelDefinition

```python
@dataclass(frozen=True)
class ModelDefinition:
    model_id: str
    version: str
    name: str
    provider_id: str
    provider_version: str
    model_identifier: str
    capabilities: tuple["ModelCapabilityEvidence", ...]
    context_window: int | None
    output_limit: int | None
    supported_parameters: Mapping[str, object]
    technical_characteristics: Mapping[str, object]
    status: "DefinitionLifecycleStatus"
```

`model_id` is the stable logical identity used by the platform.

`model_identifier` is the concrete identifier expected by the provider.

The two identifiers must not be treated as interchangeable.

### 6.2 ModelCapabilityEvidence

```python
@dataclass(frozen=True)
class ModelCapabilityEvidence:
    capability_id: str
    evidence_level: "CapabilityEvidenceLevel"
    verified_at: datetime | None
    verification_reference: str | None
    tested_provider_version: str | None
    tested_adapter_version: str | None
```

Evidence levels:

- `DECLARED`
- `VERIFIED`
- `ESTIMATED`

`DECLARED` means the capability is reported by documentation, provider information or configuration.

`VERIFIED` means the capability has been confirmed by a relevant test.

`ESTIMATED` means the value is an approximation or derived characteristic.

The registry must not silently promote declared or estimated evidence to verified evidence.

### 6.3 ModelRegistrationRequest

```python
@dataclass(frozen=True)
class ModelRegistrationRequest:
    definition: ModelDefinition
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Registration validates:

- Provider existence and exact version.
- Model identity and version.
- Provider-specific model identifier.
- Capability references.
- Technical limits and parameter definitions.
- Compatibility with the referenced provider definition.

A model cannot reference a nonexistent or incompatible provider version.

### 6.4 ModelQuery

```python
@dataclass(frozen=True)
class ModelQuery:
    model_id: str
    version: str | None = None
```

### 6.5 ModelQueryResult

```python
@dataclass(frozen=True)
class ModelQueryResult:
    model: ModelDefinition | None
    error: PlatformError | None
```

### 6.6 ModelSearchQuery

```python
@dataclass(frozen=True)
class ModelSearchQuery:
    provider_id: str | None = None
    required_capabilities: frozenset[str] = frozenset()
    status: "DefinitionLifecycleStatus | None" = None
    include_deprecated: bool = False
    page_size: int = 50
    cursor: str | None = None
```

The search query supports catalog filtering only.

It does not perform model selection or decide whether a model is suitable for a particular agent invocation.

### 6.7 ModelSearchResult

```python
@dataclass(frozen=True)
class ModelSearchResult:
    models: tuple[ModelDefinition, ...]
    next_cursor: str | None
    error: PlatformError | None
```

Pagination must be stable for a consistent catalog snapshot.

The result must contain exact model versions.

## 7. Capability Contracts

### 7.1 CapabilityDefinition

```python
@dataclass(frozen=True)
class CapabilityDefinition:
    capability_id: str
    name: str
    description: str
    version: str
    status: "CapabilityLifecycleStatus"
```

Capability lifecycle:

- `ACTIVE`
- `DEPRECATED`

A deprecated capability remains available for historical references but must not be introduced into new definitions unless an explicit compatibility policy permits it.

### 7.2 CapabilityRegistrationRequest

```python
@dataclass(frozen=True)
class CapabilityRegistrationRequest:
    definition: CapabilityDefinition
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

### 7.3 CapabilityQuery

```python
@dataclass(frozen=True)
class CapabilityQuery:
    include_deprecated: bool = False
    page_size: int = 100
    cursor: str | None = None
```

### 7.4 CapabilityQueryResult

```python
@dataclass(frozen=True)
class CapabilityQueryResult:
    capabilities: tuple[CapabilityDefinition, ...]
    next_cursor: str | None
    error: PlatformError | None
```

Capability identifiers are validated against the catalog. Arbitrary unregistered capability strings must not be accepted as valid references.

## 8. Agent Model Assignment Contracts

### 8.1 AgentModelAssignment

```python
@dataclass(frozen=True)
class AgentModelAssignment:
    assignment_id: str
    version: str
    scope: "AssignmentScope"
    agent_id: str | None
    task_type: str | None
    model_reference: DefinitionReference
    priority: int
    configuration: Mapping[str, object]
    status: "AssignmentLifecycleStatus"
```

Assignment scopes:

- `PLATFORM`
- `AGENT`
- `TASK`

Scope-specific fields must be consistent:

- `PLATFORM`: no `agent_id` or `task_type`.
- `AGENT`: requires `agent_id`.
- `TASK`: requires the task classification or identifier defined by the platform assignment policy.

The exact task-scope identity must follow the platform's task classification contract. It must not be inferred from an arbitrary unvalidated string.

### 8.2 AgentModelAssignmentRequest

```python
@dataclass(frozen=True)
class AgentModelAssignmentRequest:
    assignment: AgentModelAssignment
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Assignment creation validates:

- Exact model reference.
- Model lifecycle status.
- Assignment scope.
- Scope-specific identity.
- Configuration compatibility.
- Priority validity.
- Applicable platform constraints.

An assignment does not grant the agent permission to use the model or override platform policy.

### 8.3 AssignmentQuery

```python
@dataclass(frozen=True)
class AssignmentQuery:
    assignment_id: str
    version: str | None = None
```

### 8.4 AssignmentQueryResult

```python
@dataclass(frozen=True)
class AssignmentQueryResult:
    assignment: AgentModelAssignment | None
    error: PlatformError | None
```

### 8.5 AssignmentSearchQuery

```python
@dataclass(frozen=True)
class AssignmentSearchQuery:
    scope: "AssignmentScope | None" = None
    agent_id: str | None = None
    task_type: str | None = None
    status: "AssignmentLifecycleStatus | None" = None
    page_size: int = 50
    cursor: str | None = None
```

### 8.6 AssignmentSearchResult

```python
@dataclass(frozen=True)
class AssignmentSearchResult:
    assignments: tuple[AgentModelAssignment, ...]
    next_cursor: str | None
    error: PlatformError | None
```

## 9. Validation Contracts

### 9.1 Validation Requests

```python
@dataclass(frozen=True)
class ProviderValidationRequest:
    provider_reference: DefinitionReference
    execution_context: RegistryExecutionContext
    idempotency_key: str


@dataclass(frozen=True)
class ModelValidationRequest:
    model_reference: DefinitionReference
    execution_context: RegistryExecutionContext
    idempotency_key: str


@dataclass(frozen=True)
class AssignmentValidationRequest:
    assignment_reference: DefinitionReference
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Validation applies to one exact version.

A validation operation must not silently validate a newer or different version.

### 9.2 Validation Report

```python
@dataclass(frozen=True)
class ValidationReport:
    report_id: str
    resource_reference: DefinitionReference
    result: "ValidationResultStatus"
    checks: tuple["ValidationCheckResult", ...]
    created_at: datetime
    validator_version: str
```

Validation result statuses:

- `PASSED`
- `FAILED`
- `INCOMPLETE`

### 9.3 ValidationCheckResult

```python
@dataclass(frozen=True)
class ValidationCheckResult:
    check_id: str
    status: "ValidationCheckStatus"
    message: str | None
    evidence_reference: str | None
```

Check statuses:

- `PASSED`
- `FAILED`
- `SKIPPED`
- `NOT_APPLICABLE`

Validation reports are immutable historical records.

A later validation creates a new report. It does not rewrite a previous report.

### 9.4 Validation boundaries

Provider validation may check adapter registration, adapter compatibility and configuration schema.

Model validation may check provider references, capability references, technical limits and parameter definitions.

Assignment validation may check model references, scope and configuration compatibility.

Connectivity tests and runtime availability checks are not implied by catalog validation. They require an explicit integration mechanism and applicable environment.

A successful validation does not automatically approve or activate a definition.

## 10. Lifecycle Contracts

### 10.1 Lifecycle statuses

Provider and model definitions use:

- `DRAFT`
- `VALIDATED`
- `APPROVED`
- `ACTIVE`
- `DEPRECATED`

Assignments use a lifecycle appropriate to their administrative activation and retirement.

Capability definitions use:

- `ACTIVE`
- `DEPRECATED`

The registry must enforce the transition rules established by its approved design and the platform approval policy.

### 10.2 DefinitionActivationRequest

```python
@dataclass(frozen=True)
class DefinitionActivationRequest:
    resource_reference: DefinitionReference
    approval_reference: str | None
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Activation requires:

- Applicable validation completed successfully.
- Required human approval, when applicable.
- All required references still valid.
- Authorization by the platform.
- Atomic persistence of the lifecycle change and its audit/event information.

An agent recommendation is not an approval.

The registry must not infer human approval from a successful validation.

### 10.3 DefinitionDeprecationRequest

```python
@dataclass(frozen=True)
class DefinitionDeprecationRequest:
    resource_reference: DefinitionReference
    reason: str
    execution_context: RegistryExecutionContext
    idempotency_key: str
```

Deprecation prevents the definition from being used in new selections according to the applicable policy.

Historical references remain available.

Deprecation must not silently modify existing execution snapshots or rewrite historical assignments.

## 11. Assignment Resolution Information

`ModelRegistry` provides catalog information. It does not resolve the effective assignment for a particular invocation.

To support `ModelSelector`, the registry must expose enough information to retrieve:

- Applicable assignment definitions.
- Exact model references.
- Assignment scopes and priorities.
- Assignment configuration.
- Lifecycle status.

The selector applies precedence and resolves ambiguity according to its own contract.

The registry must not return an arbitrary “best” assignment.

## 12. Errors

Operations use the platform's common `PlatformError` contract.

The following error codes are expected where applicable:

| Error code | Meaning |
|---|---|
| `PROVIDER_NOT_FOUND` | Provider or exact version does not exist. |
| `MODEL_NOT_FOUND` | Model or exact version does not exist. |
| `CAPABILITY_NOT_FOUND` | Capability reference does not exist. |
| `ASSIGNMENT_NOT_FOUND` | Assignment or exact version does not exist. |
| `DUPLICATE_DEFINITION` | A conflicting definition version already exists. |
| `INVALID_DEFINITION` | Definition structure or values are invalid. |
| `INVALID_REFERENCE` | A referenced resource is invalid. |
| `INCOMPATIBLE_PROVIDER` | Model is incompatible with its provider definition. |
| `INCOMPATIBLE_MODEL` | Assignment configuration is incompatible with its model. |
| `INVALID_LIFECYCLE_TRANSITION` | Requested lifecycle transition is not allowed. |
| `VALIDATION_FAILED` | Required validation did not pass. |
| `APPROVAL_REQUIRED` | Required human approval is missing. |
| `APPROVAL_INVALID` | Approval does not apply to the exact requested version. |
| `VERSION_CONFLICT` | Optimistic concurrency or version precondition failed. |
| `IDEMPOTENCY_CONFLICT` | Same idempotency key used with different request content. |
| `OPERATION_IN_PROGRESS` | Equivalent operation is already being processed. |
| `OPERATION_OUTCOME_UNKNOWN` | Operation outcome cannot yet be confirmed. |
| `UNAUTHORIZED` | Operation is not authorized. |
| `DEPENDENCY_UNAVAILABLE` | Required internal dependency is unavailable. |
| `INTERNAL_ERROR` | Unexpected internal failure. |

Errors must not disclose credentials, secret values, internal connection strings or sensitive provider configuration.

## 13. Idempotency and Concurrency

### 13.1 Idempotent administrative operations

Registration, validation, assignment creation, activation and deprecation requests require an idempotency key.

The registry computes a request fingerprint from the semantically relevant request content.

Rules:

- Same key and same fingerprint: return the original operation.
- Same key and different fingerprint: return `IDEMPOTENCY_CONFLICT`.
- Operation in progress: return or reference the existing operation.
- Confirmed completion: return the persisted result.
- Unknown outcome: preserve uncertainty and expose the existing operation reference.

### 13.2 Version concurrency

Definitions are immutable after registration.

A new version is required for a semantic change.

Concurrent attempts to register the same logical identity and version must not produce conflicting definitions.

Lifecycle transitions must use optimistic concurrency or an equivalent atomic mechanism to prevent incompatible concurrent changes.

### 13.3 Atomic persistence

Where an operation changes persistent state and emits a domain event, the state change and corresponding Outbox record must be committed atomically.

The registry does not assume a global transaction with ApprovalService, Event Log consumers or other components.

## 14. Events and Audit

The registry publishes events for relevant catalog changes using the platform's established EventPublisher and Outbox contracts.

Expected event categories include:

- `PROVIDER_REGISTERED`
- `MODEL_REGISTERED`
- `CAPABILITY_REGISTERED`
- `MODEL_ASSIGNMENT_CREATED`
- `PROVIDER_VALIDATED`
- `MODEL_VALIDATED`
- `ASSIGNMENT_VALIDATED`
- `DEFINITION_ACTIVATED`
- `DEFINITION_DEPRECATED`

Events must identify the exact affected resource and version.

Audit records must preserve:

- Actor identity from trusted context.
- Operation identifier.
- Resource reference.
- Previous and resulting lifecycle status, when applicable.
- Timestamp.
- Correlation and causation identifiers.
- Relevant validation and approval references.

Events and audit records must not contain secret values.

## 15. Read Consistency and Historical References

A query for an explicit version returns that exact version or a not-found result.

A query without a version follows the documented current-version resolution policy and returns the resolved version explicitly.

Historical definitions remain readable according to authorization policy.

Deprecated definitions remain available for historical execution analysis but are not eligible for new selection.

The registry must not silently replace historical references with current versions.

## 16. Security and Authorization

The Orchestrator is responsible for authorizing administrative and protected operations.

ModelRegistry must:

- Require trusted execution context for administrative operations.
- Reject missing or invalid context.
- Validate resource references and scope.
- Prevent cross-project or cross-scope modifications where applicable.
- Avoid exposing secret material.
- Preserve audit information.
- Apply defense-in-depth validation.

Read operations are subject to platform authorization policy. The interface does not imply that every catalog query is public.

## 17. Dependencies

ModelRegistry depends on abstractions for:

- ProviderRepository.
- ModelRepository.
- CapabilityRepository.
- AgentModelAssignmentRepository.
- Validation report persistence.
- Registry operation persistence.
- EventPublisher / Transactional Outbox.
- Trusted authorization context.
- Platform clock and identifier generation where required.

It may consult:

- AgentRegistry or the corresponding agent-definition contract to validate agent references.
- Adapter registry contracts to validate adapter references.
- ApprovalService to verify applicable approval references.

These dependencies do not transfer ownership of agents, adapters or approvals to ModelRegistry.

ModelRegistry does not depend on concrete SQLite implementations in its public contracts.

## 18. Implementation Constraints

The implementation must preserve these boundaries:

1. Repositories do not contain lifecycle or selection policy.
2. ModelRegistry does not perform model selection.
3. ModelRegistry does not perform LLM inference.
4. ModelRegistry does not manage provider availability.
5. ModelRegistry does not store secrets.
6. Validation does not imply activation.
7. Approval is not inferred from agent output.
8. Active definitions are not modified in place.
9. Historical versions are not rewritten.
10. Cross-component operations do not assume a global transaction.

## 19. Deferred Implementation Details

The following details must be resolved during implementation design without changing the public responsibilities defined here:

- Exact lifecycle transition matrix.
- Exact representation of task-scope assignment identity.
- Exact request fingerprint algorithm.
- Pagination ordering and cursor encoding.
- Validation evidence storage format.
- Approval reference verification mechanism.
- Event envelope and schema versioning details.
- Retention policy for operation and validation history.
- Exact database constraints and indexes.
- Detailed capability evidence freshness rules.

Any decision that changes public behavior or contract semantics must be reflected in a new specification version.

## 20. Acceptance Criteria

The interface is considered correctly implemented when:

- All public methods conform to the declared contracts.
- Provider, model, capability and assignment references are version-safe.
- Definitions cannot be overwritten.
- Invalid references are rejected.
- Capability evidence levels are preserved.
- Validation reports are immutable.
- Validation does not activate definitions.
- Required approval is enforced.
- Lifecycle changes are authorized and auditable.
- Idempotency prevents duplicate administrative operations.
- Concurrent updates cannot create inconsistent lifecycle states.
- Events are published reliably through the established Outbox mechanism.
- Historical references remain resolvable.
- Secret values are never exposed.
- ModelSelector can retrieve the catalog information it needs without accessing repositories directly.
- No model inference or runtime availability logic is implemented in ModelRegistry.