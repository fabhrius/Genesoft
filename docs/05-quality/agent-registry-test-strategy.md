# Agent Registry --- Test Strategy

**Project:** AI-Software-Development-Team\
**Document:** Agent Registry Test Strategy\
**Version:** 0.1\
**Status:** Draft for review\
**Date:** 2026-12-19

## 1. Purpose

This document defines the quality strategy and test coverage required
for the Agent Registry. It translates the architecture and interface
contracts into verifiable behaviors, including positive paths, failure
paths, security boundaries, concurrency guarantees, and prohibited
behavior.

The objective is not merely to prove that the registry can find an
implementation. Tests must prove that it selects only an explicitly
eligible, compatible, exact implementation and never takes
responsibilities belonging to AgentManager, the loader, the
Orchestrator, or the authorization layer.

## 2. Scope

In scope:

-   definition and implementation registration;
-   immutable versioned references;
-   scope isolation;
-   validation and compatibility;
-   lifecycle transitions;
-   deterministic resolution and default associations;
-   query filtering and pagination;
-   operation tracking, idempotency, and concurrency;
-   events and Transactional Outbox;
-   diagnostics and controlled recovery;
-   authorization boundaries and safe errors;
-   startup/shutdown and resilience behavior.

Out of scope:

-   testing agent execution internals;
-   testing AgentFactory or AgentRuntime behavior beyond boundary
    contracts;
-   testing AgentManager's snapshot creation in depth (covered by its
    own test strategy);
-   model selection internals;
-   tool execution and business workflows;
-   dynamic plugin discovery, semantic selection, or distributed catalog
    behavior excluded from MVP.

## 3. Test principles

1.  Test public contracts through the `IAgentRegistry` facade.
2.  Test internal services and validators independently with controlled
    ports/fakes.
3.  Use integration tests against the actual persistence and Outbox
    implementation.
4.  Verify both what the registry does and what it must never do.
5.  Use exact version references in fixtures and assertions.
6.  Avoid tests that depend on unordered database results or wall-clock
    timing.
7.  Verify safe errors and structured correlation data without asserting
    secrets or internal stack traces.
8.  Test failure recovery without assuming that an ambiguous outcome is
    safe to retry.
9.  Keep AgentRegistry tests separate from AgentManager, AgentFactory,
    and runtime implementation tests.

## 4. Test levels

### 4.1 Unit tests

Test value objects, request validation, state-transition rules,
selection policy, validators, error mapping, and result invariants in
isolation.

### 4.2 Component tests

Test the facade and internal services with repository, authorization,
contract, artifact, and event fakes. Verify orchestration and
delegation.

### 4.3 Integration tests

Test real persistence, unique constraints, transaction boundaries,
Outbox writes, pagination, and restart/recovery behavior.

### 4.4 Contract tests

Verify that the public facade and its ports satisfy the interface
specification and that AgentManager/AgentImplementationLoader consumers
receive exact, stable references.

### 4.5 Concurrency tests

Run conflicting lifecycle, default, registration, and resolution
operations concurrently. Assert atomicity and deterministic outcomes
rather than relying on execution order.

### 4.6 Security tests

Verify scope isolation, authorization enforcement, information
minimization, and absence of implicit permissions.

### 4.7 Resilience tests

Inject repository, validator, artifact metadata, and Outbox failures.
Verify that the registry does not report false success or perform silent
substitution.

## 5. Test fixtures

Use a small canonical fixture set:

-   PLATFORM definition `orders-assistant` version `1.0`;
-   PROJECT definition `orders-assistant` version `1.0` in project
    `project-A`;
-   a second PROJECT definition with the same `agent_id` in `project-B`;
-   two implementations with distinct IDs and versions;
-   one compatible implementation and one implementation with a contract
    or capability mismatch;
-   one explicitly configured default;
-   definitions/implementations in each lifecycle state;
-   dependencies covering AGENT, CONTRACT, MODEL, and TOOL;
-   a cyclic pair of AGENT dependencies;
-   valid and invalid artifact fingerprints/provenance;
-   actors with allowed and denied permissions.

Fixtures must make it possible to distinguish scope, project, definition
version, implementation identity, and implementation version.

## 6. Model and request validation tests

Verify:

-   mandatory identifiers and versions cannot be empty;
-   `PROJECT` requires `project_id`;
-   `PLATFORM` rejects a non-null `project_id`;
-   `CUSTOM` rejects missing or invalid custom isolation context;
-   implementation and definition references preserve exact versions;
-   invalid version constraints are rejected;
-   metadata cannot replace required typed fields;
-   invalid pagination limits and negative offsets are rejected;
-   unsupported sort fields and directions are rejected;
-   `AgentRegistryResult` never contains both data and error;
-   successful results contain data where required;
-   failed results contain a safe error.

## 7. Registration tests

### 7.1 Definition registration

-   A structurally valid definition can be registered.
-   A duplicate exact definition reference is rejected.
-   The same `agent_id` can exist in separate project scopes without
    collision.
-   A project definition cannot overwrite a platform definition.
-   Registration does not activate the definition.
-   A registered version cannot be edited in place.
-   Invalid contract references, required capabilities, or dependency
    declarations are rejected or recorded as validation failures
    according to the operation contract.
-   The operation record and audit metadata identify the actor and
    correlation ID.

### 7.2 Implementation registration

-   A valid implementation reference and artifact metadata can be
    registered.
-   Duplicate exact implementation versions are rejected.
-   An implementation may be associated as a candidate for more than one
    definition if independently compatible.
-   Unsupported contract versions and malformed capability declarations
    fail validation.
-   Fingerprint and provenance are required and checked.
-   Registration does not activate the implementation.
-   Artifact content is not copied into public catalog query results.
-   A changed artifact requires a new immutable implementation version.

## 8. Validation and compatibility tests

### 8.1 Definition validator

Cover structure, scope, contract existence, contract version, required
capability shape, dependency declarations, metadata constraints, and
dependency cycles.

### 8.2 Implementation validator

Cover structure, supported contract versions, provided capabilities,
dependency declarations, artifact reference, fingerprint, provenance,
and configured security/trust checks.

The validator must not execute implementation code, instantiate an
agent, or load prompts into a runtime.

### 8.3 Compatibility validator

Verify:

-   exact contract version compatibility;
-   required capabilities are provided;
-   capability versions and parameters satisfy explicit constraints;
-   dependency constraints are compatible;
-   scope/project restrictions are respected;
-   one exact pair is evaluated at a time;
-   embeddings or semantic similarity are never used as proof of
    compatibility;
-   compatibility does not grant execution or tool permissions.

A mismatch must produce a safe validation report and a public
`INCOMPATIBLE_IMPLEMENTATION` or `VALIDATION_FAILED` result as
appropriate.

## 9. Lifecycle tests

For both definitions and implementations, verify all permitted
transitions and reject all forbidden transitions.

Required assertions:

-   registration is not activation;
-   activation requires a successful report bound to the exact version;
-   activation checks applicable human approval independently of
    lifecycle status;
-   stale or mismatched validation reports cannot authorize activation;
-   concurrent activation/disable operations cannot both commit
    incompatible final states;
-   disable and deprecate prevent new resolutions;
-   reactivation, if allowed by policy, requires fresh validation and
    approval;
-   invalid transitions return `INVALID_STATE_TRANSITION`;
-   lifecycle changes do not rewrite immutable version content;
-   lifecycle changes do not cancel or mutate existing execution
    snapshots;
-   security revocation events are emitted, but the registry does not
    decide runtime cancellation.

## 10. Resolution tests

### 10.1 Exact resolution

-   A request with exact definition and implementation constraints
    returns those exact references if eligible and compatible.
-   An exact but inactive implementation is rejected.
-   An exact incompatible implementation is rejected.
-   A missing exact definition or implementation returns the
    corresponding not-found error.
-   Returned resolution includes exact versions, contract version,
    verified capabilities/dependencies, fingerprint, and resolution
    timestamp.
-   Repeating the same request against unchanged catalog state yields
    the same exact pairing.

### 10.2 Default resolution

-   If no implementation is specified, the configured default is
    considered.
-   A default must reference an ACTIVE and compatible implementation.
-   A disabled, deprecated, missing, or incompatible default is not
    silently replaced.
-   Removing or invalidating a default produces a defined error or
    requires an explicit repair action.
-   A default change affects only future resolutions.
-   Previously created `AgentResolution` records remain unchanged.

### 10.3 Ambiguity and no-latest rule

