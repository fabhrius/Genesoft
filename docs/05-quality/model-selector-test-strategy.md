# ModelSelector — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** ModelSelector Test Strategy  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/05-quality/model-selector-test-strategy.md`

---

## 1. Purpose

This document defines the testing strategy for the `ModelSelector` component.

Its purpose is to establish how the implementation must be verified against:

- `docs/03-architecture/model-selector-design.md`
- `docs/04-specifications/model-selection-interface.md`

The strategy covers functional correctness, deterministic selection, assignment precedence, compatibility evaluation, parameter resolution, fallback behavior, persistence, idempotency, concurrency, security and architectural boundaries.

The tests must demonstrate that ModelSelector produces correct, traceable and immutable model selections without assuming responsibilities owned by other platform components.

## 2. Testing Objectives

The test suite must verify that ModelSelector:

1. Resolves applicable assignments deterministically.
2. Applies TASK, AGENT and PLATFORM scope precedence correctly.
3. Evaluates assignment priority without arbitrary tie-breaking.
4. Preserves exact model, provider and assignment versions.
5. Combines requirements without weakening mandatory constraints.
6. Rejects candidates that cannot satisfy mandatory requirements.
7. Correctly evaluates capability evidence and technical characteristics.
8. Resolves inference parameters without silently changing their meaning.
9. Produces complete and immutable ModelSelection records.
10. Preserves selection history independently of subsequent catalog changes.
11. Evaluates fallback alternatives only through explicit requests.
12. Never modifies the original selection during fallback.
13. Handles idempotency and uncertain outcomes safely.
14. Preserves consistent catalog snapshots under concurrent changes.
15. Protects secrets and sensitive configuration.
16. Uses only the public contracts of its dependencies.
17. Does not execute models, authorize invocations or reserve resources.

## 3. Testing Principles

### 3.1 Contract-driven testing

Tests must derive expected behavior from the approved public interface.

They must not introduce additional public methods, fields, error codes or responsibilities.

### 3.2 Deterministic testing

Given equivalent requests and unchanged dependency snapshots, the same selection decision must be produced.

Tests must not depend on:

- Database insertion order.
- Dictionary iteration order.
- File-system ordering.
- Execution timing.
- Random candidate selection.
- External provider availability.

### 3.3 Exact version testing

All references must preserve their exact versions.

Tests must detect any implicit substitution of:

- Model versions.
- Provider versions.
- Assignment versions.
- Adapter versions.
- Relevant configuration versions.

### 3.4 Separation of responsibilities

Tests must verify both the positive responsibilities of ModelSelector and the boundaries it must not cross.

A successful selection must not be interpreted as authorization, resource reservation or provider availability.

### 3.5 Safe failure testing

A dependency failure, timeout or uncertain persistence outcome must never be converted into an unjustified successful selection.

### 3.6 No external provider dependency

The core test suite must not require a real LLM provider, API key or external network connection.

Provider execution belongs to LLMService and its adapter implementations.

---

## 4. Test Levels

### 4.1 Unit tests

Unit tests verify the internal selection logic independently.

They must cover:

- Request validation.
- AssignmentResolver.
- RequirementResolver.
- ModelDefinitionResolver.
- CompatibilityValidator.
- ParameterResolver.
- FallbackResolver.
- SelectionFactory.
- Error normalization.

Dependencies must be replaced by controlled fakes or mocks implementing the relevant public contracts.

### 4.2 Contract tests

Contract tests verify that ModelSelector consumes and exposes the approved public interfaces correctly.

They must cover:

- ModelRegistry interactions.
- Execution context handling.
- ModelSelectionRequest.
- ModelFallbackRequest.
- ModelSelection.
- Result invariants.
- PlatformError mapping.

### 4.3 Persistence integration tests

These tests verify:

- SelectionRepository behavior.
- SQLite persistence.
- Exact historical retrieval.
- Immutability.
- Transactional consistency.
- Idempotency records.
- Recovery after interruption.

Tests must use isolated databases.

### 4.4 Component integration tests

These tests verify ModelSelector working with contract-compatible implementations of:

- ModelRegistry.
- Agent requirements provider.
- Task requirements provider.
- Platform configuration and policy provider.
- Resource constraint information provider, where applicable.
- EventPublisher and the established Outbox infrastructure.

### 4.5 Architectural tests

Architectural tests verify that ModelSelector does not depend on internal repositories or implementations owned by other components.

They also verify that it does not introduce provider execution, authorization or resource management responsibilities.

### 4.6 Performance and resilience tests

These tests verify behavior under larger catalogs, concurrent requests, dependency interruption and process restart.

They must preserve deterministic behavior and exact version integrity.

---

## 5. Test Environment and Dependencies

### 5.1 Required test dependencies

The test environment must provide controlled implementations of:

- ModelRegistry public interface.
- Agent requirement source.
- Task requirement source.
- Platform configuration and policy interfaces.
- Resource constraint information interface, where used.
- SelectionRepository.
- EventPublisher.
- Clock and identifier generation abstractions, where applicable.

### 5.2 Persistence environment

SQLite must be used for persistence integration tests.

The test suite must support:

- In-memory databases where transaction behavior permits.
- Temporary file-based databases.
- Multiple connections for concurrency tests.
- Process restart simulations.

### 5.3 External dependencies

Tests must not require:

- Ollama availability.
- OpenAI API availability.
- Provider credentials.
- Live model downloads.
- Internet access.
- Real inference execution.

### 5.4 Test isolation

Each test must:

- Use independent mutable fixtures.
- Avoid depending on test execution order.
- Clean up temporary persistence resources.
- Avoid shared mutable selection state.
- Avoid relying on real system time when deterministic time control is available.

---

## 6. Contract and Data Model Tests

### 6.1 Identifier validation

Verify that:

- Mandatory identifiers are non-empty.
- Invalid identifiers are rejected.
- Selection, model, provider, assignment, agent, task and execution identifiers remain distinct.
- An identifier is never interpreted as a version reference.
- Exact definition references preserve both identifier and version.
- Invalid or incomplete DefinitionReference values are rejected.

### 6.2 Request validation

For ModelSelectionRequest, verify:

- Missing agent_id.
- Missing task_id.
- Invalid task_type representation where supplied.
- Missing requirements.
- Invalid execution context.
- Missing execution_id.
- Missing project_id.
- Missing correlation_id.
- Invalid requested_parameters.
- Missing idempotency_key.
- Invalid or empty idempotency_key.
- Unsupported nested parameter values.
- Invalid requirement collections.

Invalid requests must fail before creating a completed selection.

### 6.3 Fallback request validation

Verify:

- Missing previous_selection_id.
- Missing original_request.
- Missing failure_classification.
- Missing failure_code.
- Invalid excluded assignment references.
- Invalid execution context.
- Missing idempotency key.
- Inconsistent original and fallback execution identities.

Invalid fallback requests must not modify existing selections.

### 6.4 Immutable contracts

Verify that:

- ModelSelectionRequest is immutable.
- ModelFallbackRequest is immutable.
- ModelRequirements is immutable.
- CapabilityRequirement is immutable.
- ModelSelectionExecutionContext is immutable.
- DefinitionReference is immutable.
- CompatibilityCheckResult is immutable.
- ModelCompatibilityReport is immutable.
- ModelSelection is immutable.
- Result objects are immutable.

Nested mappings and collections must not permit mutation through external aliases.

A frozen dataclass containing a mutable dictionary must not be considered sufficiently immutable.

### 6.5 Result invariants

For ModelSelectionResult and ModelSelectionQueryResult, verify:

- Successful results contain a selection and no error.
- Failed results contain no selection and a valid error.
- A result never contains both a selection and an error.
- Missing data is not represented as successful selection.
- Error codes remain stable.
- Internal exceptions are not exposed directly.

---

## 7. Assignment Resolution Tests

### 7.1 Scope precedence

Verify the precedence:

1. TASK
2. AGENT
3. PLATFORM

Test the following cases:

- Only PLATFORM assignments exist.
- PLATFORM and AGENT assignments exist.
- PLATFORM and TASK assignments exist.
- AGENT and TASK assignments exist.
- All three scopes contain applicable assignments.
- No applicable assignment exists.

Verify that the highest-precedence applicable scope is selected.

### 7.2 Scope applicability

Verify that:

- An assignment belonging to another agent is not applicable.
- An assignment belonging to another task is not applicable.
- An assignment of an unrelated task type is not applicable.
- An assignment from an unrelated scope is not treated as applicable.
- An inactive or otherwise ineligible assignment is not selected.
- Platform-wide mandatory restrictions remain applicable regardless of selected assignment scope.

### 7.3 Task-scope identity

The exact identity representation for TASK-scope assignments must follow the approved TaskService and ModelRegistry contracts.

Until that representation is finalized, tests must use contract-compatible fixtures without inventing additional identity fields.

Tests must verify the selector's behavior using the information actually exposed by the public interfaces.

### 7.4 Assignment priority

Within the applicable scope, verify:

- A higher-priority eligible candidate is evaluated according to the priority policy.
- A lower-priority candidate can be evaluated when an earlier candidate is incompatible.
- Equal priorities with no explicit tie-breaking rule produce AMBIGUOUS_ASSIGNMENT.
- Database ordering does not resolve priority ambiguity.
- Insertion order does not resolve priority ambiguity.
- Timestamps do not resolve priority ambiguity.
- Lexical identifier ordering does not resolve priority ambiguity.

### 7.5 Incompatible candidates

Verify that:

1. An incompatible candidate does not produce a selection.
2. The next candidate in the same applicable scope may be evaluated.
3. The first compatible candidate is selected according to the defined priority rules.
4. If all candidates in the highest-precedence applicable scope are incompatible, selection fails.
5. A compatible candidate in a lower-precedence scope is not used to bypass the incompatible higher-precedence scope.
6. Mandatory platform restrictions cannot be bypassed by any assignment.

### 7.6 Assignment reference integrity

Verify that:

- Exact assignment references are preserved.
- Assignment versions are not replaced by newer versions.
- Invalid assignment references produce normalized errors.
- Missing model references are detected.
- Assignment configuration is interpreted without modifying the original assignment.
- Assignment scope and priority are preserved in ModelSelection.

---

## 8. Requirement Resolution Tests

### 8.1 Requirement sources

Verify handling of:

- PLATFORM requirements.
- AGENT requirements.
- TASK requirements.
- INVOCATION requirements.

The source must be preserved in the effective requirements.

### 8.2 Requirement strength

Verify:

- Mandatory requirements must be satisfied.
- Optional requirements may be unmet only when permitted by policy.
- Optional limitations are represented in the compatibility report.
- A mandatory requirement cannot be downgraded to optional.
- A lower-authority source cannot remove a mandatory higher-authority requirement.

### 8.3 Requirement aggregation

Test combinations of requirements originating from different sources.

Verify:

- Compatible requirements are preserved.
- Duplicate requirements are handled consistently.
- Conflicting mandatory requirements are not silently reconciled by discarding one.
- The source and strength of each requirement remain traceable.
- Effective requirements are deterministic.

### 8.4 Capability requirements

Verify:

- Valid capability identifiers.
- Missing capability identifiers.
- Mandatory capabilities.
- Optional capabilities.
- Minimum evidence levels.
- Missing evidence levels where a platform default applies.
- Unknown evidence levels.
- Insufficient evidence.
- Evidence meeting the minimum level.

Unknown or insufficient evidence must not satisfy a mandatory capability requirement.

### 8.5 Requirement boundary tests

