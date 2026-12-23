# WorkflowService — Policy Migration Compatibility Test Strategy Amendment

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/workflow-service-policy-migration-compatibility-test-strategy-amendment.md`  
**Version:** 0.1  
**Date:** 2026-12-23  
**Status:** Approved

**Applies to:** `docs/05-quality/workflow-service-test-strategy.md` v0.2

**Related design:** `workflow-service-policy-migration-compatibility-design.md` v0.1

**Related interface:** `workflow-service-policy-migration-compatibility-interface-amendment.md` v0.1

## 1. Purpose

This amendment defines additional test coverage for lifecycle policy migration compatibility evaluation.

It supplements the existing WorkflowService test strategy.

It does not replace existing tests or modify WP-01 through WP-17.

## 2. Test Objectives

Verify that:

1. Compatibility evaluation considers the complete applicable migration scope.
2. Current and target policy references are verified.
3. Project lifecycle state is evaluated against the target policy.
4. Relevant tasks, approvals, artifacts, evidence, blockers, and configuration are evaluated.
5. Compatibility statuses follow conservative aggregation rules.
6. Compatibility evaluation does not mutate external or lifecycle state.
7. Compatibility is distinct from authorization.
8. Relevant source changes invalidate stale evaluations.
9. Migration commits atomically within WorkflowService persistence.
10. Unknown outcomes are recovered without blind retries.
11. Historical lifecycle decisions retain their original policy references.

## 3. Unit Tests

### 3.1 Policy Reference Validation

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-001 | Current policy matches project assignment | Evaluation continues |
| PMC-UT-002 | Current policy differs from assignment | Evaluation rejected |
| PMC-UT-003 | Target policy does not exist | UNKNOWN or explicit rejection according to authoritative result |
| PMC-UT-004 | Target policy is DRAFT | Migration ineligible |
| PMC-UT-005 | Target policy is APPROVED and eligible | Evaluation continues |
| PMC-UT-006 | Target policy is RETIRED and unavailable for migration | Migration ineligible |
| PMC-UT-007 | Immutable policy reference is inconsistent | UNKNOWN |

### 3.2 Lifecycle State Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-008 | Current phase supported by target policy | No issue |
| PMC-UT-009 | Current phase unsupported | INCOMPATIBLE |
| PMC-UT-010 | Current status violates target invariant | INCOMPATIBLE |
| PMC-UT-011 | Terminal state requires exceptional handling | REQUIRES_REVIEW or INCOMPATIBLE according to approved rule |
| PMC-UT-012 | Lifecycle state cannot be verified | UNKNOWN |
| PMC-UT-013 | Lifecycle version changes during evaluation | Stale evaluation rejected |

### 3.3 Prerequisite Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-014 | Mandatory prerequisites unchanged and satisfied | No issue |
| PMC-UT-015 | New mandatory prerequisite already satisfied | No incompatibility |
| PMC-UT-016 | New mandatory prerequisite unsatisfied | INCOMPATIBLE or REQUIRES_REVIEW according to approved migration semantics |
| PMC-UT-017 | Conditional prerequisite not applicable | Not treated as satisfied |
| PMC-UT-018 | Conditional prerequisite configuration unavailable | UNKNOWN |
| PMC-UT-019 | Required evidence is stale | UNKNOWN or INCOMPATIBLE according to authoritative evidence result |

### 3.4 Task Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-020 | No relevant outstanding tasks | No issue |
| PMC-UT-021 | Optional outstanding task remains valid | No incompatibility |
| PMC-UT-022 | Mandatory outstanding task no longer satisfies target requirements | Issue identified |
| PMC-UT-023 | Task state unavailable | UNKNOWN |
| PMC-UT-024 | Task dependencies changed during evaluation | Evaluation invalidated |

### 3.5 Approval Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-025 | Existing approval remains applicable to exact artifact version | No issue |
| PMC-UT-026 | Target policy introduces a new required approval | Issue identified |
| PMC-UT-027 | Pending approval changes migration consequences | REQUIRES_REVIEW or INCOMPATIBLE according to policy |
| PMC-UT-028 | Approval references a different artifact version | Existing approval not transferred |
| PMC-UT-029 | Approval state unavailable | UNKNOWN |

### 3.6 Artifact and Evidence Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-030 | Required artifact and exact version verified | No issue |
| PMC-UT-031 | Required artifact missing | INCOMPATIBLE |
| PMC-UT-032 | Evidence is stale | Evaluation does not report COMPATIBLE |
| PMC-UT-033 | Evidence consistency is UNKNOWN | UNKNOWN |
| PMC-UT-034 | Immutable reference verified but applicability changes | Applicability reevaluated |
| PMC-UT-035 | Evidence source unavailable | UNKNOWN |

### 3.7 Blocker and Recovery Compatibility

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-036 | No active blockers | No issue |
| PMC-UT-037 | Active blocker conflicts with target requirements | Issue identified |
| PMC-UT-038 | Blocker source reports UNKNOWN | UNKNOWN |
| PMC-UT-039 | Unresolved lifecycle operation exists | Migration prevented or UNKNOWN |
| PMC-UT-040 | Recovery is required | Migration cannot proceed automatically |

### 3.8 Result Aggregation

| ID | Scenario | Expected result |
|---|---|---|
| PMC-UT-041 | All checks succeed | COMPATIBLE |
| PMC-UT-042 | At least one established incompatibility | INCOMPATIBLE |
| PMC-UT-043 | Review required and no incompatibility | REQUIRES_REVIEW |
| PMC-UT-044 | Required information unavailable and no incompatibility | UNKNOWN |
| PMC-UT-045 | Incompatibility and review issues coexist | INCOMPATIBLE |
| PMC-UT-046 | Unknown and review issues coexist without incompatibility | UNKNOWN |
| PMC-UT-047 | Empty issue collection with UNKNOWN status | Remains UNKNOWN |
| PMC-UT-048 | Incomplete evaluation | Never COMPATIBLE |

## 4. Integration Tests

| ID | Scenario | Expected result |
|---|---|---|
| PMC-IT-001 | Retrieve current and target policy definitions | Exact immutable references used |
| PMC-IT-002 | Retrieve project lifecycle snapshot | Expected lifecycle version checked |
| PMC-IT-003 | Retrieve task information | TaskService remains authoritative |
| PMC-IT-004 | Retrieve approval information | ApprovalService remains authoritative |
| PMC-IT-005 | Retrieve artifact information | Exact artifact versions preserved |
| PMC-IT-006 | Retrieve configuration snapshot | Exact configuration version preserved |
| PMC-IT-007 | Retrieve blocker information | WorkflowService uses authoritative blocker state |
| PMC-IT-008 | One required source unavailable | Evaluation cannot be COMPATIBLE |
| PMC-IT-009 | Source revision changes after evaluation | Evaluation invalidated |
| PMC-IT-010 | Policy target changes eligibility | Migration precondition fails |
| PMC-IT-011 | All source information remains applicable | Compatibility result may be used for remaining checks |
| PMC-IT-012 | Compatibility evaluation is repeated | No external state mutation |

## 5. Authorization Tests

| ID | Scenario | Expected result |
|---|---|---|
| PMC-AU-001 | COMPATIBLE without authorization | Migration rejected |
| PMC-AU-002 | Valid authorization for exact migration | Authorization accepted |
| PMC-AU-003 | Authorization references another target policy | Rejected |
| PMC-AU-004 | Authorization references another operation | Rejected |
| PMC-AU-005 | Authorization references stale lifecycle version | Rejected |
| PMC-AU-006 | Agent attempts direct migration | Rejected |
| PMC-AU-007 | REQUIRES_REVIEW with ordinary authorization | Migration not automatically permitted |
| PMC-AU-008 | UNKNOWN compatibility result | Migration rejected |

## 6. Persistence and Concurrency Tests

| ID | Scenario | Expected result |
|---|---|---|
| PMC-PC-001 | Successful migration | Assignment, operation, history, and Outbox intent committed atomically |
| PMC-PC-002 | Local persistence failure | No partial assignment |
| PMC-PC-003 | Concurrent lifecycle transition | Stale migration rejected |
| PMC-PC-004 | Concurrent policy migration | Only one operation can commit against the expected version |
| PMC-PC-005 | Configuration changes during evaluation | Reevaluation required |
| PMC-PC-006 | Relevant source revision changes | Reevaluation required |
| PMC-PC-007 | Duplicate migration request | Idempotent result |
| PMC-PC-008 | Same idempotency key with different request | Rejected |
| PMC-PC-009 | Migration commit succeeds but response is lost | Outcome reconciled using original operation identity |
| PMC-PC-010 | Migration fails before commit | Previous assignment retained |

## 7. Historical Traceability Tests

| ID | Scenario | Expected result |
|---|---|---|
| PMC-HT-001 | Migration succeeds | Previous and new policy references recorded |
| PMC-HT-002 | Historical transition queried after migration | Original policy reference preserved |
| PMC-HT-003 | Historical policy is SUPERSEDED | Historical reference remains valid |
| PMC-HT-004 | Historical policy is RETIRED | Historical reference remains valid |
| PMC-HT-005 | Migration rejected | Existing assignment and history remain unchanged |
| PMC-HT-006 | Migration result is UNKNOWN | No false successful assignment recorded |

## 8. Recovery Tests

| ID | Scenario | Expected result |
|---|---|---|
| PMC-RC-001 | Crash before migration transaction | Previous assignment remains |
| PMC-RC-002 | Crash during atomic transaction | Database transaction guarantees consistent outcome |
| PMC-RC-003 | Commit succeeds but response is lost | Original operation reconciled |
| PMC-RC-004 | Recovery finds new assignment and successful operation | Migration recognized as completed |
| PMC-RC-005 | Recovery finds previous assignment and failed operation | Failure preserved |
| PMC-RC-006 | Recovery cannot establish outcome | UNKNOWN preserved |
| PMC-RC-007 | Retry after confirmed success | No second migration |
| PMC-RC-008 | Target policy becomes unavailable during recovery | No fabricated compatibility result |

## 9. System Acceptance Scenarios

The system-level tests must include:

1. Compatible migration with all required source information available.
2. Migration rejected because the target policy invalidates the current lifecycle state.
3. Migration requiring review because outstanding work needs an explicit decision.
4. Migration with an unsatisfied newly mandatory prerequisite.
5. Migration with a pending approval whose applicability changes.
6. Migration with stale artifact or validation evidence.
7. Migration when a required source component is unavailable.
8. Migration attempted after lifecycle state changes.
9. Migration attempted without Orchestrator authorization.
10. Migration successfully committed with complete historical traceability.
11. Migration interrupted with an unknown outcome and subsequently recovered.
12. Verification that previous lifecycle decisions retain their original policy references.

## 10. Traceability

| Requirement | Test coverage |
|---|---|
| Policy identity and eligibility | PMC-UT-001..007 |
| Lifecycle state compatibility | PMC-UT-008..013 |
| Prerequisite compatibility | PMC-UT-014..019 |
| Task compatibility | PMC-UT-020..024 |
| Approval compatibility | PMC-UT-025..029 |
| Artifact and evidence compatibility | PMC-UT-030..035 |
| Blocker and recovery compatibility | PMC-UT-036..040 |
| Result aggregation | PMC-UT-041..048 |
| External component integration | PMC-IT-001..012 |
| Authorization | PMC-AU-001..008 |
| Persistence and concurrency | PMC-PC-001..010 |
| Historical traceability | PMC-HT-001..006 |
| Recovery | PMC-RC-001..008 |
| System behavior | Section 9 |

## 11. Acceptance Criteria

The implementation is acceptable when:

1. Compatibility evaluation covers every applicable migration dimension.
2. Incomplete evaluation never produces COMPATIBLE.
3. Compatibility never grants authorization.
4. Relevant changes invalidate stale evaluations.
5. Migration preserves component ownership.
6. Successful migration is atomic within WorkflowService persistence.
7. Historical policy references remain immutable.
8. Unknown outcomes are preserved and recoverable.
9. No automatic migration occurs for existing projects.
10. No approved WP-01 through WP-17 decision is modified.

This document defines test coverage. It does not assert that tests have been implemented or executed.

## 12. Version History

| Version | Date | Status | Description |
|---|---|---|---|
| 0.1 | 2026-12-23 | Approved | Adds tests for policy compatibility evaluation, aggregation, source integration, authorization, persistence, historical traceability, and recovery. |