# ResourceManager — Test Strategy

**Project:** AI-Software-Development-Team  
**Document:** ResourceManager Test Strategy  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-21  
**Destination:** `docs/05-quality/resource-manager-test-strategy.md`

---

## 1. Purpose

This document defines the test strategy for the `ResourceManager` component.

It establishes the verification approach for the architecture and public contracts defined in:

- `docs/03-architecture/resource-manager-design.md`
- `docs/04-specifications/resource-manager-interface.md`

The strategy focuses on ensuring that ResourceManager:

- Maintains consistent resource accounting.
- Prevents resource over-allocation.
- Reserves multiple resource dimensions atomically.
- Handles concurrent reservation requests safely.
- Implements idempotent reservation and release operations.
- Preserves uncertain reservation outcomes.
- Releases resources only when safe.
- Recovers reservation state after platform interruption.
- Coordinates infrastructure enforcement without taking ownership of process lifecycle.
- Preserves traceability and persistence consistency.

ResourceManager is a critical platform component because an accounting error may allow executions to consume resources that are not actually available.

The tests must therefore prioritize safety invariants and failure scenarios, not only successful operations.

## 2. Testing Principles

The test strategy follows these principles:

1. **Invariant-driven testing:** Tests must verify resource accounting invariants under normal and exceptional conditions.
2. **Deterministic tests:** Unit tests must not depend on real time, external infrastructure or uncontrolled concurrency.
3. **Atomicity verification:** Multi-dimensional reservations must succeed completely or leave accounting unchanged.
4. **Concurrency verification:** Simultaneous operations must not over-allocate resources.
5. **Idempotency verification:** Repeated operations must not duplicate or reverse accounting changes.
6. **Uncertainty preservation:** Unknown outcomes must never be interpreted as confirmed release.
7. **Recovery verification:** Persisted reservations must remain consistent after interruption and restart.
8. **Contract verification:** Public implementations must conform to the approved interface.
9. **Boundary verification:** ResourceManager must not assume responsibilities owned by ExecutionController, Orchestrator or WorkspaceManager.
10. **Failure injection:** Persistence, infrastructure and event-publication failures must be explicitly tested.
11. **Traceability:** Important operations must preserve reservation, execution and correlation identifiers.
12. **Security:** Diagnostics and errors must not expose secrets or unrestricted infrastructure information.

## 3. Test Scope

### 3.1 Included

The tests cover:

- Public request validation.
- Resource dimensions and canonical units.
- Resource requirements.
- Required and optional allocations.
- Resource budget validation.
- Safety margins.
- Availability calculations.
- Reservation lifecycle.
- Reservation identity and association.
- Atomic multi-dimensional allocation.
- Concurrent reservation requests.
- Idempotency.
- Release validation.
- Release uncertainty.
- Reservation queries.
- Budget and availability queries.
- Persistence and optimistic concurrency.
- Transactional Outbox integration.
- Resource enforcement coordination.
- Resource usage observations.
- Recovery and reconciliation.
- Diagnostics and structured logging.
- Security and architectural boundaries.
- Integration with ExecutionController.

### 3.2 Excluded

The following are outside this component's test scope:

- Execution scheduling algorithms.
- Task readiness and workflow transitions.
- Agent invocation and lifecycle.
- LLM provider quotas.
- Workspace creation and deletion.
- Docker process lifecycle.
- Distributed resource scheduling.
- Kubernetes orchestration.
- Cloud resource provisioning.
- Automatic autoscaling.

These responsibilities belong to their respective components.

## 4. Test Levels

### 4.1 Unit tests

Verify individual domain rules and internal services using controlled dependencies.

Examples:

- Resource vector validation.
- Budget calculations.
- Required resource availability.
- Optional resource allocation.
- Reservation state transitions.
- Idempotency decisions.
- Release eligibility.
- Accounting calculations.

Unit tests must not require SQLite, Docker or operating-system resource inspection.

### 4.2 Contract tests

Verify that ResourceManager implementations conform to the public interface.

Contract tests must cover:

- Request and result structures.
- Reservation operations.
- Release operations.
- Query operations.
- Controlled error behavior.
- Idempotency semantics.
- Uncertain outcomes.
- Immutability expectations.

The same contract suite should be reusable for alternative implementations.

### 4.3 Integration tests

Verify interactions between ResourceManager internal services and real persistence infrastructure.

Examples:

- Atomic reservation and accounting updates.
- SQLite transactions.
- Optimistic concurrency.
- Transactional Outbox consistency.
- Reservation recovery.
- Budget configuration changes.

### 4.4 Infrastructure integration tests

Verify the integration with the initial Docker-based resource enforcement infrastructure.

These tests must use controlled containers and must not depend on production resources.

### 4.5 Component integration tests

Verify ResourceManager interactions with ExecutionController and other authorized platform consumers.