Verify that ModelSelector:

- Consumes validated requirement snapshots.
- Does not modify AgentDefinition.
- Does not modify task records.
- Does not create an independent task classification system.
- Does not replace the authoritative requirement rules owned by other components.

---

## 9. Model and Provider Definition Resolution Tests

### 9.1 Exact model resolution

Verify:

- Existing exact model reference.
- Missing exact model reference.
- Inactive model.
- Deprecated model.
- Invalid model reference.
- Exact version preservation.
- Historical model version retrieval.

A missing exact version must not be silently replaced with a newer version.

### 9.2 Exact provider resolution

Verify:

- Existing exact provider reference.
- Missing exact provider reference.
- Inactive provider.
- Deprecated provider.
- Invalid provider reference.
- Exact version preservation.
- Historical provider version retrieval.

### 9.3 Provider and model consistency

Verify that:

- A model references the expected provider definition.
- Provider and model references are mutually consistent.
- An incompatible provider/model combination is rejected.
- A missing adapter reference is reported.
- Adapter identity and version are preserved.
- Model identifiers are not confused with platform model definition identifiers.

### 9.4 Catalog changes during resolution

Simulate catalog changes while a selection request is being processed.

Verify:

- A selection never combines inconsistent definition versions.
- A selection preserves the exact snapshots used.
- A concurrent update cannot silently change an already evaluated candidate.
- If a coherent snapshot cannot be established, the operation fails or follows the explicitly defined safe consistency policy.
- No partial selection is returned.

---

## 10. Compatibility Validation Tests

### 10.1 Compatibility status

Verify all statuses:

- COMPATIBLE.
- COMPATIBLE_WITH_WARNINGS.
- INCOMPATIBLE.

Only compatible candidates may produce a selection, subject to applicable platform policy.

### 10.2 Mandatory capability compatibility

Test:

- All mandatory capabilities supported.
- One mandatory capability missing.
- Multiple mandatory capabilities missing.
- Capability present with insufficient evidence.
- Capability with unknown evidence.
- Capability supported with sufficient evidence.

A mandatory incompatibility must make the candidate ineligible.

### 10.3 Optional capability compatibility

Verify:

- All optional capabilities supported.
- One optional capability missing.
- Multiple optional capabilities missing.
- Missing optional capabilities produce explicit warnings when applicable.
- Optional limitations are not silently omitted from the report.
- Platform policy can reject a candidate when an optional limitation is not permitted.

### 10.4 Context window

Verify:

- Model context window equals the minimum required value.
- Model context window exceeds the requirement.
- Model context window is below the requirement.
- Context window is unknown.
- Invalid or inconsistent context-window metadata.
- Context requirement is absent.

ModelSelector must compare declared model limits against the requirement.

ContextBuilder remains responsible for constructing the actual context and controlling its token budget.

### 10.5 Output limits

Verify:

- Output limit equals the minimum required value.
- Output limit exceeds the requirement.
- Output limit is below the requirement.
- Output limit is unknown.
- Invalid output-limit metadata.
- No minimum output requirement is supplied.

Unknown mandatory limits must not be treated as sufficient.

### 10.6 Modalities

Test required input and output modalities.

Verify:

- All required modalities supported.
- One required modality missing.
- Multiple required modalities missing.
- Unsupported optional modality.
- Unknown modality support.
- Invalid modality metadata.

Unknown support must not be interpreted as compatibility.

### 10.7 Response format

Verify:

- Supported required response format.
- Unsupported required response format.
- Unknown response-format support.
- No response format required.
- Invalid response-format metadata.

### 10.8 Provider and adapter compatibility

Verify:

- Compatible provider and adapter.
- Incompatible provider and adapter.
- Missing adapter information.
- Unsupported adapter version.
- Invalid model/provider relationship.
- Unknown compatibility information.

ModelSelector must not instantiate or execute the adapter.

### 10.9 Declared resource constraints

Verify:

- Candidate satisfies declared resource constraints.
- Candidate violates declared resource constraints.
- Resource information is incomplete.
- Resource constraint information is unavailable.
- Resource constraints are evaluated against the supplied platform information.

A successful compatibility result must not be interpreted as an actual resource reservation or guarantee of runtime availability.

ResourceManager remains responsible for admission and reservation.

### 10.10 Compatibility report integrity

Verify that every report:

- Identifies the overall compatibility status.
- Contains the applicable individual checks.
- Preserves requirement source and strength where applicable.
- Contains warnings when applicable.
- Includes the evaluation timestamp.
- Does not expose secrets.
- Is immutable.
- Corresponds to the exact candidate evaluated.

A report for one model/provider version must not be reused as proof of compatibility for another version.

---

## 11. Parameter Resolution Tests

### 11.1 Supported parameters

Verify:

- All requested parameters are supported.
- All mandatory parameters are supported.
- Unsupported optional parameters are omitted only under the explicit omission policy.
- Unsupported mandatory parameters make the candidate incompatible.
- Model and provider parameter support are both respected.

### 11.2 Parameter precedence

Test interactions between:

- Platform restrictions and mandatory defaults.
- Agent defaults.
- Assignment configuration.
- Task-specific configuration.
- Invocation-level requested parameters.

Verify that:

- Mandatory platform restrictions cannot be overridden.
- Lower-authority configuration cannot weaken mandatory constraints.
- Effective values are deterministic.
- Explicitly configured values are distinguishable from defaults where the contract requires it.
- Conflicting values are handled according to the established authority rules.
- No parameter is silently reinterpreted.

### 11.3 Parameter validation

Verify:

- Valid parameter values.
- Invalid parameter types.
- Values outside declared limits.
- Unsupported parameter names.
- Missing mandatory parameters.
- Invalid nested parameter structures.
- Incompatible model/provider parameter definitions.

### 11.4 Parameter omission

When optional unsupported parameters may be omitted, verify:

- The parameter is absent from resolved_parameters.
- The omission is recorded in the compatibility report.
- The original request is not modified.
- No different parameter value is substituted implicitly.

### 11.5 Parameter immutability

Verify:

- resolved_parameters cannot be modified after selection.
- External mutation of the original request mapping does not modify the selection.
- Nested mappings and collections are protected from mutable aliases.
- Persisted parameters are retrieved exactly as originally selected.

---

## 12. ModelSelection Creation Tests

### 12.1 Required information

Verify that a successful selection contains:

- selection_id.
- execution_id.
- agent_id.
- task_id.
- Exact model reference.
- Exact provider reference.
- adapter_id.
- adapter_version.
- model_identifier.
- Exact assignment reference.
- Assignment scope.
- Assignment priority.
- Resolved parameters.
- Effective requirements.
- Available capabilities and evidence.
- Compatibility report.
- Configuration version.
- previous_selection_id.
- selected_at.
- correlation_id.

### 12.2 Selection invariants

Verify:

- The model reference identifies one exact version.
- The provider reference identifies one exact version.
- The assignment reference identifies one exact version.
- All selection fields correspond to the same resolution decision.
- The compatibility report corresponds to the selected candidate.
- The resolved parameters correspond to that candidate.
- The selection contains no credentials or secret values.
- The selection is not an authorization grant.
- The selection does not imply provider availability.

### 12.3 Selection factory validation

Inject incomplete or inconsistent data into SelectionFactory.

Verify that it rejects:

- Missing exact references.
- Missing required identifiers.
- Inconsistent execution identities.
- Missing compatibility results.
- Incompatible candidates.
- Invalid parameters.
- Missing required configuration version.
- Invalid fallback relationship.

No incomplete selection may be persisted as successful.

### 12.4 Selection immutability

Verify:

- A completed selection cannot be updated.
- A completed selection cannot be overwritten by another request.
- Changes in ModelRegistry do not modify it.
- Changes in assignment configuration do not modify it.
- Changes in platform configuration do not modify it.
- Repeated retrieval returns the original stored values.

A new decision must create a new selection.

---

## 13. Selection Persistence and Historical Queries

### 13.1 Persistence

Verify:

- A valid selection can be persisted.
- A persisted selection can be retrieved by selection_id.
- All exact references are preserved.
- Nested requirements and compatibility reports are preserved.
- Parameters are preserved.
- Timestamps and correlation information are preserved.
- Duplicate selection identifiers are rejected.
- Incomplete records are not persisted as completed selections.

### 13.2 Historical retrieval

Verify:

- Existing selections remain retrievable after model updates.
- Existing selections remain retrievable after provider updates.
- Existing selections remain retrievable after assignment changes.
- Existing selections remain retrievable after configuration changes.
- Historical retrieval returns the stored selection.
- Historical retrieval does not recompute the selection using current catalog state.

### 13.3 Selection isolation

Verify that:

- A selection belonging to another execution is not exposed when access is restricted.
- A selection belonging to another project is not exposed without applicable authorization.
- Selection identifiers cannot be used to bypass access restrictions.
- Query errors do not disclose sensitive selection metadata.

### 13.4 Persistence failure atomicity

Inject failures during:

- Selection record creation.
- Serialization.
- Repository insertion.
- Transaction commit.
- Associated operation persistence.
- Outbox persistence, where applicable.

Verify:

- No incomplete successful selection remains.
- No success event is produced for an uncommitted selection.
- The returned error accurately represents the operation outcome.
- An uncertain commit outcome is represented as UNKNOWN until reconciliation.

---

## 14. Fallback Tests

### 14.1 Previous selection validation

Verify that fallback:

- Requires an existing previous selection.
- Retrieves the exact previous selection.
- Verifies execution identity.
- Rejects a previous selection belonging to another execution.
- Preserves the original request requirements.
- Preserves the original selection reference.

### 14.2 Eligible fallback candidates

Verify:

- A compatible preconfigured alternative is selected.
- An incompatible alternative is rejected.
- An inactive alternative is rejected.
- A deprecated alternative is rejected.
- A missing alternative model is rejected.
- A missing alternative provider is rejected.
- An alternative with unsupported mandatory capabilities is rejected.
- An alternative violating platform restrictions is rejected.

### 14.3 Excluded assignments

Verify:

- The previous assignment is excluded as required.
- Explicitly excluded assignment references are not evaluated as eligible alternatives.
- Excluded assignment versions are preserved exactly.
- An excluded assignment is not reintroduced through another candidate ordering.
- Repeated fallback requests preserve the exclusion information supplied by the recovery process.

### 14.4 Fallback scope and priority

Verify:

- The original applicable assignment scope is respected.
- Candidate priority is respected within that scope.
- Ambiguous alternatives produce AMBIGUOUS_ASSIGNMENT.
- A lower-precedence scope is not used to bypass the original assignment policy.
- Platform mandatory restrictions remain applicable.

### 14.5 Fallback compatibility

Verify that all original mandatory requirements remain applicable.

Test:

- Alternative satisfies every mandatory requirement.
- Alternative misses one mandatory capability.
- Alternative has insufficient evidence.
- Alternative has insufficient context window.
- Alternative has insufficient output limit.
- Alternative does not support required modalities.
- Alternative does not support the required response format.
- Alternative does not support mandatory parameters.
- Alternative violates declared resource constraints.

No fallback selection may weaken the original mandatory requirements.

### 14.6 New selection identity

Verify that a successful fallback:

- Creates a new selection_id.
- Preserves the original execution identity.
- Preserves the original agent and task identity.
- Preserves applicable requirements.
- References the previous selection through previous_selection_id.
- Contains its own exact model/provider/assignment references.
- Contains its own compatibility report.
- Contains its own resolved parameters.
- Is independently immutable.

