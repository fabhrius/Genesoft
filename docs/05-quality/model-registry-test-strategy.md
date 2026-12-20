# ModelRegistry — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** ModelRegistry Test Strategy  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/05-quality/model-registry-test-strategy.md`

---

## 1. Purpose

This document defines the testing strategy for `ModelRegistry`.

It establishes the test scope, test levels, scenarios, expected behavior and acceptance criteria required to verify that the component conforms to its approved architecture and public interface.

The strategy is based on:

- `docs/03-architecture/model-registry-design.md`
- `docs/04-specifications/model-registry-interface.md`

The objective is to verify that ModelRegistry provides a reliable, versioned and auditable catalog of providers, models, capabilities and agent-model assignments.

Testing must also demonstrate that ModelRegistry preserves its architectural boundaries and does not assume responsibilities belonging to other platform components.

## 2. Testing Objectives

The test suite must verify that:

1. Provider definitions can be registered and queried correctly.
2. Model definitions can be registered with valid provider references.
3. Capability definitions and evidence levels are preserved correctly.
4. Agent-model assignments are validated and stored consistently.
5. Definitions are immutable after registration.
6. Historical versions remain addressable.
7. Validation applies to exact resource versions.
8. Validation does not imply approval or activation.
9. Lifecycle operations respect applicable transition rules and authorization.
10. Idempotency prevents duplicate administrative operations.
11. Concurrent operations cannot create inconsistent catalog state.
12. Queries return correct and stable results.
13. Pagination does not lose or duplicate entries under its documented consistency model.
14. Events and audit records are persisted reliably.
15. Unknown operation outcomes are handled without unsafe repetition.
16. Sensitive information is not exposed.
17. ModelSelector can consume catalog information through public contracts.
18. ModelRegistry does not execute inference, select models or manage runtime provider availability.

## 3. Test Scope

### 3.1 Included

The test scope includes:

- Public facade operations.
- Provider registration and queries.
- Model registration and queries.
- Capability registration and queries.
- Agent-model assignment creation and queries.
- Structural and semantic validation.
- Validation reports.
- Lifecycle operations.
- Version references and historical definitions.
- Idempotency.
- Optimistic concurrency.
- Persistence and transaction boundaries.
- Event publishing and Transactional Outbox.
- Audit and traceability.
- Authorization boundaries.
- Error normalization.
- Recovery and uncertain outcomes.
- Integration with ModelSelector and relevant platform contracts.
- Performance and resilience within MVP requirements.

### 3.2 Excluded

The following responsibilities are outside ModelRegistry and must not be implemented or tested as its own behavior:

- LLM inference.
- Provider request execution.
- Real-time provider availability monitoring.
- Runtime health checks.
- Model selection for agent invocations.
- Model fallback execution.
- Resource reservation.
- Secret retrieval.
- Agent execution.
- Tool execution.
- Dynamic provider plugin loading.

Tests may verify that ModelRegistry correctly references or delegates to the corresponding external contracts, but must not duplicate their internal test suites.

## 4. Test Levels

### 4.1 Unit Tests

Unit tests verify individual validation rules, internal services and domain behavior.

They must:

- Avoid SQLite and external services.
- Use controlled repositories and dependency doubles.
- Test valid and invalid inputs.
- Verify immutable results.
- Verify exact version references.
- Verify error classification.

### 4.2 Component Integration Tests

Component integration tests verify the interaction between ModelRegistry and its internal repositories, operation tracking, validation persistence and event publishing.

They use the real persistence implementation where appropriate.

The initial persistence implementation is SQLite.

### 4.3 Contract Tests

Contract tests verify that:

- Public methods conform to the approved interface.
- Request and result structures follow their declared types.
- Returned definitions preserve exact versions.
- Errors conform to the platform error contract.
- ModelSelector can consume the information exposed by ModelRegistry.

Contract tests must detect accidental changes to public behavior.

### 4.4 System Integration Tests

System tests verify ModelRegistry within the platform, including its interaction with:

