# ExecutionController — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/execution-controller-test-strategy.md`  
**Version:** 0.2  
**Date:** 2026-12-21  
**Status:** Approved

---

## 1. Purpose

This document defines the test strategy for the `ExecutionController` component.

The objective is to verify that ExecutionController:

- Admits valid execution requests and rejects invalid ones.
- Schedules eligible executions according to platform constraints.
- Coordinates resource reservations and workspace preparation through their approved contracts.
- Manages execution lifecycle transitions consistently.
- Starts and monitors technical operations through the execution adapter.
- Handles cancellation and timeouts safely.
- Obtains and validates trusted termination evidence.
- Releases resources and finalizes workspace use only under the required conditions.
- Preserves execution history and results.
- Recovers interrupted executions without unsafe re-execution.
- Enforces concurrency, resource and workspace constraints.
- Preserves the responsibility boundaries established by the platform architecture.

The strategy covers normal operation, failure handling, uncertain outcomes, persistence, concurrency, recovery, security and integration contracts.

This version aligns the tests with:

- `docs/04-specifications/execution-controller-interface.md` v0.2
- `docs/04-specifications/resource-manager-interface.md` v0.1
- `docs/04-specifications/workspace-manager-interface.md` v0.1

## 2. Scope

### 2.1 In scope

- ExecutionController public API.
- Execution admission validation.
- Execution scheduling and prioritization.
- Execution lifecycle and state transitions.
- Execution adapter contract.
- ResourceManager coordination.
- WorkspaceManager coordination.
- Workspace access descriptor handling.
- Termination evidence handling.
- Monitoring and timeout handling.
- Cancellation.
- Persistence and execution history.
- Recovery and reconciliation.
- Retry preconditions.
- Security and architectural boundaries.
- Docker adapter integration.
- Partial failures across execution preparation and finalization.

### 2.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Workflow progression and task dependency decisions.
- Agent invocation lifecycle.
- Tool authorization and tool execution.
- Resource budget calculations internal to ResourceManager.
- Workspace creation, storage and isolation internals.
- Docker engine internals.
- Application business rules executed by generated software.

ExecutionController tests may verify integration contracts with these components, but must not duplicate their internal test suites.

## 3. Testing Principles

1. Prefer deterministic automated tests using fakes, stubs and controlled fault injection.
2. Test public interfaces independently of implementation details.
3. Verify both successful operations and prohibited behavior.
4. Treat uncertain outcomes as first-class test scenarios.
5. Verify lifecycle transitions and persisted state explicitly.
6. Test resource and workspace coordination through their approved contracts.
7. Test concurrency and recovery, not just sequential execution.
8. Avoid relying on wall-clock timing when a controllable clock can be used.
9. Never use production credentials, production data or uncontrolled external services.
10. Keep component tests separate from integration tests of Docker and other infrastructure.
11. Do not require a live LLM provider for ExecutionController tests.
12. Verify that failures do not produce false success, unsafe resource release or duplicate execution.
13. Never treat a request being accepted as proof that its operation completed.
14. Never treat `TIMED_OUT` or `UNKNOWN` as proof of process termination.
15. Never manufacture trusted evidence from an execution status or a caller-provided string.
16. Verify that each dependency remains authoritative for its own lifecycle and accounting decisions.
17. Do not assume a global transaction or automatic rollback across ExecutionController, ResourceManager and WorkspaceManager.
18. Use the exact request and result contracts defined by the approved dependency specifications.

## 4. Test Levels

| Level | Purpose |
|---|---|
| Unit | Verify individual services, validators and lifecycle rules |
| Component | Verify ExecutionController behavior through its public interface and controlled dependencies |
| Contract | Verify compatibility with adapters and dependency ports |
| Integration | Verify persistence, ResourceManager, WorkspaceManager and Docker integration |
| System | Verify execution flows across platform components |
| Concurrency | Verify scheduling, state updates and resource coordination under concurrent operations |
| Security | Verify isolation, command constraints and responsibility boundaries |
| Recovery | Verify reconciliation after interruptions and uncertain outcomes |

## 5. Test Fixtures and Test Doubles

### 5.1 Canonical execution fixtures

Use a small deterministic set of execution requests.

| Fixture | Description |
|---|---|
| EXEC-001 | Valid COMMAND execution |
| EXEC-002 | Valid BUILD execution |
| EXEC-003 | Valid TEST execution |
| EXEC-004 | Valid SCRIPT execution |
| EXEC-005 | Execution with invalid timeout |
| EXEC-006 | Execution with invalid resource requirements |
| EXEC-007 | Execution referencing an unknown workspace |
| EXEC-008 | Execution exceeding available resources |
| EXEC-009 | Execution with a previous execution reference |
| EXEC-010 | Execution with an invalid command structure |
| EXEC-011 | Execution with required and optional resource requirements |
| EXEC-012 | Execution requiring READ_ONLY workspace access |
| EXEC-013 | Execution requiring READ_WRITE workspace access |

Fixtures must use distinct execution, task, project, workspace and correlation identifiers.

Tests must not rely on identifiers being generated in a particular format unless that format is part of the contract.

### 5.2 FakeExecutionAdapter

Simulates the infrastructure execution adapter.

It must support:

- Successful startup.
- Startup failure.
- Successful completion.
- Failed completion.
- Non-zero exit codes.
- Long-running execution.
- Timeout conditions.
- Successful termination.
- Failed termination.
- Delayed termination confirmation.
- Unknown operation state.
- Missing operation reference.
- Adapter communication failure.
- Unexpected adapter response.
- Duplicate or repeated inspection.
- Trusted termination evidence.
- Absence of termination evidence.
- Invalid or inconsistent termination evidence.
- Workspace access resolution failure.
- Workspace access mode enforcement.

It must expose observable call records so tests can verify whether an operation was started, inspected or terminated.

The fake must distinguish a termination request from confirmed termination.

It must not produce trusted evidence merely because a test asks it to report `TIMED_OUT` or `UNKNOWN`.

### 5.3 FakeResourceManager

Simulates ResourceManager through the exact dependency port.

It must support:

- Successful reservation.
- Insufficient capacity.
- Reservation rejection.
- Reservation in `PENDING`.
- Reservation in `UNKNOWN`.
- Reservation expiration or other applicable reservation-state changes.
- Successful release.
- Release failure.
- Release in `RELEASE_PENDING`.
- Unknown reservation status.
- Reservation reconciliation after restart.
- Duplicate release requests.
- Concurrent reservation requests.
- Reservation status queries.
- Mismatched reservation and execution identifiers.
- Idempotency conflicts.

