# Configuration Management — Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/configuration-management-interface.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the public interfaces, internal contracts and principal data structures of Configuration Management.

It translates the responsibilities and architectural boundaries established in:

- `docs/03-architecture/configuration-management-design.md`
- `docs/03-architecture/components.md`

The specification defines:

- Configuration identities, versions and scopes.
- Configuration schema references and versioning.
- Configuration creation and retrieval.
- Configuration resolution and effective snapshots.
- Structural and semantic validation.
- Configuration activation and rollback.
- Configuration comparison and deprecation.
- Operation tracking, idempotency and recovery.
- Event publication contracts.
- Internal component interfaces.
- Integration boundaries with specialized platform components.

The initial implementation targets Python and SQLite.

The public contracts must not expose YAML, JSON, SQLite, filesystem paths or other infrastructure-specific implementation details.

## 2. Scope and Ownership

### 2.1 Configuration Management responsibilities

Configuration Management owns:

- Shared platform configuration versions.
- Shared project configuration versions.
- Configuration resolution rules.
- Effective configuration snapshots.
- Common schema registration metadata.
- Common structural validation coordination.
- Configuration activation references and history.
- Configuration operation tracking.
- Configuration diagnostics.

### 2.2 Explicit exclusions

Configuration Management does not own:

| Information or responsibility | Authoritative owner |
|---|---|
| Agent definitions and versions | AgentRegistry |
| Agent implementations | AgentRegistry and implementation infrastructure |
| Provider and model definitions | ModelRegistry |
| Model assignments | ModelRegistry |
| Effective model selection | ModelSelector |
| Provider instance configuration and lifecycle | LLMService |
| Resource budgets and reservations | ResourceManager |
| Workspace storage and retention policies | WorkspaceManager |
| Project identity and administrative data | ProjectService |
| Project lifecycle and workflow state | WorkflowService |
| Secret values and lifecycle | SecretManager |
| Authorization and activation authority | Orchestrator |
| Human approval records and decisions | ApprovalService |
| Event Log and Outbox | Event Infrastructure |

Configuration Management may retain references to information owned by these components. It must not duplicate their authoritative records.

### 2.3 Interface boundaries

The public interface must not expose:

- Direct database or filesystem operations.
- Arbitrary configuration repository queries.
- Secret retrieval.
- Model selection or provider invocation.
- Agent definition modification.
- Resource reservation operations.
- Project lifecycle transitions.
- Authorization decisions made by Configuration Management.
- Direct event-log or Outbox manipulation.

## 3. Common Contract Conventions

Unless explicitly stated otherwise:

1. Contract data structures are immutable.
2. Identifiers are non-empty opaque strings.
3. Timestamps are timezone-aware `datetime` values.
4. Collections are immutable tuples or read-only mappings.
5. Nested mappings and collections must be made immutable in practice.
6. Public methods return structured results.
7. Infrastructure exceptions must not leak through public contracts.
8. `None` represents an absent value only where the contract explicitly permits it.
9. Version references identify exact versions; they must not silently resolve to a different version.
10. Mutating operations preserve operation, idempotency and correlation identities.
11. Secret values must never appear in configuration contracts, snapshots, validation results, events or diagnostics.

A frozen dataclass alone does not guarantee immutability of nested objects.

The implementation must validate and enforce the immutability of returned configuration values.

## 4. Enumerations

### 4.1 ConfigurationScope

Identifies the scope of a configuration owned by Configuration Management.

```python
from enum import Enum


class ConfigurationScope(str, Enum):
    PLATFORM = "PLATFORM"
    PROJECT = "PROJECT"
```

`PLATFORM` identifies shared platform configuration.

`PROJECT` identifies configuration associated with one existing project.

Component-owned configuration remains under its respective component, even when it contributes values to an effective configuration snapshot.

### 4.2 ConfigurationEnvironment

Identifies the platform environment.

```python
class ConfigurationEnvironment(str, Enum):
    DEVELOPMENT = "DEVELOPMENT"
    TEST = "TEST"
    PRODUCTION = "PRODUCTION"
```

The environment is selected by the platform.

A project or agent cannot change the active platform environment.

### 4.3 ConfigurationVersionStatus

Represents the lifecycle status of a configuration version.

```python
class ConfigurationVersionStatus(str, Enum):
    DRAFT = "DRAFT"
    VALID = "VALID"
    INVALID = "INVALID"
    INCOMPATIBLE = "INCOMPATIBLE"
    DEPRECATED = "DEPRECATED"
```

Semantics:

- `DRAFT`: The version exists but has not completed validation.
- `VALID`: Validation succeeded for the referenced schema version and validation context.
- `INVALID`: Validation completed and identified errors.
- `INCOMPATIBLE`: The configuration cannot safely be interpreted or applied under the required schema or platform constraints.
- `DEPRECATED`: The version must not be selected for new operations unless an explicit recovery or compatibility policy permits it.

A deprecated version remains available for historical inspection.

A configuration version's validation status must not be changed merely because a newer version is created.

### 4.4 ConfigurationValidationStatus

Represents the outcome of a validation operation.

```python
class ConfigurationValidationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    INCOMPATIBLE = "INCOMPATIBLE"
    MIGRATION_REQUIRED = "MIGRATION_REQUIRED"
    INCOMPLETE = "INCOMPLETE"
```

`INCOMPLETE` means that validation could not be completed, for example because a required authoritative component was unavailable.

It must not be interpreted as valid.

### 4.5 ConfigurationOperationStatus

Represents the outcome of a Configuration Management operation.

