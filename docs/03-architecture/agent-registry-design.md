# Agent Registry — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** Agent Registry Architecture Design  
**Version:** 0.3  
**Status:** Draft for review  
**Date:** 2026-12-20

## 1. Purpose

This document defines the architectural responsibilities, boundaries, components, data concepts, and operational behavior of the Agent Registry.

Agent Registry is the platform catalog and deterministic resolution mechanism for agent definitions and their implementations.

It identifies an exact implementation compatible with a requested agent definition. It does not instantiate agents, execute them, grant permissions, or coordinate their runtime behavior.

## 2. Architectural position

The principal dependency direction is:

`AgentManager → AgentRegistry`

AgentManager requests an `AgentResolution` and uses it as an input to create an immutable `AgentExecutionSnapshot`.

The AgentImplementationLoader subsequently obtains and verifies the referenced implementation artifact. AgentFactory creates the runtime instance under AgentManager's execution flow.

The responsibility boundaries are:

- **AgentRegistry:** catalog management, validation, lifecycle management and exact resolution.
- **AgentManager:** execution lifecycle, snapshot creation, agent instantiation coordination and invocation control.
- **AgentImplementationLoader:** retrieval and integrity verification of implementation artifacts.
- **AgentFactory:** creation of runtime agent instances.
- **AgentRuntime:** restricted capabilities available to an executing agent.

AgentRegistry does not call AgentManager, AgentFactory, AgentRuntime or the Orchestrator to perform execution.

### 2.1 Responsibilities

AgentRegistry is responsible for:

- Registering versioned agent definitions and implementations.
- Validating their structure, contracts, capabilities, dependencies and integrity metadata.
- Managing definition and implementation lifecycle states.
- Resolving a request to one exact compatible implementation.
- Maintaining explicit default-implementation associations.
- Exposing authorized, paginated catalog queries.
- Recording operations, validation reports, audit information and domain events.
- Diagnosing catalog inconsistencies and supporting controlled recovery.

### 2.2 Explicit non-responsibilities

AgentRegistry does not:

- Create agent instances or execution snapshots.
- Load, execute or interpret agent code or prompts.
- Select or invoke LLM providers.
- Choose tools or grant tool permissions.
- Authorize agent execution or infer permissions from catalog visibility.
- Execute business workflows or coordinate agents.
- Silently migrate contracts or transform incompatible artifacts.
- Select the newest implementation automatically.
- Perform semantic or embedding-based implementation selection.
- Automatically substitute an implementation after a resolution has been fixed.
- Manage the runtime lifecycle of an executing agent.

The Orchestrator and central AuthorizationService remain responsible for authorization and action-access control. AgentRuntime is an execution environment, not an authority source.

## 3. Core concepts

### 3.1 AgentDefinition

An `AgentDefinition` describes the functional and contractual requirements of an agent independently of any concrete implementation.

It identifies the agent's role, responsibilities, required capabilities, declared dependencies and applicable contract version.

A definition does not contain implementation code or an implicit default implementation.

It also does not directly identify a concrete model or provider. Model selection and effective execution configuration are resolved through the platform's corresponding components and fixed by AgentManager in the execution snapshot.

An AgentDefinition version is immutable after registration.

### 3.2 AgentImplementation

An `AgentImplementation` represents a concrete, versioned implementation of an agent.

It declares:

- Its implementation identity and version.
- The contract versions it supports.
- The capabilities it provides.
- Its declared dependencies.
- Its artifact reference.
- Its fingerprint and provenance.
- Supplementary metadata.

The implementation artifact is stored and managed through ArtifactRepository. AgentRegistry stores its catalog information and references, not the artifact bytes.

An implementation may be compatible with more than one definition.

A change affecting implementation behavior, compatibility, dependencies or artifact content requires a new implementation version. Registered versions are not edited in place.

### 3.3 AgentResolution

An `AgentResolution` is an immutable record identifying one exact definition/implementation pairing that passed the required compatibility checks.

It records:

- Exact definition and implementation references.
- The selected contract version.
- Verified capabilities and declared dependency information.
- The implementation fingerprint.
- Scope and project context.
- Resolution identity and timestamp.

A resolution:

- Identifies an exact pairing.
- Is not an authorization grant.
- Is not an agent instance.
- Does not guarantee that the referenced artifact remains available.
- Does not change when a default association changes.

The implementation loader must independently verify artifact availability and integrity before the artifact can be used.

### 3.4 AgentExecutionSnapshot

AgentManager creates an immutable `AgentExecutionSnapshot` using the exact resolution returned by AgentRegistry.

