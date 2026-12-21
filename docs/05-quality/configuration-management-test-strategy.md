# Configuration Management — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/configuration-management-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for Configuration Management.

It establishes the verification approach for the architecture and public contracts defined in:

- `docs/03-architecture/configuration-management-design.md`
- `docs/04-specifications/configuration-management-interface.md`

The objective is to demonstrate that Configuration Management provides reliable configuration versioning, validation, deterministic resolution, immutable snapshots and controlled activation while preserving ownership and security boundaries.

The test suite must demonstrate that:

1. Configuration versions are immutable and independently identifiable.
2. Schema references identify exact schema versions.
3. Configuration validation is deterministic and does not modify configuration values.
4. Semantic validation is delegated to authoritative components.
5. Configuration resolution follows documented precedence and merge rules.
6. Effective snapshots preserve exact source and schema references.
7. Platform restrictions cannot be overridden by lower-precedence configuration.
8. Activation is separate from creation and validation.
9. Activation requires trusted authorization and applicable human approval.
10. Activation history remains immutable and auditable.
11. Component application status remains distinct from active-reference status.
12. Idempotency and optimistic concurrency prevent duplicate or conflicting operations.
13. Uncertain outcomes remain explicit until reconciled.
14. Configuration changes do not silently affect running executions.
15. Secret values never enter configuration storage, snapshots, events or diagnostics.
16. Configuration Management does not duplicate the responsibilities of specialized components.

### 1.1 Scope

The strategy covers:

- Public contract validation.
- Configuration creation and update.
- Configuration version identity and immutability.
- Schema registration and retrieval.
- Schema compatibility.
- Structural validation.
- Delegated semantic validation.
- Configuration resolution.
- Precedence and merge semantics.
- Effective configuration snapshots.
- Configuration activation.
- Component application reporting.
- Rollback and deprecation.
- Configuration comparison.
- Operation tracking and idempotency.
- SQLite persistence and transactions.
- Event Infrastructure integration.
- Concurrency and optimistic locking.
- Recovery and reconciliation.
- Security and secret separation.
- Architectural boundaries.
- Integration with platform components.

### 1.2 Out of scope

The following responsibilities are tested primarily by their owning components:

| Responsibility | Owner |
|---|---|
| Agent definitions and implementations | AgentRegistry |
| Model and provider catalog | ModelRegistry |
| Model selection | ModelSelector |
| Provider instance lifecycle | LLMService |
| Resource budgets and reservations | ResourceManager |
| Workspace lifecycle and storage | WorkspaceManager |
| Project identity and administrative data | ProjectService |
| Project lifecycle and workflow | WorkflowService |
| Secret values and secret lifecycle | SecretManager |
| Authorization and approval policy | Orchestrator |
| Human approval records and decisions | ApprovalService |
| Event persistence, publication and delivery | Event Infrastructure |

Configuration Management tests may use these components as controlled dependencies and verify integration contracts, but must not reproduce their internal test suites.

---

## 2. Testing Objectives and Invariants

### 2.1 Configuration identity and versioning

Tests must demonstrate that:

- Every logical configuration has a stable `configuration_id`.
- Every immutable version has an exact version reference.
- Different versions of one configuration remain independently retrievable.
- A new version never overwrites an existing version.
- A version reference never resolves implicitly to the latest version.
- Project and platform configuration identities cannot be confused.
- Environment identity is preserved.
- Historical versions remain available while referenced by snapshots, activations or executions.
- Incompatible reuse of an idempotency key is rejected.

### 2.2 Schema ownership and versioning

Tests must demonstrate that:

- Every schema has an exact identity and version.
- Schema ownership is preserved.
- Only an authorized schema owner can register its schemas.
- Deprecated schemas remain retrievable for historical interpretation.
- Existing configuration versions retain their original schema references.
- A new schema version does not silently replace an existing one.
- Compatibility must be explicit.
- An incompatible schema cannot be treated as equivalent to an older schema.

### 2.3 Validation

Tests must demonstrate that:

- Structural validation rejects malformed configuration.
- Required fields and data types are checked.
- Unknown fields are rejected unless explicitly permitted by the schema.
- Semantic validation is delegated to authoritative components.
- Validation uses exact configuration and schema versions.
- Validation does not modify configuration values.
- Validation does not authorize activation.
- Incomplete validation is never interpreted as successful validation.
- Secret values are never included in validation issues.
- Validation outcomes remain traceable to their operation and context.

### 2.4 Deterministic resolution

Tests must demonstrate that:

- Resolution follows the documented precedence order.
- Platform restrictions cannot be overridden.
- Lower-precedence sources can override only explicitly permitted fields.
- Nested mappings follow schema-defined merge rules.
- Lists are replaced as a whole.
- Explicit null values follow documented schema semantics.
- Defaults are applied deterministically.
- Unknown fields are rejected unless explicitly allowed.
- The same exact inputs and rules produce equivalent resolved values.
- Every source contributing to a snapshot is recorded.
- A failed or incomplete resolution never produces a successful partial snapshot.

### 2.5 Effective snapshots

Tests must demonstrate that:

- Every snapshot has a unique identity.
- Snapshot values are immutable.
- Source references identify exact versions.
- Schema references identify exact versions.
- Environment and consumer identity are preserved.
- Secret values are excluded.
- A new resolution produces a new snapshot identity.
- Previously created snapshots are unaffected by later configuration changes.
- A snapshot can be traced to all source versions that contributed to it.

### 2.6 Activation

Tests must demonstrate that:

- Creation does not activate a configuration.
- Validation does not activate a configuration.
- Activation requires a validated and compatible version.
- Activation requires trusted authorization.
- Required human approval cannot be replaced by an agent or arbitrary reference.
- Optimistic concurrency prevents stale activation.
- The active reference and activation history are persisted consistently.
- Activation success does not imply component application success.
- A failed activation does not silently change the active reference.
- Uncertain activation outcomes remain `UNKNOWN` until reconciled.

### 2.7 Component application

Tests must demonstrate that:

- Application reports identify an exact activation operation and version.
- Only the authoritative component can report its application outcome.
- A report for a different version is rejected.
- Application failure does not rewrite activation history.
- Application uncertainty remains distinct from activation uncertainty.
- Reconciliation does not invent successful application.
- An active reference can coexist with pending or failed component application.

### 2.8 Recovery and reliability

Tests must demonstrate that:

- Operations preserve stable identities across retries.
- Equivalent repeated requests do not create duplicate effects.
- Unknown outcomes are not interpreted as failures or successes.
- Recovery reconciles authoritative persisted state.
- Recovery never selects an arbitrary latest version.
- Historical records remain immutable.
- Interrupted operations remain visible and diagnosable.
- Event publication intent remains consistent with persisted configuration state.

### 2.9 Architectural boundaries

Tests must demonstrate that:

- Configuration Management does not own specialized component configuration records.
- Configuration Management does not duplicate domain-specific validation rules.
- Configuration Management does not retrieve secret values.
- Configuration Management does not authorize operations.
- Configuration Management does not make human approval decisions.
- Configuration Management does not perform model selection or provider execution.
- Configuration Management does not reserve resources or manage workspaces.
- Configuration Management uses the shared Event Infrastructure.
- Public contracts do not expose infrastructure-specific implementation details.

---

## 3. Testing Principles

