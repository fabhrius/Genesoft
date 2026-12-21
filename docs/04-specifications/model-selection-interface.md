# ModelSelector — Public Interface Specification

**Project:** AI-Software-Development-Team  
**Document:** ModelSelector Public Interface  
**Version:** 0.2  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/04-specifications/model-selection-interface.md`

---

## 1. Purpose

This document defines the public interface and data contracts of `ModelSelector`.

It translates the architectural responsibilities established in:

- `docs/03-architecture/model-selector-design.md`

into explicit contracts suitable for implementation and testing.

ModelSelector resolves the model configuration for a specific agent invocation using:

- Applicable model assignments.
- Agent requirements.
- Task-specific requirements.
- Platform constraints and policies.
- Versioned catalog information provided by ModelRegistry.

It returns an immutable and versioned `ModelSelection`.

ModelSelector does not execute LLM requests, authorize invocations, reserve resources or monitor provider availability.

## 2. Interface Design Principles

The public interface follows these principles:

1. Requests and returned snapshots are immutable.
2. Model, provider and assignment versions are explicit.
3. Selection is deterministic for the same inputs and snapshots.
4. Assignment scope precedence is applied consistently.
5. Mandatory requirements cannot be removed by lower-authority inputs.
6. Unknown capabilities are not assumed to be supported.
7. Completed selections are immutable.
8. Fallback creates a new selection and preserves the original.
9. Authorization remains external to ModelSelector.
10. Public contracts do not expose repositories or persistence details.
11. Errors use stable platform error codes.
12. Secrets and credentials are never included in selection results.

## 3. Public Interface

### 3.1 ModelSelector

```python
class ModelSelector(Protocol):

    def select_model(
        self,
        request: "ModelSelectionRequest",
    ) -> "ModelSelectionResult":
        ...

    def resolve_fallback(
        self,
        request: "ModelFallbackRequest",
    ) -> "ModelSelectionResult":
        ...

    def get_selection(
        self,
        selection_id: str,
        execution_context: "ModelSelectionExecutionContext",
    ) -> "ModelSelectionQueryResult":
        ...
```

`select_model` resolves a model for a new invocation.

`resolve_fallback` evaluates a preconfigured alternative after an eligible execution failure. It does not authorize or execute a new invocation.

`get_selection` retrieves an existing immutable selection.

The interface does not expose methods to modify or delete completed selections.

### 3.2 Interface boundaries

ModelSelector does not provide:

- Provider invocation methods.
- Provider health checks.
- Resource reservation or release.
- Model or assignment registration.
- Model activation or approval.
- Agent selection.
- Invocation authorization.
- Arbitrary repository queries.
- Direct database access.

## 4. Common Contract Conventions

### 4.1 Identifiers

Identifiers are stable, non-empty strings.

The following identifiers are distinct:

- `selection_id`
- `model_id`
- `provider_id`
- `assignment_id`
- `agent_id`
- `task_id`
- `execution_id`
- `correlation_id`

An identifier must not be interpreted as a version reference.

### 4.2 Exact version references

Model and provider references use the platform's established definition reference:

```python
@dataclass(frozen=True)
class DefinitionReference:
    definition_id: str
    version: str
```

A reference identifies one exact definition version.

ModelSelector must not silently replace an unavailable version with a newer one.

### 4.3 Execution context

ModelSelector receives a trusted execution context from the platform.

```python
@dataclass(frozen=True)
class ModelSelectionExecutionContext:
    execution_id: str
    project_id: str
    correlation_id: str
    causation_id: str | None
```

The execution context provides traceability and execution scope.

It is not an authorization grant.

Actor identity and authorization decisions remain under the platform's trusted authorization mechanism and Orchestrator.

The caller must not use arbitrary agent-generated content to establish trusted execution identity.

## 5. Requirement Contracts

### 5.1 RequirementSource

Requirement sources are identified as:

- `PLATFORM`
- `AGENT`
- `TASK`
- `INVOCATION`

The source identifies where a requirement originated. It does not independently grant authority.

### 5.2 RequirementStrength

Requirements have one of two strengths:

- `MANDATORY`
- `OPTIONAL`

A mandatory requirement must be satisfied.

An optional requirement may be unmet if the resulting limitation is explicitly represented in the compatibility report and platform policy permits the selection.

### 5.3 CapabilityRequirement

```python
@dataclass(frozen=True)
class CapabilityRequirement:
    capability_id: str
    strength: "RequirementStrength"
    minimum_evidence_level: "CapabilityEvidenceLevel | None"
    source: "RequirementSource"
