# Agent Registry — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** Agent Registry Test Strategy  
**Version:** 0.2  
**Status:** Aprobado  
**Date:** 2026-12-20

## 1. Purpose

This document defines the testing strategy and quality requirements for the AgentRegistry component.

It translates the responsibilities, architectural invariants and public contracts established in:

- `docs/03-architecture/agent-registry-design.md`
- `docs/04-specifications/agent-registry-interface.md`

into verifiable test cases.

The strategy must demonstrate that AgentRegistry:

- Registers immutable, versioned agent definitions and implementations.
- Validates definitions, implementations and their compatibility.
- Enforces lifecycle rules independently of versioned content.
- Resolves exact compatible definition/implementation pairs deterministically.
- Uses explicit default implementation associations.
- Enforces scope isolation and central authorization boundaries.
- Preserves operation integrity, concurrency guarantees and event consistency.
- Never assumes responsibilities belonging to AgentManager, AgentImplementationLoader, Orchestrator or other platform components.

The objective is not merely to prove that an agent implementation can be found. Tests must prove that only an eligible, explicitly selected and compatible implementation can be resolved.

## 2. Scope

### 2.1 In scope

The test strategy covers:

- Domain models and immutable references.
- Definition registration.
- Implementation registration.
- Version uniqueness and immutability.
- Scope identity and isolation.
- Request and context validation.
- Definition validation.
- Implementation validation.
- Compatibility validation.
- Dependency validation.
- Lifecycle transitions.
- Human approval requirements.
- Deterministic resolution.
- Explicit default associations.
- Definition and implementation queries.
- Pagination and filtering.
- Operation tracking and idempotency.
- Optimistic concurrency.
- Authorization boundaries.
- Domain events and Transactional Outbox.
- Diagnostics and recovery.
- Integration contracts with platform dependencies and consumers.
- Failure isolation and resilience.
- Startup and shutdown behavior.
- Performance and capacity.

### 2.2 Out of scope

The following are not responsibilities of AgentRegistry and must not be tested as AgentRegistry behavior:

- Agent instantiation.
- Agent execution.
- AgentRuntime behavior.
- AgentFactory behavior.
- AgentExecutionSnapshot creation or management.
- Execution scheduling and resource reservation.
- LLM communication and model selection internals.
- Tool execution.
- Project lifecycle management.
- Workflow progression.
- Human authentication.
- Central authorization policy implementation.
- Artifact storage and content management.
- Dynamic plugin discovery and loading.
- Distributed multi-region catalog management.

Integration tests may verify the boundaries between these components, but must not duplicate their internal test suites.

## 3. Testing principles

1. Public behavior must be tested through the `IAgentRegistry` facade.
2. Internal services and validators must also have focused unit tests.
3. Tests must use exact versioned references.
4. Tests must distinguish immutable content from mutable lifecycle metadata.
5. Scope and project identity must be explicit in fixtures and assertions.
6. Tests must not depend on database insertion order or implicit version ordering.
7. Every negative test must verify that unauthorized or invalid operations produce no unintended persistent mutation.
8. Tests must distinguish confirmed failure from unknown operation outcome.
9. Tests must not assume that a technical timeout proves an operation was not committed.
10. Integration tests must use the actual persistence and Transactional Outbox implementations.
11. Concurrency tests must assert invariants rather than rely on a particular execution order.
12. External dependencies must be controlled through explicit fakes or integration environments.
13. Tests must not require real LLM calls or execute untrusted agent implementation code.
14. All failures must be observable through safe errors and correlation information.
15. Existing execution snapshots must remain unaffected by subsequent catalog changes.

## 4. Test levels

### 4.1 Unit tests

Unit tests cover:

- Value objects and reference validation.
- Request validation.
- Result invariants.
- Scope rules.
- Lifecycle transition policies.
- Definition and implementation validators.
- Compatibility validation.
- Dependency validation.
- Selection policy.
- Error mapping.
- Idempotency fingerprint logic.
- Query filtering and sorting rules.
- Event payload construction.

These tests must not require a database or external service.

### 4.2 Component tests

Component tests exercise the public facade and internal services using controlled dependency implementations.

They verify:

- Service coordination.
- Repository interactions.
- Validation delegation.
- Authorization delegation.
- Approval verification delegation.
- Default association management.
- Resolution behavior.
- Operation tracking.
- Event creation and publication requests.

### 4.3 Integration tests

Integration tests use the real persistence implementation and Outbox infrastructure.

They cover:

- Database constraints.
- Atomic transactions.
- Unique version references.
- Default association uniqueness.
- Optimistic concurrency.
- Durable operation records.
- Validation report persistence.
- Event persistence.
- Transaction rollback.
- Restart and recovery.

### 4.4 Contract tests

Contract tests verify:

- Public facade conformance to `IAgentRegistry`.
- Internal port conformance to their specifications.
- Exact reference preservation.
- Result and error semantics.
- Compatibility with AgentManager's consumption of `AgentResolution`.
- Compatibility with AgentImplementationLoader's artifact verification boundary.

### 4.5 Concurrency tests

Concurrency tests cover conflicting operations involving:

- Duplicate registration.
- Lifecycle transitions.
- Default association changes.
- Validation and activation.
- Resolution concurrent with catalog updates.
- Operation retries.
- Pagination over concurrently changing catalog data.

Tests must verify atomicity, isolation and coherent results.

### 4.6 Security tests

Security tests verify:

- Scope isolation.
- Authorization enforcement.
- Trusted identity propagation.
- Information minimization.
- Protection against privilege escalation.
- Absence of implicit execution permissions.
- Absence of unauthorized catalog disclosure.

### 4.7 Resilience tests

Resilience tests inject dependency failures and interrupted operations.

They verify that AgentRegistry does not report false success, silently substitute implementations or repeat uncertain operations without reconciliation.

## 5. Canonical test fixtures

The test suite must maintain a small but representative canonical catalog.

### 5.1 Definitions

Include:

- PLATFORM definition `orders-assistant`, version `1.0`.
- PLATFORM definition `orders-assistant`, version `2.0`.
- PROJECT definition `orders-assistant`, version `1.0`, belonging to `project-A`.
- PROJECT definition `orders-assistant`, version `1.0`, belonging to `project-B`.
- Another project definition with a different `agent_id`.
- Definitions with different contract versions.
- Definitions with compatible and incompatible capability requirements.
- Definitions containing valid and invalid dependencies.

### 5.2 Implementations

Include:

- Implementation `orders-impl-a`, version `1.0`.
- Implementation `orders-impl-a`, version `2.0`.
- Implementation `orders-impl-b`, version `1.0`.
- An implementation compatible with one definition but incompatible with another.
- An implementation supporting multiple contract versions.
- An implementation with missing capabilities.
- An implementation with invalid dependency declarations.
- An implementation with invalid artifact metadata or fingerprint.

### 5.3 Lifecycle states

Create records covering every defined lifecycle status:

Definitions:

- DRAFT
- VALIDATED
- ACTIVE
- DISABLED
- DEPRECATED

Implementations:

- REGISTERED
- VALIDATED
- ACTIVE
- DISABLED
- DEPRECATED

### 5.4 Dependencies

Include dependency fixtures for:

- AGENT
- CONTRACT
- MODEL
- TOOL

Include valid dependencies, missing references, incompatible version constraints and cyclic AGENT dependencies.

### 5.5 Authorization and approval

Include:

- Authorized actors.
- Unauthorized actors.
- Actors with different operation permissions.
- Definitions requiring human approval before activation.
- Definitions for which the applicable policy does not require human approval.
- Valid and invalid approval references.
- Stale and mismatched approval decisions.

### 5.6 Scope fixtures

Include PLATFORM and PROJECT records with identical agent IDs but different identities.

CUSTOM fixtures must use a test implementation of the configured identity and isolation policy. Tests must not assume an identity field or reference structure that is not defined by the approved interface.

## 6. Domain models and request validation

### 6.1 Versioned references

Verify that:

- `AgentDefinitionRef` requires a valid scope, agent ID and version.
- `PROJECT` requires a non-empty project ID.
- `PLATFORM` requires `project_id` to be null.
- `CUSTOM` is validated against the configured identity and isolation policy.
- `AgentImplementationRef` requires a non-empty implementation ID and version.
- References identify exact versions.
- A reference cannot be silently rewritten to another version.
- Invalid or empty identifiers are rejected.
- Version constraint syntax is validated by the corresponding platform contract.

