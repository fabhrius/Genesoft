# ResourceManager — Architectural Design

**Project:** AI-Software-Development-Team  
**Document:** ResourceManager Architectural Design  
**Version:** 0.1  
**Status:** Approved  
**Date:** 2026-12-20  
**Destination:** `docs/03-architecture/resource-manager-design.md`

---

## 1. Purpose

This document defines the architectural design of the `ResourceManager` component.

ResourceManager is responsible for managing the local computational resource budget of the AI-Software-Development-Team platform.

Its purpose is to ensure that concurrent platform operations do not exceed the configured resource budget and that resource allocations remain consistent, traceable and recoverable.

ResourceManager provides resource reservation and release capabilities to platform components, particularly ExecutionController.

It does not execute processes, schedule tasks or control the lifecycle of technical executions.

## 2. Architectural Principles

ResourceManager follows these principles:

1. **Centralized resource accounting:** ResourceManager is the single authority for the platform's managed resource budget and reservations.
2. **Explicit reservations:** Resource consumption must be accounted for through identifiable reservations.
3. **Controlled allocation:** New reservations are accepted only when the configured budget permits them.
4. **Separation of responsibilities:** Resource allocation is distinct from execution scheduling and process lifecycle management.
5. **Deterministic decisions:** Reservation decisions must be based on persisted configuration, current reservations and the applicable resource accounting policy.
6. **Safe release:** A reservation must not be released merely because a caller reports an uncertain execution outcome.
7. **Idempotency:** Repeated reservation or release requests must not create inconsistent accounting.
8. **Recoverability:** Reservation state must survive platform restarts and support reconciliation.
9. **Infrastructure independence:** Docker and operating-system-specific operations are accessed through infrastructure adapters.
10. **Traceability:** Reservations, releases, rejections and reconciliation actions must be auditable.
11. **No duplicated budgets:** Other components must not maintain independent authoritative copies of the global resource budget.
12. **Explicit configuration:** Resource limits and accounting policies must be configurable and validated.

## 3. Scope and Responsibilities

### 3.1 Responsibilities

ResourceManager is responsible for:

1. Maintaining the configured global resource budget.
2. Maintaining the accounting of reserved resources.
3. Evaluating resource availability.
4. Accepting or rejecting reservation requests.
5. Creating and maintaining reservation records.
6. Preventing resource overcommitment according to the configured accounting policy.
7. Releasing confirmed reservations.
8. Providing reservation status and resource availability information.
9. Detecting inconsistent reservation state.
10. Reconciling reservations after platform interruption.
11. Coordinating resource usage information with infrastructure adapters.
12. Providing structured diagnostics and traceability.
13. Enforcing applicable resource limits through the platform's infrastructure integration.

### 3.2 Explicit exclusions

ResourceManager must not:

- Schedule executions.
- Decide which task should execute next.
- Start, stop or supervise processes.
- Create or manage workspaces.
- Invoke LLM providers.
- Manage provider quotas or request limits.
- Authorize agent operations.
- Apply project workflow transitions.
- Decide whether a task is eligible for execution.
- Execute Docker containers directly as an application-level responsibility.
- Manage Git repositories or artifacts.
- Modify task priorities.
- Decide whether an execution should be retried.
- Treat an uncertain process outcome as proof that resources are no longer consumed.

The responsible components retain authority over their respective operations.

## 4. Resource Model

### 4.1 Managed resource categories

The MVP considers the following resource categories:

| Resource | Description | Initial management |
|---|---|---|
| CPU | Computational capacity allocated to executions | Budget and Docker limits |
| Memory | RAM allocated to executions | Budget and Docker limits |
| Storage | Local storage consumption and reserved capacity | Configurable accounting |
| Containers | Number of concurrently allocated execution containers | Reservation accounting |
| Concurrency | Number of simultaneous resource-consuming executions | Reservation accounting |

The architecture must allow additional resource categories to be introduced without changing the fundamental reservation model.

### 4.2 Resource dimensions

ResourceManager must represent resource quantities using explicit units.

Examples include:

- CPU: millicores or an explicitly defined normalized CPU unit.
- Memory: bytes.
- Storage: bytes.
- Containers: integer count.
- Concurrency: integer count.

The selected representation must be consistent across configuration, requests, reservations, diagnostics and infrastructure adapters.

Implicit unit conversions must not be permitted.

