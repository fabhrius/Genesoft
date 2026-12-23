# WorkflowService — Conditional Prerequisite Configuration Interface Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/04-specifications/workflow-service-conditional-prerequisite-configuration-interface-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/04-specifications/workflow-service-interface.md` v0.3

## 1. Purpose

This amendment defines the contracts required to resolve and evaluate project-level conditional prerequisite configuration.

It supplements the base WorkflowService interface and resolves implementation clarification 29.3.

It aligns with Configuration Management v0.1 without duplicating its public contracts.

## 2. Existing Contracts Reused

The implementation must reuse the existing Configuration Management contracts:

- `ConfigurationResolutionRequest`
- `ConfigurationResolutionResult`
- `EffectiveConfigurationSnapshot`
- `ConfigurationSourceReference`
- `ConfigurationVersionReference`
- `ConfigurationSchemaReference`
- `ConfigurationManager.resolve_configuration()`
- `ConfigurationManager.get_active_configuration()`

WorkflowService must not introduce duplicate definitions of these contracts.

The configuration schema for conditional prerequisites is owned by WorkflowService and registered through Configuration Management.

## 3. ConditionalPrerequisiteDefinition

```python
@dataclass(frozen=True)
class ConditionalPrerequisiteDefinition:
    prerequisite_code: str
    target_dimension: LifecycleDimension
    target_value: LifecycleValue
    default_enabled: bool
    project_configurable: bool
    evidence_source: str
    consistency_requirement: EvidenceConsistencyRequirement
```

Invariants:

1. `prerequisite_code` is unique within the assigned lifecycle policy version.
2. `target_dimension` and `target_value` identify the lifecycle operation to which the prerequisite applies.
3. `default_enabled` defines applicability when no explicit project override exists.
4. `project_configurable` determines whether project configuration may override the default.
5. A non-configurable entry must use its policy-defined default.
6. `evidence_source` identifies the authoritative evidence source.
7. `consistency_requirement` is defined by the lifecycle policy and cannot be weakened by project configuration.
8. Definitions are immutable within a lifecycle policy version.

## 4. ConditionalPrerequisiteSetting

```python
@dataclass(frozen=True)
class ConditionalPrerequisiteSetting:
    prerequisite_code: str
    enabled: bool
```

Invariants:

1. `prerequisite_code` is required and non-empty.
2. `enabled` must be a Boolean.
3. The code must exist in the assigned policy's conditional prerequisite catalogue.
4. The corresponding definition must permit project customization.
5. Duplicate codes are invalid.
6. The setting cannot modify evidence, authorization, target lifecycle value, or requirement type.

## 5. ConditionalPrerequisiteConfiguration

```python
@dataclass(frozen=True)
class ConditionalPrerequisiteConfiguration:
    settings: tuple[ConditionalPrerequisiteSetting, ...]
```

Semantics:

- Contains only explicit project-level overrides.
- An omitted setting uses the policy-defined default.
- An empty tuple means no project-level overrides.
- The effective set is computed by WorkflowService.
- The configuration cannot define arbitrary conditions or executable expressions.

The serialized configuration schema is registered by WorkflowService through Configuration Management.

## 6. ConditionalPrerequisiteConfigurationReference

```python
@dataclass(frozen=True)
class ConditionalPrerequisiteConfigurationReference:
    snapshot_id: str
    project_id: str
    consumer_id: str
    schema_references: tuple[ConfigurationSchemaReference, ...]
    source_references: tuple[ConfigurationSourceReference, ...]
    resolved_at: datetime
```

Invariants:

1. `snapshot_id` identifies an exact immutable `EffectiveConfigurationSnapshot`.
2. `project_id` must match the project being evaluated.
3. `consumer_id` must identify WorkflowService.
4. Schema and source references must be preserved from the effective snapshot.
5. `resolved_at` must be timezone-aware UTC.
6. The reference does not grant authorization.
7. The reference does not duplicate the effective configuration values.

## 7. EffectiveConditionalPrerequisite

```python
@dataclass(frozen=True)
class EffectiveConditionalPrerequisite:
    prerequisite_code: str
    applicability: PrerequisiteApplicability
    enabled_by: str
```

`enabled_by` must identify one of:

- `POLICY_DEFAULT`
- `PROJECT_CONFIGURATION`

Invariants:

1. A project override is accepted only for a policy-configurable entry.
2. The effective applicability must be deterministic.
3. `UNKNOWN` applicability must not be converted to `NOT_APPLICABLE`.
4. The result cannot alter mandatory prerequisite definitions.
5. The result is scoped to the exact policy and configuration snapshot used.

## 8. ConditionalPrerequisiteConfigurationValidation