The fake must implement the contracts:

- `ResourceReservationRequest`
- `ResourceReservationResult`
- `ResourceReservationStatusQuery`
- `ResourceReservationStatusResult`
- `ResourceReleaseRequest`
- `ResourceReleaseResult`
- `ResourceReleaseEvidence`

It must distinguish:

- Reservation request accepted.
- Reservation confirmed as `RESERVED`.
- Release requested.
- Release confirmed as `RELEASED`.

The fake must not expose internal resource accounting as an ExecutionController responsibility.

### 5.4 FakeWorkspaceManager

Simulates WorkspaceManager through the exact dependency port.

It must support:

- Successful workspace preparation.
- Unknown workspace.
- Preparation failure.
- Preparation in `PENDING`.
- Preparation in `UNKNOWN`.
- Workspace unavailable.
- Successful finalization.
- Finalization failure.
- Finalization in `PENDING`.
- Finalization in `UNKNOWN`.
- Successful uncertainty reporting.
- Repeated preparation and finalization requests.
- Mismatched workspace and execution identifiers.
- Invalid or missing access descriptors.
- Idempotency conflicts.
- Recovery reconciliation.

The fake must implement the contracts:

- `WorkspacePreparationRequest`
- `WorkspacePreparationResult`
- `WorkspaceFinalizationRequest`
- `WorkspaceFinalizationResult`
- `WorkspaceExecutionUncertaintyRequest`
- `WorkspaceExecutionUncertaintyResult`
- `WorkspaceExecutionAccess`
- `WorkspaceExecutionEvidence`

The fake must not expose physical filesystem paths as workspace access descriptors.

### 5.5 FakeExecutionRepository

Simulates execution persistence.

It must support:

- Creating execution records.
- Retrieving execution snapshots.
- Updating execution state.
- Listing executions by filters.
- Finding non-terminal executions.
- Optimistic concurrency conflicts.
- Persistence failures.
- Simulated process interruption.
- Reloading records after restart.
- Persisting resource reservation identifiers.
- Persisting operation references.
- Preserving historical observations.

### 5.6 FakeClock

Provides deterministic time control.

It must support:

- Advancing time.
- Simulating timeout expiration.
- Verifying scheduling delays.
- Testing timeout boundaries.
- Testing timestamp consistency.
- Verifying evidence timestamps and their timezone awareness.

Timeout tests must not depend on arbitrary sleep intervals.

### 5.7 FakeTerminationEvidenceVerifier

Where evidence verification is represented by a separate internal boundary, provide a controlled fake.

It must support:

- Valid evidence from a trusted adapter.
- Unknown evidence reference.
- Unsupported evidence type.
- Evidence referring to a different execution.
- Evidence with inconsistent execution status.
- Evidence with an invalid timestamp.
- Evidence that cannot currently be verified.
- Repeated verification of the same evidence.

The fake must distinguish evidence authenticity from the mere presence of an evidence reference.

## 6. Unit Tests

### 6.1 Execution request validation

| ID | Test | Expected result |
|---|---|---|
| EC-UT-001 | Submit a valid execution request | Validation succeeds |
| EC-UT-002 | Submit a request with missing task identifier | Request rejected |
| EC-UT-003 | Submit a request with missing project identifier | Request rejected |
| EC-UT-004 | Submit an unsupported execution type | Request rejected |
| EC-UT-005 | Submit an empty command | Request rejected |
| EC-UT-006 | Submit an invalid timeout | Request rejected |
| EC-UT-007 | Submit invalid resource requirements | Request rejected |
| EC-UT-008 | Submit an unknown workspace reference | Controlled rejection |
| EC-UT-009 | Submit an invalid correlation identifier | Request rejected |
| EC-UT-010 | Verify request immutability | Original request remains unchanged |
| EC-UT-011 | Verify secret handling | Secrets are not exposed in diagnostics |
| EC-UT-012 | Submit a request with a previous execution reference | Reference is preserved and validated |
| EC-UT-013 | Submit a request with typed ResourceRequirements | Request uses the approved ResourceManager type |
| EC-UT-014 | Submit mutable resource mappings | Contract boundary prevents unintended mutation |
| EC-UT-015 | Submit invalid optional resource dimensions | Request rejected according to the resource contract |
| EC-UT-016 | Submit a request with an invalid workspace access requirement | Request rejected before adapter startup |

Validation must reject structurally invalid requests before any infrastructure operation begins.

The validation tests must not duplicate ResourceManager's internal budget validation or WorkspaceManager's internal ownership validation.

### 6.2 Admission and lifecycle

| ID | Test | Expected result |
|---|---|---|
| EC-UT-017 | Admit a valid request | Execution is registered as PENDING |
| EC-UT-018 | Reject an invalid request | No execution is scheduled |
| EC-UT-019 | Transition PENDING to RESERVED | Transition succeeds |
| EC-UT-020 | Transition RESERVED to PREPARING | Transition succeeds |
| EC-UT-021 | Transition PREPARING to RUNNING | Transition succeeds |
| EC-UT-022 | Transition RUNNING to SUCCEEDED | Transition succeeds |
| EC-UT-023 | Transition RUNNING to FAILED | Transition succeeds |
| EC-UT-024 | Request cancellation from RUNNING | CANCEL_REQUESTED |
| EC-UT-025 | Transition CANCEL_REQUESTED to CANCELLING | Transition succeeds |
| EC-UT-026 | Confirm termination after cancellation | CANCELLED |
| EC-UT-027 | Attempt an invalid state transition | Rejected |
| EC-UT-028 | Attempt to restart a terminal execution | Rejected |
| EC-UT-029 | Attempt to mark an unconfirmed process CANCELLED | Rejected |
| EC-UT-030 | Verify UNKNOWN handling | Outcome remains uncertain |
| EC-UT-031 | Verify TIMED_OUT handling | Timeout is recorded without assuming termination |
| EC-UT-032 | Verify historical snapshot preservation | Previous lifecycle observations remain available |
| EC-UT-033 | Transition RESERVED to PREPARING only after confirmed reservation | Transition is rejected otherwise |
| EC-UT-034 | Transition PREPARING to RUNNING only after confirmed workspace preparation | Transition is rejected otherwise |
| EC-UT-035 | Attempt RUNNING without a valid workspace access descriptor | Execution is not started |
| EC-UT-036 | Verify terminal execution with pending finalization | Technical outcome and dependency cleanup remain distinguishable |