These tests must validate ownership boundaries and the end-to-end reservation lifecycle.

## 5. Test Fixtures and Test Doubles

The test environment should provide reusable fixtures.

### 5.1 FakeResourceBudgetRepository

Simulates budget persistence.

It must support:

- Saving budget snapshots.
- Retrieving the current budget.
- Retrieving a specific budget version.
- Updating the current budget version.
- Simulating missing configuration.
- Simulating invalid configuration.
- Simulating persistence failures.
- Simulating concurrent updates.

### 5.2 FakeReservationRepository

Simulates reservation persistence.

It must support:

- Creating reservations.
- Retrieving reservations by identifier.
- Retrieving reservations by idempotency identity.
- Updating reservation status.
- Listing reservations by status.
- Listing reservations by execution identifier.
- Optimistic concurrency conflicts.
- Simulated duplicate records.
- Persistence failures.
- Reloading persisted state after restart.

### 5.3 FakeResourceUsageProvider

Simulates observed resource usage.

It must support:

- Returning valid measurements.
- Returning zero usage.
- Returning measurements above expected limits.
- Returning incomplete measurements.
- Returning unavailable measurements.
- Simulating measurement failures.
- Returning observations with controlled timestamps.

Observed usage must remain separate from reserved capacity in all tests.

### 5.4 FakeResourceEnforcementAdapter

Simulates infrastructure resource enforcement.

It must support:

- Accepting valid CPU and memory limits.
- Rejecting invalid limits.
- Reporting successful enforcement.
- Reporting enforcement failure.
- Returning uncertain enforcement outcomes.
- Simulating infrastructure unavailability.
- Inspecting previously applied limits.
- Repeating an enforcement request safely.

### 5.5 FakeExecutionStateProvider

Provides execution state information for reconciliation.

It must support:

- Confirmed active execution.
- Confirmed successful termination.
- Confirmed failed termination.
- Confirmed cancellation.
- Unknown execution state.
- Missing execution records.
- Unavailable execution information.

A missing record must not automatically be interpreted as proof of termination.

### 5.6 FakeClock

Provides deterministic time control.

It must support:

- Returning a controlled current timestamp.
- Advancing time.
- Reproducing timestamp ordering.
- Testing stale observations.
- Testing reservation lifecycle timestamps.

Tests must not depend on arbitrary sleep intervals.

### 5.7 Test Resource Budgets

Reusable test budgets should include:

- A budget with sufficient capacity.
- A budget with exactly enough capacity for one reservation.
- A budget with insufficient capacity.
- A budget with zero capacity in one dimension.
- A budget with safety margins.
- A budget with several independent dimensions.
- An invalid budget where a safety margin exceeds configured capacity.

Tests should use small integer quantities to make expected accounting results explicit.

## 6. Unit Tests

### 6.1 Resource dimension and quantity validation

| ID | Test | Expected result |
|---|---|---|
| RM-UT-001 | Create a vector with valid CPU quantity | Accepted |
| RM-UT-002 | Create a vector with valid memory quantity | Accepted |
| RM-UT-003 | Create a vector with valid storage quantity | Accepted |
| RM-UT-004 | Create a vector with valid container count | Accepted |
| RM-UT-005 | Create a vector with valid concurrency count | Accepted |
| RM-UT-006 | Submit a negative resource quantity | Rejected |
| RM-UT-007 | Submit an unsupported resource dimension | Rejected |
| RM-UT-008 | Submit an invalid quantity type | Rejected |
| RM-UT-009 | Submit a non-integral canonical quantity | Rejected |
| RM-UT-010 | Submit an empty vector | Handled according to request validation rules |
| RM-UT-011 | Verify canonical CPU unit interpretation | No implicit unit conversion occurs |
| RM-UT-012 | Verify canonical memory unit interpretation | Quantity is interpreted as bytes |
| RM-UT-013 | Verify canonical storage unit interpretation | Quantity is interpreted as bytes |
| RM-UT-014 | Verify immutable resource vector behavior | External mutation cannot change stored values |
| RM-UT-015 | Verify zero quantity normalization | Accounting remains consistent |

### 6.2 Resource requirements validation

| ID | Test | Expected result |
|---|---|---|
| RM-UT-016 | Submit valid required requirements | Accepted |
| RM-UT-017 | Submit valid optional requirements | Accepted |
| RM-UT-018 | Submit an invalid required quantity | Rejected |
| RM-UT-019 | Submit an invalid optional quantity | Rejected |
| RM-UT-020 | Submit the same dimension as required and optional | Rejected |
| RM-UT-021 | Submit an empty required vector | Accepted only when explicitly permitted |
| RM-UT-022 | Submit an optional vector without available budget | Optional allocation is omitted |
| RM-UT-023 | Submit an optional vector that is fully available | Optional allocation is granted |
| RM-UT-024 | Submit an optional vector that is only partially available | Entire optional vector is omitted |
| RM-UT-025 | Verify allocation does not exceed requested quantities | Invariant preserved |

