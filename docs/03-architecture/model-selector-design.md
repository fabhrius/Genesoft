# ModelSelector — Architecture Design

**Project:** AI-Software-Development-Team  
**Document:** ModelSelector Architecture Design  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/03-architecture/model-selector-design.md`

---

## 1. Purpose

This document defines the architecture of `ModelSelector`, the platform component responsible for resolving which LLM model must be used for a specific agent invocation.

ModelSelector evaluates configured model assignments, agent and task requirements, platform constraints, and the catalog information provided by ModelRegistry.

Its output is an explicit, immutable and versioned `ModelSelection` that identifies the model configuration selected for an invocation.

ModelSelector does not execute LLM requests, authorize invocations, reserve computational resources or monitor provider availability.

## 2. Architectural Objectives

The architecture must:

1. Resolve model assignments deterministically.
2. Apply assignment scope precedence consistently.
3. Evaluate model compatibility against explicit requirements.
4. Preserve exact model, provider and assignment versions.
5. Resolve effective inference parameters without modifying source definitions.
6. Support explicit evaluation of preconfigured alternatives.
7. Preserve the original selection throughout an execution.
8. Prevent silent model substitution.
9. Maintain traceability of selection and fallback decisions.
10. Depend on public contracts rather than concrete implementations of other components.

## 3. Architectural Principles

### 3.1 Deterministic resolution

Given the same assignment snapshots, requirements, policies and configuration versions, ModelSelector must produce the same resolution decision.

It must not make arbitrary choices when the configuration is ambiguous.

### 3.2 Explicit compatibility

A model is eligible only when all mandatory requirements are satisfied.

Unknown capabilities or technical characteristics must not be interpreted as supported.

### 3.3 Immutable selection

A completed selection is an immutable record of the decision made for one invocation.

Changes to assignments, model definitions or platform configuration must not modify an existing selection.

### 3.4 Separation of responsibilities

Selection, authorization, resource reservation and provider execution are separate operations owned by different components.

### 3.5 Version consistency

Every selected model must reference the exact provider and model versions used during resolution.

The assignment and relevant configuration versions must also be preserved.

## 4. Responsibilities

ModelSelector is responsible for:

- Obtaining the applicable model assignments.
- Applying assignment scope precedence.
- Evaluating assignment priority.
- Obtaining exact provider and model definitions from ModelRegistry.
- Combining agent, task and platform requirements.
- Evaluating capabilities and evidence levels.
- Checking context and output limits.
- Checking parameter and modality compatibility.
- Evaluating declared resource constraints.
- Resolving effective inference parameters.
- Producing an immutable ModelSelection.
- Evaluating preconfigured fallback alternatives when explicitly requested.
- Preserving selection traceability.

ModelSelector is not responsible for:

- Registering or modifying model definitions.
- Creating or modifying model assignments.
- Activating or approving models.
- Executing provider requests.
- Monitoring provider availability.
- Reserving or releasing computational resources.
- Authorizing agent invocations.
- Deciding whether a failed execution should be retried.
- Selecting which agent should perform a task.
- Modifying an existing ModelSelection.

## 5. Architectural Position

ModelSelector operates between the components responsible for agent execution and the model catalog.

Its principal consumers are:

- AgentManager, which requests a model selection for an agent invocation.
- The recovery coordination process, which may request an alternative selection after an execution failure.

Its main dependencies are:

- ModelRegistry, for model definitions and assignments.
- AgentRegistry or the applicable agent-definition contract, for agent requirements.
- TaskService or the applicable task contract, for task-specific requirements.
- Platform configuration and policy contracts, for global constraints.
- ResourceManager, only for declared resource constraints or resource compatibility information exposed through an appropriate contract.

ModelSelector does not access the internal repositories of these components.

All external interactions use public interfaces and immutable snapshots.

## 6. Internal Architecture

ModelSelector is a facade and coordinator of specialized internal responsibilities.

The initial architecture contains the following logical components.

### 6.1 ModelSelector Facade

Coordinates the complete selection process.

Responsibilities:

- Validate the selection request.
- Obtain required snapshots.
- Coordinate assignment resolution.
- Coordinate compatibility evaluation.
- Resolve effective parameters.
- Create the final ModelSelection.
- Return normalized results and errors.

The facade does not implement every compatibility rule directly.

### 6.2 AssignmentResolver

Resolves which assignments are applicable to the requested invocation.

Responsibilities:

- Retrieve assignments from ModelRegistry.
- Filter assignments by scope and applicability.
- Apply scope precedence.
- Apply priority within the applicable scope.
- Detect ambiguous configurations.
- Produce an ordered set of candidate assignments.

The resolver does not modify assignments or create new ones.

The precedence is:

1. TASK
2. AGENT
3. PLATFORM

A higher-precedence applicable scope takes precedence over lower scopes, subject to platform-wide mandatory restrictions.

Within a scope, candidates are evaluated by priority.

If two applicable assignments have equal priority and no explicit tie-breaking rule exists, the result is `AMBIGUOUS_ASSIGNMENT`.

### 6.3 RequirementResolver

Builds the effective requirements for the invocation.

Requirements can originate from:

- AgentDefinition.
- AgentTask.
- Platform policy.
- Explicit invocation constraints.

The resolver combines these requirements without allowing a lower-authority source to remove mandatory requirements imposed by a higher-authority source.

Requirements are classified as:

- MANDATORY: must be satisfied.
- OPTIONAL: desirable but not required.

The resulting requirement set must preserve the source and authority of each requirement.

### 6.4 ModelDefinitionResolver

Obtains the exact catalog definitions required to evaluate a candidate.

It uses ModelRegistry public queries to obtain:

- ModelDefinition.
- ProviderDefinition.
- Capability information.
- Assignment version and references.

It must preserve exact version references.

It must not silently resolve an unavailable historical version to a newer version.

Missing or inconsistent references produce explicit errors.

### 6.5 CompatibilityValidator

Evaluates whether a candidate model satisfies the effective requirements.

It coordinates specialized validation rules for:

- Capabilities.
- Capability evidence.
- Context window.
- Output limits.
- Supported parameters.
- Input and output modalities.
- Required response formats.
- Provider and adapter compatibility.
- Declared resource constraints.
- Platform policies.

The validator produces a structured compatibility result.

A failed mandatory condition makes the candidate ineligible.

Optional limitations may produce warnings, provided platform policy allows the selection.

The validator does not attempt to repair incompatible definitions or modify catalog information.

### 6.6 ParameterResolver

Calculates the effective inference parameters for the selected candidate.

It considers:

- Model-supported parameters.
- Provider-supported parameters.
- Assignment configuration.
- Agent defaults, when applicable.
- Task-specific parameters.
- Platform restrictions.

The resolver must distinguish between:

- Explicitly configured values.
- Default values.
- Values inherited from a higher-level configuration.
- Values excluded because they are unsupported or prohibited.

The final parameters must satisfy all applicable constraints.

An unsupported mandatory parameter causes candidate rejection.

Parameter resolution must not modify the original model definition or assignment.

### 6.7 FallbackResolver

Evaluates alternative assignments when an explicit fallback request is received.

It is separate from initial candidate resolution because fallback is part of execution recovery, not ordinary configuration selection.

Responsibilities:

- Validate the previous selection reference.
- Evaluate the supplied execution error classification.
- Identify permitted preconfigured alternatives.
- Exclude alternatives that cannot satisfy mandatory requirements.
- Preserve the original selection.
- Produce a new selection when a valid alternative exists.

FallbackResolver does not decide whether a retry or new invocation is authorized.

It does not execute the alternative model.

### 6.8 SelectionFactory

Creates the final immutable ModelSelection.

It ensures that the result contains the exact references and effective configuration used in the decision.

It also attaches:

- Selection identifier.
- Selection timestamp.
- Correlation identifier.
- Compatibility report.
- Assignment provenance.
- Configuration version.

The factory must reject incomplete or inconsistent selection data.

### 6.9 SelectionRepository

Persists and retrieves selection records when durable selection history is required by the platform.

Responsibilities:

- Store immutable selections.
- Retrieve selections by identifier.
- Preserve version references.
- Support historical traceability.
- Prevent modification of completed selections.

SelectionRepository does not store provider credentials or secrets.

Its persistence implementation is initially based on SQLite through the platform persistence abstractions.

The exact persistence and retention policies may be refined in the implementation specification.

## 7. Selection Process

A normal selection follows these steps:

1. AgentManager requests a selection for a specific invocation.
2. ModelSelector validates the request and its execution context.
3. RequirementResolver obtains and combines the applicable requirements.
4. AssignmentResolver retrieves applicable assignments.
5. AssignmentResolver applies scope precedence and priority.
6. ModelDefinitionResolver retrieves the exact model and provider definitions for each candidate.
7. CompatibilityValidator evaluates the candidate.
8. ParameterResolver resolves its effective inference parameters.
9. If the candidate is incompatible, the next eligible configured candidate is evaluated according to the established assignment rules.
10. When a compatible candidate is found, SelectionFactory creates the immutable ModelSelection.
11. The selection is persisted when required by the execution and traceability contract.
12. ModelSelector returns the selection to AgentManager.

If no candidate satisfies all mandatory requirements, the operation fails explicitly.

No model is selected arbitrarily.

## 8. Candidate Evaluation and Assignment Precedence

Candidate evaluation must preserve the distinction between scope precedence and candidate compatibility.

The resolver first identifies the highest-precedence scope containing applicable assignments.

Candidates within that scope are evaluated according to their configured priority.

If a candidate is technically incompatible, the next configured candidate within the applicable resolution rules may be evaluated.

A lower-precedence scope must not be used to bypass a higher-precedence assignment merely because its model is more convenient.

The exact behavior for moving between scopes when every candidate in a higher-precedence scope is incompatible must remain consistent with the approved assignment policy and must be explicit in the public interface.

An ambiguous configuration is an error, not an invitation to choose a candidate arbitrarily.

## 9. Compatibility Evaluation

### 9.1 Capabilities

Every mandatory capability must be supported.

The evidence level associated with each capability must satisfy the applicable platform policy.

A capability that is absent, unknown or insufficiently verified cannot satisfy a mandatory requirement.

### 9.2 Context and output limits

The model must support the context and output budgets required by the invocation.

ModelSelector evaluates known limits and available capacity.

ContextBuilder remains responsible for constructing the concrete context and controlling its actual token budget.

ModelSelector must not duplicate context construction or token counting responsibilities.

### 9.3 Parameters

Every effective parameter must be supported by the selected model and provider.

Known parameter limits and restrictions must be respected.

Unsupported mandatory parameters make the candidate incompatible.

### 9.4 Modalities and response formats

The model must support the required input and output modalities and the requested response format.

Unknown support must not be assumed.

### 9.5 Resource constraints

ModelSelector may evaluate declared resource requirements against platform constraints.

This evaluation does not guarantee that the required resources are physically available at execution time.

ResourceManager remains responsible for actual reservation, admission and release.

### 9.6 Policy restrictions

Platform policies are mandatory constraints.

No assignment can override a platform restriction.

ModelSelector must reject candidates that violate security, usage or configuration restrictions.

## 10. ModelSelection

ModelSelection is an immutable snapshot representing one completed selection decision.

It must contain, at minimum:

- `selection_id`
- `model_id`
- `model_version`
- `provider_id`
- `provider_version`
- `adapter_id`
- `model_identifier`
- `assignment_id`
- `assignment_version`
- `assignment_scope`
- `resolved_parameters`
- `required_capabilities`
- `available_capabilities`
- `compatibility_result`
- `configuration_version`
- `selected_at`
- `correlation_id`

The selection must identify the exact model and provider definitions used.

It must not contain credentials, API keys or other secrets.

A selection is not an authorization grant and does not guarantee that the provider is available.

## 11. Execution Fixation

Each agent invocation receives its own ModelSelection.

Once the invocation starts:

- The selected model and version remain fixed.
- Effective inference parameters remain fixed.
- Subsequent catalog changes do not alter the selection.
- Subsequent assignment changes do not alter the selection.
- The original selection remains available for audit and recovery.

A new selection requires an explicit new selection operation.

A previously selected model must never be replaced silently during an existing invocation.

If execution recovery requires another model, the process must produce a separate selection and preserve the relationship with the original one.

## 12. Fallback and Recovery

Fallback is an explicit recovery mechanism.

The responsibilities are:

- LLMService detects and classifies technical execution errors.
- AgentManager evaluates whether fallback should be requested according to recovery policy.
- Orchestrator authorizes any new invocation and enforces operational limits.
- ModelSelector resolves a compatible preconfigured alternative.
- ResourceManager manages the resources required for the new execution.

Fallback must not bypass authorization, security restrictions or mandatory requirements.

Errors such as invalid credentials, unsupported parameters or invalid model configuration must not trigger automatic fallback merely to conceal the original problem.

A fallback selection is a new immutable ModelSelection.

The original selection and execution error remain unchanged and traceable.

An uncertain execution outcome must not be treated as proof that the original provider stopped processing the request.

ModelSelector does not decide whether an uncertain execution can safely be repeated.

## 13. Availability and Runtime Execution

Three responsibilities remain separate:

| Component | Responsibility |
|---|---|
| ModelRegistry | Catalog definitions and administrative lifecycle |
| ModelSelector | Assignment resolution and technical compatibility |
| LLMService | Provider communication and runtime execution |

An ACTIVE model definition does not imply that its provider is currently available.

ModelSelector does not perform real-time health checks.

LLMService is responsible for detecting runtime connectivity and execution failures.

A runtime failure may lead to a fallback request, but it does not modify the original selection.

## 14. Persistence and Traceability

Selection records must preserve:

- Exact model and provider versions.
- Exact assignment version.
- Effective parameters.
- Requirement set used.
- Compatibility results.
- Configuration version.
- Selection timestamp.
- Correlation and execution references.
- Fallback relationship, when applicable.

Historical selections must remain interpretable even when newer definitions or assignments are introduced.

Selection persistence must not require a distributed transaction across ModelRegistry, AgentManager and LLMService.

Each component remains responsible for its own durable data.

## 15. Errors

ModelSelector returns normalized errors for conditions such as:

- `MODEL_NOT_FOUND`
- `PROVIDER_NOT_FOUND`
- `MODEL_NOT_ACTIVE`
- `NO_ASSIGNMENT_FOUND`
- `AMBIGUOUS_ASSIGNMENT`
- `CAPABILITY_NOT_SUPPORTED`
- `MODEL_INCOMPATIBLE`
- `INVALID_ASSIGNMENT`
- `MODEL_CONFIGURATION_ERROR`

Errors must include stable codes and traceability information.

Sensitive technical details must not be exposed to agents or end users.

The platform may retain additional internal diagnostic information.

## 16. Security and Authority Boundaries

ModelSelector operates using trusted execution context supplied by the platform.

It must not trust arbitrary actor identity or authorization claims embedded in agent-generated content.

The Orchestrator remains responsible for authorization.

ModelSelector must not:

- Grant permissions.
- Expand the agent's authority.
- Select an alternative to bypass a restriction.
- Treat model output as trusted configuration.
- Expose credentials or secrets.

All requirements, assignments and policy information must be obtained through trusted platform contracts.

## 17. Observability

ModelSelector must provide enough information to explain why a candidate was selected or rejected.

Diagnostic information should include:

- Applicable assignment references.
- Scope and priority evaluation.
- Candidate compatibility outcomes.
- Missing mandatory capabilities.
- Parameter validation results.
- Relevant warnings.
- Final selection reference.
- Fallback decision references.

Logs must use structured identifiers and correlation information.

They must not expose credentials or sensitive configuration values.

Diagnostic operations must not modify selections or assignments.

## 18. Testing

Testing must verify:

- Deterministic assignment resolution.
- Scope precedence and priority.
- Ambiguity detection.
- Requirement aggregation.
- Exact version resolution.
- Capability evidence evaluation.
- Context and output constraints.
- Parameter compatibility.
- Modality and response-format compatibility.
- Resource constraint evaluation.
- Immutable selection creation.
- Selection persistence and retrieval.
- Fallback candidate evaluation.
- Preservation of the original selection.
- Security and authorization boundaries.
- Integration with ModelRegistry, AgentManager, LLMService and ContextBuilder contracts.

The detailed strategy will be defined in:

`docs/05-quality/model-selector-test-strategy.md`

## 19. MVP Scope

The initial implementation includes:

- Deterministic assignment resolution.
- TASK, AGENT and PLATFORM scopes.
- Explicit priority and ambiguity handling.
- Requirement aggregation.
- Catalog-based compatibility validation.
- Effective parameter resolution.
- Immutable, versioned ModelSelection.
- Explicit fallback evaluation.
- Selection traceability.
- SQLite persistence where required.

The MVP excludes:

- Dynamic selection based on real-time performance metrics.
- Autonomous modification of assignments.
- Automatic model substitution.
- Runtime provider health monitoring.
- Resource reservation.
- Cost optimization based on live provider prices.
- Machine-learning-based model ranking.
- Distributed selection coordination.

## 20. Implementation Decisions Deferred

The following details must be resolved in the implementation specification without changing the architectural boundaries:

1. Exact public request and result structures.
2. Exact representation of agent and task requirements.
3. Exact assignment candidate query semantics.
4. Exact rules for evaluating candidates across scopes when higher-precedence candidates are incompatible.
5. Assignment uniqueness and tie-breaking constraints.
6. Exact representation of fallback eligibility and error classification.
7. Selection persistence and idempotency requirements.
8. Selection history retention.
9. Exact resource-compatibility contract with ResourceManager.
10. Exact mapping of platform configuration and policy versions.
11. Pagination and snapshot consistency for assignment queries, if required.

These decisions must be explicit before implementation and must not be inferred from undocumented behavior.