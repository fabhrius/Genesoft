# ExecutionController — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** ExecutionController Test Strategy  
**Version:** 0.1  
**Date:** 2026-12-20  
**Status:** Proposed

---

## 1. Purpose

This document defines the test strategy for the ExecutionController component.

The objective is to verify that ExecutionController:

- Admits valid execution requests and rejects invalid ones.
- Schedules eligible executions according to platform constraints.
- Coordinates resource reservations and workspace preparation correctly.
- Manages execution lifecycle transitions consistently.
- Starts and monitors technical operations through the execution adapter.
- Handles cancellation and timeouts safely.
- Preserves execution history and results.
- Recovers interrupted executions without unsafe re-execution.
- Enforces concurrency and resource constraints.
- Preserves the responsibility boundaries established by the platform architecture.

The strategy covers normal operation, failure handling, uncertain outcomes, persistence, concurrency, recovery and security.

## 2. Scope

### 2.1 In scope

- ExecutionController public API.
- Execution admission validation.
- Execution scheduling and prioritization.
- Execution lifecycle and state transitions.
- Execution adapter contract.
- ResourceManager coordination.
- WorkspaceManager coordination.
- Monitoring and timeout handling.
- Cancellation.
- Persistence and execution history.
- Recovery and reconciliation.
- Retry preconditions.
- Security and architectural boundaries.
- Docker adapter integration.

### 2.2 Out of scope

The following responsibilities are tested primarily by their owning components:

- Workflow progression and task dependency decisions.
- Agent invocation lifecycle.
- Tool authorization and tool execution.
- Resource budget calculations internal to ResourceManager.
- Workspace creation and isolation internals.
- Docker engine internals.
- Application business rules executed by generated software.

ExecutionController tests may verify the integration contracts with these components, but must not duplicate their internal test suites.

## 3. Testing Principles

1. Prefer deterministic automated tests using fakes, stubs and controlled fault injection.
2. Test public interfaces independently of implementation details.
3. Verify both successful operations and prohibited behavior.
4. Treat uncertain outcomes as first-class test scenarios.
5. Verify lifecycle transitions and persisted state explicitly.
6. Test resource and workspace coordination through their contracts.
7. Test concurrency and recovery, not just sequential execution.
8. Avoid relying on wall-clock timing when a controllable clock can be used.
9. Never use production credentials, production data or uncontrolled external services.
10. Keep component tests separate from integration tests of Docker and other infrastructure.
11. Do not require a live LLM provider for ExecutionController tests.
12. Verify that failures do not produce false success, unsafe resource release or duplicate execution.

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

It must expose observable call records so tests can verify whether an operation was started, inspected or terminated.

### 5.3 FakeResourceManager

Simulates ResourceManager through its dependency contract.

It must support:

- Successful reservation.
- Insufficient capacity.
- Reservation rejection.
- Reservation expiration.
- Successful release.
- Release failure.
- Unknown reservation status.
- Reservation reconciliation after restart.
- Duplicate release requests.
- Concurrent reservation requests.

The fake must distinguish reservation acceptance from actual resource consumption and release.

### 5.4 FakeWorkspaceManager

Simulates WorkspaceManager.

It must support:

- Successful workspace preparation.
- Unknown workspace.
- Preparation failure.
- Workspace unavailable.
- Successful finalization.
- Finalization failure.
- Recovery reconciliation.
- Repeated preparation and finalization requests.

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

### 5.6 FakeClock

Provides deterministic time control.

It must support:

- Advancing time.
- Simulating timeout expiration.
- Verifying scheduling delays.
- Testing timeout boundaries.
- Testing timestamp consistency.

Timeout tests must not depend on arbitrary sleep intervals.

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

Validation must reject structurally invalid requests before any infrastructure operation begins.

### 6.2 Admission and lifecycle

| ID | Test | Expected result |
|---|---|---|
| EC-UT-013 | Admit a valid request | Execution is registered as PENDING |
| EC-UT-014 | Reject an invalid request | No execution is scheduled |
| EC-UT-015 | Transition PENDING to RESERVED | Transition succeeds |
| EC-UT-016 | Transition RESERVED to PREPARING | Transition succeeds |
| EC-UT-017 | Transition PREPARING to RUNNING | Transition succeeds |
| EC-UT-018 | Transition RUNNING to SUCCEEDED | Transition succeeds |
| EC-UT-019 | Transition RUNNING to FAILED | Transition succeeds |
| EC-UT-020 | Request cancellation from RUNNING | CANCEL_REQUESTED |
| EC-UT-021 | Transition CANCEL_REQUESTED to CANCELLING | Transition succeeds |
| EC-UT-022 | Confirm termination after cancellation | CANCELLED |
| EC-UT-023 | Attempt an invalid state transition | Rejected |
| EC-UT-024 | Attempt to restart a terminal execution | Rejected |
| EC-UT-025 | Attempt to mark an unconfirmed process CANCELLED | Rejected |
| EC-UT-026 | Verify UNKNOWN handling | Outcome remains uncertain |
| EC-UT-027 | Verify TIMED_OUT handling | Timeout is recorded without assuming termination |
| EC-UT-028 | Verify historical snapshot preservation | Previous lifecycle observations remain available |