### 14.7 Original selection preservation

After successful or failed fallback, verify:

- The original selection remains unchanged.
- Its model and provider references remain unchanged.
- Its parameters remain unchanged.
- Its compatibility report remains unchanged.
- Its historical record remains retrievable.
- Its original fallback relationship is not overwritten.

### 14.8 Fallback policy errors

Verify:

- FALLBACK_NOT_ALLOWED.
- NO_FALLBACK_AVAILABLE.
- SELECTION_NOT_FOUND.
- SELECTION_VERSION_CONFLICT.
- AMBIGUOUS_ASSIGNMENT.
- MODEL_INCOMPATIBLE.
- DEPENDENCY_UNAVAILABLE.

The test must verify that the correct normalized error is returned without creating an invalid selection.

### 14.9 Uncertain execution outcomes

Verify that an uncertain provider execution outcome is not treated as a confirmed failure merely to make fallback possible.

ModelSelector must not independently decide whether the previous execution is safe to repeat.

The recovery process and AgentManager remain responsible for that decision.

---

## 15. Idempotency Tests

### 15.1 Initial selection

Verify:

1. Same idempotency key and same request fingerprint returns the established selection.
2. Repeated equivalent requests do not create duplicate logical selections.
3. Same key with different request content returns IDEMPOTENCY_CONFLICT.
4. Same key with changed requirements returns IDEMPOTENCY_CONFLICT.
5. Same key with changed requested parameters returns IDEMPOTENCY_CONFLICT.
6. Same key with changed execution identity returns IDEMPOTENCY_CONFLICT.
7. Same key with changed relevant configuration references returns IDEMPOTENCY_CONFLICT.

### 15.2 Fallback idempotency

Verify:

- Same key and equivalent fallback request returns the established fallback selection.
- Same key and changed failure information produces the defined conflict.
- Same key and changed exclusion references produces the defined conflict.
- Same key and different previous selection produces the defined conflict.
- Equivalent retries do not create multiple fallback selections.

### 15.3 In-progress operations

Verify:

- A repeated request identifies the existing in-progress operation.
- It does not start a second logical selection operation.
- The caller receives the appropriate operation reference or result according to the implementation contract.

### 15.4 Unknown outcomes

Verify:

- UNKNOWN is not interpreted as FAILED.
- UNKNOWN is not interpreted as COMPLETED.
- The same request does not blindly repeat the selection operation.
- Reconciliation uses authoritative persisted state.
- A confirmed completed selection is returned.
- An unresolved outcome remains UNKNOWN.
- Recovery preserves the original operation identity.

### 15.5 Persistence across restart

Verify that idempotency information survives process restart.

A repeated request after restart must not create a duplicate logical selection.

### 15.6 Fingerprint testing

The exact fingerprint algorithm is an implementation-level detail unless separately specified.

Once defined, tests must verify that all semantically relevant request fields are included and that irrelevant representation differences do not create inconsistent outcomes.

Tests must not prescribe a particular hash algorithm without an approved requirement.

---

## 16. Concurrency Tests

### 16.1 Concurrent equivalent requests

Execute multiple equivalent selection requests concurrently.

Verify:

- No duplicate logical selection is created.
- Idempotency is preserved.
- All successful callers receive the established selection or operation reference.
- No inconsistent partial record is visible.

### 16.2 Concurrent conflicting requests

Execute requests with:

- Same key and different parameters.
- Same key and different requirements.
- Same key and different execution context.
- Different keys and equivalent requests.

Verify the specified idempotency and persistence behavior.

### 16.3 Catalog changes during selection

Simulate concurrent changes to:

- Model definitions.
- Provider definitions.
- Assignment versions.
- Assignment lifecycle.
- Platform configuration.

Verify:

- Each selection is internally consistent.
- Exact versions are preserved.
- No partially updated snapshot is used.
- A consistency failure is reported safely.

### 16.4 Concurrent fallback

Test:

- Two equivalent fallback requests.
- Two fallback requests with the same key but different exclusions.
- Fallback while the original selection is being queried.
- Concurrent fallback requests from the same previous selection.
- Concurrent fallback requests from different executions.

Verify that the original selection is never modified and that idempotency prevents duplicate logical outcomes.

### 16.5 Repository concurrency

Verify:

- Concurrent selection insertion.
- Concurrent historical reads.
- Concurrent idempotency lookup and creation.
- SQLite transaction conflicts.
- Optimistic concurrency behavior where applicable.

No reader may observe a partially persisted selection.

---

## 17. Error Handling Tests

Verify stable mapping for the public error catalogue.

| Error | Required test condition |
|---|---|
| MODEL_NOT_FOUND | Exact model reference does not exist. |
| PROVIDER_NOT_FOUND | Exact provider reference does not exist. |
| MODEL_NOT_ACTIVE | Model is not eligible for selection. |
| NO_ASSIGNMENT_FOUND | No applicable assignment exists. |
| AMBIGUOUS_ASSIGNMENT | Applicable assignments have unresolved priority ambiguity. |
| CAPABILITY_NOT_SUPPORTED | Mandatory capability is missing or insufficiently evidenced. |
| MODEL_INCOMPATIBLE | Candidate violates a mandatory technical requirement. |
| INVALID_ASSIGNMENT | Assignment or its references are invalid. |
| MODEL_CONFIGURATION_ERROR | Effective model configuration is invalid. |
| INVALID_SELECTION_REQUEST | Request validation fails. |
| SELECTION_NOT_FOUND | Selection does not exist or is not accessible. |
| SELECTION_VERSION_CONFLICT | Consistent exact versions cannot be established. |
| FALLBACK_NOT_ALLOWED | Failure classification does not permit fallback. |
| NO_FALLBACK_AVAILABLE | No compatible eligible alternative exists. |
| IDEMPOTENCY_CONFLICT | Same key is used with different request content. |
| OPERATION_OUTCOME_UNKNOWN | Operation outcome cannot yet be established. |
| UNAUTHORIZED | Platform authorization rejects the operation. |
| DEPENDENCY_UNAVAILABLE | A required dependency is unavailable. |
| INTERNAL_ERROR | Unexpected internal failure. |