The snapshot pins the definition and implementation versions and the concrete execution inputs required for that invocation, including the artifact reference, fingerprint, resolved dependencies, applicable contracts, model selection, effective configuration, limits, policy references and context reference.

AgentRegistry does not create or own this snapshot.

The snapshot contains no credentials or permissions. Current authorization and security revocations continue to apply even when execution inputs have been fixed.

No automatic implementation substitution is permitted after snapshot creation.

## 4. Identity, versioning and scopes

### 4.1 Scopes

The initial scopes are:

- `PLATFORM`: platform-wide definitions.
- `PROJECT`: definitions owned by a specific project.
- `CUSTOM`: definitions managed under an explicitly configured custom isolation policy.

Definition identity is:

`scope + project_id + agent_id`

Rules:

- `PROJECT` requires a non-empty `project_id`.
- `PLATFORM` requires `project_id` to be null.
- `CUSTOM` requires an explicit identity and isolation policy. It must not be treated as equivalent to `PLATFORM`.

A single logical AgentRegistry may store all scopes, but queries, registration and resolution must enforce scope boundaries.

Visibility does not imply authorization. Records belonging to one project must never overwrite records belonging to another project or the platform.

### 4.2 Versioned references

`AgentDefinitionRef` contains:

- `scope`
- `project_id`
- `agent_id`
- `version`

`AgentImplementationRef` contains:

- `implementation_id`
- `version`

Implementation identity is independent from definition identity.

All persisted and returned resolutions use complete versioned references.

When a caller supplies an exact version, AgentRegistry must honor it or return a meaningful failure. It must not silently replace it with another version.

### 4.3 Immutability and lifecycle metadata

The content of a registered definition or implementation version is immutable.

Lifecycle status is managed independently from that immutable content.

The public catalog representation may expose the current lifecycle status alongside the immutable version data, but a lifecycle transition must not modify the registered definition or implementation content.

A change to the definition or implementation itself requires a new version. A change to its lifecycle status does not.

This distinction also applies to audit metadata and validation reports: these are separately recorded and do not modify the registered version.

## 5. Lifecycle model

Definition and implementation lifecycle states are independent.

`AgentDefinitionStatus`:

- `DRAFT`
- `VALIDATED`
- `ACTIVE`
- `DISABLED`
- `DEPRECATED`

`AgentImplementationStatus`:

- `REGISTERED`
- `VALIDATED`
- `ACTIVE`
- `DISABLED`
- `DEPRECATED`

Human approval is a separate workflow and is not represented as an entity lifecycle status.

### 5.1 Registration and validation

Registration creates an immutable version and its initial lifecycle state.

Registration does not activate an entity.

Validation evaluates the exact registered version and produces an immutable validation report.

A successful validation may advance the corresponding lifecycle state to `VALIDATED`, subject to the lifecycle rules and concurrency checks.

A failed validation does not make the entity eligible for activation.

Validation does not itself imply human approval or activation.

### 5.2 Activation

Activation requires:

- A successful validation report for the exact version.
- A report that remains applicable under the configured validation policy.
- Applicable human approval, where required.
- Successful rechecking of relevant dependencies and preconditions.
- Authorization of the requested operation.
- Atomic persistence of the lifecycle transition.

Definition and implementation activation are independent operations.

### 5.3 Disablement and deprecation

Disabled or deprecated entities are not eligible for new resolutions.

Existing execution snapshots remain pinned and are not modified or automatically cancelled by AgentRegistry.

Security revocation is communicated through events. AgentManager, ExecutionController and the applicable platform security mechanisms determine its impact under platform policy.

Lifecycle transitions are explicit, validated, audited and concurrency-safe.

Invalid transitions return `INVALID_STATE_TRANSITION`.

Any reactivation permitted by policy requires fresh validation and applicable approval.

## 6. Internal architecture

The public `AgentRegistry` facade coordinates focused internal services.

The design should avoid both a large facade containing all business logic and unnecessary classes for trivial operations.

### 6.1 Public facade

`AgentRegistry` is the public entry point implementing `IAgentRegistry`.

It:

- Applies common request validation.
- Receives the operation context.
- Delegates operations to the appropriate internal service.
- Normalizes results and errors.
- Preserves correlation and audit information.

It does not expose repositories or internal service objects to callers.

### 6.2 Internal services

**RegistrationService**

- Registers immutable definition and implementation versions.
- Checks duplicate identities and versions.
- Persists initial catalog records and operation information.

**ResolutionService**

- Coordinates candidate discovery.
- Checks lifecycle eligibility.
- Requests compatibility validation.
- Obtains explicit default associations where applicable.
- Coordinates deterministic resolution.