```python
class ConfigurationOperationStatus(str, Enum):
    SUCCESS = "SUCCESS"
    REJECTED = "REJECTED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Semantics:

- `SUCCESS`: The requested operation completed and its result is known.
- `REJECTED`: The request was not accepted because a contract, authorization or business condition was not satisfied.
- `FAILED`: The operation failed and the failure outcome is known.
- `UNKNOWN`: The final outcome cannot currently be established.

`UNKNOWN` must not be interpreted as `FAILED` or `SUCCESS`.

An uncertain operation must retain its original identity for reconciliation.

### 4.6 ConfigurationActivationStatus

Represents the activation lifecycle of a configuration version.

```python
class ConfigurationActivationStatus(str, Enum):
    NOT_ACTIVE = "NOT_ACTIVE"
    ACTIVE = "ACTIVE"
    ACTIVATION_PENDING = "ACTIVATION_PENDING"
    APPLICATION_PENDING = "APPLICATION_PENDING"
    APPLICATION_FAILED = "APPLICATION_FAILED"
    UNKNOWN = "UNKNOWN"
```

The status distinguishes the active configuration reference from the state of its application by affected components.

`ACTIVE` means the active reference has been confirmed.

It does not automatically mean that every affected component has successfully applied the configuration.

### 4.7 ConfigurationApplicationStatus

Represents the application status reported by an affected component.

```python
class ConfigurationApplicationStatus(str, Enum):
    NOT_REQUIRED = "NOT_REQUIRED"
    PENDING = "PENDING"
    APPLIED = "APPLIED"
    FAILED = "FAILED"
    UNKNOWN = "UNKNOWN"
```

Configuration Management records application outcomes where applicable. The affected component remains authoritative for its actual runtime state.

### 4.8 ConfigurationChangeType

Classifies changes identified by a version comparison.

```python
class ConfigurationChangeType(str, Enum):
    ADDED = "ADDED"
    REMOVED = "REMOVED"
    MODIFIED = "MODIFIED"
    REFERENCE_CHANGED = "REFERENCE_CHANGED"
    SCHEMA_CHANGED = "SCHEMA_CHANGED"
```

Comparison results must not expose secret values.

### 4.9 ConfigurationSourceType

Identifies the category of a configuration source.

```python
class ConfigurationSourceType(str, Enum):
    PLATFORM = "PLATFORM"
    COMPONENT = "COMPONENT"
    PROJECT = "PROJECT"
    INVOCATION = "INVOCATION"
```

The source type describes where a value originates. It does not imply ownership by Configuration Management.

## 5. Core Identity and Reference Contracts

### 5.1 ConfigurationReference

Identifies one configuration independently of its versions.

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ConfigurationReference:
    configuration_id: str
    scope: ConfigurationScope
    project_id: str | None
```

Invariants:

1. `configuration_id` is required and non-empty.
2. `scope` is required.
3. `project_id` is required when `scope` is `PROJECT`.
4. `project_id` must be `None` when `scope` is `PLATFORM`.
5. The reference must identify one logical configuration.
6. A reference does not identify an implicit latest version.

### 5.2 ConfigurationVersionReference

Identifies one exact immutable configuration version.

```python
@dataclass(frozen=True)
class ConfigurationVersionReference:
    configuration_id: str
    version: str
```

Invariants:

1. Both fields are required and non-empty.
2. The version must identify an existing immutable version.
3. A reference must never silently resolve to another version.
4. The reference does not imply that the version is active or compatible.

### 5.3 ConfigurationSchemaReference

Identifies an exact configuration schema.

```python
@dataclass(frozen=True)
class ConfigurationSchemaReference:
    schema_id: str
    version: str
    owner_id: str
```

Invariants:

1. All fields are required and non-empty.
2. The schema version identifies exact validation semantics.
3. `owner_id` identifies the component responsible for the schema.
4. Configuration Management does not become the owner of schemas belonging to specialized components.

### 5.4 ConfigurationSourceReference

Identifies a source used during resolution.

```python
@dataclass(frozen=True)
class ConfigurationSourceReference:
    source_type: ConfigurationSourceType
    owner_id: str
    identity: str
    version: str
```

Invariants:

1. All fields are required and non-empty.
2. `owner_id` identifies the authoritative source owner.
3. `identity` and `version` identify the exact source record.
4. A source reference must be sufficient to retrieve or audit the original configuration.
5. The reference must not contain secret values or physical storage paths.

## 6. Configuration Version Contracts

### 6.1 ConfigurationSnapshot

Represents one immutable stored configuration version.

```python
from datetime import datetime
from typing import Mapping


@dataclass(frozen=True)
class ConfigurationSnapshot:
    reference: ConfigurationVersionReference
    scope: ConfigurationScope
    project_id: str | None
    environment: ConfigurationEnvironment
    schema_reference: ConfigurationSchemaReference
    values: Mapping[str, object]
    status: ConfigurationVersionStatus
    description: str | None
    created_at: datetime
    created_by: str
    correlation_id: str
```

Invariants:

1. `reference` identifies the exact version.
2. `scope` and `project_id` must be consistent.
3. `schema_reference` identifies the schema used to validate the version.
4. `values` must conform to the declared schema when status is `VALID`.
5. `values` must not contain secret values.
6. Nested configuration values must be immutable in practice.
7. `created_by` is obtained from trusted platform context, not an arbitrary agent-supplied identity.
8. The snapshot is immutable after creation.
9. A modification creates a new version.
10. `created_at` must be timezone-aware.
11. The snapshot must not contain physical database or filesystem paths.

### 6.2 ConfigurationCreationRequest

Requests creation of a new immutable configuration version.

```python
@dataclass(frozen=True)
class ConfigurationCreationRequest:
    scope: ConfigurationScope
    project_id: str | None
    environment: ConfigurationEnvironment
    schema_reference: ConfigurationSchemaReference
    values: Mapping[str, object]
    description: str | None
```

Invariants:

1. `scope`, `environment`, `schema_reference` and `values` are required.
2. `project_id` is required for project scope and absent for platform scope.
3. `values` must be structurally serializable using the supported configuration format.
4. Secret values must not be included.
5. References to secrets must use the established SecretManager identifier.
6. The request cannot directly set a configuration version status.
7. The request cannot designate the new version as active.
8. The request must not modify an existing version.
9. Schema validation is required before the version can become eligible for activation.

The trusted creator identity and operation metadata are supplied separately.

### 6.3 ConfigurationUpdateRequest