- Orchestrator.
- ModelSelector.
- AgentRegistry or the applicable agent-definition contract.
- Adapter registry contracts.
- ApprovalService.
- EventPublisher and Event Log.
- ConfigurationValidator.
- SecretManager boundaries.

The tests must use the real public contracts of these components or controlled contract-compatible test doubles.

### 4.5 Performance and Resilience Tests

These tests verify catalog behavior under representative load, concurrent administrative operations, persistence interruptions and recovery conditions.

They must not assume distributed deployment or database infrastructure beyond the MVP architecture.

## 5. Test Environment and Test Doubles

### 5.1 Required test doubles

The following test doubles should be available:

- `FakeProviderRepository`
- `FakeModelRepository`
- `FakeCapabilityRepository`
- `FakeAgentModelAssignmentRepository`
- `FakeRegistryOperationRepository`
- `FakeValidationReportRepository`
- `FakeEventPublisher`
- `FakeAuthorizationContext`
- `FakeAgentRegistry`
- `FakeAdapterRegistry`
- `FakeApprovalService`
- `FakeClock`
- `FakeIdentifierGenerator`

Test doubles must preserve the relevant contract behavior.

They must not introduce assumptions that are absent from the approved interfaces.

### 5.2 Integration environment

The integration environment should include:

- Temporary SQLite database.
- Real repository implementations.
- Real transaction handling.
- Real Outbox persistence.
- Controlled event consumer or publisher test adapter.
- Deterministic clock and identifier generation where needed.

Tests must be isolated and must not depend on production catalog data.

### 5.3 External provider independence

Unit and ordinary component integration tests must not require Ollama, OpenAI or another external LLM provider.

Provider integration tests are not part of ModelRegistry's core suite because the registry does not execute provider requests.

A provider or adapter reference can be tested using a contract-compatible registry double.

## 6. Provider Registration Tests

### 6.1 Valid registration

Verify that a valid provider definition can be registered.

Test cases:

- Register a provider with all required fields.
- Register a provider with optional configuration fields omitted.
- Preserve provider type and adapter reference.
- Preserve adapter version.
- Preserve supported feature declarations.
- Return a valid operation identifier.
- Persist the exact definition version.
- Retrieve the registered definition through `get_provider`.

### 6.2 Structural validation

Verify rejection of:

- Empty provider identifier.
- Empty version.
- Missing provider name.
- Missing provider type.
- Missing adapter identifier.
- Missing adapter version.
- Invalid configuration schema.
- Invalid feature declarations.
- Invalid lifecycle status.
- Invalid field types.

The registry must return a normalized validation error and must not persist an invalid definition.

### 6.3 Adapter compatibility

Verify:

- Adapter reference exists.
- Exact adapter version is available.
- Provider type is compatible with the adapter.
- Unsupported adapter versions are rejected.
- Missing adapter references produce an explicit error.
- Adapter registry unavailability is reported as a dependency failure.

ModelRegistry must not instantiate the adapter or execute provider requests.

### 6.4 Duplicate registration

Verify:

- Registering a new provider identity succeeds.
- Registering an existing identity with a new version follows version rules.
- Registering the same exact version with identical content and a repeated idempotency key returns the original operation.
- Registering the same exact version with conflicting content is rejected.
- A failed registration does not leave a partially persisted provider.

## 7. Model Registration Tests

### 7.1 Valid registration

Verify:

- A model can be registered against an existing provider version.
- The exact provider version is preserved.
- `model_id` and `model_identifier` remain distinct.
- Model capabilities are stored.
- Context and output limits are preserved.
- Supported parameters are preserved.
- Technical characteristics are preserved.
- The exact model version can be retrieved.

### 7.2 Provider reference validation

Verify rejection when:

- Provider does not exist.
- Provider version does not exist.
- Provider reference is malformed.
- Provider definition is incompatible.
- Provider is in a lifecycle state that prevents new model registration under the applicable policy.

The model must never be silently associated with another provider version.

### 7.3 Model definition validation

Verify rejection of:

- Empty model identifier.
- Empty version.
- Missing provider reference.
- Missing provider-specific model identifier.
- Invalid context window.
- Invalid output limit.
- Invalid parameter definitions.
- Invalid capability references.
- Inconsistent technical characteristics.