1. **Contract-first testing:** Public behavior must be verified independently of implementation details.
2. **Invariant-driven testing:** Tests must prioritize version immutability, security precedence and activation consistency.
3. **Deterministic execution:** Tests must not depend on live LLM responses, uncontrolled timing or external production services.
4. **Exact references:** Tests must use exact configuration and schema versions rather than implicit latest-version behavior.
5. **Immutable history:** Persisted versions, snapshots and activation records must not be silently rewritten.
6. **Explicit ownership:** Specialized business rules must remain with their authoritative components.
7. **Delegated validation:** Semantic validation must be tested through controlled component contracts.
8. **Security precedence:** Lower-precedence configuration must never weaken mandatory platform restrictions.
9. **Uncertainty preservation:** Unknown outcomes must remain explicit until reconciled.
10. **Idempotency:** Repeated logical operations must not create duplicate versions or activations.
11. **Concurrency safety:** Simultaneous updates and activations must not overwrite each other silently.
12. **Failure injection:** Persistence, dependency and event-publication failures must be simulated systematically.
13. **No unsafe retries:** Uncertain operations must be reconciled before potentially duplicating effects.
14. **Real persistence verification:** SQLite transaction and concurrency guarantees must be tested against actual SQLite persistence.
15. **No timing assumptions:** Retry scheduling and timestamps must use an injected clock.
16. **Traceability:** Configuration, schema, snapshot, operation and correlation identities must remain consistent.
17. **Security by default:** Tests must verify secret redaction and environment isolation.
18. **Responsibility isolation:** Tests must verify that Configuration Management does not become a parallel owner of specialized configuration.

---

## 4. Test Levels and Organization

### 4.1 Test levels

| Level | Objective |
|---|---|
| Contract | Verify public data structures, enums, method signatures and invariants. |
| Unit | Verify individual validation, resolution, merge and state-transition rules. |
| Component | Verify interactions between Configuration Management internal components. |
| Persistence | Verify SQLite constraints, immutability, transaction participation and optimistic concurrency. |
| Concurrency | Verify simultaneous updates, activation requests and idempotent submissions. |
| Recovery | Verify interrupted operations, uncertain outcomes and reconciliation. |
| Integration | Verify interactions with authoritative platform components and Event Infrastructure. |
| Security | Verify authorization boundaries, secret redaction and environment isolation. |
| Architecture | Verify dependency direction and responsibility ownership. |
| System | Verify complete configuration workflows through the authorized platform path. |

### 4.2 Test organization

Suggested organization:

```text
tests/
  contract/
    configuration_management/
      test_configuration_contracts.py
      test_configuration_manager_interface.py
      test_schema_contracts.py
      test_validation_contracts.py
      test_resolution_contracts.py
      test_activation_contracts.py

  unit/
    configuration_management/
      test_configuration_versioning.py
      test_schema_registry.py
      test_configuration_validator.py
      test_configuration_resolver.py
      test_merge_semantics.py
      test_snapshot_factory.py
      test_activation_coordinator.py
      test_configuration_comparison.py
      test_operation_tracking.py

  component/
    configuration_management/
      test_configuration_creation_flow.py
      test_configuration_validation_flow.py
      test_configuration_resolution_flow.py
      test_configuration_activation_flow.py
      test_application_reporting_flow.py
      test_configuration_recovery_flow.py

  persistence/
    configuration_management/
      test_configuration_repository.py
      test_schema_repository.py
      test_activation_repository.py
      test_operation_repository.py
      test_transactional_consistency.py

  concurrency/
    configuration_management/
      test_configuration_update_concurrency.py
      test_activation_concurrency.py
      test_idempotency_concurrency.py

  recovery/
    configuration_management/
      test_configuration_startup_recovery.py
      test_activation_reconciliation.py
      test_application_reconciliation.py
      test_event_publication_recovery.py

  integration/
    configuration_management/
      test_event_infrastructure_integration.py
      test_orchestrator_integration.py
      test_approval_service_integration.py
      test_model_registry_integration.py
      test_resource_manager_integration.py
      test_secret_manager_integration.py
      test_project_service_integration.py

  security/
    configuration_management/
      test_secret_redaction.py
      test_environment_isolation.py
      test_authorization_boundaries.py
      test_configuration_input_security.py

  architecture/
    test_configuration_management_boundaries.py

  system/
    configuration_management/
      test_configuration_lifecycle.py
      test_execution_configuration_snapshot.py
```

The final directory structure may follow the repository's established testing conventions.

### 4.3 Test doubles

Unit and component tests should use controlled implementations of:

- `FakeConfigurationRepository`.
- `FakeConfigurationSchemaRegistry`.
- `FakeConfigurationOperationRepository`.
- `FakeConfigurationResolver`.
- `FakeConfigurationValidator`.
- `FakeConfigurationSnapshotFactory`.
- `FakeConfigurationActivationCoordinator`.
- `FakeConfigurationSourceProvider`.
- `FakeConfigurationSemanticValidator`.
- `FakeEventPublisher`.
- `FakeOrchestratorAuthorizationProvider`.
- `FakeApprovalService`.
- `FakeProjectService`.
- `FakeModelRegistry`.
- `FakeResourceManager`.
- `FakeSecretManager`.
- `FakeClock`.
- `FakeIdentifierProvider`.

Test doubles must support:

- Successful operations.
- Missing configuration versions.
- Missing schemas.
- Incompatible schemas.
- Invalid configuration values.
- Unsupported fields.
- Invalid references.
- Missing project records.
- Unauthorized operations.
- Missing or invalid approval references.
- Optimistic concurrency conflicts.
- Duplicate operation submissions.
- Incompatible idempotency-key reuse.
- Persistence failures.
- Transaction rollback.
- Commit outcome uncertainty.
- Event publication failures.
- Semantic validation unavailability.
- Component application failures.
- Unknown outcomes.
- Interrupted operations and restart recovery.

Fakes must preserve the semantics of the real contracts.

They must not silently convert `UNKNOWN` into `FAILED`, or a missing authoritative record into a successful result.

### 4.4 Test data

Tests should use deterministic identifiers, version references and timestamps.

A canonical fixture set should include:

| Fixture | Description |
|---|---|
| CFG-001 | Valid platform configuration version. |
| CFG-002 | Valid project configuration version. |
| CFG-003 | Platform configuration with mandatory security restrictions. |
| CFG-004 | Project configuration attempting to override a mandatory platform restriction. |
| CFG-005 | Configuration with valid nested mappings. |
| CFG-006 | Configuration with list values. |
| CFG-007 | Configuration with explicitly nullable fields. |
| CFG-008 | Configuration containing an unknown field. |
| CFG-009 | Configuration with a missing required field. |
| CFG-010 | Configuration with an invalid data type. |
| CFG-011 | Configuration referencing an unavailable schema. |
| CFG-012 | Configuration referencing a deprecated schema. |
| CFG-013 | Configuration with an incompatible schema version. |
| CFG-014 | Configuration with a valid SecretManager reference. |
| CFG-015 | Configuration containing a prohibited secret value. |
| CFG-016 | Configuration with a stale expected version. |
| CFG-017 | Configuration with an incomplete semantic validation result. |
| CFG-018 | Configuration with an activation outcome marked UNKNOWN. |
| CFG-019 | Configuration with a component application failure. |
| CFG-020 | Configuration with a component application outcome marked UNKNOWN. |

Fixtures must distinguish:

- Platform and project scopes.
- DEVELOPMENT, TEST and PRODUCTION environments.
- Different schema owners.
- Different schema versions.
- Different configuration consumers.
- Authorized and unauthorized actors.
- Trusted and untrusted authorization references.
- Approved and unapproved activation requests.
- Active, inactive and deprecated configuration versions.

---

## 5. Contract Tests

### 5.1 Enumerations

Verify all documented values and semantics of:

- `ConfigurationScope`.
- `ConfigurationEnvironment`.
- `ConfigurationVersionStatus`.
- `ConfigurationValidationStatus`.
- `ConfigurationOperationStatus`.
- `ConfigurationActivationStatus`.
- `ConfigurationApplicationStatus`.
- `ConfigurationChangeType`.
- `ConfigurationSourceType`.

Verify that:

- Every documented value exists.
- Unsupported values are rejected.
- Version status and validation operation status remain distinct.
- Activation status and application status remain distinct.
- `UNKNOWN` is never treated as `FAILED` or `SUCCESS`.
- Environment identity cannot be inferred from project or agent configuration.
- Scope values cannot be confused with source types.

### 5.2 ConfigurationReference and ConfigurationVersionReference

Verify:

