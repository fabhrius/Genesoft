# WorkflowService — Conditional Prerequisite Configuration Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-conditional-prerequisite-configuration-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

**Related design:** `workflow-service-conditional-prerequisite-configuration-design.md` v0.1

**Related interface:** `workflow-service-conditional-prerequisite-configuration-interface-amendment.md` v0.1

## 1. Purpose

This amendment defines the additional tests required to verify project-level conditional prerequisite configuration.

It supplements the existing WorkflowService test strategy and verifies alignment with Configuration Management.

It does not replace existing tests or change WP-01 through WP-17.

## 2. Test Objectives

The tests must demonstrate that:

1. WorkflowService owns conditional prerequisite semantics.
2. Configuration Management owns configuration versions, schemas, resolution, and activation.
3. Only policy-declared conditional prerequisites may be customized.
4. Mandatory prerequisites cannot be weakened.
5. Project configuration follows approved precedence and schema rules.
6. Structural and semantic validation remain separate.
7. Effective configuration snapshots are immutable and traceable.
8. Every lifecycle operation uses an exact configuration snapshot.
9. Later configuration activation does not alter an operation already in progress.
10. Policy migration evaluates conditional prerequisite compatibility.
11. Agents cannot modify or waive prerequisites.
12. Unavailable, incompatible, and unknown outcomes remain distinct.

## 3. Unit Tests — Conditional Prerequisite Catalogue

- CP-UT-001: Accept a valid conditional prerequisite definition.
- CP-UT-002: Reject an empty prerequisite code.
- CP-UT-003: Reject duplicate prerequisite codes within one policy version.
- CP-UT-004: Preserve the target lifecycle dimension and value.
- CP-UT-005: Preserve the policy-defined default applicability.
- CP-UT-006: Preserve the project customization permission.
- CP-UT-007: Reject an invalid evidence source definition.
- CP-UT-008: Preserve the policy-defined evidence consistency requirement.
- CP-UT-009: Ensure definitions are immutable within a policy version.
- CP-UT-010: Ensure a mandatory prerequisite cannot enter the conditional configuration catalogue.

## 4. Unit Tests — Configuration Structure and Semantic Validation

### 4.1 Structural Validation

- CP-UT-011: Accept an empty override set when the schema permits it.
- CP-UT-012: Accept a valid Boolean setting.
- CP-UT-013: Reject a non-Boolean setting.
- CP-UT-014: Reject an empty prerequisite code.
- CP-UT-015: Reject duplicate prerequisite codes.
- CP-UT-016: Reject unknown fields.
- CP-UT-017: Reject unsupported executable expressions or arbitrary predicates.
- CP-UT-018: Reject malformed configuration values.

### 4.2 Semantic Validation

- CP-UT-019: Accept a setting for a policy-declared configurable prerequisite.
- CP-UT-020: Reject a setting for an undeclared prerequisite code.
- CP-UT-021: Reject an override for a non-configurable prerequisite.
- CP-UT-022: Reject an attempt to disable a mandatory prerequisite.
- CP-UT-023: Reject a setting that changes the evidence source.
- CP-UT-024: Reject a setting that weakens the evidence consistency requirement.
- CP-UT-025: Reject a setting that changes the target lifecycle transition.
- CP-UT-026: Reject a setting that changes requirement type.
- CP-UT-027: Apply the policy default when an override is omitted.
- CP-UT-028: Preserve the exact policy version used for validation.
- CP-UT-029: Preserve `UNAVAILABLE` when a required policy dependency cannot be queried.
- CP-UT-030: Preserve `UNKNOWN` when semantic validation cannot establish an outcome.

## 5. Unit Tests — Effective Prerequisite Resolution

- CP-UT-031: Enable a configurable conditional prerequisite through project configuration.
- CP-UT-032: Disable a configurable conditional prerequisite when the policy permits it.
- CP-UT-033: Use the policy default when no project override exists.
- CP-UT-034: Include all mandatory prerequisites regardless of project settings.
- CP-UT-035: Include all applicable conditional prerequisites.
- CP-UT-036: Exclude a disabled conditional prerequisite only when policy permits it.
- CP-UT-037: Preserve `UNKNOWN` applicability.
- CP-UT-038: Produce deterministic results for identical policy and configuration inputs.
- CP-UT-039: Reject a configuration whose project identity does not match the lifecycle project.
- CP-UT-040: Reject a configuration resolved for an incorrect consumer.
- CP-UT-041: Reject a schema reference that is incompatible with the assigned policy.
- CP-UT-042: Preserve exact source and schema references.
- CP-UT-043: Do not accept invocation-level prerequisite overrides.
- CP-UT-044: Do not accept agent-provided effective prerequisite sets.

## 6. Integration Tests — Configuration Management