Optional technical information must remain optional. The registry must not invent missing values.

### 7.4 Model identity and versioning

Verify:

- Different logical model identifiers can coexist.
- Different versions of the same logical model can coexist.
- Exact version queries return the requested version.
- A semantic change requires a new version.
- Existing definitions cannot be overwritten.
- Historical versions remain retrievable.
- Registration conflicts are detected atomically under concurrency.

## 8. Capability Tests

### 8.1 Capability registration

Verify:

- Valid capability registration succeeds.
- Identifier, name, description and version are preserved.
- Lifecycle status is preserved.
- Duplicate exact versions are handled correctly.
- Conflicting definitions are rejected.

### 8.2 Capability reference validation

Verify:

- Existing active capabilities can be referenced.
- Unknown capabilities are rejected.
- Deprecated capabilities follow the applicable compatibility policy.
- A model cannot silently reference a different capability.
- Multiple capability references are preserved without duplication or unintended transformation.

### 8.3 Capability evidence

Verify the three evidence levels:

- `DECLARED`
- `VERIFIED`
- `ESTIMATED`

For each level, verify that:

- The evidence level is preserved.
- Optional verification metadata is preserved.
- Missing verification metadata does not cause an invalid automatic promotion.
- A declared capability is not treated as verified.
- An estimated capability is not treated as verified.
- Verification metadata remains associated with the exact model and tested provider/adapter versions.

A later verification must not rewrite historical validation or evidence records.

## 9. Assignment Tests

### 9.1 Valid assignment creation

Verify:

- Platform-scope assignment creation.
- Agent-scope assignment creation.
- Task-scope assignment creation when the configured task identity contract is available.
- Exact model reference preservation.
- Priority preservation.
- Configuration preservation.
- Assignment version preservation.
- Correct operation result.

### 9.2 Scope validation

Verify:

- Platform scope rejects agent-specific fields.
- Agent scope requires a valid agent reference.
- Task scope requires the task identity required by the applicable platform contract.
- Inconsistent scope-specific fields are rejected.
- Unknown scope values are rejected.

Tests must not invent a task identity representation that is not established by the platform contract.

### 9.3 Model reference validation

Verify:

- Existing exact model versions are accepted when eligible.
- Missing model references are rejected.
- Deprecated models follow the applicable assignment policy.
- Incompatible model configurations are rejected.
- Model references are not silently upgraded to newer versions.

### 9.4 Assignment configuration

Verify:

- Valid configuration is preserved.
- Unsupported parameters are rejected.
- Invalid parameter values are rejected.
- Configuration does not contain or expose secrets.
- Assignment priority is validated.
- Assignment creation does not itself grant model execution authorization.

### 9.5 Assignment query

Verify:

- Exact assignment retrieval.
- Missing assignment behavior.
- Version-specific retrieval.
- Search by scope.
- Search by agent.
- Search by task classification where defined.
- Search by lifecycle status.
- Pagination.
- No accidental inclusion of unauthorized assignments.

## 10. Query and Pagination Tests

### 10.1 Provider queries

Verify:

- Existing provider retrieval.
- Exact version retrieval.
- Missing provider result.
- Invalid query behavior.
- Correct lifecycle status.
- Historical version retrieval.

### 10.2 Model queries

Verify:

- Existing model retrieval.
- Exact version retrieval.
- Missing model result.
- Search by provider.
- Search by required capabilities.
- Search by status.
- Deprecated inclusion policy.
- Exact version references in search results.

### 10.3 Capability queries

Verify:

- Active capability retrieval.
- Deprecated capability filtering.
- Inclusion of deprecated capabilities when requested.
- Empty catalog behavior.
- Pagination and cursor behavior.

### 10.4 Pagination

Verify:

- Default page size.
- Maximum allowed page size.
- Invalid page size.
- First page.
- Intermediate page.
- Final page.
- Empty result.
- Invalid cursor.
- Cursor from another query.
- Stable ordering.
- No duplicate entries between pages under the documented consistency model.
- No missing entries when the catalog remains unchanged.