The complete transition matrix must be tested, including all permitted and prohibited transitions.

### 6.3 Scheduling and priorities

| ID | Test | Expected result |
|---|---|---|
| EC-UT-029 | Schedule one eligible execution | Execution is selected |
| EC-UT-030 | Schedule multiple eligible executions | Scheduling follows configured priority rules |
| EC-UT-031 | Schedule executions with equal priority | Tie-breaking is deterministic |
| EC-UT-032 | Schedule an execution with unmet dependencies | Execution remains pending |
| EC-UT-033 | Schedule an execution while scheduling is paused | No new execution starts |
| EC-UT-034 | Resume scheduling | Eligible executions can proceed |
| EC-UT-035 | Reach the global concurrency limit | Additional executions are not started |
| EC-UT-036 | Reach a project concurrency limit | Project limit is respected |
| EC-UT-037 | Verify CRITICAL priority under resource exhaustion | Resource limits are not bypassed |
| EC-UT-038 | Verify scheduling during Emergency Stop | New executions are blocked according to platform policy |
| EC-UT-039 | Verify approval preconditions | Execution does not start before required approval is resolved |

Scheduling must not bypass WorkflowCoordinator readiness, authorization, approval requirements or resource constraints.

### 6.4 Resource coordination

| ID | Test | Expected result |
|---|---|---|
| EC-UT-040 | Reserve resources for an eligible execution | ResourceManager is called |
| EC-UT-041 | Reservation succeeds | Execution can proceed to RESERVED |
| EC-UT-042 | Reservation fails | Execution is not started |
| EC-UT-043 | Workspace preparation fails after reservation | Execution does not start and reservation is reconciled |
| EC-UT-044 | Execution completes successfully | Reservation is released when safe |
| EC-UT-045 | Execution fails and termination is confirmed | Reservation is released |
| EC-UT-046 | Execution times out but process may remain active | Reservation is retained |
| EC-UT-047 | Cancellation is requested but not confirmed | Reservation is retained |
| EC-UT-048 | Reservation release fails | Failure is recorded and reconciliation is required |
| EC-UT-049 | Release is requested more than once | No inconsistent resource state is created |
| EC-UT-050 | Verify ResourceManager ownership | ExecutionController does not calculate or independently manage global budgets |

### 6.5 Workspace coordination

| ID | Test | Expected result |
|---|---|---|
| EC-UT-051 | Prepare a valid workspace | WorkspaceManager is invoked |
| EC-UT-052 | Workspace preparation succeeds | Execution can proceed |
| EC-UT-053 | Workspace preparation fails | Adapter is not started |
| EC-UT-054 | Execution completes | Workspace finalization is requested |
| EC-UT-055 | Execution outcome is uncertain | Workspace is not destructively finalized |
| EC-UT-056 | Workspace finalization fails | Failure is recorded for reconciliation |
| EC-UT-057 | Verify WorkspaceManager ownership | ExecutionController does not create or delete workspaces independently |

### 6.6 Adapter execution

| ID | Test | Expected result |
|---|---|---|
| EC-UT-058 | Start a valid execution | Adapter receives the correct request |
| EC-UT-059 | Adapter starts successfully | Operation reference is persisted |
| EC-UT-060 | Adapter startup fails | Execution failure is recorded |
| EC-UT-061 | Adapter returns an invalid reference | Controlled failure |
| EC-UT-062 | Adapter reports successful completion | Execution becomes SUCCEEDED |
| EC-UT-063 | Adapter reports non-zero exit code | Execution becomes FAILED |
| EC-UT-064 | Adapter reports an unknown state | Execution outcome remains uncertain |
| EC-UT-065 | Verify adapter isolation | Docker-specific types do not leak into public contracts |
| EC-UT-066 | Verify one adapter start per execution | No duplicate process is started |

### 6.7 Monitoring and timeout

