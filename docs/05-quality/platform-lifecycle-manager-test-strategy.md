# PlatformLifecycleManager — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** `docs/05-quality/platform-lifecycle-manager-test-strategy.md`  
**Version:** 0.1  
**Date:** 2026-12-21  
**Status:** Approved  
**Related documents:**
- `docs/03-architecture/platform-lifecycle-manager-design.md`
- `docs/04-specifications/platform-lifecycle-manager-interface.md`

---

## 1. Purpose

This document defines the testing strategy for `PlatformLifecycleManager`.

It establishes the test levels, scenarios, fixtures, test doubles, verification criteria and quality requirements necessary to validate the component.

The strategy focuses on verifying that PlatformLifecycleManager:

- Coordinates platform startup, recovery and shutdown correctly.
- Preserves component ownership and dependency boundaries.
- Validates component registration and dependency graphs.
- Evaluates platform readiness accurately.
- Supports safe degraded operation.
- Coordinates admission restrictions through Orchestrator.
- Observes Emergency Stop without acquiring authority over it.
- Handles partial completion and unknown outcomes safely.
- Persists lifecycle state and survives process restarts.
- Enforces idempotency and concurrency rules.
- Integrates correctly with the shared Event Infrastructure.
- Produces useful diagnostics without exposing sensitive information.

The tests must validate both successful behavior and the platform's ability to remain safe when operations fail or their outcomes cannot be established.

## 2. Testing Principles

### 2.1 Contract-driven testing

Tests must derive expected behavior from the approved architecture and interface specification.

The tests must not introduce new lifecycle responsibilities or redefine component contracts.

### 2.2 Component ownership

PlatformLifecycleManager must coordinate component lifecycle operations through `ComponentLifecyclePort`.

Tests must verify that it does not:

- Access component repositories directly.
- Modify component-owned persistence.
- Reimplement component recovery rules.
- Release resource reservations independently.
- Clean workspaces independently.
- Modify secret delivery state.
- Reconcile provider requests.
- Resume workflows or executions automatically.

### 2.3 Fail-safe behavior

When an outcome is uncertain, the platform must preserve the uncertainty.

Tests must verify that timeouts and missing responses never become false evidence of successful initialization, recovery, shutdown or cleanup.

### 2.4 Deterministic tests

Unit and integration tests must use controlled test doubles.

They must not depend on:

- Real LLM providers.
- External network services.
- Docker availability.
- Real production secrets.
- Machine-specific paths.
- Uncontrolled timing.
- Real user interaction.

Infrastructure integration tests may use local test infrastructure where explicitly required.

### 2.5 No implementation leakage

Tests should validate public behavior and defined internal contracts.

They must not depend unnecessarily on private methods, internal class layouts or implementation-specific details.

### 2.6 Isolation

Every test must have isolated persistence, component registrations, lifecycle state and event records.

Test execution must not modify production configuration or user data.

## 3. Test Levels

The test strategy uses six levels:

| Level | Purpose |
|---|---|
| Unit tests | Validate individual rules, transitions, coordinators and evaluators. |
| Component tests | Validate PlatformLifecycleManager using controlled component adapters. |
| Persistence tests | Validate lifecycle state persistence, atomicity and restart recovery. |
| Integration tests | Validate interaction with Orchestrator, Event Infrastructure and platform services. |
| Failure and recovery tests | Validate partial completion, uncertainty and safe recovery. |
| End-to-end tests | Validate complete platform lifecycle scenarios using a controlled local environment. |

The majority of behavioral coverage should be achieved through unit and component tests.

End-to-end tests must remain focused on a small number of representative lifecycle scenarios.

## 4. Test Architecture

### 4.1 Recommended test organization

```text
tests/
├── unit/
│   └── platform_lifecycle_manager/
│       ├── test_state_transitions.py
│       ├── test_lifecycle_requests.py
│       ├── test_component_registry.py
│       ├── test_dependency_validation.py
│       ├── test_startup_coordinator.py
│       ├── test_recovery_coordinator.py
│       ├── test_shutdown_coordinator.py
│       ├── test_readiness_evaluator.py
│       ├── test_idempotency.py
│       └── test_error_translation.py
│
├── component/
│   └── platform_lifecycle_manager/
│       ├── test_startup.py
│       ├── test_recovery.py
│       ├── test_shutdown.py
│       ├── test_degraded_operation.py
│       ├── test_emergency_stop.py
│       ├── test_admission_control.py
│       ├── test_diagnostics.py
│       └── test_operation_concurrency.py
│
├── persistence/
│   └── platform_lifecycle_manager/
│       ├── test_lifecycle_state_repository.py
│       ├── test_operation_persistence.py
│       ├── test_atomic_concurrency.py
│       ├── test_restart_recovery.py
│       └── test_persistence_failures.py
│
├── integration/
│   └── platform_lifecycle_manager/
│       ├── test_orchestrator_integration.py
│       ├── test_event_infrastructure_integration.py
│       ├── test_configuration_integration.py
│       ├── test_component_lifecycle_adapters.py
│       └── test_platform_readiness.py
│
├── recovery/
│   └── platform_lifecycle_manager/
│       ├── test_interrupted_startup.py
│       ├── test_interrupted_recovery.py
│       ├── test_interrupted_shutdown.py
│       ├── test_unknown_component_outcomes.py
│       └── test_recovery_after_restart.py
│
└── e2e/
    └── platform_lifecycle_manager/
        ├── test_platform_startup.py
        ├── test_platform_degraded_startup.py
        ├── test_platform_recovery.py
        └── test_platform_shutdown.py
```