Concurrent catalog changes must follow the documented pagination consistency model. Tests must not assume snapshot isolation unless explicitly implemented.

## 11. Validation Tests

### 11.1 Provider validation

Verify:

- Valid provider version.
- Missing provider.
- Missing exact version.
- Invalid adapter reference.
- Incompatible adapter.
- Invalid configuration schema.
- Incomplete validation when a required check cannot run.
- Failed validation when a required check fails.

### 11.2 Model validation

Verify:

- Valid model and provider references.
- Missing provider version.
- Missing capability reference.
- Invalid technical limits.
- Invalid parameter definitions.
- Incompatible provider/model combination.
- Incomplete validation when evidence is unavailable.
- Failed validation when a mandatory check fails.

### 11.3 Assignment validation

Verify:

- Valid model reference.
- Invalid scope.
- Missing agent reference.
- Invalid task identity under the configured contract.
- Incompatible configuration.
- Invalid priority.
- Incomplete validation when a dependency cannot provide required information.

### 11.4 Validation reports

Verify:

- A report is created for the exact resource version.
- Every check has a valid status.
- `PASSED`, `FAILED` and `INCOMPLETE` are distinguished.
- Skipped and not-applicable checks are represented correctly.
- Report identifiers are unique.
- Report timestamps and validator versions are preserved.
- Reports are immutable.
- A new validation creates a new report.
- A report cannot be reused for another resource version.
- A failed or incomplete report cannot satisfy activation requirements that require successful validation.

### 11.5 Validation and activation separation

Verify explicitly:

- Successful validation does not activate a definition.
- Successful validation does not imply human approval.
- Validation does not modify lifecycle status beyond the transition explicitly authorized by the lifecycle rules.
- An agent-generated recommendation cannot replace approval.
- A validation report for one version cannot authorize another version.

## 12. Lifecycle Tests

### 12.1 Lifecycle state validation

Verify that only supported lifecycle values can be persisted.

Verify that provider and model definitions preserve their independent lifecycle states.

Verify that capability and assignment lifecycle values conform to their respective contracts.

### 12.2 Lifecycle transitions

Verify valid and invalid transitions according to the approved lifecycle transition policy.

The implementation must define the exact transition matrix before these tests become executable acceptance tests.

Until that matrix is approved, tests must verify:

- Invalid status values are rejected.
- Illegal transitions are not silently accepted.
- State changes are atomic.
- Concurrent transitions cannot produce inconsistent results.
- Historical state and audit information remain available.

### 12.3 Activation

Verify:

- Activation of an eligible exact version.
- Activation after successful validation.
- Activation with required approval.
- Activation without required approval is rejected.
- Approval for another version is rejected.
- Approval for another resource is rejected.
- Invalid approval reference is rejected.
- Missing required validation is rejected.
- Concurrent activation requests are handled consistently.
- Activation result is auditable.

### 12.4 Deprecation

Verify:

- Deprecation of an eligible exact version.
- Reason is required and persisted.
- Deprecation is idempotent.
- Invalid deprecation transitions are rejected.
- Historical references remain retrievable.
- New selection eligibility is no longer granted to deprecated definitions.
- Existing execution snapshots are not modified.
- Deprecating a model does not automatically deprecate its provider.
- Deprecating a provider does not rewrite associated model definitions.

### 12.5 Lifecycle independence

Verify that provider, model and capability lifecycle states are independent where defined.

A provider lifecycle change must not silently rewrite model lifecycle states.

A model lifecycle change must not silently rewrite assignment history.

## 13. Idempotency Tests

### 13.1 Registration idempotency

Verify:

- Same key and same request returns the original operation.
- Same key and different request returns `IDEMPOTENCY_CONFLICT`.
- Concurrent duplicate registrations do not create duplicate definitions.
- A completed operation is returned without repeating the mutation.

### 13.2 Validation idempotency

Verify:

- Repeated equivalent requests resolve to the same logical operation.
- A changed request fingerprint conflicts.
- An unknown outcome is not automatically repeated.
- A completed validation report is not overwritten.

### 13.3 Assignment and lifecycle idempotency

