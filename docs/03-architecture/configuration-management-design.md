# Configuration Management — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/configuration-management-design.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the architectural design of Configuration Management.

Configuration Management provides a consistent mechanism for resolving, validating, versioning, activating and retrieving the effective configuration used by the platform.

Its purpose is to ensure that platform components operate with explicit, validated and traceable configuration while preserving configuration ownership, security boundaries and runtime consistency.

Configuration Management supports platform-wide settings, project-specific preferences and configuration values consumed by individual components.

It also establishes the boundary between ordinary configuration and sensitive information managed by SecretManager.

The design follows the architectural principles and configuration decisions already established in the platform.

## 2. Architectural Principles

Configuration Management follows these principles:

1. **Explicit configuration:** Configuration values and their meaning must be defined by versioned schemas.
2. **Deterministic resolution:** The same configuration inputs and resolution rules must produce the same effective configuration.
3. **Centralized validation:** Structural and cross-configuration validation must follow common platform mechanisms.
4. **Clear ownership:** Configuration Management must not take ownership of domain data already owned by specialized components.
5. **Controlled activation:** A validated configuration is not automatically an active configuration.
6. **Immutable execution snapshots:** An execution must retain the effective configuration selected when it started.
7. **Version traceability:** Every activated configuration and execution must be traceable to exact versions.
8. **Security precedence:** Lower-level configuration cannot weaken platform security restrictions or exceed platform limits.
9. **Secret separation:** Credentials and secret values must never be stored in ordinary configuration.
10. **Environment isolation:** Development, test and production configurations must remain logically separated.
11. **Recoverability:** Configuration state and activation history must survive platform restarts.
12. **Infrastructure independence:** Application components must not depend on YAML, JSON, SQLite or operating-system-specific configuration mechanisms.
13. **No implicit migration:** Incompatible configuration schemas must not be silently interpreted using different semantics.
14. **Human control:** Configuration changes requiring human approval cannot be approved or activated by agents.

## 3. Scope and Responsibilities

### 3.1. Responsibilities

Configuration Management is responsible for:

1. Maintaining platform-level configuration versions.
2. Maintaining project-level configuration versions.
3. Resolving applicable configuration layers.
4. Producing effective configuration snapshots.
5. Applying documented configuration precedence rules.
6. Validating configuration structure and values.
7. Coordinating semantic validation through the responsible components.
8. Maintaining configuration schema versions.
9. Maintaining activation records and active configuration references.
10. Supporting controlled configuration updates.
11. Providing immutable configuration snapshots to consumers.
12. Recording configuration changes and activation history.
13. Detecting incompatible or invalid configuration.
14. Supporting safe configuration recovery and reconciliation.
15. Providing diagnostic information about configuration resolution and validation.

### 3.2. Explicit exclusions

Configuration Management must not:

- Authorize agent operations.
- Approve configuration changes on behalf of the user.
- Activate configuration independently of the established activation process.
- Manage credentials or secret values.
- Own agent definitions or implementations.
- Own model definitions, provider definitions or model assignments.
- Own task priorities or workflow states.
- Own resource reservations or resource accounting.
- Create or manage provider instances.
- Execute infrastructure operations.
- Modify project lifecycle state.
- Decide whether a running execution should be restarted.
- Implement component-specific business rules.
- Replace the configuration mechanisms already owned by specialized components.

The Orchestrator retains operational authority.

Specialized components retain ownership of their domain-specific configuration and runtime behavior.

## 4. Configuration Categories

The platform distinguishes three principal configuration categories.

### 4.1. Platform configuration

Platform configuration establishes the general operating conditions of the platform.

Examples include:

- Application directories and storage locations.
- Database connection settings.
- Docker configuration.
- Global resource limits.
- Global concurrency limits.
- Logging and diagnostic settings.
- Security restrictions.
- Default operational policies.
- Environment-specific infrastructure settings.

Platform configuration establishes the upper boundaries that lower-level configuration cannot override.

### 4.2. Agent and model configuration

This category includes settings related to agents, models and providers.

Examples include:

- Agent-specific default parameters.
- Model assignments.
- Provider definitions.
- Model capabilities.
- Inference parameters.
- Agent execution limits.
- Provider-specific connection settings.

Ownership remains distributed:

| Information | Owner |
|---|---|
| Agent definitions and versions | AgentRegistry |
| Agent implementations | AgentRegistry and implementation infrastructure |
| Model definitions and capabilities | ModelRegistry |
| Provider definitions | ModelRegistry |
| Agent/model assignments | ModelRegistry |
| Effective model selection | ModelSelector |
| Provider instance configuration and lifecycle | LLMService |
| Cross-cutting platform defaults | Configuration Management |

Configuration Management may resolve and validate shared configuration references, but must not duplicate the authoritative records maintained by these components.

### 4.3. Project configuration

Project configuration contains preferences and restrictions associated with a specific project.

Examples include:

- Project-specific development preferences.
- Allowed technology choices.
- Project-specific execution constraints.
- Project-level resource preferences.
- Project-specific operational defaults.
- Project-specific external integration references.

Project configuration must remain subordinate to platform restrictions.

A project must not change global platform security policy or grant itself additional permissions.

### 4.4. Component-owned configuration

Some components maintain their own operational configuration because it is directly associated with their responsibilities.

Examples include:

- ResourceManager resource budget.
- LLMService provider instance configuration.
- ModelRegistry catalog definitions and assignments.
- AgentRegistry agent definitions.
- WorkspaceManager storage and retention policies, where defined by its own contracts.

These components remain authoritative for their respective data.

Configuration Management provides shared configuration mechanisms without forcing every component to delegate all configuration persistence to a single generic repository.

## 5. Configuration Sources

### 5.1. Supported sources

The MVP supports two principal persistence sources:

**Declarative configuration files**

YAML or JSON files are used for configuration that is suitable for version control.

Examples include:

- Platform defaults.
- Environment-specific defaults.
- Project configuration templates.
- Configuration schemas.
- Non-sensitive operational policies.

**Persistent operational state**

SQLite stores configuration information that represents operational state or requires controlled runtime updates.

Examples include:

- Configuration version metadata.
- Active configuration references.
- Activation history.
- Configuration validation results.
- Configuration change records.
- References to version-controlled configuration files.

The exact division between files and SQLite depends on the configuration category and its ownership.

### 5.2. Source precedence

The resolution order is:

1. Platform restrictions and mandatory policies.
2. Platform configuration defaults.
3. Agent or component defaults.
4. Project-specific configuration.
5. Explicit invocation-level parameters, where the relevant contract permits them.

This order does not mean that every value can be overridden by every subsequent layer.

Platform restrictions and mandatory policies are immutable constraints from the perspective of lower-level configuration.

For example:

- A project may select an allowed development framework.
- A project may request a lower resource limit.
- A project cannot increase the global resource budget.
- An agent cannot grant itself additional tool permissions.
- An invocation cannot override a mandatory security restriction.

### 5.3. Environment-specific configuration

The platform supports:

- `DEVELOPMENT`
- `TEST`
- `PRODUCTION`

Each environment has an explicit configuration identity.

Environment-specific configuration may define different:

- Storage locations.
- Database locations.
- Provider endpoints.
- Resource budgets.
- Docker settings.
- Logging policies.
- External integration settings.

Environment selection is an operational platform decision.

A project or agent cannot change the active platform environment.

Development and test environments must not access production resources or data unless an explicit, controlled mechanism permits it.

The MVP does not require separate installations of the platform for each environment.

## 6. Configuration Resolution

### 6.1. Resolution process

Configuration resolution follows these steps:

1. Identify the platform environment.
2. Identify the requested configuration scope.
3. Retrieve the applicable configuration versions.
4. Resolve the applicable source layers.
5. Apply the documented precedence rules.
6. Validate the resulting structure.
7. Apply the relevant semantic validation.
8. Produce an immutable effective configuration snapshot.
9. Record the exact source versions and references used.

The resolution process must be deterministic.

The resolver must not retrieve arbitrary values from unrelated project or agent contexts.

### 6.2. Merge semantics

Configuration resolution must use explicit and predictable merge rules.

The MVP adopts the following defaults:

- Scalar values are overridden only when the higher-precedence layer is permitted to override them.
- Nested mappings are merged recursively when their schema permits merging.
- Lists are replaced as a whole by a higher-precedence value.
- Missing values retain the applicable lower-precedence value or documented default.
- Explicit null values are accepted only when the schema defines their meaning.
- Unknown fields are rejected unless the relevant schema explicitly allows extensions.