The complete transition matrix must be tested, including all permitted and prohibited transitions.

A terminal scheduling/reporting status must not be confused with proof that infrastructure cleanup has completed.

### 6.3 Scheduling and priorities

| ID | Test | Expected result |
|---|---|---|
| EC-UT-037 | Schedule one eligible execution | Execution is selected |
| EC-UT-038 | Schedule multiple eligible executions | Scheduling follows configured priority rules |
| EC-UT-039 | Schedule executions with equal priority | Tie-breaking is deterministic |
| EC-UT-040 | Schedule an execution with unmet dependencies | Execution remains pending |
| EC-UT-041 | Schedule an execution while scheduling is paused | No new execution starts |
| EC-UT-042 | Resume scheduling | Eligible executions can proceed |
| EC-UT-043 | Reach the global concurrency limit | Additional executions are not started |
| EC-UT-044 | Reach a project concurrency limit | Project limit is respected |
| EC-UT-045 | Verify CRITICAL priority under resource exhaustion | Resource limits are not bypassed |
| EC-UT-046 | Verify scheduling during Emergency Stop | New executions are blocked according to platform policy |
| EC-UT-047 | Verify approval preconditions | Execution does not start before required approval is resolved |
| EC-UT-048 | Reservation returns PENDING | Execution does not proceed to workspace preparation or startup |
| EC-UT-049 | Reservation returns UNKNOWN | Execution does not start and reconciliation is required |
| EC-UT-050 | Workspace preparation returns PENDING | Adapter startup is not invoked |
| EC-UT-051 | Workspace preparation returns UNKNOWN | Adapter startup is not invoked |

Scheduling must not bypass WorkflowCoordinator readiness, authorization, approval requirements or resource constraints.

### 6.4 Resource coordination

| ID | Test | Expected result |
|---|---|---|
| EC-UT-052 | Reserve resources for an eligible execution | ResourceManager is called |
| EC-UT-053 | Reservation succeeds | Execution can proceed to RESERVED |
| EC-UT-054 | Reservation fails | Execution is not started |
| EC-UT-055 | Workspace preparation fails after reservation | Execution does not start and reservation is reconciled |
| EC-UT-056 | Execution completes successfully | Reservation release is requested when safe |
| EC-UT-057 | Execution fails and termination is confirmed | Reservation release is requested with verified evidence |
| EC-UT-058 | Execution times out but process may remain active | Reservation is retained |
| EC-UT-059 | Cancellation is requested but not confirmed | Reservation is retained |
| EC-UT-060 | Reservation release fails | Failure is recorded and reconciliation is required |
| EC-UT-061 | Release is requested more than once | No inconsistent resource state is created |
| EC-UT-062 | Verify ResourceManager ownership | ExecutionController does not calculate or independently manage global budgets |
| EC-UT-063 | Build a reservation request | Exact execution and project identifiers are supplied |
| EC-UT-064 | Build a reservation request | Typed ResourceRequirements are preserved |
| EC-UT-065 | Build a reservation request | Idempotency and correlation identifiers are populated |
| EC-UT-066 | Reservation returns RESERVED without a reservation snapshot | Inconsistent dependency response is rejected or treated as an integration error |
| EC-UT-067 | Reservation returns REJECTED | No reservation identifier is treated as confirmed |
| EC-UT-068 | Reservation returns PENDING | Operation reference is preserved and execution does not start |
| EC-UT-069 | Reservation returns UNKNOWN | Execution state remains conservative and recovery is scheduled |
| EC-UT-070 | Query reservation status | ResourceReservationStatusQuery uses the exact reservation identifier |
| EC-UT-071 | Reservation status is RESERVED | Execution may continue only if all other preconditions are satisfied |
| EC-UT-072 | Reservation status is RELEASE_PENDING | Capacity is not treated as released |
| EC-UT-073 | Reservation status is UNKNOWN | Capacity is not treated as available |
| EC-UT-074 | Reservation status is RELEASED | Release is recognized only after ResourceManager confirmation |
| EC-UT-075 | Release request is constructed | Exact reservation and execution identifiers are supplied |
| EC-UT-076 | Release request is constructed | Original correlation identity is preserved |
| EC-UT-077 | Release request is constructed | Trusted ResourceReleaseEvidence is supplied |
| EC-UT-078 | Release result is RELEASE_PENDING | ExecutionController does not report confirmed release |
| EC-UT-079 | Release result is UNKNOWN | Reservation remains subject to reconciliation |
| EC-UT-080 | Release result is RELEASED | Reservation is considered released |
| EC-UT-081 | Release evidence cannot be verified | ResourceManager does not return capacity as confirmed available |
| EC-UT-082 | ExecutionController attempts to fabricate release evidence | Prohibited behavior is detected |
| EC-UT-083 | ResourceManager reports an identifier mismatch | Operation is rejected or reported as an integration error |
| EC-UT-084 | Repeated release uses the same operation identity | No duplicate release operation is created |

ResourceManager remains the authority for reservation status and resource accounting.

ExecutionController must not infer `RELEASED` from a successful method return alone when the returned result reports another status.

### 6.5 Workspace coordination