Verify idempotency for:

- Assignment creation.
- Activation.
- Deprecation.

Verify that retrying a request after a lost response does not create a second assignment or duplicate lifecycle event.

### 13.4 Operation status

Verify all operation statuses:

- `PENDING`
- `IN_PROGRESS`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

Verify that `get_operation` returns the latest persisted state.

Verify that an unknown operation outcome is not reported as a confirmed failure.

## 14. Concurrency Tests

### 14.1 Concurrent registration

Verify:

- Two identical registration requests with the same idempotency key.
- Two identical registration requests with different keys.
- Two conflicting definitions for the same exact version.
- Concurrent registration of different versions.
- Concurrent registration of different providers.

No concurrent operation may create conflicting definitions or violate uniqueness.

### 14.2 Concurrent lifecycle changes

Verify:

- Two simultaneous activation requests.
- Activation and deprecation racing on the same version.
- Concurrent lifecycle updates from stale snapshots.
- Optimistic concurrency conflict handling.
- Atomic persistence of the final valid state.

### 14.3 Concurrent assignment operations

Verify:

- Concurrent creation of assignments in different scopes.
- Concurrent creation of conflicting assignments.
- Concurrent updates or lifecycle changes where supported.
- No unintended overwrite of existing assignments.

The tests must not assume an assignment uniqueness rule that has not been established by the approved policy.

### 14.4 Concurrent queries

Verify that catalog reads do not expose partially persisted definitions.

A reader must observe a consistent persisted state according to the repository transaction model.

## 15. Persistence and Transaction Tests

### 15.1 Repository behavior

Verify:

- Provider persistence and retrieval.
- Model persistence and retrieval.
- Capability persistence and retrieval.
- Assignment persistence and retrieval.
- Version uniqueness.
- Exact reference lookup.
- Historical record preservation.
- Query filtering.
- Pagination.
- Transaction rollback.

### 15.2 Atomic operations

Verify that each administrative operation persists its related state consistently.

Examples:

- Provider registration and audit information.
- Model registration and audit information.
- Assignment creation and audit information.
- Lifecycle transition and audit information.
- State change and corresponding Outbox event.

### 15.3 Failure injection

Inject failures:

- Before transaction start.
- During validation.
- During persistence.
- Before Outbox insertion.
- During transaction commit.
- After commit but before returning the result.

Verify that no operation leaves partially committed state.

If the commit outcome cannot be determined, the operation must be represented as `UNKNOWN` until reconciliation.

### 15.4 SQLite constraints

Verify:

- Unique resource identity/version constraints.
- Referential integrity.
- Transaction isolation behavior.
- Concurrent write handling.
- Correct rollback behavior.
- Repository error normalization.

Tests must verify database constraints without coupling public contracts to SQLite-specific exception types.

## 16. Events and Outbox Tests

### 16.1 Event creation

Verify expected event categories for:

- Provider registration.
- Model registration.
- Capability registration.
- Assignment creation.
- Provider validation.
- Model validation.
- Assignment validation.
- Definition activation.
- Definition deprecation.

Only events corresponding to committed operations may become publishable.

### 16.2 Event content

Verify that events include:

- Event identity.
- Event type.
- Exact resource reference.
- Resource version.
- Operation identifier.
- Correlation identifier.
- Causation identifier where applicable.
- Timestamp.
- Contract/schema version according to the platform event envelope.

Verify that events do not contain:

- Credentials.
- API keys.
- Secret values.
- Sensitive provider configuration.
- Unnecessary personal information.

### 16.3 Transactional Outbox

Verify:

- State and Outbox record are committed atomically.
- Rollback removes both uncommitted state and uncommitted event.
- Publisher failure does not lose the event.
- Repeated publication is safe for idempotent consumers.
- Event ordering follows the platform's applicable aggregate ordering rules.
- A committed operation cannot produce duplicate logical events because of a repeated request.

### 16.4 Event failure and recovery

Verify:

- Outbox records remain pending after publication failure.
- Publication can resume after restart.
- Already published records are not treated as new business operations.
- Event delivery failure does not reverse a committed registry operation.