### 6.2 Immutable models

Verify that:

- `AgentDefinition` is immutable after construction.
- `AgentImplementation` is immutable after construction.
- `AgentResolution` is immutable.
- `AgentRegistryValidationReport` is immutable.
- `AgentDefaultImplementation` is an immutable result representation.
- Collections exposed by immutable models cannot be modified through mutable aliases.
- Lifecycle changes do not modify definition or implementation content.

### 6.3 Request validation

Test:

- Missing mandatory fields.
- Invalid scope/project combinations.
- Invalid version constraints.
- Invalid implementation constraints.
- Invalid pagination parameters.
- Unsupported sort fields.
- Unsupported sort directions.
- Invalid operation contexts.
- Empty correlation identifiers.
- Invalid idempotency keys.
- Invalid expected registry versions.

### 6.4 Result invariants

Verify:

- A result cannot contain both data and error.
- Successful results contain the required data.
- Failed results contain a valid platform error.
- Error codes are stable and mapped correctly.
- Error details do not expose internal exceptions or sensitive information.

## 7. Registration tests

### 7.1 Definition registration

Verify that:

1. A structurally valid definition can be registered.
2. Registration creates the exact requested version.
3. Registration creates the initial DRAFT lifecycle state.
4. A duplicate exact definition reference is rejected.
5. Different versions of the same logical definition can coexist.
6. The same `agent_id` can exist in different project scopes.
7. A project definition cannot overwrite a platform definition.
8. One project's definition cannot overwrite another project's definition.
9. Registration does not activate a definition.
10. A registered definition cannot be edited in place.
11. A changed definition requires a new version.
12. Invalid contract references are detected.
13. Invalid capability declarations are rejected or recorded as validation failures according to the operation contract.
14. Invalid dependency declarations are handled consistently.
15. The initiating actor and correlation ID are preserved in operation metadata.

### 7.2 Implementation registration

Verify that:

1. A valid implementation can be registered.
2. The exact implementation ID and version are preserved.
3. Duplicate exact implementation versions are rejected.
4. Different versions of the same implementation ID can coexist.
5. An implementation may be associated with multiple definitions when independently compatible.
6. Unsupported contract versions are detected.
7. Malformed capability declarations are rejected.
8. Invalid dependencies are detected.
9. Artifact references are validated.
10. Fingerprint and provenance requirements are checked.
11. Registration does not activate an implementation.
12. Artifact bytes and executable content are not returned as ordinary catalog metadata.
13. A changed artifact requires a new immutable implementation version.
14. Registration never executes or instantiates implementation code.

### 7.3 Registration failure atomicity

Inject failures during:

- Identity validation.
- Repository insertion.
- Version uniqueness checks.
- Operation persistence.
- Audit metadata persistence.
- Outbox event persistence.

Verify that:

- No partial catalog record is left behind when the transaction fails.
- A failed registration does not produce a success event.
- Operation outcomes reflect the actual persistence state.
- A duplicate request cannot create multiple logical versions.

## 8. Validation and compatibility tests

### 8.1 Definition validation

Verify checks for:

- Required structure.
- Identifier and version validity.
- Scope and project constraints.
- Contract existence.
- Contract version validity.
- Required capability declarations.
- Capability version constraints.
- Dependency declarations.
- Metadata constraints.
- Dependency cycles.
- Configured security restrictions.

### 8.2 Implementation validation

Verify checks for:

- Implementation structure.
- Supported contract versions.
- Provided capabilities.
- Capability versions and parameters.
- Dependency declarations.
- Artifact reference validity.
- Artifact fingerprint.
- Artifact provenance.
- Configured security and trust requirements.

The validator must not:

- Execute implementation code.
- Instantiate an agent.
- Create an AgentRuntime.
- Load an implementation into an execution environment.
- Request execution permissions.

### 8.3 Compatibility validation

Verify:

1. Exact contract version compatibility.
2. Required capabilities are provided.
3. Capability versions satisfy explicit constraints.
4. Capability parameters satisfy declared requirements.
5. Dependency constraints are compatible.
6. Scope and project restrictions are respected.
7. Compatibility is evaluated for exact definition/implementation versions.
8. A compatibility result cannot be reused for a different version pair.
9. Semantic similarity or embeddings are never treated as proof of compatibility.
10. Compatibility does not grant execution or tool permissions.