```

The minimum evidence level is optional only when the applicable platform policy defines a default.

An unknown or insufficient evidence level cannot satisfy a mandatory requirement.

### 5.4 ModelRequirements

```python
@dataclass(frozen=True)
class ModelRequirements:
    capabilities: tuple[CapabilityRequirement, ...]
    minimum_context_window: int | None
    minimum_output_limit: int | None
    required_input_modalities: frozenset[str]
    required_output_modalities: frozenset[str]
    required_response_format: str | None
    required_parameters: Mapping[str, object]
    optional_parameters: Mapping[str, object]
```

Requirements are immutable.

The effective requirements must preserve the source and strength of each requirement.

A task or invocation may add requirements but cannot remove mandatory agent or platform requirements.

The exact agent and task requirement structures remain owned by their respective domain contracts.

ModelSelector consumes their validated snapshots and does not redefine their business rules.

## 6. ModelSelectionRequest

```python
@dataclass(frozen=True)
class ModelSelectionRequest:
    agent_id: str
    task_id: str
    task_type: str | None
    requirements: ModelRequirements
    execution_context: ModelSelectionExecutionContext
    requested_parameters: Mapping[str, object]
    idempotency_key: str
```

### 6.1 Field semantics

- `agent_id`: identifies the agent definition whose requirements apply.
- `task_id`: identifies the task associated with the invocation.
- `task_type`: optional classification used by TASK-scope assignments when applicable.
- `requirements`: validated effective requirements supplied by the platform.
- `execution_context`: trusted execution and traceability context.
- `requested_parameters`: invocation-level inference parameters.
- `idempotency_key`: identifies repeated equivalent selection requests.

The request does not contain arbitrary model definitions or provider credentials.

ModelSelector obtains catalog definitions and assignments through ModelRegistry.

### 6.2 Requirement ownership

AgentRegistry owns agent definitions and their lifecycle.

TaskService owns task definitions and task-specific business information.

ModelSelector consumes the applicable requirement snapshots through the platform integration layer.

It does not modify agent definitions or task records.

## 7. Assignment Resolution Contract

### 7.1 AssignmentScope

Assignment scopes are:

- `TASK`
- `AGENT`
- `PLATFORM`

The precedence is:

1. TASK
2. AGENT
3. PLATFORM

### 7.2 Resolution rules

ModelSelector retrieves applicable active assignments through the ModelRegistry public interface.

It determines the highest-precedence scope containing applicable assignments.

Candidates within that scope are evaluated by priority.

If two applicable assignments have the same priority and no explicit tie-breaking rule exists, the result is `AMBIGUOUS_ASSIGNMENT`.

If a candidate is incompatible, the next candidate in the same applicable scope may be evaluated.

If no candidate in the highest-precedence applicable scope is compatible, selection fails.

ModelSelector must not silently move to a lower-precedence scope to bypass an incompatible higher-precedence assignment.

Platform-wide mandatory restrictions apply regardless of assignment scope.

### 7.3 Assignment snapshots

Each evaluated assignment must be identified by its exact version.

The selector must preserve:

- Assignment identifier.
- Assignment version.
- Scope.
- Priority.
- Exact model reference.
- Assignment configuration relevant to the selection.

ModelSelector does not create or modify assignments.

## 8. ModelSelection

### 8.1 Structure

```python
@dataclass(frozen=True)
class ModelSelection:
    selection_id: str

    execution_id: str
    agent_id: str
    task_id: str

    model_reference: DefinitionReference
    provider_reference: DefinitionReference

    adapter_id: str
    adapter_version: str
    model_identifier: str

    assignment_reference: DefinitionReference
    assignment_scope: "AssignmentScope"
    assignment_priority: int

    resolved_parameters: Mapping[str, object]

    requirements: ModelRequirements
    available_capabilities: tuple["ModelCapabilityEvidence", ...]

    compatibility_report: "ModelCompatibilityReport"

    configuration_version: str

    previous_selection_id: str | None
    selected_at: datetime
    correlation_id: str