The final directory structure may follow the repository's established test organization.

The structure above is a logical grouping, not a requirement to create every directory immediately.

## 5. Test Doubles and Fixtures

### 5.1 FakeComponentLifecyclePort

A reusable fake component adapter must support:

- Configurable initialization result.
- Configurable recovery result.
- Configurable readiness report.
- Configurable shutdown result.
- Configurable operation delay.
- Simulated exceptions.
- Simulated timeouts.
- Unknown outcomes.
- Recorded method invocations.
- Recorded invocation order.
- Per-operation correlation identifiers.

The fake must allow tests to inspect which operations were requested and in which order.

It must not silently simulate success when a result has not been configured.

### 5.2 FakeComponentLifecycleRegistry

Supports:

- Explicit component registration.
- Duplicate identifier detection.
- Missing dependency detection.
- Circular dependency detection.
- Initialization ordering.
- Recovery ordering.
- Shutdown ordering.

### 5.3 FakeLifecycleStateRepository

Supports:

- Current platform state.
- Lifecycle operation persistence.
- Operation retrieval.
- Active operation retrieval.
- Simulated persistence failures.
- Simulated concurrent updates.
- Restart simulation.

### 5.4 FakeEventPublisher

Supports:

- Recording published event types and payloads.
- Simulating successful publication.
- Simulating publication failure.
- Verifying correlation identifiers.
- Verifying that sensitive information is absent.

It must follow the shared EventPublisher contract.

It must not implement a second event-processing mechanism.

### 5.5 FakeEmergencyStopStatusPort

Supports:

- Emergency Stop active.
- Emergency Stop inactive.
- Status retrieval failure.
- Status changing between evaluations.

It must be read-only.

### 5.6 FakePlatformAdmissionControlPort

Supports:

- Successful admission restriction.
- Rejected restriction.
- Restriction timeout.
- Readiness reporting.
- Simulated Orchestrator errors.
- Recorded calls and arguments.

The fake must not expose any method for clearing Emergency Stop.

### 5.7 Standard fixtures

The test suite should provide reusable fixtures for:

- A platform with all mandatory components available.
- A platform with optional components unavailable.
- A platform with one unavailable capability.
- A platform with unresolved recovery requirements.
- A platform with Emergency Stop active.
- A platform with an interrupted lifecycle operation.
- A platform with an unknown component outcome.
- A platform with conflicting concurrent requests.

The component set used by these fixtures must be explicitly declared in each test scenario. It must not assume that an illustrative component list is the final production dependency graph.

## 6. Unit Tests

### 6.1 Platform lifecycle state transitions

Verify every supported transition and reject invalid transitions.

Required scenarios:

| ID | Scenario | Expected result |
|---|---|---|
| PLM-UT-001 | STOPPED → STARTING | Accepted. |
| PLM-UT-002 | STARTING → RECOVERING | Accepted when recovery is required. |
| PLM-UT-003 | STARTING → READY | Accepted when recovery is not required and readiness is satisfied. |
| PLM-UT-004 | RECOVERING → READY | Accepted when all required conditions are satisfied. |
| PLM-UT-005 | RECOVERING → DEGRADED | Accepted when safe restricted operation is possible. |
| PLM-UT-006 | STARTING → FAILED | Accepted after confirmed critical failure. |
| PLM-UT-007 | RECOVERING → FAILED | Accepted after confirmed critical failure. |
| PLM-UT-008 | READY → STOPPING | Accepted. |
| PLM-UT-009 | DEGRADED → STOPPING | Accepted. |
| PLM-UT-010 | STOPPING → STOPPED | Accepted only after shutdown completion conditions are satisfied. |
| PLM-UT-011 | READY → STARTING | Rejected without a valid lifecycle transition procedure. |
| PLM-UT-012 | STOPPED → RECOVERING | Rejected. |
| PLM-UT-013 | STOPPING → READY | Rejected without a valid recovery procedure. |
| PLM-UT-014 | UNKNOWN component outcome | Must not permit a transition that assumes successful completion. |

