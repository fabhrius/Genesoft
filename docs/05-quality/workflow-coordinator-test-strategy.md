# WorkflowCoordinator — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** WorkflowCoordinator Test Strategy  
**Version:** 0.3  
**Date:** 2026-12-27  
**Status:** Approved  
**Destination:** `docs/05-quality/workflow-coordinator-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the `WorkflowCoordinator` component.

Its objective is to verify that WorkflowCoordinator:

- Evaluates workflow conditions using authoritative information supplied by the Orchestrator.
- Identifies eligible logical actions without duplicating domain rules.
- Produces valid, consistent and traceable action plans.
- Persists evaluations and proposals before returning them to the Orchestrator.
- Records authoritative dispatch and operation-outcome observations reported by the Orchestrator.
- Reevaluates workflow progression when appropriate.
- Preserves coordination progress and immutable action history.
- Handles partial information, partial completion and uncertain outcomes safely.
- Processes relevant persisted events through the authorized Orchestrator path.
- Prevents duplicate logical coordination work.
- Protects coordination records against conflicting concurrent updates.
- Recovers interrupted coordination without blindly repeating operations.
- Respects authorization, human approval, operational admissibility and Emergency Stop restrictions through the established platform boundaries.
- Preserves the separation between workflow coordination, authorization, command dispatch and application-service business rules.
- Consumes the approved public contracts without introducing alternative interfaces or bypassing their responsibilities.

The strategy covers unit, component, contract, persistence, integration, concurrency, event-processing, security, recovery and system-level tests.

It is aligned with:

- `docs/03-architecture/workflow-coordinator-design.md` v0.3.
- `docs/03-architecture/orchestrator-design.md` v0.3.
- `docs/04-specifications/workflow-coordinator-interface.md` v0.2.
- `docs/04-specifications/orchestrator-interface.md` v0.3.
- `docs/04-specifications/workflow-service-interface.md` v0.3.
- `docs/04-specifications/trusted-execution-context.md` v0.1.
- `docs/04-specifications/platform-error-contract.md` v0.1.

The WorkflowCoordinator interface specification is the authoritative source for the public contracts and operation semantics tested here.

This strategy does not introduce new application behavior or modify the responsibilities established by the approved architecture.

## 2. Scope

### 2.1 In scope

The following behaviors are within the scope of WorkflowCoordinator testing:

- Coordination request validation.
- Evaluation-input validation.
- Project and snapshot consistency.
- Source-observation completeness.
- Workflow evaluation.
- Workflow condition handling.
- Approval and artifact-version conditions.
- Action planning.
- Action schema and parameter validation.
- Action dependency validation.
- Coordination status management.
- Action proposal and outcome-observation handling.
- Public WorkflowCoordinator interface behavior.
- Coordination and action persistence.
- Immutable evaluation, plan and outcome history.
- Request and outcome idempotency.
- Action idempotency-key preservation.
- Optimistic concurrency.
- Stale-plan identification and supersession.
- Event-triggered reevaluation through the Orchestrator.
- Recovery using authoritative information supplied by the Orchestrator.
- Explicit handling of unknown outcomes.
- Error handling.
- Security and architectural boundaries.
- Observability and traceability.
- SQLite persistence integration.
- Integration with the Orchestrator's coordination path.
- Compatibility with authoritative service snapshot contracts.
- Verification that WorkflowCoordinator does not access application services directly.

### 2.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Project identity, descriptive information and administration inside ProjectService.
- Lifecycle phases, operational statuses, transition rules and lifecycle history inside WorkflowService.
- Task state, dependencies, assignments, priorities and task operations inside TaskService.
- Approval creation, decisions and validation inside ApprovalService.
- Technical execution lifecycle and results inside ExecutionController.
- Resource budgets and reservations inside ResourceManager.
- Authentication and authorization decisions inside the Orchestrator's security components.
- Operational-admissibility decisions and Emergency Stop enforcement inside the Orchestrator.
- TrustedExecutionContext creation and validation outside the WorkflowCoordinator boundary.
- Command dispatch and application-service invocation.
- Agent invocation lifecycle inside AgentManager.
- Event persistence, delivery guarantees and consumer-tracking infrastructure.
- Artifact storage and version management.
- Functional correctness of generated software.

WorkflowCoordinator tests may verify integration contracts and responsibility boundaries with these components. They must not reproduce their internal business-rule test suites.

### 2.3 Explicit boundary for evaluation data

WorkflowCoordinator receives a `WorkflowEvaluationInput` assembled by the Orchestrator.

It does not retrieve project, workflow, task, approval or execution information directly.

Consequently:

- WorkflowCoordinator tests validate the supplied snapshots and their consistency.
- WorkflowCoordinator tests validate the interpretation of explicit source-observation metadata.
- WorkflowCoordinator tests verify that missing or incomplete information is not treated as an empty or complete result.
- Orchestrator tests verify the controlled retrieval and composition of evaluation input through QueryDispatcher.
- Application-service tests verify the correctness of the snapshots returned by their respective services.

Task pagination and service-query mechanics belong to the relevant service and Orchestrator test suites. They must not be implemented as direct TaskService access inside WorkflowCoordinator.

### 2.4 Contract version under test

The target public contract is:

`docs/04-specifications/workflow-coordinator-interface.md` v0.2.

Tests must not preserve obsolete public signatures or enum values merely because they existed in earlier implementations or test strategies.

In particular, the following are obsolete for this version:

- `WorkflowCoordinator.coordinate()`.
- `WorkflowActionCoordinator.execute_action()`.
- Direct application-service retrieval by WorkflowCoordinator.
- Direct application-service operation delegation by WorkflowCoordinator.
- `CoordinationStatus.EXECUTING`.
- The previous `ExecutionContext` terminology in place of `TrustedExecutionContext`.

## 3. Ownership and Architectural Boundaries

### 3.1 WorkflowCoordinator responsibility

WorkflowCoordinator is responsible for:

1. Validating a coordination request and supplied evaluation input.
2. Evaluating logical workflow conditions.
3. Producing valid action proposals.
4. Persisting evaluations and action plans.
5. Recording outcome observations reported by the Orchestrator.
6. Maintaining coordination and action history.
7. Reevaluating when appropriate using newly supplied authoritative input.
8. Recovering incomplete coordination using persisted history and supplied authoritative information.

It does not authorize, dispatch or execute actions.

### 3.2 Orchestrator responsibility

The Orchestrator is responsible for:

- Validating incoming coordination requests.
- Obtaining authoritative information through QueryDispatcher.
- Applying authorization and operational-admissibility controls.
- Enforcing Emergency Stop and other mandatory safety restrictions.
- Creating fresh TrustedExecutionContext instances when required.
- Dispatching accepted proposals through CommandDispatcher.
- Receiving authoritative operation results.
- Reporting dispatch and outcome observations to WorkflowCoordinator.
- Obtaining fresh evaluation input when another evaluation cycle is required.

Authorization of one proposal does not authorize another proposal in the same plan.

Each proposal must be independently evaluated.

### 3.3 Application-service responsibility

The responsible application service remains authoritative for its own business operation.

WorkflowCoordinator must not duplicate:

- Project lifecycle rules.
- Task activation or dependency rules.
- Approval decisions.
- Execution lifecycle rules.
- Resource reservation rules.

An action proposal does not constitute a command accepted by an application service.

### 3.4 TrustedExecutionContext boundary

WorkflowCoordinator must not:

- Create TrustedExecutionContext.
- Accept a context from untrusted input.
- Modify or extend a context.
- Reuse a context for a delegated operation.
- Treat request metadata as proof of authorization.

`WorkflowEvaluationInput` must not contain TrustedExecutionContext, credentials, authorization grants or permission lists.

Queries that require trusted context remain subject to the Orchestrator's authorization and context-creation requirements.

### 3.5 Dependency direction

The tests must enforce the following interaction direction:

```text
Orchestrator
    |
    +--> QueryDispatcher
    |
    +--> WorkflowCoordinator
    |       |
    |       +--> WorkflowEvaluator
    |       +--> WorkflowPlanner
    |       +--> WorkflowActionValidator
    |       +--> WorkflowOutcomeRecorder
    |       +--> Coordination repositories
    |
    +--> CommandDispatcher
            |
            +--> Responsible application services