### 6.3 Budget validation and calculation

| ID | Test | Expected result |
|---|---|---|
| RM-UT-026 | Load a valid budget | Budget snapshot is produced |
| RM-UT-027 | Load a budget with zero safety margin | Effective capacity equals configured capacity |
| RM-UT-028 | Load a budget with a valid safety margin | Effective capacity is calculated correctly |
| RM-UT-029 | Safety margin exceeds configured capacity | Budget is rejected |
| RM-UT-030 | Configured capacity is negative | Budget is rejected |
| RM-UT-031 | Budget omits a required managed dimension | Handled according to explicit configuration validation rules |
| RM-UT-032 | Budget version changes | New version is identifiable |
| RM-UT-033 | Retrieve a budget snapshot | Snapshot remains immutable |
| RM-UT-034 | Physical capacity exceeds configured budget | Configured budget is not increased |
| RM-UT-035 | Physical capacity is unavailable | Configured accounting remains valid |

For every resource dimension:

`effective_capacity = configured_capacity - safety_margin`

The calculation must never produce negative effective capacity.

### 6.4 Availability and accounting calculations

| ID | Test | Expected result |
|---|---|---|
| RM-UT-036 | No reservations exist | Available capacity equals effective capacity |
| RM-UT-037 | One reservation exists | Reserved and available quantities are correct |
| RM-UT-038 | Multiple reservations exist | Quantities are aggregated correctly |
| RM-UT-039 | Reservation is RELEASED | Its allocation is excluded from reserved capacity |
| RM-UT-040 | Reservation is REJECTED | It does not consume capacity |
| RM-UT-041 | Reservation is UNKNOWN | Capacity remains conservatively accounted for |
| RM-UT-042 | Reservation is RELEASE_PENDING | Capacity is not prematurely returned |
| RM-UT-043 | Multiple resource dimensions are accounted for | Each dimension is calculated independently |
| RM-UT-044 | Reserved quantity equals effective capacity | Available capacity is zero |
| RM-UT-045 | Attempt to calculate negative availability | Accounting inconsistency is detected |
| RM-UT-046 | Recalculate accounting from persisted reservations | Result matches authoritative accounting |
| RM-UT-047 | Verify invariant across all dimensions | Reserved plus available equals effective capacity |

### 6.5 Reservation request validation

| ID | Test | Expected result |
|---|---|---|
| RM-UT-048 | Submit a valid reservation request | Validation succeeds |
| RM-UT-049 | Submit an empty execution identifier | Rejected |
| RM-UT-050 | Submit an invalid project identifier | Rejected when provided |
| RM-UT-051 | Submit missing requirements | Rejected |
| RM-UT-052 | Submit an empty idempotency key | Rejected |
| RM-UT-053 | Submit an empty correlation identifier | Rejected |
| RM-UT-054 | Submit invalid resource quantities | Rejected |
| RM-UT-055 | Submit unsupported resource dimensions | Rejected |
| RM-UT-056 | Verify request immutability | Original request remains unchanged |
| RM-UT-057 | Verify reservation identity preservation | Execution and project references are retained |

### 6.6 Reservation allocation rules

| ID | Test | Expected result |
|---|---|---|
| RM-UT-058 | Reserve resources within available budget | Reservation succeeds |
| RM-UT-059 | Reserve exactly the available capacity | Reservation succeeds |
| RM-UT-060 | Request more than available capacity | Reservation is rejected |
| RM-UT-061 | Required CPU is available but required memory is unavailable | Entire reservation is rejected |
| RM-UT-062 | Required memory is available but required CPU is unavailable | Entire reservation is rejected |
| RM-UT-063 | Required resources are available and optional resources are available | Both vectors are allocated |
| RM-UT-064 | Required resources are available but optional resources are unavailable | Required allocation succeeds; optional allocation is omitted |
| RM-UT-065 | Optional resources are only partially available | Entire optional vector is omitted |
| RM-UT-066 | Reservation is rejected | Reserved accounting remains unchanged |
| RM-UT-067 | Reservation succeeds | Accounting is updated exactly once |
| RM-UT-068 | Reservation includes multiple dimensions | All mandatory dimensions are allocated atomically |
| RM-UT-069 | Reservation is evaluated against a stale budget version | Operation uses a consistent current budget or returns a controlled conflict |
| RM-UT-070 | Verify successful allocation snapshot | Effective allocation matches the granted quantities |

### 6.7 Reservation lifecycle