For each applicable error, verify:

- Stable error code.
- Appropriate generic message.
- No sensitive information leakage.
- Correct operation state.
- No unintended selection creation.
- No unintended mutation of existing selections.
- Correct correlation information.

The test suite must distinguish a valid request with no eligible candidate from an invalid request or an authorization failure.

---

## 18. Authorization and Security Tests

### 18.1 Trusted execution context

Verify:

- Missing execution context is rejected.
- Invalid execution context is rejected.
- Missing correlation identity is rejected.
- Execution identity is preserved.
- Arbitrary identity supplied through untrusted agent content is not treated as trusted context.
- A selection cannot be retrieved across unauthorized execution or project boundaries.

### 18.2 Authorization boundary

Verify that ModelSelector does not independently grant authorization.

Tests must demonstrate that:

- Authorization remains an Orchestrator responsibility.
- A valid ModelSelection does not grant permission to invoke an LLM.
- A fallback selection does not authorize a new invocation.
- ModelSelector does not expand an agent's permissions.
- Unauthorized operations are rejected through the applicable platform authorization integration.

### 18.3 Secret protection

Verify that:

- Provider credentials are not included in ModelSelection.
- API keys are not included in resolved_parameters.
- Secrets are not persisted in selection records.
- Secrets are not included in compatibility reports.
- Secrets are not included in errors.
- Secrets are not included in events.
- Secrets are not included in audit records.
- Secrets are not included in structured logs.

### 18.4 Input robustness

Test:

- Oversized identifiers.
- Malformed references.
- Invalid version strings.
- Invalid parameter mappings.
- Unexpected nested values.
- Unsupported serialization values.
- Invalid capability identifiers.
- Malformed requirement collections.
- Invalid timestamps where accepted as input.
- Unexpected null values.

Invalid input must fail safely and must not corrupt persistence.

---

## 19. Events, Audit and Observability Tests

### 19.1 Event creation

Verify the applicable event vocabulary:

- MODEL_SELECTION_CREATED.
- MODEL_SELECTION_FAILED.
- MODEL_FALLBACK_RESOLVED.
- MODEL_FALLBACK_FAILED.

Events must correspond to the actual operation outcome.

A failed or uncommitted selection must not produce a successful selection event.

### 19.2 Event content

Verify that events preserve applicable information:

- Event identity.
- Event type.
- Selection or operation identifier.
- Execution identifier.
- Agent identifier.
- Task identifier.
- Exact model reference where applicable.
- Exact provider reference where applicable.
- Assignment reference.
- Previous selection reference for fallback.
- Correlation identifier.
- Causation identifier where applicable.
- Timestamp.
- Event schema version according to the platform event envelope.

Events must not contain credentials or secret values.

### 19.3 Transactional Outbox

Verify:

- Selection persistence and Outbox insertion are atomic where required.
- Transaction rollback removes both uncommitted state and event.
- Publisher failure does not lose a committed event.
- Repeated publication is safe for idempotent consumers.
- Event publication failure does not reverse a committed selection.
- Repeated idempotent requests do not create duplicate logical events.

ModelSelector must reuse the established EventPublisher and Outbox infrastructure.

It must not introduce a parallel event persistence mechanism.

### 19.4 Audit

Verify that selection and fallback decisions preserve:

- Operation identity.
- Execution identity.
- Exact selected references.
- Requirement context.
- Correlation information.
- Timestamp.
- Previous selection relationship where applicable.

Audit records must remain traceable and must not expose secrets.

### 19.5 Diagnostic information

Verify that diagnostics can explain:

- Applicable assignment scope.
- Assignment priority evaluation.
- Candidate rejection reasons.
- Compatibility check outcomes.
- Parameter resolution outcomes.
- Final selection reference.
- Fallback decision and relationship.

Diagnostics must not modify selections or assignments.

---

## 20. Dependency Failure and Recovery Tests

### 20.1 ModelRegistry interruption

Inject:

- ModelRegistry unavailable.
- Assignment query failure.
- Model definition lookup failure.
- Provider definition lookup failure.
- Timeout during catalog retrieval.
- Invalid catalog response.

Verify that:

- No false successful selection is returned.
- Errors are normalized.
- Partial candidate data is not treated as a valid selection.
- Correlation information is preserved.

### 20.2 Requirement source interruption

Inject failures while obtaining applicable agent or task requirement snapshots.

Verify:

- Missing required information is not silently replaced with empty requirements.
- Mandatory requirements are not discarded.
- The operation fails safely.
- No incompatible candidate is selected because a dependency failed.

### 20.3 Platform configuration interruption

Inject:

- Configuration unavailable.
- Policy lookup failure.
- Invalid configuration snapshot.
- Inconsistent configuration versions.

Verify that mandatory platform restrictions are not omitted because configuration retrieval failed.

### 20.4 Persistence interruption

Interrupt execution:

- Before transaction start.
- After operation creation.
- During selection persistence.
- During Outbox insertion.
- During transaction commit.
- After commit but before response delivery.

Verify:

- Committed state is preserved.
- Uncommitted state is rolled back.
- Uncertain outcomes remain UNKNOWN.
- Recovery reconciles against authoritative persisted state.
- No blind duplicate selection is created.

### 20.5 Restart recovery

Restart the component with:

- Completed selections.
- In-progress operations.
- Unknown operations.
- Pending Outbox events.
- Existing idempotency records.

Verify that:

- Completed selections remain retrievable.
- In-progress operations are reconciled according to their persisted state.
- Unknown outcomes are not converted into success or failure without evidence.
- Outbox publication can resume safely.
- Historical selections remain unchanged.