```

### 8.2 Invariants

A ModelSelection:

1. Identifies one exact model version.
2. Identifies one exact provider version.
3. Identifies the assignment that produced the selection.
4. Contains the effective inference parameters.
5. Preserves the requirements used for compatibility evaluation.
6. Contains the compatibility result.
7. Contains no credentials or secret values.
8. Cannot be modified after creation.
9. Is not an authorization grant.
10. Does not guarantee runtime provider availability.

`previous_selection_id` is `None` for an initial selection.

For a fallback selection, it references the original selection from which recovery was requested.

### 8.3 Selection immutability

A completed selection is immutable.

Changes to model definitions, assignments or platform configuration do not alter an existing selection.

A new decision requires a new selection record.

## 9. Compatibility Contracts

### 9.1 CompatibilityStatus

The compatibility status is:

- `COMPATIBLE`
- `COMPATIBLE_WITH_WARNINGS`
- `INCOMPATIBLE`

Only `COMPATIBLE` and `COMPATIBLE_WITH_WARNINGS` may produce a selection, subject to platform policy.

### 9.2 CompatibilityCheckResult

```python
@dataclass(frozen=True)
class CompatibilityCheckResult:
    check_id: str
    status: "CompatibilityStatus"
    requirement_source: "RequirementSource | None"
    requirement_strength: "RequirementStrength | None"
    message: str | None
```

### 9.3 ModelCompatibilityReport

```python
@dataclass(frozen=True)
class ModelCompatibilityReport:
    status: "CompatibilityStatus"
    checks: tuple[CompatibilityCheckResult, ...]
    warnings: tuple[str, ...]
    evaluated_at: datetime
```

### 9.4 Compatibility rules

The validator evaluates:

- Mandatory and optional capabilities.
- Capability evidence levels.
- Context window.
- Output limits.
- Supported parameters.
- Input and output modalities.
- Response format.
- Provider and adapter compatibility.
- Declared resource constraints.
- Platform restrictions.

A mandatory incompatibility produces `INCOMPATIBLE`.

Unknown mandatory characteristics cannot be treated as compatible.

The report must explain failed checks without exposing sensitive configuration.

## 10. Parameter Resolution

### 10.1 Parameter precedence

Effective parameters are resolved from applicable configuration sources:

- Platform restrictions and mandatory defaults.
- Agent defaults.
- Assignment configuration.
- Task-specific configuration.
- Invocation-level requested parameters.

The exact precedence of configurable values must respect the authority of each source.

A lower-authority source cannot override a mandatory platform restriction.

### 10.2 Parameter validation

Every effective parameter must be supported by the selected model and provider.

Known parameter limits must be respected.

An unsupported mandatory parameter makes the candidate incompatible.

Optional unsupported parameters may be omitted only when the omission is explicitly recorded in the compatibility report.

The resolver must not silently reinterpret a parameter or substitute a different value without an explicit rule.

### 10.3 Parameter immutability

The final `resolved_parameters` mapping is immutable.

It represents the values fixed for the selection.

## 11. Fallback Contract

### 11.1 ModelFallbackRequest

```python
@dataclass(frozen=True)
class ModelFallbackRequest:
    previous_selection_id: str
    original_request: ModelSelectionRequest
    failure_classification: str
    failure_code: str
    excluded_assignment_references: tuple[DefinitionReference, ...]
    execution_context: ModelSelectionExecutionContext
    idempotency_key: str
```

The request identifies:

- The original selection.
- The original selection requirements and execution context.
- The normalized execution failure.
- Assignments already excluded from fallback evaluation.
- The trusted execution context.
- The idempotency identity.

The failure classification is supplied by the platform recovery process. ModelSelector does not independently classify provider errors.

### 11.2 Fallback rules

Fallback is a new selection operation.

ModelSelector:

1. Retrieves the original selection.
2. Verifies that it belongs to the supplied execution.
3. Preserves the original requirements.
4. Evaluates eligible preconfigured alternatives.
5. Excludes the previous selection and explicitly excluded assignments.
6. Applies the original applicable assignment scope and its priority rules.
7. Verifies compatibility with all mandatory requirements.
8. Creates a new immutable ModelSelection when an eligible alternative exists.

Fallback must not use a lower-precedence assignment scope to bypass the original assignment policy.

The original selection is never modified.

### 11.3 Fallback boundaries

ModelSelector does not:

- Decide whether a retry is safe.
- Decide whether a new invocation is authorized.
- Execute the alternative model.
- Treat an uncertain execution outcome as a confirmed provider failure.
- Bypass security or platform restrictions.

AgentManager evaluates whether fallback should be requested.

Orchestrator authorizes the new invocation and enforces operational limits.

LLMService executes the new request after authorization and selection.

### 11.4 Fallback errors

Fallback may fail when:

- No eligible alternative exists.
- All alternatives are incompatible.
- The original selection cannot be retrieved.
- The original selection belongs to another execution.
- The failure classification does not permit fallback under the applicable policy.
- The assignment configuration is ambiguous.
- A mandatory platform restriction prevents the alternative.

## 12. Selection Results

### 12.1 ModelSelectionResult

```python
@dataclass(frozen=True)
class ModelSelectionResult:
    selection: ModelSelection | None
    error: PlatformError | None