| ID | Test | Expected result |
|---|---|---|
| RM-UT-071 | Create a new reservation | Initial state follows the defined operation lifecycle |
| RM-UT-072 | Confirm successful allocation | Status becomes RESERVED |
| RM-UT-073 | Reject an unavailable reservation | Status becomes REJECTED |
| RM-UT-074 | Request release of a valid reservation | Status may become RELEASE_PENDING |
| RM-UT-075 | Confirm safe release | Status becomes RELEASED |
| RM-UT-076 | Reservation outcome cannot be established | Status becomes UNKNOWN |
| RM-UT-077 | Attempt invalid state transition | Rejected |
| RM-UT-078 | Attempt to release a REJECTED reservation | Controlled result; accounting unchanged |
| RM-UT-079 | Attempt to release an already RELEASED reservation | Idempotent result |
| RM-UT-080 | Attempt to release an UNKNOWN reservation without reconciliation | Release is not confirmed |
| RM-UT-081 | Verify reservation identity across transitions | Reservation identifier remains unchanged |
| RM-UT-082 | Verify historical allocation preservation | Original allocation is not rewritten |

### 6.8 Idempotency

| ID | Test | Expected result |
|---|---|---|
| RM-UT-083 | Repeat an equivalent reservation request with the same key | Existing reservation outcome is returned |
| RM-UT-084 | Repeat a reservation after successful allocation | No additional capacity is consumed |
| RM-UT-085 | Repeat a rejected reservation with the same key | Original operation outcome is preserved |
| RM-UT-086 | Reuse a reservation key with different requirements | Idempotency conflict |
| RM-UT-087 | Reuse a reservation key with a different execution identity | Idempotency conflict |
| RM-UT-088 | Repeat an equivalent release request | Existing release outcome is returned |
| RM-UT-089 | Repeat release after confirmed release | Accounting is not modified again |
| RM-UT-090 | Reuse release key with different reservation identity | Idempotency conflict |
| RM-UT-091 | Retry after an uncertain reservation outcome | Existing operation is resolved or returned as uncertain; no duplicate allocation |
| RM-UT-092 | Retry after an uncertain release outcome | No second accounting decrement occurs |

The implementation must define and test a stable request fingerprint.

### 6.9 Release validation and safety

| ID | Test | Expected result |
|---|---|---|
| RM-UT-093 | Release a confirmed reservation with valid evidence | Release can proceed |
| RM-UT-094 | Release a nonexistent reservation | Controlled not-found result |
| RM-UT-095 | Release using a different execution identifier | Rejected |
| RM-UT-096 | Release without required evidence | Rejected |
| RM-UT-097 | Release with unsupported evidence type | Rejected |
| RM-UT-098 | Release while execution is confirmed active | Rejected or deferred |
| RM-UT-099 | Release while execution outcome is unknown | Resources remain accounted for |
| RM-UT-100 | Release after confirmed termination | Release succeeds |
| RM-UT-101 | Release when infrastructure observation is unavailable | Uncertainty is preserved |
| RM-UT-102 | Release request fails before persistence | Existing reservation remains unchanged |
| RM-UT-103 | Release persistence succeeds but response is lost | Retry does not release twice |
| RM-UT-104 | Verify release accounting | Capacity is returned exactly once |

Release evidence must be validated through trusted platform or infrastructure information. A caller-provided reference alone must not be considered proof of termination.

### 6.10 Query operations

| ID | Test | Expected result |
|---|---|---|
| RM-UT-105 | Retrieve an existing reservation | Correct snapshot returned |
| RM-UT-106 | Retrieve an unknown reservation | Controlled not-found result |
| RM-UT-107 | Retrieve reservation status | Correct status returned |
| RM-UT-108 | Retrieve status for unknown reservation | Controlled not-found result |
| RM-UT-109 | Query all availability dimensions | All managed dimensions returned |
| RM-UT-110 | Query selected availability dimensions | Only requested dimensions returned |
| RM-UT-111 | Query an unsupported dimension | Controlled validation error |
| RM-UT-112 | Retrieve current budget | Effective budget returned |
| RM-UT-113 | Query budget including safety margin | Snapshot includes safety margin |
| RM-UT-114 | Query budget excluding safety margin | Snapshot follows the specified query semantics |
| RM-UT-115 | Verify availability query does not reserve resources | Accounting remains unchanged |
| RM-UT-116 | Verify query snapshots are immutable | External mutation cannot alter stored state |

### 6.11 Resource usage monitoring

| ID | Test | Expected result |
|---|---|---|
| RM-UT-117 | Retrieve valid usage observations | Measurements are recorded |
| RM-UT-118 | Retrieve incomplete measurements | Incomplete observation is identified |
| RM-UT-119 | Retrieve unavailable measurements | Controlled diagnostic condition |
| RM-UT-120 | Observed usage is below reservation | Reservation remains unchanged |
| RM-UT-121 | Observed usage exceeds expected reservation | Discrepancy is reported |
| RM-UT-122 | Usage observation is stale | Observation is identified as stale |
| RM-UT-123 | Usage provider fails | Accounting remains unchanged |
| RM-UT-124 | Repeated usage measurement | No duplicate reservation changes occur |

