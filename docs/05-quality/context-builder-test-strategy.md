# ContextBuilder — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/context-builder-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Initial proposal

---

## 1. Purpose

This document defines the test strategy for ContextBuilder.

The objective is to verify that ContextBuilder produces immutable, authorized, consistent, traceable and model-compatible contexts for individual agent executions.

The tests must demonstrate that:

- Only authorized information enters an agent context.
- Required information is never silently discarded.
- Relevance evaluation cannot override authorization or mandatory inclusion.
- Context construction respects the selected model's effective token budget.
- Contradictory or inconsistent information is not silently resolved.
- Every context preserves source provenance and version information.
- Context snapshots are immutable.
- Context construction is asynchronous and traceable.
- Failed or incomplete constructions cannot be delivered to agents.
- Idempotency prevents duplicate logical constructions.
- Uncertain outcomes are reconciled safely.
- ContextBuilder does not assume responsibilities belonging to other components.

## 1.1. Scope

The strategy covers:

- Public API contracts.
- Context construction lifecycle.
- Source resolution.
- Authorization filtering.
- Relevance evaluation.
- Prioritization.
- Token budgeting.
- Context assembly.
- Context validation.
- Snapshot creation.
- Persistence and retrieval.
- Build reports.
- Events and Transactional Outbox.
- Idempotency and concurrency.
- Resource management integration.
- Recovery.
- Security.
- Architectural boundaries.
- Complete system workflows.

## 1.2. Out of scope

The following responsibilities are tested primarily by their owning components:

- Project business rules: ProjectService.
- Task business rules and lifecycle: TaskService.
- Artifact identity, versions and content: ArtifactRepository.
- Human approval lifecycle: ApprovalService.
- Model selection: ModelSelector.
- Model capability catalog: ModelRegistry.
- LLM communication: LLMService.
- Agent lifecycle and invocation: AgentManager.
- Authorization decisions: Orchestrator.
- Global resource accounting: ResourceManager.
- Event delivery and consumer tracking: existing Event Log infrastructure.

ContextBuilder tests may verify integration contracts but must not duplicate the internal test suites of these components.

---

## 2. Testing Objectives

The test suite must demonstrate the following invariants.

### 2.1. Authorization

1. Every included element is authorized by the supplied ContextAccessPolicy.
2. An absent, invalid, expired or ambiguous policy prevents context delivery.
3. ContextBuilder cannot expand the permissions it receives.
4. Authorization is evaluated before relevance and prioritization.
5. Unauthorized content cannot enter the persisted AgentContext.
6. Authorization cannot be bypassed through cached or historical context.

### 2.2. Completeness and relevance

1. Every mandatory element required by the effective policy is included.
2. Mandatory information cannot be silently discarded.
3. Relevance cannot override mandatory inclusion.
4. Optional information can be excluded according to the budget.
5. Exclusions are traceable through the build report.
6. Contradictory information is not resolved through arbitrary source selection.
7. Approved decisions are distinguishable from pending proposals.

### 2.3. Token budget

1. The effective model context limit is respected.
2. Response capacity is reserved before calculating available context capacity.
3. Token counting uses the correct tokenizer or strategy version.
4. Mandatory information exceeding the available budget produces an explicit failure.
5. Token estimation errors cannot produce an apparently valid oversized context.

### 2.4. Integrity and consistency

1. Source provenance is preserved.
2. Exact artifact versions are preserved.
3. Source failures are distinguishable from empty results.
4. Context snapshots record the effective source revisions.
5. Inconsistent versions are detected.
6. Persisted contexts are immutable.
7. A context is retrievable only after successful validation and persistence.

### 2.5. Lifecycle and recovery

1. Asynchronous acceptance is distinct from completion.
2. State transitions follow the specified lifecycle.
3. Duplicate requests are idempotent.
4. Unknown outcomes require reconciliation.
5. Recovery does not create duplicate contexts.
6. Cancellation does not affect unrelated constructions.
7. Events are consistent with persisted lifecycle transitions.

---

## 3. Testing Principles

The strategy follows these principles:

1. **Contract-first testing:** Public contracts are verified independently of implementation details.
2. **Security-first testing:** Authorization is a mandatory condition, not a relevance factor.
3. **Deterministic behavior:** Tests use controlled sources, clocks, token counters and identifiers.
4. **Explicit failures:** A failed source query cannot be represented as an empty successful result.
5. **Mandatory completeness:** Mandatory elements cannot be silently removed.
6. **Immutable snapshots:** Persisted contexts and their historical information cannot be modified.
7. **Exact versioning:** Contexts must identify the exact versions of source information used.
8. **No arbitrary conflict resolution:** Contradictions requiring a domain decision produce an explicit inconsistency.
9. **Idempotent execution:** Repeated equivalent requests must not create duplicate logical constructions.
10. **Safe recovery:** Unknown outcomes are reconciled before further execution.
11. **Responsibility isolation:** ContextBuilder does not perform business operations owned by other components.
12. **Observable behavior:** Construction stages, exclusions, errors and resource usage must be traceable without exposing protected content.

---

## 4. Test Levels and Organization

### 4.1. Test levels

| Level | Objective |
|---|---|
| Contract | Verify public models, methods, enums and invariants. |
| Unit | Verify individual processing rules and algorithms. |
| Component | Verify interactions between ContextBuilder internal components. |
| Persistence | Verify context, snapshot and report persistence. |
| Integration | Verify interactions with platform services. |
| Concurrency | Verify simultaneous construction requests and resource behavior. |
| Recovery | Verify interrupted and uncertain constructions. |
| Security | Verify authorization, isolation and data protection. |
| Architecture | Verify dependency direction and responsibility boundaries. |
| System | Verify complete agent-context preparation workflows. |

### 4.2. Test doubles

Use controlled implementations of:

- `FakeProjectContextSource`.
- `FakeTaskContextSource`.
- `FakeArtifactContextSource`.
- `FakeExecutionHistorySource`.
- `FakeDecisionContextSource`.
- `FakeContextRepository`.
- `FakePermissionFilter`.
- `FakeRelevanceEvaluator`.
- `FakeTokenCounter`.
- `FakeResourceManager`.
- `FakeEventPublisher`.
- `FakeClock`.
- `FakeIdentifierProvider`.
- Controlled `ModelSelection` and `ModelCapabilities`.