- Required identifiers are non-empty.
- Platform references cannot contain a project identifier.
- Project references require a project identifier.
- Version references identify an exact version.
- References are immutable.
- Two different versions of one configuration are distinguishable.
- Missing versions do not resolve to another version.
- Invalid scope/project combinations are rejected.

### 5.3 ConfigurationSchemaReference

Verify:

- All fields are required and non-empty.
- Schema owner identity is preserved.
- Exact schema versions remain distinguishable.
- A schema reference cannot silently resolve to a newer version.
- References remain immutable.

### 5.4 ConfigurationSnapshot

Verify:

- All required fields are present.
- Configuration identity and version are valid.
- Scope and project identity are consistent.
- Environment is explicit.
- Schema reference identifies the exact schema used.
- Values conform to the declared contract when status is `VALID`.
- Secret values are not accepted.
- Nested mappings and collections cannot be modified externally.
- Creation timestamps are timezone-aware.
- Creator identity is supplied by trusted context.
- Snapshot values cannot be modified after persistence.
- A new version does not alter a previous snapshot.

### 5.5 ConfigurationCreationRequest

Verify:

- Valid platform configuration creation is accepted.
- Valid project configuration creation is accepted.
- Missing project identity is rejected for project scope.
- Project identity is rejected for platform scope.
- Missing environment is rejected.
- Missing schema reference is rejected.
- Missing required values are rejected.
- Invalid field types are rejected.
- Unsupported values are rejected.
- Secret values are rejected.
- Secret references are accepted only in documented forms.
- The request cannot directly set a version status.
- The request cannot designate a version as active.
- The request cannot modify an existing version.

### 5.6 ConfigurationUpdateRequest

Verify:

- A valid update creates a new version.
- The base version remains unchanged.
- The exact base reference is respected.
- A stale expected version is rejected.
- Concurrent updates cannot overwrite one another silently.
- A partial update is translated into a complete deterministic resulting configuration.
- Missing fields follow documented update semantics.
- Explicit null values are handled according to schema rules.
- Invalid resulting configurations are not eligible for activation.
- The update request cannot activate its resulting version.
- Repeated equivalent update requests do not create duplicate versions.

### 5.7 ConfigurationSchemaDescriptor and registration

Verify:

- Schema identity and version are required.
- Owner identity is preserved.
- Supported scopes are explicit.
- Compatibility references identify exact schema versions.
- Empty supported scopes are rejected.
- Duplicate compatibility references are rejected or normalized according to the contract.
- A deprecated schema remains retrievable.
- Schema ownership cannot be changed through registration.
- Unauthorized schema registration is rejected.
- Existing schema definitions cannot be overwritten under the same version identity.

### 5.8 ConfigurationValidationRequest and result

Verify:

- Validation requires an exact configuration version.
- Target environment is explicit.
- Validation context references are preserved.
- Validation does not modify the configuration.
- Validation does not authorize activation.
- A `VALID` result contains no blocking issues.
- `INVALID` and `INCOMPATIBLE` results contain relevant issues.
- `INCOMPLETE` is distinct from invalidity.
- Validation results preserve operation identity.
- Validation issues do not expose secret values.
- Validation timestamps are timezone-aware.

### 5.9 ConfigurationResolutionRequest

Verify:

- Scope and project identity are consistent.
- Environment is explicit.
- Consumer identity is required.
- Component defaults use exact source references.
- Explicit references identify exact versions.
- Invocation parameters are accepted only when permitted by the consumer contract.
- Invalid or unrelated source references are rejected.
- The request cannot override the platform environment.
- Secret values are rejected.
- The request is immutable.

### 5.10 EffectiveConfigurationSnapshot

Verify:

- Snapshot identity is non-empty and unique.
- Environment and consumer identity are preserved.
- Project identity is preserved where applicable.
- Values are immutable.
- Source references are complete.
- Schema references are complete.
- Source versions are exact.
- Secret values are absent.
- Snapshot timestamps are timezone-aware.
- A new resolution creates a new snapshot identity.
- Later configuration changes do not modify an existing snapshot.

### 5.11 Activation contracts

Verify:

- Activation requests identify exact versions.
- Environment is explicit.
- Expected activation version is positive.
- Authorization reference is required.
- Approval reference is optional only when approval is not required.
- Activation results distinguish operation status from activation status.
- Application status is represented separately.
- Successful activation identifies a persisted activation reference.
- Failed or rejected activation does not claim a successful reference update.
- Activation history is immutable.
- Activation query identifies one configuration and environment.
- Rollback uses an exact historical version.
- Deprecation identifies one exact version.

### 5.12 Application reporting

Verify:

- Operation identity is required.
- Component identity is required.
- Configuration version is exact.
- Report status is supported.
- Report timestamps are timezone-aware.
- A report for another activation operation is rejected.
- A report for a different configuration version is rejected.
- Application reports do not modify activation history.
- Application reports cannot grant activation authority.

### 5.13 Operation metadata and results

Verify:

- Correlation identity is required.
- Idempotency key is required for mutating operations.
- Causation identity is optional.
- Equivalent request fingerprints are stable.
- Incompatible reuse of an idempotency key is rejected.
- Operation identity remains stable across retries.
- Unknown results preserve reconciliation information.
- Operation results do not claim success without confirmed persistence.

### 5.14 Public interface conformance

Verify that the `ConfigurationManager` implementation conforms to every public method and result contract:

- `create_configuration`.
- `update_configuration`.
- `get_configuration_version`.
- `find_configuration_versions`.
- `validate_configuration`.
- `resolve_configuration`.
- `get_active_configuration`.
- `activate_configuration`.
- `rollback_configuration`.
- `get_activation_history`.
- `compare_configuration_versions`.
- `deprecate_configuration`.
- `get_operation`.

Verify that:

- Public methods return documented result types.
- Missing records return the documented absence result.
- Infrastructure exceptions do not leak through public contracts.
- Public methods do not expose repositories or storage paths.
- Authorization is not delegated to an agent-controlled parameter.

---

## 6. Unit Tests

### 6.1 Configuration identity and versioning

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-001 | Create a platform configuration | Valid platform identity created |
| CFG-UT-002 | Create a project configuration | Valid project identity created |
| CFG-UT-003 | Create project configuration without project ID | Rejected |
| CFG-UT-004 | Create platform configuration with project ID | Rejected |
| CFG-UT-005 | Create a new version from an existing version | New version created |
| CFG-UT-006 | Verify base version after update | Unchanged |
| CFG-UT-007 | Retrieve an exact historical version | Exact version returned |
| CFG-UT-008 | Retrieve nonexistent version | Not found |
| CFG-UT-009 | Request an unspecified latest version | Not supported by exact-reference contract |
| CFG-UT-010 | Create two independent versions | Both remain independently retrievable |
| CFG-UT-011 | Reuse a version identity | Rejected |
| CFG-UT-012 | Update using stale expected version | Rejected |
| CFG-UT-013 | Verify immutable version values | External modification has no effect |
| CFG-UT-014 | Verify version environment identity | Environment remains unchanged |
| CFG-UT-015 | Verify project identity isolation | One project's configuration cannot be returned as another's |

### 6.2 Schema registry

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-016 | Register a valid schema | Registration succeeds |
| CFG-UT-017 | Register schema with missing owner | Rejected |
| CFG-UT-018 | Register schema with empty supported scopes | Rejected |
| CFG-UT-019 | Register schema with invalid compatibility reference | Rejected |
| CFG-UT-020 | Register a second version of a schema | Both versions remain identifiable |
| CFG-UT-021 | Register an existing schema version with different content | Rejected |
| CFG-UT-022 | Retrieve exact schema version | Exact schema returned |
| CFG-UT-023 | Retrieve nonexistent schema version | Not found |
| CFG-UT-024 | Deprecate schema | Historical schema remains retrievable |
| CFG-UT-025 | Register schema from unauthorized owner | Rejected |
| CFG-UT-026 | Verify schema owner identity | Ownership remains unchanged |

