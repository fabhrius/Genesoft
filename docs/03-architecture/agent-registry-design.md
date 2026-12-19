# Agent Registry --- Architecture Design

**Project:** AI-Software-Development-Team\
**Document:** Agent Registry Architecture Design\
**Version:** 0.2\
**Status:** Draft for review\
**Date:** 2026-12-19

## 1. Purpose

This document defines the architectural responsibilities, boundaries,
components, data concepts, and operational behavior of the Agent
Registry.

The Agent Registry is the platform catalog and deterministic resolution
mechanism for agent definitions and implementations. It identifies a
compatible, exact implementation for a requested agent definition. It
does not instantiate agents, execute them, grant permissions, or
coordinate their runtime behavior.

## 2. Architectural position

The principal dependency direction is:

`AgentManager → AgentRegistry`

The AgentManager requests an `AgentResolution` and uses it to create an
immutable `AgentExecutionSnapshot`. The AgentImplementationLoader
subsequently obtains and verifies the referenced artifact, and the
AgentFactory creates the runtime instance under the AgentManager's
execution flow.

The Agent Registry does not call AgentManager, AgentFactory,
AgentRuntime, or the Orchestrator to perform execution.

### 2.1 Responsibilities

The Agent Registry is responsible for:

-   registering versioned agent definitions and implementations;
-   validating their structure, contracts, capabilities, dependencies,
    and integrity;
-   managing definition and implementation lifecycle states;
-   resolving a request to one exact compatible implementation;
-   maintaining explicit default-implementation associations;
-   exposing authorized, paginated catalog queries;
-   recording operations, validation reports, audit information, and
    domain events;
-   diagnosing catalog inconsistencies and supporting controlled
    recovery.

### 2.2 Explicit non-responsibilities

The Agent Registry does not:

-   create agent instances or execution snapshots;
-   load, execute, or interpret agent code or prompts;
-   choose tools or grant tool permissions;
-   authorize execution or infer permissions from catalog visibility;
-   execute business workflows or coordinate agents;
-   silently migrate contracts or transform incompatible artifacts;
-   select the newest implementation automatically;
-   perform semantic or embedding-based implementation selection;
-   automatically substitute an implementation after a resolution has
    been fixed.

The Orchestrator and central AuthorizationService remain responsible for
authorization and tool-access control. AgentRuntime is an execution
environment, not an authority source.

## 3. Core concepts

### 3.1 AgentDefinition

An `AgentDefinition` describes the functional and contractual
requirements of an agent independently of any concrete implementation.

It contains a versioned reference, identity, descriptive metadata,
lifecycle status, required capabilities, declared dependencies, contract
version, and audit metadata.

A definition does not contain implementation code, a concrete model
selection, implementation prompts, or an implicit default
implementation.

### 3.2 AgentImplementation

An `AgentImplementation` is a versioned, immutable implementation
artifact registered independently from a definition. It declares the
contract versions it supports, capabilities it provides, dependencies,
artifact reference, fingerprint, provenance, lifecycle status, and audit
metadata.

One implementation may be compatible with multiple definitions. A
changed implementation is registered as a new version; registered
versions are not edited in place.

Artifact bytes are managed through `ArtifactRepository`, not embedded in
the catalog record.

### 3.3 AgentResolution

An `AgentResolution` is an immutable record of one exact
definition/implementation pairing that passed the required compatibility
checks.

It records complete versioned references, the selected contract version,
verified capabilities and dependencies, fingerprint, scope, project
context, and resolution time.

A resolution:

-   identifies an exact pairing;
-   is not an authorization grant;
-   is not an agent instance;
-   does not guarantee that an artifact remains available;
-   does not change when a default association changes.

The loader must independently verify artifact availability and integrity
before use.

### 3.4 AgentExecutionSnapshot

The AgentManager creates an immutable `AgentExecutionSnapshot` from an
`AgentResolution`. It pins the exact artifact reference, fingerprint,
contract version, and concretely resolved dependencies for an execution.

The snapshot contains no credentials or permissions. No automatic
implementation substitution is permitted after snapshot creation.

## 4. Identity, versioning, and scopes