-   Multiple eligible implementations without an explicit default or
    exact implementation constraint return `AMBIGUOUS_RESOLUTION`.
-   The newest version is not selected implicitly.
-   Lexical ordering, insertion order, database order, or timestamps do
    not break ambiguity.
-   An explicit default uniquely selects the configured implementation.
-   An exact implementation constraint overrides candidate ambiguity
    only when all other constraints pass.

### 10.4 Scope isolation

-   A PROJECT request resolves only within the requested project.
-   A project cannot resolve or overwrite another project's private
    definition through an ordinary project-scoped request.
-   PLATFORM and PROJECT definitions with the same agent ID remain
    distinct.
-   CUSTOM resolution applies the configured isolation policy.
-   Catalog visibility does not bypass authorization.

## 11. Default association tests

-   Only one default exists for an exact definition reference.
-   Setting a default requires an ACTIVE, compatible implementation.
-   Setting a default is transactional and auditable.
-   Concurrent attempts to set different defaults cannot leave two
    active defaults.
-   A stale `registry_version` is rejected with `CONCURRENCY_CONFLICT`.
-   Removing a default is explicit and auditable.
-   Disabling/deprecating a default implementation cannot silently
    select another implementation.
-   Default changes do not mutate existing resolutions or execution
    snapshots.

## 12. Query and pagination tests

Verify:

-   definition queries filter by scope, project, agent ID, and status;
-   project filters are valid only with PROJECT scope;
-   implementation queries filter by identity, status, and compatible
    definition;
-   compatibility filters use the compatibility validator;
-   page boundaries, total counts, and `has_next` are correct;
-   maximum page size is enforced;
-   ordering is stable across pages;
-   unauthorized records are not exposed through counts, filters, or
    result items;
-   implementation queries do not return executable code, secrets, or
    raw artifact bytes.

## 13. Operation tracking, idempotency, and concurrency

Test operation states `PENDING`, `IN_PROGRESS`, `COMPLETED`, `FAILED`,
and `UNKNOWN`.

Verify:

-   operation records are created for auditable mutations;
-   successful operations have consistent completion metadata;
-   repeated requests with the same idempotency key follow the defined
    idempotency contract;
-   a request with a stale expected registry version fails without
    partial mutation;
-   `UNKNOWN` operations are reconciled before a retry;
-   retryable error metadata does not trigger an automatic retry by the
    registry;
-   concurrent duplicate registrations preserve uniqueness;
-   resolution observes a coherent catalog state;
-   long validation does not hold a long-lived transaction;
-   activation rechecks validation and state preconditions before
    commit.

## 14. Authorization and security tests

For each mutating operation, test both an authorized actor and an
unauthorized actor.

Critical negative assertions:

-   unauthorized registration does not create a record;
-   unauthorized activation/disable/deprecate does not change lifecycle
    state;
-   unauthorized default changes do not modify associations;
-   unauthorized resolution does not disclose restricted catalog
    metadata;
-   unauthorized query does not expose restricted records or counts;
-   caller-supplied `actor_id` cannot impersonate a privileged actor;
-   `OperationContext` never carries raw credentials;
-   errors do not reveal secrets, stack traces, internal paths, or
    artifact contents;
-   metadata cannot smuggle permissions or override typed security
    policy;
-   registry visibility is never treated as execution authorization.

Test fingerprint mismatch, missing provenance, untrusted artifact
metadata, and security policy rejection. Confirm that registry
validation does not execute untrusted code.

## 15. Events and Transactional Outbox tests

Verify:

-   successful state changes and their Outbox event records commit
    atomically;
-   an event publication outage does not erase a committed operation;
-   pending Outbox records are delivered after recovery;
-   consumers can process duplicate delivery idempotently;
-   event IDs and correlation IDs are stable;
-   event payloads contain the required references and omit
    secrets/prompts/credentials;
-   events are informational and do not grant authorization;
-   aggregate ordering guarantees are respected where supported;
-   a failed database transaction does not publish a success event.

## 16. Diagnostics and recovery tests

Diagnostics must be read-only. Verify detection of:

-   missing definition/implementation references;
-   incompatible or inactive defaults;
-   fingerprint mismatch;
-   dependency inconsistency or cycles;
-   incomplete operations;
-   Outbox backlog or delivery failure;
-   repository integrity problems.

Recovery tests:

-   `UNKNOWN` operations are reconciled against persisted state and
    external side effects;
-   unresolved outcomes remain UNKNOWN and are not blindly retried;
-   recovery is authorized and audited;
-   repeated recovery is idempotent where possible;
-   recovery cannot activate an entity without validation and approval;
-   recovery cannot alter immutable definition/implementation versions
    or artifact contents;
-   recovery cannot create an execution instance or cancel an existing
    execution.

## 17. Integration and consumer contract tests

Verify that:

-   AgentManager can consume an `AgentResolution` using exact
    references;
-   AgentManager, not AgentRegistry, creates `AgentExecutionSnapshot`;
-   AgentImplementationLoader verifies the referenced artifact and
    fingerprint;
-   missing artifacts cause a clear loader failure and do not trigger
    substitution;
-   the Orchestrator/AuthorizationService remain the authority for tool
    access;
-   registry events can be consumed without granting permissions;
-   ContractRegistry remains the source of truth for contract metadata.

These tests verify integration boundaries only; they do not duplicate
the AgentManager or AgentFactory test suites.

## 18. Failure injection and resilience

Inject failures in:

-   definition and implementation repositories;
-   default repository;
-   operation and validation-report persistence;
-   ContractRegistry;
-   ArtifactRepository metadata lookup;
-   validators;
-   Outbox persistence and publisher;
-   configuration access.

Verify that the registry returns a safe failure, does not report success
before durable commit, does not select a substitute, and preserves
enough operation/correlation information for diagnosis.

A critical catalog integrity failure blocks affected resolutions. A
failure isolated to one artifact does not require the entire catalog to
become unavailable.

## 19. Startup and shutdown tests

Startup:

-   repositories and required catalog references initialize;
-   corrupt critical catalog state is detected;
-   agents are not all loaded or instantiated at startup.

Shutdown:

-   new operations are rejected or drained according to lifecycle
    policy;
-   in-flight operations reach a controlled boundary;
-   pending Outbox records remain durable;
-   shutdown does not mutate immutable catalog records.

## 20. Non-functional tests

Measure and establish baselines for:

-   registration latency;
-   validation latency by validation category;
-   resolution latency;
-   query latency and pagination at configured maximums;
-   concurrent validation throughput;
-   Outbox backlog recovery;
-   memory use under large catalog reads.

Performance thresholds are configuration/deployment decisions and should
be recorded separately from correctness assertions. Load tests must
preserve scope and authorization checks.

## 21. Acceptance criteria

The Agent Registry is acceptable for MVP when:

1.  all public interface contracts are covered by automated tests;
2.  registration, validation, lifecycle, defaults, and resolution pass
    unit and integration tests;
3.  exact resolution is deterministic and never selects latest
    implicitly;
4.  ambiguity is surfaced rather than hidden;
5.  scope isolation and central authorization are enforced;
6.  unauthorized operations produce no persistent mutation;
7.  default uniqueness and lifecycle transitions are concurrency-safe;
8.  Outbox behavior is durable and consumers are idempotent;
9.  UNKNOWN operations require reconciliation;
10. existing execution snapshots are unaffected by registry changes;
11. no registry code path instantiates or executes agents;
12. no automatic implementation substitution occurs;
13. safe errors and structured correlation data are verified;
14. diagnostics are read-only and recovery is controlled and audited.

## 22. Traceability matrix

  Architecture/interface requirement   Primary test sections
  ------------------------------------ -----------------------
  Immutable versioned records          7, 9
  Scope identity and isolation         6, 10.4, 14
  Capability/contract compatibility    8
  Lifecycle and approval separation    9
  Deterministic resolution             10
  Explicit defaults                    11
  Queries and pagination               12
  Operation tracking and concurrency   13
  Central authorization                14
  Transactional Outbox and events      15
  Diagnostics and recovery             16
  AgentManager/Loader boundaries       17
  Failure isolation                    18
  Platform lifecycle                   19
  Performance and capacity             20

## 23. MVP exclusions

The following do not block MVP acceptance because they are explicitly
excluded from the initial scope:

-   automatic implementation discovery;
-   semantic or embedding-based selection;
-   automatic substitution;
-   dynamic plugin discovery/loading;
-   distributed multi-region registry;
-   automatic contract migration.

They must not be partially introduced through undocumented fallback
behavior.