Requests creation of a new version based on an existing configuration.

```python
@dataclass(frozen=True)
class ConfigurationUpdateRequest:
    base_reference: ConfigurationVersionReference
    values: Mapping[str, object]
    expected_configuration_version: str
    description: str | None
```

Invariants:

1. `base_reference` identifies the exact version being used as the update base.
2. `expected_configuration_version` identifies the version expected to remain current for the update operation.
3. A mismatch must be rejected without modifying existing versions.
4. The resulting configuration is a new immutable version.
5. The base version remains unchanged.
6. The request must not silently merge changes made to a different version.
7. Validation is performed against the resulting complete configuration, not only the changed fields.
8. The request cannot activate the resulting version.

The exact update semantics must be deterministic. Partial field updates, if supported by the implementation, must be translated into a complete resulting configuration before persistence.

### 6.4 ConfigurationVersionQuery

Retrieves one exact configuration version.

```python
@dataclass(frozen=True)
class ConfigurationVersionQuery:
    reference: ConfigurationVersionReference
```

The query must not resolve an unspecified version to the latest version.

### 6.5 ConfigurationVersionSearchQuery

Defines criteria for listing configuration versions.

```python
@dataclass(frozen=True)
class ConfigurationVersionSearchQuery:
    scope: ConfigurationScope
    project_id: str | None = None
    environment: ConfigurationEnvironment | None = None
    statuses: tuple[ConfigurationVersionStatus, ...] = ()
    page_size: int = 50
    cursor: str | None = None
```

Invariants:

1. Scope and project identity must be consistent.
2. `page_size` must be positive and respect a configurable maximum.
3. `statuses` must not contain duplicates.
4. An empty `statuses` tuple means no status filter.
5. `cursor` is opaque to callers.
6. Results must respect the caller's authorized scope.
7. Pagination must use deterministic ordering.

### 6.6 ConfigurationVersionSearchResult

```python
@dataclass(frozen=True)
class ConfigurationVersionSearchResult:
    configurations: tuple[ConfigurationSnapshot, ...]
    next_cursor: str | None
```

The result contains immutable snapshots and an opaque cursor when further results are available.

Separate page requests do not imply a global database snapshot.

## 7. Schema Contracts

### 7.1 ConfigurationSchemaDescriptor

Describes a registered schema version.

```python
@dataclass(frozen=True)
class ConfigurationSchemaDescriptor:
    reference: ConfigurationSchemaReference
    supported_scope: tuple[ConfigurationScope, ...]
    description: str
    deprecated: bool
    compatibility_references: tuple[ConfigurationSchemaReference, ...]
```

Invariants:

1. The schema reference identifies one exact schema version.
2. `owner_id` identifies the component responsible for the schema.
3. `supported_scope` must contain at least one supported scope.
4. Compatibility references must identify exact schema versions.
5. Schema registration does not transfer schema ownership to Configuration Management.
6. A deprecated schema remains available for historical interpretation.

### 7.2 ConfigurationSchemaRegistrationRequest

```python
@dataclass(frozen=True)
class ConfigurationSchemaRegistrationRequest:
    descriptor: ConfigurationSchemaDescriptor
    schema_definition_reference: str
```

The schema definition is supplied through a controlled registration mechanism.

The public contract uses an opaque reference rather than exposing a specific YAML, JSON Schema or validation-library representation.

The implementation must validate that the registering owner is authorized to register the schema.

### 7.3 ConfigurationSchemaQuery

```python
@dataclass(frozen=True)
class ConfigurationSchemaQuery:
    reference: ConfigurationSchemaReference
```

Retrieves one exact schema descriptor.

### 7.4 ConfigurationSchemaSearchQuery

```python
@dataclass(frozen=True)
class ConfigurationSchemaSearchQuery:
    owner_id: str | None = None
    include_deprecated: bool = False
    page_size: int = 50
    cursor: str | None = None
```

### 7.5 ConfigurationSchemaSearchResult

```python
@dataclass(frozen=True)
class ConfigurationSchemaSearchResult:
    schemas: tuple[ConfigurationSchemaDescriptor, ...]
    next_cursor: str | None
```

The schema registry must not silently replace a schema version referenced by an existing configuration.

## 8. Validation Contracts

### 8.1 ConfigurationValidationRequest

Requests validation of an exact configuration version.

```python
@dataclass(frozen=True)
class ConfigurationValidationRequest:
    reference: ConfigurationVersionReference
    target_environment: ConfigurationEnvironment
    validation_context_reference: str | None
```

Invariants:

1. The configuration reference must identify an existing version.
2. The target environment must be explicit.
3. `validation_context_reference` may identify additional trusted context required for semantic validation.
4. The request does not authorize activation.
5. Validation must not modify configuration values.
6. The request must not contain secret values.

### 8.2 ConfigurationValidationIssue

Represents an individual validation issue.

```python
@dataclass(frozen=True)
class ConfigurationValidationIssue:
    code: str
    message: str
    field_path: str | None
    severity: str
    owner_id: str | None
```

Invariants:

1. `code`, `message` and `severity` are required.
2. `field_path` identifies the affected configuration field when applicable.
3. `owner_id` identifies the component responsible for a delegated validation issue when applicable.
4. The issue must not expose secret values or sensitive infrastructure details.
5. Severity values must belong to a documented implementation-defined set.

### 8.3 ConfigurationValidationResult

```python
@dataclass(frozen=True)
class ConfigurationValidationResult:
    reference: ConfigurationVersionReference
    status: ConfigurationValidationStatus
    issues: tuple[ConfigurationValidationIssue, ...]
    validated_at: datetime
    validation_context_reference: str | None
    operation_id: str
```

Invariants:

1. The result identifies the exact validated configuration version.
2. `validated_at` must be timezone-aware.
3. `operation_id` identifies the validation operation.
4. A `VALID` result must not contain blocking validation issues.
5. An `INVALID` or `INCOMPATIBLE` result must contain at least one relevant issue.
6. `INCOMPLETE` means validation could not establish a complete outcome.
7. Validation results must not be interpreted as approval or activation.
8. The result must not expose secret values.