### 6.3 Structural validation

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-027 | Validate complete valid configuration | `VALID` |
| CFG-UT-028 | Validate missing required field | `INVALID` |
| CFG-UT-029 | Validate invalid field type | `INVALID` |
| CFG-UT-030 | Validate unsupported field | `INVALID` unless schema permits extensions |
| CFG-UT-031 | Validate invalid nested structure | `INVALID` |
| CFG-UT-032 | Validate valid nested structure | `VALID` |
| CFG-UT-033 | Validate valid nullable field | `VALID` |
| CFG-UT-034 | Validate null for non-nullable field | `INVALID` |
| CFG-UT-035 | Validate unsupported data representation | `INVALID` |
| CFG-UT-036 | Validate excessive nesting | Rejected according to configured limits |
| CFG-UT-037 | Validate configuration with missing schema | `INCOMPLETE` or explicit schema-not-found failure |
| CFG-UT-038 | Validate with unavailable schema owner | `INCOMPLETE` |
| CFG-UT-039 | Validate against incompatible schema | `INCOMPATIBLE` |
| CFG-UT-040 | Validate deprecated schema under disallowed policy | Rejected or incompatible according to documented policy |
| CFG-UT-041 | Verify validation does not modify values | Original values unchanged |
| CFG-UT-042 | Verify validation result identity | Exact version and operation preserved |

### 6.4 Semantic validation

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-043 | Validate an existing ModelRegistry reference | Delegated validation succeeds |
| CFG-UT-044 | Validate nonexistent ModelRegistry reference | Semantic issue returned |
| CFG-UT-045 | ModelRegistry unavailable | `INCOMPLETE` |
| CFG-UT-046 | Validate resource constraint through ResourceManager | Delegated validation succeeds |
| CFG-UT-047 | Submit resource constraint exceeding platform policy | Validation rejects it |
| CFG-UT-048 | Validate secret reference through SecretManager | Reference checked without retrieving value |
| CFG-UT-049 | Submit revoked secret reference | Validation rejects or reports invalid reference |
| CFG-UT-050 | SecretManager unavailable | `INCOMPLETE` |
| CFG-UT-051 | Validate project reference through ProjectService | Existing project accepted |
| CFG-UT-052 | Submit nonexistent project reference | Validation rejects it |
| CFG-UT-053 | Verify component-owned rule is not duplicated | Authoritative validator is invoked |
| CFG-UT-054 | Verify semantic issue ownership | Correct owner ID is recorded |
| CFG-UT-055 | Verify semantic validator does not mutate input | Input remains unchanged |

### 6.5 Configuration precedence and resolution

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-056 | Resolve platform defaults only | Platform values returned |
| CFG-UT-057 | Resolve platform and component defaults | Component defaults applied where permitted |
| CFG-UT-058 | Resolve platform and project configuration | Permitted project overrides applied |
| CFG-UT-059 | Resolve all applicable layers | Documented precedence respected |
| CFG-UT-060 | Project attempts to override mandatory platform restriction | Override rejected or mandatory value preserved |
| CFG-UT-061 | Component default conflicts with platform restriction | Platform restriction preserved |
| CFG-UT-062 | Invocation parameter attempts prohibited override | Rejected |
| CFG-UT-063 | Invocation parameter overrides permitted scalar | Invocation value applied |
| CFG-UT-064 | Merge nested mappings where schema permits | Recursive merge applied |
| CFG-UT-065 | Merge nested mapping where schema prohibits merge | Rejected or whole value replaced according to schema |
| CFG-UT-066 | Override list value | Entire list replaced |
| CFG-UT-067 | Apply explicit null value | Schema-defined null semantics respected |
| CFG-UT-068 | Omit optional value | Documented default or lower-precedence value used |
| CFG-UT-069 | Submit unknown field | Rejected unless extension is explicitly allowed |
| CFG-UT-070 | Resolve exact source versions | Exact references used |
| CFG-UT-071 | Resolve source whose version is missing | Resolution fails |
| CFG-UT-072 | Resolve unrelated project source | Rejected |
| CFG-UT-073 | Resolve with invalid source scope | Rejected |
| CFG-UT-074 | Resolve without required source | Resolution fails |
| CFG-UT-075 | Resolve with unavailable semantic dependency | No successful partial snapshot |
| CFG-UT-076 | Resolve same inputs twice | Equivalent effective values and source references |
| CFG-UT-077 | Resolve different environment | Environment-specific values used |
| CFG-UT-078 | Attempt to override environment from project configuration | Rejected |
| CFG-UT-079 | Resolve with invalid invocation parameters | Rejected |
| CFG-UT-080 | Verify deterministic source ordering | Same ordered source trace produced |

### 6.6 Effective snapshot factory

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-081 | Create effective snapshot | Unique snapshot ID |
| CFG-UT-082 | Create two snapshots from separate resolutions | Different snapshot IDs |
| CFG-UT-083 | Verify source references | Every applied source recorded |
| CFG-UT-084 | Verify unused source | Recorded as not applied with reason where applicable |
| CFG-UT-085 | Verify schema references | Exact schema versions recorded |
| CFG-UT-086 | Verify environment and consumer | Correct identities recorded |
| CFG-UT-087 | Attempt external mutation of snapshot values | No effect |
| CFG-UT-088 | Attempt nested mutation | No effect |
| CFG-UT-089 | Include secret value in resolved input | Rejected or redacted before snapshot creation |
| CFG-UT-090 | Change source after snapshot creation | Existing snapshot unchanged |
| CFG-UT-091 | Change active configuration after snapshot creation | Existing snapshot unchanged |
| CFG-UT-092 | Reconstruct snapshot provenance | Exact source and schema references available |

### 6.7 Configuration comparison

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-093 | Compare identical versions | No changes |
| CFG-UT-094 | Compare versions with added field | `ADDED` |
| CFG-UT-095 | Compare versions with removed field | `REMOVED` |
| CFG-UT-096 | Compare versions with modified scalar | `MODIFIED` |
| CFG-UT-097 | Compare versions with changed reference | `REFERENCE_CHANGED` |
| CFG-UT-098 | Compare versions with different schema | `SCHEMA_CHANGED` |
| CFG-UT-099 | Compare sensitive fields | Values redacted |
| CFG-UT-100 | Compare nonexistent version | Rejected or not found |
| CFG-UT-101 | Compare incompatible scopes | Rejected |
| CFG-UT-102 | Verify comparison has no side effects | Versions unchanged |

### 6.8 Activation rules

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-103 | Activate valid configuration | Eligible for activation |
| CFG-UT-104 | Activate invalid configuration | Rejected |
| CFG-UT-105 | Activate configuration with incomplete validation | Rejected |
| CFG-UT-106 | Activate incompatible schema version | Rejected |
| CFG-UT-107 | Activate deprecated version under disallowed policy | Rejected |
| CFG-UT-108 | Activate with missing authorization reference | Rejected |
| CFG-UT-109 | Activate with invalid authorization reference | Rejected |
| CFG-UT-110 | Activate when human approval is required but absent | Rejected |
| CFG-UT-111 | Activate with valid required approval | Accepted for activation |
| CFG-UT-112 | Supply agent-generated approval reference | Rejected |
| CFG-UT-113 | Activate with stale expected activation version | Rejected |
| CFG-UT-114 | Activate exact version | Exact version becomes active |
| CFG-UT-115 | Create configuration without activation | Active reference unchanged |
| CFG-UT-116 | Validate configuration without activation | Active reference unchanged |
| CFG-UT-117 | Activate another environment | Other environments unchanged |
| CFG-UT-118 | Activate project configuration | Other projects unchanged |
| CFG-UT-119 | Activate platform configuration | Project-specific overrides remain subject to platform restrictions |
| CFG-UT-120 | Verify activation reference version | Monotonically updated according to contract |