### 4.1 Scopes

The initial scopes are:

-   `PLATFORM`: platform-wide definitions;
-   `PROJECT`: definitions owned by a specific project;
-   `CUSTOM`: definitions managed under an explicitly configured custom
    isolation policy.

Definition identity is `scope + project_id + agent_id`.

For `PROJECT`, `project_id` is mandatory. For `PLATFORM`, it is null.
`CUSTOM` must have an explicit identity and isolation policy; it must
not be treated as equivalent to `PLATFORM`.

A single logical Agent Registry may store all scopes, but queries and
resolution must enforce scope boundaries. Visibility is not
authorization, and one project's records must never overwrite another
project's records or platform records.

### 4.2 Versioned references

`AgentDefinitionRef` contains `scope`, optional `project_id`,
`agent_id`, and `version`.

`AgentImplementationRef` contains `implementation_id` and `version`.
Implementation identity is independent from definition identity.

All persisted and returned resolutions use complete references. When a
caller supplies an exact version, the registry must honor it or return a
meaningful failure.

### 4.3 Immutability

Once registered, a definition or implementation version is immutable.
Any change that affects its meaning, compatibility, artifact,
dependencies, or behavior requires a new version.

Lifecycle state and default associations are managed separately from the
immutable version content.

## 5. Lifecycle model

Definition and implementation lifecycle states are independent.

`AgentDefinitionStatus`: - `DRAFT` - `VALIDATED` - `ACTIVE` -
`DISABLED` - `DEPRECATED`

`AgentImplementationStatus`: - `REGISTERED` - `VALIDATED` - `ACTIVE` -
`DISABLED` - `DEPRECATED`

Human approval is a separate workflow and is not represented as an
entity lifecycle status.

Registration does not activate an entity. Activation requires successful
validation of the exact version, applicable approval, and atomic
rechecking of preconditions.

Disabled or deprecated entities are not eligible for new resolutions.
Existing execution snapshots remain pinned and are not modified or
cancelled by the registry. Security revocation is communicated through
events; AgentManager and ExecutionController decide the impact under
platform policy.

Transitions are explicit, validated, audited, and concurrency-safe.
Invalid transitions return `INVALID_STATE_TRANSITION`.

## 6. Components

The public `AgentRegistry` facade coordinates focused internal services.
It should not become a large implementation class, nor should the design
create a class for every trivial operation.

### 6.1 Facade

`AgentRegistry` is the public entry point implementing `IAgentRegistry`.
It applies shared request validation and context handling, delegates to
internal services, and normalizes results and errors.

It does not expose repositories or internal service objects to callers.

### 6.2 Internal services

-   `RegistrationService`: registers immutable definition and
    implementation versions, checks duplicate identities/versions, and
    persists initial records.
-   `ResolutionService`: coordinates candidate discovery, validation,
    compatibility evaluation, default lookup, and deterministic
    resolution.
-   `LifecycleService`: validates and performs atomic lifecycle
    transitions.
-   `AgentRegistryRecoveryService`: reconciles incomplete or unknown
    operations through controlled, audited procedures.
-   `AgentRegistryDiagnosticService`: performs read-only integrity and
    consistency checks.
-   `DefaultImplementationService`: maintains explicit default
    associations and their transactional invariants.

### 6.3 Validators

-   `AgentDefinitionValidator`: validates definition structure, scope,
    contract references, required capabilities, dependencies, and
    metadata.
-   `AgentImplementationValidator`: validates implementation structure,
    supported contracts, provided capabilities, dependencies, artifact
    reference, fingerprint, provenance, and trust requirements.
-   `AgentCompatibilityValidator`: evaluates one exact
    definition/implementation pair using explicit contractual rules.

Validators do not mutate catalog entities, execute implementation code,
or grant permissions.

### 6.4 Persistence and integration ports

The registry depends on abstractions for:

-   definition and implementation repositories;
-   default-association repository;
-   operation and validation-report repositories;
-   `ContractRegistry`;
-   `ArtifactRepository` for artifact metadata and integrity checks;
-   `EventPublisher` backed by a Transactional Outbox;
-   central authorization and configuration services.