| ID | Test | Expected result |
|---|---|---|
| EC-UT-085 | Prepare a valid workspace | WorkspaceManager is invoked |
| EC-UT-086 | Workspace preparation succeeds | Execution can proceed |
| EC-UT-087 | Workspace preparation fails | Adapter is not started |
| EC-UT-088 | Execution completes | Workspace finalization is requested |
| EC-UT-089 | Execution outcome is uncertain | Workspace is not destructively finalized |
| EC-UT-090 | Workspace finalization fails | Failure is recorded for reconciliation |
| EC-UT-091 | Verify WorkspaceManager ownership | ExecutionController does not create or delete workspaces independently |
| EC-UT-092 | Build WorkspacePreparationRequest | Workspace, execution and project identifiers match the execution |
| EC-UT-093 | Build WorkspacePreparationRequest | Task identifier is preserved where applicable |
| EC-UT-094 | Build WorkspacePreparationRequest | Access mode is explicit |
| EC-UT-095 | Build WorkspacePreparationRequest | Idempotency and correlation identifiers are populated |
| EC-UT-096 | Preparation returns COMPLETED | Workspace is IN_USE and access descriptor is present |
| EC-UT-097 | Preparation returns COMPLETED without access descriptor | Inconsistent result is rejected |
| EC-UT-098 | Preparation returns PENDING | No access descriptor is used to start execution |
| EC-UT-099 | Preparation returns FAILED | Adapter is not started |
| EC-UT-100 | Preparation returns UNKNOWN | Execution is not started and recovery is required |
| EC-UT-101 | Preparation returns access for another execution | Descriptor is rejected |
| EC-UT-102 | Preparation returns access for another workspace | Descriptor is rejected |
| EC-UT-103 | Preparation returns READ_ONLY access | Adapter receives READ_ONLY access |
| EC-UT-104 | Preparation returns READ_WRITE access | Adapter receives READ_WRITE access |
| EC-UT-105 | Build WorkspaceFinalizationRequest | Exact workspace and execution identifiers are supplied |
| EC-UT-106 | Build WorkspaceFinalizationRequest | Verified WorkspaceExecutionEvidence is supplied |
| EC-UT-107 | Finalization returns COMPLETED | Workspace is no longer associated with active execution use |
| EC-UT-108 | Finalization returns PENDING | Workspace is not treated as available |
| EC-UT-109 | Finalization returns FAILED | Workspace is not treated as available |
| EC-UT-110 | Finalization returns UNKNOWN | Workspace remains subject to reconciliation |
| EC-UT-111 | Execution outcome is uncertain | WorkspaceExecutionUncertaintyRequest is submitted |
| EC-UT-112 | Uncertainty reporting completes | Workspace remains UNKNOWN and associated with execution |
| EC-UT-113 | Uncertainty reporting is pending or unknown | Workspace is not assumed available |
| EC-UT-114 | Attempt finalization without termination evidence | Finalization is not requested |
| EC-UT-115 | Attempt cleanup through ExecutionController | Operation is not available through its dependency port |

WorkspaceManager remains responsible for workspace ownership, access lifecycle and physical storage.

ExecutionController must not interpret a successful preparation request as permission to start until the returned result explicitly confirms `COMPLETED` and provides a valid access descriptor.

### 6.6 Adapter execution

| ID | Test | Expected result |
|---|---|---|
| EC-UT-116 | Start a valid execution | Adapter receives the correct request |
| EC-UT-117 | Adapter starts successfully | Operation reference is persisted |
| EC-UT-118 | Adapter startup fails | Execution failure is recorded |
| EC-UT-119 | Adapter returns an invalid reference | Controlled failure |
| EC-UT-120 | Adapter reports successful completion | Execution becomes SUCCEEDED |
| EC-UT-121 | Adapter reports non-zero exit code | Execution becomes FAILED |
| EC-UT-122 | Adapter reports an unknown state | Execution outcome remains uncertain |
| EC-UT-123 | Verify adapter isolation | Docker-specific types do not leak into public contracts |
| EC-UT-124 | Verify one adapter start per execution | No duplicate process is started |
| EC-UT-125 | Adapter receives WorkspaceExecutionAccess | Opaque access descriptor is passed unchanged |
| EC-UT-126 | Adapter receives a workspace path instead of an access descriptor | Prohibited behavior is detected |
| EC-UT-127 | Adapter receives access for another execution | Startup is rejected |
| EC-UT-128 | Adapter receives an access descriptor with invalid mode | Startup is rejected |
| EC-UT-129 | Adapter cannot resolve access reference | Startup fails safely |
| EC-UT-130 | Adapter starts successfully | Stable operation reference is returned and persisted |
| EC-UT-131 | Adapter startup outcome is uncertain | Execution is not blindly started again |
| EC-UT-132 | Adapter returns termination evidence | Evidence is associated with the observed operation |
| EC-UT-133 | Adapter does not confirm termination | No trusted termination evidence is produced |

The adapter must receive a `WorkspaceExecutionAccess` descriptor, not a host filesystem path.

### 6.7 Monitoring and timeout

| ID | Test | Expected result |
|---|---|---|
| EC-UT-134 | Inspect a running execution | Current state is updated |
| EC-UT-135 | Inspect a completed execution | Terminal state is recorded |
| EC-UT-136 | Inspect a failed execution | Failure is recorded |
| EC-UT-137 | Reach timeout boundary | Timeout is detected |
| EC-UT-138 | Timeout followed by confirmed termination | Termination is recorded and resources can be reconciled |
| EC-UT-139 | Timeout followed by uncertain termination | Outcome remains uncertain |
| EC-UT-140 | Adapter inspection fails | No false completion is reported |
| EC-UT-141 | Repeated monitoring of the same state | No duplicate or invalid transitions occur |
| EC-UT-142 | Adapter reports STOPPING | Execution is not treated as terminated |
| EC-UT-143 | Adapter reports NOT_FOUND | Termination is not inferred without reconciliation |
| EC-UT-144 | Adapter reports UNKNOWN | Resource reservation and workspace association are preserved |
| EC-UT-145 | Adapter reports a terminal result without termination evidence | Resource release and workspace finalization are not assumed safe |
| EC-UT-146 | Adapter reports confirmed termination | Evidence is obtained and verified before dependent cleanup |
| EC-UT-147 | Timeout is recorded | Execution result and process termination status remain distinguishable |

### 6.8 Cancellation

| ID | Test | Expected result |
|---|---|---|
| EC-UT-148 | Cancel a pending execution | Execution is cancelled without starting |
| EC-UT-149 | Cancel a running execution | Adapter termination is requested |
| EC-UT-150 | Adapter confirms termination | Execution becomes CANCELLED |
| EC-UT-151 | Adapter does not confirm termination | Execution remains CANCELLING or UNKNOWN |
| EC-UT-152 | Termination request fails | Actual observed state is preserved |
| EC-UT-153 | Cancel an already completed execution | No false cancellation is reported |
| EC-UT-154 | Repeat cancellation request | Operation is idempotent |
| EC-UT-155 | Cancel while startup is in progress | No duplicate or uncontrolled process is started |
| EC-UT-156 | Verify resource handling during cancellation | Resources are released only when safe |
| EC-UT-157 | Cancellation requested but process remains RUNNING | Reservation and workspace association are preserved |
| EC-UT-158 | Cancellation requested and process becomes UNKNOWN | Uncertainty is reported to WorkspaceManager |
| EC-UT-159 | Cancellation confirmed with valid evidence | Workspace finalization and resource release may be requested |
| EC-UT-160 | Cancellation request succeeds but termination evidence is absent | Cleanup is not treated as confirmed |