### 8.4 Validation semantics

Structural validation is performed through the common validation mechanism.

Semantic validation is delegated to authoritative components where required.

Examples:

- Provider and model references are checked through ModelRegistry.
- Resource constraints are checked through ResourceManager.
- Provider-specific requirements are checked through LLMService where appropriate.
- Secret references are checked through SecretManager.
- Project existence is checked through ProjectService.

Configuration Management must not duplicate these components' domain rules.

## 9. Configuration Resolution Contracts

### 9.1 ConfigurationResolutionRequest

Requests resolution of the effective configuration for a consumer.

```python
@dataclass(frozen=True)
class ConfigurationResolutionRequest:
    scope: ConfigurationScope
    project_id: str | None
    environment: ConfigurationEnvironment
    consumer_id: str
    component_defaults: tuple[ConfigurationSourceReference, ...]
    invocation_parameters: Mapping[str, object] | None
    explicit_references: tuple[ConfigurationVersionReference, ...]
```

Invariants:

1. Scope and project identity must be consistent.
2. `consumer_id` is required and identifies the requesting component or execution context.
3. `component_defaults` contains exact references supplied by their authoritative owners.
4. `invocation_parameters` may be supplied only where the consumer's contract permits them.
5. `explicit_references` must identify exact versions.
6. Explicit references must be compatible with the requested scope and environment.
7. The request does not grant permission to access the referenced configuration.
8. The request must not contain secret values.
9. The resolver must not retrieve arbitrary configuration from unrelated projects or components.

The platform environment is supplied by trusted platform context and cannot be overridden by an agent.

### 9.2 ConfigurationResolutionSource

Records the source of a resolved configuration layer.

```python
@dataclass(frozen=True)
class ConfigurationResolutionSource:
    source: ConfigurationSourceReference
    applied: bool
    reason: str | None
```

The result records whether a source was applied and, where relevant, why it was not applied.

### 9.3 EffectiveConfigurationSnapshot

Represents the immutable effective configuration produced by resolution.

```python
@dataclass(frozen=True)
class EffectiveConfigurationSnapshot:
    snapshot_id: str
    environment: ConfigurationEnvironment
    consumer_id: str
    project_id: str | None
    values: Mapping[str, object]
    sources: tuple[ConfigurationResolutionSource, ...]
    schema_references: tuple[ConfigurationSchemaReference, ...]
    created_at: datetime
    correlation_id: str
```

Invariants:

1. `snapshot_id` is unique and stable.
2. The snapshot identifies the environment and consumer for which it was resolved.
3. `values` contains the complete effective configuration required by the consumer.
4. `sources` identifies the exact source versions used.
5. `schema_references` identifies the exact schemas used.
6. The snapshot is immutable after creation.
7. The snapshot must not contain secret values.
8. Secret references may be included only when permitted by the consuming component contract.
9. The snapshot must not contain physical storage paths.
10. A new resolution produces a new snapshot identity.

### 9.4 ConfigurationResolutionResult

```python
@dataclass(frozen=True)
class ConfigurationResolutionResult:
    status: ConfigurationOperationStatus
    snapshot: EffectiveConfigurationSnapshot | None
    error: "PlatformError | None"
    operation_id: str | None
```

Semantics:

- `SUCCESS` requires a complete effective snapshot.
- `REJECTED` means the resolution request violates a contract or applicable policy.
- `FAILED` means resolution failed with a known outcome.
- `UNKNOWN` means the outcome cannot be established.

A partial snapshot must not be returned as a successful effective configuration.

### 9.5 Merge semantics

The resolver must apply the rules established in the architecture design:

1. Platform restrictions and mandatory policies cannot be overridden by lower-precedence layers.
2. Platform defaults are applied before agent or component defaults.
3. Project configuration may override only fields permitted by the relevant schema.
4. Invocation parameters are applied only when the consumer contract explicitly permits them.
5. Nested mappings are merged recursively only when the schema permits merging.
6. Lists are replaced as a whole by a higher-precedence value.
7. Missing values retain applicable lower-precedence values or documented defaults.
8. Explicit null values are accepted only when the schema defines their meaning.
9. Unknown fields are rejected unless the schema explicitly permits extensions.

The resolver must not infer merge behavior from field names.

## 10. Activation Contracts

### 10.1 ConfigurationActivationReference

Identifies the active version for a configuration scope.

```python
@dataclass(frozen=True)
class ConfigurationActivationReference:
    configuration: ConfigurationReference
    version: str
    environment: ConfigurationEnvironment
    activation_version: int
    activated_at: datetime
```

Invariants:

1. The reference identifies one exact configuration version.
2. `activation_version` is a positive concurrency version.
3. `activated_at` is timezone-aware.
4. An activation reference does not prove that every affected component has applied the configuration.
5. Historical activation references must remain auditable.

### 10.2 ConfigurationActivationRequest

Requests activation of an exact configuration version.

```python
@dataclass(frozen=True)
class ConfigurationActivationRequest:
    reference: ConfigurationVersionReference
    environment: ConfigurationEnvironment
    expected_activation_version: int
    authorization_reference: str
    approval_reference: str | None
```

Invariants:

1. `reference` identifies the exact version to activate.
2. `environment` must match the intended activation environment.
3. `expected_activation_version` must match the current activation reference version.
4. `authorization_reference` identifies the trusted Orchestrator authorization for this operation.
5. `approval_reference` identifies the required human approval when applicable.
6. The request cannot assert that approval has occurred merely by supplying an arbitrary identifier.
7. Configuration Management must validate the supplied authorization and approval references through the established platform contracts.
8. The target version must have a successful applicable validation result.
9. The target version must be compatible with the current platform state.
10. The request must not modify the configuration version itself.

The Orchestrator remains the authority for authorization and approval requirements.

Configuration Management must not independently grant activation permission.

### 10.3 ConfigurationActivationResult

