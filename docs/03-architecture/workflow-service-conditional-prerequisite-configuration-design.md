# WorkflowService — Conditional Prerequisite Configuration Design

**Project:** AI-Software-Development-Team  
**Document:** `docs/03-architecture/workflow-service-conditional-prerequisite-configuration-design.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved  
**Component:** WorkflowService

## 1. Purpose

This document defines how project-level configuration may customize conditional lifecycle prerequisites.

It resolves implementation clarification 29.3 in `workflow-service-interface.md` v0.3.

The design aligns WorkflowService with Configuration Management while preserving the approved lifecycle policies WP-01 through WP-17.

## 2. Architectural Principles

1. WorkflowService remains the authoritative owner of lifecycle prerequisite definitions and applicability decisions.
2. Configuration Management remains the authoritative owner of shared and project-level configuration versions, schemas, resolution, validation coordination, and activation references.
3. Lifecycle policy definitions establish which conditional prerequisites exist and which may be customized.
4. Project configuration may customize only explicitly permitted conditional prerequisites.
5. Mandatory prerequisites cannot be disabled or weakened by project configuration.
6. Agents cannot add, remove, enable, disable, or waive prerequisites.
7. Configuration changes require the established validation, authorization, approval, and activation process.
8. Every effective lifecycle operation must use an immutable, traceable configuration snapshot.
9. Configuration changes must not silently alter an operation already in progress.
10. Configuration Management must not implement WorkflowService lifecycle business rules.

## 3. Ownership Boundaries

### 3.1 WorkflowService

WorkflowService owns:

- Lifecycle prerequisite definitions.
- The conditional prerequisite catalogue associated with each lifecycle policy version.
- The rules determining whether a conditional prerequisite is configurable.
- The semantic validation of conditional prerequisite configuration.
- The effective prerequisite set for a lifecycle operation.
- The lifecycle evaluation and transition decision.
- The association between the effective prerequisite set and its configuration snapshot.

WorkflowService does not create, update, activate, or persist project configuration versions.

### 3.2 Configuration Management

Configuration Management owns:

- Project configuration versions.
- Platform configuration versions.
- Configuration schema registration metadata.
- Structural validation coordination.
- Configuration resolution and precedence.
- Effective configuration snapshots.
- Configuration activation references and history.
- Configuration diagnostics and recovery.

Configuration Management does not decide whether a lifecycle prerequisite applies.

### 3.3 Orchestrator

Orchestrator retains effective authorization authority.

It controls the authorized path for configuration changes and activation, including applicable human approval requirements.

Neither WorkflowService nor an agent may bypass this authority.

### 3.4 ApprovalService

ApprovalService remains the authoritative owner of human approval requests and decisions.

When activation requires human approval, the approval must follow the existing ApprovalService contract and must be bound to the applicable configuration version or activation operation according to the Configuration Management activation contract.

## 4. Conditional Prerequisite Catalogue

Each immutable lifecycle policy version defines its own conditional prerequisite catalogue.

Each entry must identify at least:

- `prerequisite_code`
- Target lifecycle dimension and value.
- Requirement type: `CONDITIONAL`.
- Default applicability.
- Whether project-level customization is permitted.
- Permitted customization values.
- Authoritative evidence source.
- Required evidence category and consistency requirements.
- Policy-defined semantic constraints.

A conditional prerequisite that is not explicitly declared in the assigned policy version cannot be introduced through project configuration.

A mandatory prerequisite is not a member of the project-configurable conditional catalogue.

## 5. MVP Configuration Model

The MVP uses explicit Boolean settings for configurable conditional prerequisites.

Conceptual example:

```yaml
conditional_prerequisites:
  SECURITY_REVIEW:
    enabled: true
  EXTERNAL_INTEGRATION_REVIEW:
    enabled: false