- CP-IT-001: Resolve project configuration using the existing `ConfigurationManager.resolve_configuration()` contract.
- CP-IT-002: Retrieve the applicable active configuration reference through the existing public contract.
- CP-IT-003: Preserve the exact `EffectiveConfigurationSnapshot` identity.
- CP-IT-004: Preserve the configuration source references.
- CP-IT-005: Preserve exact schema references.
- CP-IT-006: Verify the project identity and platform environment.
- CP-IT-007: Verify WorkflowService consumer identity.
- CP-IT-008: Do not introduce a duplicate configuration repository.
- CP-IT-009: Do not access Configuration Management persistence directly.
- CP-IT-010: Preserve an authoritative absence of optional project configuration.
- CP-IT-011: Do not interpret a failed resolution as an empty configuration.
- CP-IT-012: Do not accept a partial snapshot as a successful resolution.
- CP-IT-013: Preserve unavailable and unknown resolution outcomes.
- CP-IT-014: Verify that configuration activation and lifecycle evaluation remain separate operations.

## 7. Integration Tests — Precedence and Restrictions

- CP-IT-015: Prevent project configuration from overriding mandatory lifecycle requirements.
- CP-IT-016: Apply project overrides only to policy-configurable entries.
- CP-IT-017: Reject an override for an undeclared prerequisite.
- CP-IT-018: Reject invocation-level prerequisite changes.
- CP-IT-019: Preserve platform restrictions.
- CP-IT-020: Preserve policy-defined evidence requirements.
- CP-IT-021: Verify that component defaults cannot weaken mandatory lifecycle constraints.
- CP-IT-022: Verify deterministic resolution when all permitted sources are present.

## 8. Integration Tests — Validation and Activation

- CP-IT-023: Structural validation succeeds but semantic validation rejects an unknown prerequisite.
- CP-IT-024: Structural and semantic validation both succeed for a valid override.
- CP-IT-025: Semantic validation does not activate configuration.
- CP-IT-026: Configuration creation does not activate configuration.
- CP-IT-027: Activation is rejected when semantic validation is invalid.
- CP-IT-028: Activation requires the established trusted authorization path.
- CP-IT-029: Applicable human approval remains required.
- CP-IT-030: A successful activation does not imply that an already-running lifecycle operation uses the new snapshot.
- CP-IT-031: Preserve activation uncertainty until reconciled.
- CP-IT-032: Verify that WorkflowService does not implement a separate activation mechanism.

## 9. Integration Tests — Lifecycle Operation Snapshots

- CP-IT-033: Pin the exact configuration snapshot to a lifecycle evaluation.
- CP-IT-034: Preserve the snapshot reference in the lifecycle evidence snapshot.
- CP-IT-035: Preserve the exact policy reference.
- CP-IT-036: Preserve the effective conditional prerequisite set.
- CP-IT-037: Preserve whether each setting came from a policy default or project configuration.
- CP-IT-038: Do not mutate a pinned snapshot after a new configuration activation.
- CP-IT-039: Ensure a subsequent lifecycle operation resolves the applicable active configuration again.
- CP-IT-040: Preserve the original snapshot reference when an operation outcome is unknown.
- CP-IT-041: Ensure recovery does not silently substitute a newer snapshot.
- CP-IT-042: Ensure completed lifecycle history remains traceable to the configuration used.

## 10. Policy Migration Tests

- CP-PM-001: Accept migration when all configured conditional prerequisite codes remain compatible.
- CP-PM-002: Detect a configured code removed from the target policy.
- CP-PM-003: Detect a change in customization permission.
- CP-PM-004: Detect a change in default applicability.
- CP-PM-005: Detect a change in evidence source.
- CP-PM-006: Detect a change in evidence consistency requirements.
- CP-PM-007: Detect a change in target lifecycle semantics.
- CP-PM-008: Preserve historical configuration and policy references.
- CP-PM-009: Reject automatic migration when compatibility is unknown.
- CP-PM-010: Require explicit authorization for policy migration.
- CP-PM-011: Do not silently discard incompatible project settings.
- CP-PM-012: Preserve existing WP-16 migration semantics.

## 11. Failure and Recovery Tests

- CP-RC-001: Preserve unavailable configuration resolution.
- CP-RC-002: Preserve incomplete configuration validation.
- CP-RC-003: Preserve unknown activation outcomes.
- CP-RC-004: Do not interpret a source failure as an empty override set.
- CP-RC-005: Reconcile an uncertain configuration operation using its original identity.
- CP-RC-006: Preserve the configuration snapshot associated with an uncertain lifecycle operation.
- CP-RC-007: Do not blindly retry using a newer configuration.
- CP-RC-008: Recover historical policy and configuration references after restart.
- CP-RC-009: Preserve lifecycle state when configuration resolution fails.
- CP-RC-010: Do not automatically activate or migrate configuration during recovery.

## 12. Security and Authorization Tests

- CP-SE-001: Reject unauthorized project configuration access.
- CP-SE-002: Reject agent attempts to activate configuration.
- CP-SE-003: Reject agent attempts to modify the effective prerequisite set directly.
- CP-SE-004: Reject agent attempts to weaken mandatory prerequisites.
- CP-SE-005: Verify Orchestrator authorization for activation.
- CP-SE-006: Verify applicable human approval requirements.
- CP-SE-007: Ensure configuration snapshots contain no secret values.
- CP-SE-008: Ensure error and diagnostic information does not expose secret values.
- CP-SE-009: Verify that configuration references do not grant authorization.