### 4.3 Resource requirements

An execution request provides the expected resource requirements.

ResourceManager evaluates these requirements against the configured global budget.

Requirements must distinguish:

- Required resources.
- Optional resource requests, where supported.
- Resource limits applicable to the execution.
- Resource dimensions that are not applicable.

The absence of a resource requirement must not be interpreted as unlimited resource availability.

A request with missing mandatory resource information must be rejected or handled according to an explicitly configured default policy.

### 4.4 Resource budget

The global resource budget defines the maximum amount of each managed resource that ResourceManager may allocate.

The initial budget is configurable.

For each resource dimension, the accounting model must distinguish:

- Configured capacity.
- Currently reserved capacity.
- Available capacity.
- Capacity that cannot currently be allocated because of safety margins or operational restrictions.

The available capacity is derived from the effective budget and the accounting of active reservations.

ResourceManager must not assume that the machine's theoretical hardware capacity is entirely available to the platform.

### 4.5 Physical capacity and configured budget

The configured budget may be lower than the resources reported by the operating system.

This allows the platform to preserve resources for:

- The operating system.
- The database.
- The platform process.
- Other local applications.
- Operational safety margins.

ResourceManager must not automatically increase its configured budget merely because the machine reports additional physical capacity.

Any budget increase must follow the platform configuration policy.

## 5. Internal Architecture

ResourceManager acts as a public façade coordinating resource accounting and reservation operations.

The initial internal decomposition is:

### 5.1 ResourceManager Facade

Provides the public interface used by platform components.

Responsibilities:

- Validate public requests.
- Coordinate reservation operations.
- Expose reservation status.
- Expose resource availability information.
- Coordinate safe release.
- Return normalized results and errors.

It does not implement infrastructure-specific resource enforcement.

### 5.2 ResourceBudgetService

Owns the effective resource budget.

Responsibilities:

- Retrieve the current budget.
- Validate budget configuration.
- Calculate effective allocatable capacity.
- Apply configured safety margins.
- Provide budget snapshots.
- Detect invalid or inconsistent budget definitions.

It must not silently change configured capacity based on observed usage.

### 5.3 ResourceAccountingService

Maintains the accounting of resources reserved by the platform.

Responsibilities:

- Calculate reserved quantities.
- Calculate available quantities.
- Evaluate reservation feasibility.
- Apply reservation changes atomically.
- Prevent concurrent reservations from exceeding the effective budget.
- Maintain consistency across resource dimensions.

ResourceAccountingService is the internal authority for accounting decisions.

It does not schedule or execute processes.

### 5.4 ReservationService

Manages the lifecycle of resource reservations.

Responsibilities:

- Create reservation records.
- Associate reservations with execution identities.
- Validate reservation state transitions.
- Release reservations.
- Retrieve reservation status.
- Detect duplicate or conflicting requests.
- Coordinate idempotent operations.

A reservation is a persisted allocation decision, not merely an in-memory counter.

### 5.5 ResourceUsageMonitor

Provides information about observed resource usage.

Responsibilities:

- Retrieve resource usage information through infrastructure adapters.
- Compare observed usage with declared reservation limits.
- Detect relevant discrepancies.
- Provide diagnostic information.
- Report unavailable or incomplete measurements.

ResourceUsageMonitor does not independently modify reservations based on transient measurements.

Observed resource usage and reserved resource capacity are distinct concepts.

### 5.6 ResourceEnforcementCoordinator

Coordinates the application of effective resource limits through infrastructure adapters.

Responsibilities:

- Translate approved resource limits into infrastructure-compatible configuration.
- Validate that the requested enforcement configuration can be applied.
- Coordinate enforcement information with ExecutionController.
- Report enforcement failures.
- Preserve traceability between a reservation and its effective execution limits.

It does not start or supervise the underlying process.

### 5.7 ResourceRecoveryService

Coordinates reservation reconciliation after interruption.

Responsibilities:

- Identify reservations whose state requires reconciliation.
- Retrieve associated execution information.
- Consult the applicable infrastructure observations.
- Reconcile confirmed resource release.
- Preserve uncertain reservations when safe release cannot be established.
- Report unresolved discrepancies.

It must not assume that a process has stopped simply because its platform record is missing.

### 5.8 ResourceDiagnosticService

Provides structured diagnostics about:

- Configured budgets.
- Reserved capacity.
- Available capacity.
- Reservation state.
- Resource usage observations.
- Enforcement failures.
- Reconciliation failures.
- Accounting inconsistencies.

Diagnostics must not modify resource budgets or reservations.

## 6. Public Facade and Component Boundaries

ResourceManager exposes resource management operations through an explicit public interface.

The public interface must not expose internal repositories, accounting services or infrastructure adapters.

Its responsibilities are limited to resource allocation, reservation lifecycle, resource availability and reservation diagnostics.

ExecutionController is the primary consumer of the reservation interface.

Other platform components may query resource availability when their contracts and responsibilities require it, but they must not create reservations independently unless explicitly authorized by the platform architecture.

### 6.1 ExecutionController

ExecutionController:

- Determines which execution is eligible to start.
- Determines the resource requirements of that execution.
- Requests a reservation.
- Associates the returned reservation reference with the execution.
- Coordinates execution startup.
- Reports execution termination or uncertainty.
- Requests resource release when release is safe.

ResourceManager:

- Evaluates the request against the global budget.
- Creates or rejects the reservation.
- Maintains resource accounting.
- Provides reservation status.
- Releases confirmed reservations.
- Reconciles inconsistent reservation state.

ExecutionController must not maintain a second global resource budget.

### 6.2 Orchestrator

Orchestrator remains the central authority for operation authorization and coordination.

ResourceManager does not authorize agent operations or decide whether an execution is permitted by project policy.

It receives requests through trusted platform components.

A successful reservation is not an authorization grant.

### 6.3 ModelSelector

ModelSelector may evaluate declared resource constraints when determining model compatibility.

It does not reserve resources or guarantee that resources will remain available.

ResourceManager performs actual resource reservation when required by an execution.

A model selection must not be interpreted as a resource reservation.

### 6.4 LLMService

LLMService manages provider-specific constraints such as:

- Provider concurrency.
- Request quotas.
- Token limits.
- Provider rate limits.
- Provider availability.

These constraints are distinct from local CPU, memory, storage and container resources.

ResourceManager must not duplicate provider quota management.

### 6.5 WorkspaceManager

WorkspaceManager owns workspace lifecycle and storage isolation.

ResourceManager may account for storage reservations or configured storage budgets, but it does not create, delete or manage workspaces.

WorkspaceManager must not maintain an independent global resource budget.

### 6.6 Docker

Docker is the initial mechanism for applying effective CPU and memory limits to execution containers.

ResourceManager provides the resource limits associated with accepted reservations.

ExecutionController coordinates process lifecycle and Docker execution through the appropriate infrastructure abstractions.

ResourceManager must not directly control process startup or termination.

## 7. Reservation Lifecycle

### 7.1 Reservation identity

Each reservation has a unique identifier.

A reservation is associated with:

- Execution identifier.
- Project identifier where applicable.
- Requested resource requirements.
- Effective allocated resource quantities.
- Reservation status.
- Creation timestamp.
- Relevant configuration or budget version.
- Correlation identifier.
- Idempotency identity.

The reservation identifier must remain stable throughout the reservation lifecycle.

### 7.2 Reservation states

The initial lifecycle includes:

- `PENDING`
- `RESERVED`
- `RELEASE_PENDING`
- `RELEASED`
- `REJECTED`
- `UNKNOWN`

The states have the following meaning:

| State | Meaning |
|---|---|
| PENDING | Reservation operation has been accepted for processing but allocation is not confirmed. |
| RESERVED | Resource allocation is confirmed and accounted for. |
| RELEASE_PENDING | Release has been requested but is not yet confirmed. |
| RELEASED | The reservation has been safely released. |
| REJECTED | The reservation request was rejected. |
| UNKNOWN | The reservation outcome cannot currently be established. |

`UNKNOWN` is not equivalent to `RELEASED`.

An uncertain reservation must continue to be treated conservatively until reconciliation establishes its actual state.

### 7.3 Reservation creation

A reservation request follows this logical sequence:

1. Validate the request.
2. Validate execution identity and idempotency information.
3. Retrieve a consistent budget snapshot.
4. Retrieve current accounting information.
5. Calculate the required resource allocation.
6. Evaluate availability across all requested dimensions.
7. Reject the request if any mandatory dimension exceeds its available budget.
8. Persist the reservation and update accounting atomically.
9. Return the reservation reference and effective allocation.

The reservation must not be partially accepted.

