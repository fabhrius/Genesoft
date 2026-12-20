# Tool Manager Test Strategy

**Project:** AI-Software-Development-Team  
**Document ID:** TEST-TM-001  
**Version:** 0.1  
**Date:** 2026-12-19  
**Status:** Initial test strategy

---

## 1. Purpose

This document defines the test strategy for the ToolManager component.

The objective is to verify that the ToolManager:

- Executes only invocations delegated through the authorized platform boundary.
- Resolves the exact tool and contract version.
- Validates input and output contracts.
- Executes tools through the correct adapters.
- Produces normalized execution results.
- Handles synchronous and asynchronous operations correctly.
- Supports status queries and cancellation requests.
- Persists operation state reliably.
- Handles timeouts and uncertain outcomes safely.
- Recovers interrupted operations without unsafe automatic retries.
- Preserves the responsibility boundaries established by the platform architecture.

## 2. Testing Principles

The test strategy follows these principles:

1. Test component responsibilities independently.
2. Verify interfaces through contract tests.
3. Test integrations with realistic infrastructure boundaries.
4. Verify authorization boundaries at system level.
5. Explicitly test failure and uncertain execution scenarios.
6. Verify asynchronous state transitions.
7. Test recovery after process interruption.
8. Avoid coupling tests to implementation details that may change.
9. Ensure that security constraints are tested, not merely documented.
10. Use deterministic tests wherever possible.

## 3. Test Levels

The ToolManager requires the following test levels:

| Level | Purpose |
|---|---|
| Unit | Verify individual classes and internal behavior |
| Contract | Verify compatibility between definitions, adapters and interfaces |
| Integration | Verify interactions with application services and persistence |
| System | Verify the complete agent-to-tool execution flow |
| Security | Verify access boundaries and safe execution |
| Recovery | Verify behavior after interruptions and uncertain outcomes |

## 4. Test Doubles

The following test doubles are proposed.

### 4.1 FakeToolRegistry

Provides deterministic tool definitions and adapters.

It must support:

- Registered tools.
- Missing tools.
- Unsupported contract versions.
- Missing implementations.
- Multiple contract versions.
- Invalid registry configurations.

### 4.2 FakeToolAdapter

Simulates tool implementations.

It must support:

- Successful synchronous execution.
- Successful asynchronous execution.
- Controlled failures.
- Input and output validation failures.
- Timeouts.
- Cancellation.
- Uncertain outcomes.
- Idempotent and non-idempotent behavior.

### 4.3 FakeToolExecutionRepository

Simulates operation persistence.

It must support:

- Saving operations.
- Retrieving operations.
- Updating operation state.
- Optimistic concurrency conflicts.
- Finding non-terminal operations.
- Simulated persistence failures.

### 4.4 FakeApplicationService

Provides controlled application behavior for integration and unit tests.

It should allow verification that business rules remain in application services rather than being duplicated in adapters.

## 5. Unit Tests

### 5.1 Invocation boundary and resolution

| ID | Test | Expected result |
|---|---|---|
| TM-UT-001 | Execute a valid authorized invocation | Invocation is accepted |
| TM-UT-002 | Resolve a registered tool | Correct definition is returned |
| TM-UT-003 | Resolve an unknown tool | `TOOL_NOT_FOUND` |
| TM-UT-004 | Resolve an unsupported contract version | `TOOL_VERSION_UNSUPPORTED` |
| TM-UT-005 | Resolve a tool with multiple versions | Exact requested version is selected |
| TM-UT-006 | Attempt implicit version fallback | No fallback occurs |
| TM-UT-007 | Resolve an unavailable adapter | `TOOL_IMPLEMENTATION_UNAVAILABLE` |
| TM-UT-008 | Verify authorization decision reference propagation | Reference remains available for tracing |
| TM-UT-009 | Verify ToolManager does not make authorization decisions | No authorization policy is executed |
| TM-UT-010 | Verify one invocation per execute call | Only one invocation is processed |

### 5.2 Input and output validation