## 17. Audit and Traceability Tests

Verify that administrative operations preserve:

- Trusted actor identity.
- Actor type.
- Project context where applicable.
- Operation identifier.
- Exact resource reference.
- Previous and resulting lifecycle state where applicable.
- Timestamp.
- Correlation identifier.
- Causation identifier.
- Validation report reference.
- Approval reference when applicable.

Verify:

- Audit records are not silently modified.
- Failed operations are traceable where the platform audit policy requires it.
- Repeated idempotent requests do not create misleading duplicate business changes.
- An actor identity supplied only as untrusted request data is not accepted as authoritative.
- Sensitive values are excluded from audit records.

## 18. Authorization and Security Tests

### 18.1 Administrative authorization

Verify that administrative operations reject:

- Missing trusted context.
- Invalid trusted context.
- Unauthorized actor.
- Unauthorized project scope.
- Unauthorized resource scope.
- Attempts to impersonate another actor through request data.

The registry's defense-in-depth validation does not replace Orchestrator authorization.

### 18.2 Read authorization

Verify that catalog queries respect the applicable platform read-access policy.

Test:

- Authorized provider query.
- Unauthorized provider query.
- Authorized model query.
- Unauthorized model query.
- Unauthorized assignment search.
- Cross-project or cross-scope access attempts where applicable.

### 18.3 Secret protection

Verify that:

- Provider definitions do not contain secret values.
- Configuration schemas are not confused with configuration secrets.
- Error messages do not expose credentials.
- Validation reports do not expose secrets.
- Audit records do not expose secrets.
- Events do not expose secrets.
- Query results do not expose secret values.
- Logs do not expose secret values.

### 18.4 Input robustness

Verify handling of:

- Oversized identifiers.
- Malformed version strings.
- Invalid mappings.
- Unexpected nested structures.
- Unsupported values.
- Invalid cursor values.
- Malformed references.
- Unexpected serialization values.

Invalid input must fail safely and must not corrupt catalog state.

## 19. Error Handling Tests

Verify that public methods return or expose the expected normalized errors.

Important cases include:

- `PROVIDER_NOT_FOUND`
- `MODEL_NOT_FOUND`
- `CAPABILITY_NOT_FOUND`
- `ASSIGNMENT_NOT_FOUND`
- `DUPLICATE_DEFINITION`
- `INVALID_DEFINITION`
- `INVALID_REFERENCE`
- `INCOMPATIBLE_PROVIDER`
- `INCOMPATIBLE_MODEL`
- `INVALID_LIFECYCLE_TRANSITION`
- `VALIDATION_FAILED`
- `APPROVAL_REQUIRED`
- `APPROVAL_INVALID`
- `VERSION_CONFLICT`
- `IDEMPOTENCY_CONFLICT`
- `OPERATION_IN_PROGRESS`
- `OPERATION_OUTCOME_UNKNOWN`
- `UNAUTHORIZED`
- `DEPENDENCY_UNAVAILABLE`
- `INTERNAL_ERROR`

For each applicable error, verify:

- Stable error code.
- Appropriate generic message.
- No sensitive information leakage.
- Correct operation state.
- No unintended mutation.
- Correct correlation and traceability information.

The test suite must distinguish a valid query returning no resource from an invalid query or an access failure.

## 20. Recovery Tests

### 20.1 Interrupted operations

Verify recovery when the process stops:

- Before an operation is persisted.
- After operation creation.
- During validation.
- During resource persistence.
- After state commit but before response delivery.
- After Outbox commit but before publication.

### 20.2 Unknown outcomes

Verify:

- An operation whose commit outcome is uncertain becomes `UNKNOWN`.
- The operation remains queryable.
- The registry does not repeat the mutation blindly.
- Reconciliation can establish whether the operation committed.
- A confirmed committed operation returns its persisted result.
- A confirmed uncommitted operation can be handled according to the idempotency policy.
- Reconciliation does not create duplicate events.

### 20.3 Dependency interruption

Verify behavior when:

- A repository becomes unavailable.
- Adapter registry is unavailable during validation.
- AgentRegistry is unavailable during assignment validation.
- ApprovalService is unavailable during activation.
- Event publication is unavailable.