The transition model must be centralized and consistently applied.

### 6.2 Lifecycle request validation

Verify:

- Missing operation identifiers are rejected.
- Missing idempotency keys are rejected.
- Missing correlation identifiers are rejected.
- Invalid timestamps are rejected.
- Invalid environment values are rejected according to configuration contracts.
- Invalid target component identifiers are rejected.
- Empty recovery reasons are rejected.
- Invalid shutdown deadlines are rejected.
- Reusing an idempotency key with different request data is rejected.

The tests must distinguish request validation errors from component execution failures.

### 6.3 Component registry

Required scenarios:

| ID | Scenario | Expected result |
|---|---|---|
| PLM-UT-020 | Register valid component | Registration succeeds. |
| PLM-UT-021 | Register duplicate component ID | Rejected. |
| PLM-UT-022 | Register dependency that does not exist | Dependency validation fails. |
| PLM-UT-023 | Register self-dependency | Dependency validation fails. |
| PLM-UT-024 | Register circular initialization dependencies | Validation fails. |
| PLM-UT-025 | Register circular recovery dependencies | Validation fails. |
| PLM-UT-026 | Register circular shutdown dependencies | Validation fails. |
| PLM-UT-027 | Retrieve registered component | Correct descriptor returned. |
| PLM-UT-028 | Retrieve unknown component | `None` returned. |
| PLM-UT-029 | List components | All registered components returned. |
| PLM-UT-030 | Validate independent components | Valid graph. |

The registry must not become operational when its required dependency graph is invalid.

### 6.4 Dependency ordering

Verify:

- Dependencies initialize before their dependents.
- Recovery follows the declared recovery dependency graph.
- Shutdown respects the declared shutdown dependency graph.
- Independent components may be processed in a deterministic order.
- The same graph always produces a valid ordering.
- A dependency failure prevents dependent initialization when the dependency is mandatory for that component.
- A component that does not depend on the failed component can still be evaluated independently when safe.

The tests must not assume that initialization, recovery and shutdown share the same dependency ordering.

### 6.5 ReadinessEvaluator

Required scenarios:

| ID | Scenario | Expected result |
|---|---|---|
| PLM-UT-040 | All required components ready | READY. |
| PLM-UT-041 | Mandatory component unavailable | NOT_READY. |
| PLM-UT-042 | Optional component unavailable | DEGRADED if remaining operation is safe. |
| PLM-UT-043 | Component reports unknown state | Affected capabilities unavailable. |
| PLM-UT-044 | Required dependency unavailable | Dependent capability unavailable. |
| PLM-UT-045 | Unresolved requirement affects one capability | Only affected capability restricted when safe. |
| PLM-UT-046 | Unresolved requirement affects mandatory safety dependency | NOT_READY. |
| PLM-UT-047 | Emergency Stop active | Emergency Stop reported independently. |
| PLM-UT-048 | No safe capability remains | NOT_READY. |
| PLM-UT-049 | Capability restriction has no valid reason | Assessment rejected or marked invalid. |
| PLM-UT-050 | Duplicate capability declarations | Normalized or rejected according to contract. |

Readiness must not be calculated by simply counting available components.

It must account for capability dependencies and safety requirements.

### 6.6 Idempotency

Verify:

- Same key and same request returns the existing operation.
- Same key and different request is rejected.
- Repeated request while operation is running does not start another operation.
- Repeated request after completion returns the persisted result.
- Repeated request after confirmed failure returns the recorded failure.
- Repeated request after unknown outcome does not blindly repeat component operations.
- Different keys cannot bypass the single-active-operation rule.

### 6.7 Error translation

Verify that:

- Component errors become safe platform errors.
- Persistence failures are reported using the appropriate error category.
- Dependency errors are distinguishable from initialization errors.
- Emergency Stop conditions are distinguishable from ordinary readiness failures.
- Infrastructure exceptions do not leak through the public interface.
- Error messages do not include secrets or sensitive paths.

## 7. Component Tests — Startup

### 7.1 Successful startup

Scenario:

1. Platform begins in `STOPPED`.
2. Configuration validation succeeds.
3. Infrastructure checks succeed.
4. Component dependency graph is valid.
5. Components initialize in dependency order.
6. No component requires recovery.
7. Readiness evaluation returns `READY`.

Expected:

- Platform enters `READY`.
- Operation status is `COMPLETED`.
- All component initialization outcomes are recorded.
- Admission restrictions are reported through Orchestrator.
- No component is initialized more than once for the same logical operation.
- Startup events are published through the shared Event Infrastructure.

### 7.2 Startup requiring recovery