### 8.4 Validation report behavior

Verify that:

- Each report identifies one exact target reference.
- Each report contains a validation ID.
- Each report contains individual validation checks.
- Each report records the validator version.
- Each report preserves its correlation ID.
- A report cannot be modified after creation.
- A report for one version cannot validate another version.
- Failed validation does not make the target eligible for activation.
- Successful validation can support the transition to VALIDATED.
- Validation does not imply human approval.
- Validation does not imply activation.
- A stale report cannot authorize activation.
- Changes in relevant external dependencies are rechecked before activation where required.

### 8.5 Validation execution failures

Inject:

- ContractRegistry unavailable.
- ArtifactRepository unavailable.
- Invalid artifact metadata.
- Validator exception.
- Dependency lookup timeout.
- Configuration unavailable.

Verify that the result is a safe failure and that no false successful validation report is persisted.

Long-running validation must not hold a database transaction open for its entire duration.

## 9. Lifecycle tests

Definition and implementation lifecycles must be tested independently.

### 9.1 Initial states

Verify:

- Definition registration creates DRAFT.
- Implementation registration creates REGISTERED.
- Registration cannot create an ACTIVE record through ordinary registration.
- Lifecycle metadata remains separate from immutable version content.

### 9.2 Validation transitions

Verify:

- Successful definition validation can produce VALIDATED.
- Successful implementation validation can produce VALIDATED.
- Failed validation cannot produce VALIDATED.
- Validation of a different version cannot change the target's lifecycle state.
- Validation does not automatically activate an entity.

### 9.3 Activation

Verify that activation requires:

- An applicable successful validation report.
- Exact target-version matching.
- A report that remains applicable under the configured validation policy.
- Rechecking of relevant dependency preconditions.
- Applicable human approval where required.
- Successful central authorization.
- Successful optimistic concurrency checks.
- Atomic lifecycle persistence.

Test both approval-required and approval-not-required policy paths.

Verify that an agent recommendation cannot replace human approval.

### 9.4 Disablement and deprecation

Verify:

- ACTIVE entities can be disabled when the transition policy permits it.
- Applicable states can be deprecated according to the transition policy.
- Disabled entities are not eligible for new resolutions.
- Deprecated entities are not eligible for new resolutions.
- Existing execution snapshots are not modified.
- Existing execution operations are not automatically cancelled.
- Lifecycle changes produce the appropriate events.
- Security revocation is communicated but not directly enforced as execution cancellation by AgentRegistry.

### 9.5 Invalid transitions

Test every transition against the lifecycle transition policy.

Verify that:

- Forbidden transitions return `INVALID_STATE_TRANSITION`.
- Invalid transitions produce no persistent state mutation.
- Invalid transitions do not emit successful lifecycle events.
- Re-activation, if permitted by policy, requires fresh validation and applicable approval.
- Lifecycle changes cannot modify immutable definition or implementation content.

### 9.6 Concurrent lifecycle changes

Test simultaneous:

- Activation and disablement.
- Activation and deprecation.
- Two activation attempts.
- Two conflicting lifecycle changes.
- Validation and lifecycle transition.
- Lifecycle transition and resolution.

Verify that no conflicting final state is committed and stale operations receive a concurrency error.

## 10. Resolution tests

### 10.1 Exact definition resolution

Verify:

1. A request containing an exact definition version resolves only that version.
2. A missing exact definition returns `DEFINITION_NOT_FOUND`.
3. A disabled definition is not eligible.
4. A deprecated definition is not eligible.
5. A DRAFT or merely VALIDATED definition is not treated as active.
6. A request cannot resolve a different version as a fallback.
7. Scope and project constraints are enforced.

### 10.2 Definition version ambiguity

When the definition version is omitted:

- Exactly one eligible definition version can be resolved.
- Multiple eligible definition versions return `AMBIGUOUS_RESOLUTION`.
- No eligible definition version returns an appropriate not-found or eligibility error.
- The newest version is never selected implicitly.
- Database order, insertion order, timestamps and lexical ordering never resolve ambiguity.