A dependency failure must not be represented as a successful operation.

## 21. ModelSelector Integration Tests

These tests verify the public interaction between ModelRegistry and ModelSelector.

Verify:

1. ModelSelector can retrieve exact provider and model definitions.
2. ModelSelector can retrieve applicable assignments.
3. Assignment scope and priority are preserved.
4. ModelSelector receives exact model and provider versions.
5. Capability evidence is preserved.
6. Deprecated definitions are identifiable.
7. Missing model references are reported correctly.
8. Invalid assignments are not silently accepted.
9. Historical definitions remain retrievable for existing selection references.
10. ModelRegistry does not make the selection decision.
11. ModelRegistry does not resolve assignment precedence.
12. ModelRegistry does not perform runtime fallback.

A successful integration test must demonstrate that ModelSelector can perform its responsibilities using the public ModelRegistry contract without direct repository access.

## 22. Other Platform Integration Tests

### 22.1 Orchestrator

Verify:

- Administrative requests arrive with trusted authorization context.
- Unauthorized operations are rejected before execution.
- ModelRegistry performs applicable defense-in-depth checks.
- Correlation and causation information is preserved.

### 22.2 AgentRegistry

Verify that assignment validation can check agent references through the corresponding public contract.

Verify that ModelRegistry does not create, modify or own agent definitions.

### 22.3 Adapter registry

Verify that provider registration and validation can check adapter references and compatibility.

Verify that ModelRegistry does not instantiate or execute adapters.

### 22.4 ApprovalService

Verify:

- Activation can validate the relevant approval reference.
- Approval must apply to the exact resource version.
- Missing approval is rejected when required.
- Approval for a different resource or version is rejected.
- ApprovalService remains the owner of approval records and decisions.

### 22.5 Event infrastructure

Verify integration with the established EventPublisher, Outbox and Event Log contracts.

ModelRegistry must not introduce a parallel event persistence mechanism.

## 23. Architectural Boundary Tests

The test suite must verify that ModelRegistry does not:

- Import concrete provider SDKs for inference.
- Execute LLM requests.
- Instantiate provider adapters.
- Implement model selection.
- Implement runtime fallback.
- Monitor real-time provider availability.
- Reserve CPU or memory.
- Retrieve secret values directly.
- Modify AgentRegistry-owned data.
- Modify ApprovalService-owned data.
- Modify other components' repositories directly.
- Bypass Orchestrator authorization.
- Expose internal repositories through the public facade.

Static dependency checks, architecture tests and controlled integration tests should be used where practical.

## 24. Performance Tests

Performance tests must establish a baseline for:

- Provider lookup by identifier and version.
- Model lookup by identifier and version.
- Capability lookup.
- Assignment lookup.
- Model search by provider.
- Model search by capabilities.
- Assignment search.
- Paginated queries.
- Registration throughput.
- Concurrent catalog reads.
- Concurrent administrative operations.

Measure:

- Response latency.
- Throughput.
- Database transaction duration.
- Query execution time.
- Memory consumption.
- Lock contention.

The MVP must establish measurable thresholds after the initial implementation baseline is available.

No fixed numeric performance target is imposed by this document because catalog size, deployment hardware and operational requirements have not yet been finalized.

Performance tests must not compromise correctness, version consistency or auditability.

## 25. Resilience Tests

Verify:

- Repository interruption.
- SQLite lock contention.
- Transaction failure.
- Process interruption.
- Event publisher interruption.
- Dependency timeout.
- Repeated operation requests.
- Concurrent registration conflicts.
- Recovery after restart.

The registry must fail safely.

It must not return success when persistence is uncertain, silently discard historical definitions or create conflicting versions.

## 26. Test Data and Fixtures

The test suite should provide reusable fixtures.

### 26.1 Providers

Example fixtures:

- `ollama` provider definition.
- Generic OpenAI-compatible provider definition.
- Provider with incompatible adapter reference.
- Deprecated provider definition.
- Provider with invalid configuration schema.

### 26.2 Models