The ContractRegistry is the source of truth for contracts. The Agent
Registry validates references and compatibility but does not migrate
contracts.

## 7. Capabilities and dependencies

### 7.1 Capabilities

An `AgentCapability` has a `capability_id`, version, and optional
parameter dictionary.

Definitions declare required capabilities. Implementations declare
provided capabilities. Compatibility requires an explicit contract
match, including parameter constraints where applicable.

Embeddings and semantic similarity are not used to establish contractual
compatibility.

### 7.2 Dependencies

An `AgentDependency` declares a dependency identifier, type, version
constraint, required flag, and optional scope.

Initial dependency types are:

-   `AGENT`
-   `CONTRACT`
-   `MODEL`
-   `TOOL`

Dependencies are validated before activation and resolution.
Agent-to-agent dependency cycles must be detected. Contract, model, and
tool existence/compatibility checks are delegated to their respective
registries.

The registry records verified dependency information in the resolution.
Concrete execution-time dependency pinning is captured by the
AgentManager's execution snapshot.

## 8. Deterministic resolution

A resolution request identifies an agent and scope and may constrain
definition version, implementation identity, and implementation version.

The resolution algorithm is deterministic:

1.  validate request shape and scope/project constraints;
2.  locate the exact definition version, or the eligible definition
    under the defined request policy;
3.  verify that the definition is eligible for new resolution;
4.  if implementation constraints are supplied, restrict candidates to
    those exact constraints;
5.  otherwise, consult the explicit default association;
6.  reject candidates that are not ACTIVE or fail compatibility
    validation;
7.  return the sole eligible exact pairing;
8.  return `AMBIGUOUS_RESOLUTION` if more than one candidate remains and
    no explicit rule uniquely selects one;
9.  return a specific not-found or incompatibility error when no
    candidate qualifies.

The registry never chooses the latest version merely because it is
newest. A default is explicit, unique for the exact definition reference
and scope context, and transactionally maintained. A default change
affects future resolutions only.

The `AgentImplementationSelectionPolicy` is a pure selection policy: it
receives already identified candidates and constraints and returns an
exact reference or a selection error. It does not access repositories or
perform authorization.

## 9. Operations, idempotency, and concurrency

Mutating operations are tracked as `AgentRegistryOperation` records with
operation identity, type, target, initiating actor, correlation
identifier, status, and timestamps.

Operation states are:

-   `PENDING`
-   `IN_PROGRESS`
-   `COMPLETED`
-   `FAILED`
-   `UNKNOWN`

These states are separate from entity lifecycle states. `UNKNOWN` means
the final outcome cannot yet be established; it must be reconciled
before a retry can be considered safe.

`OperationContext` carries trusted actor identity, `correlation_id`,
optional operation identifier, and concurrency/idempotency information
required by the operation. It must not carry raw credentials or act as
an alternative authorization mechanism. The central authorization
service evaluates trusted identity and policy.

Concurrency controls include:

-   optimistic `registry_version` checks;
-   atomic lifecycle transitions;
-   transactional uniqueness for default associations;
-   coherent catalog reads during resolution;
-   revalidation of relevant preconditions before activation;
-   idempotency keys for operations where retry safety requires them.

Long-running validation should not hold a long database transaction. Its
result must be bound to the exact immutable target version and rechecked
before activation.

## 10. Validation reports

An `AgentRegistryValidationReport` is immutable and bound to one exact
target reference. It records whether validation passed, individual
checks, validation time, validator version, and correlation identifier.

Check categories include structure, contract, capabilities,
dependencies, integrity, security, and compatibility.

A report does not activate an entity. Activation requires a successful,
sufficiently current report for the exact version and the applicable
approval workflow.

## 11. Events and audit

Events are published through a Transactional Outbox. A committed
operation remains committed if event delivery is temporarily
unavailable; the event remains pending for later delivery.

Events include registration, validation, activation, disablement,
deprecation, and successful resolution. Events are immutable and carry
identifiers, references, timestamps, and safe metadata.

Consumers must be idempotent. Event ordering is guaranteed only within
the relevant aggregate where supported by the event infrastructure.