## 7. Contract Tests

Contract tests verify that ResourceManager implementations conform to `resource-manager-interface.md`.

### 7.1 Public facade contract

Verify:

- `reserve` accepts a valid `ResourceReservationRequest`.
- `reserve` returns a valid `ResourceReservationResult`.
- `release` accepts a valid `ResourceReleaseRequest`.
- `release` returns a valid `ResourceReleaseResult`.
- `get_reservation` returns the correct reservation snapshot.
- `get_reservation_status` returns the current known status.
- `get_availability` returns a valid availability snapshot.
- `get_budget` returns the effective budget snapshot.
- All operations use controlled platform errors.
- Public methods do not expose internal repositories or infrastructure adapters.

### 7.2 Data contract tests

Verify:

- Public data structures preserve their declared types.
- Resource quantities use canonical units.
- Resource vectors are immutable in practice.
- Reservation snapshots preserve exact identifiers.
- Budget versions are traceable.
- Operation references are preserved when outcomes are asynchronous or uncertain.
- `UNKNOWN` remains distinct from `RELEASED`.
- Query results do not modify accounting.

### 7.3 ExecutionController ResourceManagerPort contract

Verify that the ResourceManager implementation satisfies the dependency port consumed by ExecutionController.

The contract suite must cover:

- Reservation request construction.
- Successful reservation.
- Reservation rejection.
- Reservation uncertainty.
- Safe release.
- Repeated release.
- Reservation status retrieval.
- Execution and reservation identity matching.
- Controlled failure behavior.

The tests must use the same public types defined by ResourceManager.

They must not introduce a second reservation model inside ExecutionController.

## 8. Integration Tests

Integration tests must use real persistence infrastructure and controlled external dependencies.

### 8.1 Budget persistence and accounting

| ID | Test | Expected result |
|---|---|---|
| RM-IT-001 | Persist and reload a budget snapshot | Exact budget version is preserved |
| RM-IT-002 | Persist a reservation | Reservation survives reload |
| RM-IT-003 | Persist a successful allocation | Accounting reflects the reservation |
| RM-IT-004 | Persist a rejected reservation | No capacity is consumed |
| RM-IT-005 | Persist a release | Accounting reflects confirmed release |
| RM-IT-006 | Reload all active reservations | Reserved totals are consistent |
| RM-IT-007 | Recalculate accounting after restart | Totals match persisted reservation states |
| RM-IT-008 | Simulate database failure during reservation | No partial allocation is exposed |
| RM-IT-009 | Simulate database failure during release | No false release is reported |
| RM-IT-010 | Simulate optimistic concurrency conflict | Stale update is rejected |

### 8.2 Atomic reservation transactions

| ID | Test | Expected result |
|---|---|---|
| RM-IT-011 | Reserve CPU and memory successfully | Both dimensions are persisted |
| RM-IT-012 | CPU is available but memory is insufficient | Neither dimension is reserved |
| RM-IT-013 | Persistence fails after accounting calculation | No partial reservation is committed |
| RM-IT-014 | Transaction rolls back | Original accounting remains unchanged |
| RM-IT-015 | Concurrent requests compete for the same capacity | Only valid allocations succeed |
| RM-IT-016 | Recalculate accounting after transaction rollback | No capacity is lost or duplicated |

### 8.3 Idempotency persistence

| ID | Test | Expected result |
|---|---|---|
| RM-IT-017 | Repeat reservation after process restart | Existing reservation is returned |
| RM-IT-018 | Repeat release after process restart | No duplicate release occurs |
| RM-IT-019 | Simulate response loss after reservation commit | Retry returns original outcome |
| RM-IT-020 | Simulate response loss after release commit | Retry returns original outcome |
| RM-IT-021 | Reuse an idempotency key with different content | Conflict is detected |
| RM-IT-022 | Concurrently submit equivalent reservation requests | One logical reservation is created |

### 8.4 Budget changes

| ID | Test | Expected result |
|---|---|---|
| RM-IT-023 | Increase configured budget | New capacity becomes available according to configuration activation |
| RM-IT-024 | Decrease budget below currently reserved capacity | Existing reservations remain intact |
| RM-IT-025 | Request new resources after budget reduction | New reservations respect the reduced budget |
| RM-IT-026 | Reload reservations created under an older budget version | Original budget version remains traceable |
| RM-IT-027 | Budget update fails to persist | Previous effective budget remains authoritative |
| RM-IT-028 | Concurrent budget update and reservation | Operations use consistent budget versions |

Budget changes must not silently terminate existing executions or rewrite their reservation allocations.

### 8.5 Transactional Outbox