If a request needs CPU, memory and container capacity, all mandatory dimensions must be allocated successfully.

### 7.4 Reservation rejection

A request may be rejected because:

- Resource requirements are invalid.
- A mandatory resource dimension is unavailable.
- The request exceeds the configured budget.
- The execution identity is invalid.
- The applicable budget configuration is invalid.
- The operation is not permitted by the current platform state.
- The request conflicts with an existing idempotency record.

A rejected request must not consume budget.

The rejection must provide a normalized error and sufficient diagnostic information without exposing sensitive configuration.

### 7.5 Reservation release

A release request must identify the exact reservation.

ResourceManager must verify:

- The reservation exists.
- The reservation belongs to the expected execution.
- Its current state permits release.
- Release has not already been completed.
- The associated resource consumption is known to have ended or a safe reconciliation procedure has established release eligibility.

A successful release updates accounting atomically.

Repeated release requests must not subtract the same reservation more than once.

### 7.6 Release uncertainty

If release cannot be confirmed, the reservation must not be treated as released.

ResourceManager must preserve the reservation or its uncertain state until reconciliation establishes whether capacity can safely be returned.

This prevents new executions from consuming resources that may still be in use.

## 8. Resource Accounting

### 8.1 Accounting authority

ResourceAccountingService is the single internal authority for reservation accounting.

All reservation creation and release operations must pass through it.

No other component may directly modify reserved resource totals.

### 8.2 Atomic allocation

A reservation involving multiple resource dimensions must be allocated atomically.

For example, if a request requires both CPU and memory, ResourceManager must not reserve CPU while rejecting memory.

The reservation either succeeds across all mandatory dimensions or fails without consuming capacity.

### 8.3 Concurrent reservations

Concurrent reservation requests must not exceed the configured global budget.

The accounting update must be protected through an appropriate transactional or concurrency-control mechanism.

Two requests must not both be accepted based on the same stale available-capacity snapshot when their combined allocation exceeds the budget.

### 8.4 Accounting consistency

ResourceManager must preserve the invariant:

`Reserved capacity + available capacity = effective allocatable budget`

For each independently managed resource dimension, subject to explicitly represented safety margins and operational restrictions.

The accounting model must not count the same reservation more than once.

### 8.5 Resource overcommitment

The MVP must not intentionally overcommit mandatory resource dimensions.

If observed physical usage exceeds expected values, ResourceManager records the discrepancy and reports it through diagnostics.

It must not silently increase the budget or alter historical reservation records.

### 8.6 Resource usage versus reserved capacity

The following concepts must remain distinct:

- Configured budget.
- Reserved capacity.
- Observed resource usage.
- Effective infrastructure limits.
- Available capacity.

A container may consume less than its reservation.

This does not automatically mean the unused capacity can be reassigned to another execution.

Dynamic reclamation of unused reserved capacity is outside the initial MVP unless a later policy explicitly defines safe behavior.

## 9. Resource Enforcement

### 9.1 Enforcement principle

A reservation is an accounting decision.

An effective resource limit must also be applied by the execution infrastructure.

A successful reservation alone does not guarantee that the underlying process is technically constrained.

### 9.2 CPU and memory

The MVP applies CPU and memory limits through Docker.

ResourceManager provides the effective limits associated with the reservation.

The infrastructure integration must verify that the applied values correspond to the accepted allocation.

### 9.3 Enforcement failure

If resource enforcement cannot be applied:

- The failure must be reported.
- The execution must not be considered safely admitted merely because a reservation exists.
- The reservation must remain tracked.
- Release or recovery must follow the actual execution state.
- No capacity may be silently returned while an execution could be consuming it.

ExecutionController remains responsible for deciding whether execution startup can proceed.

### 9.4 Enforcement verification

Where supported by the infrastructure adapter, ResourceManager must be able to obtain evidence that the expected limits were applied.

A discrepancy between requested and applied limits must be recorded.

The component must not claim enforcement success without sufficient evidence.

## 10. Resource Budget Configuration

### 10.1 Configuration ownership

ResourceManager consumes validated platform configuration.

ConfigurationValidator remains responsible for structural and semantic validation of configuration data.

ResourceManager validates the consistency of the effective budget before applying it.

### 10.2 Budget configuration

The budget configuration includes:

- Resource dimensions.
- Allocatable capacity per dimension.
- Safety margins where configured.
- Applicable minimum and maximum values.
- Configuration version.
- Effective activation timestamp.

### 10.3 Configuration changes

A budget configuration change must not silently invalidate existing reservations.

When a new budget is lower than currently reserved capacity:

- Existing reservations remain recorded.
- New reservations are rejected when they would violate the new effective budget.
- ResourceManager reports the overcommitted condition.
- Existing executions are not automatically terminated by ResourceManager.
- Any operational response must be coordinated by the responsible platform components.

### 10.4 Runtime configuration changes

A budget change applies according to an explicit configuration activation policy.

The effective configuration version must be recorded for new reservations.

A reservation retains the budget and allocation information used when it was created.

Historical reservations must not be rewritten to reflect later configuration changes.

### 10.5 Invalid configuration

Invalid or inconsistent budget configuration must prevent unsafe allocation.

ResourceManager must not replace an invalid configured budget with an unlimited default.

The component reports a normalized configuration error.

## 11. Idempotency and Concurrency

### 11.1 Reservation idempotency

Reservation creation must support idempotency.

Repeated requests with the same idempotency key and equivalent request content must return or reference the established reservation.

The same key with different semantically relevant request content must produce an idempotency conflict.

### 11.2 Duplicate reservation prevention

A repeated request for an execution must not create multiple logical reservations unless a new explicitly supported allocation operation is requested.

The relationship between execution identity and reservation identity must be persisted.

### 11.3 Release idempotency

Repeated release requests must not release capacity multiple times.

A completed release must remain completed.

A repeated request for an already released reservation must return the appropriate existing result.

### 11.4 Concurrent allocation

Concurrent requests must be serialized or transactionally coordinated so that resource accounting remains correct.

A reservation must not be accepted based on an outdated budget or accounting snapshot.

### 11.5 Concurrent budget changes

A reservation request and budget update must not produce an inconsistent allocation.

Both operations must use an explicit consistency mechanism.

If a consistent decision cannot be established, the reservation must fail safely or remain unresolved for reconciliation.

## 12. Persistence

### 12.1 Persistence strategy

The initial implementation uses SQLite through platform persistence abstractions.

ResourceManager must not expose SQLite-specific details through its public interface.

### 12.2 ReservationRepository

ReservationRepository persists reservation records and retrieves their state.

It is responsible for:

- Reservation identity.
- Execution association.
- Resource requirements.
- Effective allocation.
- Reservation status.
- Budget/configuration reference.
- Idempotency information.
- Timestamps.
- Correlation information.

### 12.3 ResourceBudgetRepository

ResourceBudgetRepository provides access to persisted budget configuration snapshots.

It must preserve the exact configuration version associated with each reservation.

### 12.4 Accounting consistency

Reservation persistence and accounting updates must be atomic.

A successful reservation must not exist without its corresponding accounting allocation.

A released reservation must not continue consuming accounted capacity.

The implementation must prevent partial updates.

### 12.5 Historical records

Reservation history must remain traceable.

A reservation's original allocation and lifecycle history must not be silently rewritten when the global budget changes.

## 13. Events and Audit

### 13.1 Events

The initial event vocabulary may include:

- `RESOURCE_RESERVATION_CREATED`
- `RESOURCE_RESERVATION_REJECTED`
- `RESOURCE_RESERVATION_RELEASE_REQUESTED`
- `RESOURCE_RESERVATION_RELEASED`
- `RESOURCE_RESERVATION_UNKNOWN`
- `RESOURCE_BUDGET_CHANGED`
- `RESOURCE_RECONCILIATION_REQUIRED`
- `RESOURCE_RECONCILIATION_COMPLETED`
- `RESOURCE_ENFORCEMENT_FAILED`

Events must correspond to persisted outcomes.

### 13.2 Transactional Outbox

ResourceManager must use the established EventPublisher and Transactional Outbox infrastructure.

Where reservation state and an event must be committed together, both changes must be persisted atomically.

ResourceManager must not introduce an independent event log or parallel publication mechanism.

### 13.3 Audit information

Relevant reservation operations must record:

- Reservation identifier.
- Execution identifier.
- Project identifier where applicable.
- Resource dimensions and quantities.
- Budget/configuration version.
- Operation type.
- Previous and resulting reservation state.
- Timestamp.
- Correlation identifier.
- Originating component.

Audit records must not expose secrets.