### 10.3 Explicit implementation constraints

When the request specifies implementation identity and/or version:

- Candidate selection respects every supplied constraint.
- An exact implementation reference is preserved.
- Missing exact implementations return `IMPLEMENTATION_NOT_FOUND`.
- Inactive implementations are rejected.
- Incompatible implementations are rejected.
- Multiple remaining eligible candidates return `AMBIGUOUS_RESOLUTION`.
- An explicitly constrained implementation is not replaced by a different implementation.

### 10.4 Default-based resolution

When implementation constraints are omitted:

1. The exact definition reference must be established first.
2. The default association for that exact definition reference must exist.
3. The default implementation must be ACTIVE.
4. The implementation must be compatible with the exact definition.
5. The default must satisfy the applicable scope and dependency constraints.

Verify:

- A missing default returns `DEFAULT_NOT_FOUND`.
- An inactive default is rejected.
- A deprecated default is rejected.
- A missing implementation referenced by a default is rejected.
- An incompatible default is rejected.
- An invalid default never triggers silent substitution.
- An explicit default uniquely selects the configured implementation.
- A default change affects only future resolutions.

The default-based path must not be confused with selecting among arbitrary implementation candidates.

### 10.5 Resolution result integrity

Verify that `AgentResolution` contains:

- A unique resolution ID.
- Exact definition reference.
- Exact implementation reference.
- Correct scope and project identity.
- Selected contract version.
- Verified capabilities.
- Verified dependencies.
- Verified fingerprint.
- Resolution timestamp.

Verify that:

- The resolution is immutable.
- The resolution does not grant execution permissions.
- The resolution does not contain credentials.
- The resolution does not instantiate an agent.
- The resolution does not guarantee future artifact availability.
- The resolution does not create an execution snapshot.

### 10.6 Determinism

Given unchanged catalog state and identical request constraints:

- Resolution must produce the same exact pairing.
- Candidate ordering must not influence the result.
- Database ordering must not influence the result.
- A change to a default must not modify previously created resolutions.
- No implementation substitution is permitted.

## 11. Scope isolation tests

### 11.1 PLATFORM scope

Verify:

- Platform definitions are identifiable independently of project definitions.
- A PLATFORM request cannot include a project ID.
- Project records cannot overwrite platform records.
- Project-scoped authorization does not automatically grant platform management permissions.

### 11.2 PROJECT scope

Verify:

- PROJECT requests require a project ID.
- A project resolves only definitions belonging to that project.
- A project cannot retrieve or modify another project's private definition through an ordinary project-scoped request.
- Identical agent IDs in different projects remain separate.
- Definition and implementation resolution respects applicable project restrictions.

### 11.3 CUSTOM scope

Verify:

- CUSTOM requests use the configured identity and isolation policy.
- Missing custom identity context is rejected.
- Invalid custom identity context is rejected.
- Custom records cannot be treated as PLATFORM records.
- Cross-scope access is rejected unless explicitly authorized by the applicable policy.
- Custom scope isolation remains enforced for registration, queries and resolution.

These tests must exercise the configured policy through its actual interface. They must not assume a concrete `custom_scope_id` field that is not present in the current public reference models.

### 11.4 Cross-scope negative tests

Attempt to:

- Register a definition under another project's identity.
- Resolve a definition belonging to another project.
- Change another project's default.
- List unauthorized project definitions.
- Infer private records through pagination totals.
- Use a PLATFORM reference to access a PROJECT record.

Verify that no unauthorized information or persistent mutation is produced.

## 12. Default association tests

### 12.1 Creation and validation

Verify:

- A default is associated with one exact definition reference.
- At most one default exists for an exact definition reference.
- The target implementation must exist.
- The target implementation must be ACTIVE.
- The target implementation must be compatible with the definition.
- An incompatible implementation cannot become the default.
- An inactive implementation cannot become the default.
- A default association cannot cross an invalid scope boundary.

### 12.2 Update and removal

Verify:

- Setting a default is transactional.
- Updating a default replaces the previous association atomically.
- Removing a default is explicit.
- Removing a nonexistent default returns the defined error.
- Default changes are auditable.
- Default changes generate the appropriate events.
- A default change does not mutate existing resolutions or execution snapshots.