**LifecycleService**

- Validates lifecycle transitions.
- Checks validation reports and applicable approval.
- Performs atomic lifecycle changes.

**DefaultImplementationService**

- Maintains explicit default associations.
- Enforces uniqueness and compatibility requirements.
- Performs transactional updates.

**AgentRegistryRecoveryService**

- Reconciles incomplete or unknown operations.
- Applies controlled and audited recovery procedures.

**AgentRegistryDiagnosticService**

- Performs read-only integrity and consistency checks.
- Reports catalog and dependency inconsistencies.

### 6.3 Validators

**AgentDefinitionValidator**

Validates definition structure, scope, contract references, required capabilities, dependencies and metadata.

**AgentImplementationValidator**

Validates implementation structure, supported contracts, provided capabilities, dependencies, artifact reference, fingerprint, provenance and trust requirements.

**AgentCompatibilityValidator**

Evaluates one exact definition/implementation pair using explicit contractual rules.

Validators:

- Do not mutate catalog entities.
- Do not execute implementation code.
- Do not instantiate agents.
- Do not grant permissions.
- Do not replace an incompatible implementation with another candidate.

### 6.4 Persistence and integration ports

AgentRegistry depends on abstractions for:

- Definition repository.
- Implementation repository.
- Default-association repository.
- Operation repository.
- Validation-report repository.
- ContractRegistry.
- ArtifactRepository.
- AuthorizationService.
- ConfigurationManager.
- EventPublisher backed by Transactional Outbox.

ContractRegistry is the source of truth for contracts.

AgentRegistry validates contract references and compatibility but does not own contract definitions or migrate contracts.

ArtifactRepository is the source of truth for implementation artifact storage. AgentRegistry checks relevant artifact metadata and integrity information through its interface.

## 7. Capabilities and dependencies

### 7.1 Capabilities

An `AgentCapability` identifies a capability using:

- `capability_id`
- `version`
- Optional parameters

Definitions declare required capabilities. Implementations declare provided capabilities.

Compatibility requires an explicit contract match, including capability versions and parameter constraints where applicable.

Embeddings and semantic similarity are not used to establish contractual compatibility.

### 7.2 Dependencies

An `AgentDependency` declares:

- Dependency identifier.
- Dependency type.
- Version constraint.
- Whether it is required.
- Optional scope information.

Initial dependency types are:

- `AGENT`
- `CONTRACT`
- `MODEL`
- `TOOL`

Dependencies are validated before activation and resolution.

Agent-to-agent dependency cycles must be detected.

Existence and compatibility checks for external dependencies are delegated to their respective registries:

- Contract dependencies to ContractRegistry.
- Model dependencies to ModelRegistry and applicable model-selection mechanisms.
- Tool dependencies to ToolRegistry through its owning component.
- Artifact references to ArtifactRepository.

AgentRegistry verifies that the declared dependency information is structurally valid and that the relevant external checks succeed. It does not take ownership of those external records.

The registry records verified dependency information in the resolution.

Concrete execution-time dependency pinning is performed by AgentManager when it creates the execution snapshot.

### 7.3 Dependency boundaries

A dependency being declared or validated does not imply that the agent can access or execute the corresponding resource.

For example:

- A declared tool dependency does not grant permission to invoke that tool.
- A declared model dependency does not provide provider credentials.
- A declared agent dependency does not instantiate or execute another agent.

Execution permissions and runtime access remain subject to the corresponding platform controls.

## 8. Deterministic resolution

A resolution request identifies an agent and scope and may constrain:

- Definition version.
- Implementation identity.
- Implementation version.

The resolution algorithm is deterministic:

1. Validate request structure and scope/project constraints.
2. Locate the exact definition version when supplied. Otherwise, apply the explicitly defined definition-version request policy.
3. Verify that the definition is eligible for new resolution.
4. If implementation constraints are supplied, restrict candidates to those exact constraints.
5. If no implementation is specified, consult the explicit default association.
6. Verify that the selected candidate is active and compatible with the definition.
7. Return the sole eligible exact pairing.
8. Return `AMBIGUOUS_RESOLUTION` if multiple eligible candidates remain without a unique explicit selection.
9. Return a specific not-found or incompatibility error when no candidate qualifies.

The registry never chooses the latest version merely because it is newest.

A default is explicit and unique for the exact definition reference. It must refer to an active and compatible implementation.

If a default is missing, invalid or incompatible, the registry must not silently choose another implementation.

A default change affects future resolutions only.

### 8.1 Selection policy

`AgentImplementationSelectionPolicy` is a pure selection policy.