```python
@dataclass(frozen=True)
class ConfigurationActivationResult:
    status: ConfigurationOperationStatus
    activation_status: ConfigurationActivationStatus
    activation: ConfigurationActivationReference | None
    application_status: ConfigurationApplicationStatus
    error: "PlatformError | None"
    operation_id: str | None
```

Semantics:

- `SUCCESS` means the activation reference was persisted successfully.
- `REJECTED` means activation was not accepted.
- `FAILED` means activation failed with a known outcome.
- `UNKNOWN` means the activation outcome cannot currently be established.

`SUCCESS` does not imply that all affected components have applied the configuration.

If component application is required, its status must be reported separately.

### 10.4 ConfigurationActivationQuery

```python
@dataclass(frozen=True)
class ConfigurationActivationQuery:
    configuration: ConfigurationReference
    environment: ConfigurationEnvironment
```

Retrieves the current active reference for the specified configuration and environment.

### 10.5 ConfigurationActivationHistoryQuery

```python
@dataclass(frozen=True)
class ConfigurationActivationHistoryQuery:
    configuration: ConfigurationReference
    environment: ConfigurationEnvironment
    page_size: int = 50
    cursor: str | None = None
```

### 10.6 ConfigurationActivationHistoryResult

```python
@dataclass(frozen=True)
class ConfigurationActivationHistoryResult:
    activations: tuple[ConfigurationActivationReference, ...]
    next_cursor: str | None
```

The history is append-oriented. A later activation must not rewrite previous activation records.

### 10.7 Component application reporting

An affected component may report its application outcome through an internal integration contract.

```python
@dataclass(frozen=True)
class ConfigurationApplicationReport:
    operation_id: str
    component_id: str
    configuration_reference: ConfigurationVersionReference
    status: ConfigurationApplicationStatus
    reported_at: datetime
    error: "PlatformError | None"
```

Invariants:

1. The report identifies the exact activation operation and configuration version.
2. `component_id` identifies the authoritative reporting component.
3. `reported_at` is timezone-aware.
4. A component cannot report application of a different configuration version as successful.
5. An uncertain application remains `UNKNOWN` until reconciled.
6. A report does not authorize a new activation.
7. The report must not contain secrets or sensitive provider details.

Configuration Management records the report but does not independently inspect or modify the component's runtime state.

## 11. Rollback and Deprecation Contracts

### 11.1 ConfigurationRollbackRequest

Rollback selects a previously existing configuration version for new operations.

```python
@dataclass(frozen=True)
class ConfigurationRollbackRequest:
    target_reference: ConfigurationVersionReference
    environment: ConfigurationEnvironment
    expected_activation_version: int
    authorization_reference: str
    approval_reference: str | None
```

Invariants:

1. The target identifies an exact historical version.
2. The target must remain available and compatible.
3. The target must pass current validation requirements.
4. Authorization and approval requirements are identical to normal activation.
5. Rollback creates a new activation record.
6. Historical activation records are not modified.
7. Rollback does not reverse executions, external operations, artifact changes or secret revocations.

Rollback must use the normal activation mechanism.

### 11.2 ConfigurationDeprecationRequest

```python
@dataclass(frozen=True)
class ConfigurationDeprecationRequest:
    reference: ConfigurationVersionReference
    reason: str
    authorization_reference: str
```

Invariants:

1. The request identifies an exact configuration version.
2. The reason must be non-empty.
3. The authorization reference must identify a trusted authorized operation.
4. Deprecation must not delete the version.
5. A version referenced by historical executions remains available for historical interpretation.
6. Deprecation must not silently change the configuration used by running executions.

The implementation must reject deprecation when it would violate a mandatory active-use or recovery constraint.

## 12. Configuration Comparison Contracts

### 12.1 ConfigurationVersionComparisonRequest

```python
@dataclass(frozen=True)
class ConfigurationVersionComparisonRequest:
    left: ConfigurationVersionReference
    right: ConfigurationVersionReference
```

Both references must identify existing versions within a compatible comparison scope.

### 12.2 ConfigurationValueChange

```python
@dataclass(frozen=True)
class ConfigurationValueChange:
    field_path: str
    change_type: ConfigurationChangeType
    left_value: object | None
    right_value: object | None
    sensitive: bool
```

Invariants:

1. `field_path` identifies the affected field.
2. `change_type` identifies the nature of the difference.
3. Sensitive values must never be included in `left_value` or `right_value`.
4. For sensitive fields, the result may identify that a value changed without revealing either value.
5. Secret references may be compared without exposing their underlying secret values.

### 12.3 ConfigurationVersionComparisonResult

```python
@dataclass(frozen=True)
class ConfigurationVersionComparisonResult:
    left: ConfigurationVersionReference
    right: ConfigurationVersionReference
    changes: tuple[ConfigurationValueChange, ...]
```

The result is informational and does not authorize activation.

## 13. Common Operation Metadata and Results

### 13.1 ConfigurationRequestMetadata

Provides idempotency and traceability information for mutating operations.

```python
@dataclass(frozen=True)
class ConfigurationRequestMetadata:
    correlation_id: str
    causation_id: str | None
    idempotency_key: str
```

Invariants:

1. `correlation_id` is required and non-empty.
2. `causation_id` is optional.
3. `idempotency_key` is required and non-empty for mutating operations.
4. Metadata does not grant authorization.
5. Reuse of an idempotency key with incompatible request content must be rejected.
6. Repeated equivalent requests must resolve to the same logical operation.

### 13.2 ConfigurationOperationSnapshot

Represents the persisted state of a mutating operation.

```python
@dataclass(frozen=True)
class ConfigurationOperationSnapshot:
    operation_id: str
    operation_type: str
    status: ConfigurationOperationStatus
    idempotency_key: str
    request_fingerprint: str
    result_reference: str | None
    error: "PlatformError | None"
    created_at: datetime
    updated_at: datetime
    correlation_id: str
```

Invariants:

1. `operation_id` is stable throughout the operation lifecycle.
2. `operation_type` identifies the operation contract.
3. `request_fingerprint` identifies the logical request content without storing secret values.
4. `result_reference` identifies the resulting configuration, activation or validation record when applicable.
5. `UNKNOWN` must preserve enough information for reconciliation.
6. Historical operation attempts must not be rewritten as if they never occurred.
7. Timestamps must be timezone-aware.

### 13.3 ConfigurationOperationQuery

```python
@dataclass(frozen=True)
class ConfigurationOperationQuery:
    operation_id: str
```

### 13.4 ConfigurationOperationResult

```python
@dataclass(frozen=True)
class ConfigurationOperationResult:
    status: ConfigurationOperationStatus
    operation: ConfigurationOperationSnapshot | None
    error: "PlatformError | None"
```

The operation result must not claim success without confirmed persisted state.

## 14. Public ConfigurationManager Interface

### 14.1 ConfigurationManager

The public facade coordinates configuration operations.

```python
from typing import Protocol


class ConfigurationManager(Protocol):

    def create_configuration(
        self,
        request: ConfigurationCreationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationOperationResult:
        ...

    def update_configuration(
        self,
        request: ConfigurationUpdateRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationOperationResult:
        ...

    def get_configuration_version(
        self,
        query: ConfigurationVersionQuery,
    ) -> ConfigurationSnapshot | None:
        ...

    def find_configuration_versions(
        self,
        query: ConfigurationVersionSearchQuery,
    ) -> ConfigurationVersionSearchResult:
        ...

    def validate_configuration(
        self,
        request: ConfigurationValidationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationValidationResult:
        ...

    def resolve_configuration(
        self,
        request: ConfigurationResolutionRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationResolutionResult:
        ...

    def get_active_configuration(
        self,
        query: ConfigurationActivationQuery,
    ) -> ConfigurationActivationReference | None:
        ...

    def activate_configuration(
        self,
        request: ConfigurationActivationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationActivationResult:
        ...

    def rollback_configuration(
        self,
        request: ConfigurationRollbackRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationActivationResult:
        ...

    def get_activation_history(
        self,
        query: ConfigurationActivationHistoryQuery,
    ) -> ConfigurationActivationHistoryResult:
        ...

    def compare_configuration_versions(
        self,
        request: ConfigurationVersionComparisonRequest,
    ) -> ConfigurationVersionComparisonResult:
        ...

    def deprecate_configuration(
        self,
        request: ConfigurationDeprecationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationOperationResult:
        ...

    def get_operation(
        self,
        query: ConfigurationOperationQuery,
    ) -> ConfigurationOperationResult:
        ...
```

### 14.2 Facade responsibilities

The facade:

- Validates public request structure.
- Coordinates configuration creation and updates.
- Coordinates schema validation.
- Resolves applicable configuration sources.
- Produces immutable effective snapshots.
- Coordinates activation authorized by the Orchestrator.
- Records activation and application outcomes.
- Provides historical queries and diagnostics.
- Preserves operation identity and recovery information.

It does not expose internal repositories, schema engines or persistence mechanisms.

### 14.3 Public interface exclusions

The facade does not provide:

- Direct secret retrieval.
- Direct modification of AgentRegistry or ModelRegistry.
- Model selection.
- Provider instance creation or replacement.
- Resource reservation.
- Workspace creation or cleanup.
- Project creation or selection.
- Authorization policy evaluation.
- Direct event publication or Outbox management.
- Arbitrary configuration expression execution.

## 15. Internal Interfaces

### 15.1 ConfigurationResolver

Resolves configuration layers using deterministic rules.

```python
class ConfigurationResolver(Protocol):

    def resolve(
        self,
        request: ConfigurationResolutionRequest,
    ) -> ConfigurationResolutionResult:
        ...
```

Responsibilities:

- Retrieve exact source versions.
- Apply precedence and merge semantics.
- Apply schema-defined defaults.
- Enforce platform restrictions.
- Record source references.
- Produce resolved values.

It must not authorize configuration access or activation.

### 15.2 ConfigurationValidator

Coordinates structural and semantic validation.

```python
class ConfigurationValidator(Protocol):

    def validate(
        self,
        request: ConfigurationValidationRequest,
    ) -> ConfigurationValidationResult:
        ...
```

It delegates specialized validation to authoritative component interfaces.

It must not duplicate their domain rules.

### 15.3 ConfigurationSchemaRegistry

Maintains schema registration metadata and exact schema references.

```python
class ConfigurationSchemaRegistry(Protocol):

    def register_schema(
        self,
        request: ConfigurationSchemaRegistrationRequest,
    ) -> ConfigurationOperationResult:
        ...

    def get_schema(
        self,
        query: ConfigurationSchemaQuery,
    ) -> ConfigurationSchemaDescriptor | None:
        ...

    def find_schemas(
        self,
        query: ConfigurationSchemaSearchQuery,
    ) -> ConfigurationSchemaSearchResult:
        ...
```

The registry must preserve schema ownership and version identity.

### 15.4 ConfigurationRepository

Persists configuration identities, immutable versions and activation metadata.

```python
class ConfigurationRepository(Protocol):

    def create_version(
        self,
        snapshot: ConfigurationSnapshot,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationOperationResult:
        ...

    def get_version(
        self,
        reference: ConfigurationVersionReference,
    ) -> ConfigurationSnapshot | None:
        ...

    def find_versions(
        self,
        query: ConfigurationVersionSearchQuery,
    ) -> ConfigurationVersionSearchResult:
        ...

    def get_active_reference(
        self,
        query: ConfigurationActivationQuery,
    ) -> ConfigurationActivationReference | None:
        ...

    def activate(
        self,
        request: ConfigurationActivationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationActivationResult:
        ...

    def get_activation_history(
        self,
        query: ConfigurationActivationHistoryQuery,
    ) -> ConfigurationActivationHistoryResult:
        ...
```

Repository operations must enforce persistence constraints and optimistic concurrency.

The repository must not decide authorization or semantic validity.