| ID | Test | Expected result |
|---|---|---|
| TM-UT-011 | Execute with valid input | Input validation succeeds |
| TM-UT-012 | Execute with missing required input | `TOOL_INPUT_INVALID` |
| TM-UT-013 | Execute with incorrect input type | `TOOL_INPUT_INVALID` |
| TM-UT-014 | Execute with unexpected input field | Behavior follows declared schema |
| TM-UT-015 | Execute with valid output | Output validation succeeds |
| TM-UT-016 | Execute with invalid output | `TOOL_OUTPUT_INVALID` |
| TM-UT-017 | Verify schema validation does not mutate input | Original request remains unchanged |
| TM-UT-018 | Verify output normalization | Result follows `ToolResult` contract |

### 5.3 Synchronous execution

| ID | Test | Expected result |
|---|---|---|
| TM-UT-019 | Execute a successful synchronous tool | `SUCCESS` result |
| TM-UT-020 | Execute a tool that raises a controlled exception | Normalized failure |
| TM-UT-021 | Execute a tool that raises an unexpected exception | Safe normalized failure |
| TM-UT-022 | Verify correct adapter invocation | Expected adapter is called |
| TM-UT-023 | Verify tool call identifier propagation | Original `tool_call_id` is preserved |
| TM-UT-024 | Verify contract version propagation | Exact version reaches the adapter |

### 5.4 Asynchronous execution

| ID | Test | Expected result |
|---|---|---|
| TM-UT-025 | Start an asynchronous operation | Operation is created |
| TM-UT-026 | Verify initial operation status | `PENDING` |
| TM-UT-027 | Start asynchronous execution | Status changes to `RUNNING` |
| TM-UT-028 | Complete asynchronous execution | Status becomes `COMPLETED` |
| TM-UT-029 | Fail asynchronous execution | Status becomes `FAILED` |
| TM-UT-030 | Query an existing operation | Current snapshot is returned |
| TM-UT-031 | Query an unknown operation | `TOOL_OPERATION_NOT_FOUND` |
| TM-UT-032 | Verify operation identifier propagation | Correct `operation_id` is returned |
| TM-UT-033 | Verify historical ToolResult immutability | Earlier result remains unchanged |
| TM-UT-034 | Verify operation snapshot version changes | Version increments on valid updates |

### 5.5 Timeout and cancellation

| ID | Test | Expected result |
|---|---|---|
| TM-UT-035 | Execute a tool that exceeds its timeout | Timeout is reported |
| TM-UT-036 | Verify timeout does not imply confirmed termination | Operation is not marked `CANCELLED` |
| TM-UT-037 | Request supported cancellation | Request is delegated |
| TM-UT-038 | Request unsupported cancellation | `TOOL_CANCELLATION_UNSUPPORTED` |
| TM-UT-039 | Verify accepted cancellation request | `CANCEL_REQUESTED` or corresponding accepted state |
| TM-UT-040 | Verify confirmed cancellation | `CANCELLED` |
| TM-UT-041 | Verify uncertain cancellation | Outcome remains uncertain |
| TM-UT-042 | Cancel an already completed operation | No false cancellation is reported |

### 5.6 Persistence and concurrency

| ID | Test | Expected result |
|---|---|---|
| TM-UT-043 | Persist a new operation | Operation is saved |
| TM-UT-044 | Retrieve a persisted operation | Correct snapshot is returned |
| TM-UT-045 | Update an operation using the current version | Update succeeds |
| TM-UT-046 | Update using an outdated version | `TOOL_CONCURRENCY_CONFLICT` |
| TM-UT-047 | Find non-terminal operations | Only eligible operations are returned |
| TM-UT-048 | Simulate persistence failure | Controlled failure is produced |

### 5.7 Idempotency and recovery behavior

| ID | Test | Expected result |
|---|---|---|
| TM-UT-049 | Execute an idempotent tool | Declared behavior is preserved |
| TM-UT-050 | Execute a non-idempotent tool | No automatic duplicate execution |
| TM-UT-051 | Execute a conditionally idempotent tool | Required conditions are respected |
| TM-UT-052 | Simulate uncertain outcome | Operation is marked or retained as uncertain |
| TM-UT-053 | Recover an uncertain non-idempotent operation | No blind replay |
| TM-UT-054 | Verify recovery decision uses tool characteristics | Appropriate recovery path is selected |