### 6.9 Component application reporting

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-121 | Record successful application report | `APPLIED` recorded |
| CFG-UT-122 | Record pending application report | `PENDING` recorded |
| CFG-UT-123 | Record failed application report | `FAILED` recorded |
| CFG-UT-124 | Record unknown application report | `UNKNOWN` preserved |
| CFG-UT-125 | Report nonexistent activation operation | Rejected |
| CFG-UT-126 | Report different configuration version | Rejected |
| CFG-UT-127 | Report from unauthorized component identity | Rejected |
| CFG-UT-128 | Repeat equivalent report | Idempotent |
| CFG-UT-129 | Submit conflicting report for same logical operation | Rejected or reconciled according to report lifecycle |
| CFG-UT-130 | Application fails after activation | Active reference remains separately identifiable |
| CFG-UT-131 | Application outcome unknown | No application success claimed |
| CFG-UT-132 | Reconcile application status | Authoritative component state used |

### 6.10 Rollback and deprecation

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-133 | Roll back to compatible historical version | New activation created |
| CFG-UT-134 | Roll back to nonexistent version | Rejected |
| CFG-UT-135 | Roll back to incompatible version | Rejected |
| CFG-UT-136 | Roll back without required authorization | Rejected |
| CFG-UT-137 | Roll back when approval is required but absent | Rejected |
| CFG-UT-138 | Verify historical activation after rollback | Unchanged |
| CFG-UT-139 | Deprecate an inactive version | Deprecated |
| CFG-UT-140 | Deprecate an active version under prohibited conditions | Rejected |
| CFG-UT-141 | Retrieve deprecated version | Historical version available |
| CFG-UT-142 | Verify deprecation does not modify snapshot values | Values unchanged |
| CFG-UT-143 | Verify deprecation does not alter running execution snapshot | Snapshot unchanged |

### 6.11 Operation tracking and idempotency

| ID | Test | Expected result |
|---|---|---|
| CFG-UT-144 | Create operation with valid metadata | Operation created |
| CFG-UT-145 | Submit equivalent request with same idempotency key | Same logical operation returned |
| CFG-UT-146 | Reuse key with different request content | Rejected |
| CFG-UT-147 | Retry operation with UNKNOWN outcome | Original identity preserved |
| CFG-UT-148 | Retrieve operation by ID | Exact operation returned |
| CFG-UT-149 | Retrieve nonexistent operation | Not found |
| CFG-UT-150 | Verify request fingerprint | Stable and secret-safe |
| CFG-UT-151 | Verify correlation identity | Preserved |
| CFG-UT-152 | Verify causation identity | Preserved when supplied |

---

## 7. Component Tests

### 7.1 Configuration creation flow

Verify the complete creation flow:

1. Receive a valid creation request.
2. Validate request structure.
3. Verify scope and environment.
4. Resolve the exact schema reference.
5. Validate configuration structure.
6. Persist a new immutable version.
7. Persist operation identity and idempotency information.
8. Persist the required event publication intent.
9. Return the created operation result.

Tests must verify:

- A validation failure creates no activatable version.
- A persistence failure does not report success.
- An event persistence failure follows the shared transaction contract.
- Duplicate requests do not create duplicate versions.
- A configuration is not activated as a side effect of creation.
- Secret values are rejected before persistence.

### 7.2 Configuration update flow

Verify:

- The exact base version is retrieved.
- Expected-version concurrency is checked.
- The resulting configuration is assembled deterministically.
- Full resulting configuration is validated.
- A new version is persisted.
- The base version remains unchanged.
- The update does not activate the resulting version.
- Duplicate update requests are idempotent.
- Conflicting concurrent updates cannot silently overwrite each other.

### 7.3 Schema registration and retrieval

Verify:

- Schema owner identity is validated.
- Exact schema versions are persisted.
- Duplicate schema versions cannot be overwritten.
- Historical schema versions remain retrievable.
- Compatibility references are validated.
- Deprecated schemas remain available for historical use.
- Configuration references to old schema versions remain valid as historical references.

### 7.4 Validation flow

Verify:

1. Retrieve exact configuration version.
2. Retrieve exact schema version.
3. Perform structural validation.
4. Invoke applicable semantic validators.
5. Aggregate validation issues.
6. Preserve owner identity for delegated issues.
7. Persist validation result and operation metadata.
8. Publish the appropriate event through shared Event Infrastructure.

Failure scenarios must include:

- Schema unavailable.
- Schema owner unavailable.
- Semantic validator unavailable.
- Invalid structure.
- Invalid semantic reference.
- Persistence failure.
- Event publication intent failure.
- Interrupted validation.

Validation must not modify configuration values or active references.

### 7.5 Resolution flow

Verify:

1. Resolve platform environment from trusted context.
2. Validate requested scope and consumer identity.
3. Retrieve exact platform configuration.
4. Retrieve exact component defaults.
5. Retrieve project configuration where applicable.
6. Apply explicitly permitted invocation parameters.
7. Enforce mandatory platform restrictions.
8. Apply schema-defined merge semantics.
9. Validate the resulting effective configuration.
10. Create immutable snapshot.
11. Record source and schema provenance.
12. Return a complete resolution result.

Verify that:

- A missing mandatory source prevents successful resolution.
- A lower-precedence override cannot weaken platform restrictions.
- A source version changing during resolution cannot cause an untraceable mixed result.
- The resolver either uses the exact versions captured for the resolution or fails and retries the resolution under a new operation as permitted.
- No partial snapshot is returned as success.
- A repeated resolution with identical exact inputs produces equivalent effective values and provenance.

### 7.6 Activation flow

Verify:

1. Receive activation request.
2. Validate exact target version.
3. Verify applicable validation result.
4. Verify schema compatibility.
5. Validate trusted authorization reference.
6. Validate required approval reference.
7. Verify expected activation version.
8. Persist active reference and activation history consistently.
9. Persist operation state.
10. Persist required event publication intent.
11. Return activation outcome.

Verify that:

- No activation occurs before authorization succeeds.
- No activation occurs before required human approval.
- A concurrent activation cannot silently overwrite a newer reference.
- A failed transaction does not leave a partially updated activation history.
- A successful activation does not claim component application success without reports.
- An unknown outcome remains unresolved until reconciliation.

### 7.7 Component application reporting flow

Verify:

- Reports are associated with the correct activation operation.
- Reports identify exact configuration versions.
- Reports are accepted only from authorized component integrations.
- Reports are idempotent.
- Conflicting reports are not silently overwritten.
- Application failure remains separate from activation failure.
- Recovery can query authoritative component state.
- No report changes the immutable configuration version.

### 7.8 Rollback and deprecation flow

Verify:

- Rollback uses the normal activation process.
- Rollback selects an exact historical version.
- Current compatibility is revalidated.
- Authorization and approval requirements are enforced.
- Rollback creates a new activation record.
- Previous activation history remains unchanged.
- Deprecation preserves historical records.
- Deprecation cannot silently change running execution snapshots.

### 7.9 Operation recovery flow

Verify:

- Incomplete operations are discovered.
- Original operation identities are preserved.
- Configuration versions are not duplicated.
- Active references are read from authoritative persistence.
- Uncertain activation outcomes remain `UNKNOWN` until reconciled.
- Application reports are reconciled independently.
- Missing authoritative state does not become assumed success.
- Recovery exposes unresolved conditions for diagnostics.

---

## 8. Persistence and Transaction Tests

### 8.1 Configuration repository

Use real SQLite persistence.

Verify:

- Configuration identity persistence.
- Exact version persistence.
- Retrieval of historical versions.
- Immutable version enforcement.
- Scope and project identity constraints.
- Environment identity constraints.
- Schema reference persistence.
- Deterministic pagination.
- Cursor validation.
- Optimistic concurrency.
- Duplicate version rejection.
- Recovery after process restart.

### 8.2 Schema repository

Verify:

- Schema identity and version persistence.
- Schema ownership persistence.
- Compatibility reference persistence.
- Duplicate version rejection.
- Historical schema retrieval.
- Deprecation persistence.
- Referential integrity with configuration versions.

### 8.3 Activation repository

Verify:

- Active reference persistence.
- Activation history persistence.
- Monotonic activation version.
- Expected-version conflict detection.
- Historical activation immutability.
- Environment isolation.
- Project isolation.
- Atomic active-reference and history updates.
- Recovery after restart.

### 8.4 Operation repository

Verify:

- Operation identity persistence.
- Idempotency-key uniqueness within the documented scope.
- Request fingerprint persistence.
- Duplicate operation lookup.
- Incompatible key reuse rejection.
- Operation status transitions.
- Result reference persistence.
- Unknown outcome persistence.
- Recovery after restart.

### 8.5 Transactional consistency

Verify that configuration state, operation metadata and required Event Infrastructure records remain consistent.

Test:

- Successful transaction.
- Failure before persistence.
- Failure during configuration persistence.
- Failure during operation persistence.
- Failure during Event Log persistence.
- Failure during Outbox persistence.
- Explicit transaction rollback.
- Process interruption before commit.
- Process interruption after commit.
- Commit outcome uncertainty.
- Restart after uncertain commit.

The tests must prove that no operation is reported as successful when its required persisted state is absent.

### 8.6 Transaction ownership

Verify that:

- Configuration Management uses the shared EventPublisher contract.
- EventPublisher participates in the producer's transaction.
- EventPublisher does not independently commit or roll back.
- Configuration Management does not create an independent Outbox.
- Domain state and required event publication intent remain transactionally consistent according to Event Infrastructure guarantees.

### 8.7 SQLite-specific behavior

Verify:

- Foreign-key constraints.
- Unique constraints.
- Transaction isolation behavior.
- Concurrent writes.
- Busy/locked database handling.
- Optimistic concurrency.
- Rollback behavior.
- Restart recovery.
- Database integrity after injected failures.

Fakes are insufficient for these guarantees.

---

## 9. Concurrency Tests

### 9.1 Concurrent configuration updates

Verify:

- Two updates based on the same expected version cannot both silently replace the same logical current version.
- A stale update is rejected.
- The winning update remains identifiable.
- The losing update does not modify the winning version.
- Concurrent equivalent requests with the same idempotency key produce one logical result.
- Concurrent requests with incompatible content and the same key are rejected.

### 9.2 Concurrent activation

Verify:

- Two activations using the same expected activation version cannot both claim the same successful transition.
- Only one activation wins the optimistic concurrency check.
- The losing activation does not change the active reference.
- Activation history matches the confirmed active-reference transitions.
- A stale activation cannot overwrite a newer active reference.
- An uncertain activation blocks unsafe retries until reconciled.

### 9.3 Concurrent creation

Verify:

- Concurrent equivalent creation requests are idempotent.
- Concurrent requests cannot create duplicate versions under one logical idempotency identity.
- Unique configuration identities remain unique.
- Concurrent schema registrations cannot overwrite one another.

### 9.4 Concurrent application reports

Verify:

- Duplicate reports are idempotent.
- Reports for different components remain independent.
- A report cannot overwrite another component's report.
- Conflicting reports for the same component and activation are handled deterministically.
- Concurrent reconciliation cannot produce contradictory final state.

### 9.5 Concurrency test execution

Concurrency tests must use synchronization barriers and controlled execution rather than arbitrary sleeps.

The test suite must repeat critical race scenarios enough times to detect non-deterministic implementation defects.

---

## 10. Recovery and Reconciliation Tests

### 10.1 Configuration creation recovery

Verify:

- Interruption before persistence leaves no successful creation result.
- Interruption after commit can be reconciled by operation identity.
- Retry with the same idempotency key does not create another version.
- Incompatible key reuse is rejected.
- Existing historical versions remain unchanged.

### 10.2 Validation recovery

Verify:

- Interrupted validation preserves the original configuration reference.
- Incomplete validation remains distinct from invalid validation.
- A retry does not change the configuration version.
- Validation can be repeated using the same exact schema version.
- Schema evolution does not silently change the semantics of an existing validation result.

### 10.3 Resolution recovery

Verify:

- A partially completed resolution does not produce a successful partial snapshot.
- Exact source references are preserved for reconciliation.
- A source becoming unavailable does not result in an invented default.
- Restart does not substitute a newer source version silently.
- A completed snapshot remains immutable after restart.

### 10.4 Activation recovery

Verify:

- Interruption before activation transaction commit.
- Interruption after activation transaction commit.
- Lost confirmation after successful activation.
- Unknown transaction outcome.
- Event publication failure after domain transaction commit.
- Restart with unresolved activation operation.
- Recovery by querying active reference and activation history.
- No duplicate activation on retry.
- No arbitrary latest-version selection.
- No false application success.

### 10.5 Component application recovery

Verify:

- Component unavailable during application.
- Component application succeeds but report delivery is interrupted.
- Component application fails.
- Component reports an unknown outcome.
- Recovery queries the authoritative component.
- Repeated report submission is idempotent.
- Application uncertainty does not change active-reference identity.
- An unresolved report remains visible.

### 10.6 Startup recovery

After restart, verify that Configuration Management:

1. Loads active references.
2. Verifies exact referenced versions exist.
3. Verifies schema references remain available.
4. Detects incomplete operations.
5. Reconciles uncertain activations.
6. Reconciles application reports.
7. Preserves historical snapshots and versions.
8. Exposes unresolved conditions.
9. Does not activate arbitrary versions.
10. Does not modify running execution snapshots.

### 10.7 Recovery invariants

Across all recovery tests:

- Original operation IDs remain stable.
- Idempotency keys remain stable.
- Historical records are preserved.
- Unknown outcomes remain unknown until evidence is available.
- No retry creates a duplicate logical effect.
- Recovery does not bypass Orchestrator authorization.
- Recovery does not infer human approval.
- Recovery does not retrieve secret values.

---

## 11. Event Infrastructure Integration Tests

Configuration Management must integrate with the shared Event Infrastructure.

Tests must verify:

### 11.1 Event publication

- Configuration version creation publishes `CONFIGURATION_VERSION_CREATED` when required.
- Validation publishes the documented validation outcome event.
- Successful activation publishes `CONFIGURATION_ACTIVATED`.
- Failed activation publishes `CONFIGURATION_ACTIVATION_FAILED` when the failure is a confirmed domain outcome.
- Rollback publishes `CONFIGURATION_ROLLED_BACK`.
- Deprecation publishes `CONFIGURATION_DEPRECATED`.
- Event payloads contain exact configuration and operation references.
- Event payloads do not contain secret values.
- Event envelope follows the shared Event Infrastructure contract.

### 11.2 Transactional Outbox

Verify:

- Configuration state and required Outbox intent are persisted consistently.
- EventPublisher does not commit the producer transaction.
- Rollback removes uncommitted event and Outbox records.
- A committed configuration change cannot silently lose its required publication intent.
- Publication retries preserve event identity.
- Event publication uncertainty is not interpreted as confirmed failure.
- Configuration operations do not implement independent publication retries outside Event Infrastructure.

### 11.3 Consumer behavior

Verify that configuration events:

- Are treated as notifications of persisted facts.
- Do not authorize configuration changes.
- Do not replace authoritative configuration queries.
- Do not cause consumers to assume a component has applied a configuration merely because activation occurred.
- Are processed idempotently by consumers.

### 11.4 Event recovery

Verify:

- Event publication resumes after restart.
- Existing event identities are preserved.
- Duplicate delivery does not duplicate consumer effects.
- Configuration state remains authoritative.
- Event processing uncertainty is handled by Event Infrastructure, not by a parallel Configuration Management mechanism.

---

## 12. Integration Tests with Platform Components

### 12.1 Orchestrator integration

Verify:

- Configuration activation is requested through the authorized platform path.
- Orchestrator authorization is required.
- Configuration Management validates trusted authorization references.
- Agents cannot activate configuration directly.
- Director recommendations do not constitute authorization.
- Recovery and intervention remain coordinated through Orchestrator.
- Configuration Management does not implement independent policy decisions.