Scenario:

1. Components initialize successfully.
2. One or more components report that recovery is required.
3. Platform enters `RECOVERING`.
4. Component recovery is coordinated.
5. Readiness is reevaluated.

Expected:

- Platform does not enter `READY` before recovery completes.
- Component recovery results are recorded.
- Unresolved requirements remain visible.
- Interrupted workflows and executions are not resumed automatically.

### 7.3 Configuration validation failure

Expected:

- Startup does not proceed to normal component initialization.
- Platform does not become ready.
- A structured configuration error is recorded.
- Sensitive configuration values are not included in diagnostics.
- The operation is marked failed when the failure is confirmed.

### 7.4 Infrastructure failure

Verify:

- A mandatory infrastructure dependency failure prevents affected initialization.
- Optional infrastructure failures can produce degraded operation only where safe.
- Dependent components are not initialized against unavailable mandatory dependencies.
- Independent components may be evaluated without violating safety.
- Readiness accurately reflects the resulting restrictions.

### 7.5 Component initialization failure

Required scenarios:

- First component fails.
- Component fails after earlier components initialized successfully.
- A dependency fails.
- A dependent component is not initialized.
- An independent component remains eligible for initialization.
- Initialization result is unknown.
- Initialization times out.
- Persistence fails after a component reports successful initialization.

Expected:

- Partial initialization is recorded.
- The platform never reports full readiness prematurely.
- Initialized components are not assumed to have been rolled back.
- Recovery requirements are preserved.
- No unsafe compensating shutdown or cleanup is inferred.

### 7.6 Admission restriction failure

If Orchestrator cannot confirm the required admission restriction:

- Startup must not proceed as if new work were safely blocked.
- The operation must remain incomplete or fail according to the confirmed outcome.
- The platform must not advertise readiness that depends on the restriction.
- The failure must be visible in diagnostics.

## 8. Component Tests — Recovery

### 8.1 Successful recovery

Scenario:

1. Platform has an incomplete lifecycle operation.
2. Platform enters `RECOVERING`.
3. Required components are identified.
4. Recovery is invoked in dependency order.
5. All required components report successful recovery.
6. Readiness is reevaluated.

Expected:

- Recovery operation is completed.
- Platform enters `READY` or `DEGRADED` according to the assessment.
- Component-owned recovery outcomes are preserved.
- No business operation is resumed automatically.

### 8.2 Recovery not required

Verify that:

- Components can report `NOT_REQUIRED`.
- No unnecessary recovery method is invoked when the component contract explicitly permits that determination.
- The platform records the result.
- Readiness is still evaluated.

### 8.3 Recovery requiring human intervention

Verify:

- `INTERVENTION_REQUIRED` is preserved.
- The associated `RecoveryRequirement` is recorded.
- Affected capabilities remain restricted.
- Diagnostics identify the intervention requirement.
- The platform does not invent an automatic recovery action.
- Orchestrator remains the authority for operational decisions.

### 8.4 Recovery failure

Verify:

- Confirmed component failure is recorded.
- Dependent components are not recovered prematurely.
- Independent recovery may proceed only where safe.
- The platform does not report `READY` when mandatory recovery remains incomplete.
- The operation result accurately reflects partial completion.

### 8.5 Unknown recovery outcome

Required scenarios:

- Component recovery times out.
- Component returns `UNKNOWN`.
- Component response is lost after the operation may have completed.
- Process restarts while recovery is running.
- Persisted component outcome conflicts with the latest authoritative component report.

Expected:

- The result remains `UNKNOWN` until reconciled.
- No blind retry occurs.
- The component's own recovery mechanism is responsible for resolving its state.
- Affected capabilities remain restricted.
- Lifecycle diagnostics preserve the uncertainty.

### 8.6 Scoped recovery

Verify:

- Only requested components are directly targeted.
- Required dependencies are still evaluated.
- Unknown component identifiers are rejected.
- A scoped request cannot bypass a mandatory unresolved platform condition.
- The final readiness assessment considers all relevant components, not only the requested subset.

## 9. Component Tests — Shutdown

### 9.1 Successful shutdown

Scenario:

1. Platform is `READY` or `DEGRADED`.
2. New work admission is restricted through Orchestrator.
3. Active operations are handled according to their component policies.
4. Components close in dependency-safe order.
5. All required shutdown results are confirmed.

Expected:

- Platform enters `STOPPED`.
- Operation status is `COMPLETED`.
- Component shutdown outcomes are persisted.
- Shutdown events are published.
- No component-owned state is deleted by PlatformLifecycleManager.

### 9.2 Active operations

Verify that PlatformLifecycleManager:

- Requests the appropriate component shutdown behavior.
- Does not terminate processes independently.
- Does not release resources independently.
- Does not delete workspaces independently.
- Does not revoke secret deliveries independently.
- Does not assume cancellation has completed merely because it was requested.

### 9.3 Shutdown timeout

Verify:

- Deadline expiration does not imply successful shutdown.
- Unresolved component operations remain recorded.
- Platform does not enter `STOPPED` prematurely.
- Operation status is `INCOMPLETE` or `UNKNOWN`, according to available evidence.
- Restart recovery can identify the incomplete shutdown.

### 9.4 Partial shutdown failure

Verify:

- Completed component shutdown results remain recorded.
- Failed components are identified.
- Components that remain active are not falsely reported as stopped.
- The platform does not claim clean shutdown.
- A later recovery operation can inspect the persisted outcome.

### 9.5 Repeated shutdown request

Verify idempotent behavior for:

- Same key while shutdown is running.
- Same key after successful shutdown.
- Same key after incomplete shutdown.
- Different key while a conflicting shutdown is active.

## 10. Emergency Stop Tests

### 10.1 Emergency Stop active during startup

Verify:

- Emergency Stop is observed.
- PlatformLifecycleManager does not clear or deactivate it.
- Startup does not advertise operational readiness that would bypass the condition.
- Orchestrator restrictions remain effective.
- Readiness reports the condition.

### 10.2 Emergency Stop active during recovery

Verify:

- Recovery preserves Emergency Stop restrictions.
- Component recovery may proceed only when permitted by the established operational policies.
- No interrupted business work resumes.
- The platform does not infer user confirmation.

### 10.3 Emergency Stop becomes active during lifecycle operation

Verify:

- The platform observes the changed status.
- Relevant readiness and admission restrictions are reevaluated.
- No subsequent operation bypasses Orchestrator.
- Existing lifecycle operation outcomes remain accurately recorded.

### 10.4 Emergency Stop status unavailable

Verify:

- A status retrieval failure is not interpreted as Emergency Stop inactive.
- The platform applies fail-safe behavior.
- Operations requiring a confirmed safety status do not proceed unsafely.
- Diagnostics identify the inability to establish the status.

### 10.5 Authority boundary

Verify structurally and behaviorally that:

- PlatformLifecycleManager has no Emergency Stop activation method.
- PlatformLifecycleManager has no Emergency Stop deactivation method.
- PlatformLifecycleManager has no method to approve Emergency Stop recovery.
- Only the established Orchestrator procedure can perform the authorized recovery.

## 11. Orchestrator Admission-Control Tests

Verify:

- Startup requests the required admission restriction.
- Recovery requests the required admission restriction.
- Shutdown requests the required admission restriction.
- Admission restriction failure prevents unsafe progression.
- Readiness assessments are reported through the defined port.
- PlatformLifecycleManager does not make authorization decisions.
- PlatformLifecycleManager does not bypass Orchestrator restrictions.
- A readiness assessment cannot independently authorize an agent, tool or execution.

The integration tests must use the actual Orchestrator contract or a faithful test adapter.

## 12. Persistence Tests

### 12.1 LifecycleStateRepository

Verify:

- Initial platform state can be retrieved.
- Lifecycle operations can be persisted.
- Operations can be retrieved by identifier.
- Active operations can be identified.
- Platform state updates are persisted.
- Operation updates preserve identity and correlation.
- Invalid state transitions are rejected by the owning lifecycle logic.

### 12.2 Atomicity

Verify:

- Operation creation and active-operation protection are atomic.
- Concurrent requests cannot create conflicting active lifecycle operations.
- Failed persistence does not produce an unrecorded successful operation.
- Partial persistence is recoverable.
- Optimistic or database-level concurrency conflicts are handled explicitly.

### 12.3 Restart recovery

Simulate process termination at the following points:

- After operation creation.
- After entering `STARTING`.
- After configuration validation.
- After partial component initialization.
- After entering `RECOVERING`.
- During component recovery.
- After partial component recovery.
- After entering `STOPPING`.
- During component shutdown.
- After component shutdown but before final platform-state persistence.

Expected:

- The latest persisted operation is discoverable.
- Incomplete operations are not silently marked completed.
- Component-owned recovery is invoked where required.
- Unknown outcomes remain unknown.
- Readiness is reevaluated before operational admission.
- No automatic business-work resumption occurs.

### 12.4 Persistence failure

Verify:

- Operation creation failure prevents lifecycle execution from proceeding unsafely.
- Failure to persist a transition is surfaced.
- Failure to persist final results does not produce false success.
- The system can identify an operation whose outcome may have become unknown.
- Sensitive data is not persisted.

## 13. Concurrency Tests

### 13.1 Conflicting lifecycle requests

Run concurrent requests for:

- Startup and startup.
- Startup and recovery.
- Startup and shutdown.
- Recovery and recovery.
- Recovery and shutdown.
- Shutdown and shutdown.

Expected:

- At most one conflicting lifecycle operation is active.
- Equivalent idempotent requests return the same operation identity.
- Conflicting requests are rejected or safely coordinated.
- No duplicate component invocation occurs for the same logical operation.
- Persistence remains consistent.

### 13.2 Cross-process concurrency

Where the application can run in more than one process, tests must verify that database-level concurrency control prevents conflicting lifecycle operations across processes.

A process-local lock is insufficient.

### 13.3 Concurrent readiness evaluation

Verify that:

- Concurrent evaluations do not corrupt persisted state.
- Each assessment uses a coherent set of component reports.
- A stale assessment cannot overwrite a newer lifecycle state without concurrency validation.
- Emergency Stop changes are not silently discarded.

## 14. Event Infrastructure Integration Tests

### 14.1 Event publication

Verify publication of the applicable lifecycle event types:

- `PLATFORM_STARTUP_STARTED`
- `PLATFORM_STARTUP_COMPLETED`
- `PLATFORM_STARTUP_FAILED`
- `PLATFORM_RECOVERY_STARTED`
- `PLATFORM_RECOVERY_COMPLETED`
- `PLATFORM_RECOVERY_REQUIRED`
- `PLATFORM_READINESS_CHANGED`
- `PLATFORM_DEGRADED`
- `PLATFORM_SHUTDOWN_STARTED`
- `PLATFORM_SHUTDOWN_COMPLETED`
- `PLATFORM_SHUTDOWN_INCOMPLETE`

Tests must verify that events are published only when their corresponding lifecycle conditions are reached.

### 14.2 Event payload validation

Verify:

- Event contract version is present.
- Operation identity is correct.
- Correlation identifier is preserved.
- Timestamp is valid.
- Component identity is present where applicable.
- Payloads contain sanitized outcomes.
- No secret values or encryption keys are present.
- No sensitive physical paths are exposed.

### 14.3 Event publication failure

Verify:

- Lifecycle state remains authoritative.
- Publication failure is handled through the shared Event Infrastructure.
- PlatformLifecycleManager does not create a separate Outbox.
- Event publication failure is distinguishable from lifecycle operation failure.
- A successful shutdown is not falsely reported as incomplete solely because event delivery has not yet completed, provided the shared Event Infrastructure has durably accepted the publication intent according to its contract.

### 14.4 Duplicate event delivery

Verify that lifecycle event consumers can use the event identity and existing Event Infrastructure guarantees to handle duplicate delivery.

PlatformLifecycleManager must not claim exactly-once delivery.

## 15. Diagnostics and Security Tests

### 15.1 Diagnostics completeness

Verify that diagnostics can identify:

- Current platform state.
- Current or last lifecycle operation.
- Operation type and stage.
- Component outcomes.
- Recovery requirements.
- Capability restrictions.
- Relevant errors.
- Correlation identifiers.

### 15.2 Sensitive information protection

Use synthetic secrets and sensitive values in test inputs.

Verify that none appear in:

- Lifecycle snapshots.
- Persisted operation metadata.
- Error messages.
- Event payloads.
- Diagnostic snapshots.
- Structured logs.

Include tests for accidental leakage through nested component error messages.

### 15.3 Authorization boundaries

Verify:

- Agents cannot invoke privileged lifecycle operations directly.
- Untrusted callers cannot bypass trusted platform entry points.
- Component readiness does not grant authorization.
- Lifecycle operation identifiers are not treated as authorization tokens.
- Recovery requirements do not grant permission to execute corrective actions.

### 15.4 Diagnostic sanitization

Verify that component diagnostic references expose only approved diagnostic information.

They must not reveal internal credentials, secret values, database connections or sensitive physical paths.

## 16. Integration Tests

### 16.1 Configuration Management

Verify:

- Startup requests configuration validation through the established interface.
- Invalid configuration prevents unsafe startup.
- Effective configuration is not modified by PlatformLifecycleManager.
- Environment restrictions are respected.
- Secret values are not copied into lifecycle contexts or diagnostics.

### 16.2 Component lifecycle adapters

For each component that participates in startup, recovery or shutdown, verify that its adapter:

- Implements the declared `ComponentLifecyclePort`.
- Uses the component's public contracts.
- Preserves component ownership.
- Reports unknown outcomes accurately.
- Does not expose internal persistence.
- Does not duplicate another component's recovery logic.

The initial integration suite should include representative adapters for:

- Event Infrastructure.
- ResourceManager.
- WorkspaceManager.
- SecretManager.
- ArtifactRepository.
- GitService.
- LLMService.
- AgentManager.
- ExecutionController.