| ID | Test | Expected result |
|---|---|---|
| RM-IT-029 | Create a reservation with an event | State and Outbox record are committed atomically |
| RM-IT-030 | Reject a reservation with an event | Rejection event is persisted consistently |
| RM-IT-031 | Release a reservation with an event | Release and event are committed atomically |
| RM-IT-032 | Database transaction fails | Neither state change nor event is committed |
| RM-IT-033 | Event publication is temporarily unavailable | Outbox record remains available for retry |
| RM-IT-034 | Event is delivered more than once | Consumers can process it idempotently |
| RM-IT-035 | Verify event identity and correlation | Required identifiers are present |
| RM-IT-036 | Verify event ordering for one reservation | Reservation events preserve required aggregate ordering |

Events must not be published as confirmed outcomes before the corresponding state change is durable.

## 9. Concurrency and Stress Tests

Concurrency tests must verify resource accounting invariants under simultaneous operations.

They must use synchronization barriers or controlled execution to reproduce race conditions deterministically.

### 9.1 Concurrent reservations

| ID | Test | Expected result |
|---|---|---|
| RM-CT-001 | Two requests compete for the final available capacity | Combined reservations never exceed budget |
| RM-CT-002 | Many requests compete for limited CPU | Accepted total remains within budget |
| RM-CT-003 | Many requests compete for limited memory | Accepted total remains within budget |
| RM-CT-004 | Requests compete across multiple dimensions | All mandatory dimensions remain consistent |
| RM-CT-005 | Equivalent requests arrive concurrently | One logical reservation is created |
| RM-CT-006 | Requests use the same key with different content | Conflicting request is rejected |
| RM-CT-007 | Reservation races with release | Final accounting matches confirmed states |
| RM-CT-008 | Reservation races with budget reduction | No operation uses an inconsistent budget |
| RM-CT-009 | Concurrent queries run during reservations | Each snapshot is internally consistent |
| RM-CT-010 | High contention occurs | No deadlock or silent over-allocation |

### 9.2 Concurrent release

Verify:

- Multiple equivalent release requests do not decrement accounting more than once.
- Conflicting release requests are detected.
- Release racing with recovery does not create contradictory states.
- Release racing with a new reservation does not expose capacity prematurely.
- Optimistic concurrency conflicts are handled explicitly.
- Unknown release outcomes preserve conservative accounting.

### 9.3 Accounting invariants under stress

After every controlled concurrency scenario, verify:

For each resource dimension:

`reserved_capacity + available_capacity = effective_capacity`

Also verify:

- No negative reserved quantities.
- No negative available quantities.
- No reservation is counted more than once.
- RELEASED reservations do not consume capacity.
- REJECTED reservations do not consume capacity.
- UNKNOWN reservations are conservatively accounted for.
- No partial multi-dimensional allocation exists.

Stress tests must include repeated randomized operation sequences with reproducible seeds.

## 10. Recovery and Reconciliation Tests

Recovery tests are critical because platform interruption may occur while reservations or releases are being processed.

### 10.1 Reservation recovery

| ID | Test | Expected result |
|---|---|---|
| RM-RC-001 | Restart with confirmed RESERVED reservations | Reservations remain accounted for |
| RM-RC-002 | Restart with PENDING reservations | Operations are reconciled |
| RM-RC-003 | Restart with RELEASE_PENDING reservations | Release outcome is inspected |
| RM-RC-004 | Restart with UNKNOWN reservations | Capacity remains conservatively accounted for |
| RM-RC-005 | Restart with RELEASED reservations | Released capacity is not counted |
| RM-RC-006 | Restart with REJECTED reservations | Rejected reservations do not consume capacity |
| RM-RC-007 | Reservation operation committed but response lost | Original operation is recoverable |
| RM-RC-008 | Release committed but response lost | Original release outcome is recoverable |
| RM-RC-009 | Reservation references a missing execution record | No automatic release occurs without evidence |
| RM-RC-010 | Execution provider is unavailable | Reservation remains uncertain |

### 10.2 Reconciliation outcomes

Verify:

- Confirmed active execution preserves its reservation.
- Confirmed terminated execution may permit safe release.
- Confirmed cancellation may permit safe release.
- Unknown execution state does not permit automatic release.
- Missing infrastructure observation does not prove termination.
- Reconciliation is idempotent.
- Repeated recovery does not duplicate accounting changes.
- Reconciliation records preserve evidence references.
- Historical reservation information remains traceable.
- Unresolved discrepancies are exposed through diagnostics.

### 10.3 Recovery interruption points

Simulate interruption at these boundaries:

1. Before reservation persistence.
2. During reservation transaction.
3. After reservation commit but before response delivery.
4. After release request persistence.
5. During release reconciliation.
6. After release commit but before response delivery.
7. During Outbox event publication.
8. During infrastructure enforcement.
9. During recovery after restart.