The resolver must not silently concatenate lists or infer special behavior from field names.

Schemas may define more specific merge behavior where required.

### 6.3. Missing configuration

Configuration Management must distinguish between:

- Required values with no configured value.
- Optional values with documented defaults.
- Values inherited from another configuration layer.
- Values intentionally absent.
- Values that are not applicable.

A missing mandatory value must cause validation failure.

The system must not invent arbitrary defaults for mandatory configuration.

### 6.4. Effective configuration snapshot

An effective configuration snapshot represents the complete resolved configuration used by a consumer.

It must identify:

- Snapshot identity.
- Configuration scope.
- Environment.
- Relevant project or component identity.
- Source configuration versions.
- Schema versions.
- Resolved values or approved references.
- Creation timestamp.
- Correlation identity.

The snapshot is immutable after creation.

A new configuration resolution produces a new snapshot.

The snapshot must not contain secret values.

Secret references may be included when required by a component contract, subject to the security rules defined in this document.

## 7. Configuration Schemas

### 7.1. Schema ownership

Configuration schemas are maintained by the component responsible for the corresponding configuration contract.

Configuration Management provides the common mechanism for registering, identifying and validating schemas.

It does not define the internal structure of every component's configuration.

Examples:

- AgentRegistry defines the schema for AgentDefinition.
- ModelRegistry defines the schema for provider and model definitions.
- ResourceManager defines the schema for resource budget configuration.
- LLMService defines the schema for provider instance configuration.
- Configuration Management defines schemas for shared platform and project configuration.

### 7.2. Schema versioning

Every configuration schema must have an explicit identity and version.

A schema version identifies the expected structure and validation semantics.

Configuration versions must reference the schema version against which they were validated.

A schema change that alters interpretation or validation behavior requires a new version.

### 7.3. Compatibility

The platform must distinguish:

- Backward-compatible schema changes.
- Incompatible schema changes.
- Deprecated fields.
- Removed fields.
- Required migration steps.

A configuration must not be interpreted using a different schema version without an explicit compatibility or migration decision.

### 7.4. Defaults

Defaults must be documented and associated with a schema version.

A default must not silently change the behavior of an already activated configuration.

Changing a default in a way that affects effective behavior requires a new configuration version and the applicable validation and activation process.

## 8. ConfigurationValidator

### 8.1. Responsibility

`ConfigurationValidator` provides common validation capabilities.

It is responsible for:

1. Structural validation.
2. Type validation.
3. Required-field validation.
4. Value constraint validation.
5. Schema compatibility checks.
6. Detection of unknown or deprecated fields.
7. Validation of configuration references.
8. Coordination of applicable semantic validators.
9. Producing structured validation results.

### 8.2. Structural validation

Structural validation verifies:

- Valid configuration format.
- Correct data types.
- Required fields.
- Allowed fields.
- Valid identifiers.
- Valid enumerated values.
- Numeric ranges.
- String constraints.
- Nested object structure.
- List element structure.

### 8.3. Semantic validation

Semantic validation verifies that configuration values are meaningful in the context where they will be used.

Examples include:

- A provider reference exists in ModelRegistry.
- A model assignment references a valid model version.
- A resource budget uses supported resource dimensions.
- A project preference does not contradict platform restrictions.
- A provider configuration satisfies the adapter's requirements.
- A referenced workspace or storage policy is supported.

Semantic validation must use the authoritative component responsible for the referenced information.

ConfigurationValidator must not recreate those components' domain rules.

### 8.4. Validation result

A validation result must distinguish:

- Valid configuration.
- Invalid configuration.
- Incompatible configuration.
- Configuration requiring migration.
- Validation that could not be completed.

Validation errors must identify the affected field or reference where possible.

The result must not expose secret values or sensitive internal details.

### 8.5. Validation versus approval

Validation does not constitute approval.

A technically valid configuration may still require human approval before activation.

The Director may analyze validation results and recommend changes, but cannot approve or activate configuration.

## 9. Configuration Versioning

### 9.1. Immutable versions

Configuration versions are immutable once created.

A modification creates a new version.

An existing version must not be silently overwritten.

This preserves the ability to identify exactly which configuration was used by an execution.

### 9.2. Version identity

A configuration version must identify:

- Configuration identity.
- Version number or stable version reference.
- Schema identity and version.
- Configuration scope.
- Environment, when applicable.
- Creation timestamp.
- Source reference.
- Validation status.
- Change description.
- Correlation identity.

### 9.3. Historical versions

Previous versions must remain available while they are referenced by:

- Active executions.
- Historical executions.
- Provider instances.
- Model selections.
- Operational records.
- Audit history.

A deprecated configuration version must not be selected for new operations unless an explicit compatibility or recovery policy permits it.

Historical records must remain interpretable after newer versions are introduced.

### 9.4. Version comparison

Configuration Management should provide a structured comparison between versions.

The comparison must identify:

- Added values.
- Removed values.
- Changed values.
- Schema changes.
- Changed references.
- Changes affecting security or operational limits.

Secret values must never appear in the comparison.

A secret reference may be shown as changed without revealing its underlying value.

## 10. Configuration Activation

### 10.1. Activation principles

Configuration activation is a controlled operation separate from configuration creation and validation.

A configuration may exist and be valid without being active.

The activation process must verify:

- The exact configuration version.
- Its validation result.
- Its schema compatibility.
- Its applicable approval requirements.
- Its environment and scope.
- Its compatibility with the current platform state.

### 10.2. Activation authority

The Orchestrator retains authority over activation.

Configuration Management provides the mechanisms to validate, persist and record activation state.

It must not independently decide that a configuration is authorized for activation.

Human approval is mandatory for changes that affect agent behavior, according to the existing platform decision.

The Director may propose activation but cannot approve it.

### 10.3. Activation process

A normal activation follows this sequence:

1. A configuration change is submitted.
2. A new immutable configuration version is created.
3. ConfigurationValidator validates it.
4. Relevant component validators perform semantic checks.
5. The Orchestrator evaluates the operation and its approval requirements.
6. Required human approval is obtained.
7. The Orchestrator authorizes activation.
8. Configuration Management records the active version reference.
9. The affected component is notified or asked to apply the new configuration.
10. The activation result is recorded.

The exact activation mechanism depends on the component.

Configuration Management must not directly reconfigure provider instances, Docker containers or running executions.

### 10.4. Atomic activation

The active configuration reference must change atomically from the perspective of new configuration resolutions.

A new resolution must observe either the previous active version or the new active version, never a partially applied combination.

When several configuration categories must change together, the activation mechanism must define whether they form one atomic configuration set or independent activations.

The MVP must not claim global atomicity across multiple independent component services.

### 10.5. Activation failure

If activation fails:

- The failure must be recorded.
- The previous active reference must not be silently overwritten.
- The new version must remain available for diagnosis.
- The affected component must report its actual runtime state.
- The Orchestrator must determine whether intervention or a controlled recovery is required.

Configuration Management must not report successful activation merely because the active reference was updated if the component has not confirmed the required application of that configuration.

## 11. Runtime Configuration Changes

### 11.1. Execution isolation

Configuration changes do not modify executions that have already started.

Each execution uses the configuration snapshot associated with its invocation.

The snapshot remains fixed for the execution's lifetime.

This applies to:

- Agent configuration.
- Model selection and inference parameters.
- Tool configuration.
- Project preferences.
- Execution limits.
- Relevant platform settings.

### 11.2. New executions

New executions resolve the currently active configuration versions.

An explicit configuration reference may be used when a recovery or historical operation requires a particular version and the applicable policy permits it.

### 11.3. Component-specific reconfiguration

Some components require an explicit reconfiguration process.

For example, LLMService manages provider instance replacement and draining.

Configuration Management provides the new configuration version and activation information but does not manage provider instance lifecycle.

Likewise, ResourceManager applies its own rules when resource budget configuration changes.

### 11.4. In-flight operations

A configuration change must not silently alter the assumptions of an in-flight operation.

If a security-critical change requires immediate intervention, the Orchestrator and the responsible component must apply the relevant operational policy.

Configuration Management itself does not decide whether an execution must be cancelled.

## 12. Configuration Rollback

### 12.1. Rollback semantics

Rollback means selecting a previously validated and compatible configuration version for new operations.

It does not erase the version being replaced or rewrite historical activation records.

### 12.2. Rollback process

A rollback follows the normal activation process:

1. Identify the target historical version.
2. Verify that it remains compatible with the current schema and platform.
3. Validate its references and dependencies.
4. Evaluate approval requirements.
5. Obtain required authorization.
6. Activate the selected version.
7. Record the rollback as a new activation event.