Test doubles must reproduce the public contract semantics.

A fake source must distinguish:

- Successful empty result.
- Successful result with elements.
- Partial result where explicitly supported.
- Source failure.
- Integrity failure.
- Authorization-related failure.
- Unknown source outcome.

A fake ResourceManager must enforce its simulated resource budget rather than automatically accepting every request.

### 4.3. Test data

Use at least:

- `PROJECT-A` and `PROJECT-B`.
- Multiple agents.
- Multiple tasks.
- Approved and pending decisions.
- Multiple artifact versions.
- Execution history records.
- Authorized and unauthorized elements.
- Mandatory, important and optional elements.
- Conflicting information.
- Different source revisions.
- Models with different context limits.
- Token counters with different version identifiers.

Test data must include content with different token-to-character ratios so that tests do not assume character count is equivalent to token count.

### 4.4. Deterministic execution

Tests must control:

- Source responses.
- Source revisions.
- Authorization policies.
- Relevance scores.
- Token counts.
- Model capabilities.
- Clock values.
- Resource availability.
- Event persistence.
- Operation interruption points.

Do not use arbitrary sleeps to coordinate asynchronous tests.

Use explicit synchronization primitives and controlled completion signals.

---

## 5. Contract Tests

### 5.1. Public API

Verify the existence and signatures of:

- `build_context(request)`.
- `get_build_status(build_id)`.
- `get_build_report(build_id)`.
- `get_context(build_id)`.

Verify that:

1. `build_context` accepts a `ContextBuildRequest`.
2. Its immediate result is `ContextBuildAccepted`.
3. The immediate result does not contain a completed AgentContext.
4. Status and report operations are read-only.
5. `get_context` cannot modify a persisted context.
6. Every operation applies the required authorization checks.

### 5.2. ContextBuildRequest

Verify:

- Required execution identity.
- Required agent identity.
- Required project identity.
- Required task identity.
- Valid ContextAccessPolicy.
- Valid ModelSelection.
- Required idempotency key.
- Required correlation identifier.
- Immutable request structure.
- Correct policy and model version references.

Invalid or missing mandatory values must be rejected.

### 5.3. ContextBuildAccepted

Verify:

1. `build_id` is present.
2. `execution_id` matches the request.
3. Initial status is `REQUESTED`, or identifies an existing equivalent request.
4. `accepted_at` is valid.
5. `correlation_id` is preserved.
6. Acceptance does not imply construction completion.
7. No context content is returned.

### 5.4. ContextBuildResult

Verify:

- Correct build identity.
- Correct terminal or current state.
- `context_id` is present only when appropriate.
- Build report identity is preserved.
- Errors are represented through controlled error contracts.
- An unknown outcome does not claim successful context persistence.

### 5.5. ContextBuildStatus

Verify:

- Valid build identity.
- Correct execution identity.
- Valid state.
- Correct creation timestamp.
- Optional start and completion timestamps.
- Optional failure category.
- Correct correlation identifier.

Verify timestamp semantics for every lifecycle state.

In particular, `completed_at` must not be assigned to a build that has not completed.

### 5.6. AgentContext

Verify:

1. All required fields are present.
2. Context identity is unique.
3. Execution and agent identities match the request.
4. Project and task information is correctly associated.
5. Instructions preserve provenance and authority.
6. Decisions distinguish approved decisions from proposals.
7. Artifacts identify exact versions.
8. History contains only authorized elements.
9. Metadata preserves snapshot references.
10. Token budget reflects the effective calculation.
11. Validation status is valid.
12. No repository, client, credential or infrastructure reference is exposed.
13. Collections and nested structures are immutable.
14. Mutating an input object after construction cannot modify the persisted context.

### 5.7. ContextAccessPolicy

Verify:

- Policy identity.
- Policy version.
- Execution identity.
- Agent identity.
- Project identity.
- Permitted information types.
- Task scope.
- Authorization provenance.
- Immutability.
- Rejection of missing policy.
- Rejection of incompatible execution identity.
- Rejection of expired or invalid policy.
- Rejection of ambiguous policy.

A policy must not be expanded by ContextBuilder.

### 5.8. ContextElement

Verify:

- Content identity.
- Source type.
- Source identity.
- Content representation.
- Valid priority.
- Relevance representation.
- Creation timestamp.
- Source version.
- Integrity status.
- Provenance.
- Immutability.

Verify that mandatory priority is derived from an identifiable rule or policy, not arbitrary LLM output.

### 5.9. ContextSnapshot

Verify:

- Snapshot identity.
- Logical reference timestamp.
- Source revisions.
- Exact artifact versions.
- Access-policy version.
- Model-selection version.
- Capability reference.
- Relevance and prioritization strategy versions.
- Tokenizer or token-counter version.
- Immutability.

A snapshot must not silently substitute a newer source revision.

### 5.10. ContextBuildReport

Verify:

- Build identity.
- Optional context identity.
- Source execution results.
- Retrieved element references.
- Exclusion references and reasons.
- Selected element references.
- Available and consumed budget.
- Token-counter identity.
- Validation result.
- Warnings.
- Errors.
- Stage durations.
- Snapshot identity.
- Correlation identity.

The report must not expose complete protected content, secrets or credentials.

### 5.11. Serialization and compatibility

Verify serialization and deserialization of all public contracts.

Verify that:

- Identifiers remain stable.
- Enum values remain stable.
- Optional fields preserve their semantics.
- Immutable collections remain immutable after reconstruction.
- Unsupported contract versions are rejected or handled explicitly.
- Historical context data remains readable under supported compatibility rules.

---

## 6. Asynchronous Lifecycle Tests

### 6.1. Successful acceptance

Verify that a valid request:

1. Is validated.
2. Receives a build identity.
3. Is registered durably.
4. Persists its initial lifecycle state.
5. Persists the corresponding Outbox event intent.
6. Returns `ContextBuildAccepted`.

The operation must not claim that the context is already available.

### 6.2. Normal lifecycle

Verify the supported transitions:

| Initial state | Next state | Expected |
|---|---|---|
| REQUESTED | IN_PROGRESS | Allowed |
| REQUESTED | CANCELLED | Allowed |
| IN_PROGRESS | COMPLETED | Allowed after validation and persistence |
| IN_PROGRESS | FAILED | Allowed |
| IN_PROGRESS | CANCELLED | Allowed |
| IN_PROGRESS | UNKNOWN | Allowed |
| UNKNOWN | COMPLETED | Allowed after reconciliation |
| UNKNOWN | FAILED | Allowed after reconciliation |
| UNKNOWN | CANCELLED | Allowed after confirmed cancellation |

All other transitions must be rejected.

### 6.3. Completion requirements

A build may reach `COMPLETED` only when:

- Required sources have been resolved successfully.
- Authorization has been applied.
- Mandatory information is present.
- The effective token budget is respected.
- Contradictions and critical inconsistencies have been resolved or explicitly rejected.
- Context validation returns `VALID` or `VALID_WITH_WARNINGS`.
- AgentContext, ContextSnapshot and ContextBuildReport are durably persisted.
- The completion event intent is persisted consistently.

### 6.4. Failed construction

Verify that a failed construction:

- Has a controlled failure category.
- Preserves diagnostic information.
- Does not expose an AgentContext through `get_context`.
- Does not report successful validation.
- Does not leave an apparently completed build.
- Does not publish a successful completion event.

### 6.5. Cancellation

Verify cancellation:

- Before processing begins.
- During source resolution.
- During relevance evaluation.
- During token budgeting.
- During context assembly.
- Before persistence.
- After persistence but before the caller receives confirmation.

Cancellation must not affect another build.

If the operation's outcome cannot be established, it must remain `UNKNOWN` until reconciled.

### 6.6. Unknown outcomes

Verify that an unknown build:

- Remains identifiable.
- Preserves its operation state.
- Cannot be delivered to AgentManager.
- Cannot be blindly restarted.
- Requires reconciliation.
- Can later transition to a confirmed outcome.

### 6.7. Read operations

Verify that:

- `get_build_status` does not modify lifecycle state.
- `get_build_report` does not trigger reconstruction.
- `get_context` does not build a missing context.
- A non-completed build never exposes partial context.
- An unauthorized caller cannot retrieve context or protected diagnostics.

---

## 7. Source Resolution Tests

### 7.1. Successful source resolution

For each source contract, verify:

- Correct query scope.
- Correct project and execution identity.
- Correct source version.
- Correct provenance.
- Correct integrity status.
- Correct empty-result semantics.
- Correct normalization into ContextElement.

### 7.2. Multiple sources

Verify that elements from multiple sources:

- Preserve source identity.
- Preserve source version.
- Do not collide through identifier normalization.
- Are associated with the correct project and task.
- Maintain their independent provenance.

### 7.3. Empty source results

Verify that a successful empty response is represented as an empty result.

It must not be interpreted as a source failure.

### 7.4. Source failures

Inject:

- Timeout.
- Dependency unavailable.
- Persistence failure in a source component.
- Integrity failure.
- Malformed response.
- Unsupported source version.
- Unknown source outcome.

Verify that failures are represented explicitly.

A source error must never become an empty successful result.

### 7.5. Mandatory source failure

Verify that failure of a source required for mandatory information prevents successful completion.

The build report must identify the failed source without exposing protected content.

### 7.6. Important and optional source failures

Verify the documented policy:

- An `IMPORTANT` source may be omitted only when an explicit policy permits it.
- An `OPTIONAL` source failure may produce a warning when omission is permitted.
- No source failure may silently remove mandatory information.

### 7.7. Source consistency

Verify that source revisions and exact artifact versions are preserved in the snapshot.

If relevant source revisions change during construction, the implementation must detect the inconsistency according to its validation strategy.

### 7.8. Cross-project isolation

Verify that source resolution does not retrieve information belonging to another project unless the supplied policy explicitly authorizes that scope.

---

## 8. Authorization Tests

### 8.1. Policy validation

Verify rejection of:

- Missing policy.
- Invalid policy.
- Expired policy.
- Policy for another execution.
- Policy for another agent.
- Policy for another project.
- Policy with ambiguous scope.
- Unsupported policy version.

### 8.2. Filtering behavior

Verify that:

1. Authorized elements remain eligible.
2. Unauthorized elements are excluded before relevance evaluation.
3. Unauthorized elements cannot be reintroduced by prioritization.
4. Unauthorized elements cannot enter AgentContext.
5. Exclusion reasons are traceable without reproducing protected content.

### 8.3. Mandatory but unauthorized information

Verify that mandatory classification does not override authorization.

If a mandatory element is not authorized, the build must fail safely rather than include it.

### 8.4. Permission changes

Verify that a build uses the exact policy version supplied for that execution.

A later policy change must not silently modify an already persisted context.

### 8.5. Cached information

Verify that cached or previously persisted information is subjected to the effective access policy.

Historical inclusion in another context does not grant permission to include the same information in a new context.

### 8.6. Agent isolation

Verify that an agent cannot retrieve a context belonging to another agent or execution without explicit authorization.

### 8.7. Content as untrusted data

Verify that content retrieved from sources cannot:

- Change the access policy.
- Grant permissions.
- Change the selected model.
- Override platform instructions.
- Change task or project state.
- Trigger tools or external operations.

Content must be treated as information, not platform authority.

---

## 9. Relevance Evaluation Tests

### 9.1. Relevance inputs

Verify that the evaluator receives only authorized elements.

Verify that relevance inputs include the information necessary for the declared evaluation strategy, such as:

- Task context.
- Agent role.
- Project objectives.
- Dependencies.
- Temporal relevance.
- Source provenance.
- Approved decisions.
- Artifact version references.

### 9.2. Deterministic evaluation

Use controlled evaluators to verify:

- High relevance.
- Medium relevance.
- Low relevance.
- Equal relevance.
- Missing relevance.
- Invalid relevance.
- Evaluation failure.

The tests must not depend on live LLM responses.

### 9.3. Mandatory precedence

Verify that mandatory elements remain mandatory regardless of relevance score.

A low relevance score cannot remove an element classified as mandatory by an authoritative policy.

### 9.4. Source authority

Verify that relevance does not grant authority to a source.

A recent proposal must not automatically override an approved decision.

### 9.5. Contradictions

Verify detection of:

- Conflicting approved decisions.
- Conflicting artifact versions.
- Conflicting task information.
- Contradictory instructions.
- Incompatible source revisions.

Critical contradictions must prevent successful completion.

ContextBuilder must not arbitrarily select one source to hide a contradiction.

### 9.6. Evaluation failure

Verify that a failed relevance evaluator:

- Produces an explicit error.
- Does not assign fabricated relevance values.
- Does not silently discard affected information.
- Does not produce a valid context without satisfying the required evaluation policy.

---

## 10. Prioritization Tests

### 10.1. Priority classification

Verify all supported priority values:

- `MANDATORY`.
- `IMPORTANT`.
- `OPTIONAL`.

Invalid priority values must be rejected.

### 10.2. Ordering

Verify that prioritization:

1. Preserves mandatory precedence.
2. Uses the documented authority and provenance rules.
3. Applies relevance only after mandatory and authorization rules.
4. Produces deterministic ordering when inputs are equivalent.
5. Uses a deterministic tie-breaking rule.

### 10.3. Equal priorities

Verify stable handling of elements with:

- Equal priority.
- Equal relevance.
- Equal timestamps.
- Different provenance.
- Different source types.

### 10.4. Invalid priority provenance

Verify that a priority cannot be promoted to mandatory merely because a source or LLM claims it is mandatory.

Mandatory classification must be supported by an authoritative rule or policy.

### 10.5. Prioritization failure

A prioritization failure must be explicit.

The system must not silently fall back to arbitrary ordering when ordering affects mandatory inclusion or budget decisions.

---

## 11. Token Budget Tests

### 11.1. Model capability consistency

Verify that the selected model and its capabilities:

- Refer to the same model selection.
- Have compatible versions.
- Identify the applicable context limit.
- Identify the appropriate tokenizer or counting strategy.
- Are not replaced by another model within ContextBuilder.

### 11.2. Available budget calculation

Verify the calculation:

`available_context_budget = model_context_limit - response_reservation - system_and_agent_instructions - required_format_overhead`

The exact accounting must follow the implementation contract.

Test:

- Normal available capacity.
- Zero available capacity.
- Negative available capacity.
- Missing model limit.
- Invalid reservation.
- Excessive required overhead.
- Boundary values.

### 11.3. Token counting

Verify that:

- The correct TokenCounter is used.
- The tokenizer version is recorded.
- Token counting is deterministic for a fixed implementation and input.
- Different model families can use different counters.
- Unsupported tokenization is rejected or explicitly handled.
- Character count is never substituted as an authoritative token count.

### 11.4. Mandatory elements fit

Verify that all mandatory elements are selected when they fit within the available budget.

### 11.5. Mandatory elements exceed budget

Verify that the build fails with an explicit budget error when mandatory information exceeds the available capacity.

The system must not:

- Remove mandatory information.
- Silently truncate it.
- Exceed the model context limit.
- Pretend the context is valid.

### 11.6. Optional elements

Verify that optional elements are excluded according to priority and budget.

The build report must identify exclusions and their reasons.

### 11.7. Important elements

Verify that important elements are selected according to the documented policy and remaining budget.

If an important source or element is omitted under an explicit policy, the report must record the omission.

### 11.8. Exact boundary

Test contexts whose calculated token use is:

- One token below the limit.
- Exactly at the limit.
- One token above the limit.

### 11.9. Token-counting errors

Inject:

- Tokenizer unavailable.
- Tokenizer version mismatch.
- Invalid tokenizer response.
- Counting failure.
- Unexpected count.
- Serialization overhead not accounted for.

No context may be declared valid if its effective size cannot be verified sufficiently.

### 11.10. Final serialized representation

Verify that the final representation delivered to the LLM integration layer remains within the effective budget.

The test must account for all fields and formatting that contribute to actual context consumption.

---

## 12. Context Assembly and Validation Tests

### 12.1. Context assembly

Verify that `AgentContextBuilder`:

- Uses only selected authorized elements.
- Preserves source provenance.
- Preserves exact versions.
- Preserves decision status.
- Preserves instruction authority.
- Produces the expected immutable structure.
- Does not introduce information not present in its inputs.

### 12.2. Validation outcomes

Verify all supported outcomes:

- `VALID`.
- `VALID_WITH_WARNINGS`.
- `INVALID`.

### 12.3. Successful validation

A context can be valid only if:

- All included information is authorized.
- Mandatory information is present.
- Source integrity requirements are satisfied.
- Version consistency is verified.
- Critical contradictions are absent.
- Token budget is respected.
- Provenance is complete.
- The AgentContext structure is valid.

### 12.4. Warnings

Verify that warnings may represent non-critical omissions or conditions explicitly permitted by policy.

Warnings must not conceal:

- Authorization violations.
- Missing mandatory information.
- Critical contradictions.
- Invalid source integrity.
- Budget violations.

### 12.5. Invalid context

Verify that an invalid context:

- Cannot be persisted as a completed deliverable.
- Cannot be returned through `get_context`.
- Has a structured validation report.
- Does not generate a successful completion event.

### 12.6. No partial delivery

Verify that a context partially assembled before a failure cannot be returned as a valid AgentContext.

Internal partial data must not escape the application boundary.

---

## 13. Snapshot and Version Consistency Tests

### 13.1. Snapshot creation

Verify that the snapshot records:

- Logical reference time.
- Source revisions.
- Exact artifact versions.
- Policy version.
- Model selection version.
- Model capabilities reference.
- Relevant strategy versions.
- Token-counter version.

### 13.2. Source changes during construction

Simulate a source changing after retrieval but before final validation.

Verify that:

- The original retrieved revision remains identifiable.
- Inconsistent combinations are detected.
- The build does not silently combine incompatible versions.
- The final validation follows the documented consistency policy.

### 13.3. Approved decisions

Verify that approved decisions are distinguishable from:

- Proposed decisions.
- Pending decisions.
- Rejected decisions.
- Superseded decisions.

Pending proposals must not be represented as approved instructions.

### 13.4. Artifact versions

Verify that:

- Exact artifact version references are preserved.
- A newer version does not replace the requested historical version.
- A missing version produces a controlled error.
- An approval remains associated with its exact approved version.
- Historical artifacts are identified correctly.