The final list must follow the approved component registration and dependency configuration.

### 16.3 Full readiness integration

Verify that the platform's readiness assessment correctly combines:

- Component readiness.
- Dependency availability.
- Recovery requirements.
- Capability restrictions.
- Emergency Stop status.

The assessment must remain consistent with Orchestrator's admission restrictions.

## 17. Failure Injection and Recovery Matrix

The following scenarios must be included in the failure-injection suite.

| Failure | Required behavior |
|---|---|
| Configuration validation unavailable | Startup cannot claim readiness. |
| Mandatory infrastructure unavailable | Affected startup is blocked. |
| Component initialization failure | Partial progress is persisted. |
| Component initialization timeout | Outcome remains uncertain. |
| Recovery method failure | Component recovery failure is recorded. |
| Recovery method timeout | No blind retry. |
| Shutdown method failure | Platform cannot claim clean shutdown. |
| Shutdown timeout | Unresolved operations remain visible. |
| Lifecycle repository unavailable | No false persisted success. |
| Event publication failure | Shared Event Infrastructure handles publication recovery. |
| Admission restriction rejected | Unsafe progression is prevented. |
| Emergency Stop status unavailable | Fail-safe behavior. |
| Process termination during startup | Restart recovery identifies incomplete operation. |
| Process termination during recovery | Component-owned recovery reconciles state. |
| Process termination during shutdown | Platform does not assume clean shutdown. |
| Concurrent lifecycle requests | No conflicting operations execute. |
| Component dependency missing | Registry validation fails. |
| Component dependency cycle | Registry validation fails. |

Failure injection must be deterministic and repeatable.

## 18. End-to-End Test Scenarios

### 18.1 Normal platform lifecycle

1. Start the platform.
2. Validate configuration.
3. Initialize registered components.
4. Complete any required recovery.
5. Evaluate readiness.
6. Verify `READY`.
7. Request shutdown.
8. Verify admission restriction.
9. Close components.
10. Verify `STOPPED`.

Expected: startup and shutdown complete with consistent persisted state.

### 18.2 Degraded startup

1. Start the platform.
2. Make an optional component unavailable.
3. Initialize independent components.
4. Evaluate capability restrictions.
5. Verify `DEGRADED`.
6. Verify unaffected capabilities remain available.
7. Verify restricted capabilities cannot bypass Orchestrator controls.

Expected: safe partial operation with explicit restrictions.

### 18.3 Recovery after interrupted startup

1. Start the platform.
2. Interrupt the process after partial component initialization.
3. Restart the application.
4. Load the incomplete lifecycle operation.
5. Coordinate component recovery.
6. Reevaluate readiness.
7. Verify that no interrupted business operation resumes automatically.

Expected: safe recovery with preserved component ownership.

### 18.4 Recovery with unknown execution outcome

1. Start the platform.
2. Simulate an interrupted execution whose termination is unknown.
3. Restart the application.
4. Recover platform lifecycle state.
5. Verify that ExecutionController retains ownership of reconciliation.
6. Verify that resource and workspace restrictions remain consistent.
7. Verify that PlatformLifecycleManager does not infer termination.

Expected: uncertainty is preserved until authoritative evidence is available.

### 18.5 Shutdown with unresolved operation

1. Start the platform.
2. Simulate an active operation.
3. Request shutdown.
4. Allow the shutdown deadline to expire.
5. Verify the component reports incomplete or unknown shutdown.
6. Verify platform state does not become `STOPPED`.
7. Restart and recover lifecycle state.

Expected: no false clean shutdown.

### 18.6 Emergency Stop during operation

1. Start the platform.
2. Activate Emergency Stop through the authorized Orchestrator mechanism.
3. Verify PlatformLifecycleManager observes the condition.
4. Verify readiness and admission restrictions.
5. Request recovery.
6. Verify Emergency Stop remains active.
7. Verify no work resumes without the established explicit confirmation procedure.

Expected: lifecycle coordination respects Emergency Stop ownership.

## 19. Test Data and Environment

### 19.1 Test data

Use synthetic component identifiers, operation identifiers, correlation identifiers and diagnostic values.

Do not use production credentials or real secret values.

### 19.2 SQLite

Persistence tests should use isolated temporary SQLite databases.

At least one test group must exercise actual SQLite transaction and concurrency behavior rather than relying exclusively on an in-memory fake.

### 19.3 Filesystem

The PlatformLifecycleManager tests should not require direct workspace filesystem access.

Workspace behavior must be tested through the WorkspaceManager contract.

### 19.4 Time control

Tests should use a controllable clock or equivalent deterministic time source where timestamps and deadlines affect behavior.

Avoid relying on arbitrary sleep durations to simulate timeouts.

### 19.5 Environment isolation