### 5.8 Registry and architectural boundaries

| ID | Test | Expected result |
|---|---|---|
| TM-UT-055 | Register duplicate tool name and version | Registry rejects invalid configuration |
| TM-UT-056 | Register a definition with an invalid schema | Registry validation fails |
| TM-UT-057 | Register a definition referencing a missing adapter | Configuration validation fails |
| TM-UT-058 | Verify adapter delegates business behavior | Application service is invoked |
| TM-UT-059 | Verify adapter does not own authorization policy | No duplicated authorization logic exists |

## 6. Contract Tests

Contract tests verify that each registered tool implementation conforms to its declared definition.

For every registered tool and contract version, verify:

- Definition is resolvable.
- Input schema is valid.
- Output schema is valid.
- Adapter exists.
- Adapter accepts the expected invocation contract.
- Adapter produces a valid `ToolResult`.
- Declared asynchronous behavior is supported.
- Declared cancellation behavior is supported.
- Declared idempotency characteristics are consistent with the implementation.

Every registered tool version must have contract tests.

A contract test failure must prevent the corresponding tool version from being accepted as a valid platform registration.

## 7. Integration Tests

Integration tests verify the interaction between ToolManager and its dependencies.

| ID | Test | Expected result |
|---|---|---|
| TM-IT-001 | Execute a tool backed by an application service | Correct service is invoked |
| TM-IT-002 | Execute a tool backed by an infrastructure adapter | Correct integration is invoked |
| TM-IT-003 | Persist an asynchronous operation | Operation survives repository reload |
| TM-IT-004 | Update operation state | Persisted state is consistent |
| TM-IT-005 | Query operation after persistence | Correct snapshot is returned |
| TM-IT-006 | Request cancellation through an adapter | Cancellation result is propagated |
| TM-IT-007 | Simulate repository failure | Controlled error is produced |
| TM-IT-008 | Simulate adapter failure | Error is normalized |
| TM-IT-009 | Verify application business rules | Rules are enforced by application services |
| TM-IT-010 | Verify structured execution logging | Relevant identifiers and outcomes are recorded |

## 8. System Tests

System tests verify the complete execution path across platform components.

| ID | Test | Expected result |
|---|---|---|
| TM-ST-001 | Agent requests a valid tool | Request reaches ToolManager through authorized flow |
| TM-ST-002 | Agent requests an unknown tool | Request is rejected before execution |
| TM-ST-003 | Agent requests an unsupported contract version | Request is rejected |
| TM-ST-004 | Orchestrator rejects authorization | ToolManager is not invoked |
| TM-ST-005 | Orchestrator authorizes invocation | ToolManager executes it |
| TM-ST-006 | Execute multiple authorized invocations | Each invocation is delegated individually |
| TM-ST-007 | Reject a batch due to batch-level admissibility | No partial execution occurs |
| TM-ST-008 | One invocation in an accepted batch fails | Other invocations retain their independent outcomes |
| TM-ST-009 | Asynchronous operation completes | Agent can retrieve its final outcome through the platform |
| TM-ST-010 | Verify LLM tool-message handling | Serialization remains outside ToolManager |

## 9. Security Tests

| ID | Test | Expected result |
|---|---|---|
| TM-SEC-001 | Attempt direct agent access to ToolManager internals | Access is prevented |
| TM-SEC-002 | Attempt to construct a trusted invocation from agent-controlled data | Trusted boundary is preserved |
| TM-SEC-003 | Attempt execution without Orchestrator delegation | Invocation is rejected at the platform boundary |
| TM-SEC-004 | Attempt to modify authorization decision reference | Modification is prevented or detected |
| TM-SEC-005 | Query an operation from an unauthorized context | Access is denied |
| TM-SEC-006 | Cancel an operation from an unauthorized context | Request is denied |
| TM-SEC-007 | Supply malicious or malformed input | Validation prevents unsafe execution |
| TM-SEC-008 | Produce an exception containing sensitive information | Sensitive information is not exposed |
| TM-SEC-009 | Inspect execution logs | No credentials or secrets are present |
| TM-SEC-010 | Attempt to use tool category as authorization | No authorization is granted by category alone |

## 10. Recovery Tests