### 15.5 ConfigurationSnapshotFactory

Creates immutable effective snapshots.

```python
class ConfigurationSnapshotFactory(Protocol):

    def create_snapshot(
        self,
        request: ConfigurationResolutionRequest,
        sources: tuple[ConfigurationResolutionSource, ...],
        values: Mapping[str, object],
        schema_references: tuple[ConfigurationSchemaReference, ...],
    ) -> EffectiveConfigurationSnapshot:
        ...
```

The factory must ensure:

- Stable snapshot identity.
- Exact source references.
- Exact schema references.
- Immutable values.
- No secret values.
- Correct environment and consumer association.

### 15.6 ConfigurationActivationCoordinator

Coordinates activation and component application tracking.

```python
class ConfigurationActivationCoordinator(Protocol):

    def activate(
        self,
        request: ConfigurationActivationRequest,
        metadata: ConfigurationRequestMetadata,
    ) -> ConfigurationActivationResult:
        ...

    def record_application_report(
        self,
        report: ConfigurationApplicationReport,
    ) -> ConfigurationOperationResult:
        ...

    def reconcile_activation(
        self,
        operation_id: str,
    ) -> ConfigurationOperationResult:
        ...
```

It does not possess independent authorization authority.

It executes only operations authorized through the Orchestrator.

It must preserve the distinction between:

- Active reference persistence.
- Component application.
- Final operation reconciliation.

It must not claim that a component has applied configuration without authoritative confirmation.

### 15.7 ConfigurationOperationRepository

Persists operation identities, idempotency information and recovery state.

```python
class ConfigurationOperationRepository(Protocol):

    def create_or_get(
        self,
        operation_type: str,
        idempotency_key: str,
        request_fingerprint: str,
        correlation_id: str,
    ) -> ConfigurationOperationSnapshot:
        ...

    def get(
        self,
        operation_id: str,
    ) -> ConfigurationOperationSnapshot | None:
        ...

    def update_status(
        self,
        operation_id: str,
        status: ConfigurationOperationStatus,
        result_reference: str | None,
        error: "PlatformError | None",
    ) -> ConfigurationOperationResult:
        ...
```

The implementation must reject incompatible reuse of an idempotency key.

## 16. Integration Contracts

### 16.1 Orchestrator

The Orchestrator remains responsible for:

- Authorization.
- Determining approval requirements.
- Obtaining human approval through ApprovalService.
- Authorizing configuration activation.
- Coordinating recovery and intervention.

Configuration Management validates the trusted authorization reference but does not replace Orchestrator policy decisions.

### 16.2 Specialized configuration owners

Configuration Management uses explicit integration ports for authoritative component information.

```python
class ConfigurationSourceProvider(Protocol):

    def get_configuration_source(
        self,
        reference: ConfigurationSourceReference,
    ) -> Mapping[str, object] | None:
        ...
```

This generic internal port represents access to an exact source version.

It must not become a mechanism for arbitrary access to component repositories.

Each adapter must enforce the source owner's public contract and access rules.

### 16.3 Semantic validation ports

Semantic validation is delegated through component-specific adapters.

```python
class ConfigurationSemanticValidator(Protocol):

    def validate_configuration(
        self,
        reference: ConfigurationVersionReference,
        values: Mapping[str, object],
        environment: ConfigurationEnvironment,
    ) -> tuple[ConfigurationValidationIssue, ...]:
        ...
```

This is an internal adapter contract.

The concrete implementation must use the authoritative component responsible for each validation rule.

Configuration Management must not implement a second ModelRegistry, ResourceManager, SecretManager or ProjectService.

### 16.4 SecretManager

Configuration contracts may contain stable secret references.

They must never contain secret values.

The component that needs a secret obtains it through the authorized SecretManager flow.

Configuration Management does not resolve or distribute secrets.

### 16.5 Event Infrastructure

Configuration Management publishes events through the shared EventPublisher.

It must not create its own Event Log, Outbox or consumer-delivery mechanism.

Event contracts are owned by Configuration Management and must be registered with the common Event Infrastructure.

## 17. Event Contracts

### 17.1 Event types

The following event types are defined for the initial implementation:

| Event | Meaning |
|---|---|
| `CONFIGURATION_VERSION_CREATED` | A new immutable version was persisted |
| `CONFIGURATION_VALIDATION_COMPLETED` | Validation completed with a known result |
| `CONFIGURATION_VALIDATION_FAILED` | Validation could not complete or failed operationally |
| `CONFIGURATION_ACTIVATED` | An active configuration reference was persisted |
| `CONFIGURATION_ACTIVATION_FAILED` | Activation failed with a known outcome |
| `CONFIGURATION_ROLLED_BACK` | A historical version was selected through a new activation |
| `CONFIGURATION_DEPRECATED` | A configuration version was deprecated |

The event payloads must identify exact configuration versions and operation identities.

### 17.2 Event payload requirements

Every event must use the common Event Infrastructure envelope.

The domain payload must contain the relevant information, such as:

- Configuration identity.
- Exact version reference.
- Scope and environment.
- Operation identity.
- Validation or activation status where applicable.
- Correlation and causation references where required by the common envelope.

Events must not contain:

- Secret values.
- Encryption keys.
- Credentials.
- Sensitive provider connection details.
- Arbitrary configuration values that are not required by consumers.

### 17.3 Event semantics

Events report persisted facts.

They do not:

- Authorize configuration changes.
- Approve configuration.
- Grant access to a project.
- Prove that a component has applied a configuration unless the event explicitly represents a confirmed application report.

Consumers must query authoritative state when they need current configuration information.

## 18. Persistence, Transactions and Concurrency

### 18.1 Persistence ownership

The MVP uses SQLite for:

- Configuration identity and version metadata.
- Configuration records not maintained in version-controlled files.
- Active configuration references.
- Activation history.
- Validation metadata.
- Operation and idempotency records.
- Application reports.

Declarative configuration files may be stored in version-controlled locations.

Application contracts must not expose database connections, SQL statements or physical paths.