---

## 21. Integration Tests with ModelRegistry

### 21.1 Public contract integration

Verify that ModelSelector can:

- Retrieve applicable assignments.
- Retrieve exact model definitions.
- Retrieve exact provider definitions.
- Preserve assignment scope.
- Preserve assignment priority.
- Preserve exact model and provider versions.
- Access capability evidence.
- Detect unavailable or ineligible definitions.

### 21.2 Responsibility separation

Verify that:

- ModelRegistry provides catalog information.
- ModelSelector performs assignment precedence resolution.
- ModelSelector performs compatibility evaluation.
- ModelRegistry does not make the final model selection.
- ModelRegistry does not perform runtime fallback.
- ModelSelector does not access ModelRegistry repositories directly.
- ModelSelector does not modify assignments or model definitions.

### 21.3 Contract compatibility

The integration suite must use the approved ModelRegistry public interface.

It must not assume additional methods or fields.

In particular, TASK-scope assignment identity must follow the established public contract rather than an invented task identifier field.

---

## 22. Integration Tests with Other Platform Components

### 22.1 AgentManager

Verify that:

- AgentManager can request a model selection for an invocation.
- ModelSelector returns an immutable selection.
- The selection identifies the exact model configuration.
- AgentManager can preserve the selection reference for the invocation.
- ModelSelector does not execute the agent.
- ModelSelector does not manage the agent lifecycle.
- ModelSelector does not independently decide whether an execution should be retried.

### 22.2 LLMService

Verify that:

- LLMService remains responsible for provider execution.
- ModelSelector provides the exact selected configuration.
- Runtime provider failures are not confused with compatibility failures.
- ModelSelector does not perform provider health checks.
- ModelSelector does not execute inference requests.
- Runtime failure classification is supplied by the platform recovery process.

### 22.3 Orchestrator

Verify that:

- Authorization is performed by Orchestrator.
- A selection does not grant authorization.
- A fallback selection does not bypass authorization.
- ModelSelector does not independently approve a new invocation.
- Correlation and execution identity are preserved.

### 22.4 ResourceManager

Verify that:

- ModelSelector evaluates declared resource constraints only.
- ResourceManager remains responsible for actual resource admission and reservation.
- A compatible selection does not imply that resources are available.
- ModelSelector does not reserve or release resources.
- ModelSelector does not maintain an independent resource allocation state.

### 22.5 ContextBuilder

Verify that:

- ModelSelector evaluates declared model context limits.
- ContextBuilder remains responsible for constructing the actual context.
- ModelSelector does not duplicate token counting or context construction.
- A selected model does not imply that a particular context has already been constructed.

### 22.6 Event infrastructure

Verify integration with the established EventPublisher, Transactional Outbox and Event Log contracts.

ModelSelector must not create a separate event consumer or event persistence architecture.

---

## 23. Architectural Boundary Tests

The test suite must verify that ModelSelector does not:

1. Register or modify model definitions.
2. Register or modify provider definitions.
3. Create or modify model assignments.
4. Activate or approve models.
5. Execute provider requests.
6. Instantiate provider adapters for inference.
7. Monitor real-time provider availability.
8. Reserve or release computational resources.
9. Authorize agent invocations.
10. Decide whether an execution retry is safe.
11. Modify AgentRegistry-owned data.
12. Modify TaskService-owned data.
13. Modify ModelRegistry-owned data.
14. Modify existing ModelSelection records.
15. Access another component's internal repositories.
16. Expose provider credentials or secrets.
17. Create a parallel event persistence mechanism.
18. Use arbitrary LLM-generated content as trusted platform configuration.

Use static dependency checks, architecture tests and controlled integration tests where practical.

The public ModelSelector facade must not expose internal repositories or specialized internal services.

---

## 24. Performance Tests

Performance tests must establish an initial baseline for:

- Assignment retrieval.
- Assignment scope resolution.
- Candidate ordering.
- Exact model lookup.
- Exact provider lookup.
- Requirement aggregation.
- Capability compatibility evaluation.
- Parameter resolution.
- Selection creation.
- Selection persistence.
- Historical selection retrieval.
- Fallback resolution.

Measure:

- Response latency.
- Throughput.
- Memory consumption.
- Database transaction duration.
- Number of catalog lookups per selection.
- Candidate evaluation count.
- Contention under concurrent requests.

Performance tests must include:

- Small catalogs.
- Larger catalogs.
- Multiple candidates in the same scope.
- Multiple scopes.
- Many compatibility failures before a valid candidate.
- Repeated equivalent requests.

No fixed numeric performance target is imposed until catalog sizes, hardware and operational requirements are established.

Performance optimizations must not compromise deterministic selection, exact version references or compatibility correctness.

---

## 25. Resilience Tests

Verify safe behavior under:

- ModelRegistry interruption.
- Requirement source interruption.
- Configuration service interruption.
- SQLite lock contention.
- Transaction failure.
- Process termination.
- Outbox publication failure.
- Dependency timeout.
- Concurrent catalog changes.
- Repeated equivalent requests.
- Unknown operation outcomes.
- Restart during selection persistence.

The component must fail safely.

It must not:

- Return an incompatible model.
- Silently substitute a different version.
- Ignore mandatory requirements.
- Duplicate logical selections.
- Modify historical selections.
- Treat unknown outcomes as confirmed failures.
- Expose secrets in failure diagnostics.

---

## 26. Test Data and Fixtures

### 26.1 Model fixtures

Provide reusable model fixtures representing:

- Fully compatible model.
- Model missing a mandatory capability.
- Model with optional capability limitations.
- Model with unknown capability evidence.
- Model with insufficient capability evidence.
- Model with insufficient context window.
- Model with insufficient output limit.
- Model with unsupported modality.
- Model with unsupported response format.
- Model with unsupported mandatory parameter.
- Model with unsupported optional parameter.
- Inactive model.
- Deprecated model.
- Model referencing a missing provider.