```

A successful result contains a selection and no error.

A failed result contains no selection and a normalized error.

The result must not contain contradictory success and failure information.

### 12.2 ModelSelectionQueryResult

```python
@dataclass(frozen=True)
class ModelSelectionQueryResult:
    selection: ModelSelection | None
    error: PlatformError | None
```

A missing or inaccessible selection is represented through the applicable normalized error.

## 13. Idempotency and Concurrency

### 13.1 Idempotency

Selection operations use an idempotency key.

The request fingerprint includes all semantically relevant inputs:

- Agent and task identities.
- Effective requirements.
- Execution context identity.
- Requested parameters.
- Relevant configuration references.
- Previous selection and failure information for fallback.

Rules:

| Existing request | Required behavior |
|---|---|
| Same key and same fingerprint, completed | Return the existing selection. |
| Same key and same fingerprint, in progress | Return or reference the existing operation. |
| Same key and different fingerprint | Return `IDEMPOTENCY_CONFLICT`. |
| Existing outcome unknown | Preserve uncertainty and require reconciliation. |

An equivalent request must not create multiple logical selections merely because the caller did not receive the original response.

### 13.2 Concurrency

Concurrent selection requests must not mutate shared assignment or model definitions.

Selection creation must preserve the exact catalog and configuration versions used.

A concurrent catalog change must not cause a partially resolved selection containing incompatible versions.

Where a consistent snapshot cannot be established, the operation must fail or be repeated under an explicit safe policy.

## 14. Persistence and Historical Queries

ModelSelector owns the persistence of completed selection records.

It does not own model definitions, provider definitions or assignments.

The initial persistence implementation uses SQLite through platform persistence abstractions.

Historical selections remain immutable and addressable by `selection_id`.

A selection query must return the exact stored selection, not recompute it using current assignments.

Selection retention and detailed persistence constraints are implementation-level concerns, subject to platform retention policy.

No provider credentials or secret values may be persisted as part of a selection.

## 15. Errors

The initial error catalogue includes:

| Error code | Meaning |
|---|---|
| `MODEL_NOT_FOUND` | Exact model reference does not exist. |
| `PROVIDER_NOT_FOUND` | Exact provider reference does not exist. |
| `MODEL_NOT_ACTIVE` | Model is not eligible for new selections. |
| `NO_ASSIGNMENT_FOUND` | No applicable assignment exists. |
| `AMBIGUOUS_ASSIGNMENT` | Applicable assignments have an unresolved priority ambiguity. |
| `CAPABILITY_NOT_SUPPORTED` | A mandatory capability is missing or insufficiently evidenced. |
| `MODEL_INCOMPATIBLE` | Candidate violates a mandatory technical requirement. |
| `INVALID_ASSIGNMENT` | Assignment or its references are invalid. |
| `MODEL_CONFIGURATION_ERROR` | Effective model configuration is invalid. |
| `INVALID_SELECTION_REQUEST` | Selection request is invalid. |
| `SELECTION_NOT_FOUND` | Selection does not exist or is not accessible. |
| `SELECTION_VERSION_CONFLICT` | Required exact version or snapshot consistency cannot be established. |
| `FALLBACK_NOT_ALLOWED` | Fallback is not permitted for the supplied failure classification. |
| `NO_FALLBACK_AVAILABLE` | No compatible preconfigured alternative exists. |
| `IDEMPOTENCY_CONFLICT` | Same idempotency key was used with different request content. |
| `OPERATION_OUTCOME_UNKNOWN` | Selection outcome cannot yet be established. |
| `UNAUTHORIZED` | Operation is not authorized by the platform. |
| `DEPENDENCY_UNAVAILABLE` | Required dependency is unavailable. |
| `INTERNAL_ERROR` | Unexpected internal failure. |

Errors must use the platform `PlatformError` contract.

Sensitive provider configuration, credentials and secrets must not be exposed.

## 16. Events and Audit

Selection creation and fallback decisions must be traceable.

The initial event vocabulary may include:

- `MODEL_SELECTION_CREATED`
- `MODEL_SELECTION_FAILED`
- `MODEL_FALLBACK_RESOLVED`
- `MODEL_FALLBACK_FAILED`

Events must identify:

- Selection or operation identifier.
- Execution identifier.
- Agent and task identifiers.
- Model and provider references when applicable.
- Assignment reference.
- Previous selection identifier for fallback.
- Correlation identifier.
- Event and contract versions.

Events must not contain secrets or unrestricted request content.

State persistence and corresponding event intent must use the established platform EventPublisher and Transactional Outbox mechanism when event publication is required.

ModelSelector must not introduce a separate event transport.

## 17. Security and Authorization

The Orchestrator remains responsible for authorization.

ModelSelector must:

- Receive trusted execution context.
- Respect project and execution scope.
- Validate references and versions.
- Apply platform restrictions.
- Avoid exposing credentials.
- Preserve selection traceability.
- Reject ambiguous or invalid inputs.

A valid ModelSelection does not authorize its execution.

A fallback selection does not authorize a retry or new invocation.

## 18. Dependencies

ModelSelector consumes public contracts from:

- ModelRegistry.
- AgentRegistry or the applicable agent-definition contract.
- TaskService or the applicable task contract.
- Platform configuration and policy services.
- ResourceManager, when declared resource compatibility information is required.
- Platform persistence abstractions.
- EventPublisher and Transactional Outbox.

ModelSelector must not access the internal repositories of these components.

ModelRegistry remains the owner of provider, model, capability and assignment definitions.

ModelSelector owns selection decisions and selection history.

## 19. Implementation Constraints

The implementation must preserve these boundaries:

1. ModelSelector does not perform inference.
2. ModelSelector does not authorize invocations.
3. ModelSelector does not reserve resources.
4. ModelSelector does not modify assignments.
5. ModelSelector does not modify model definitions.
6. ModelSelector does not perform runtime provider health checks.
7. ModelSelector does not silently substitute models.
8. Historical selections are immutable.
9. Fallback produces a new selection.
10. Exact version references are preserved.
11. Unknown mandatory capabilities are not assumed to be supported.
12. Repository access remains internal to the owning component.
13. Cross-component operations do not assume a global transaction.

## 20. Acceptance Criteria

The interface is acceptable when:

- ModelSelector resolves assignments deterministically.
- Scope precedence is applied consistently.
- Priority ambiguity is rejected.
- Requirement aggregation preserves mandatory requirements.
- Exact model and provider versions are preserved.
- Capability evidence is evaluated.
- Context, output, parameter and modality constraints are checked.
- Effective parameters are immutable and traceable.
- Incompatible candidates are rejected.
- ModelSelection records are immutable.
- Fallback creates a separate selection.
- The original selection remains unchanged.
- Fallback cannot bypass assignment precedence or platform policy.
- Selection requests are idempotent.
- Historical selections can be retrieved without recomputation.
- Authorization remains external.
- No secrets are exposed.
- ModelRegistry is accessed only through its public contract.
- Events use the established platform event infrastructure.

## 21. Related Documents

- `docs/03-architecture/model-selector-design.md`
- `docs/03-architecture/model-registry-design.md`
- `docs/04-specifications/model-registry-interface.md`
- `docs/03-architecture/agent-manager-design.md`
- `docs/04-specifications/agent-manager-interface.md`
- `docs/03-architecture/llm-service-design.md`
- `docs/04-specifications/llm-service-interface.md`
- `docs/03-architecture/context-builder-design.md`
- `docs/04-specifications/agent-contracts.md`

## 22. Version History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-12 | Initial approved interface. |
| 0.2 | 2026-12-20 | Expanded public contracts and aligned the interface with the approved ModelSelector architecture. |