### 18.2 Immutable versions

A persisted configuration version cannot be overwritten.

A modification creates a new version.

Historical versions must remain retrievable while referenced by executions, snapshots, activations or audit records.

### 18.3 Transaction boundaries

The following changes must be transactionally consistent within the applicable Configuration Management persistence boundary:

- Configuration version creation and its metadata.
- Activation reference update and its activation history.
- Operation identity and its initial state.
- Required Event Log and Outbox records.

The producer's domain-state transaction and EventPublisher must follow the shared Event Infrastructure contract.

Configuration Management must not assume a distributed transaction across independent component repositories.

### 18.4 Optimistic concurrency

Activation requests include `expected_activation_version`.

A version mismatch must reject the activation without changing the active reference.

Concurrent updates must not overwrite one another silently.

### 18.5 Idempotency

Mutating operations must use stable idempotency keys.

The implementation must guarantee:

1. Equivalent repeated requests resolve to the same logical operation.
2. Reuse with incompatible content is rejected.
3. Uncertain operations preserve their original operation identity.
4. A retry does not create a duplicate configuration version or activation.
5. An uncertain activation is reconciled before another activation is attempted against the same configuration reference.

## 19. Error Handling and Recovery

### 19.1 Common error contract

Public methods use the shared platform `PlatformError` contract.

This specification does not redefine `PlatformError`.

Errors must distinguish, where applicable:

- Invalid request.
- Configuration not found.
- Schema not found.
- Schema incompatibility.
- Validation failure.
- Missing required configuration.
- Unauthorized operation.
- Approval required.
- Activation version conflict.
- Source unavailable.
- Semantic validation unavailable.
- Persistence failure.
- Outcome uncertain.
- Component application failure.

Error messages must not expose secrets or sensitive infrastructure details.

### 19.2 Validation recovery

An invalid or incomplete validation must not make a configuration eligible for activation.

A later validation attempt must preserve the identity of the version being validated.

### 19.3 Activation recovery

If activation confirmation is lost:

1. Preserve the original operation ID.
2. Query the authoritative active configuration reference.
3. Inspect the persisted activation history.
4. Reconcile component application reports.
5. Preserve `UNKNOWN` while the outcome remains unresolved.
6. Do not create a new configuration version merely to retry confirmation.
7. Do not assume the previous or new configuration is active without evidence.

### 19.4 Component application recovery

If a component reports `UNKNOWN` or becomes unavailable:

- Preserve the active reference separately from application status.
- Do not report full application success.
- Query the component's authoritative state when possible.
- Coordinate recovery through the Orchestrator.
- Do not silently activate a different version.

### 19.5 Startup recovery

After restart, Configuration Management must:

1. Load active configuration references.
2. Verify referenced versions remain available.
3. Check schema compatibility.
4. Identify incomplete operations.
5. Reconcile uncertain activation outcomes.
6. Reconcile outstanding component application reports.
7. Preserve historical records.
8. Expose unresolved conditions for diagnostics and intervention.

Recovery must not select an arbitrary latest version.

## 20. Security Requirements

The implementation must enforce:

1. Configuration input is untrusted until validated.
2. Agents cannot directly activate configuration.
3. Agents cannot bypass Orchestrator authorization.
4. Projects cannot override platform restrictions.
5. Secret values are excluded from configuration storage and snapshots.
6. Configuration parsing must not execute arbitrary code.
7. YAML parsing must use safe parsing mechanisms.
8. External references must be validated.
9. Configuration diagnostics must redact sensitive information.
10. Configuration changes must be auditable.
11. Configuration access must follow platform authorization mechanisms.
12. Environment boundaries must be enforced.
13. Configuration snapshots must not grant permissions beyond those already authorized.
14. Historical references must not restore access to revoked secrets.

## 21. MVP Implementation Boundaries

The initial implementation must provide:

- Platform and project configuration scopes.
- Exact configuration version references.
- Versioned schema descriptors.
- Immutable configuration versions.
- Configuration creation and update operations.
- Structural and delegated semantic validation.
- Deterministic configuration resolution.
- Effective immutable snapshots.
- Explicit precedence and merge semantics.
- Active configuration references.
- Controlled activation and rollback.
- Optimistic concurrency.
- Operation tracking and idempotency.
- Activation history.
- Component application reporting.
- Configuration comparison.
- Deprecation.
- Event publication through shared Event Infrastructure.
- Startup recovery and diagnostics.

The MVP does not require:

- Distributed configuration services.
- Remote configuration servers.
- Global atomic activation across independent components.
- Dynamic configuration propagation across multiple machines.
- Arbitrary executable configuration.
- A general-purpose expression language.
- Automatic migration of arbitrary incompatible schemas.
- Automatic secret rotation.
- A dynamic plugin-based schema system.
- A general-purpose configuration user interface.
- Configuration synchronization across independent installations.

## 22. Open Implementation Considerations

The following details should be resolved during implementation design without changing the ownership boundaries established here:

1. Exact serialization and canonicalization rules for configuration fingerprints.
2. Concrete schema representation and validation library.
3. Version-number generation strategy.
4. Exact compatibility rules for schema evolution.
5. Maximum configuration size and nesting limits.
6. The concrete adapter set required for semantic validation.
7. The persistence representation of configuration files versus SQLite records.
8. The mechanism for collecting component application reports.
9. The policy for activating configuration that affects multiple independent components.
10. The retention policy for historical snapshots and schema versions.

These decisions must not weaken immutable versioning, deterministic resolution, security precedence or recovery guarantees.

## 23. Related Documents

This specification depends on:

- `docs/03-architecture/configuration-management-design.md`
- `docs/03-architecture/components.md`
- `docs/04-specifications/event-infrastructure-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/agent-registry-interface.md`
- `docs/04-specifications/model-registry-interface.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/04-specifications/project-service-interface.md`

The implementation must also follow the shared platform contracts for authorization, errors, persistence, transactions, observability and event publication.

## 24. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial Configuration Management interface specification |

---

**End of document**