### 12.3 Concurrency

Test:

- Concurrent attempts to set different defaults.
- Concurrent set and remove operations.
- Concurrent default changes using the same expected registry version.
- Concurrent resolution during default replacement.

Verify:

- At most one default exists for the exact definition.
- No partial association is committed.
- Stale operations return `CONCURRENCY_CONFLICT`.
- Resolution observes one coherent default state.
- A failed default update does not leave an unintended association.

### 12.4 Invalidated defaults

Verify that disabling or deprecating a default implementation cannot cause automatic selection of another implementation.

A subsequent resolution must fail until the default is explicitly repaired or replaced.

## 13. Query and pagination tests

### 13.1 Definition queries

Verify filtering by:

- Scope.
- Project.
- Agent ID.
- Lifecycle status.
- Other explicitly supported query fields.

Verify that project filters are valid only under the corresponding scope rules.

### 13.2 Implementation queries

Verify filtering by:

- Implementation ID.
- Lifecycle status.
- Explicitly supported compatibility criteria.
- Definition association where supported.

Compatibility filters must use the authoritative compatibility validation mechanism rather than an independent approximation.

### 13.3 Pagination

Verify:

- First page behavior.
- Empty result behavior.
- Exact page boundaries.
- Correct total count semantics.
- Correct `has_next`.
- Maximum page size enforcement.
- Invalid page parameters.
- Stable deterministic ordering.
- Stable cursor or offset behavior according to the defined query contract.

If the catalog changes between page requests, tests must verify the consistency semantics actually defined by the pagination contract. They must not assume an immutable multi-page snapshot unless the implementation explicitly provides one.

### 13.4 Authorization

Verify that unauthorized records are not exposed through:

- Result items.
- Total counts.
- Filters.
- Pagination metadata.
- Error details.

Implementation queries must not expose executable code, raw artifact bytes, credentials or sensitive metadata.

## 14. Operation tracking and idempotency

### 14.1 Operation states

Test all operation states:

- PENDING
- IN_PROGRESS
- COMPLETED
- FAILED
- UNKNOWN

Verify:

- Valid state transitions.
- Completion metadata.
- Failure metadata.
- Timestamp consistency.
- Operation identity preservation.
- Correlation ID propagation.
- Separation between operation status and entity lifecycle status.

### 14.2 Operation creation

Verify that auditable mutations create the appropriate operation record.

The operation must identify:

- Operation ID.
- Operation type.
- Target reference where applicable.
- Initiating actor.
- Correlation ID.
- Status.
- Relevant timestamps.

Operations involving default associations and registry-level recovery must correctly support an absent `target_ref`.

### 14.3 Idempotency

Verify:

1. Repeating a request with the same idempotency key and equivalent content does not create duplicate logical effects.
2. Reusing an idempotency key with incompatible content returns the defined conflict.
3. Repeating a completed operation returns or references the established outcome.
4. Repeating an in-progress operation is handled consistently.
5. An UNKNOWN operation is reconciled before retry.
6. Idempotency information survives restart.
7. Idempotency does not bypass authorization.
8. Different actors cannot use an idempotency key to obtain unauthorized operation results.

The exact fingerprint algorithm must be tested once defined in the implementation contract.

### 14.4 Unknown outcomes

Inject interruptions after:

- Operation creation.
- Catalog persistence.
- Lifecycle persistence.
- Default association persistence.
- Outbox persistence.
- External dependency interaction.

Verify:

- UNKNOWN is not interpreted as FAILED.
- UNKNOWN is not interpreted as COMPLETED.
- The operation is reconciled against authoritative persisted state.
- Confirmed outcomes are preserved.
- Unresolved outcomes remain UNKNOWN.
- No blind retry occurs.
- Recovery preserves the original operation identity.

### 14.5 Concurrency

Test:

- Duplicate registration requests.
- Concurrent operations using the same idempotency key.
- Conflicting expected registry versions.
- Concurrent validation and activation.
- Concurrent default changes.
- Resolution during lifecycle updates.

Verify that optimistic concurrency prevents stale writes and that catalog reads remain coherent.

## 15. Authorization and security tests

For every public mutating operation, test both authorized and unauthorized actors.

### 15