Example fixtures:

- Model with chat capability.
- Model with tool-calling capability.
- Model with structured-output capability.
- Model with vision capability.
- Model with incomplete technical information.
- Model with declared capability evidence.
- Model with verified capability evidence.
- Model with estimated technical characteristics.
- Deprecated model.
- Model referencing a missing provider version.

Fixture values are test data only. They must not be treated as verified technical claims about real providers or models.

### 26.3 Assignments

Example fixtures:

- Platform assignment.
- Agent assignment.
- Task assignment using the configured task identity contract.
- Assignment with invalid model reference.
- Assignment with incompatible parameters.
- Assignment with conflicting priority.

### 26.4 Lifecycle and validation

Provide fixtures for each supported lifecycle status, validation result and operation status.

Tests must not assume a transition is valid merely because both endpoint statuses exist.

## 27. Test Execution Strategy

### 27.1 Pull request suite

Run:

- Unit tests.
- Contract tests.
- Repository integration tests.
- Core authorization tests.
- Versioning and immutability tests.
- Idempotency tests.
- Basic architecture boundary tests.

### 27.2 Extended integration suite

Run:

- Full SQLite integration tests.
- Outbox and event tests.
- ModelSelector integration tests.
- ApprovalService integration tests.
- AgentRegistry and adapter registry contract tests.
- Concurrency tests.
- Recovery tests.

### 27.3 Scheduled or release suite

Run:

- Performance tests.
- Stress tests.
- Extended resilience tests.
- Restart and reconciliation tests.
- Full system integration tests.

### 27.4 Test independence

Tests must:

- Be deterministic where possible.
- Use isolated databases.
- Avoid shared mutable catalog state.
- Clean up temporary resources.
- Avoid depending on test execution order.
- Avoid external provider availability.

## 28. Acceptance Criteria

ModelRegistry is considered adequately tested when:

1. All public operations have positive and negative test coverage.
2. Provider registration and retrieval work correctly.
3. Model registration and retrieval work correctly.
4. Capability definitions and evidence levels are preserved.
5. Assignment validation and retrieval work correctly.
6. Exact version references are respected.
7. Definitions cannot be overwritten.
8. Historical versions remain available.
9. Validation reports are immutable.
10. Validation does not imply activation or approval.
11. Lifecycle operations respect the approved transition policy.
12. Required approval is enforced against the exact resource version.
13. Idempotency prevents duplicate administrative operations.
14. Concurrency does not create inconsistent definitions or lifecycle states.
15. Queries and pagination return correct results.
16. Persistence and Outbox operations are atomic where required.
17. Events and audit records preserve traceability.
18. Unknown outcomes are handled without unsafe repetition.
19. Authorization and secret-protection tests pass.
20. ModelSelector can consume the public catalog contracts.
21. Architectural boundary tests pass.
22. Recovery tests demonstrate safe behavior after interruption.
23. No external LLM provider is required for the core test suite.

## 29. Deferred Test Design Decisions

The following implementation details must be finalized before the corresponding tests can become precise executable acceptance tests:

- Exact lifecycle transition matrix for providers and models.
- Exact lifecycle semantics for assignments.
- Exact task-scope identity representation.
- Assignment uniqueness rules within each scope.
- Request fingerprint algorithm.
- Pagination ordering and cursor encoding.
- Pagination consistency under concurrent writes.
- Validation evidence persistence format.
- Validation freshness rules.
- Approval reference verification mechanism.
- Event envelope and schema versioning details.
- Operation reconciliation algorithm.
- Retention policy for operation and validation history.
- Numeric performance thresholds.
- Exact read-authorization policy for each catalog resource.

These open points must be resolved in implementation design or an approved specification update.

Tests must not invent behavior for unresolved contracts.

## 30. Final Quality Principle

ModelRegistry must be tested as a versioned catalog and administrative boundary, not as an LLM execution or model-selection component.

The test suite must protect the separation of responsibilities between ModelRegistry, ModelSelector, LLMService, Orchestrator and the other platform components.

Correctness, version integrity, authorization, auditability and safe recovery take precedence over implementation convenience.