For each scenario verify:

- Persisted state is consistent or explicitly uncertain.
- Accounting is not duplicated.
- Capacity is not returned prematurely.
- Idempotent retries recover the original operation.
- Events remain consistent with durable state.

## 11. Resource Enforcement Tests

### 11.1 Enforcement coordination unit tests

| ID | Test | Expected result |
|---|---|---|
| RM-EN-001 | Translate a valid CPU allocation | Correct infrastructure limit is produced |
| RM-EN-002 | Translate a valid memory allocation | Correct infrastructure limit is produced |
| RM-EN-003 | Submit an unsupported enforcement dimension | Controlled failure |
| RM-EN-004 | Submit invalid infrastructure limits | Rejected |
| RM-EN-005 | Enforcement succeeds | Result is associated with the reservation |
| RM-EN-006 | Enforcement fails | Failure is reported |
| RM-EN-007 | Enforcement outcome is unknown | Uncertainty is preserved |
| RM-EN-008 | Repeat an equivalent enforcement request | No inconsistent configuration is created |
| RM-EN-009 | Verify reservation remains distinct from enforcement result | Allocation is not treated as proof of enforcement |

### 11.2 Docker integration tests

Docker tests must run in an isolated environment using disposable containers.

Verify:

- CPU limits correspond to the reserved allocation.
- Memory limits correspond to the reserved allocation.
- Invalid limits are rejected before execution starts.
- Docker daemon unavailability produces a controlled failure.
- Enforcement failure is associated with the correct reservation.
- Applied limits can be inspected.
- Repeated inspection does not modify reservation accounting.
- Resource usage observations are not confused with reserved quantities.
- Docker-specific objects do not leak into public ResourceManager contracts.

ResourceManager must not start or stop containers as part of these tests.

ExecutionController remains responsible for process lifecycle.

## 12. ExecutionController Integration Tests

These tests verify the complete resource reservation interaction.

| ID | Test | Expected result |
|---|---|---|
| RM-EC-001 | ExecutionController submits a valid reservation request | ResourceManager returns a confirmed reservation |
| RM-EC-002 | Reservation succeeds | ExecutionController records the reservation identifier |
| RM-EC-003 | Reservation is rejected | Execution does not start |
| RM-EC-004 | Reservation outcome is UNKNOWN | Execution does not start until resolved |
| RM-EC-005 | Execution terminates successfully | Resource release can be requested |
| RM-EC-006 | Execution terminates with a known failure | Resource release can be requested when safe |
| RM-EC-007 | Execution times out but process may remain active | Reservation remains accounted for |
| RM-EC-008 | Cancellation is requested but not confirmed | Reservation remains accounted for |
| RM-EC-009 | Release response is lost | Repeated release does not decrement accounting twice |
| RM-EC-010 | Execution recovery occurs after restart | Reservation is reconciled with execution state |
| RM-EC-011 | ExecutionController requests availability | Query does not create a reservation |
| RM-EC-012 | Verify ownership boundary | ExecutionController does not modify global accounting directly |

The integration suite must verify that a successful reservation is necessary but not sufficient to start an execution: required infrastructure enforcement and execution admission conditions must also be satisfied.

## 13. Security and Architectural Boundary Tests

Verify the following prohibited behaviors:

| ID | Prohibited behavior | Expected result |
|---|---|---|
| RM-SEC-001 | Agent modifies global resource budget | Operation is not exposed |
| RM-SEC-002 | Agent releases an arbitrary reservation | Operation is rejected at the authorization boundary |
| RM-SEC-003 | Caller releases a reservation belonging to another execution | Rejected |
| RM-SEC-004 | Reservation identifier is treated as authorization token | Access is still validated |
| RM-SEC-005 | ResourceManager starts or stops processes | Operation is not implemented |
| RM-SEC-006 | ResourceManager changes task priority | Operation is not implemented |
| RM-SEC-007 | ResourceManager authorizes an execution | Operation remains outside its responsibility |
| RM-SEC-008 | ResourceManager modifies workspace lifecycle | Operation remains outside its responsibility |
| RM-SEC-009 | ResourceManager manages LLM provider quotas | Operation remains outside its responsibility |
| RM-SEC-010 | ResourceManager exposes secrets in diagnostics | Secret filtering prevents exposure |

Additional tests must verify:

- Reservation queries respect the caller's permitted scope.
- Identifiers are validated before repository access.
- Infrastructure details are not exposed unnecessarily.
- Errors do not reveal credentials or unrestricted internal paths.
- Untrusted evidence references are not accepted as proof of termination.
- Public operations cannot bypass the platform authorization boundary.

## 14. Observability and Diagnostic Tests

Verify that structured diagnostics include the relevant identifiers:

- `reservation_id`
- `execution_id`
- `project_id`, when applicable
- `budget_version`
- `correlation_id`
- `operation_id`, when applicable