Tests must run in an isolated environment and must not depend on production environment configuration.

## 20. Coverage Requirements

The initial quality target is:

| Area | Target |
|---|---:|
| Lifecycle state transitions | 100% |
| Dependency validation and ordering | 100% |
| Idempotency rules | 100% |
| Readiness safety rules | 100% |
| Emergency Stop authority boundaries | 100% |
| Unknown and timeout handling | 100% |
| Critical lifecycle error paths | 100% |
| Overall statement coverage | At least 90% |
| Overall branch coverage | At least 85% |

Coverage percentages are minimum targets, not proof of correctness.

The following behaviors require explicit tests regardless of aggregate coverage:

- No automatic resumption of interrupted work.
- No false interpretation of timeout as termination.
- No false clean shutdown.
- No Emergency Stop authority escalation.
- No conflicting active lifecycle operations.
- No readiness based on unknown component state.
- No direct component repository access.
- No secret leakage.

## 21. Test Execution Strategy

### 21.1 During development

Run:

1. Unit tests for the modified contract or coordinator.
2. Component tests for the affected lifecycle operation.
3. Relevant persistence tests.
4. Relevant integration tests.

### 21.2 Before approval

Run:

1. Complete unit suite.
2. Complete component suite.
3. Persistence and concurrency tests.
4. Failure-injection and recovery tests.
5. Integration tests.
6. End-to-end lifecycle tests.
7. Coverage validation.

### 21.3 Regression requirements

Changes to PlatformLifecycleManager must not weaken tests or invariants belonging to:

- Orchestrator.
- Event Infrastructure.
- ExecutionController.
- ResourceManager.
- WorkspaceManager.
- SecretManager.
- Configuration Management.
- LLMService.
- AgentManager.
- ArtifactRepository.
- GitService.

The existing component test suites remain authoritative for their internal behavior.

PlatformLifecycleManager tests validate coordination and integration, not duplicate component test coverage.

## 22. Acceptance Criteria

PlatformLifecycleManager is eligible for implementation acceptance when:

1. All mandatory lifecycle state transitions are validated.
2. Component dependency graphs are validated and ordered correctly.
3. Startup coordinates initialization and recovery safely.
4. Recovery preserves component ownership.
5. Shutdown cannot report clean completion without sufficient evidence.
6. Readiness accurately reflects mandatory dependencies and capability restrictions.
7. Degraded operation is explicit and safe.
8. Emergency Stop remains under Orchestrator authority.
9. Admission restrictions are coordinated through Orchestrator.
10. Lifecycle operations are idempotent.
11. Conflicting lifecycle operations cannot execute concurrently.
12. Lifecycle metadata survives process restart.
13. Unknown outcomes remain explicit.
14. Event publication uses the shared Event Infrastructure.
15. Diagnostics are useful and sanitized.
16. No automatic resumption of interrupted business work occurs.
17. Required coverage targets are achieved.
18. All critical failure-injection and recovery scenarios pass.

## 23. Architectural Invariants Under Test

The test suite must continuously protect these invariants:

1. PlatformLifecycleManager coordinates platform lifecycle; it does not own component domain state.
2. Components own their internal initialization, recovery and shutdown.
3. Startup does not imply readiness.
4. Recovery does not imply automatic resumption of work.
5. Unknown outcomes remain uncertain until reconciled by the responsible component.
6. Readiness is capability-specific.
7. Degraded operation must be explicit and safe.
8. Emergency Stop remains independent of platform lifecycle state.
9. Only Orchestrator can authorize Emergency Stop recovery.
10. PlatformLifecycleManager cannot bypass Orchestrator authorization.
11. Lifecycle operations are idempotent and restart-tolerant.
12. Conflicting lifecycle operations cannot execute concurrently.
13. No global transaction is assumed across components.
14. The shared Event Infrastructure is used for lifecycle events.
15. Lifecycle metadata does not duplicate component-owned persistent state.
16. A timeout does not prove termination or cleanup.
17. Platform readiness does not replace operation-level authorization.

---

## 24. Test Strategy Summary

The test strategy validates PlatformLifecycleManager as a platform-level coordination component.

The highest-priority testing areas are:

- Dependency-aware startup and shutdown.
- Component-owned recovery.
- Capability-specific readiness.
- Safe degraded operation.
- Orchestrator admission-control integration.
- Emergency Stop authority boundaries.
- Idempotency and persistent concurrency control.
- Restart recovery.
- Unknown outcomes and timeouts.
- Shared Event Infrastructure integration.

The test suite must prove not only that normal lifecycle operations work, but also that the platform remains safe when operations are interrupted, dependencies fail or external outcomes cannot be established.

This strategy provides the quality baseline for implementing and validating `PlatformLifecycleManager`.