### 6.9 Persistence and query behavior

| ID | Test | Expected result |
|---|---|---|
| EC-UT-161 | Persist a new execution | Snapshot is saved |
| EC-UT-162 | Retrieve an existing execution | Correct snapshot is returned |
| EC-UT-163 | Retrieve an unknown execution | None is returned |
| EC-UT-164 | Retrieve an execution result | Correct result is returned |
| EC-UT-165 | Query an execution without a result | None is returned |
| EC-UT-166 | List executions by task | Correct records are returned |
| EC-UT-167 | List executions by project | Correct records are returned |
| EC-UT-168 | List executions by status | Correct records are returned |
| EC-UT-169 | Simulate persistence failure | Controlled failure is produced |
| EC-UT-170 | Simulate concurrent stale update | Stale update is rejected |
| EC-UT-171 | Verify historical execution records | Previous attempts remain unchanged |
| EC-UT-172 | Persist a confirmed reservation | Reservation identifier is stored |
| EC-UT-173 | Reload an execution after restart | Reservation identifier remains available |
| EC-UT-174 | Persist a prepared workspace association | Workspace and execution identities remain associated |
| EC-UT-175 | Persist an operation reference | Reference is available for recovery |
| EC-UT-176 | Persist an opaque workspace access descriptor | It is not exposed as a permanent unrestricted access capability |
| EC-UT-177 | Persist an uncertain execution | Uncertainty is preserved across restart |
| EC-UT-178 | Persist evidence reference and observation | Traceability is maintained without rewriting history |

The persistence implementation must preserve the distinction between historical execution observations and the latest reconciled state.

## 7. Contract Tests

Contract tests verify that implementations conform to the public interfaces and dependency ports.

### 7.1 ExecutionController contract

Verify:

- `submit` returns a unique execution identifier.
- Submission does not imply immediate execution.
- `get_execution` returns the latest persisted snapshot.
- `get_result` returns only available results.
- `cancel` represents a cancellation request, not guaranteed termination.
- `list_executions` respects all supplied filters.
- Public methods expose controlled errors.
- Public data structures preserve their declared types and semantics.
- `ExecutionSnapshot.resource_reservation_id` is preserved when a reservation is confirmed.
- `ExecutionRequest.resource_requirements` uses `ResourceRequirements`.
- Historical execution observations are not silently rewritten.

### 7.2 ExecutionAdapter contract

Every adapter implementation must pass the same contract suite.

Verify:

- Successful startup returns a stable operation reference.
- Startup failures are reported explicitly.
- Inspection returns a valid adapter state.
- Termination requests do not falsely claim termination.
- Result collection preserves exit code and output reference.
- Unknown infrastructure states remain distinguishable.
- Repeated inspection does not create side effects.
- Adapter errors do not expose credentials or sensitive infrastructure details.
- `start` receives a valid `WorkspaceExecutionAccess`.
- Workspace access is scoped to the supplied execution.
- Access mode is enforced.
- Termination evidence is returned only when termination is confirmed.
- Evidence references identify trusted infrastructure observations.
- The adapter does not treat `NOT_FOUND` alone as termination evidence.
- `TIMED_OUT` and `UNKNOWN` do not produce sufficient termination evidence.

### 7.3 ResourceManager dependency port contract

Verify that the ExecutionController dependency port conforms to the approved ResourceManager specification.

The port must expose:

- `reserve(ResourceReservationRequest) -> ResourceReservationResult`
- `release(ResourceReleaseRequest) -> ResourceReleaseResult`
- `get_reservation_status(ResourceReservationStatusQuery) -> ResourceReservationStatusResult`

Verify:

- Request and result types match the approved contracts.
- Reservation identity is associated with the exact execution.
- Project and correlation identifiers are preserved.
- `RESERVED` is distinguishable from `PENDING`, `REJECTED` and `UNKNOWN`.
- Release uses `ResourceReleaseEvidence`.
- `RELEASE_PENDING`, `UNKNOWN` and `RELEASED` remain distinguishable.
- Status queries use the exact reservation identifier.
- Unknown outcomes are not converted into confirmed success.
- ExecutionController does not access ResourceManager internal repositories or accounting services.

### 7.4 WorkspaceManager dependency port contract

Verify that the ExecutionController dependency port conforms to the approved WorkspaceManager specification.

The port must expose:

- `prepare_for_execution(WorkspacePreparationRequest) -> WorkspacePreparationResult`
- `finalize_execution(WorkspaceFinalizationRequest) -> WorkspaceFinalizationResult`
- `mark_execution_uncertain(WorkspaceExecutionUncertaintyRequest) -> WorkspaceExecutionUncertaintyResult`

Verify:

- Request and result types match the approved contracts.
- Preparation returns a usable access descriptor only when completed.
- Access descriptors are scoped to workspace and execution.
- `PENDING`, `FAILED` and `UNKNOWN` do not authorize startup.
- Finalization requires `WorkspaceExecutionEvidence`.
- Finalization does not imply workspace deletion.
- Uncertainty reporting preserves the execution association.
- An uncertain workspace is not treated as available.
- ExecutionController does not call workspace creation, retention or cleanup operations through this port.

### 7.5 Termination evidence contract

Verify:

- `AdapterTerminationEvidence` has all required fields.
- Timestamps are timezone-aware.
- Evidence is associated with the exact operation and execution.
- Unsupported evidence types are rejected.
- Evidence from an untrusted source is rejected.
- Evidence referring to a different execution is rejected.
- `TIMED_OUT` alone is insufficient.
- `UNKNOWN` is insufficient.
- `NOT_FOUND` without additional reconciliation is insufficient.
- ExecutionController does not fabricate evidence.
- Translation to `WorkspaceExecutionEvidence` preserves the reference, type, observation time and execution outcome.
- Translation to `ResourceReleaseEvidence` preserves the trusted evidence reference, type and observation time.
- Translation does not change the meaning or trust level of the original evidence.

The tests must verify the evidence boundary, not prescribe an implementation-specific verification algorithm that has not yet been established.

## 8. Integration Tests

Integration tests verify ExecutionController interactions with real persistence and controlled implementations of its dependencies.