It receives already identified candidates and the applicable constraints and returns an exact reference or a selection error.

It:

- Does not access repositories.
- Does not perform authorization.
- Does not execute validation itself.
- Does not mutate catalog state.
- Never chooses the latest version implicitly.
- Rejects unresolved ambiguity.

The policy does not replace the compatibility validator. Candidate compatibility must be established before a candidate can be considered eligible.

## 9. Operations, idempotency and concurrency

Mutating operations are tracked as `AgentRegistryOperation` records containing:

- Operation identity.
- Operation type.
- Target reference.
- Initiating actor.
- Correlation identifier.
- Status.
- Relevant timestamps.

Operation states are:

- `PENDING`
- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

These states are independent of entity lifecycle states.

`UNKNOWN` means the final outcome cannot yet be established. It must be reconciled before a retry can be considered safe.

### 9.1 Operation context

`OperationContext` carries:

- Trusted actor identity.
- `correlation_id`.
- Optional operation identifier.
- Idempotency information where applicable.
- Expected registry version where optimistic concurrency is required.

It must not contain raw credentials or act as an alternative authorization mechanism.

The central AuthorizationService evaluates trusted identity and policy.

### 9.2 Concurrency controls

Concurrency controls include:

- Optimistic `registry_version` checks.
- Atomic lifecycle transitions.
- Transactional uniqueness for default associations.
- Coherent catalog reads during resolution.
- Revalidation of relevant preconditions before activation.
- Idempotency keys for operations where retry safety requires them.

Long-running validation must not hold a long database transaction.

Its result must be bound to the exact immutable target version. Relevant preconditions must be rechecked before activation.

Resolution must observe a coherent catalog state so that it cannot combine incompatible versions or lifecycle information from inconsistent reads.

## 10. Validation reports

An `AgentRegistryValidationReport` is immutable and bound to one exact target reference.

It records:

- Validation identity.
- Exact target reference.
- Overall validation result.
- Individual checks.
- Validation time.
- Validator version.
- Correlation identifier.

Check categories include:

- Structure.
- Contract.
- Capabilities.
- Dependencies.
- Integrity.
- Security.
- Compatibility.

A report does not itself activate an entity.

A successful report may support the transition to `VALIDATED`, but activation additionally requires applicable approval and lifecycle preconditions.

A report for a different version cannot be used to validate or activate the target.

The implementation must define how report freshness is determined and must recheck relevant external dependencies before activation when their state may have changed.

## 11. Events and audit

Events are published through Transactional Outbox.

A committed operation remains committed if event delivery is temporarily unavailable. The event remains pending for later delivery.

Initial events include:

- Definition registration.
- Definition validation.
- Definition activation.
- Definition disablement.
- Definition deprecation.
- Corresponding implementation events.
- Successful agent resolution.

Events are immutable and carry identifiers, references, timestamps and safe metadata.

Consumers must be idempotent.

Event ordering is guaranteed only within the relevant aggregate where supported by the event infrastructure.

Events are informational. They do not grant authorization or cause the registry to execute an agent.

Prompts, credentials, secrets and sensitive artifact contents must never be included.

Structured logs correlate activity through `correlation_id`, `operation_id` and, where applicable, `resolution_id`.

Audit history is retained according to platform policy.

## 12. Diagnostics and recovery

Diagnostics are read-only.

They can detect:

- Missing or inconsistent references.
- Invalid fingerprints or artifact metadata.
- Incompatible or ineligible defaults.
- Incomplete or unknown operations.
- Dependency inconsistencies.
- Dependency cycles.
- Repository integrity problems.
- Outbox delivery problems.

Recovery is explicit, authorized, idempotent where possible and audited.

It reconciles `UNKNOWN` operations before a retry is considered.

Recovery must not:

- Silently activate entities.
- Modify immutable definition or implementation versions.
- Change implementation artifacts.
- Bypass validation or approval.
- Create agent instances.
- Cancel or alter existing agent executions.

Recovery resolves catalog operations and consistency problems. Runtime execution recovery remains the responsibility of AgentManager and the platform's execution and recovery components.

## 13. Security boundaries

AgentRegistry enforces scope constraints and delegates authorization decisions to the central AuthorizationService.

Catalog visibility never implies permission to:

- Register.
- Validate restricted metadata.
- Activate.
- Disable.
- Deprecate.
- Resolve.
- Change default associations.
- Inspect restricted catalog information.

Implementation integrity uses fingerprints and provenance. Signing may be required by deployment policy.

Untrusted implementation code is isolated by execution infrastructure. AgentRegistry itself does not execute code to validate it.