### 12.3. Limitations

Rollback does not automatically:

- Restore external provider state.
- Undo completed executions.
- Reverse business operations.
- Revert artifact versions.
- Cancel running operations.
- Recreate revoked secrets.

Such operations belong to their respective components and require separate authorization.

## 13. Secret Management Integration

### 13.1. Separation of responsibilities

`SecretManager` remains the sole owner of secret values and their lifecycle.

Configuration Management may store references to secrets but must never store secret values in ordinary configuration.

### 13.2. Secret references

A configuration may refer to a secret through a stable secret identifier.

The reference must not expose:

- Secret contents.
- Encryption keys.
- Operating-system protection details.
- Credentials embedded in connection strings.

The reference must be validated against the SecretManager contract.

### 13.3. Secret resolution

Configuration Management does not resolve secret values.

The component that requires a secret must obtain it through the authorized SecretManager flow.

The Orchestrator verifies the execution's permission to use the secret.

Agents cannot read, list or manage secret values.

### 13.4. Revocation

A revoked secret must not be supplied to new operations.

The behavior of existing operations follows the applicable SecretManager and component policies.

Configuration snapshots retain the secret reference used, not the secret value.

## 14. Persistence and Data Ownership

### 14.1. Persistence model

The MVP uses SQLite for operational configuration metadata and activation state.

Declarative configuration files may be stored in version-controlled project or platform locations.

Configuration Management accesses persistence through repository abstractions.

Application-level contracts must not expose SQLite connections, SQL statements or physical database paths.

### 14.2. Core records

The implementation is expected to persist concepts such as:

- Configuration identity.
- Configuration version.
- Schema identity and version.
- Configuration scope.
- Environment.
- Source reference.
- Validation result.
- Active configuration reference.
- Activation history.
- Configuration change history.
- Effective configuration snapshot metadata.

The exact entities and persistence schema are defined in the interface specification.

### 14.3. Ownership boundaries

Configuration Management must not duplicate authoritative domain records.

For example:

- Agent definitions remain in AgentRegistry.
- Model definitions and assignments remain in ModelRegistry.
- Resource budgets remain owned by ResourceManager.
- Provider instances remain owned by LLMService.
- Project identity and administrative data remain owned by ProjectService.
- Project lifecycle remains owned by WorkflowService.

Configuration Management may retain references and effective snapshots needed for resolution and traceability.

### 14.4. Transaction boundaries

A configuration update and its associated metadata must be persisted consistently.

An activation record and the corresponding active reference must be updated atomically within the applicable persistence transaction.

The design must not assume a distributed transaction across independent component repositories.

Where cross-component coordination is required, the Orchestrator coordinates the operation and records partial or uncertain outcomes.

## 15. Events and Observability

### 15.1. Event publication

Configuration Management uses the common EventPublisher and Event Infrastructure.

It must not implement an independent event log or Outbox mechanism.

Relevant events may include:

- `CONFIGURATION_VERSION_CREATED`
- `CONFIGURATION_VALIDATION_COMPLETED`
- `CONFIGURATION_VALIDATION_FAILED`
- `CONFIGURATION_ACTIVATED`
- `CONFIGURATION_ACTIVATION_FAILED`
- `CONFIGURATION_ROLLED_BACK`
- `CONFIGURATION_DEPRECATED`

The final event contracts and payloads are defined in the interface specification.

### 15.2. Event semantics

Events report configuration lifecycle facts.

They do not grant permission to activate or use a configuration.

Consumers must query the authoritative component when they need current configuration state.

Event publication must follow the transaction and Outbox rules established by Event Infrastructure.

### 15.3. Diagnostics

Configuration diagnostics should provide:

- Active configuration version.
- Environment and scope.
- Source versions used in resolution.
- Schema compatibility.
- Validation result.
- Activation history.
- Configuration conflicts.
- Missing references.
- Component application status.

Diagnostics must not expose secret values or sensitive connection details.

## 16. Security

Configuration Management must enforce the following security principles:

1. Configuration input is untrusted until validated.
2. Agents cannot directly modify active platform configuration.
3. Agents cannot activate configurations.
4. Projects cannot override platform security restrictions.
5. Secret values are never stored in ordinary configuration.
6. Configuration files must not permit arbitrary code execution.
7. Configuration parsing must be safe and bounded.
8. External references must be validated before use.
9. Configuration diagnostics must redact sensitive information.
10. Configuration changes must be auditable.
11. Configuration access must follow the platform's authorization mechanisms.
12. Environment boundaries must be enforced.

YAML parsing must not enable arbitrary object construction or code execution.

Configuration values must not be interpreted as executable expressions unless a separately authorized and explicitly designed mechanism exists.

## 17. Internal Architecture

Configuration Management is organized around the following internal responsibilities.

### 17.1. ConfigurationManager

The public façade.

Responsibilities:

- Resolve configuration requests.
- Retrieve configuration versions.
- Create configuration versions.
- Coordinate validation.
- Retrieve active configuration references.
- Produce effective configuration snapshots.
- Coordinate activation operations authorized by the Orchestrator.
- Expose configuration diagnostics.

It does not own component-specific domain data.

### 17.2. ConfigurationResolver

Resolves the applicable configuration layers.

Responsibilities:

- Identify applicable sources.
- Apply precedence rules.
- Apply schema-defined merge behavior.
- Resolve defaults.
- Produce deterministic effective values.
- Record source references.

It does not perform business authorization.

### 17.3. ConfigurationValidator

Provides common structural and semantic validation coordination.

It delegates specialized validation to the responsible components.

### 17.4. ConfigurationSchemaRegistry

Maintains references to configuration schemas and their versions.

Responsibilities:

- Register schema descriptors.
- Resolve exact schema versions.
- Validate schema compatibility metadata.
- Identify deprecated schemas.
- Support controlled migration planning.

It does not own the schemas of specialized domain registries.

### 17.5. ConfigurationRepository

Persists configuration metadata and operational state.

Responsibilities:

- Store configuration identities and versions.
- Store active configuration references.
- Store validation metadata.
- Store activation history.
- Retrieve historical configuration records.
- Enforce uniqueness and concurrency constraints.

It does not expose persistence implementation details through public contracts.

### 17.6. ConfigurationSnapshotFactory

Creates immutable effective configuration snapshots.

Responsibilities:

- Assemble resolved configuration metadata.
- Record source versions.
- Associate schema versions.
- Produce stable snapshot identities.
- Ensure secret values are excluded.

### 17.7. ConfigurationActivationCoordinator

Coordinates activation persistence and interaction with affected components.

It does not possess independent authorization authority.

It executes only activation operations authorized through the Orchestrator.

Component-specific application and confirmation remain the responsibility of the affected component.

## 18. Integration with Platform Components

### 18.1. Orchestrator

The Orchestrator:

- Receives configuration change requests.
- Evaluates authorization.
- Determines approval requirements.
- Requests validation.
- Authorizes activation.
- Coordinates recovery and intervention.
- Ensures that agent proposals cannot bypass human approval.

Configuration Management does not replace these responsibilities.

### 18.2. AgentRegistry

AgentRegistry remains responsible for AgentDefinition versions and their lifecycle.

Configuration Management may resolve shared defaults and references used by agent execution.

It must not modify or duplicate AgentDefinition records.

### 18.3. ModelRegistry and ModelSelector

ModelRegistry remains authoritative for provider definitions, model definitions, capabilities and assignments.

ModelSelector resolves the effective model for an invocation.

Configuration Management may supply platform defaults and applicable restrictions.

It must not select models or modify assignments.

### 18.4. LLMService

LLMService owns provider instance configuration and lifecycle.

It receives an exact approved configuration version when a provider instance must be initialized or replaced.

Configuration Management does not create, initialize, drain or close provider instances.

### 18.5. ResourceManager

ResourceManager owns its resource budget and reservation accounting.

Configuration Management may provide validated platform-level limits or references used by ResourceManager.

ResourceManager remains responsible for applying its own configuration and preserving existing reservations when budgets change.

### 18.6. ProjectService

ProjectService remains the owner of project identity and administrative information.

Configuration Management associates project configuration with an existing project identity.

It does not create, delete or select projects.

### 18.7. SecretManager

SecretManager owns secret creation, storage, retrieval, revocation and deletion.

Configuration Management stores only references and associated non-sensitive metadata where necessary.

### 18.8. Event Infrastructure