| ID | Test | Expected result |
|---|---|---|
| EC-IT-001 | Submit and persist an execution using SQLite | Execution survives repository reload |
| EC-IT-002 | Perform valid lifecycle transitions | Persisted state is consistent |
| EC-IT-003 | Attempt concurrent state updates | Stale update is rejected |
| EC-IT-004 | Reserve resources through ResourceManager | Reservation is associated with execution |
| EC-IT-005 | Prepare workspace through WorkspaceManager | Correct workspace is prepared |
| EC-IT-006 | Execute through a test adapter | Operation reference and state are persisted |
| EC-IT-007 | Complete an execution | Result and terminal state are persisted |
| EC-IT-008 | Request cancellation through adapter | Cancellation outcome is reconciled |
| EC-IT-009 | Simulate resource release failure | Reservation remains discoverable for reconciliation |
| EC-IT-010 | Simulate workspace finalization failure | Workspace remains available for reconciliation |
| EC-IT-011 | Simulate repository failure during execution | No false success is reported |
| EC-IT-012 | Reload execution history | Previous attempts remain available |
| EC-IT-013 | Verify structured logging | Execution and correlation identifiers are present |
| EC-IT-014 | Verify secret filtering | Secrets are absent from logs and public errors |
| EC-IT-015 | Complete resource reservation and workspace preparation | Adapter starts only after both are confirmed |
| EC-IT-016 | Resource reservation returns PENDING | No workspace preparation or process startup occurs prematurely |
| EC-IT-017 | Workspace preparation returns PENDING | No process startup occurs |
| EC-IT-018 | Workspace preparation returns UNKNOWN | Workspace association is reconciled and process is not started |
| EC-IT-019 | Adapter receives controlled workspace access | No host path is exposed through the dependency boundary |
| EC-IT-020 | Adapter confirms termination | Both dependency finalization flows receive verified evidence |
| EC-IT-021 | Adapter cannot confirm termination | Workspace and reservation remain protected |
| EC-IT-022 | Resource release returns RELEASE_PENDING | Reservation is not reported as released |
| EC-IT-023 | Workspace finalization returns PENDING | Workspace is not considered available |
| EC-IT-024 | Restart during resource release | Reservation status is reconciled |
| EC-IT-025 | Restart during workspace finalization | Workspace status is reconciled |
| EC-IT-026 | Restart after process termination but before cleanup | Evidence and dependency states are reconciled without duplicate process execution |

Integration tests must verify the actual contracts and result statuses rather than relying only on whether a dependency method returned without raising an exception.

## 9. Docker Adapter Integration Tests

Docker integration tests must run in an isolated test environment.

They should use disposable containers and temporary workspaces.

Required scenarios:

| ID | Test | Expected result |
|---|---|---|
| EC-DK-001 | Start a valid container execution | Container starts |
| EC-DK-002 | Execute a command that exits successfully | Successful result is collected |
| EC-DK-003 | Execute a command that exits with an error | Non-zero exit code is collected |
| EC-DK-004 | Execute a command that exceeds timeout | Timeout is detected |
| EC-DK-005 | Request container termination | Termination is eventually confirmed or remains uncertain |
| EC-DK-006 | Inspect a running container | Correct state is returned |
| EC-DK-007 | Inspect a completed container | Correct final state is returned |
| EC-DK-008 | Simulate Docker daemon unavailability | Controlled infrastructure failure |
| EC-DK-009 | Apply configured CPU and memory limits | Container respects configured limits |
| EC-DK-010 | Verify workspace mounting | Only the assigned workspace is mounted |
| EC-DK-011 | Verify environment variable handling | Secrets are not exposed in logs |
| EC-DK-012 | Verify container cleanup | Cleanup occurs only after safe termination |
| EC-DK-013 | Resolve a valid workspace access reference | Correct managed workspace is mounted |
| EC-DK-014 | Resolve an invalid workspace access reference | Container startup is rejected |
| EC-DK-015 | Attempt to use an access reference belonging to another execution | Access is denied |
| EC-DK-016 | Mount a READ_ONLY workspace | Container cannot modify workspace contents |
| EC-DK-017 | Mount a READ_WRITE workspace | Container receives the permitted write access |
| EC-DK-018 | Confirm container termination | Adapter produces verifiable termination evidence |
| EC-DK-019 | Lose Docker connectivity during termination | Termination remains uncertain |
| EC-DK-020 | Container is not found during inspection | No termination evidence is inferred from absence alone |
| EC-DK-021 | Reconcile container state after Docker daemon restart | Actual state is established or remains UNKNOWN |
| EC-DK-022 | Verify host filesystem isolation | Container cannot access unrelated host directories |

Docker tests must not depend on external registries or internet access during ordinary execution. Use prebuilt local test images.

The adapter tests must verify the semantics of workspace access and termination evidence, not only successful container startup.

## 10. Concurrency and Scheduling Tests

Concurrency tests must verify observable invariants rather than assume a particular thread or process scheduling order.

Required scenarios:

- Multiple independent executions are scheduled concurrently within configured limits.
- Global concurrency limits are never exceeded.
- Project-level limits are never exceeded.
- Concurrent submissions do not create duplicate execution identifiers.
- Two schedulers cannot start the same pending execution twice.
- Concurrent lifecycle transitions cannot overwrite newer states.
- Concurrent reservation attempts respect ResourceManager decisions.
- Cancellation racing with completion produces one consistent final outcome.
- Timeout detection racing with completion does not produce contradictory results.
- Scheduling pause prevents new starts but does not silently terminate running executions.
- A high-priority execution does not bypass resource or approval constraints.
- Two executions cannot acquire the same exclusive workspace concurrently.
- A workspace preparation race produces at most one successful execution association.
- Concurrent release attempts do not create inconsistent reservation state.
- Concurrent finalization and uncertainty reporting do not make a workspace incorrectly available.
- Concurrent recovery operations do not start duplicate processes or release resources prematurely.

Tests must use synchronization barriers or controlled adapters where necessary to reproduce race conditions deterministically.

## 11. Recovery and Resilience Tests

Recovery tests are critical because the platform may stop while an external process is still running.

### 11.1 Startup recovery

Verify:

- Pending executions are recovered without creating duplicate records.
- Reserved executions are reconciled with ResourceManager.
- Preparing executions are reconciled with WorkspaceManager.
- Running executions are inspected through their operation references.
- Completed processes are reconciled with persisted state.
- Failed processes are reconciled correctly.
- Missing or inaccessible operation references produce an uncertain outcome when termination cannot be established.
- Recovery does not blindly restart an execution.
- Recovery does not release resources while a process may still be active.
- Persisted reservation identifiers are used to query ResourceManager.
- Persisted workspace and execution associations are reconciled with WorkspaceManager.
- ResourceManager status `RELEASE_PENDING` is not treated as `RELEASED`.
- Workspace operation status `PENDING` is not treated as `COMPLETED`.
- Workspace operation status `UNKNOWN` is not treated as successful finalization.
- Access descriptors are not assumed valid indefinitely after restart.
- Recovery does not reconstruct unrestricted workspace paths from opaque references.
- A completed process with pending dependency cleanup is reconciled without executing the process again.

### 11.2 Interruption scenarios

Simulate interruption at each relevant boundary:

1. After execution record creation.
2. After resource reservation request submission.
3. After resource reservation confirmation.
4. During workspace preparation.
5. After workspace preparation completes.
6. Before adapter startup.
7. During adapter startup.
8. After process startup but before operation reference persistence.
9. During execution.
10. After process termination but before result persistence.
11. After termination evidence is obtained but before workspace finalization.
12. After workspace finalization request but before its result is persisted.
13. During resource release.
14. After resource release request but before its result is persisted.
15. During simultaneous or sequential recovery of ResourceManager and WorkspaceManager state.

For each scenario, verify:

- Persisted state is consistent or explicitly uncertain.
- Recovery inspects external state when required.
- Duplicate execution is avoided.
- Resource and workspace reconciliation is performed by their owning components.
- No false success or confirmed cancellation is reported.
- Original operation identities and idempotency keys are preserved.
- Historical observations remain available.
- No global rollback is assumed across components.

### 11.3 Uncertain outcomes

Explicitly verify:

- `UNKNOWN` is not treated as successful completion.
- `UNKNOWN` is not treated as confirmed termination.
- `TIMED_OUT` does not automatically imply process termination.
- A cancellation request does not imply cancellation completion.
- An unavailable adapter does not imply that the process has stopped.
- An uncertain previous execution blocks a potentially duplicating retry.
- Manual or policy-driven reconciliation does not rewrite historical observations.
- An uncertain reservation is not treated as released.
- An uncertain workspace operation is not treated as completed.
- An uncertain workspace remains unavailable for new executions.
- A failed evidence verification does not authorize cleanup.
- An unknown Docker container state does not authorize release of resources or workspace ownership.

### 11.4 Partial failure and reconciliation

The execution preparation and finalization flows involve multiple independently persisted components.

Tests must verify the following cases without assuming a distributed transaction:

| Scenario | Required behavior |
|---|---|
| Resource reservation confirmed, workspace preparation fails | Process is not started; reservation is reconciled through ResourceManager |
| Resource reservation outcome unknown | Process is not started; original reservation operation is reconciled |
| Workspace preparation completed, adapter startup fails | Execution and workspace association are reconciled safely |
| Adapter startup outcome unknown | No blind second startup; operation is inspected and reconciled |
| Process terminates, workspace finalization fails | Termination evidence and workspace operation remain available for recovery |
| Process terminates, resource release fails | Reservation remains discoverable and is reconciled |
| Workspace finalization succeeds, resource release remains pending | Workspace and reservation statuses are tracked independently |
| Resource release succeeds, workspace finalization remains pending | Workspace is not considered available until its own finalization is confirmed |
| Process termination cannot be established | Workspace association and resource reservation are preserved |
| Repository update fails after an external operation | Recovery queries the owning component and infrastructure before changing state |

The implementation must not assume that the two dependency operations complete atomically or that a failure in one component automatically rolls back the other.

The exact compensation order for partial failures remains an implementation consideration. Tests must enforce the safety invariants without inventing an unsupported compensation mechanism.

## 12. Retry and Idempotency Tests

ExecutionController does not independently decide whether a logical task should be retried.

Tests must verify that:

- A retry creates a new `execution_id`.
- The new execution references the previous execution through `previous_execution_id`.
- The previous execution record remains unchanged.
- A previous execution confirmed as active blocks a potentially duplicating retry.
- A previous execution with an uncertain outcome blocks a potentially duplicating retry.
- A confirmed completed or terminated execution can be considered by the responsible workflow/task component.
- ExecutionController does not automatically retry an uncertain operation.
- Duplicate submission handling follows the explicit request/idempotency contract, if one is introduced.
- Resource reservation requests use stable idempotency identities during reconciliation.
- Resource release requests use their original idempotency identity when an outcome is uncertain.
- Workspace preparation requests use their original idempotency identity during recovery.
- Workspace finalization requests use their original idempotency identity during recovery.
- Uncertainty reporting uses a stable idempotency identity.
- Reusing an idempotency key with materially different request content is not treated as an equivalent operation.
- A repeated operation does not create a second execution, reservation or workspace association.

A retry must never be inferred merely from a missing result or a timeout.

An uncertain operation must be reconciled using its original identity before a new attempt can be considered.

## 13. Security and Architectural Boundary Tests

Verify the following prohibited behaviors:

| ID | Prohibited behavior | Expected result |
|---|---|---|
| EC-SEC-001 | ExecutionController authorizes a tool invocation | No authorization policy is implemented here |
| EC-SEC-002 | ExecutionController bypasses Orchestrator authorization | Request is rejected by the responsible boundary |
| EC-SEC-003 | ExecutionController independently changes resource budgets | Operation is not permitted |
| EC-SEC-004 | ExecutionController creates or deletes workspaces directly | Operation is delegated to WorkspaceManager |
| EC-SEC-005 | ExecutionController executes tools directly | ToolManager remains responsible |
| EC-SEC-006 | ExecutionController bypasses workflow readiness | Execution is not scheduled |
| EC-SEC-007 | ExecutionController exposes secrets in logs | Secret filtering prevents exposure |
| EC-SEC-008 | One project accesses another project's workspace | Access is denied |
| EC-SEC-009 | Command execution escapes configured isolation | Execution is blocked |
| EC-SEC-010 | Execution priority overrides Emergency Stop | Execution remains blocked |
| EC-SEC-011 | Adapter receives an unrestricted host path | Access is rejected |
| EC-SEC-012 | Adapter uses a workspace reference belonging to another execution | Access is denied |
| EC-SEC-013 | ExecutionController releases resources without trusted evidence | Release is not treated as safe |
| EC-SEC-014 | ExecutionController finalizes a workspace without trusted evidence | Finalization is not performed |
| EC-SEC-015 | ExecutionController treats TIMED_OUT as confirmed termination | Prohibited behavior is detected |
| EC-SEC-016 | ExecutionController treats UNKNOWN as confirmed termination | Prohibited behavior is detected |
| EC-SEC-017 | ExecutionController fabricates AdapterTerminationEvidence | Prohibited behavior is detected |
| EC-SEC-018 | ExecutionController independently modifies ResourceManager accounting | Operation is not permitted |
| EC-SEC-019 | ExecutionController independently modifies WorkspaceManager lifecycle state | Operation is not permitted |