Events are informational. They do not grant authorization or cause the
registry to execute an agent. Prompts, credentials, secrets, and
sensitive artifact contents must never be included.

Structured logs correlate activity through `correlation_id`,
`operation_id`, and, where applicable, `resolution_id`. Audit history is
retained according to platform policy.

## 12. Diagnostics and recovery

Diagnostics are read-only. They can detect:

-   missing or inconsistent references;
-   invalid fingerprints or artifact metadata;
-   incompatible or ineligible defaults;
-   incomplete or unknown operations;
-   dependency inconsistencies;
-   repository or Outbox delivery problems.

Recovery is explicit, authorized, idempotent where possible, and
audited. It reconciles `UNKNOWN` operations before retrying. It must not
silently activate entities, modify immutable versions, change artifacts,
or bypass validation and approval.

## 13. Security boundaries

The registry enforces scope constraints and delegates authorization to
the central AuthorizationService. Catalog visibility never implies
permission to register, activate, disable, deprecate, resolve, or
inspect restricted metadata.

Implementation integrity uses fingerprints and provenance; signing may
be required by deployment policy. Untrusted implementation code is
isolated by the execution infrastructure. The registry itself does not
execute code to validate it.

Safe errors must not expose secrets, credentials, internal stack traces,
or sensitive artifact content. `retryable` is guidance only and does not
authorize automatic retries. `OPERATION_UNKNOWN` requires
reconciliation.

## 14. Failure handling and resilience

-   Critical catalog integrity failures block affected resolution
    operations.
-   An unavailable artifact affects resolutions that depend on it; it
    does not justify selecting a replacement.
-   Validator failure blocks activation and any operation requiring that
    validation.
-   Repository failures block dependent operations without reporting
    false success.
-   Outbox failures retain pending events for retry.
-   Recovery must isolate the affected operation and preserve
    auditability.

The registry should apply configured limits for payload size, validation
duration, concurrent validations, dependency depth, and pagination.
Limits are supplied through ConfigurationManager.

## 15. Platform lifecycle and observability

At platform startup, the registry initializes its repositories and
required catalog references. It does not load or instantiate every
registered agent.

During shutdown, it stops accepting new operations, allows in-flight
work to drain within configured limits, and preserves pending Outbox
records.

Initial observability includes structured logs and local metrics for
registration, validation, resolution latency, errors, recovery, and
Outbox backlog. A distributed telemetry stack is outside the initial
scope.

## 16. Testing approach

The component requires unit, integration, contract, concurrency,
security, and recovery/resilience tests. Tests must verify both positive
behavior and forbidden behavior, particularly:

-   no implicit authorization;
-   no latest-version selection;
-   no automatic substitution;
-   no execution or instantiation by AgentRegistry;
-   no mutation after unauthorized operations;
-   no mutation of an existing execution snapshot after lifecycle or
    default changes.

Detailed cases are defined in `agent-registry-test-strategy.md`.

## 17. Dependencies and dependency direction

Primary dependencies:

-   AgentManager consumes AgentRegistry.
-   AgentImplementationLoader consumes exact resolution references and
    verifies artifacts.
-   ContractRegistry supplies contract definitions.
-   ArtifactRepository stores implementation artifacts.
-   AuthorizationService evaluates permissions.
-   ConfigurationManager supplies operational limits and policies.
-   EventPublisher/Transactional Outbox publishes registry events.
-   Orchestrator coordinates platform workflows and authorization
    boundaries.
-   PlatformLifecycleManager coordinates startup and shutdown.

ModelRegistry and ModelSelector do not directly depend on AgentRegistry.
ResourceManager is not part of catalog resolution.

## 18. MVP exclusions

The initial implementation excludes:

-   automatic discovery of implementations;
-   semantic/embedding-based selection;
-   automatic implementation substitution;
-   dynamic plugin loading as a registry feature;
-   distributed multi-region catalog;
-   automatic contract migration;
-   automatic activation based solely on registration or validation.

## 19. Open implementation considerations

The implementation phase must settle concrete storage technology,
transaction boundaries, serialization formats, configured limits, and
the exact authorization policy vocabulary. These choices must preserve
the responsibilities and invariants defined here.