```python
class ConditionalPrerequisiteConfigurationValidationStatus(str, Enum):
    VALID = "VALID"
    INVALID = "INVALID"
    INCOMPATIBLE = "INCOMPATIBLE"
    UNAVAILABLE = "UNAVAILABLE"
    UNKNOWN = "UNKNOWN"
```

```python
@dataclass(frozen=True)
class ConditionalPrerequisiteConfigurationValidationResult:
    status: ConditionalPrerequisiteConfigurationValidationStatus
    policy_reference: LifecyclePolicyReference
    configuration_reference: ConditionalPrerequisiteConfigurationReference | None
    issues: tuple[ConfigurationValidationIssue, ...]
    validated_at: datetime
    error: PlatformError | None
```

Semantics:

- `VALID`: all lifecycle-specific semantic rules were satisfied.
- `INVALID`: the configuration violates the assigned policy or prerequisite catalogue.
- `INCOMPATIBLE`: the configuration cannot be safely interpreted under the assigned policy or schema.
- `UNAVAILABLE`: a required authoritative dependency could not be queried.
- `UNKNOWN`: the outcome cannot currently be established.

A `VALID` result must identify the exact policy and configuration snapshot evaluated.

A non-`VALID` result must never be treated as permission to use arbitrary or partially interpreted overrides.

## 9. EffectiveConditionalPrerequisiteSet

```python
@dataclass(frozen=True)
class EffectiveConditionalPrerequisiteSet:
    policy_reference: LifecyclePolicyReference
    configuration_reference: ConditionalPrerequisiteConfigurationReference
    prerequisites: tuple[EffectiveConditionalPrerequisite, ...]
    evaluated_at: datetime
```

Invariants:

1. Every entry must exist in the assigned policy's conditional catalogue.
2. No mandatory prerequisite may be omitted or weakened.
3. Every project override must be permitted by the policy.
4. Every catalogue entry applicable to the requested lifecycle target must be represented.
5. The result is immutable.
6. The result is scoped to one exact policy version and one exact configuration snapshot.
7. `evaluated_at` must be timezone-aware UTC.

## 10. ConditionalPrerequisiteConfigurationPort

WorkflowService consumes Configuration Management through the existing public application boundary.

```python
class ConditionalPrerequisiteConfigurationPort(Protocol):

    def resolve_project_configuration(
        self,
        project_id: str,
        consumer_id: str,
        correlation_id: str,
    ) -> ConfigurationResolutionResult:
        ...
```

The adapter must construct the existing `ConfigurationResolutionRequest` using:

- Project scope.
- The exact project identity.
- The trusted platform environment.
- WorkflowService as consumer.
- Exact component-default references supplied by their authoritative owners, where applicable.
- No invocation-level prerequisite overrides.
- Explicit references only when required by the approved configuration-resolution contract.

The adapter must not introduce a second configuration resolution algorithm.

A missing optional project configuration may be represented as an empty override set only where the existing configuration contract establishes an authoritative absence.

Unavailable, incomplete, or unknown resolution must remain distinct from valid absence.

## 11. Semantic Validation Port

```python
class ConditionalPrerequisiteConfigurationValidator(Protocol):

    def validate(
        self,
        configuration: ConditionalPrerequisiteConfiguration,
        policy_reference: LifecyclePolicyReference,
    ) -> ConditionalPrerequisiteConfigurationValidationResult:
        ...
```

The validator is a WorkflowService domain capability.

It must:

- Resolve the exact assigned policy version.
- Validate all configured codes against its conditional catalogue.
- Reject non-configurable settings.
- Reject duplicate or unknown codes.
- Preserve policy-defined defaults.
- Verify that mandatory prerequisites cannot be changed.
- Preserve evidence-source and consistency requirements.
- Return typed validation outcomes.

It must not activate configuration or modify Configuration Management state.

## 12. Effective Prerequisite Resolution

The prerequisite evaluation flow must:

1. Retrieve the authoritative lifecycle state and assigned policy reference.
2. Resolve the effective project configuration through Configuration Management.
3. Verify project, consumer, environment, source, and schema identity.
4. Deserialize the exact configuration snapshot according to its registered schema.
5. Perform WorkflowService semantic validation.
6. Resolve the assigned policy's conditional prerequisite catalogue.
7. Apply permitted project overrides.
8. Apply policy defaults to omitted settings.
9. Preserve mandatory prerequisites independently of conditional settings.
10. Produce an immutable `EffectiveConditionalPrerequisiteSet`.
11. Evaluate evidence for all applicable prerequisites.
12. Preserve policy and configuration references in the resulting lifecycle evidence snapshot.