Additional security tests must verify:

- Environment variables are filtered in diagnostics.
- Execution output is subject to controlled storage and access.
- Commands and arguments are passed without unintended shell interpretation.
- Workspace mounts follow configured isolation boundaries.
- Resource limits are applied by the execution infrastructure.
- Error messages do not expose internal stack traces, credentials or sensitive paths.
- Opaque workspace references do not reveal host paths.
- Access references cannot be reused for a different workspace or execution.
- Termination evidence cannot be replaced by arbitrary caller-provided strings.
- Evidence references and operation identifiers do not act as authorization tokens.
- Secrets are not included in resource, workspace or execution diagnostic records.

## 14. Event and Observability Tests

Where ExecutionController publishes events through the platform Event Log or Transactional Outbox, verify:

- Events contain the correct `execution_id`.
- Events contain the appropriate `task_id`, `project_id` and `correlation_id`.
- Event schemas and versions are valid.
- State changes and corresponding event publication are consistent.
- Duplicate event delivery does not cause duplicate execution starts.
- Resource reservation identifiers are included where appropriate.
- Workspace identifiers are included where appropriate.
- Operation references are handled according to security policy.
- Termination evidence references are traceable.
- Resource release and workspace finalization outcomes are distinguishable.
- Partial failures are observable without exposing secrets.
- Recovery actions preserve correlation and causation information.
- Logs distinguish execution timeout from confirmed infrastructure termination.
- Logs distinguish a requested cleanup operation from a confirmed cleanup result.

Observability must not expose unrestricted workspace paths, credentials, secrets or sensitive environment values.

## 15. Test Execution and Environment Strategy

### 15.1 Local automated test environment

The default automated environment should support:

- Python unit and component tests.
- In-memory or temporary SQLite databases.
- FakeResourceManager.
- FakeWorkspaceManager.
- FakeExecutionAdapter.
- FakeClock.
- Controlled evidence verification.
- Deterministic fault injection.

These tests must not require Docker or external services unless explicitly categorized as integration tests.

### 15.2 Docker integration environment

Docker integration tests must use:

- A dedicated test Docker environment.
- Disposable containers.
- Prebuilt local test images.
- Temporary workspace storage.
- Controlled resource limits.
- Explicit cleanup after confirmed termination.

The test environment must not use production containers, production workspaces or production credentials.

### 15.3 Test isolation

Tests must not depend on execution order.

Each test must use isolated execution identifiers, workspace identifiers and resource reservation identities.

Tests that simulate crashes or uncertain outcomes must be able to preserve their state long enough for a separate recovery phase to inspect it.

### 15.4 Test data and secrets

Test credentials must be synthetic.

Tests must verify that secrets do not appear in:

- Execution snapshots.
- Execution results.
- Structured logs.
- Error messages.
- Event payloads.
- Workspace access descriptors.
- Resource reservation diagnostics.

## 16. Coverage and Acceptance Criteria

The implementation is considered sufficiently tested for its initial release when:

1. All public ExecutionController operations have unit and component coverage.
2. All valid and prohibited lifecycle transitions are tested.
3. ResourceManager dependency contracts are covered.
4. WorkspaceManager dependency contracts are covered.
5. The adapter contract is covered independently of Docker.
6. Workspace access descriptors are tested for correct scope and access mode.
7. Termination evidence handling is tested for trusted and untrusted cases.
8. Resource release is tested for confirmed, pending, failed and uncertain outcomes.
9. Workspace finalization is tested for confirmed, pending, failed and uncertain outcomes.
10. Timeout and cancellation scenarios do not cause unsafe cleanup.
11. Persistence and recovery tests cover all critical interruption boundaries.
12. Retry tests prevent duplicate execution after uncertain outcomes.
13. Concurrency tests demonstrate that configured limits and workspace exclusivity are preserved.
14. Docker integration tests verify process execution, resource limits, workspace isolation and termination reconciliation.
15. Security tests demonstrate that secrets and unrestricted host paths are not exposed.
16. No test requires a live LLM provider.
17. No test assumes a global transaction across ExecutionController, ResourceManager and WorkspaceManager.
18. All critical uncertain outcomes remain discoverable and recoverable.

Coverage percentages may be established during implementation, but must not replace explicit coverage of safety-critical behavior.

## 17. Open Test Considerations

The following details must be finalized alongside implementation:

1. Exact transition matrix, including preparation failures and recovery transitions.
2. Exact evidence catalogue and verification mechanism for Docker termination.
3. Exact translation and verification boundary for `AdapterTerminationEvidence`.
4. Exact handling of a resource reservation when workspace preparation fails before process startup.
5. Exact handling of an access descriptor when adapter startup fails or has an uncertain outcome.
6. Exact ordering and retry policy for resource release and workspace finalization.
7. Exact reconciliation strategy when the Docker daemon is unavailable.
8. Exact persistence and recovery representation of evidence references.
9. Exact operation status mapping for asynchronous dependency operations.
10. Exact fault-injection mechanism for process termination races.
11. Exact policy for resource release when startup never produced an operation reference.
12. Exact behavior when one dependency confirms completion and the other remains uncertain.

These open points must not weaken the safety invariants established by the approved interfaces.

The test strategy must be updated if implementation resolves any of these considerations by changing public contract semantics.

## 18. Status and Change Control

This document is version `0.2` and is submitted for review.

It becomes the approved test strategy baseline only after user review and acceptance.

Changes that alter public contract semantics or introduce incompatible structures require a new document version.

Implementation details may be refined without changing the agreed responsibilities, lifecycle invariants or safety requirements.

---

## 19. References

- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/03-architecture/resource-manager-design.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/03-architecture/workspace-manager-design.md`
- `docs/04-specifications/workspace-manager-interface.md`
- `docs/03-architecture/project-lifecycle.md`
- `docs/03-architecture/components.md`