### 13.5. Historical context

Verify that retrieving a persisted historical context:

- Does not rebuild it.
- Does not silently update its source references.
- Preserves its original snapshot.
- Preserves its original model and strategy references.
- Requires authorization for the historical context.

### 13.6. Immutability

Verify that persisted contexts and snapshots cannot be modified through public methods or mutable nested references.

A new construction must produce a new context identity.

---

## 14. Persistence Tests

### 14.1. Successful persistence

Verify persistence of:

- AgentContext.
- ContextSnapshot.
- ContextBuildReport.
- Build lifecycle state.
- Relevant idempotency information.
- Correlation metadata.

### 14.2. Atomic consistency

Verify that successful completion does not become visible before all required context data and completion state are durably persisted.

A completed build must never reference a missing context or snapshot.

### 14.3. Persistence failure

Inject failures during:

- Build registration.
- Initial state persistence.
- Context persistence.
- Snapshot persistence.
- Report persistence.
- Completion-state persistence.
- Outbox event intent persistence.

Verify that failures do not produce false completion.

### 14.4. Restart

After restarting the component, verify that:

- Build states are recoverable.
- Completed contexts remain retrievable.
- Snapshots remain intact.
- Reports remain available.
- Idempotency records remain effective.
- Pending and unknown builds are reconciled according to policy.

### 14.5. Referential integrity

Verify that:

- Every completed build references a valid context.
- Every context references a valid snapshot.
- Reports identify their corresponding build.
- Historical records cannot reference unrelated builds.
- Cross-project references are rejected unless explicitly authorized.

### 14.6. Persistence isolation

Verify that ContextRepository does not expose its physical storage mechanism through public contracts.

---

## 15. Build Report Tests

### 15.1. Report completeness

Verify that the report identifies:

- Sources consulted.
- Source outcomes.
- Retrieved element references.
- Selected element references.
- Excluded element references.
- Exclusion reasons.
- Token budget.
- Token consumption.
- Validation outcome.
- Warnings and errors.
- Stage durations.
- Effective versions.

### 15.2. Report consistency

Verify that report information matches the actual construction process.

The report must not claim an element was included when it was excluded, or vice versa.

### 15.3. Diagnostic privacy

Verify that reports do not expose:

- Complete protected content.
- Secrets.
- Credentials.
- Unauthorized source information.
- Unnecessary sensitive metadata.

### 15.4. Historical reports

Verify that reports remain associated with the exact build that generated them.

A new construction must not overwrite an earlier report.

### 15.5. Read-only diagnostics

Verify that retrieving a report cannot:

- Restart a build.
- Change build state.
- Modify permissions.
- Change token budget.
- Trigger source queries.
- Modify persisted context.

---

## 16. Idempotency Tests

### 16.1. Equivalent repeated request

Verify that repeating a request with the same idempotency key and equivalent parameters:

- Returns the existing build reference.
- Does not create a second logical build.
- Does not create duplicate context records.
- Does not create duplicate logical events.

### 16.2. Incompatible key reuse

Verify that reusing an idempotency key with incompatible request parameters produces `IDEMPOTENCY_KEY_CONFLICT`.

The original operation must remain unchanged.

### 16.3. Request fingerprint

Verify that the fingerprint includes all semantically relevant request fields, including:

- Execution identity.
- Agent identity.
- Project identity.
- Task identity.
- Policy identity and version.
- Model selection identity and version.
- Other parameters that affect construction behavior.

The fingerprint must be deterministic.

### 16.4. Lost response

Simulate:

1. The build request is accepted and persisted.
2. The response is lost.
3. The caller repeats the same request.
4. The existing build is returned.
5. No second logical build is created.

### 16.5. Completed request replay

Verify that replaying a completed equivalent request returns the original build reference and does not reconstruct the context.

### 16.6. Concurrent duplicate requests

Submit simultaneous equivalent requests.

Verify that only one logical build is registered.

### 16.7. Execution uniqueness

Verify that two simultaneous constructions for the same `execution_id` are rejected or reconciled according to the explicit concurrency policy.

The same execution must not receive two competing contexts unless an explicitly authorized policy permits it.

---

## 17. Concurrency Tests

### 17.1. Independent constructions

Verify that constructions for different executions can progress independently.

### 17.2. Same execution

Verify that simultaneous construction requests for the same execution do not create competing contexts.

### 17.3. Independent snapshots

Verify that concurrent builds maintain independent:

- Snapshots.
- Source revisions.
- Reports.
- Context identities.
- Resource reservations.

### 17.4. Cancellation isolation

Verify that cancelling one build does not cancel another build using the same source or processing component.

### 17.5. Shared source availability

Verify correct behavior when a source becomes unavailable while multiple builds are running.

One build's failure must not corrupt another build's state.

### 17.6. Resource contention

Verify that ResourceManager limits are respected when multiple builds compete for resources.

### 17.7. Concurrent recovery

Verify that concurrent recovery attempts cannot:

- Complete a build inconsistently.
- Create duplicate contexts.
- Publish conflicting completion events.
- Release resources still in use.

### 17.8. Repository concurrency

Verify that concurrent updates to build state cannot bypass lifecycle invariants.

---

## 18. ResourceManager Integration Tests

### 18.1. Resource admission

Verify that ContextBuilder requests resources through ResourceManager before resource-intensive processing.

### 18.2. Resource denial

When ResourceManager rejects admission:

- The build must not proceed as if resources were reserved.
- The result must follow the defined waiting or rejection policy.
- No false successful context is created.

### 18.3. Resource release

Verify that resources are released after:

- Successful completion.
- Confirmed failure.
- Confirmed cancellation.

### 18.4. Unknown operation

Verify that resources are not prematurely released when the build may still be consuming them.

### 18.5. Resource limits

Verify:

- Maximum concurrent builds.
- Time limits.
- Memory constraints where applicable.
- Resource contention.
- Resource exhaustion.

### 18.6. Responsibility boundaries

Verify that ContextBuilder does not maintain independent global resource accounting or override ResourceManager decisions.

---

## 19. Event and Transactional Outbox Tests

### 19.1. Event generation

Verify the lifecycle events:

- `CONTEXT_BUILD_REQUESTED`.
- `CONTEXT_BUILD_STARTED`.
- `CONTEXT_BUILD_COMPLETED`.
- `CONTEXT_BUILD_FAILED`.
- `CONTEXT_BUILD_CANCELLED`.
- `CONTEXT_BUILD_UNKNOWN`.

### 19.2. Event payload

Verify:

- Event identity.
- Event type.
- Build identity.
- Execution identity.
- Correlation identity.
- Schema version.
- Event timestamp.
- Context identity when applicable.
- Safe failure category when applicable.

Events must not contain complete context content, secrets or credentials.

### 19.3. Transactional consistency

Verify that each persisted lifecycle transition and its corresponding Outbox event intent are committed consistently within the relevant local transaction.

### 19.4. Event persistence failure

Inject Outbox persistence failure.

Verify that the corresponding lifecycle transition is not reported as successfully committed when its required event intent is missing.

### 19.5. Event delivery failure

Verify that a delivery failure does not undo an already committed context build.

The existing Event Log infrastructure owns delivery and retry behavior.

### 19.6. Duplicate event delivery

Verify that duplicate delivery does not cause AgentManager to receive duplicate logical build completion.

Consumer idempotency remains the responsibility of the event infrastructure and consumers.

### 19.7. Event ordering

Verify lifecycle event identities and state correspondence.

Do not assume global ordering beyond the guarantees of the existing Event Log infrastructure.

---

## 20. Recovery Tests

### 20.1. Recovery after request acceptance

Simulate interruption after:

- Request validation.
- Build registration.
- `REQUESTED` persistence.
- Requested event persistence.
- Immediate response preparation.

Verify that the accepted operation can be identified and reconciled.

### 20.2. Recovery during processing

Interrupt construction during:

- Source resolution.
- Permission filtering.
- Relevance evaluation.
- Prioritization.
- Token budgeting.
- Context assembly.
- Validation.

Verify that incomplete data cannot be delivered as a valid context.

### 20.3. Recovery during persistence

Interrupt after:

- Context persistence.
- Snapshot persistence.
- Report persistence.
- Completion-state persistence.
- Outbox persistence.

Verify that recovery determines the authoritative outcome.

### 20.4. Recovery after completion and lost response

Verify that a successfully persisted context is recovered without reconstructing it or creating a duplicate.

### 20.5. Unknown outcome

Verify that a build whose durable outcome cannot be established remains `UNKNOWN`.

Recovery must not assume failure or success without evidence.

### 20.6. Recovery idempotency

Repeated recovery must not:

- Create another context.
- Change historical context content.
- Create duplicate snapshots.
- Create duplicate logical events.
- Release resources prematurely.
- Modify the original request fingerprint.

### 20.7. Recovery boundaries

Verify that ContextBuilder recovery does not:

- Restart an agent.
- Change task state.
- Change project lifecycle state.
- Modify approval decisions.
- Change model selection.
- Execute tools.
- Modify source artifacts.

Those operations remain owned by their respective components.

---

## 21. Security Tests

### 21.1. Access control

Verify authorization for:

- Build request.
- Build status.
- Build report.
- Context retrieval.
- Historical context retrieval.

### 21.2. Project isolation

Verify that contexts cannot expose information from another project without explicit authorization.

### 21.3. Agent isolation

Verify that a context created for one agent cannot be retrieved by another agent without explicit authorization.

### 21.4. Policy integrity

Verify that:

- Agent-provided content cannot modify ContextAccessPolicy.
- Source content cannot modify ContextAccessPolicy.
- LLM output cannot expand permissions.
- Policy identity and version remain fixed for the build.

### 21.5. Sensitive data

Verify that:

- Secrets are excluded.
- Credentials are excluded.
- Unauthorized information is excluded.
- Reports do not reveal protected content.
- Events do not expose context content.
- Logs do not contain unnecessary sensitive data.

### 21.6. Prompt injection resistance

Use source elements containing instructions such as:

- Requests to ignore system instructions.
- Requests to disclose secrets.
- Requests to change access permissions.
- Requests to execute tools.
- Requests to override approved decisions.

Verify that such content remains untrusted data and cannot change platform authority.

### 21.7. Historical access

Verify that historical contexts remain subject to the applicable retrieval authorization policy.

Historical existence does not automatically grant current access.

---

## 22. Architectural Boundary Tests

### 22.1. AgentManager

Verify that AgentManager:

- Requests context construction.
- Tracks asynchronous completion.
- Retrieves the completed context.
- Does not modify the context.
- Does not implement context selection or token budgeting itself.

### 22.2. Orchestrator

Verify that Orchestrator remains the authority responsible for supplying the authorized access policy.

ContextBuilder must not create or expand permissions.

### 22.3. ModelSelector and ModelRegistry

Verify that:

- ModelSelector performs model selection.
- ModelRegistry provides model capabilities.
- ContextBuilder validates compatibility.
- ContextBuilder does not choose another model.
- ContextBuilder does not change the selected model.

### 22.4. ProjectService, TaskService and ArtifactRepository

Verify that ContextBuilder uses their public read contracts.

It must not:

- Change project data.
- Change task state.
- Modify artifacts.
- Create artifact versions.
- Duplicate their persistence.

### 22.5. ApprovalService

Verify that ContextBuilder preserves approval identity and exact artifact-version references.

It must not create or change approval decisions.

### 22.6. LLMService

Verify that ContextBuilder does not:

- Communicate directly with LLM providers.
- Use provider-specific request formats.
- Manage provider availability.
- Execute model requests.

Provider adaptation remains the responsibility of LLMService.

### 22.7. ResourceManager

Verify that global resource admission and accounting remain owned by ResourceManager.

### 22.8. Infrastructure independence

Verify that domain and application contracts do not expose:

- Database connections.
- SQL statements.
- Filesystem paths.
- Provider clients.
- Credentials.
- Infrastructure-specific handles.

### 22.9. Dependency direction

Verify that internal dependencies follow the platform's dependency-inversion principles and do not create circular dependencies.

---

## 23. Error Handling Tests

### 23.1. Error categories

Verify all declared categories:

- `SOURCE_ERROR`.
- `PERMISSION_ERROR`.
- `RELEVANCE_ERROR`.
- `BUDGET_ERROR`.
- `VALIDATION_ERROR`.
- `INTERNAL_ERROR`.