Configuration Management uses the shared EventPublisher and event-processing mechanisms.

It does not introduce an independent event delivery implementation.

## 19. Failure Handling and Recovery

### 19.1. Validation failure

An invalid configuration must not become active.

The validation result remains available for diagnosis.

The existing active configuration remains unchanged.

### 19.2. Persistence failure

A configuration version or activation must not be reported as successfully persisted when the outcome is uncertain.

The original configuration identity and operation identity must be preserved for reconciliation.

### 19.3. Activation uncertainty

If activation confirmation is lost:

- The operation remains explicitly uncertain.
- The system queries authoritative activation state.
- It does not generate a new configuration version merely to retry confirmation.
- It does not assume that the previous or new configuration is active without evidence.

### 19.4. Component application failure

If a component cannot apply a new configuration:

- Its actual state must remain visible.
- The activation operation must not be reported as fully successful.
- The previous configuration must not be silently reactivated unless a controlled recovery operation confirms that action is safe.
- The Orchestrator determines the next action.

### 19.5. Startup recovery

After a platform restart, Configuration Management must:

1. Load persisted active configuration references.
2. Validate their schema compatibility.
3. Identify incomplete activation operations.
4. Reconcile uncertain activation outcomes.
5. Preserve historical versions and records.
6. Expose components whose configuration application requires recovery.

Recovery must not silently select an arbitrary latest configuration.

## 20. MVP Scope

The initial implementation includes:

- Platform configuration.
- Project configuration.
- Development, test and production environment identification.
- YAML and JSON declarative sources.
- SQLite configuration metadata and activation state.
- Explicit configuration precedence.
- Deterministic configuration resolution.
- Versioned schemas.
- Structural and delegated semantic validation.
- Immutable effective configuration snapshots.
- Controlled activation.
- Human approval integration where required.
- Configuration history and diagnostics.
- Secret references through SecretManager.
- Event publication through common Event Infrastructure.
- Startup recovery of incomplete configuration operations.

The MVP does not require:

- Distributed configuration services.
- Remote configuration servers.
- Dynamic configuration propagation across multiple machines.
- Kubernetes ConfigMaps or Secrets.
- Arbitrary executable configuration.
- A general-purpose expression language.
- Automatic secret rotation.
- Automatic migration of arbitrary incompatible schemas.
- Configuration synchronization across independent installations.
- A dynamic plugin-based configuration system.
- Global atomic activation across independent component services.

## 21. Risks and Implementation Considerations

The following issues require attention during implementation.

### 21.1. Ownership boundaries

The most important risk is duplicating configuration already owned by specialized components.

The implementation must distinguish shared configuration resolution from component-owned configuration data.

### 21.2. Merge semantics

Implicit merge behavior can produce surprising results.

Every configurable field must have explicit merge semantics or use the documented defaults.

### 21.3. Schema evolution

Schema changes can make historical configuration difficult to interpret.

Historical schema versions must remain identifiable and available for as long as referenced.

### 21.4. Activation across components

A configuration change may affect multiple components.

The MVP must define explicit coordination and partial-failure behavior rather than assuming a global transaction.

### 21.5. Secret revocation

A configuration snapshot may reference a secret that is subsequently revoked.

The consuming component must verify current secret usability when required. A historical snapshot does not grant permission to use a revoked secret.

### 21.6. Runtime consistency

Running executions must remain associated with their original effective configuration.

Component reconfiguration must not mutate their existing snapshots.

### 21.7. Recovery

An interrupted activation may leave a component's applied state different from the active configuration reference.

The implementation must expose and reconcile this condition explicitly.

## 22. Related Documents

This design depends on:

- `docs/03-architecture/components.md`
- `docs/03-architecture/agent-registry-design.md`
- `docs/03-architecture/model-registry-design.md`
- `docs/03-architecture/model-selector-design.md`
- `docs/03-architecture/llm-service-design.md`
- `docs/03-architecture/resource-manager-design.md`
- `docs/03-architecture/approval-service-design.md`
- `docs/03-architecture/event-infrastructure-design.md`
- `docs/04-specifications/agent-registry-interface.md`
- `docs/04-specifications/model-registry-interface.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/event-infrastructure-interface.md`

The implementation must also follow the shared platform contracts for authorization, persistence, errors, transactions and observability.

## 23. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial Configuration Management architecture design |

---

**End of document**