Fixture values are synthetic test data. They must not be interpreted as verified technical claims about real models.

### 26.2 Provider fixtures

Provide:

- Compatible provider.
- Incompatible provider.
- Provider with unsupported adapter version.
- Inactive provider.
- Deprecated provider.
- Provider with incomplete technical metadata.

### 26.3 Assignment fixtures

Provide:

- PLATFORM assignment.
- AGENT assignment.
- TASK assignment using the established contract.
- High-priority candidate.
- Low-priority candidate.
- Equal-priority ambiguous candidates.
- Incompatible candidate.
- Candidate with invalid model reference.
- Candidate with invalid configuration.
- Candidate excluded from fallback.

### 26.4 Requirement fixtures

Provide:

- Mandatory capability requirement.
- Optional capability requirement.
- Requirement with minimum evidence level.
- Context-window requirement.
- Output-limit requirement.
- Input modality requirement.
- Output modality requirement.
- Response-format requirement.
- Mandatory parameter requirement.
- Optional parameter requirement.
- Conflicting requirements from different sources.

### 26.5 Selection fixtures

Provide:

- Initial successful selection.
- Selection with compatibility warnings.
- Selection with multiple capability checks.
- Selection with non-default parameters.
- Selection with fallback relationship.
- Selection associated with another execution.
- Historical selection referencing older catalog versions.

### 26.6 Operation fixtures

Provide examples for:

- PENDING.
- IN_PROGRESS.
- COMPLETED.
- FAILED.
- UNKNOWN.

Tests must use operation states according to the established platform contract.

---

## 27. Test Execution Strategy

### 27.1 Pull request suite

Run:

- Unit tests.
- Contract tests.
- Request validation tests.
- Assignment resolution tests.
- Requirement resolution tests.
- Compatibility tests.
- Parameter resolution tests.
- Selection immutability tests.
- Core persistence tests.
- Core authorization and secret-protection tests.
- Architectural boundary tests.

### 27.2 Extended integration suite

Run:

- Full SQLite integration tests.
- ModelRegistry integration tests.
- AgentManager integration tests.
- LLMService contract integration tests.
- Event and Outbox tests.
- Idempotency tests.
- Concurrency tests.
- Fallback integration tests.
- Restart and recovery tests.

### 27.3 Scheduled or release suite

Run:

- Performance tests.
- Stress tests.
- Extended concurrency tests.
- Dependency interruption tests.
- Process restart tests.
- Persistence reconciliation tests.
- Full platform integration tests.

### 27.4 Test independence

Tests must:

- Be deterministic where possible.
- Use isolated databases.
- Avoid shared mutable state.
- Avoid dependence on test execution order.
- Avoid real provider availability.
- Avoid real credentials.
- Clean up temporary resources.

---

## 28. Acceptance Criteria

ModelSelector is considered adequately tested when:

1. All public methods have positive and negative test coverage.
2. Request validation rejects invalid input.
3. Assignment scope precedence is correct.
4. Assignment priority is deterministic.
5. Equal-priority ambiguity is detected.
6. Incompatible higher-precedence assignments cannot be bypassed through lower scopes.
7. Mandatory requirements are preserved.
8. Capability evidence is evaluated correctly.
9. Context and output limits are respected.
10. Modality and response-format compatibility is verified.
11. Parameter resolution respects authority and compatibility.
12. Exact model, provider and assignment versions are preserved.
13. ModelSelection records are complete and immutable.
14. Historical selections remain unchanged after catalog updates.
15. Fallback preserves original requirements and selection history.
16. Fallback cannot bypass assignment scope or platform restrictions.
17. Idempotency prevents duplicate logical selections.
18. Unknown outcomes are reconciled without blind repetition.
19. Concurrent operations do not create inconsistent selections.
20. Persistence and Outbox behavior are atomic where required.
21. Events and audit records preserve traceability.
22. Authorization boundaries are respected.
23. Secrets are not exposed through results, errors, events, audit or logs.
24. Integration with ModelRegistry uses only its public interface.
25. Architectural boundary tests pass.
26. Recovery tests demonstrate safe behavior after interruption.
27. No external LLM provider is required for the core test suite.

---

## 29. Deferred Test Design Decisions

The following details must be finalized in implementation design or an approved specification update before the corresponding tests become precise executable acceptance tests:

- Exact TASK-scope assignment identity representation.
- Exact assignment uniqueness constraints.
- Detailed assignment priority semantics beyond the approved rules.
- Exact requirement aggregation and conflict-resolution algorithm.
- Exact precedence for configurable parameter values where authority rules do not fully determine the result.
- Default values for optional requirement evidence levels.
- Exact model and provider snapshot consistency mechanism.
- Exact request fingerprint algorithm.
- Exact operation tracking and reconciliation algorithm.
- Exact selection persistence schema.
- Exact selection retention policy.
- Exact event envelope and schema versioning details.
- Exact authorization policy for historical selection queries.
- Exact platform policy for optional compatibility warnings.
- Exact resource constraint representation.
- Exact numeric performance thresholds.

Tests must not invent behavior for unresolved contracts.

Where an unresolved decision affects implementation, the corresponding test must remain a documented pending case until the decision is approved.

---

## 30. Final Quality Principle

ModelSelector must be tested as a deterministic model-selection and compatibility component.

It is not an LLM execution service, authorization authority, resource manager or model catalog.

The test suite must protect the separation of responsibilities between ModelSelector, ModelRegistry, AgentManager, LLMService, Orchestrator, ContextBuilder and ResourceManager.

Correctness, deterministic behavior, exact version integrity, mandatory requirement preservation, immutable history, security and safe recovery take precedence over implementation convenience.