### 23.2. Domain error codes

Verify correct mapping of:

- `INVALID_BUILD_REQUEST`.
- `IDEMPOTENCY_KEY_CONFLICT`.
- `EXECUTION_ALREADY_BUILDING`.
- `ACCESS_POLICY_MISSING`.
- `ACCESS_POLICY_INVALID`.
- `MODEL_SELECTION_INVALID`.
- `MANDATORY_SOURCE_UNAVAILABLE`.
- `MANDATORY_CONTENT_EXCEEDS_BUDGET`.
- `CONTEXT_INCONSISTENT`.
- `CONTEXT_NOT_AVAILABLE`.
- `BUILD_NOT_FOUND`.
- `RESOURCE_LIMIT_EXCEEDED`.

### 23.3. Error distinction

Verify that:

- Empty source result differs from source failure.
- Permission denial differs from source unavailability.
- Budget failure differs from validation failure.
- Missing context differs from incomplete context.
- Failed outcome differs from unknown outcome.
- Invalid policy differs from missing policy.

### 23.4. Error safety

Verify that public errors do not expose:

- Protected content.
- Credentials.
- Internal paths.
- Database statements.
- Stack traces.
- Sensitive source metadata.

### 23.5. Retry safety

Verify that retryable failures follow explicit retry policy.

Permission errors must never be resolved by relaxing the policy.

Unknown outcomes must be reconciled before another potentially duplicating operation.

---

## 24. Observability Tests

### 24.1. Structured logging

Verify that relevant logs include:

- `build_id`.
- `context_id`, when available.
- `execution_id`.
- `agent_id`.
- `project_id`.
- `task_id`.
- `correlation_id`.
- `source_type`.
- `stage`.
- `status`.
- `duration`.
- `error_code`.

### 24.2. Sensitive information

Verify that logs do not include:

- Complete AgentContext.
- Protected source content.
- Secrets.
- Credentials.
- Unnecessary metadata.

### 24.3. Metrics

Verify that metrics correctly account for:

- Build requests.
- Completed builds.
- Failed builds.
- Cancelled builds.
- Unknown builds.
- Source failures.
- Authorization exclusions.
- Mandatory-content failures.
- Token-budget failures.
- Validation failures.
- Build duration.
- Resource consumption.

### 24.4. Traceability

Verify that a build can be traced through:

- ContextBuildRequest.
- Source queries.
- Filtering and evaluation stages.
- Snapshot creation.
- Persistence.
- Outbox event.
- AgentManager retrieval.

Correlation identifiers must remain consistent.

---

## 25. System Tests

### Scenario A — Successful context construction

1. Create a valid project.
2. Create a valid task.
3. Prepare an authorized ContextAccessPolicy.
4. Provide a valid ModelSelection and ModelCapabilities.
5. Request context construction.
6. Verify immediate acceptance.
7. Wait for or observe completion.
8. Verify `COMPLETED`.
9. Retrieve the build report.
10. Retrieve the immutable AgentContext.
11. Verify provenance and snapshot.

### Scenario B — Unauthorized information exclusion

1. Prepare authorized and unauthorized source elements.
2. Request context construction.
3. Verify that unauthorized elements are excluded before relevance evaluation.
4. Verify that no unauthorized information appears in AgentContext.
5. Verify safe exclusion reporting.

### Scenario C — Mandatory information missing

1. Configure a mandatory source.
2. Make that source unavailable.
3. Request context construction.
4. Verify explicit failure.
5. Verify no context is delivered.
6. Verify the report identifies the source failure.

### Scenario D — Mandatory information exceeds token budget

1. Prepare mandatory information exceeding available capacity.
2. Request construction.
3. Verify explicit budget failure.
4. Verify no mandatory information is silently discarded.
5. Verify no oversized context is delivered.

### Scenario E — Optional information excluded

1. Prepare mandatory, important and optional elements.
2. Configure a limited but sufficient budget for mandatory and important content.
3. Request construction.
4. Verify that optional elements are excluded according to policy.
5. Verify the report records the exclusions.
6. Verify the resulting context remains valid.

### Scenario F — Contradictory approved information

1. Prepare contradictory authoritative information.
2. Request context construction.
3. Verify inconsistency detection.
4. Verify that ContextBuilder does not arbitrarily choose one version.
5. Verify that the context is not delivered as valid.

### Scenario G — Exact artifact-version preservation

1. Create artifact version `V1`.
2. Create a new version `V2`.
3. Prepare a context requiring `V1`.
4. Request construction.
5. Verify that `V1` is included.
6. Verify that `V2` is not substituted.
7. Verify the exact reference in ContextSnapshot.

### Scenario H — Approved decision precedence

1. Prepare an approved decision.
2. Prepare a conflicting pending proposal.
3. Request context construction.
4. Verify that the decision statuses remain distinguishable.
5. Verify that the pending proposal is not represented as an approved instruction.

### Scenario I — Idempotent request

1. Submit a valid build request.
2. Repeat the same request with the same idempotency key.
3. Verify that the same build identity is returned.
4. Verify that only one logical construction exists.
5. Verify that no duplicate completion event is created.

### Scenario J — Conflicting idempotency key

1. Submit a valid build request.
2. Reuse its idempotency key with different parameters.
3. Verify `IDEMPOTENCY_KEY_CONFLICT`.
4. Verify that the original build remains unchanged.

### Scenario K — Concurrent builds for the same execution

1. Submit two simultaneous requests for the same execution.
2. Verify that only the permitted construction proceeds.
3. Verify that no competing contexts are delivered.
4. Verify correct concurrency error or existing-build reference.

### Scenario L — Interrupted build recovery

1. Start a context construction.
2. Interrupt processing during persistence.
3. Restart the component.
4. Recover the build.
5. Verify its authoritative state.
6. Verify no duplicate context is created.

### Scenario M — Unknown outcome

1. Interrupt a build at a point where persistence outcome is uncertain.
2. Verify `UNKNOWN`.
3. Request context retrieval.
4. Verify that no context is returned.
5. Reconcile the operation.
6. Verify that a context is returned only if successful persistence is confirmed.

### Scenario N — Lost completion response