| ID | Test | Expected result |
|---|---|---|
| EC-UT-067 | Inspect a running execution | Current state is updated |
| EC-UT-068 | Inspect a completed execution | Terminal state is recorded |
| EC-UT-069 | Inspect a failed execution | Failure is recorded |
| EC-UT-070 | Reach timeout boundary | Timeout is detected |
| EC-UT-071 | Timeout followed by confirmed termination | Termination is recorded and resources can be reconciled |
| EC-UT-072 | Timeout followed by uncertain termination | Outcome remains uncertain |
| EC-UT-073 | Adapter inspection fails | No false completion is reported |
| EC-UT-074 | Repeated monitoring of the same state | No duplicate or invalid transitions occur |

### 6.8 Cancellation

| ID | Test | Expected result |
|---|---|---|
| EC-UT-075 | Cancel a pending execution | Execution is cancelled without starting |
| EC-UT-076 | Cancel a running execution | Adapter termination is requested |
| EC-UT-077 | Adapter confirms termination | Execution becomes CANCELLED |
| EC-UT-078 | Adapter does not confirm termination | Execution remains CANCELLING or UNKNOWN |
| EC-UT-079 | Termination request fails | Actual observed state is preserved |
| EC-UT-080 | Cancel an already completed execution | No false cancellation is reported |
| EC-UT-081 | Repeat cancellation request | Operation is idempotent |
| EC-UT-082 | Cancel while startup is in progress | No duplicate or uncontrolled process is started |
| EC-UT-083 | Verify resource handling during cancellation | Resources are released only when safe |

### 6.9 Persistence and query behavior

| ID | Test | Expected result |
|---|---|---|
| EC-UT-084 | Persist a new execution | Snapshot is saved |
| EC-UT-085 | Retrieve an existing execution | Correct snapshot is returned |
| EC-UT-086 | Retrieve an unknown execution | None is returned |
| EC-UT-087 | Retrieve an execution result | Correct result is returned |
| EC-UT-088 | Query an execution without a result | None is returned |
| EC-UT-089 | List executions by task | Correct records are returned |
| EC-UT-090 | List executions by project | Correct records are returned |
| EC-UT-091 | List executions by status | Correct records are returned |
| EC-UT-092 | Simulate persistence failure | Controlled failure is produced |
| EC-UT-093 | Simulate concurrent stale update | Stale update is rejected |
| EC-UT-094 | Verify historical execution records | Previous attempts remain unchanged |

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

### 7.3 Dependency port contracts

Verify that compatible ResourceManager and WorkspaceManager implementations satisfy the contracts consumed by ExecutionController.

Tests must cover:

- Successful operations.
- Rejected operations.
- Idempotent repeated requests where required.
- Persistence and reconciliation behavior.
- Controlled errors.
- Uncertain outcomes.

These tests must not redefine the owning components' public interfaces.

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

Docker tests must not depend on external registries or internet access during ordinary execution. Use prebuilt local test images.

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

### 11.2 Interruption scenarios

Simulate interruption at each relevant boundary:

1. After execution record creation.
2. After resource reservation.
3. After workspace preparation.
4. Before adapter startup.
5. During adapter startup.
6. After process startup but before operation reference persistence.
7. During execution.
8. After process termination but before result persistence.
9. During resource release.
10. During workspace finalization.

For each scenario, verify:

- Persisted state is consistent or explicitly uncertain.
- Recovery inspects external state when required.
- Duplicate execution is avoided.
- Resource and workspace reconciliation is performed by their owning components.
- No false success or confirmed cancellation is reported.

### 11.3 Uncertain outcomes

Explicitly verify:

- `UNKNOWN` is not treated as successful completion.
- `UNKNOWN` is not treated as confirmed termination.
- `TIMED_OUT` does not automatically imply process termination.
- A cancellation request does not imply cancellation completion.
- An unavailable adapter does not imply that the process has stopped.
- An uncertain previous execution blocks a potentially duplicating retry.
- Manual or policy-driven reconciliation does not rewrite historical observations.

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

A retry must never be inferred merely from a missing result or a timeout.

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

Additional security tests must verify:

- Environment variables are filtered in diagnostics.
- Execution output is subject to controlled storage and access.
- Commands and arguments are passed without unintended shell interpretation.
- Workspace mounts follow configured isolation boundaries.
- Resource limits are applied by the execution infrastructure.
- Error messages do not expose internal stack traces, credentials or sensitive paths.

## 14. Event and Observability Tests

Where ExecutionController publishes events through the platform Event Log or Transactional Outbox, verify:

- Events contain the correct `execution_id`.
- Events contain the appropriate `task_id`, `project_id` and `correlation_id`.
- Event schemas and versions are valid.
- State changes and corresponding event publication are consistent.
- Duplicate event delivery does not cause duplicate execution starts.