## 14. Recovery and Reconciliation

### 14.1 Recovery objective

ResourceManager must recover a consistent view of reservations after platform interruption.

A restart must not make resources appear available merely because in-memory accounting was lost.

### 14.2 Recovery inputs

Recovery may require information from:

- Persisted reservation records.
- ExecutionController execution snapshots.
- Infrastructure observations.
- Docker container state.
- Persisted operation outcomes.

### 14.3 Recovery rules

ResourceRecoveryService must:

1. Load persisted reservations.
2. Identify reservations requiring reconciliation.
3. Retrieve associated execution state.
4. Inspect relevant infrastructure information through adapters.
5. Determine whether resource consumption may still exist.
6. Preserve reservations when the outcome is uncertain.
7. Release capacity only when safe release is established.
8. Persist reconciliation results.
9. Publish applicable recovery events.

### 14.4 Unknown state

If an execution cannot be inspected or its actual state cannot be established, the reservation must not be released automatically.

The reservation remains conservatively accounted for until sufficient evidence is available.

### 14.5 Recovery ownership

ResourceManager reconciles resource reservations.

ExecutionController reconciles technical execution state.

Neither component must assume the other's responsibilities.

The two components exchange the information required to establish safe resource release.

### 14.6 Reconciliation failure

If recovery cannot complete:

- Preserve the current persisted reservation state.
- Record the failure.
- Report the unresolved condition.
- Avoid unsafe capacity release.
- Allow subsequent reconciliation attempts under an explicit recovery policy.

## 15. Error Handling

ResourceManager must use the platform's established `PlatformError` contract.

The initial error catalogue may include:

| Error code | Meaning |
|---|---|
| `INVALID_RESOURCE_REQUEST` | Resource request is invalid. |
| `INVALID_RESOURCE_REQUIREMENTS` | Resource requirements are incomplete or inconsistent. |
| `RESOURCE_BUDGET_EXCEEDED` | Required resources exceed available budget. |
| `RESOURCE_NOT_AVAILABLE` | A required resource is currently unavailable. |
| `RESERVATION_NOT_FOUND` | Reservation does not exist or is not accessible. |
| `RESERVATION_CONFLICT` | Reservation conflicts with existing state. |
| `RESERVATION_STATE_CONFLICT` | Requested transition is not valid. |
| `IDEMPOTENCY_CONFLICT` | Same idempotency key is used with different request content. |
| `RESOURCE_CONFIGURATION_ERROR` | Effective resource configuration is invalid. |
| `RESOURCE_ENFORCEMENT_FAILED` | Infrastructure could not apply the required resource limits. |
| `RESOURCE_STATE_UNKNOWN` | Reservation or resource outcome cannot be established. |
| `RESOURCE_RECONCILIATION_REQUIRED` | Reservation state requires reconciliation. |
| `DEPENDENCY_UNAVAILABLE` | Required dependency is unavailable. |
| `UNAUTHORIZED` | Operation is not authorized by the platform. |
| `INTERNAL_ERROR` | Unexpected internal failure. |

Errors must not expose internal infrastructure details or sensitive configuration.

An insufficient budget is not an internal error. It is a controlled reservation outcome.

## 16. Security and Isolation

ResourceManager must ensure that:

- Reservation operations are associated with trusted execution identities.
- Callers cannot allocate resources for arbitrary execution identities without applicable authorization.
- Resource requests cannot exceed platform-defined limits.
- Resource dimensions and units are validated.
- Resource accounting cannot be bypassed through direct repository access.
- Infrastructure adapters receive only the information required to enforce limits.
- Sensitive configuration is not included in events, logs or diagnostics.

A reservation does not grant permission to execute a process.

Authorization remains the responsibility of Orchestrator and the applicable platform services.

## 17. Observability and Diagnostics

ResourceManager must provide sufficient observability to understand allocation decisions and resource state.

The initial diagnostics include:

- Effective global budget.
- Reserved capacity per resource dimension.
- Available capacity per resource dimension.
- Number of active reservations.
- Reservations by state.
- Reservation rejection reasons.
- Resource enforcement failures.
- Observed usage where available.
- Accounting discrepancies.
- Reconciliation status.

Structured logs must include applicable identifiers:

- `reservation_id`
- `execution_id`
- `project_id`
- `correlation_id`

Metrics must be local and lightweight in the MVP.