Safe errors must not expose secrets, credentials, internal stack traces or sensitive artifact content.

`retryable` is guidance only and does not authorize automatic retries.

`OPERATION_UNKNOWN` requires reconciliation.

## 14. Failure handling and resilience

- Critical catalog integrity failures block affected resolution operations.
- An unavailable artifact affects resolutions that depend on it; it does not justify selecting a replacement.
- Validator failure blocks activation and any operation requiring that validation.
- Repository failures block dependent operations without reporting false success.
- ContractRegistry or other required registry failures prevent the affected compatibility check from being reported as successful.
- Outbox failures retain pending events for retry.
- Recovery isolates the affected operation and preserves auditability.

The registry applies configured limits for:

- Payload size.
- Validation duration.
- Concurrent validations.
- Dependency depth.
- Pagination size.

Limits are supplied through ConfigurationManager.

A failure affecting one implementation should not unnecessarily make unrelated catalog entries unavailable.

## 15. Platform lifecycle and observability

At platform startup, AgentRegistry initializes its repositories and required catalog references.

It does not load or instantiate every registered agent.

During shutdown, it:

- Stops accepting new operations according to platform lifecycle policy.
- Allows in-flight operations to drain within configured limits.
- Preserves pending Outbox records.
- Retains enough operation information for controlled recovery.

Initial observability includes structured logs and local metrics for:

- Registration.
- Validation.
- Resolution latency.
- Resolution failures.
- Lifecycle transitions.
- Recovery.
- Outbox backlog.

A distributed telemetry stack is outside the initial scope.

## 16. Testing approach

AgentRegistry requires:

- Unit tests.
- Component tests.
- Integration tests.
- Contract tests.
- Concurrency tests.
- Security tests.
- Recovery and resilience tests.

Tests must verify both permitted behavior and prohibited behavior.

Particular attention must be given to:

- No implicit authorization.
- No implicit latest-version selection.
- No automatic implementation substitution.
- No execution or instantiation by AgentRegistry.
- No unauthorized persistent mutation.
- No mutation of an existing execution snapshot after lifecycle or default changes.
- No use of stale validation reports to activate an entity.
- No dependency validation being interpreted as execution permission.

Detailed test cases are defined in `agent-registry-test-strategy.md`.

## 17. Dependencies and dependency direction

Primary dependencies:

- AgentManager consumes AgentRegistry.
- AgentImplementationLoader consumes exact resolution references and verifies artifacts.
- AgentFactory is used by AgentManager to create runtime instances.
- ContractRegistry supplies contract definitions and compatibility metadata.
- ArtifactRepository stores implementation artifacts.
- ModelRegistry supplies model catalog information where required by dependency validation.
- The corresponding tool-owning component supplies tool catalog information.
- AuthorizationService evaluates permissions.
- ConfigurationManager supplies operational limits and policies.
- EventPublisher and Transactional Outbox publish registry events.
- Orchestrator coordinates platform workflows and authorization boundaries.
- PlatformLifecycleManager coordinates startup and shutdown.

AgentRegistry does not depend on AgentManager, AgentFactory or AgentRuntime.

ModelRegistry and ModelSelector do not directly depend on AgentRegistry.

ResourceManager is not part of catalog resolution.

## 18. MVP exclusions

The initial implementation excludes:

- Automatic discovery of implementations.
- Semantic or embedding-based selection.
- Automatic implementation substitution.
- Dynamic plugin loading as a registry feature.
- Distributed multi-region catalog.
- Automatic contract migration.
- Automatic activation based solely on registration or validation.
- Runtime instantiation or execution of agents by AgentRegistry.
- Automatic runtime recovery of agent executions.

These capabilities must not be partially introduced through undocumented fallback behavior.

## 19. Open implementation considerations

The implementation phase must settle:

- Concrete storage technology.
- Transaction boundaries.
- Serialization formats.
- Configured operational limits.
- Exact authorization policy vocabulary.
- Validation report freshness policy.
- Exact dependency version-constraint representation.
- Persistence and retention details for resolution records.
- The concrete handling of CUSTOM scope identity and isolation.

These choices must preserve the responsibilities and invariants defined in this document and remain compatible with the approved AgentManager architecture and public contracts.

## 20. Status and change control

This document is version `0.3` and is submitted for review.

It revises the previous draft while retaining its core architectural decisions.

It does not become an approved repository baseline until reviewed and accepted.

Changes that alter architectural responsibilities or introduce incompatible contracts must be documented and versioned.

Implementation details may be refined without changing the agreed responsibilities, dependency direction or invariants.