### 12.2 ApprovalService integration

Verify:

- Approval requirements are determined by the authorized platform policy.
- Required approval references identify exact approval records.
- Approval decisions are retrieved from the authoritative ApprovalService.
- A pending approval cannot authorize activation.
- A rejected approval cannot authorize activation.
- A changes-requested outcome cannot authorize activation.
- An agent recommendation cannot be treated as a human decision.
- Approval uncertainty is not interpreted as approval.
- ApprovalService remains the owner of approval records.

### 12.3 ModelRegistry integration

Verify:

- Model and provider references are validated through ModelRegistry.
- Exact model references are preserved.
- Nonexistent model references are rejected.
- Incompatible references are rejected.
- ModelRegistry unavailability produces incomplete validation or resolution.
- Configuration Management does not create duplicate model records.
- Configuration Management does not modify model assignments.

### 12.4 ModelSelector integration

Verify:

- Configuration resolution does not perform model selection.
- ModelSelector remains responsible for effective model selection.
- Configuration Management provides only applicable configuration references and values.
- Model selection uses exact references and existing precedence rules.
- Configuration Management does not duplicate ModelSelector fallback or compatibility behavior.

### 12.5 LLMService integration

Verify:

- Provider instance configuration remains owned by LLMService.
- Configuration Management does not instantiate providers.
- Configuration changes are supplied through the documented integration boundary.
- A provider configuration failure is reported by the authoritative component.
- Running LLM requests retain their established execution configuration.
- Configuration Management does not invoke an LLM as part of configuration resolution.

### 12.6 ResourceManager integration

Verify:

- Resource budgets remain owned by ResourceManager.
- Configuration Management delegates resource validation.
- A configuration cannot exceed platform resource restrictions.
- Configuration Management does not reserve resources.
- ResourceManager unavailability does not result in an invented validation success.
- Existing reservations are not modified by configuration activation.

### 12.7 SecretManager integration

Verify:

- Secret references are validated without retrieving secret values.
- Revoked references are not treated as active.
- Configuration snapshots contain no secret values.
- Configuration diagnostics redact secret references where required by policy.
- SecretManager remains the only owner of secret lifecycle.
- Configuration Management cannot create, modify or revoke secrets.
- Historical configuration references cannot restore access to revoked secrets.

### 12.8 ProjectService integration

Verify:

- Project configuration references an existing project.
- Nonexistent projects are rejected.
- Project identity remains consistent across configuration creation and retrieval.
- Configuration Management does not create or modify projects.
- Project selection is not confused with project configuration activation.
- Cross-project access is rejected.

### 12.9 ExecutionController and AgentManager integration

Verify:

- An execution receives the exact effective configuration snapshot selected for that execution.
- The snapshot identity and source references remain traceable.
- Changes to active configuration do not alter an already-running execution snapshot.
- A subsequent execution can resolve a newer active configuration.
- AgentManager does not retrieve arbitrary configuration directly from repositories.
- Configuration Management does not control execution lifecycle.
- Execution recovery preserves the original configuration snapshot association.

---

## 13. Security Tests

### 13.1 Secret protection

Verify:

- Secret values are rejected from ordinary configuration input.
- Secret values cannot be persisted in configuration versions.
- Secret values cannot appear in effective snapshots.
- Secret values cannot appear in validation issues.
- Secret values cannot appear in comparison results.
- Secret values cannot appear in events.
- Secret values cannot appear in logs or diagnostics.
- Secret references are not resolved into secret values by Configuration Management.
- Revoked secrets cannot be made usable by activating an old configuration version.
- Secret-like values are redacted from error messages.

Use synthetic secret values and recognizable test markers to detect accidental disclosure.

### 13.2 Authorization boundaries

Verify:

- Unauthenticated operations are rejected where authentication is required.
- Unauthorized project access is rejected.
- Unauthorized schema registration is rejected.
- Unauthorized activation is rejected.
- Agent identity cannot impersonate a human approver.
- Arbitrary authorization-reference strings are not accepted as proof of authorization.
- An event payload cannot grant authorization.
- Configuration Management cannot bypass Orchestrator policy.
- Recovery cannot create new authorization.

### 13.3 Environment isolation

Verify:

- DEVELOPMENT configuration cannot be used implicitly in PRODUCTION.
- TEST configuration cannot access production-only references.
- Environment-specific source references are validated.
- A project cannot change the platform environment.
- Environment-specific activation histories remain separate.
- Cross-environment references are rejected unless explicitly permitted by policy.
- Secret references are subject to environment authorization.

### 13.4 Input and parsing security

Verify:

- YAML parsing uses safe mechanisms.
- Arbitrary code execution is impossible through configuration input.
- Recursive or excessively nested input is rejected within configured limits.
- Oversized configuration is rejected.
- Invalid encodings are rejected.
- Malformed external references are rejected.
- Path traversal strings cannot escape controlled storage boundaries.
- Unsupported object types cannot enter configuration values.
- Configuration expressions are not evaluated as executable code.
- Untrusted configuration cannot change authorization policy.

### 13.5 Diagnostic security

Verify:

- Public errors use generic safe messages where required.
- Internal diagnostics preserve useful error codes.
- Secret values are redacted.
- Credentials are never logged.
- Physical storage paths are not exposed through public contracts.
- Sensitive provider connection details are not exposed.
- Correlation and operation IDs remain available for authorized diagnostics.

---

## 14. Architecture and Responsibility Boundary Tests

Architecture tests must verify that:

1. ConfigurationManager depends on abstractions rather than concrete SQLite or filesystem implementations.
2. Public contracts do not expose database connections or SQL statements.
3. Public contracts do not expose physical filesystem paths.
4. Configuration Management does not import or depend directly on provider SDKs.
5. Configuration Management does not instantiate LLM providers.
6. Configuration Management does not implement model selection.
7. Configuration Management does not duplicate AgentRegistry records.
8. Configuration Management does not duplicate ModelRegistry records.
9. Configuration Management does not own resource budgets.
10. Configuration Management does not own secret values.
11. Configuration Management does not create or modify projects.
12. Configuration Management does not authorize operations.
13. Configuration Management does not decide human approval outcomes.
14. Configuration Management uses the shared EventPublisher abstraction.
15. Configuration Management does not create a parallel Event Log or Outbox.
16. Configuration resolution does not bypass source-owner contracts.
17. Semantic validation is delegated to authoritative components.
18. The Orchestrator remains the activation authority.
19. Effective snapshots are immutable and independent of subsequent configuration changes.
20. Configuration Management does not modify running execution state.

These tests should use import-boundary checks, dependency graph inspection and focused architectural assertions.

---

## 15. System Tests

### 15.1 Complete configuration creation and activation

Scenario:

1. Create a platform configuration.
2. Create a project configuration.
3. Register and reference exact schemas.
4. Validate both configurations.
5. Resolve the effective configuration.
6. Verify source provenance.
7. Request activation through Orchestrator.
8. Verify applicable human approval.
9. Activate the exact configuration version.
10. Verify active-reference persistence.
11. Verify activation event publication.
12. Verify component application reporting.
13. Retrieve activation history.

Expected result:

- Exact configuration versions are preserved.
- Effective configuration follows documented precedence.
- Platform restrictions remain enforced.
- Activation requires authorization.
- Activation and application statuses remain distinct.
- Events contain no secret values.
- All operations are traceable.

### 15.2 Configuration update while an execution is running

Scenario:

1. Resolve and create an effective snapshot for an execution.
2. Start the execution using that snapshot.
3. Create a new configuration version.
4. Validate the new version.
5. Activate the new version.
6. Start another execution.
7. Compare both execution snapshots.

Expected result:

- The first execution retains its original snapshot.
- The second execution resolves the newly active configuration.
- Neither snapshot is modified retroactively.
- Both snapshots retain exact source and schema references.

### 15.3 Invalid project override

Scenario:

1. Create platform configuration with a mandatory security restriction.
2. Create project configuration attempting to weaken that restriction.
3. Validate the project configuration.
4. Attempt resolution.