Prometheus, Grafana and OpenTelemetry integration are not required initially.

## 18. Failure Scenarios

The implementation must handle at least the following scenarios:

1. Two concurrent requests attempt to reserve the same remaining capacity.
2. A multi-dimensional reservation succeeds for CPU but cannot satisfy memory.
3. The process stops after reservation persistence but before the caller receives the response.
4. A release request is repeated.
5. The platform stops while a reservation is active.
6. Docker reports an execution that may still be consuming resources.
7. The persisted execution state is inconsistent with infrastructure observations.
8. A budget is reduced below currently reserved capacity.
9. Infrastructure enforcement fails after reservation creation.
10. A reservation operation has an unknown outcome.
11. A database transaction fails during allocation.
12. A database transaction fails during release.
13. The resource usage monitor becomes unavailable.
14. A configuration update occurs concurrently with reservation creation.

In every case, ResourceManager must preserve conservative and consistent accounting.

## 19. MVP Scope

The initial implementation includes:

- Configurable global resource budget.
- CPU and memory accounting.
- Storage accounting where required by the execution contract.
- Container and concurrency limits.
- Explicit resource reservation.
- Explicit resource release.
- Reservation status queries.
- Idempotent reservation and release operations.
- Atomic multi-dimensional accounting.
- SQLite persistence.
- Transactional Outbox integration.
- Docker CPU and memory enforcement coordination.
- Basic resource usage observations.
- Reservation recovery and reconciliation.
- Structured diagnostics and local metrics.
- Safe handling of unknown outcomes.

### 19.1 Excluded from MVP

The initial implementation does not require:

- Kubernetes resource scheduling.
- Distributed resource allocation.
- Multi-host cluster management.
- Automatic horizontal scaling.
- Predictive resource allocation.
- Dynamic resource reclamation based on transient usage.
- Advanced workload placement.
- GPU scheduling unless explicitly introduced as a later requirement.
- Cloud resource provisioning.
- Provider quota management.
- Autonomous termination of executions to free resources.

These capabilities may be considered in later versions without changing the core reservation contract.

## 20. Acceptance Criteria

The ResourceManager design is considered correctly implemented when:

1. A single authoritative global resource budget exists.
2. Resource requests are validated before allocation.
3. Multi-dimensional reservations are atomic.
4. Concurrent reservations cannot exceed the effective budget.
5. Every reservation has a persistent identity.
6. Reservation creation is idempotent.
7. Reservation release is idempotent.
8. Resource accounting remains consistent across restarts.
9. Uncertain execution outcomes do not cause unsafe release.
10. Budget changes do not silently invalidate existing reservations.
11. Docker CPU and memory limits are coordinated with accepted reservations.
12. Resource enforcement failures are observable.
13. ExecutionController remains responsible for technical execution lifecycle.
14. WorkspaceManager remains responsible for workspace lifecycle.
15. LLMService remains responsible for provider-specific limits.
16. Orchestrator remains responsible for authorization.
17. Persistence and Outbox operations are consistent.
18. Resource operations are traceable.
19. Secrets and sensitive configuration are protected.
20. Recovery and reconciliation preserve conservative accounting.

## 21. Deferred Design Decisions

The following details must be finalized during interface and implementation specification:

- Exact resource quantity types and units.
- Exact representation of resource requirements.
- Exact resource budget contract.
- Exact reservation request and result contracts.
- Exact reservation idempotency fingerprint.
- Exact reservation transition rules.
- Exact handling of partial infrastructure enforcement.
- Exact storage accounting strategy.
- Exact concurrency accounting semantics.
- Exact resource usage sampling strategy.
- Exact reconciliation protocol with ExecutionController.
- Exact Docker enforcement adapter contract.
- Exact budget update and activation protocol.
- Exact numeric default budgets and safety margins.
- Exact retention policy for reservation history.
- Exact event payload schemas.

These decisions must be made without changing the architectural responsibility boundaries established in this document.

## 22. Final Architectural Principle

ResourceManager is the single authority for local resource budgets and reservations.

ExecutionController controls when and how technical executions run.

Docker applies effective execution limits.

WorkspaceManager owns workspace lifecycle.

LLMService manages provider-specific constraints.

Orchestrator retains platform authorization authority.

The architecture must preserve these boundaries so that resource accounting remains centralized, deterministic, traceable and recoverable without turning ResourceManager into another execution orchestrator.