```

This is an illustrative representation, not a public infrastructure format requirement.

The actual schema is owned by WorkflowService and registered through Configuration Management.

The following rules apply:

1. Each key identifies a conditional prerequisite code declared by the assigned lifecycle policy.
2. Each value is a Boolean.
3. A missing entry uses the default defined by the assigned lifecycle policy.
4. An explicit entry is accepted only when the policy permits project customization for that prerequisite.
5. Unknown prerequisite codes are rejected.
6. Duplicate entries are rejected.
7. Arbitrary expressions, executable rules, scripts, callbacks, and agent-generated predicates are not supported in the MVP.
8. Configuration cannot change the evidence source, evidence semantics, required consistency guarantee, or authorization requirements of a prerequisite.

Future extensions may support richer declarative conditions, but they require a separately versioned schema and approved policy semantics.

## 6. Policy and Configuration Relationship

The assigned lifecycle policy version is authoritative for the conditional prerequisite catalogue.

Project configuration selects permitted values within that catalogue.

The relationship is:

- Policy defines the available conditional prerequisites.
- Policy defines defaults and customization permissions.
- Project configuration supplies permitted project-specific choices.
- Configuration Management resolves and validates the effective configuration snapshot.
- WorkflowService validates its lifecycle-specific meaning and computes applicability.

Project configuration cannot supersede the assigned policy version.

A policy version change requires the existing explicit policy migration process.

## 7. Precedence and Constraints

The following rules govern the effective prerequisite set.

### 7.1 Non-overridable constraints

Platform restrictions, mandatory lifecycle requirements, authorization rules, and mandatory evidence requirements cannot be weakened by lower-level configuration.

### 7.2 Lifecycle policy

The assigned immutable lifecycle policy version defines:

- The conditional prerequisite catalogue.
- Default applicability.
- Project customization permissions.
- Permitted values.
- Evidence and semantic requirements.

### 7.3 Project configuration

The active project configuration may override only the Boolean settings explicitly permitted by the assigned lifecycle policy.

A project configuration cannot:

- Disable a mandatory prerequisite.
- Introduce an undeclared prerequisite.
- Remove a prerequisite from the policy catalogue.
- Change a prerequisite's target phase or status.
- Change its authoritative evidence source.
- Weaken evidence freshness or consistency requirements.
- Change its requirement type.
- Bypass an applicable approval.
- Modify the assigned lifecycle policy version.

### 7.4 Invocation-level parameters

Invocation-level parameters must not modify the effective prerequisite set.

WorkflowService must not accept agent-provided prerequisite overrides.

## 8. Configuration Resolution

WorkflowService consumes Configuration Management through its existing public contracts.

The logical process is:

1. Retrieve the project's assigned lifecycle policy reference.
2. Obtain the policy-defined conditional prerequisite catalogue.
3. Resolve the active project configuration for the WorkflowService consumer and trusted platform environment.
4. Supply only exact component-default references permitted by the configuration contract.
5. Do not supply invocation-level prerequisite overrides.
6. Receive the immutable `EffectiveConfigurationSnapshot`.
7. Verify project identity, consumer identity, environment, source references, and schema references.
8. Validate the configuration against the assigned policy's conditional prerequisite catalogue.
9. Compute the effective applicability of every prerequisite.
10. Preserve the configuration snapshot reference in the lifecycle evaluation and evidence snapshot.

A missing project configuration may be treated as an empty set of project overrides only when the applicable schema and resolution contract define that behavior.

A failed, incomplete, unknown, or incompatible resolution must not be interpreted as an empty configuration.

## 9. Configuration Schema Ownership

WorkflowService owns the semantic schema for its conditional prerequisite configuration.

Configuration Management provides the common registration, versioning, structural validation, and resolution mechanisms.

The schema must:

- Identify the supported project configuration scope.
- Define the conditional prerequisite setting structure.
- Reject unknown fields and unsupported values.
- Reject duplicate prerequisite codes.
- Require Boolean values.
- Define how omitted entries are interpreted.
- Identify the schema version.
- Remain compatible with the lifecycle policy semantics it supports.

A schema version change that alters meaning requires an explicit new schema version and applicable compatibility or migration process.

## 10. Validation Responsibilities

Validation is divided between the owning components.

### 10.1 Configuration Management validation

Configuration Management coordinates:

- Structural validation.
- Type validation.
- Required-field validation.
- Schema version compatibility.
- General configuration resolution constraints.

### 10.2 WorkflowService semantic validation

WorkflowService validates:

- Whether every configured prerequisite code exists in the assigned policy catalogue.
- Whether project customization is permitted for each code.
- Whether the selected value is allowed.
- Whether mandatory prerequisites remain unaffected.
- Whether evidence and policy constraints remain unchanged.
- Whether the configuration applies to the expected project and lifecycle policy version.

A structurally valid configuration may still be semantically invalid for the assigned lifecycle policy.

Semantic validation must be performed by WorkflowService through an explicit validation capability or equivalent integration contract.

Configuration Management must not reproduce this business logic.

## 11. Activation and Effective Use

Configuration creation and validation do not activate configuration.

The established Configuration Management activation process remains authoritative.

Activation requires:

- A structurally valid configuration version.
- Successful applicable semantic validation.
- Compatibility with the platform and assigned lifecycle policy.
- Trusted authorization through Orchestrator.
- Applicable human approval.
- Optimistic concurrency checks.
- A persisted activation record.

An activated configuration is available for subsequent lifecycle operations according to its scope and environment.

Activation does not change the lifecycle policy assigned to a project.

## 12. Configuration Changes and Running Operations

A lifecycle operation must pin the exact effective configuration snapshot used for its evaluation.

A configuration activation occurring after the operation has started must not alter that operation's effective prerequisite set.

The following rules apply:

1. The operation uses the snapshot resolved for that operation.
2. The snapshot is immutable.
3. The operation's result and evidence snapshot retain the exact snapshot reference.
4. A later configuration activation applies only to subsequent lifecycle operations.
5. A failed or unknown operation must be reconciled using its original operation identity and snapshot reference.
6. Recovery must not silently replace the original snapshot with a newer configuration.

A later configuration change does not retroactively rewrite completed lifecycle decisions or move a project to an earlier phase.

## 13. Policy Migration

A project retains its assigned lifecycle policy version until an explicitly authorized policy migration occurs.

Policy migration must evaluate whether the current effective project configuration remains compatible with the target policy.

If a configured prerequisite is absent from the target policy catalogue, or its semantics have changed incompatibly, migration must not silently discard or reinterpret that setting.

The migration must:

1. Identify the current policy and target policy versions.
2. Retrieve the relevant configuration and schema references.
3. Evaluate conditional prerequisite compatibility.
4. Identify removed, added, or semantically changed settings.
5. Produce a typed compatibility outcome.
6. Require explicit authorization and applicable approval.
7. Preserve historical policy and configuration references.

An unknown compatibility result must prevent automatic migration.

The existing WP-16 policy migration rules remain authoritative.

## 14. Failure and Uncertainty

The implementation must distinguish:

- Missing optional project configuration.
- Invalid configuration.
- Incompatible schema or policy.
- Configuration source unavailable.
- Configuration resolution incomplete.
- Semantic validation failure.
- Unknown activation or operation outcome.

Only a contractually valid absence of optional project overrides may result in policy defaults being used.

A technical failure must not be interpreted as an empty configuration.

An unknown result must remain unknown until authoritative reconciliation.

No blind retry may silently alter the configuration snapshot associated with an existing operation.

## 15. Audit and Traceability

Every effective lifecycle evaluation must preserve:

- Assigned lifecycle policy reference.
- Effective configuration snapshot identity.
- Exact configuration source references.
- Schema references.
- Effective conditional prerequisite settings.
- Applicability decision for each conditional prerequisite.
- Evaluation timestamp.
- Lifecycle version evaluated.
- Operation and correlation identities.

Historical records must remain interpretable even after later configuration or policy changes.

Secret values must never be included in configuration or lifecycle evidence snapshots.

## 16. Security and Agent Boundaries

Agents may recommend project configuration changes through authorized workflows.

They cannot:

- Modify active configuration directly.
- Activate configuration.
- Modify lifecycle policy definitions.
- Change the effective prerequisite set for an operation.
- Claim that a prerequisite is satisfied without authoritative evidence.
- Waive mandatory prerequisites.

Configuration changes and activation must follow Orchestrator authorization and applicable human approval.

## 17. Implementation Boundaries

The MVP requires:

- A WorkflowService-owned conditional prerequisite catalogue.
- A WorkflowService-owned configuration schema.
- Configuration Management schema registration and resolution.
- WorkflowService semantic validation.
- Explicit project-level Boolean overrides.
- Immutable effective configuration snapshots.
- Policy-defined defaults and customization permissions.
- Exact configuration and policy references in lifecycle evidence snapshots.

The MVP does not require:

- Arbitrary expressions or executable configuration rules.
- Agent-controlled prerequisite selection.
- A second configuration repository inside WorkflowService.
- Direct access to Configuration Management persistence.
- A new activation mechanism.
- Automatic policy migration.
- Retroactive rewriting of lifecycle decisions.

## 18. Relationship with Existing Documents

This document supplements:

- `workflow-service-design.md`
- `workflow-service-design-amendment.md` v0.2
- `workflow-service-lifecycle-policies-amendment.md`
- `workflow-service-interface.md` v0.3
- `configuration-management-design.md` v0.1
- `configuration-management-interface.md` v0.1

It resolves the architectural approach for implementation clarification 29.3.

It does not modify WP-01 through WP-17.

## 19. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Defines policy-governed project-level conditional prerequisite configuration, ownership, precedence, validation, activation, and operation snapshot semantics. |