```

WorkflowCoordinator must never call the Orchestrator back.

It must not obtain a direct route to ProjectService, WorkflowService, TaskService, ApprovalService, ExecutionController or ResourceManager.

## 4. Testing Principles

1. Test public contracts independently of implementation details.
2. Prefer deterministic tests using fakes, stubs and controlled fault injection.
3. Verify both successful behavior and prohibited behavior.
4. Preserve the separation between coordination, authorization and execution.
5. Use authoritative service information supplied through the approved boundary.
6. Treat an action proposal as a proposal, not as an authorized or executed operation.
7. Persist action plans before returning them to the Orchestrator.
8. Record outcomes only from observations reported by the Orchestrator.
9. Preserve historical evaluations, plans, proposals and outcome observations.
10. Treat uncertain outcomes as first-class states.
11. Never blindly retry a side-effecting operation whose outcome is unknown.
12. Verify idempotency under duplicate requests, outcomes and event delivery.
13. Test concurrency and recovery, not only sequential execution.
14. Avoid arbitrary wall-clock delays; use controlled clocks and synchronization.
15. Do not require a live LLM provider for ordinary automated tests.
16. Do not infer approval, task completion or project transitions from missing information.
17. Verify that a failed or uncertain operation is never reported as successful.
18. Reuse existing platform contracts and infrastructure rather than introducing parallel mechanisms.
19. Validate the exact public request and result contracts of dependent services.
20. Verify that WorkflowCoordinator never bypasses the Orchestrator.
21. Distinguish successful completion of a coordination operation from completion of the project lifecycle.
22. Treat each source observation according to its declared completeness.
23. Do not assume that independently obtained snapshots represent one atomic global snapshot.
24. Do not interpret an unavailable source as an empty collection.
25. Do not infer authorization or operational admissibility from an action plan or evaluation result.
26. Do not silently adapt obsolete or incompatible contracts by discarding required information.
27. Verify that recovery uses fresh authoritative input supplied by the Orchestrator.
28. Preserve uncertainty when the available evidence does not establish a definitive outcome.

## 5. Test Levels

| Level | Purpose |
|---|---|
| Unit | Verify individual validators, evaluators, planners and outcome-recording rules |
| Component | Verify WorkflowCoordinator through its public interface |
| Contract | Verify public data structures, protocols, invariants and dependency compatibility |
| Persistence | Verify coordination, evaluation, plan and outcome persistence |
| Integration | Verify interactions with SQLite and the Orchestrator-controlled paths |
| Event processing | Verify event-triggered coordination and idempotent handling |
| Concurrency | Verify behavior under simultaneous requests and updates |
| Security | Verify authorization and architectural boundaries |
| Recovery | Verify reconciliation after interruption and uncertain outcomes |
| System | Verify complete workflow progression across platform components |

Tests should be organized so that failures identify the narrowest responsible component.

## 6. Test Fixtures and Test Doubles

### 6.1 Canonical workflow fixtures

Use deterministic project and workflow snapshots.

| Fixture | Description |
|---|---|
| WF-001 | Project in INITIATION with ACTIVE status and no outstanding actions |
| WF-002 | Project in REQUIREMENTS with requirements awaiting completion |
| WF-003 | Project in ARCHITECTURE with required artifacts available |
| WF-004 | Project in IMPLEMENTATION with eligible pending tasks |
| WF-005 | Project in VALIDATION with tests pending |
| WF-006 | Project in DELIVERY with required approvals satisfied |
| WF-007 | Project in WAITING_APPROVAL |
| WF-008 | Project in BLOCKED |
| WF-009 | Project in PAUSED |
| WF-010 | Project in COMPLETED |
| WF-011 | Project in CANCELLED |
| WF-012 | Project with unmet task dependencies |
| WF-013 | Project with an outstanding human approval |
| WF-014 | Project with an unresolved action outcome |
| WF-015 | Project with an active Emergency Stop observation |
| WF-016 | Project with stale workflow information |
| WF-017 | Project with partially completed coordination actions |
| WF-018 | Project with inconsistent or incomplete source information |
| WF-019 | Project with multiple eligible tasks |
| WF-020 | Project with task snapshots from different source revisions |
| WF-021 | Project with an approval associated with an obsolete artifact version |
| WF-022 | Project with an execution outcome that remains UNKNOWN |
| WF-023 | Project with multiple independent eligible actions |
| WF-024 | Project with dependent actions |
| WF-025 | Project with an action plan that becomes stale before dispatch |
| WF-026 | Project with unavailable ProjectService information |
| WF-027 | Project with unavailable WorkflowService information |
| WF-028 | Project with partially available task information |
| WF-029 | Project with unavailable approval information |
| WF-030 | Project with inconsistent project identifiers across snapshots |

Each fixture must use distinct project, task, artifact, approval, execution, event, coordination, evaluation, plan, action and outcome identifiers where applicable.

Every snapshot must be constructed according to its owning service contract.

Fixtures must not invent alternative versions of ProjectSnapshot, WorkflowStateSnapshot, TaskSnapshot, ApprovalSnapshot or ExecutionSnapshot.

### 6.2 Required test doubles

#### FakeWorkflowEvaluator

Simulates evaluation of supplied authoritative information.

It must support:

- Valid workflow evaluations.
- Eligible and ineligible tasks.
- Pending approvals.
- Missing or inconsistent information.
- Blocked and waiting conditions.
- Partial and unavailable source observations.
- Evaluation failures.
- Deterministic results for equivalent inputs.

It must not retrieve information from application services or modify domain state.

#### FakeWorkflowPlanner

Simulates action-plan generation.

It must support:

- Valid plans.
- Empty plans.
- Multiple independent actions.
- Actions with dependencies.
- Invalid plans.
- Duplicate action identifiers.
- Cyclic dependencies.
- Invalid parameters.
- Deterministic action identifiers and idempotency keys.

It must not execute actions or authorize operations.

#### FakeWorkflowActionValidator

Validates proposed actions and plans.

It must support:

- Recognized action types.
- Unsupported action types.
- Valid and invalid parameter schemas.
- Missing required references.
- Cross-project references.
- Duplicate action identifiers.
- Invalid prerequisites.
- Cyclic dependencies.
- Unrecognized responsible components.
- Prohibited infrastructure instructions.
- Invalid idempotency identities.

Validation must not constitute authorization.

#### FakeWorkflowOutcomeRecorder

Simulates immutable outcome recording.

It must support:

- Valid non-dispatch observations.
- Valid dispatched outcome observations.
- Duplicate observations.
- Conflicting outcome identifiers.
- Unknown coordination identifiers.
- Unknown action identifiers.
- Invalid dispatch/outcome combinations.
- Persistence failures.
- Multiple observations for one action.
- Later reconciliation observations.

It must not query responsible application services.

#### FakeWorkflowCoordinationRepository

Simulates coordination persistence.

It must support:

- `create`
- `get`
- `update`
- `find_incomplete`

It must support:

- Missing coordination records.
- Duplicate creation attempts.
- Expected-version validation.
- Concurrent updates.
- Persistence failures.
- Reloading persisted records.
- Finding incomplete coordination records.

#### FakeWorkflowEvaluationRepository

Simulates immutable evaluation persistence.

It must support:

- Saving evaluations.
- Retrieving evaluations by identifier.
- Listing evaluations by coordination.
- Duplicate evaluation identifiers.
- Conflicting reuse of an identifier.
- Persistence failures.
- Preserving historical evaluation records.

#### FakeWorkflowActionRepository

Simulates action-plan and action-result persistence.

It must support:

- Saving and retrieving plans.
- Listing plans by coordination.
- Saving and retrieving action results.
- Duplicate result handling.
- Conflicting result identifiers.
- Persistence failures.
- Preserving previously recorded outcomes.
- Reloading records after simulated restart.

#### FakeOrchestrator

Simulates the Orchestrator-controlled boundary for component and integration tests.

It must support:

- Valid coordination requests.
- Invalid or rejected requests.
- Authoritative evaluation-input composition.
- Individual proposal authorization outcomes.
- Operational-admissibility outcomes.
- Emergency Stop restrictions.
- Dispatch acknowledgements.
- Application-service operation results.
- Non-dispatch observations.
- Dispatched outcomes.
- Unknown outcomes.
- Controlled interruptions.
- Fresh evaluation-input retrieval.

It must allow tests to verify that WorkflowCoordinator never bypasses the Orchestrator.

It must not make WorkflowCoordinator appear to own authorization or dispatch.

#### FakeEventSource

Simulates delivery from the existing persisted Event Log.

It must support:

- Valid persisted events.
- Duplicate event delivery.
- Out-of-order events where permitted by infrastructure.
- Redelivery after processing failure.
- Interrupted processing.
- Stable event identifiers and metadata.

Event envelope and consumer-tracking contracts must reuse the existing platform infrastructure.

#### FakeClock

Provides deterministic control over timestamps.

It must support:

- Advancing time.
- Verifying creation and update timestamps.
- Verifying observation timestamps.
- Simulating elapsed recovery intervals.

Tests must not depend on arbitrary sleep intervals.

### 6.3 Prohibited test doubles

WorkflowCoordinator component tests must not introduce fake direct dependencies that contradict the approved architecture.

In particular, do not introduce:

- A FakeWorkflowActionCoordinator that executes proposals.
- A WorkflowCoordinator dependency that invokes ProjectService.
- A WorkflowCoordinator dependency that invokes WorkflowService.
- A WorkflowCoordinator dependency that invokes TaskService.
- A WorkflowCoordinator dependency that invokes ApprovalService.
- A WorkflowCoordinator dependency that invokes ExecutionController.
- A WorkflowCoordinator dependency that invokes ResourceManager.
- A WorkflowCoordinator dependency that calls the Orchestrator to request authorization or dispatch.

The Orchestrator may use fakes for these components in its own tests.

## 7. Contract Tests

### 7.1 Immutability

Verify that public data contracts preserve their declared immutability.

Tests must cover:

- Frozen dataclass behavior.
- Immutable tuple collections.
- Immutable set representations where applicable.
- Defensive copying or immutable mappings for nested parameters.
- Prevention of mutation through exposed references.
- Preservation of historical values after subsequent operations.

A frozen dataclass containing a mutable nested dictionary is not considered deeply immutable.

### 7.2 Enumerations

Verify the declared enum values and reject unsupported values.

The tests must cover:

**WorkflowTriggerType**

- `USER_REQUEST`
- `INTERNAL_REQUEST`
- `PROJECT_EVENT`
- `TASK_EVENT`
- `APPROVAL_EVENT`
- `EXECUTION_EVENT`
- `RECOVERY`

**CoordinationStatus**

- `PENDING`
- `EVALUATING`
- `PLANNED`
- `WAITING`
- `BLOCKED`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

The tests must explicitly verify that `EXECUTING` is not a valid CoordinationStatus.

**WorkflowActionType**

- `INVOKE_AGENT`
- `CREATE_TASK`
- `ACTIVATE_TASK`
- `REQUEST_APPROVAL`
- `REQUEST_PHASE_TRANSITION`
- `REQUEST_STATUS_TRANSITION`
- `COORDINATE_EXECUTION`
- `WAIT_FOR_CONDITION`
- `REQUEST_INTERVENTION`
- `REEVALUATE_WORKFLOW`

**WorkflowActionStatus**

- `PROPOSED`
- `DISPATCHED`
- `PENDING`
- `COMPLETED`
- `WAITING`
- `BLOCKED`
- `REJECTED`
- `FAILED`
- `UNKNOWN`
- `SUPERSEDED`
- `CANCELLED`

**WorkflowActionDispatchStatus**

- `NOT_DISPATCHED`
- `DISPATCHED`

**WorkflowActionNonDispatchReason**

- `AUTHORIZATION_REJECTED`
- `ADMISSION_REJECTED`
- `DEFERRED`
- `SUPERSEDED`
- `CANCELLED`

**WorkflowActionOutcomeStatus**

- `PENDING`
- `COMPLETED`
- `WAITING`
- `BLOCKED`
- `REJECTED`
- `FAILED`
- `UNKNOWN`

**WorkflowEvaluationSourceStatus**

- `AVAILABLE`
- `PARTIAL`
- `UNAVAILABLE`

**WorkflowEvaluationOutcome**

- `ACTIONS_AVAILABLE`
- `WAITING`
- `BLOCKED`
- `NO_ACTION_REQUIRED`
- `INTERVENTION_REQUIRED`
- `INFORMATION_INCOMPLETE`

Tests must verify that obsolete values from previous versions are not silently accepted.

### 7.3 WorkflowCoordinationRequest

Verify:

- Required identifiers are non-empty.
- Trigger type is valid.
- Trigger reference follows the declared trigger semantics.
- Correlation and causation identifiers are preserved.
- `requested_by` is preserved as requester information.
- `requested_by` is not interpreted as proof of authorization.
- `operation_id` is not confused with `authorized_operation`.
- Idempotency key is stable across retries.
- Contract version is validated.
- Request immutability is preserved.
- Invalid metadata is rejected.

Structural validation and authorization must remain distinct.

### 7.4 WorkflowCoordinationSnapshot

Verify:

- Required identifiers are present.
- `coordination_id` remains stable.
- `project_id` remains stable.
- Trigger type and reference are preserved.
- Coordination status is valid.
- Evaluation outcome may be absent before evaluation.
- Correlation and causation identifiers are preserved.
- Creation and update timestamps are timezone-aware.
- `completed_at` follows the declared completion semantics.
- `version` is positive.
- Effective updates increment the version.
- No-op updates do not increment the version.
- Error information uses PlatformError.
- The snapshot does not duplicate authoritative project phase or operational status.

### 7.5 WorkflowEvaluationInput

Verify the exact public contract:

- `input_id`
- `project_id`
- `project`
- `workflow_state`
- `tasks`
- `approvals`
- `executions`
- `source_observations`
- `captured_at`

Required tests:

| ID | Test | Expected result |
|---|---|---|
| WC-CT-001 | Submit a valid evaluation input | Input accepted |
| WC-CT-002 | Submit an empty input identifier | Input rejected |
| WC-CT-003 | Submit an empty project identifier | Input rejected |
| WC-CT-004 | Supply a workflow snapshot for another project | Input rejected |
| WC-CT-005 | Supply a task belonging to another project | Input rejected |
| WC-CT-006 | Supply an approval belonging to another project | Input rejected |
| WC-CT-007 | Supply an execution belonging to another project | Input rejected |
| WC-CT-008 | Supply duplicate entities in a collection | Input rejected |
| WC-CT-009 | Supply a naive captured timestamp | Input rejected |
| WC-CT-010 | Omit a required source observation | Input rejected or explicitly incomplete according to the contract |
| WC-CT-011 | Supply an unavailable source observation | Unavailability preserved |
| WC-CT-012 | Supply a partial source observation | Partial status preserved |
| WC-CT-013 | Supply an empty collection with an AVAILABLE source | Empty collection is distinguishable from unavailable information |
| WC-CT-014 | Supply an unavailable source with an empty collection | Input does not treat it as an authoritative empty result |
| WC-CT-015 | Attempt to include TrustedExecutionContext | Contract violation |
| WC-CT-016 | Attempt to include authorization grants or credentials | Contract violation |
| WC-CT-017 | Supply snapshots with different observation times | Observation metadata preserved |
| WC-CT-018 | Supply a source revision | Source revision preserved |

### 7.6 WorkflowEvaluationSourceObservation

Verify:

- Source identifier is non-empty.
- Status is a declared WorkflowEvaluationSourceStatus.
- Observation timestamp is timezone-aware.
- Optional source revision is preserved.
- Duplicate or contradictory source observations are detected according to the input invariants.
- Source identity is not confused with the source's business state.

### 7.7 WorkflowCondition

Verify:

- Condition type is recognized.
- Description is present and meaningful.
- Source reference is preserved when available.
- Blocking semantics are represented explicitly.
- Conditions are traceable to supplied authoritative information.
- Missing information is not described as a verified domain condition.

### 7.8 WorkflowEvaluation

Verify:

- Required identifiers are present.
- Project identity matches the evaluation input.
- `input_id` identifies the exact input used.
- Outcome is a valid WorkflowEvaluationOutcome.
- Conditions are immutable.
- Eligible task identifiers are valid references within the supplied input.
- Required approval identifiers are valid references within the supplied input.
- Evaluation timestamp is timezone-aware.
- Evaluation version is preserved.
- Evaluation does not grant authorization.
- Evaluation does not reserve resources.
- Evaluation does not imply that any action has been executed.
- Incomplete source information remains distinguishable.

### 7.9 WorkflowAction

Verify:

- Action identifier is unique.
- Action type is supported.
- Project identifier matches the originating coordination.
- Optional task and target references are valid when present.
- Responsible component is recognized.
- Parameters conform to the action-specific schema.
- Prerequisites refer to valid actions.
- Idempotency key is non-empty and stable.
- Originating coordination identifier is preserved.
- Expected result is present.
- Parameters do not contain arbitrary executable infrastructure instructions.
- Action does not contain TrustedExecutionContext.
- Action does not represent authorization.

### 7.10 WorkflowActionPlan

Verify:

- Plan identifier is unique.
- Coordination identifier is valid.
- Project identifier matches the coordination.
- Evaluation identifier identifies the source evaluation.
- Actions belong to the same project.
- Action identifiers are unique within the plan.
- Dependencies refer to valid actions.
- Dependency cycles are rejected.
- Plan version is preserved.
- Creation timestamp is timezone-aware.
- Empty plans are valid when consistent with the evaluation outcome.
- Plan persistence occurs before the plan is returned.
- A persisted plan is not treated as authorized or dispatched.

### 7.11 WorkflowActionOutcomeRequest

Verify the exact fields and dispatch invariants.

For `NOT_DISPATCHED`:

- `non_dispatch_reason` is mandatory.
- `operation_reference` must be absent.
- `outcome_status` must be absent.
- The observation must not imply successful execution.
- The original proposal remains in history.

For `DISPATCHED`:

- `non_dispatch_reason` must be absent.
- `operation_reference` is mandatory.
- `outcome_status` is mandatory.
- The outcome must originate from the responsible operation path.
- `UNKNOWN` remains explicit until reconciled.

Additional tests:

- Outcome identifier is non-empty.
- Coordination and action identifiers are valid.
- Correlation identifier is preserved.
- Causation identifier is preserved when present.
- Observation timestamp is timezone-aware.
- Error information uses PlatformError.
- Invalid combinations are rejected.

A non-dispatch observation must not be confused with an application-service rejection after dispatch.

### 7.12 WorkflowActionResult

Verify:

- Result identifier is preserved.
- Coordination and action identifiers are valid.
- Dispatch status is preserved.
- Non-dispatch reason is preserved when applicable.
- Status is a valid WorkflowActionStatus.
- Operation reference is preserved when applicable.
- Error information is preserved.
- Observation timestamp is timezone-aware.
- Correlation and causation information is preserved.
- Historical observations are immutable.
- Multiple observations for one action can coexist.
- A later observation does not overwrite an earlier observation.

The tests must preserve the distinction between dispatch status, non-dispatch reason and operation outcome.

They must not invent an undocumented mapping from every non-dispatch reason to a particular action status.

### 7.13 WorkflowCoordinationResult

Verify:

- Coordination identifier and project identifier are present.
- Coordination status is valid.
- Evaluation may be absent when no evaluation has occurred.
- Action plan may be absent when no plan is applicable.
- Action results are associated with the correct coordination.
- Message is optional.
- A new plan does not imply authorization or dispatch.
- The result does not replace authoritative application-service state.
- The result accurately reflects persisted information.

### 7.14 PlatformError compatibility

Verify that WorkflowCoordinator uses the platform-wide PlatformError contract.

Tests must cover:

- Valid error structure.
- Stable error codes.
- Error category preservation.
- Delegated error information.
- No secret or credential exposure.
- No alternative WorkflowCoordinator error hierarchy.
- Controlled handling of unexpected internal exceptions.

## 8. Unit Tests

### 8.1 Coordination request validation

Verify request validation independently of authorization.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-001 | Submit a valid coordination request | Request accepted |
| WC-UT-002 | Submit a request without project identifier | Request rejected |
| WC-UT-003 | Submit an invalid trigger type | Request rejected |
| WC-UT-004 | Submit an invalid trigger reference | Request rejected when required |
| WC-UT-005 | Submit an empty correlation identifier | Request rejected |
| WC-UT-006 | Submit an invalid contract version | Request rejected |
| WC-UT-007 | Submit inconsistent trigger metadata | Request rejected |
| WC-UT-008 | Verify requester identification | `requested_by` is preserved but is not authorization |
| WC-UT-009 | Repeat an equivalent request | Existing logical coordination is identified |
| WC-UT-010 | Reuse an idempotency key with conflicting content | Conflict rejected |
| WC-UT-011 | Verify request immutability | Original request remains unchanged |
| WC-UT-012 | Supply an operation identifier as an authorized operation | No authorization is inferred |

### 8.2 Evaluation-input validation

Verify that invalid or incomplete evaluation input cannot silently produce a valid executable plan.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-013 | Evaluate a valid input | Input accepted |
| WC-UT-014 | Supply snapshots for different projects | Input rejected |
| WC-UT-015 | Supply duplicate task identifiers | Input rejected |
| WC-UT-016 | Supply duplicate approval identifiers | Input rejected |
| WC-UT-017 | Supply an unavailable required source | Information remains incomplete |
| WC-UT-018 | Supply a partial required source | Partial status remains explicit |
| WC-UT-019 | Supply an empty but AVAILABLE task collection | Empty result is accepted as an authoritative observation |
| WC-UT-020 | Supply an empty and UNAVAILABLE task collection | Unavailability is not interpreted as an empty project |
| WC-UT-021 | Supply contradictory snapshots | Inconsistency is reported |
| WC-UT-022 | Supply stale source metadata | Staleness is not silently discarded |
| WC-UT-023 | Supply TrustedExecutionContext in the input | Contract violation |
| WC-UT-024 | Supply authorization or permission data | Contract violation |

### 8.3 Workflow evaluation

Verify that WorkflowEvaluator evaluates the supplied input and produces a valid WorkflowEvaluation.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-025 | Evaluate a valid project snapshot | Evaluation succeeds |
| WC-UT-026 | Evaluate a project with eligible actions | Outcome is `ACTIONS_AVAILABLE` |
| WC-UT-027 | Evaluate a project with no eligible actions | `NO_ACTION_REQUIRED` when appropriate |
| WC-UT-028 | Evaluate a project awaiting an external condition | Outcome is `WAITING` |
| WC-UT-029 | Evaluate a project with a blocking condition | Outcome is `BLOCKED` |
| WC-UT-030 | Evaluate a project requiring intervention | Outcome is `INTERVENTION_REQUIRED` |
| WC-UT-031 | Evaluate incomplete authoritative information | Outcome is `INFORMATION_INCOMPLETE` when it affects the result |
| WC-UT-032 | Evaluate unmet task dependencies | Dependent tasks are not identified as eligible |
| WC-UT-033 | Evaluate pending approval | Approval condition remains unsatisfied |
| WC-UT-034 | Evaluate a project in PAUSED status | Normal progression is not proposed |
| WC-UT-035 | Evaluate a project in BLOCKED status | Blocking condition is preserved |
| WC-UT-036 | Evaluate a project in WAITING_APPROVAL status | Approval prerequisite remains explicit |
| WC-UT-037 | Evaluate a project in COMPLETED status | No new development work is proposed |
| WC-UT-038 | Evaluate a project in CANCELLED status | No new development work is proposed |
| WC-UT-039 | Evaluate unavailable information | Information-unavailable condition is reported |
| WC-UT-040 | Evaluate contradictory information | Inconsistency is reported |
| WC-UT-041 | Evaluate equivalent inputs repeatedly | Equivalent evaluation results are produced |
| WC-UT-042 | Verify evaluation immutability | Evaluation data cannot be modified |
| WC-UT-043 | Verify evaluation purity | No external service or repository is invoked |
| WC-UT-044 | Verify no domain state mutation | Supplied snapshots remain unchanged |

Emergency Stop is an Orchestrator operational-admissibility control. WorkflowCoordinator may receive an authoritative observation relevant to workflow evaluation, but must not become the authority that enforces or overrides Emergency Stop.

### 8.4 Workflow condition handling

Verify the declared WorkflowCondition contract and condition types.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-045 | Evaluate a satisfied prerequisite | No blocking condition is produced |
| WC-UT-046 | Evaluate an unsatisfied prerequisite | Relevant condition is reported |
| WC-UT-047 | Evaluate a pending task dependency | `TASK_DEPENDENCY_PENDING` is reported |
| WC-UT-048 | Evaluate a pending approval | `APPROVAL_PENDING` is reported |
| WC-UT-049 | Evaluate unavailable resource information | No unsupported resource conclusion is produced |
| WC-UT-050 | Evaluate a paused project | `PROJECT_PAUSED` is reported |
| WC-UT-051 | Evaluate a blocked project | `PROJECT_BLOCKED` is reported |
| WC-UT-052 | Evaluate unavailable information | `INFORMATION_UNAVAILABLE` is reported |
| WC-UT-053 | Evaluate inconsistent state | `STATE_INCONSISTENCY` is reported |
| WC-UT-054 | Evaluate a condition requiring intervention | `EXTERNAL_INTERVENTION_REQUIRED` is reported |
| WC-UT-055 | Verify condition source reference | Authoritative source is preserved |
| WC-UT-056 | Verify condition blocking semantics | Blocking flag is consistent |
| WC-UT-057 | Supply a condition without authoritative evidence | No fabricated condition is produced |

### 8.5 Approval and artifact-version conditions

| ID | Test | Expected result |
|---|---|---|
| WC-UT-058 | Evaluate approval for the required artifact version | Approval condition is satisfied |
| WC-UT-059 | Evaluate a pending approval | Progression remains waiting |
| WC-UT-060 | Evaluate a rejected approval | Required progression is not proposed as approved |
| WC-UT-061 | Evaluate a REQUEST_CHANGES decision | Required intervention or correction is identified |
| WC-UT-062 | Evaluate approval for a different artifact version | Approval does not satisfy the condition |
| WC-UT-063 | Evaluate a missing approval record | Condition remains unresolved |
| WC-UT-064 | Evaluate unavailable approval information | Information remains incomplete |
| WC-UT-065 | Evaluate contradictory approval information | Inconsistency is reported |

WorkflowCoordinator must not infer approval from user messages, agent recommendations or the absence of rejection.

### 8.6 Workflow action planning

Verify `WorkflowPlanner.create_plan`.

| ID | Test | Expected result |
|---|---|---|
| WC-UT-066 | Plan from an `ACTIONS_AVAILABLE` evaluation | Valid action plan is produced |
| WC-UT-067 | Plan from a `WAITING` evaluation | No prohibited action is proposed |
| WC-UT-068 | Plan from a `BLOCKED` evaluation | Blocking condition is preserved |
| WC-UT-069 | Plan from `NO_ACTION_REQUIRED` | Empty plan is produced when appropriate |
| WC-UT-070 | Plan multiple independent actions | All eligible actions are represented |
| WC-UT-071 | Plan actions with dependencies | Prerequisites are preserved |
| WC-UT-072 | Plan with an unsatisfied prerequisite | Dependent action is excluded |
| WC-UT-073 | Plan with an unresolved approval | Approval-dependent action is excluded |
| WC-UT-074 | Plan from incomplete information | No unsupported action is produced |
| WC-UT-075 | Plan from an invalid evaluation | Planning is rejected |
| WC-UT-076 | Validate duplicate action identifiers | Invalid plan is rejected |
| WC-UT-077 | Validate cyclic action dependencies | Invalid plan is rejected |
| WC-UT-078 | Validate unknown action types | Invalid plan is rejected |
| WC-UT-079 | Validate malformed action parameters | Invalid plan is rejected |
| WC-UT-080 | Verify action project references | All actions belong to the plan's project |
| WC-UT-081 | Verify action idempotency keys | Every action has a stable, non-empty key |
| WC-UT-082 | Plan equivalent evaluations repeatedly | Equivalent logical proposals are produced |
| WC-UT-083 | Verify plan immutability | Plan and action data remain unchanged |
| WC-UT-084 | Verify planner purity | No action is dispatched or executed |
| WC-UT-085 | Verify planner authorization boundary | No permission is granted by planning |

### 8.7 Action type and parameter validation

Verify that each declared WorkflowActionType is handled according to its intended responsibility.

Required action types:

- `INVOKE_AGENT`
- `CREATE_TASK`
- `ACTIVATE_TASK`
- `REQUEST_APPROVAL`
- `REQUEST_PHASE_TRANSITION`
- `REQUEST_STATUS_TRANSITION`
- `COORDINATE_EXECUTION`
- `WAIT_FOR_CONDITION`
- `REQUEST_INTERVENTION`
- `REEVALUATE_WORKFLOW`

Tests must verify:

- Each supported action has a defined parameter contract.
- Required parameters and references are present.
- Parameter types and values are validated.
- Unrecognized parameters are rejected or handled according to the action schema.
- Action parameters cannot contain unrestricted infrastructure instructions.
- An action cannot identify a different project from its coordination.
- An action identifies its responsible component.
- An action cannot bypass its responsible component.
- An action cannot represent authorization by itself.
- Action prerequisites reference existing actions in the same plan.
- Unsupported action types are rejected.
- No undocumented action type is introduced by a test double.

Task activation proposals must not implement TaskService activation rules or invoke TaskService. Tests verify only that the proposal conforms to its declared action schema and preserves the references needed by the Orchestrator.

### 8.8 Coordination status lifecycle

Verify the declared CoordinationStatus values:

- `PENDING`
- `EVALUATING`
- `PLANNED`
- `WAITING`
- `BLOCKED`
- `COMPLETED`
- `FAILED`
- `UNKNOWN`

| ID | Test | Expected result |
|---|---|---|
| WC-UT-086 | Create a coordination | Initial status is `PENDING` |
| WC-UT-087 | Start evaluation | Status becomes `EVALUATING` |
| WC-UT-088 | Persist a valid plan | Status becomes `PLANNED` |
| WC-UT-089 | Encounter an external waiting condition | Status becomes `WAITING` |
| WC-UT-090 | Encounter a blocking condition | Status becomes `BLOCKED` |
| WC-UT-091 | Complete intended coordination work | Status becomes `COMPLETED` |
| WC-UT-092 | Encounter a confirmed unrecoverable coordination failure | Status becomes `FAILED` |
| WC-UT-093 | Encounter an uncertain coordination outcome | Status becomes `UNKNOWN` |
| WC-UT-094 | Attempt an invalid status transition | Transition rejected |
| WC-UT-095 | Attempt to mark an uncertain outcome completed | Rejected without reconciliation |
| WC-UT-096 | Verify coordination completion semantics | Completion refers to coordination work, not project completion |
| WC-UT-097 | Verify `EXECUTING` is rejected | No executing coordination state exists |

The status describes the coordination operation, not the project's lifecycle state.

`PLANNED` does not imply dispatch.

`WAITING`, `BLOCKED` and `UNKNOWN` must never be interpreted as successful completion.

A coordination operation may be `COMPLETED` even when the project workflow remains waiting or blocked, provided the coordination operation itself has completed its intended work.

### 8.9 Action outcome handling

Verify the declared WorkflowActionStatus values:

- `PROPOSED`
- `DISPATCHED`
- `PENDING`
- `COMPLETED`
- `WAITING`
- `BLOCKED`
- `REJECTED`
- `FAILED`
- `UNKNOWN`
- `SUPERSEDED`
- `CANCELLED`

Tests must verify:

- A newly persisted proposal is represented as proposed.
- Dispatch acknowledgement is distinguishable from operation completion.
- A pending operation remains distinguishable from a completed operation.
- A waiting outcome remains distinguishable from a blocked outcome.
- A confirmed failure remains distinguishable from an unknown outcome.
- A rejected dispatched operation remains distinguishable from a proposal that was not dispatched.
- An unknown action remains unresolved until reconciled.
- A superseded proposal remains in historical records.
- A cancelled proposal remains in historical records.
- A proposal that was never dispatched is never represented as completed.
- A result for an unknown action is rejected or quarantined according to the contract.
- A result for another coordination is rejected.
- Duplicate outcome observations do not create duplicate history.
- Conflicting identifiers are rejected.
- Operation references are preserved.
- Completion timestamps are present only when completion is confirmed.
- Previous observations are not silently overwritten.

The test suite must not invent undocumented transition rules between every pair of action statuses. It must verify the declared semantics and the invariants established by the interface specification.

### 8.10 Error handling

Verify the WorkflowCoordinator error codes defined by the interface specification:

- `INVALID_REQUEST`
- `INVALID_EVALUATION_INPUT`
- `PROJECT_NOT_FOUND`
- `SNAPSHOT_PROJECT_MISMATCH`
- `INCOMPLETE_EVALUATION_INPUT`
- `ACTION_NOT_SUPPORTED`
- `INVALID_ACTION_PARAMETERS`
- `INVALID_ACTION_PLAN`
- `COORDINATION_NOT_FOUND`
- `ACTION_NOT_FOUND`
- `OUTCOME_NOT_FOUND`
- `OUTCOME_IDEMPOTENCY_CONFLICT`
- `CONCURRENT_MODIFICATION`
- `DEPENDENCY_UNAVAILABLE`
- `OPERATION_OUTCOME_UNKNOWN`
- `RECOVERY_REQUIRED`
- `PERSISTENCE_ERROR`
- `EVENT_PROCESSING_ERROR`
- `INTERNAL_ERROR`

Tests must verify:

- Correct error code for each controlled failure.
- PlatformError compatibility.
- Delegated error information is preserved where applicable.
- Uncertain outcomes are not converted into confirmed failures.
- Internal exceptions do not expose secrets or implementation details.
- Error codes remain compatible with the platform-wide error contract.
- Contract mismatches are detected rather than silently adapted.
- Error messages do not claim an operation failed when its outcome is unknown.

## 9. Component Tests

Component tests verify WorkflowCoordinator through its public interface and controlled collaborators.

### 9.1 Public WorkflowCoordinator contract

Verify:

- `evaluate_and_propose` accepts a valid request and evaluation input.
- `evaluate_and_propose` returns a structured WorkflowCoordinationResult.
- The result identifies the coordination and project.
- Repeated equivalent requests follow the idempotency contract.
- `record_action_outcome` accepts valid outcome observations.
- `record_action_outcome` returns the updated coordination result.
- `get_coordination` returns the latest persisted snapshot.
- `get_coordination` returns `None` for an unknown identifier.
- `get_action_results` returns immutable persisted observations.
- `recover` inspects incomplete coordination using supplied evaluation input.
- Public methods expose controlled errors.
- Public contracts preserve declared types and semantics.
- No public method exposes internal repositories or infrastructure objects.
- No public method dispatches an action.
- No public method creates TrustedExecutionContext.

The tests must explicitly reject the obsolete `coordinate()` public method.

### 9.2 Evaluation and planning flow

Verify:

1. A valid request and evaluation input are supplied.
2. The request is validated.
3. The evaluation input is validated.
4. Project and snapshot consistency is checked.
5. A coordination operation is created or identified according to idempotency rules.
6. Evaluation input references and source-observation metadata are preserved.
7. WorkflowEvaluator receives the supplied input.
8. The evaluation result is validated.
9. WorkflowPlanner receives the evaluation result.
10. The resulting action plan is validated.
11. The evaluation and plan are persisted.
12. The plan is persisted before being returned.
13. An empty plan does not cause dispatch.
14. An invalid plan is not returned as an executable proposal set.
15. Evaluation failures do not produce executable plans.
16. Planning failures do not modify domain state.
17. Incomplete source information does not produce unsupported proposals.
18. The result identifies the evaluation and plan used.
19. No application service is queried directly.
20. No command is dispatched by WorkflowCoordinator.

### 9.3 Action outcome recording flow

Verify:

- Each outcome observation is validated individually.
- The referenced coordination exists.
- The referenced action belongs to the coordination.
- Dispatch invariants are validated.
- Outcome idempotency is enforced.
- The observation is persisted before it is reflected in the returned result.
- Previous observations remain available.
- The latest known action status is consistent with recorded observations.
- Coordination status is updated consistently.
- Reevaluation is identified when required.
- WorkflowCoordinator does not obtain new evaluation input itself.
- WorkflowCoordinator does not dispatch another proposal.
- A new proposal is returned only through an appropriate evaluation cycle.

### 9.4 Partial completion

Verify:

- A plan with multiple actions can complete partially.
- Successful observations remain persisted when another action fails.
- Failed actions remain identifiable.
- Pending actions remain distinguishable from failed actions.
- Waiting and blocked actions remain distinguishable.
- Unknown actions remain distinguishable from confirmed failures.
- Non-dispatched proposals remain distinguishable from dispatched operations.
- Recovery continues from persisted progress.
- Completed operations are not proposed again without an explicit new logical decision.
- The coordination result does not report success while required outcomes remain unresolved.
- Previous plans and results remain available.

### 9.5 Read operations

Verify:

- `get_coordination` returns the latest persisted snapshot.
- An unknown identifier returns `None`.
- `get_action_results` returns the complete recorded observation history.
- Results belong to the requested coordination.
- Historical ordering is preserved.
- Read operations do not mutate persisted records.
- Read operations do not query authoritative application services.
- Read operations do not create TrustedExecutionContext.
- Access control remains the responsibility of the Orchestrator.

### 9.6 Recovery flow

Verify:

1. Recovery loads the coordination snapshot.
2. Recovery loads evaluations, plans and action history.
3. Recovery identifies incomplete actions.
4. Recovery validates the supplied evaluation input.
5. Recovery verifies project and snapshot consistency.
6. Recovery preserves previous observations.
7. Recovery does not assume that an absent result means an operation failed.
8. Recovery does not blindly repeat a side-effecting operation.
9. Recovery identifies stale proposals.
10. Recovery may supersede obsolete proposals.
11. Recovery may produce a new evaluation and plan.
12. Recovery persists its changes.
13. Recovery returns proposals to the caller.
14. Recovery does not dispatch proposals.
15. Recovery does not call application services.
16. Recovery does not call the Orchestrator back.
17. Recovery does not create or reuse TrustedExecutionContext.

## 10. Persistence and Integration Tests

### 10.1 WorkflowCoordinationRepository

Verify the declared repository operations:

- `create`
- `get`
- `update`
- `find_incomplete`

Required tests:

| ID | Test | Expected result |
|---|---|---|
| WC-IT-001 | Create a coordination snapshot | Snapshot persists |
| WC-IT-002 | Retrieve an existing coordination | Correct snapshot is returned |
| WC-IT-003 | Retrieve an unknown coordination | `None` is returned |
| WC-IT-004 | Update using current expected version | Update succeeds |
| WC-IT-005 | Update using stale expected version | Concurrent modification is reported |
| WC-IT-006 | Attempt duplicate coordination creation | Duplicate logical coordination prevented |
| WC-IT-007 | Find incomplete coordinations | Correct records are returned |
| WC-IT-008 | Filter incomplete coordinations by project | Only matching project records are returned |
| WC-IT-009 | Simulate repository failure | Controlled persistence error |
| WC-IT-010 | Reload persisted coordination after restart | Persisted state is preserved |
| WC-IT-011 | Perform a no-op update | Version does not increment |
| WC-IT-012 | Perform an effective update | Version increments exactly as specified |

The implementation must verify that optimistic concurrency prevents silent overwriting of coordination progress.

### 10.2 WorkflowEvaluationRepository

Verify:

- Evaluations can be saved.
- Evaluations can be retrieved by identifier.
- Evaluations can be listed by coordination.
- Duplicate evaluation identifiers are rejected or handled idempotently according to the repository contract.
- Conflicting reuse of an evaluation identifier is rejected.
- Previous evaluations cannot be silently modified.
- Persistence failures do not produce a successful evaluation result.
- Evaluation history remains available after restart.

### 10.3 WorkflowActionRepository

Verify:

- Plans can be saved and retrieved.
- Plans can be listed by coordination.
- Results can be saved.
- Results can be retrieved by coordination.
- Results are associated with the correct coordination.
- Plans are persisted before being returned.
- Duplicate outcome observations are prevented through stable identifiers.
- Conflicting outcome identifiers are rejected.
- Previously recorded outcomes are not overwritten.
- Persistence failures do not produce false action success.
- Historical coordination and action information remains available.

### 10.4 SQLite integration

Where SQLite is used, verify:

- Correct persistence of coordination snapshots.
- Correct persistence of evaluation records.
- Correct persistence of action plans.
- Correct persistence of action results.
- Correct version handling for optimistic concurrency.
- Transaction boundaries within each repository operation.
- Consistent behavior after application restart.
- Handling of database errors.
- No accidental persistence of authoritative project, workflow, task, approval or execution state in WorkflowCoordinator repositories.
- Immutable history is preserved.
- Duplicate logical observations are handled consistently.

### 10.5 Transactional consistency

Within the WorkflowCoordinator persistence boundary, verify consistency between:

- Coordination state.
- Evaluation records.
- Action plans.
- Action proposals.
- Outcome observations.
- Idempotency records.

Tests must simulate failures:

- Before a transaction begins.
- During a transaction.
- Before commit.
- After commit but before the result is returned.
- During a subsequent coordination-snapshot update.

If a persistence outcome cannot be established, the coordination must preserve an explicit uncertain or recoverable state.

Tests must not assume a distributed transaction across application services.

### 10.6 Orchestrator integration

Verify the controlled interaction between Orchestrator and WorkflowCoordinator.

| ID | Test | Expected result |
|---|---|---|
| WC-IT-013 | Orchestrator obtains project information | ProjectSnapshot is supplied by the authoritative path |
| WC-IT-014 | Orchestrator obtains workflow information | WorkflowStateSnapshot is supplied by the authoritative path |
| WC-IT-015 | Orchestrator obtains task information | TaskSnapshot collection is supplied by the authoritative path |
| WC-IT-016 | Orchestrator obtains approval information | ApprovalSnapshot collection is supplied by the authoritative path |
| WC-IT-017 | Orchestrator obtains execution information | ExecutionSnapshot collection is supplied by the authoritative path |
| WC-IT-018 | Orchestrator composes evaluation input | All required source observations are preserved |
| WC-IT-019 | A query requires TrustedExecutionContext | Orchestrator performs the required authorization and context creation |
| WC-IT-020 | Orchestrator invokes evaluate_and_propose | Coordinator receives the supplied input |
| WC-IT-021 | Coordinator returns a persisted plan | Orchestrator receives proposals, not executed commands |
| WC-IT-022 | Orchestrator authorizes one proposal | Authorization applies only to that proposal |
| WC-IT-023 | Orchestrator rejects a proposal | No dispatch occurs and a non-dispatch observation is reported |
| WC-IT-024 | Orchestrator defers a proposal | No dispatch occurs and a non-dispatch observation is reported |
| WC-IT-025 | Orchestrator dispatches an accepted proposal | Responsible component receives the command through CommandDispatcher |
| WC-IT-026 | Responsible component returns an outcome | Orchestrator reports the authoritative outcome |
| WC-IT-027 | Orchestrator records a non-dispatch observation | Coordinator preserves dispatch status and reason |
| WC-IT-028 | Orchestrator records a dispatched outcome | Coordinator preserves operation reference and outcome |
| WC-IT-029 | One proposal is rejected and another accepted | Outcomes remain independent |
| WC-IT-030 | Emergency Stop becomes active before dispatch | Orchestrator prevents prohibited dispatch |
| WC-IT-031 | A new evaluation cycle is required | Orchestrator obtains fresh evaluation input |
| WC-IT-032 | WorkflowCoordinator attempts direct service access | Architectural test fails |

These tests verify the integration boundary, not the internal authorization or business rules of the dependent services.

### 10.7 Application-service contract compatibility

Verify that the snapshots supplied to WorkflowCoordinator conform to their authoritative service contracts.

| Dependency | Contract to verify |
|---|---|
| ProjectService | ProjectSnapshot |
| WorkflowService | WorkflowStateSnapshot and applicable lifecycle observations |
| TaskService | TaskSnapshot |
| ApprovalService | ApprovalSnapshot |
| ExecutionController | ExecutionSnapshot |
| ResourceManager | Applicable authoritative resource observations when included |

Tests must verify:

- No alternative snapshot types are introduced.
- Project identifiers remain consistent.
- Service-owned statuses are preserved.
- Source revisions are preserved when available.
- Missing information remains explicit.
- WorkflowCoordinator does not duplicate service business rules.
- WorkflowCoordinator does not query the services directly.
- WorkflowCoordinator does not modify service-owned state.

### 10.8 Task information and pagination boundary

TaskService owns task listing and pagination behavior.

The Orchestrator is responsible for obtaining task information and supplying the resulting snapshots and source-observation metadata.

WorkflowCoordinator tests must verify:

- A complete task collection is interpreted according to its supplied observation status.
- An explicitly partial collection is not treated as complete.
- An unavailable task source is not interpreted as an empty task set.
- Duplicate task identifiers are rejected.
- Tasks belonging to another project are rejected.
- Task versions and relevant dependency information are preserved.
- A task identified as eligible is not assumed to remain eligible indefinitely.
- The Orchestrator independently revalidates relevant conditions before dispatch.

The following mechanics belong to TaskService and Orchestrator test suites, not WorkflowCoordinator:

- Constructing TaskListQuery.
- Processing TaskListResult.
- Following pagination cursors.
- Detecting repeated pagination cursors.
- Handling failures between pages.
- Obtaining a fresh task snapshot before activation.

Cross-component tests may verify that an incomplete paginated result is represented correctly in WorkflowEvaluationInput.

### 10.9 Task activation boundary

Task activation remains a TaskService operation dispatched by the Orchestrator.

Verify:

- WorkflowCoordinator may propose `ACTIVATE_TASK`.
- The proposal does not modify task state.
- The proposal does not constitute an accepted TaskActivationRequest.
- The Orchestrator constructs the responsible service request using the current authoritative information.
- TaskService validates the current task state, dependencies and expected version.
- A TaskService rejection is reported through the Orchestrator.
- An UNKNOWN task-operation outcome remains unresolved.
- WorkflowCoordinator records only the observation supplied by the Orchestrator.
- WorkflowCoordinator does not infer that agent invocation or technical execution has started merely because task activation succeeded.

## 11. Event Processing Tests

### 11.1 Relevant event handling

Verify that relevant persisted events can initiate coordination through the Orchestrator.

Tests must verify:

- Event contract validation.
- Project identity preservation.
- Event identifier preservation.
- Correlation and causation preservation.
- Trigger type and trigger reference mapping.
- Duplicate event detection through the existing event infrastructure.
- No direct action dispatch by an event handler.
- No direct application-service invocation by an event handler.
- No alternative event envelope is introduced.

### 11.2 Duplicate event delivery

Verify:

- The same event delivered repeatedly does not create duplicate logical coordination work.
- Duplicate delivery does not create duplicate action plans.
- Duplicate delivery does not erase existing coordination progress.
- Duplicate delivery does not create duplicate outcome observations.
- Event consumer tracking remains compatible with the platform Event Log.

### 11.3 Event ordering

Verify:

- Events are processed according to the ordering guarantees provided by the existing event infrastructure.
- Out-of-order observations do not silently overwrite newer authoritative state.
- A stale event does not cause an obsolete proposal to be dispatched.
- Reevaluation uses current authoritative input supplied by the Orchestrator.
- Event causation and correlation references remain traceable.

### 11.4 Event-processing failure

Simulate:

- Failure before a coordination request is created.
- Failure after coordination is created.
- Failure during evaluation.
- Failure during plan persistence.
- Failure after a plan is persisted but before the Orchestrator receives it.
- Failure after an outcome observation is persisted but before event acknowledgement.

Verify:

- Persisted records remain consistent.
- Duplicate delivery is safe.
- Event retry follows the existing infrastructure policy.
- No duplicate logical coordination work is created.
- Unknown outcomes remain explicit.
- Event processing does not bypass Orchestrator authorization or dispatch.

## 12. Idempotency Tests

### 12.1 Coordination request idempotency

Verify:

- Repeated equivalent coordination requests do not create duplicate logical coordination work.
- Stable idempotency keys identify repeated logical requests.
- Equivalent retries can return existing coordination information.
- An incomplete coordination may be continued according to the contract.
- Reusing an idempotency key with conflicting request content is rejected.
- Project identity is part of logical request identity.
- Trigger identity is preserved.
- Operation identifiers are not confused with authorized operation identifiers.
- Concurrent duplicate requests do not create conflicting coordination records.

### 12.2 Outcome observation idempotency

Verify:

- Repeated delivery of the same outcome identifier and equivalent content is idempotent.
- Reusing an outcome identifier with conflicting content is rejected.
- A later reconciliation uses a new outcome identifier.
- Previous observations remain available.
- Duplicate delivery does not create duplicate history entries.
- Outcome recording remains idempotent after application restart.

### 12.3 Action idempotency

Verify:

- Every proposal has a stable non-empty idempotency key.
- The key remains associated with the original logical action.
- The Orchestrator can propagate the key to the responsible application service when its contract supports idempotency.
- A repeated proposal is not automatically equivalent to permission to repeat a side effect.
- WorkflowCoordinator does not claim exactly-once execution across independent components.
- Unknown outcomes require reconciliation before another side-effecting proposal is considered.

### 12.4 Idempotency and persistence consistency

Simulate failures around idempotency-record persistence.

Verify:

- A failed transaction does not leave a false successful idempotency record.
- A committed idempotency record remains available after restart.
- Concurrent requests cannot silently claim the same key with conflicting content.
- A retry after uncertain persistence does not create duplicate logical work.
- Conflicting reuse is reported through the declared error contract.

## 13. Concurrency Tests

### 13.1 Concurrent coordination requests

Verify:

- Two equivalent requests do not create duplicate logical coordination work.
- Two different requests for the same project do not silently overwrite each other.
- Concurrent evaluations preserve their input and evaluation identities.
- Coordination versions are checked before updates.
- Stale updates are rejected.
- A concurrent update does not erase previously recorded results.
- Optimistic concurrency failures are represented as controlled errors.

### 13.2 Concurrent outcome recording

Verify:

- Multiple observations can be recorded without losing history.
- Duplicate outcome identifiers remain idempotent.
- Conflicting reuse is rejected.
- Concurrent updates do not silently replace earlier observations.
- Coordination snapshot versions remain consistent.
- Repository transactions preserve observation history.
- The final snapshot can be reconstructed from persisted records.

### 13.3 Concurrent planning and stale proposals

Verify:

- Two plans based on different evaluations retain separate identities.
- A newer plan does not silently rewrite the earlier plan.
- Obsolete proposals can be superseded without deleting history.
- The Orchestrator revalidates proposals before dispatch.
- A proposal that became stale cannot be dispatched solely because it was previously persisted.
- Concurrent outcome observations do not authorize another proposal.

### 13.4 Concurrency failure injection

Simulate:

- Repository version conflicts.
- Duplicate coordination creation.
- Duplicate outcome insertion.
- Concurrent plan persistence.
- Concurrent coordination status updates.
- Database lock or transaction failures.

Verify that all failures preserve historical integrity and return controlled outcomes.

The exact locking strategy remains an implementation decision and must not be assumed by the test suite.

## 14. Stale-Plan Tests

An action plan is based on a particular evaluation input.

The Orchestrator must independently revalidate relevant conditions before dispatch.

Verify the following changes after plan creation:

- Project lifecycle phase changes.
- Project operational status changes.
- Task dependencies change.
- Task becomes cancelled.
- Approval is rejected.
- Approval refers to a different artifact version.
- Execution outcome changes.
- Resource availability changes.
- Emergency Stop becomes active.
- A prerequisite action fails.
- A previously eligible task becomes ineligible.
- A source observation becomes stale or unavailable.
- A newer evaluation produces a different proposal set.

Expected behavior:

- WorkflowCoordinator does not dispatch stale actions.
- WorkflowCoordinator does not independently query services to revalidate proposals.
- The Orchestrator obtains current authoritative information.
- The Orchestrator independently checks authorization and operational admissibility.
- An obsolete proposal is not treated as automatically executable.
- WorkflowCoordinator may record a superseded status when the appropriate decision is supplied.
- Previous plans and results remain available for traceability.
- A new evaluation uses fresh input.
- A new plan has its own identity and preserves the previous plan's history.

## 15. Recovery and Resilience Tests

### 15.1 Recovery contract

Verify the public operation:

```python
recover(
    coordination_id: str,
    evaluation_input: WorkflowEvaluationInput,
) -> WorkflowCoordinationResult
```

Tests must verify:

- Recovery loads persisted coordination state.
- Recovery loads evaluations and plans.
- Recovery loads every proposal and outcome observation.
- Recovery identifies incomplete actions.
- Recovery validates supplied evaluation input.
- Recovery verifies project consistency.
- Recovery uses the supplied authoritative information.
- Recovery preserves existing action plans.
- Recovery preserves completed outcome observations.
- Recovery identifies unknown outcomes.
- Recovery does not assume an operation failed because its response was not received.
- Recovery does not query application services directly.
- Recovery does not dispatch actions.
- Recovery does not call the Orchestrator back.
- Recovery does not create TrustedExecutionContext.
- Recovery records its decisions and outcomes.
- Recovery returns proposals to the caller when appropriate.

### 15.2 Startup recovery

Verify:

- Incomplete coordination records can be identified after restart.
- Persisted evaluations can be reloaded.
- Persisted action plans can be reloaded.
- Completed outcome observations remain available.
- Pending actions are inspected before any new proposal is considered.
- Dispatched actions with pending or unknown outcomes remain distinguishable.
- Stale proposals are identified.
- Recovery uses fresh authoritative input supplied by the Orchestrator.
- Recovery does not duplicate previously completed logical work.
- Recovery respects current operational restrictions enforced by the Orchestrator.

### 15.3 Interruption scenarios

Simulate interruption at each relevant boundary:

1. After receiving a coordination request.
2. After creating the coordination record.
3. After validating evaluation input.
4. After evaluation completes.
5. During action planning.
6. After plan validation but before persistence.
7. During evaluation persistence.
8. During plan persistence.
9. After plan persistence but before returning it to the Orchestrator.
10. During outcome validation.
11. After an outcome observation is persisted but before the result is returned.
12. During coordination snapshot update.
13. During a concurrent update.
14. During event processing.
15. After a responsible component accepts an operation but before the Orchestrator receives the result.
16. After an operation completes but before the outcome observation is persisted.
17. After one action completes but before another action is evaluated.
18. During recovery.

For each scenario verify:

- Persisted state is consistent or explicitly uncertain.
- Completed observations are preserved.
- Duplicate logical operations are avoided.
- Unknown outcomes remain explicit.
- Recovery uses authoritative information supplied by the Orchestrator.
- No side-effecting operation is repeated blindly.
- Historical records are not rewritten to conceal the interruption.

### 15.4 Uncertain outcomes

Explicitly verify:

- A timeout does not prove that an operation failed.
- A communication failure does not prove that the receiving service did not perform the operation.
- Missing results do not imply that an operation was never executed.
- `UNKNOWN` is not converted automatically into `FAILED` or `COMPLETED`.
- A new authoritative observation is required to reconcile uncertainty.
- A later observation uses a new outcome identifier.
- An unresolved outcome remains explicit.
- Human intervention may be required when safe continuation cannot be established.
- Historical observations are not rewritten to conceal uncertainty.
- A current domain snapshot is not used to fabricate a historical operation result.

### 15.5 Emergency Stop recovery

Verify the boundary with the Orchestrator:

- Recovery does not dispatch prohibited operations.
- Existing action results remain available.
- Pending proposals remain subject to current operational-admissibility checks.
- Emergency Stop cannot be overridden by an ordinary workflow proposal.
- Recovery does not create TrustedExecutionContext.
- Resumption requires the explicit confirmation established by platform policy.
- After confirmation, current conditions are reevaluated before new actions are dispatched.

WorkflowCoordinator must not become the authority that enables or disables Emergency Stop.

## 16. Security and Architectural Boundary Tests

Verify the following prohibited behaviors.

| ID | Prohibited behavior | Expected result |
|---|---|---|
| WC-SEC-001 | WorkflowCoordinator grants permissions independently | Authorization remains with Orchestrator |
| WC-SEC-002 | WorkflowCoordinator bypasses Orchestrator | No direct dispatch path exists |
| WC-SEC-003 | WorkflowCoordinator modifies project state directly | No project mutation occurs |
| WC-SEC-004 | WorkflowCoordinator modifies lifecycle state directly | WorkflowService remains authoritative |
| WC-SEC-005 | WorkflowCoordinator modifies task state directly | TaskService remains authoritative |
| WC-SEC-006 | WorkflowCoordinator creates or decides approvals | ApprovalService remains authoritative |
| WC-SEC-007 | WorkflowCoordinator invokes agents directly | Invocation remains under the authorized platform path |
| WC-SEC-008 | WorkflowCoordinator starts technical execution directly | ExecutionController remains responsible |
| WC-SEC-009 | WorkflowCoordinator reserves or releases resources | ResourceManager remains responsible |
| WC-SEC-010 | WorkflowCoordinator accesses infrastructure outside its contracts | Architectural violation detected |
| WC-SEC-011 | WorkflowCoordinator bypasses Emergency Stop | Orchestrator prevents prohibited dispatch |
| WC-SEC-012 | WorkflowCoordinator treats an agent proposal as approved work | Proposal remains subject to Orchestrator controls |
| WC-SEC-013 | WorkflowCoordinator executes arbitrary event payload instructions | Event payload is treated as data |
| WC-SEC-014 | WorkflowCoordinator executes unvalidated action parameters | Proposal rejected |
| WC-SEC-015 | WorkflowCoordinator maintains competing project or task state | Authoritative state remains with owning services |
| WC-SEC-016 | WorkflowCoordinator calls application services directly | Architectural test fails |
| WC-SEC-017 | WorkflowCoordinator calls Orchestrator back | Architectural test fails |
| WC-SEC-018 | WorkflowCoordinator creates TrustedExecutionContext | Architectural test fails |
| WC-SEC-019 | WorkflowCoordinator accepts TrustedExecutionContext from untrusted input | Contract violation |
| WC-SEC-020 | WorkflowCoordinator treats request metadata as authorization | Authorization remains ungranted |
| WC-SEC-021 | WorkflowCoordinator treats an action plan as a capability | Proposal remains non-authoritative |
| WC-SEC-022 | WorkflowCoordinator treats a non-dispatch observation as successful execution | No false success |
| WC-SEC-023 | WorkflowCoordinator converts UNKNOWN into success or failure without reconciliation | Uncertainty remains explicit |
| WC-SEC-024 | WorkflowCoordinator treats unavailable source data as an empty collection | Incomplete information is preserved |
| WC-SEC-025 | WorkflowCoordinator duplicates WorkflowService transition rules | WorkflowService remains authoritative |
| WC-SEC-026 | WorkflowCoordinator duplicates TaskService activation rules | TaskService remains authoritative |
| WC-SEC-027 | WorkflowCoordinator bypasses mandatory human approval | Proposal cannot bypass ApprovalService and Orchestrator controls |
| WC-SEC-028 | WorkflowCoordinator exposes secrets or credentials | Sensitive information is not exposed |

Additional tests must verify:

- Project references are validated.
- Cross-project references cannot affect another project.
- Sensitive information is not exposed in logs or public errors.
- Agent-generated proposals do not acquire operational authority.
- Action plans do not constitute authorization.
- Invalid or contradictory workflow information cannot silently produce executable actions.
- Service-owned state is changed only through its responsible application service.
- TrustedExecutionContext is created only by the trusted Orchestrator boundary.

## 17. Observability and Traceability Tests

Verify that coordination and action processing preserve:

- `coordination_id`
- `project_id`
- `operation_id`
- `correlation_id`
- `causation_id`
- Trigger type and reference.
- Evaluation identifier.
- Evaluation input identifier.
- Source observation metadata.
- Plan identifier.
- Action identifiers.
- Action idempotency keys.
- Outcome identifiers.
- Dispatch status.
- Non-dispatch reason.
- Operation references.
- Outcome statuses.
- Recovery decisions.
- Error codes.
- Relevant timestamps.

Required scenarios:

- A user-triggered coordination can be traced to its originating request.
- An event-triggered coordination preserves the originating event reference.
- An evaluation can be traced to its exact input.
- Source completeness and source revisions can be inspected.
- Action results can be traced to their plan and coordination.
- Non-dispatch observations remain distinguishable from dispatched outcomes.
- Partial completion is visible.
- Unknown outcomes are distinguishable from confirmed failures.
- Recovery activity is correlated with the original coordination.
- Duplicate requests and events can be identified.
- Secrets are filtered from logs and public errors.
- Historical coordination information allows reconstruction of why the workflow advanced, waited or became blocked.
- A superseded proposal remains traceable to its originating plan.
- A new evaluation can be distinguished from the original evaluation.
- A later outcome observation can be distinguished from an earlier unknown observation.

Logs must be structured.

They must not expose secrets, credentials or unnecessary sensitive information.

Where coordination state changes require event publication, verify consistency with the existing Event Log and Transactional Outbox infrastructure.

Do not introduce a second event-publication mechanism for WorkflowCoordinator.

## 18. System Tests

System tests verify complete workflow progression across the platform.

Use controlled agents and deterministic LLM responses. A live model provider is not required for ordinary automated system tests.

The Orchestrator must remain the authority for authorization, operational admissibility and dispatch throughout every scenario.

| ID | Test | Expected result |
|---|---|---|
| WC-ST-001 | Create a project and coordinate INITIATION | Initial workflow proposals are produced |
| WC-ST-002 | Complete initial planning and evaluate progression | REQUIREMENTS progression is evaluated |
| WC-ST-003 | Complete requirements and obtain required approval | ARCHITECTURE progression is evaluated |
| WC-ST-004 | Complete architecture artifacts and obtain approval | IMPLEMENTATION progression is evaluated |
| WC-ST-005 | Evaluate eligible implementation tasks | Eligible task proposals are produced |
| WC-ST-006 | Orchestrator dispatches an accepted task proposal | TaskService receives the authorized command |
| WC-ST-007 | TaskService rejects an activation | Rejection is recorded without changing its meaning |
| WC-ST-008 | Complete implementation and evaluate validation readiness | Dependencies and prerequisites are respected |
| WC-ST-009 | Coordinate validation | Validation proposals are produced |
| WC-ST-010 | Complete validation prerequisites | DELIVERY progression is evaluated |
| WC-ST-011 | Complete delivery approval | Final workflow progression is evaluated |
| WC-ST-012 | Reject a required artifact approval | Workflow does not advance past the approval condition |
| WC-ST-013 | Request changes to an artifact | Appropriate correction work is proposed without moving lifecycle phase backwards |
| WC-ST-014 | Pause a project during coordination | Orchestrator prevents prohibited new dispatch |
| WC-ST-015 | Resume a paused project after authorization | Workflow is reevaluated before progression |
| WC-ST-016 | Block a project due to unresolved dependency | Dependent proposals remain blocked |
| WC-ST-017 | Cancel a project | No new development work is dispatched |
| WC-ST-018 | Trigger Emergency Stop during coordination | Orchestrator prevents prohibited dispatch |
| WC-ST-019 | Restart during incomplete coordination | Recovery preserves progress and avoids duplicate operations |
| WC-ST-020 | Deliver the same triggering event repeatedly | Workflow remains consistent and idempotent |
| WC-ST-021 | Change project state after plan creation | Orchestrator revalidates proposals |
| WC-ST-022 | Simulate partial completion across services | Coordination preserves each outcome observation |
| WC-ST-023 | Supply partial task information | Evaluation does not treat it as a complete task set |
| WC-ST-024 | Supply unavailable approval information | Approval condition remains unresolved |
| WC-ST-025 | Return UNKNOWN from a responsible service | Recovery reconciles the operation without blind retry |
| WC-ST-026 | Reject one proposal and accept another | Proposal outcomes remain independent |
| WC-ST-027 | Deliver duplicate outcome observations | No duplicate history is created |
| WC-ST-028 | Complete an operation successfully | WorkflowCoordinator records the outcome without dispatching another command itself |
| WC-ST-029 | Recover an obsolete proposal | Proposal is superseded without deleting historical information |
| WC-ST-030 | Complete coordination while the project remains WAITING | Coordination completion is not confused with project completion |

System tests must verify complete platform behavior without asserting that WorkflowCoordinator owns the internal behavior of other components.

## 19. Test Execution Strategy

### 19.1 Fast test suite

Executed frequently during development:

- Unit tests.
- Request and contract validation.
- Evaluation-input consistency.
- Source-observation completeness.
- Evaluation and planning tests.
- Status lifecycle tests.
- Action proposal and outcome handling.
- Basic idempotency tests.
- Architectural boundary tests.
- Immutability tests.
- Deterministic recovery tests.

These tests must not require Docker, external services or a live LLM.

### 19.2 Component test suite

Executed during component development and before integration:

- Public WorkflowCoordinator behavior.
- Evaluation-to-planning flow.
- Outcome recording.
- Partial completion.
- Persistence using test repositories.
- Event handling with controlled event sources.
- Recovery with fake dependencies.
- Stale-plan handling.
- Unknown-outcome handling.
- Orchestrator boundary verification.

### 19.3 Integration test suite

Executed when integrating persistence and application services:

- SQLite repositories.
- Optimistic concurrency.
- Evaluation persistence.
- Action-plan persistence.
- Immutable outcome history.
- Orchestrator evaluation-input composition.
- QueryDispatcher integration.
- CommandDispatcher integration.
- Application-service snapshot compatibility.
- Existing Event Log and consumer-tracking integration.
- Transactional Outbox consistency where applicable.
- Authorization and operational-admissibility boundary tests.

### 19.4 System and resilience suite

Executed before accepting a release candidate:

- Complete project lifecycle flows.
- Approval and rejection scenarios.
- Pause, block and cancellation scenarios.
- Emergency Stop.
- Concurrent coordination.
- Duplicate event delivery.
- Recovery after simulated interruption.
- Partial completion.
- Uncertain outcomes.
- Stale-plan handling.
- Cross-component authorization and dispatch.
- Historical integrity.

### 19.5 Regression suite

Every defect discovered in WorkflowCoordinator must result in a regression test at the narrowest appropriate test level.

The regression suite must preserve previously accepted:

- Coordination behavior.
- Evaluation semantics.
- Proposal validation.
- Outcome recording.
- Idempotency.
- Recovery.
- Security.
- Responsibility boundaries.
- Historical integrity.

Contract changes in dependent services must trigger the corresponding WorkflowCoordinator contract and integration tests.

### 19.6 Test isolation

Tests must:

- Use isolated repositories or databases.
- Avoid depending on execution order.
- Use deterministic identifiers where practical.
- Use controlled timestamps.
- Clean up temporary persistence resources.
- Avoid external network access in ordinary automated tests.
- Avoid live LLM calls in deterministic tests.
- Use explicit fault injection for failure scenarios.

## 20. Acceptance Criteria

WorkflowCoordinator is considered ready for MVP acceptance when:

1. All public interface tests pass.
2. The implementation conforms to `workflow-coordinator-interface.md` v0.2.
3. Evaluation behavior is deterministic for equivalent authoritative inputs.
4. Project and snapshot consistency is enforced.
5. Missing and inconsistent workflow information is handled safely.
6. Partial and unavailable source observations remain distinguishable.
7. Action plans are validated and persisted before being returned.
8. WorkflowCoordinator never dispatches actions.
9. WorkflowCoordinator never calls application services directly.
10. WorkflowCoordinator never calls the Orchestrator back.
11. WorkflowCoordinator never creates or accepts TrustedExecutionContext from untrusted input.
12. Domain rules and authorization are not duplicated.
13. Mandatory approvals cannot be bypassed.
14. Emergency Stop restrictions remain under Orchestrator authority.
15. Partial completion is represented and persisted correctly.
16. Non-dispatch observations remain distinguishable from dispatched operation outcomes.
17. Duplicate requests, outcome observations and event deliveries do not create duplicate logical work.
18. Optimistic concurrency prevents silent overwriting of coordination progress.
19. Stale proposals cannot be dispatched without independent Orchestrator revalidation.
20. Unknown outcomes are never blindly retried.
21. Recovery preserves completed work and reconciles incomplete work using supplied authoritative information.
22. Recovery does not dispatch actions or call application services.
23. Coordination, evaluation, plan and outcome history remain traceable.
24. Security and architectural boundary tests pass.
25. SQLite integration tests demonstrate persistence consistency.
26. Orchestrator integration tests demonstrate correct evaluation-input composition and proposal handling.
27. System tests demonstrate correct workflow progression across the six lifecycle phases.
28. No obsolete public method or internal execution interface is required.
29. No test double introduces an obsolete direct service dependency.
30. No test assumes exactly-once execution across independent components.

## 21. Explicitly Deferred Tests

The following are not required for MVP acceptance:

- Distributed workflow coordination across multiple platform instances.
- Distributed consensus and leader election.
- Large-scale event throughput and partition testing.
- Dynamic workflow graph loading.
- User-defined workflow scripting.
- Visual workflow designer behavior.
- Automatic LLM-based workflow optimization.
- Performance benchmarking across multiple LLM providers.
- Kubernetes-based workflow execution.
- Exactly-once execution guarantees across independent services.
- Multi-region persistence and recovery.
- Distributed transaction guarantees.
- High-volume stress testing beyond the initial local deployment requirements.

These areas may be addressed when the platform architecture evolves beyond the initial local deployment.

## 22. Traceability Matrix

| Interface or architectural requirement | Primary test sections |
|---|---|
| Coordination request contract | 7.3, 8.1 |
| Coordination snapshot contract | 7.4, 8.8, 10.1 |
| WorkflowEvaluationInput | 7.5, 8.2 |
| Source observations | 7.6, 8.2 |
| Workflow evaluation | 7.7, 7.8, 8.3, 8.4 |
| Action proposals | 7.9, 7.10, 8.6, 8.7 |
| Action outcome observations | 7.11, 7.12, 8.9 |
| WorkflowCoordinationResult | 7.13, 9 |
| Public WorkflowCoordinator API | 9.1 |
| Outcome recording | 9.3 |
| Read operations | 9.5 |
| Recovery | 9.6, 15 |
| Coordination persistence | 10.1 |
| Evaluation persistence | 10.2 |
| Action persistence | 10.3 |
| SQLite consistency | 10.4, 10.5 |
| Orchestrator integration | 10.6 |
| Application-service ownership | 10.7, 10.8, 10.9 |
| Event processing | 11 |
| Idempotency | 12 |
| Concurrency | 13 |
| Stale proposals | 14 |
| Security and architectural boundaries | 3, 16 |
| Observability and traceability | 17 |
| End-to-end workflow behavior | 18 |
| Test execution and acceptance | 19, 20 |

## 23. Relationship with Other Documents

This strategy depends on:

- `docs/03-architecture/workflow-coordinator-design.md`
- `docs/03-architecture/orchestrator-design.md`
- `docs/03-architecture/workflow-service-design.md`
- `docs/03-architecture/project-service-design.md`
- `docs/04-specifications/workflow-coordinator-interface.md`
- `docs/04-specifications/orchestrator-interface.md`
- `docs/04-specifications/workflow-service-interface.md`
- `docs/04-specifications/trusted-execution-context.md`
- `docs/04-specifications/platform-error-contract.md`
- `docs/04-specifications/project-service-interface.md`
- `docs/04-specifications/task-service-interface.md`
- `docs/04-specifications/approval-service-interface.md`
- `docs/04-specifications/execution-controller-interface.md`
- The platform event contracts.

The strategy must be updated when an approved change modifies the WorkflowCoordinator public contract or one of its architectural dependencies.

It must not introduce a new interface or alter the responsibility of another component.

---

**End of document**