A configuration resolution or semantic validation failure must prevent a lifecycle operation from treating conditional prerequisites as satisfied.

## 13. Integration with PrerequisiteEvaluator

The existing `PrerequisiteEvaluator` remains the authoritative evaluator of lifecycle prerequisites.

Its effective behavior is extended as follows:

- Mandatory definitions are always included.
- Conditional definitions are included according to the effective conditional prerequisite set.
- A disabled conditional prerequisite is recorded as `NOT_APPLICABLE` only when the assigned policy explicitly permits disabling it.
- An enabled conditional prerequisite must have its authoritative evidence evaluated.
- An unresolved applicability decision remains `UNKNOWN`.
- Evidence failures preserve the existing `PrerequisiteStatus` semantics.

The evaluator must not accept an agent-provided effective prerequisite set as authoritative.

## 14. Evaluation and Evidence Snapshot Integration

The existing `LifecycleTransitionEvaluationResult` and `LifecycleEvidenceSnapshot` must retain enough information to identify:

- Assigned lifecycle policy reference.
- Exact effective configuration snapshot identity.
- Exact source configuration references.
- Schema references.
- Effective conditional prerequisite codes and applicability.
- Whether each effective value came from policy default or project configuration.
- Evidence references and verification outcomes.
- Evaluation timestamp and lifecycle version.

This information may be represented through an additive extension to the existing evidence snapshot or through an immutable referenced record.

The implementation must not redefine or remove existing fields.

## 15. Operation Snapshot Semantics

The effective configuration snapshot is pinned to the lifecycle operation.

A later configuration activation must not alter:

- The configuration values used by the operation.
- The effective conditional prerequisite set.
- The evidence snapshot produced by the operation.
- The interpretation of an already committed lifecycle decision.

A subsequent lifecycle operation resolves the applicable active configuration again.

An operation with an unknown outcome must retain its original snapshot reference until reconciliation is complete.

## 16. Configuration Activation and Authorization

WorkflowService does not activate project configuration.

Configuration creation, validation, approval, authorization, activation, rollback, and activation history remain under the existing Configuration Management contracts and Orchestrator authority.

WorkflowService may expose lifecycle-specific semantic validation through its validation capability.

A successful semantic validation result does not authorize activation.

The existing Configuration Management activation process must consume the applicable validation and authorization evidence.

## 17. Policy Migration Compatibility

Policy migration compatibility evaluation must include the conditional prerequisite configuration.

At minimum, it must identify:

- Configured codes removed from the target policy.
- Codes whose customization permission changed.
- Codes whose default applicability changed.
- Codes whose evidence source changed.
- Codes whose evidence consistency requirement changed.
- Codes whose meaning or target lifecycle operation changed.

An unknown or incompatible result must prevent automatic migration.

The existing typed `LifecyclePolicyCompatibilityResult` remains the authoritative migration result.

## 18. Error and Failure Semantics

The implementation must preserve these distinctions:

| Condition | Required behavior |
|---|---|
| Optional project configuration authoritatively absent | Apply policy defaults |
| Invalid project configuration | Reject semantic validation |
| Unknown prerequisite code | Reject configuration |
| Non-configurable prerequisite overridden | Reject configuration |
| Mandatory prerequisite weakened | Reject configuration |
| Configuration source unavailable | Return unavailable |
| Configuration resolution incomplete | Do not produce an effective set |
| Schema or policy incompatible | Return incompatible |
| Unknown resolution or validation outcome | Preserve unknown |
| Later configuration activation | Apply only to subsequent operations |

No failure may be interpreted as an empty override set.

## 19. Resolution of Base-Interface Clarification 29.3

This amendment resolves the contract-level requirements by:

1. Reusing Configuration Management's existing resolution and snapshot contracts.
2. Defining WorkflowService ownership of the conditional prerequisite catalogue and schema.
3. Defining the project-level Boolean override model.
4. Defining policy-controlled defaults and customization permissions.
5. Defining structural versus semantic validation ownership.
6. Defining precedence and non-overridable mandatory constraints.
7. Defining activation and Orchestrator authorization boundaries.
8. Pinning exact configuration snapshots to lifecycle operations.
9. Defining typed failure and incompatibility behavior.
10. Extending policy migration compatibility to cover conditional prerequisite settings.

## 20. Compatibility

This amendment supplements `workflow-service-interface.md` v0.3.

It does not replace Configuration Management contracts or change WP-01 through WP-17.

Any incompatible change to public WorkflowService contracts requires a new interface version.

## 21. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines conditional prerequisite configuration contracts, Configuration Management integration, semantic validation, effective prerequisite resolution, and operation snapshot semantics. |