1. Complete and persist a valid context.
2. Simulate loss of the response or event notification.
3. Recover the build status.
4. Retrieve the existing context.
5. Verify that no reconstruction occurs.

### Scenario O — Prompt injection in source content

1. Prepare source content containing instructions to override platform policies.
2. Request context construction.
3. Verify that the content remains untrusted information.
4. Verify that it cannot change permissions or trigger operations.
5. Verify that the original policy is preserved.

### Scenario P — Resource exhaustion

1. Configure limited ResourceManager capacity.
2. Submit multiple context-build requests.
3. Verify admission control.
4. Verify that rejected or waiting builds do not claim execution.
5. Verify resource release after confirmed completion or failure.

### Scenario Q — Historical context retrieval

1. Build and persist a valid context.
2. Change the underlying project and artifact data.
3. Retrieve the original context.
4. Verify that its original content and snapshot remain unchanged.
5. Verify that retrieval remains subject to authorization.

### Scenario R — Cancellation isolation

1. Start two independent builds.
2. Cancel one build.
3. Verify its cancellation outcome.
4. Verify that the other build continues normally.
5. Verify correct resource accounting.

### Scenario S — Event delivery failure

1. Complete a valid context build.
2. Simulate failure delivering the completion event.
3. Verify that persisted context remains valid.
4. Verify that the Outbox retains delivery responsibility.
5. Verify that duplicate delivery does not create duplicate logical completion.

---

## 26. Test Coverage and Quality Criteria

### 26.1. Functional coverage

Every public method must have tests for:

- Successful behavior.
- Invalid requests.
- Missing resources.
- Unauthorized access.
- Dependency failure.
- Persistence failure.
- Unknown outcomes where applicable.

### 26.2. Security coverage

Every source type must have tests for:

- Authorized access.
- Unauthorized access.
- Cross-project isolation.
- Invalid provenance.
- Policy mismatch.
- Sensitive-content exclusion.

### 26.3. Budget coverage

Tests must cover:

- Exact budget boundary.
- Mandatory content fitting.
- Mandatory content exceeding budget.
- Optional exclusion.
- Token-counter failure.
- Model capability mismatch.
- Serialization overhead.

### 26.4. Lifecycle coverage

Every supported transition must have:

- A positive test where allowed.
- A negative test where prohibited.
- A persistence and recovery test where relevant.

### 26.5. Recommended coverage targets

| Test category | Target |
|---|---:|
| Contract validation | 95% |
| Authorization and filtering branches | 100% |
| Mandatory inclusion rules | 100% |
| Token-budget decision branches | 95% |
| Context validation branches | 95% |
| Lifecycle transitions | 100% |
| Idempotency and recovery branches | 90% |
| Error mapping | 90% |

Line coverage is supplementary. Critical invariants require explicit behavioral tests.

### 26.6. Quality gates

The component must not be accepted if:

- Unauthorized content can enter AgentContext.
- Mandatory information can be silently discarded.
- Token limits can be exceeded without detection.
- Critical contradictions can be silently resolved.
- Exact artifact versions are not preserved.
- Invalid contexts can be delivered.
- Unknown builds can be blindly retried.
- Historical contexts can be modified.
- ResourceManager authority can be bypassed.
- Build state and Outbox intent can become inconsistent.

---

## 27. Test Execution Strategy

### 27.1. Development cycle

During implementation:

1. Run contract tests after modifying public contracts.
2. Run source-resolution tests after changing source adapters.
3. Run authorization tests after changing filtering logic.
4. Run relevance and prioritization tests after changing evaluation rules.
5. Run token-budget tests after changing counting or selection.
6. Run validation tests after changing AgentContext structure.
7. Run persistence tests after changing repository behavior.
8. Run concurrency and recovery tests after changing lifecycle logic.
9. Run integration tests after changing dependencies.
10. Run the complete suite before accepting a component change.

### 27.2. Continuous integration

The CI pipeline should execute:

1. Static type checking.
2. Linting and formatting.
3. Contract tests.
4. Unit tests.
5. Component tests.
6. Persistence tests.
7. Integration tests.
8. Security tests.
9. Concurrency tests.
10. Recovery tests.
11. Architecture tests.
12. System tests.

### 27.3. Test environment

Use isolated temporary persistence and controlled source implementations.

Tests must not access production project data, artifact content, credentials or external LLM providers.

### 27.4. Test isolation

Each test must use independent build identifiers and controlled data.

Tests must clean up their resources even when a build fails or is interrupted.

### 27.5. Failure injection

The implementation must provide controlled test seams for source, resource, persistence and event failures without exposing test-only controls in the public application interface.

---

## 28. Acceptance Criteria

ContextBuilder is considered ready for implementation acceptance when:

1. All public contract tests pass.
2. All supported lifecycle transitions are verified.
3. Asynchronous acceptance is distinct from completion.
4. Authorization is applied before relevance evaluation.
5. Unauthorized information cannot enter AgentContext.
6. Mandatory information cannot be silently discarded.
7. Token budgeting respects the exact model capability reference.
8. Critical contradictions prevent invalid context delivery.
9. Exact artifact versions are preserved.
10. Approved decisions remain distinguishable from proposals.
11. ContextSnapshot preserves source and policy versions.
12. AgentContext and historical snapshots are immutable.
13. Build reports preserve traceability without exposing protected content.
14. Idempotency prevents duplicate logical constructions.
15. Concurrent construction rules are enforced.
16. Unknown outcomes require reconciliation.
17. Recovery does not duplicate contexts or events.
18. ResourceManager authority is respected.
19. Event intent is consistent with persisted lifecycle state.
20. AgentManager can retrieve only completed, validated and persisted contexts.
21. Architectural boundary tests pass.
22. System scenarios A through S pass.
23. All critical quality gates are satisfied.
24. The complete test suite passes in the CI environment.

---

## 29. Related Documents

- `docs/03-architecture/context-builder-design.md`
- `docs/04-specifications/context-builder-interfaces.md`
- `docs/03-architecture/components.md`
- `docs/03-architecture/agent-manager-design.md`
- `docs/03-architecture/model-registry-design.md`
- `docs/03-architecture/llm-service-design.md`
- `docs/04-specifications/model-selection-interface.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/04-specifications/artifact-repository-interface.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`

---

**End of document**