## 13. System and Acceptance Tests

### 13.1 Default Conditional Prerequisite

Given an assigned policy defining a configurable conditional prerequisite:

- Resolve project configuration with no explicit override.
- Apply the policy-defined default.
- Verify the effective prerequisite set.
- Verify that the snapshot and policy references are preserved.

### 13.2 Enabled Project Override

Given a configurable conditional prerequisite whose default is disabled:

- Create and validate a project configuration enabling it.
- Activate the configuration through the authorized process.
- Initiate a lifecycle evaluation.
- Verify that the prerequisite is included.
- Verify that its authoritative evidence is evaluated.

### 13.3 Disabled Project Override

Given a configurable conditional prerequisite whose default is enabled:

- Create and validate a project configuration disabling it.
- Activate the configuration through the authorized process.
- Initiate a lifecycle evaluation.
- Verify that the prerequisite is excluded only because the assigned policy permits this override.
- Verify that all mandatory prerequisites remain included.

### 13.4 Mandatory Prerequisite Protection

Given a mandatory lifecycle prerequisite:

- Attempt to disable it through project configuration.
- Verify that semantic validation rejects the configuration.
- Verify that activation cannot proceed using the invalid configuration.
- Verify that lifecycle progression remains subject to the mandatory prerequisite.

### 13.5 Unknown Prerequisite Injection

Given a project configuration containing an undeclared prerequisite code:

- Perform structural validation.
- Perform WorkflowService semantic validation.
- Verify rejection.
- Verify that no arbitrary prerequisite is introduced into the effective set.

### 13.6 Configuration Activation During Lifecycle Evaluation

Given a lifecycle operation using configuration snapshot A:

- Begin the lifecycle evaluation.
- Activate a new valid project configuration producing snapshot B.
- Complete or reconcile the original lifecycle operation.
- Verify that it retains snapshot A.
- Initiate a subsequent lifecycle operation.
- Verify that the subsequent operation resolves snapshot B where applicable.

### 13.7 Configuration Source Unavailability

Given an unavailable configuration source:

- Request a lifecycle evaluation.
- Verify that the failure is not interpreted as an empty override set.
- Verify that the lifecycle operation does not proceed using assumed defaults.
- Restore the source and perform authoritative reevaluation.

### 13.8 Policy Migration

Given a project with active conditional prerequisite configuration:

- Propose a migration to a new policy version.
- Evaluate compatibility of all configured codes and their semantics.
- Verify that incompatible or unknown settings prevent automatic migration.
- Verify that explicit authorization and applicable approval are required.
- Verify that historical references remain intact.

### 13.9 Agent Boundary

Given an agent proposal to disable a mandatory prerequisite or add an undeclared conditional prerequisite:

- Route the proposal through the authorized platform path.
- Verify that the agent cannot directly modify or activate configuration.
- Verify that WorkflowService semantic validation rejects prohibited changes.
- Verify that Orchestrator retains effective authorization authority.

## 14. Traceability

| Requirement | Test coverage |
|---|---|
| Catalogue and policy ownership | CP-UT-001 to CP-UT-010 |
| Structural and semantic validation | CP-UT-011 to CP-UT-030 |
| Effective prerequisite resolution | CP-UT-031 to CP-UT-044 |
| Configuration Management integration | CP-IT-001 to CP-IT-014 |
| Precedence and mandatory restrictions | CP-IT-015 to CP-IT-022 |
| Validation and activation | CP-IT-023 to CP-IT-032 |
| Lifecycle snapshot consistency | CP-IT-033 to CP-IT-042 |
| Policy migration compatibility | CP-PM-001 to CP-PM-012 |
| Failure and recovery | CP-RC-001 to CP-RC-010 |
| Security and authorization | CP-SE-001 to CP-SE-009 |
| End-to-end behavior | Sections 13.1 to 13.9 |

## 15. Acceptance Criteria

The amendment is considered covered when:

1. Only policy-declared conditional prerequisites can be configured.
2. Mandatory prerequisites cannot be disabled or weakened.
3. Configuration Management owns configuration resolution and activation.
4. WorkflowService owns lifecycle semantic validation and applicability.
5. Structural and semantic validation remain separate.
6. Configuration precedence is deterministic and policy-constrained.
7. Effective configuration snapshots are immutable and traceable.
8. Lifecycle operations pin the exact configuration snapshot they use.
9. Later configuration activation does not alter an operation already in progress.
10. Policy migration evaluates conditional prerequisite compatibility.
11. Agents cannot directly modify or waive prerequisites.
12. Failure, incompatibility, and unknown outcomes remain explicit.

This document defines test coverage. It does not assert that tests have been implemented or executed.

## 16. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Adds coverage for policy-governed conditional prerequisite configuration, validation, precedence, activation, snapshot consistency, and migration. |