Required diagnostic scenarios include:

- Reservation created.
- Reservation rejected.
- Release requested.
- Release confirmed.
- Release outcome unknown.
- Budget changed.
- Resource usage discrepancy detected.
- Enforcement failed.
- Reconciliation started.
- Reconciliation completed.
- Accounting inconsistency detected.

Diagnostics must not:

- Modify reservation state.
- Modify resource budgets.
- Change accounting.
- Expose secrets.
- Present observed usage as reserved capacity.
- Present an uncertain outcome as confirmed success.

## 15. Performance and Reliability Tests

Performance tests should establish baseline behavior for the local MVP.

They must measure:

- Reservation latency.
- Release latency.
- Availability query latency.
- Budget query latency.
- Accounting recalculation time.
- Recovery time as reservation count increases.
- Contention behavior under concurrent requests.
- Persistence overhead.
- Outbox processing impact.

Reliability tests should include:

- Repeated reservation and release cycles.
- Repeated platform restarts.
- Database interruption and recovery.
- Infrastructure adapter unavailability.
- High contention.
- Large numbers of historical released reservations.
- Reconciliation of mixed reservation states.

The initial MVP does not require distributed-scale throughput.

Performance targets must be defined from measured local workloads rather than invented before implementation.

## 16. Test Environment and Execution

### 16.1 Unit test environment

- Isolated test process.
- Fake repositories.
- Fake clock.
- Fake infrastructure providers.
- No Docker dependency.
- No external network dependency.

### 16.2 Integration test environment

- Temporary SQLite database.
- Real repository implementations.
- Controlled Outbox publisher.
- Deterministic concurrency tests.
- Explicit database cleanup between test cases.

### 16.3 Docker test environment

- Dedicated Docker test environment.
- Prebuilt local test images.
- Disposable containers.
- Temporary resource allocations.
- Cleanup after confirmed container termination.
- No dependency on production containers.

### 16.4 Test execution order

The recommended execution order is:

1. Unit tests.
2. Public contract tests.
3. Persistence integration tests.
4. Concurrency tests.
5. Recovery tests.
6. Infrastructure enforcement tests.
7. ExecutionController integration tests.
8. Performance and reliability tests.

A failure in a lower-level test suite must be resolved before interpreting higher-level results.

## 17. Acceptance Criteria

ResourceManager is considered ready for MVP implementation acceptance when:

1. All public operations conform to the approved interface.
2. Resource dimensions use explicit canonical units.
3. Invalid resource quantities are rejected.
4. Budget and safety margin calculations are correct.
5. Required resource allocation is atomic across dimensions.
6. Optional allocation follows the defined all-or-none rule.
7. Concurrent reservations never exceed effective capacity.
8. Repeated reservation requests do not duplicate allocations.
9. Repeated release requests do not decrement accounting twice.
10. Uncertain reservation outcomes remain conservatively accounted for.
11. Resources are released only after safe release is established.
12. Reservation state survives platform restarts.
13. Accounting can be reconstructed from persisted reservation state.
14. Budget changes preserve existing reservations.
15. Transactional Outbox state changes are consistent.
16. Infrastructure enforcement failures are represented explicitly.
17. ExecutionController integration respects component ownership.
18. Security and architectural boundary tests pass.
19. Structured diagnostics preserve traceability without exposing secrets.
20. No known accounting inconsistency remains unresolved.

## 18. Open Implementation Considerations

The following details must be resolved during implementation without weakening the established invariants:

1. Exact immutable representation of `ResourceVector`.
2. Reservation operation processing model: synchronous or asynchronous for each supported operation.
3. Exact request fingerprint algorithm for idempotency.
4. Reservation repository transaction boundaries.
5. Exact concurrency-control strategy for SQLite.
6. Precise treatment of optional allocation in the persisted reservation snapshot.
7. Trusted evidence types and their validation sources.
8. Exact reconciliation protocol with ExecutionController.
9. Docker enforcement adapter contract.
10. Storage accounting semantics and measurement boundaries.
11. Budget configuration activation and versioning.
12. Retention policy for historical reservation records.
13. Exact event payload schemas and event versioning.
14. Authorization context and scope validation for administrative queries.

These decisions must be documented before or during implementation and must remain consistent with the public interface.

## 19. Related Documents

- `docs/03-architecture/resource-manager-design.md`
- `docs/04-specifications/resource-manager-interface.md`
- `docs/03-architecture/execution-controller-design.md`
- `docs/04-specifications/execution-controller-interface.md`
- `docs/05-quality/execution-controller-test-strategy.md`
- `docs/03-architecture/components.md`
- Platform error contracts.
- Transactional Outbox and Event Log specifications.
- Platform configuration specifications.

## 20. Revision History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-12-21 | Initial ResourceManager test strategy |