Expected result:

- The prohibited override is rejected or the mandatory platform restriction remains effective according to the schema policy.
- No effective snapshot may weaken the platform restriction.
- The invalid configuration cannot be activated.

### 15.4 Semantic dependency unavailable

Scenario:

1. Create configuration containing a ModelRegistry reference.
2. Make ModelRegistry unavailable.
3. Request semantic validation.
4. Attempt activation.

Expected result:

- Validation is `INCOMPLETE` or otherwise reports the documented unavailable dependency outcome.
- The configuration is not considered valid for activation.
- No successful activation occurs.
- The original configuration version remains unchanged.

### 15.5 Activation outcome uncertain

Scenario:

1. Submit an authorized activation request.
2. Persist the activation transaction.
3. Simulate loss of confirmation.
4. Restart Configuration Management.
5. Reconcile the original operation.
6. Retrieve active reference and activation history.

Expected result:

- The original operation ID is preserved.
- The authoritative active reference determines the outcome.
- No duplicate activation is created.
- No arbitrary version is selected.
- Uncertainty remains visible until sufficient evidence exists.

### 15.6 Component application failure

Scenario:

1. Activate a valid configuration version.
2. Simulate one affected component failing to apply it.
3. Record the component application report.
4. Query activation and application status.
5. Reconcile the component state.

Expected result:

- The active reference remains identifiable.
- The component application failure remains separate.
- No global application success is claimed.
- Recovery does not silently activate another version.
- The issue remains diagnosable.

### 15.7 Secret revocation after activation

Scenario:

1. Create a configuration referencing an active secret.
2. Validate and activate the configuration.
3. Revoke the referenced secret through SecretManager.
4. Retrieve the historical configuration and snapshot.
5. Attempt a new authorized use of the revoked secret.

Expected result:

- Historical configuration references remain available.
- Secret values are never exposed.
- The revoked secret is not restored by historical configuration.
- New secret use is rejected by the authoritative SecretManager flow.
- Configuration Management does not modify secret lifecycle.

### 15.8 Recovery after event publication interruption

Scenario:

1. Create or activate a configuration.
2. Commit domain state and Outbox intent.
3. Interrupt event publication.
4. Restart Event Infrastructure.
5. Resume publication.
6. Deliver the event to a test consumer.

Expected result:

- Configuration state remains correct.
- Event identity is preserved.
- Publication resumes through shared Event Infrastructure.
- Duplicate delivery does not duplicate consumer effects.
- Configuration Management does not implement a parallel publication mechanism.

---

## 16. Performance and Resource Tests

The MVP does not require large-scale distributed configuration performance.

Tests should nevertheless establish reasonable local operating characteristics.

Verify:

- Retrieval of one exact configuration version.
- Retrieval of active configuration references.
- Resolution with a small number of configuration layers.
- Resolution with nested mappings.
- Validation of representative configuration sizes.
- Comparison of two versions.
- Pagination over configuration history.
- Concurrent read operations.
- Concurrent activation attempts.
- Startup recovery with a representative number of historical versions.

Measure:

- Resolution latency.
- Validation latency.
- Snapshot creation latency.
- SQLite query latency.
- Activation transaction duration.
- Memory consumption during parsing and merging.

Performance tests must use deterministic fixtures and should not impose arbitrary production targets before the platform's resource budget and operational requirements are established.

The implementation must enforce configured limits for:

- Configuration size.
- Nesting depth.
- Collection size.
- Schema size.
- Number of resolution layers.
- Page size.

---

## 17. Test Execution and Quality Gates

### 17.1 Development gates

During development:

- Run relevant unit tests after each behavior change.
- Run contract tests after public interface changes.
- Run component tests after orchestration changes.
- Run persistence tests after repository or transaction changes.
- Run security tests after parsing, redaction or authorization changes.

### 17.2 Pull request gates

A change affecting Configuration Management must pass:

- Contract tests.
- Unit tests.
- Component tests.
- Relevant persistence tests.
- Relevant architecture tests.
- Relevant security tests.

### 17.3 Release gates

Before considering Configuration Management ready for integration:

- All mandatory contract tests pass.
- All critical versioning invariants pass.
- All precedence and merge tests pass.
- All activation authorization tests pass.
- All SQLite transaction tests pass.
- All critical concurrency tests pass.
- All recovery tests pass.
- All secret-protection tests pass.
- Event Infrastructure integration tests pass.
- Platform ownership boundary tests pass.
- System workflows pass.

No unresolved critical test failure involving authorization, secret exposure, configuration immutability, activation consistency or recovery may be accepted.

### 17.4 Test reporting

Test reports should identify:

- Test ID.
- Test level.
- Contract or invariant covered.
- Result.
- Failure reason.
- Related component or dependency.
- Relevant operation and correlation IDs where applicable.

Flaky tests must be investigated rather than repeatedly rerun until they pass.

---

## 18. Implementation Risks and Test Priorities

The following areas deserve particular attention during implementation.

### 18.1 Merge semantics

Implicit merge behavior is a major source of configuration defects.

Tests must be written before implementation of the resolver's merge algorithm.

The schema must explicitly determine:

- Whether a nested mapping is mergeable.
- Whether a scalar can be overridden.
- Whether a list is replaced.
- Whether null is meaningful.
- Whether an unknown field is permitted.

### 18.2 Platform restrictions

A configuration resolver must never treat all precedence layers as equivalent.

Mandatory platform restrictions require separate verification from ordinary platform defaults.

Tests must prove that lower-precedence values cannot weaken these restrictions.

### 18.3 Snapshot provenance

An effective snapshot is only useful for reproducibility if its source references are exact and complete.

Tests must verify that every applied source and schema version is recorded and remains retrievable.

### 18.4 Activation and application

Activation and component application are different operations.

Tests must ensure that:

- An active reference can be confirmed independently.
- Component application is reported independently.
- A failed application does not rewrite activation history.
- An unknown application outcome is not treated as success.
- Recovery does not silently change active configuration.

### 18.5 Delegated validation

Configuration Management must not duplicate component-specific validation.

Tests should verify that semantic validation is delegated to the correct owner and that dependency failures produce incomplete outcomes rather than invented success.

### 18.6 Secret protection

Secret leakage can occur through validation issues, comparison results, snapshots, events and diagnostics.

Security tests must cover every output path, not only configuration persistence.

### 18.7 Transaction and recovery boundaries

Configuration state, operation state and Event Infrastructure records must remain consistent according to their shared contracts.

Tests must distinguish:

- A known transaction failure.
- A confirmed successful commit.
- An uncertain commit outcome.
- A successful activation with failed event publication.
- A successful activation with failed component application.

These cases must not collapse into one generic failure status.

---

## 19. Open Test Design Considerations

The following details must be finalized during implementation design:

1. Exact configuration version-number generation and ordering.
2. Canonical serialization and request fingerprint rules.
3. Schema representation and validation-library behavior.
4. Exact schema compatibility rules.
5. Precise semantics for configuration version status updates after validation.
6. Whether configuration resolution captures source references atomically or uses explicit source-version snapshots.
7. Exact handling of multiple component application reports and partial application.
8. The idempotency scope for configuration creation, update and activation.
9. Exact authorization-reference verification mechanism.
10. The retention policy for historical snapshots, versions and schema records.

These details must be resolved without weakening the approved architecture or interface guarantees.

---

## 20. Related Documents

This test strategy depends on:

- `docs/03-architecture/configuration-management-design.md`
- `docs/04-specifications/configuration-management-interface.md`
- `docs/03-architecture/components.md`
- `docs/04-specifications/event-infrastructure-interface.md`
- `docs/05-quality/event-infrastructure-test-strategy.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/model-registry-interface.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/04-specifications/project-service-interface.md`

The tests must also follow shared platform contracts for authorization, errors, transactions, persistence, observability and event publication.

---

## 21. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial Configuration Management test strategy |

---

**End of document**