Recovery tests verify behavior when the platform or external execution mechanism is interrupted.

| ID | Test | Expected result |
|---|---|---|
| TM-REC-001 | Restart with a pending operation | Operation is detected |
| TM-REC-002 | Restart with a running operation | Operation is inspected |
| TM-REC-003 | Recover an operation confirmed as completed externally | Completion is reconciled |
| TM-REC-004 | Recover an operation confirmed as failed externally | Failure is reconciled |
| TM-REC-005 | Recover an operation with unknown external outcome | Operation remains uncertain |
| TM-REC-006 | Recover a non-idempotent operation with uncertain outcome | No automatic replay |
| TM-REC-007 | Recover an idempotent operation | Recovery follows explicit safe execution guarantees |
| TM-REC-008 | Recover an operation whose adapter is unavailable | Operation is not silently discarded |
| TM-REC-009 | Simulate persistence interruption during state update | Consistency is preserved or conflict is detected |
| TM-REC-010 | Recover an operation requiring intervention | Operation is exposed for controlled intervention |

## 11. Batch Boundary Tests

Although ToolManager does not own batch execution, its boundary with the Orchestrator must be tested.

The following rules apply:

- Batch-level validation and authorization belong to the Orchestrator.
- The Orchestrator validates the entire batch before delegating individual invocations.
- If batch admissibility fails, no invocation is executed.
- After acceptance, each invocation is sent individually to ToolManager.
- Each execution has an independent outcome.
- There is no global transaction or automatic rollback across tools.

Tests must verify that ToolManager does not introduce an alternative batch-processing or batch-authorization mechanism.

## 12. Coverage Targets

The initial coverage targets are:

| Metric | Target |
|---|---:|
| Statement coverage | 90% |
| Branch coverage | 85% |
| Error category coverage | 100% |
| Operation state transition coverage | 100% |
| Registered tool contract coverage | 100% |

Coverage percentages are indicators, not substitutes for meaningful assertions.

Critical security, authorization-boundary, recovery and uncertain-outcome scenarios must be tested explicitly.

## 13. Test Directory Structure

Proposed test organization:

```text
tests/
└── tool_manager/
    ├── unit/
    │   ├── test_tool_manager.py
    │   ├── test_tool_registry.py
    │   ├── test_tool_execution_service.py
    │   ├── test_input_validation.py
    │   ├── test_output_validation.py
    │   ├── test_async_operations.py
    │   ├── test_cancellation.py
    │   └── test_recovery.py
    │
    ├── contract/
    │   ├── test_tool_definitions.py
    │   └── test_tool_adapters.py
    │
    ├── integration/
    │   ├── test_application_service_adapter.py
    │   ├── test_execution_repository.py
    │   └── test_operation_lifecycle.py
    │
    ├── system/
    │   ├── test_agent_tool_execution.py
    │   └── test_orchestrator_tool_flow.py
    │
    ├── security/
    │   ├── test_execution_boundary.py
    │   ├── test_operation_access.py
    │   └── test_sensitive_data.py
    │
    └── recovery/
        ├── test_interrupted_operations.py
        └── test_uncertain_outcomes.py
```

The final directory structure may be adapted to the platform's established testing conventions.

## 14. Acceptance Criteria

The ToolManager implementation is considered ready for its initial release when:

1. All critical unit tests pass.
2. All registered tool definitions pass contract tests.
3. Integration tests verify application service delegation and persistence.
4. System tests verify the complete authorized execution flow.
5. Security tests confirm that agents cannot bypass the Orchestrator.
6. Asynchronous operations can be queried and tracked.
7. Cancellation requests are represented accurately.
8. Timeouts and uncertain outcomes are handled without blind retries.
9. Recovery tests verify safe handling of interrupted operations.
10. No business rules or authorization policies are duplicated inside adapters.
11. The implementation meets the agreed coverage targets or documents justified exceptions.

## 15. Related Documents

- `tool-manager-design.md`
- `tool-manager-interface.md`
- `agent-contracts.md`
- `orchestrator-design.md`
- `orchestrator-interface.md`
- `agent-manager-design.md`
- `ADR-005-tool-authorization-and-execution.md`

## 16. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-19 | Initial test strategy |